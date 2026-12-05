"""Reads and writes for the AMC tables (data/sql/amc.sql).

Plain SQL with `?` placeholders, which both backends speak: SQLite natively
and Postgres through backend/database/pg.py. Every function is scoped to one
account, and the account is always the signed-in one (backend/api/guard.py).
"""
import json
import logging
import uuid
from datetime import datetime

from backend.database.connection import connect


logger = logging.getLogger('summit.errors')


def _now():
    return datetime.now().isoformat(timespec='seconds')


def _rows(cursor):
    return [dict(zip(row.keys(), tuple(row))) for row in cursor.fetchall()]


def _read(sql, params=()):
    con = connect()
    try:
        return _rows(con.execute(sql, params))
    finally:
        con.close()


def _write(statements):
    """Run (sql, params) pairs in one transaction."""
    con = connect()
    try:
        with con:
            for sql, params in statements:
                con.execute(sql, params)
    finally:
        con.close()


# -- Attempts ---------------------------------------------------------------
def attempts(user):
    """Every answer, oldest first, with the kind and mode of the set it was
    given in ('' for a problem answered on its own): a mixed set hides the
    topic and a timed one runs on a clock, which the analysis reads."""
    rows = _read('SELECT a.id, a.problem_id, a.answer, a.correct, a.seconds, a.source, a.at, a.set_id, a.confidence, '
                 'r.kind AS set_kind, r.mode AS set_mode, m.reason AS miss_reason '
                 'FROM amc_attempts a LEFT JOIN amc_set_runs r ON r.id = a.set_id AND r.user_id = a.user_id '
                 'LEFT JOIN amc_miss_reasons m ON m.user_id = a.user_id AND m.ref = a.id AND m.problem_id = a.problem_id '
                 'WHERE a.user_id = ? ORDER BY a.at, a.rowid', (user,))
    for row in rows:
        row['set_id'] = row.get('set_id') or ''
        row['set_kind'] = row.get('set_kind') or ''
        row['set_mode'] = row.get('set_mode') or ''
        row['miss_reason'] = row.get('miss_reason') or ''
        row['confidence'] = row.get('confidence') or ''
    return rows


def attempt(user, attempt_id):
    """One of the account's answers by id, or None."""
    rows = _read('SELECT id, problem_id, answer, correct, seconds, source, at, set_id FROM amc_attempts '
                 'WHERE user_id = ? AND id = ?', (user, attempt_id))
    return rows[0] if rows else None


def new_id():
    return uuid.uuid4().hex


def attempt_rows(user, problem_id, answer, correct, seconds, source, set_id='', attempt_id=None,
                 confidence=''):
    """The INSERT for one answer. Pass `attempt_id` (from `new_id`) to know the
    row's id before it is written."""
    return ('INSERT INTO amc_attempts (id, user_id, problem_id, answer, correct, seconds, source, at, set_id, '
            'confidence) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
            (attempt_id or uuid.uuid4().hex, user, problem_id, str(answer), 1 if correct else 0,
             int(seconds or 0), source, _now(), set_id or '', confidence or ''))


# -- The placement check ---------------------------------------------------
def placement(user):
    """The account's placement check (backend/amc/placement.py), or None."""
    rows = _read('SELECT level, answers, next_id, started_at, finished_at, theta FROM amc_placements '
                 'WHERE user_id = ?', (user,))
    if not rows:
        return None
    row = rows[0]
    answers = _json(row.get('answers'), [])
    row['answers'] = answers if isinstance(answers, list) else []
    row['next_id'] = row.get('next_id') or ''
    row['finished_at'] = row.get('finished_at') or ''
    return row


def placement_rows(user, level, answers, next_id, started_at, finished=False, theta=None):
    """Write the whole placement row (it is small)."""
    return [('DELETE FROM amc_placements WHERE user_id = ?', (user,)),
            ('INSERT INTO amc_placements (user_id, level, answers, next_id, started_at, finished_at, theta) '
             'VALUES (?, ?, ?, ?, ?, ?, ?)',
             (user, level, json.dumps(answers), next_id or '', started_at, _now() if finished else '', theta))]


def now():
    return _now()


# -- Why a miss happened ----------------------------------------------------
def miss_reasons(user):
    """Every reason the account has given for a miss, oldest first."""
    rows = _read('SELECT ref, problem_id, reason, source, number, level, at FROM amc_miss_reasons '
                 'WHERE user_id = ? ORDER BY at', (user,))
    for row in rows:
        row['number'] = int(row.get('number') or 0)
        row['level'] = row.get('level') or ''
    return rows


def miss_reason_rows(user, ref, problem_id, reason, source, number, level):
    """Set (or, with `reason` falsy, clear) the reason for one miss."""
    statements = [('DELETE FROM amc_miss_reasons WHERE user_id = ? AND ref = ? AND problem_id = ?',
                   (user, ref, problem_id))]
    if reason:
        statements.append(('INSERT INTO amc_miss_reasons (user_id, ref, problem_id, reason, source, number, level, at) '
                           'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                           (user, ref, problem_id, reason, source, int(number or 0), level or '', _now())))
    return statements


# -- The tutor's runs (backend/amc/tutor.py) ----------------------------------
_TUTOR_COLUMNS = ('id, problem_id, attempt_id, technique, reason, given, diagnosis, steps, broken, twins, stage, outcome, '
                  'started_at, updated_at')


def _tutor_run(row):
    steps = _json(row.get('steps'), [])
    twins = _json(row.get('twins'), [])
    row['steps'] = [str(s or '') for s in steps] if isinstance(steps, list) else []
    row['twins'] = [t for t in twins if isinstance(t, dict) and t.get('id')] if isinstance(twins, list) else []
    row['broken'] = None if row.get('broken') is None or int(row['broken']) < 0 else int(row['broken'])
    for key in ('reason', 'given', 'diagnosis', 'outcome'):
        row[key] = row.get(key) or ''
    return row


def tutor_run(user, run_id):
    rows = _read('SELECT {} FROM amc_tutor_runs WHERE user_id = ? AND id = ?'.format(_TUTOR_COLUMNS), (user, run_id))
    return _tutor_run(rows[0]) if rows else None


def tutor_runs(user, problem_id=None):
    """The account's runs, oldest first; only `problem_id`'s when given."""
    if problem_id:
        rows = _read('SELECT {} FROM amc_tutor_runs WHERE user_id = ? AND problem_id = ? ORDER BY started_at'
                     .format(_TUTOR_COLUMNS), (user, problem_id))
    else:
        rows = _read('SELECT {} FROM amc_tutor_runs WHERE user_id = ? ORDER BY started_at'.format(_TUTOR_COLUMNS),
                     (user,))
    return [_tutor_run(r) for r in rows]


def start_tutor_run(user, problem_id, attempt_id, technique, reason, given, diagnosis, steps):
    """A new run on `problem_id` after the miss that is attempt `attempt_id`, at
    the idea; returns its id."""
    run_id = new_id()
    at = _now()
    _write([('INSERT INTO amc_tutor_runs (id, user_id, problem_id, attempt_id, technique, reason, given, diagnosis, '
             'steps, broken, twins, stage, outcome, started_at, updated_at) '
             'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
             (run_id, user, problem_id, attempt_id or '', technique or '', reason or '', given or '', diagnosis or '',
              json.dumps(steps), -1, '[]', 'idea', '', at, at))])
    return run_id


def save_tutor_run(user, run):
    """Write back a run's stage, marks, twins and outcome."""
    _write([('UPDATE amc_tutor_runs SET steps = ?, broken = ?, twins = ?, stage = ?, outcome = ?, updated_at = ? '
             'WHERE user_id = ? AND id = ?',
             (json.dumps(run['steps']), -1 if run['broken'] is None else int(run['broken']), json.dumps(run['twins']),
              run['stage'], run['outcome'], _now(), user, run['id']))])


# -- Sets walked one problem after another ------------------------------------
_RUN_COLUMNS ='id, kind, topic, mode, title, problems, seconds, started_at, finished_at, time_up, skipped'


def _run(row):
    problems = _json(row.get('problems'), [])
    row['problems'] = [str(p) for p in problems] if isinstance(problems, list) else []
    skipped = _json(row.get('skipped'), [])
    row['skipped'] = [str(p) for p in skipped] if isinstance(skipped, list) else []
    row['seconds'] = int(row['seconds']) if row.get('seconds') not in (None, '') else None
    row['finished_at'] = row.get('finished_at') or ''
    row['time_up'] = bool(int(row.get('time_up') or 0))
    for key in ('topic', 'mode', 'title'):
        row[key] = row.get(key) or ''
    return row


def start_set_run(user, kind, topic, mode, title, problems, seconds=None):
    """Record a set as dealt, its problems in order. Returns the run's id."""
    run_id = uuid.uuid4().hex
    _write([('INSERT INTO amc_set_runs (id, user_id, kind, topic, mode, title, problems, seconds, started_at, '
             'finished_at, time_up) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
             (run_id, user, kind, topic or '', mode or '', title or '', json.dumps(list(problems)),
              int(seconds) if seconds else None, _now(), '', 0))])
    return run_id


def set_run(user, run_id):
    rows = _read('SELECT {} FROM amc_set_runs WHERE user_id = ? AND id = ?'.format(_RUN_COLUMNS), (user, run_id))
    return _run(rows[0]) if rows else None


def set_runs(user, limit=None):
    """The account's sets, newest first."""
    sql = 'SELECT {} FROM amc_set_runs WHERE user_id = ? ORDER BY started_at DESC, rowid DESC'.format(_RUN_COLUMNS)
    if limit:
        sql += ' LIMIT {:d}'.format(int(limit))
    return [_run(r) for r in _read(sql, (user,))]


def skip_in_set_run(user, run_id, problem_id):
    """Record a problem of a set as passed over with Skip. Once per problem;
    an answer given in the set later counts instead (backend/amc/setreport.py).
    Read and written in one transaction, so two skips at once both stay."""
    con = connect()
    try:
        with con:
            rows = con.execute('SELECT skipped FROM amc_set_runs WHERE user_id = ? AND id = ?',
                               (user, run_id)).fetchall()
            if not rows:
                return False
            skipped = _json(rows[0][0], [])
            skipped = [str(p) for p in skipped] if isinstance(skipped, list) else []
            if problem_id not in skipped:
                skipped.append(problem_id)
                con.execute('UPDATE amc_set_runs SET skipped = ? WHERE user_id = ? AND id = ?',
                            (json.dumps(skipped), user, run_id))
        return True
    finally:
        con.close()


def finish_set_run(user, run_id, time_up=False):
    """Mark a set over, once: the first finish (and whether its clock ended it) stands."""
    _write([('UPDATE amc_set_runs SET finished_at = ?, time_up = ? '
             "WHERE user_id = ? AND id = ? AND (finished_at IS NULL OR finished_at = '')",
             (_now(), 1 if time_up else 0, user, run_id))])


# -- Reviews ----------------------------------------------------------------
#: A review on hold ("Too challenging?", backend/amc/reach.py) is read back
#: with this status. Stored, it is 'active' with `parked_at` set, so the
#: table's status CHECK is untouched; everything that asks for 'active' (due
#: counts, the queue, the weak-topics pool) leaves it out without being told.
PARKED = 'parked'

_REVIEW_COLUMNS = 'problem_id, stage, due, status, note, misses, added_at, updated_at, parked_at, parked_level'


def _review_row(row):
    if row.get('parked_at'):
        row['status'] = PARKED
    return row


def reviews(user):
    return [_review_row(r) for r in _read('SELECT {} FROM amc_reviews WHERE user_id = ?'.format(_REVIEW_COLUMNS),
                                          (user,))]


def review(user, problem_id):
    rows = _read('SELECT {} FROM amc_reviews WHERE user_id = ? AND problem_id = ?'.format(_REVIEW_COLUMNS),
                 (user, problem_id))
    return _review_row(rows[0]) if rows else None


def review_upsert(user, row):
    """Insert or replace one account's review row (the full row is passed).
    A row with status PARKED is stored as on hold; any other clears the hold."""
    now = _now()
    parked = row['status'] == PARKED
    return [
        ('DELETE FROM amc_reviews WHERE user_id = ? AND problem_id = ?', (user, row['problem_id'])),
        ('INSERT INTO amc_reviews (user_id, problem_id, stage, due, status, note, misses, added_at, updated_at, '
         'parked_at, parked_level) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
         (user, row['problem_id'], int(row['stage']), row['due'], 'active' if parked else row['status'],
          row.get('note') or '', int(row.get('misses') or 0), row.get('added_at') or now, now,
          (row.get('parked_at') or now) if parked else None,
          row.get('parked_level') if parked else None)),
    ]


def review_delete(user, problem_id):
    _write([('DELETE FROM amc_reviews WHERE user_id = ? AND problem_id = ?', (user, problem_id))])


def review_note(user, problem_id, note):
    _write([('UPDATE amc_reviews SET note = ?, updated_at = ? WHERE user_id = ? AND problem_id = ?',
             (note, _now(), user, problem_id))])


# -- Mocks ------------------------------------------------------------------
#: Settings' "count scores from the last" (backend/api/settings.py
#: `score_window`), in days. 'all' is a hundred years.
SCORE_WINDOWS = {'6m': 180, '1y': 365, '2y': 730, '3y': 1096, '4y': 1461, '5y': 1826, 'all': 36525}


def score_window(user):
    """How many days back this account's sittings and logged scores count
    toward its projected score: its `score_window` setting, six months by default."""
    from backend.database.connection import user_setting
    return SCORE_WINDOWS.get(user_setting(user, 'score_window') or '6m', SCORE_WINDOWS['6m'])


def mocks(user):
    """Every timed sitting and logged score, newest first. Each carries
    `window_days`, the account's score window, so the projection
    (backend/amc/mockscore.py) counts it by the account's own setting
    wherever the list is passed on to, filtered or sorted."""
    rows = _read('SELECT id, contest_id, kind, answers, score, correct, wrong, blank, seconds, note, at '
                 'FROM amc_mocks WHERE user_id = ? ORDER BY at DESC, rowid DESC', (user,))
    window = score_window(user) if rows else SCORE_WINDOWS['6m']
    for row in rows:
        row['answers'] = _json_dict(row.get('answers'))
        row['window_days'] = window
    return rows


def mock(user, mock_id):
    for row in mocks(user):
        if row['id'] == mock_id:
            return row
    return None


def mock_row(user, contest_id, kind, answers, score, correct, wrong, blank, seconds, note=''):
    mock_id = uuid.uuid4().hex
    return mock_id, (
        'INSERT INTO amc_mocks (id, user_id, contest_id, kind, answers, score, correct, wrong, blank, seconds, note, at) '
        'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        (mock_id, user, contest_id, kind, json.dumps(answers), float(score), int(correct), int(wrong),
         int(blank), int(seconds or 0), note, _now()))


def mock_delete(user, mock_id):
    # A blank's reason is keyed to the sitting, so it goes with it. (A wrong
    # answer's is keyed to its attempt, which stays, as the attempts do.)
    _write([('DELETE FROM amc_mocks WHERE user_id = ? AND id = ?', (user, mock_id)),
            ('DELETE FROM amc_miss_reasons WHERE user_id = ? AND ref LIKE ?', (user, 'mock:{}:%'.format(mock_id)))])


# -- Plan -------------------------------------------------------------------
def _json(value, fallback):
    try:
        return json.loads(value) if value else fallback
    except ValueError:
        return fallback


def _json_dict(value):
    """A stored object, or an empty one when it is damaged or something else."""
    found = _json(value, {})
    return found if isinstance(found, dict) else {}


def shape_all(rows, shape):
    """Each row shaped, without the ones that cannot be. The problem bank is
    shared, so one damaged row would otherwise break every account's pages."""
    out = []
    for row in rows:
        try:
            out.append(shape(row))
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            logger.error('skipped a damaged row (%s): %s', shape.__module__, error)
    return out


def plan(user):
    rows = _read('SELECT target, exam_date, goal_score, hours, checks, details, coach, coach_at, coach_by, '
                 'created_at, updated_at FROM amc_plans WHERE user_id = ?', (user,))
    if not rows:
        return None
    row = rows[0]
    row['checks'] = _json_dict(row.get('checks'))
    row['details'] = _json_dict(row.get('details'))
    row['coach'] = _json_dict(row.get('coach')) or None
    row['coach_at'] = row.get('coach_at') or ''
    row['coach_by'] = row.get('coach_by') or ''
    # The days marked complete, by date: what backend/amc/consistency.py reads.
    row['days_done'] = plan_days(user)
    # The weeks as they stood when they came round, which the plan carries on
    # from (backend/amc/engine.py plan_weeks), and whose plan it is, so the
    # builder can keep this week's (backend/amc/plan_view.py).
    row['kept'] = kept_weeks(user)
    # The days the student changed (rest, fill, one more set...), which the
    # builder applies over what the plan dealt (backend/amc/engine.py week_days).
    row['day_edits'] = day_edits(user)
    # The weeks whose sets the student dragged about (engine.arrange).
    row['layouts'] = layouts(user)
    row['user'] = user
    return row


def save_plan(user, target, exam_date, goal_score, hours, checks, details=None, fresh=False):
    """Write the plan's settings. The coach's plan is kept unless the contest
    changed, in which case it no longer fits and is dropped, and so are the
    weeks kept: they were another contest's topics. `fresh` is the next plan
    after one that is over: it starts today, with none of the old one's coach
    or kept weeks."""
    now = _now()
    existing = plan(user)
    created = existing['created_at'] if existing and not fresh else now
    if details is None:
        details = existing['details'] if existing else {}
    keep = existing and existing['target'] == target and not fresh
    coach = json.dumps(existing['coach']) if keep and existing['coach'] else ''
    statements = [
        ('DELETE FROM amc_plans WHERE user_id = ?', (user,)),
        ('INSERT INTO amc_plans (user_id, target, exam_date, goal_score, hours, checks, details, coach, '
         'coach_at, coach_by, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
         (user, target, exam_date, float(goal_score), int(hours), json.dumps(checks), json.dumps(details),
          coach, existing['coach_at'] if keep else '', existing['coach_by'] if keep else '', created, now)),
    ]
    if not keep:
        statements.append(('DELETE FROM amc_plan_weeks WHERE user_id = ?', (user,)))
        # Another contest's (or a finished plan's) days are not this plan's.
        statements.append(('DELETE FROM amc_plan_day_edits WHERE user_id = ?', (user,)))
        statements.append(('DELETE FROM amc_plan_layouts WHERE user_id = ?', (user,)))
    _write(statements)


def kept_weeks(user):
    """{Monday: [{'id', 'mode'}]}: each week's focus as it was kept."""
    return {r['week']: _json(r['focus'], [])
            for r in _read('SELECT week, focus FROM amc_plan_weeks WHERE user_id = ?', (user,))}


def keep_week(user, week, focus):
    """Keep the focus of the week starting `week` (its Monday) as it now
    stands, over what was kept for it before: the week's last word is what
    the week after carries on from."""
    _write([('INSERT INTO amc_plan_weeks (user_id, week, focus, kept_at) VALUES (?, ?, ?, ?) '
             'ON CONFLICT (user_id, week) DO UPDATE SET focus = excluded.focus, kept_at = excluded.kept_at',
             (user, week, json.dumps(focus), _now()))])


def plan_days(user):
    """{date: {'items', 'minutes', 'completed_at'}} for every day marked complete."""
    return {r['day']: {'items': int(r['items'] or 0), 'minutes': int(r['minutes'] or 0),
                       'completed_at': r['completed_at']}
            for r in _read('SELECT day, items, minutes, completed_at FROM amc_plan_days WHERE user_id = ?', (user,))}


def complete_day(user, day, items, minutes):
    _write([('DELETE FROM amc_plan_days WHERE user_id = ? AND day = ?', (user, day)),
            ('INSERT INTO amc_plan_days (user_id, day, items, minutes, completed_at) VALUES (?, ?, ?, ?, ?)',
             (user, day, int(items), int(minutes), _now()))])


def reopen_day(user, day):
    _write([('DELETE FROM amc_plan_days WHERE user_id = ? AND day = ?', (user, day))])


#: What a changed day can become (data/sql/amc.sql amc_plan_day_edits).
DAY_KINDS = ('', 'rest', 'study', 'fill', 'mock')


def day_edits(user):
    """{date: {'kind', 'extra'}}: the study plan days the student changed."""
    return {r['day']: {'kind': r['kind'] or '', 'extra': int(r['extra'] or 0)}
            for r in _read('SELECT day, kind, extra FROM amc_plan_day_edits WHERE user_id = ?', (user,))}


def set_day_edit(user, day, kind, extra):
    """Change one day of the plan; a day changed back to the plan's own is deleted."""
    kind = kind if kind in DAY_KINDS else ''
    statements = [('DELETE FROM amc_plan_day_edits WHERE user_id = ? AND day = ?', (user, day))]
    if kind or extra:
        statements.append(('INSERT INTO amc_plan_day_edits (user_id, day, kind, extra, updated_at) VALUES (?, ?, ?, ?, ?)',
                           (user, day, kind, int(extra), _now())))
    _write(statements)


def _layout(saved):
    """A saved week, keeping only what is the right kind of thing: one damaged
    row must not take the whole Study Plan down with it."""
    saved = saved if isinstance(saved, dict) else {}
    days, off = saved.get('days'), saved.get('off')
    return {'days': {str(d): [i for i in ids if isinstance(i, str)]
                     for d, ids in (days.items() if isinstance(days, dict) else ()) if isinstance(ids, list)},
            'off': [i for i in off if isinstance(i, str)] if isinstance(off, list) else []}


def layouts(user):
    """{Monday: {'days': {date: [set ids]}, 'off': [ids]}}: the weeks whose sets the student moved."""
    out = {}
    for r in _read('SELECT week, layout FROM amc_plan_layouts WHERE user_id = ?', (user,)):
        out[r['week']] = _layout(_json(r['layout'], {}))
    return out


def set_layout(user, week, layout):
    """Keep how the week starting `week` (its Monday) is arranged; one with nothing moved is deleted."""
    statements = [('DELETE FROM amc_plan_layouts WHERE user_id = ? AND week = ?', (user, week))]
    if layout.get('days') or layout.get('off'):
        statements.append(('INSERT INTO amc_plan_layouts (user_id, week, layout, updated_at) VALUES (?, ?, ?, ?)',
                           (user, week, json.dumps(layout), _now())))
    _write(statements)


def save_coach(user, coach, by):
    _write([('UPDATE amc_plans SET coach = ?, coach_at = ?, coach_by = ?, updated_at = ? WHERE user_id = ?',
             (json.dumps(coach), _now(), by, _now(), user))])


def delete_plan(user):
    _write([('DELETE FROM amc_plans WHERE user_id = ?', (user,)),
            ('DELETE FROM amc_plan_weeks WHERE user_id = ?', (user,)),
            ('DELETE FROM amc_plan_day_edits WHERE user_id = ?', (user,)),
            ('DELETE FROM amc_plan_layouts WHERE user_id = ?', (user,))])


# -- Sittings in progress ---------------------------------------------------
def sitting(user, contest_id):
    """The account's timed contest in progress on this paper, or None."""
    rows = _read('SELECT used, answers, flags, confidence, started_at, updated_at FROM amc_sittings '
                 'WHERE user_id = ? AND contest_id = ?', (user, contest_id))
    if not rows:
        return None
    row = rows[0]
    answers = _json(row.get('answers'), {})
    flags = _json(row.get('flags'), [])
    sure = _json(row.get('confidence'), {})
    return {
        'used': float(row.get('used') or 0),
        'answers': {str(k): str(v) for k, v in answers.items()} if isinstance(answers, dict) else {},
        'flags': sorted({int(n) for n in flags if isinstance(n, int) or str(n).isdigit()})
        if isinstance(flags, list) else [],
        'confidence': {str(k): str(v) for k, v in sure.items()} if isinstance(sure, dict) else {},
        'started_at': row.get('started_at') or '',
        'updated_at': row.get('updated_at') or '',
    }


def save_sitting(user, contest_id, used, answers, flags, confidence=None):
    """Write the sitting as it stands, keeping when it was first started."""
    now = _now()
    existing = sitting(user, contest_id)
    started = existing['started_at'] if existing and existing['started_at'] else now
    _write([
        ('DELETE FROM amc_sittings WHERE user_id = ? AND contest_id = ?', (user, contest_id)),
        ('INSERT INTO amc_sittings (user_id, contest_id, used, answers, flags, started_at, updated_at, '
         'confidence) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
         (user, contest_id, max(0.0, float(used or 0)), json.dumps(answers), json.dumps(flags), started, now,
          json.dumps(confidence or {}))),
    ])


def clear_sitting_sql(user, contest_id):
    return ('DELETE FROM amc_sittings WHERE user_id = ? AND contest_id = ?', (user, contest_id))


def clear_sitting(user, contest_id):
    _write([clear_sitting_sql(user, contest_id)])


# -- Papers unlocked before a sitting ----------------------------------------
def unlocked(user, contest_id):
    return bool(_read('SELECT 1 FROM amc_unlocks WHERE user_id = ? AND contest_id = ?', (user, contest_id)))


def set_unlocked(user, contest_id, on):
    statements = [('DELETE FROM amc_unlocks WHERE user_id = ? AND contest_id = ?', (user, contest_id))]
    if on:
        statements.append(('INSERT INTO amc_unlocks (user_id, contest_id, at) VALUES (?, ?, ?)',
                           (user, contest_id, _now())))
    _write(statements)


def write(statements):
    _write(statements)
