"""The rules: grading, the review schedule, scores, projections, the study
plan and search. Pure functions over catalog content and an account's rows
(store.py), so every rule can be tested without a database.
"""
import re
import zlib
from datetime import date, timedelta
from functools import lru_cache

from backend.amc import catalog
from backend.amc import problems as bank_of

LETTERS = 'ABCDE'

#: Days until a missed problem comes back, by stage. Passing the last one
#: marks it mastered.
INTERVALS = [3, 10, 21]

#: Default goals: the AIME qualifying score, which from the 2026-27 contests
#: is fixed at 100 on the AMC 10 and 85 on the AMC 12 (it used to move every
#: year with the score distribution), and a solid AIME score.
DEFAULT_GOALS = {'AMC 10': 100, 'AMC 12': 85, 'AIME': 7}

#: Problems answered before a projected score is shown at all.
PROJECTION_MIN = 5


# ---------------------------------------------------------------------------
# Grading and presenting problems
# ---------------------------------------------------------------------------
def normalize_answer(problem, answer):
    """The canonical form of a submitted answer, or '' for a blank."""
    text = str(answer if answer is not None else '').strip()
    if not text:
        return ''
    if problem['choices']:
        letter = text[:1].upper()
        return letter if letter in LETTERS else ''
    digits = re.sub(r'[^0-9]', '', text)
    return str(int(digits)) if digits else ''


def accepts(problem, given):
    """Whether `given` (already normalized) is right: the key's answer, or
    another one the contest accepted too (official.ALSO_ACCEPTED)."""
    return given != '' and (given == str(problem['answer']) or given in problem.get('also_accepted', ()))


def is_correct(problem, answer):
    return accepts(problem, normalize_answer(problem, answer))


def key_text(problem):
    """The answer as a key lists it: the answer itself, or "D or E" when the
    contest accepted more than one."""
    also = problem.get('also_accepted')
    return ' or '.join([str(problem['answer']), *also]) if also else problem['answer']


_SYMBOLS = {
    'le': '≤', 'leq': '≤', 'ge': '≥', 'geq': '≥', 'ne': '≠', 'neq': '≠', 'cdot': '·', 'times': '×',
    'pi': 'π', 'theta': 'θ', 'omega': 'ω', 'varphi': 'φ', 'ldots': '…', 'dots': '…', 'cdots': '⋯',
    'infty': '∞', 'circ': '°', 'sum': 'Σ', 'displaystyle': '', 'left': '', 'right': '', 'lfloor': '⌊', 'rfloor': '⌋', 'pm': '±', 'equiv': '≡', 'angle': '∠', 'triangle': '△',
}
_SUPERSCRIPT = str.maketrans('0123456789+-n', '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ')
_SUBSCRIPT = str.maketrans('0123456789+-nk', '₀₁₂₃₄₅₆₇₈₉₊₋ₙₖ')
_DIGITS = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ₀₁₂₃₄₅₆₇₈₉₊₋ₙₖ', '0123456789+-n0123456789+-nk')


_OPERATORS = {'sin', 'cos', 'tan', 'log', 'ln', 'gcd', 'lcm', 'max', 'min', 'operatorname', 'mathrm', 'bmod', 'pmod'}


@lru_cache(maxsize=16384)
def plain(text):
    """Statement text with the TeX turned into readable plain text, for search
    and one-line previews: `$n \\le 100$` reads "n ≤ 100", `x^2` reads "x²",
    `a_{10}` reads "a₁₀" and `150^{\\circ}` reads "150°".

    Remembered by its text. It is fifteen regular expressions a statement, and
    the Problems list, a problem opened from it (for its Previous and Next),
    search and the topic pages each ran it on every problem in the bank on
    every request: most of their time on the server. A statement is the same
    text every time, so its plain form is too; an edited one is a new key. The
    bound is well over the bank's few thousand statements."""
    text = text.replace('\\$', '\x00').replace('\\%', '%').replace('\\{', '\x01').replace('\\}', '\x02')
    text = re.sub(r'\\[,;:! ]', '', text)
    text = re.sub(r'\^\{?\\circ\}?', '°', text)
    text = re.sub(r'_\{([0-9nk+-]{1,4})\}', lambda m: m.group(1).translate(_SUBSCRIPT), text)
    text = re.sub(r'_([0-9nk])', lambda m: m.group(1).translate(_SUBSCRIPT), text)
    text = re.sub(r'\^\{(-?[0-9n]{1,4})\}', lambda m: m.group(1).translate(_SUPERSCRIPT), text)
    text = re.sub(r'\^([0-9n])', lambda m: m.group(1).translate(_SUPERSCRIPT), text)
    for _ in range(2):  # a fraction inside a fraction
        text = re.sub(r'\\(?:dfrac|frac|tfrac)\{([^{}]*)\}\{([^{}]*)\}', r'(\1)/(\2)', text)
    text = re.sub(r'\(([A-Za-z0-9.]+)\)/', r'\1/', text)
    text = re.sub(r'/\(([A-Za-z0-9.]+)\)', r'/\1', text)
    text = re.sub(r'\\sqrt\{([^{}]*)\}', r'√\1', text)
    text = re.sub(r'\\([a-zA-Z]+)',
                  lambda m: _SYMBOLS.get(m.group(1)) or (m.group(1) + ' ' if m.group(1) in _OPERATORS else ' '),
                  text)
    text = re.sub(r'[{}\\_$]', '', text)
    text = text.replace('\x00', '$').replace('\x01', '{').replace('\x02', '}')
    text = re.sub(r'\s+', ' ', text).strip()
    return re.sub(r'\s([,.?])', r'\1', text)


def _variant_of(source):
    """{'id', 'name', 'number'} for the bank problem a variant varies, or None."""
    if not source:
        return None
    where = catalog.sources(source)
    return {'id': source, 'name': where[0]['name'] if where else None,
            'number': where[0]['number'] if where else None}


def int_choices(problem):
    """Five answer choices for a problem answered with an integer (an AIME
    problem), shown outside a timed AIME sitting so the problem can be done
    the way an AMC problem is (Settings, `aime_choices`); None for a problem
    that has choices of its own.

    The four wrong ones are the slips an answer most often comes out as: ten
    off, half or double, the digits reversed, a tenth off, one off, a hundred
    off. They are sorted like an AMC's choices, and which of the five
    is right depends on the problem (its id), not on the answer's size."""
    if problem.get('choices') or problem.get('answer') is None:
        return None
    try:
        a = int(problem['answer'])
    except (TypeError, ValueError):
        return None
    pool = [a - 10, a + 10, a // 2, 2 * a, int(str(a)[::-1]), a - max(1, a // 10), a + max(1, a // 10),
            a - 1, a + 1, a - 100, a + 100, a + a // 2, a - 2, a + 2, a - 3, a + 3, a + 5, a - 5]
    seen, below, above = {a}, [], []
    for v in pool:
        if 0 <= v <= 999 and v not in seen:
            seen.add(v)
            (below if v < a else above).append(v)
    want = zlib.crc32(problem['id'].encode()) % 5          # how many wrong ones sit below the answer
    take_below = min(want, len(below))
    take_above = 4 - take_below
    if take_above > len(above):
        take_above = len(above)
        take_below = min(len(below), 4 - take_above)
    picked = below[:take_below] + above[:take_above]
    return [str(v) for v in sorted(picked + [a])]


def public(problem, reveal=False):
    """A problem as the client sees it. The answer and write-up only once the
    account has answered it (or asked to see it)."""
    topic = catalog.TOPIC_BY_ID[problem['topic']]
    out = {
        'id': problem['id'],
        'level': problem['level'],
        'topic': topic['id'],
        'topic_name': topic['name'],
        'category': topic['category'],
        'category_name': catalog.CATEGORY_BY_ID[topic['category']]['name'],
        'also': [{'id': t, 'name': catalog.TOPIC_BY_ID[t]['name']} for t in problem['also']],
        'technique': problem['technique'],
        'technique_name': catalog.technique_name(problem['technique']),
        'difficulty': problem['difficulty'],
        'rating': problem.get('rating'),
        'aops': problem.get('aops'),
        'statement': problem['statement'],
        'choices': problem['choices'],
        'format': 'choice' if problem['choices'] else 'integer',
        # An AIME problem's five choices for practice (`int_choices`).
        'int_choices': int_choices(problem),
        'sources': catalog.sources(problem['id']),
        'official': bool(problem.get('official')),
        'diagram': problem.get('diagram') or '',
        'aops_url': problem.get('aops_url'),
        'ai': bool(problem.get('ai')),
        # A new version of a bank problem: the one it varies, and where that one
        # appears (backend/amc/variants.py).
        'variant_of': _variant_of(problem.get('variant_of')),
        'has_solution': bool(problem.get('solution')),
    }
    if reveal:
        out.update(answer=problem['answer'], solution=problem['solution'],
                   insight=problem['insight'], trap=problem['trap'],
                   also_accepted=list(problem.get('also_accepted', ())))
    return out


# ---------------------------------------------------------------------------
# An account's history
# ---------------------------------------------------------------------------
#: Days after the try before it that an answer counts as a fresh retrieval of
#: the problem (backend/amc/smart.py `ability_points`): a review at 10 or 21
#: days, a spaced set, an accuracy set's old misses. Sooner than this the
#: solution just read is still in mind.
RETEST_DAYS = 7

#: A problem solved fewer than this many days ago is not dealt again if
#: anything else will do: its answer is still remembered, so it would be a
#: free point rather than practice (backend/amc/practice.py, the review set's
#: order). Fewer than, not "or fewer": the review schedule's own second step
#: is ten days (INTERVALS), and a review answered right at three days must not
#: be pushed back on the very day it falls due.
RECENT_SOLVE_DAYS = 10


def _day_gap(later, earlier):
    try:
        return (date.fromisoformat(str(later)[:10]) - date.fromisoformat(str(earlier)[:10])).days
    except ValueError:
        return 0


#: A problem answered (right, wrong, or its solution read) fewer than this many
#: days ago is not dealt in another set while anything else will do: the day it
#: was met and the three after it, back on the fourth. Seeing it again so soon
#: tests memory of it, not the mathematics. The review set is the exception: a
#: miss comes back there on its own schedule (INTERVALS, the first at 3 days).
ANSWERED_HOLD_DAYS = 4


def answered_recently(h, today):
    """Whether this problem's history (`history`'s row, or None) has any answer
    fewer than ANSWERED_HOLD_DAYS before `today`."""
    at = (h or {}).get('last_at')
    return bool(at) and _day_gap(today.isoformat(), at) < ANSWERED_HOLD_DAYS


def solved_recently(h, today):
    """Whether this problem's history (`history`'s row, or None) has a right
    answer fewer than RECENT_SOLVE_DAYS before `today`."""
    at = (h or {}).get('solved_at')
    return bool(at) and _day_gap(today.isoformat(), at) < RECENT_SOLVE_DAYS


def history(attempts):
    """Per problem: attempts, first result, latest result, ever solved (and
    `solved_at`, when it was last answered right), and `retest`: the latest
    answer given RETEST_DAYS or more after the try before it ({'at',
    'correct'}, or None), the evidence of what has been kept."""
    out = {}
    for row in attempts:
        pid = row['problem_id']
        h = out.get(pid)
        if h is None:
            h = out[pid] = {'attempts': 0, 'first_correct': bool(row['correct']),
                            'first_at': row['at'], 'first_seconds': int(row.get('seconds') or 0),
                            'first_source': row.get('source') or '',
                            # A first "try" with no answer in it (the solution
                            # shown before answering): not a try at all, so
                            # first-try accuracy leaves it out (`first_try`).
                            'first_blank': row.get('source') == 'reveal' or not str(row.get('answer') or '').strip(),
                            'first_set_mode': row.get('set_mode') or '',
                            'solved': False, 'solved_at': '', 'last_correct': False, 'last_at': '',
                            'seconds': 0, 'retest': None}
        elif row.get('source') != 'reveal' and _day_gap(row['at'], h['last_at']) >= RETEST_DAYS:
            h['retest'] = {'at': row['at'], 'correct': bool(row['correct']), 'source': row.get('source') or ''}
        h['attempts'] += 1
        h['solved'] = h['solved'] or bool(row['correct'])
        if row['correct']:
            h['solved_at'] = row['at']
        h['last_correct'] = bool(row['correct'])
        h['last_at'] = row['at']
        h['seconds'] += int(row.get('seconds') or 0)
    return out


def status_of(pid, hist, review_by_id):
    """'review' (in the error log), 'solved', 'missed' or 'new'."""
    rev = review_by_id.get(pid)
    if rev and rev['status'] in ('active', 'parked'):
        return 'review'
    h = hist.get(pid)
    if not h:
        return 'new'
    return 'solved' if h['solved'] else 'missed'


def streak(attempts, today):
    """Days in a row with at least one answer, ending today or yesterday."""
    days = {row['at'][:10] for row in attempts}
    cursor = today if today.isoformat() in days else today - timedelta(days=1)
    count = 0
    while cursor.isoformat() in days:
        count += 1
        cursor -= timedelta(days=1)
    return count


def projected(hist, level, today=None):
    """Expected score on a contest at `level`, from the ability model in
    backend/amc/smart.py, with the best answer-or-skip choice on each problem.

    The same number the Analytics page predicts: there is one model of the
    student, not one per page.
    """
    from backend.amc import smart
    return smart.projected(hist, level, today)


def first_try(pids, hist):
    """(answered, right first time, share) over these problems: how often the
    first answer given was right, counting only problems whose first try had
    an answer in it (a solution shown before answering is not a try). The
    share is None until one has been answered."""
    answered = right = 0
    for pid in pids:
        h = hist.get(pid)
        if h and not h.get('first_blank'):
            answered += 1
            right += 1 if h['first_correct'] else 0
    return answered, right, (round(right / answered, 3) if answered else None)


def topic_stats(hist, review_by_id):
    """Per topic: problems, attempted, solved, first-try accuracy, in review.
    `first_try` is `first_try`'s share (blanks left out); `accuracy` is the
    older measure every attempt counts toward, which the models read."""
    out = {t['id']: {'problems': 0, 'attempted': 0, 'solved': 0, 'first_right': 0, 'review': 0,
                     'answered': 0, 'answered_right': 0}
           for t in catalog.TOPICS}
    for p in bank_of.all_problems():
        for tid in [p['topic']] + p['also']:
            row = out[tid]
            row['problems'] += 1
            h = hist.get(p['id'])
            if h:
                row['attempted'] += 1
                row['solved'] += 1 if h['solved'] else 0
                row['first_right'] += 1 if h['first_correct'] else 0
                if not h.get('first_blank'):
                    row['answered'] += 1
                    row['answered_right'] += 1 if h['first_correct'] else 0
            rev = review_by_id.get(p['id'])
            if rev and rev['status'] in ('active', 'parked'):
                row['review'] += 1
    for row in out.values():
        row['accuracy'] = round(row['first_right'] / row['attempted'], 3) if row['attempted'] else None
        row['first_try'] = round(row['answered_right'] / row['answered'], 3) if row['answered'] else None
        # 0-1: the share of the topic's problems solved first time. Unseen
        # problems count as not yet in hand, so one lucky answer is not mastery.
        row['mastery'] = round(row['first_right'] / row['problems'], 3) if row['problems'] else 0
    return out


def category_stats(tstats):
    out = []
    for cat in catalog.CATEGORIES:
        rows = [tstats[t['id']] for t in catalog.TOPICS if t['category'] == cat['id']]
        attempted = sum(r['attempted'] for r in rows)
        right = sum(r['first_right'] for r in rows)
        out.append({**cat, 'problems': sum(r['problems'] for r in rows), 'attempted': attempted,
                    'solved': sum(r['solved'] for r in rows),
                    'accuracy': round(right / attempted, 3) if attempted else None})
    return out


# ---------------------------------------------------------------------------
# The review schedule
# ---------------------------------------------------------------------------
def after_answer(existing, problem_id, correct, today, manual=False):
    """The review row after an answer, or None when it does not change.

    Wrong: into the log (or back to the start of it), due in 3 days.
    Right on a due review: up a stage; past the last stage, mastered.
    Right any other time: no change — reviewing early does not count.
    On hold ("Too challenging?", backend/amc/reach.py): a miss is counted but
    keeps the hold, and a right answer changes nothing; only the student's
    level coming near releases it. "Review again" (manual) does release it.
    """
    if existing and existing['status'] == 'parked' and not manual:
        if correct:
            return None
        return {**existing, 'misses': int(existing.get('misses') or 0) + 1}
    if manual:
        if existing and existing['status'] == 'active':
            return None
        return {'problem_id': problem_id, 'stage': 0, 'due': today.isoformat(), 'status': 'active',
                'note': (existing or {}).get('note', ''), 'misses': (existing or {}).get('misses', 0),
                'added_at': (existing or {}).get('added_at')}
    if not correct:
        return {'problem_id': problem_id, 'stage': 0,
                'due': (today + timedelta(days=INTERVALS[0])).isoformat(), 'status': 'active',
                'note': (existing or {}).get('note', ''),
                'misses': int((existing or {}).get('misses') or 0) + 1,
                'added_at': (existing or {}).get('added_at')}
    if not existing or existing['status'] != 'active' or existing['due'] > today.isoformat():
        return None
    stage = int(existing['stage']) + 1
    if stage >= len(INTERVALS):
        return {**existing, 'stage': len(INTERVALS), 'status': 'mastered'}
    return {**existing, 'stage': stage, 'due': (today + timedelta(days=INTERVALS[stage])).isoformat()}


# ---------------------------------------------------------------------------
# Contests
# ---------------------------------------------------------------------------
def score_mock(mock, answers):
    """Grade a mock. `answers` maps "1".."25" to a letter/integer or ''."""
    level = mock['level']
    rows = []
    correct = wrong = blank = 0
    for number, pid in enumerate(mock['problems'], start=1):
        problem = bank_of.get(pid)
        given = normalize_answer(problem, answers.get(str(number), ''))
        if given == '':
            result = 'blank'
            blank += 1
        elif accepts(problem, given):
            result = 'correct'
            correct += 1
        else:
            result = 'wrong'
            wrong += 1
        rows.append({'number': number, 'problem_id': pid, 'given': given,
                     'answer': key_text(problem), 'result': result,
                     'topic': problem['topic'], 'difficulty': problem['difficulty']})
    score = correct if level == 'AIME' else correct * 6 + blank * 1.5
    return {'score': score, 'correct': correct, 'wrong': wrong, 'blank': blank, 'rows': rows}


def mock_report(mock, graded):
    """Where the points went: by topic, and by fifth of the paper."""
    full = 1 if mock['level'] == 'AIME' else 6
    blank_pts = 0 if mock['level'] == 'AIME' else 1.5
    by_topic = {}
    for row in graded['rows']:
        t = by_topic.setdefault(row['topic'], {'topic': row['topic'],
                                               'name': catalog.TOPIC_BY_ID[row['topic']]['name'],
                                               'total': 0, 'correct': 0, 'lost': 0})
        t['total'] += 1
        if row['result'] == 'correct':
            t['correct'] += 1
        else:
            t['lost'] += full - (blank_pts if row['result'] == 'blank' else 0)
    size = 5 if mock['level'] != 'AIME' else 3
    bands = []
    for start in range(0, len(graded['rows']), size):
        chunk = graded['rows'][start:start + size]
        lost = sum(full - (blank_pts if r['result'] == 'blank' else 0) for r in chunk if r['result'] != 'correct')
        bands.append({'label': '#{}-{}'.format(start + 1, start + len(chunk)),
                      'correct': sum(1 for r in chunk if r['result'] == 'correct'),
                      'total': len(chunk), 'lost': lost})
    topics = sorted(by_topic.values(), key=lambda t: (-t['lost'], t['name']))
    return {'topics': topics, 'bands': bands}


# ---------------------------------------------------------------------------
# The study plan
# ---------------------------------------------------------------------------
def _monday(day):
    return day - timedelta(days=day.weekday())


def plan_weeks(settings, tstats, mocks_taken, today, priorities=None, stage=None):
    """The week-by-week plan from the week it was made to the exam.

    Phases: Foundations (first ~40%), Core (~35%), Contest mode (the rest),
    and a taper in the exam's own week. Mocks come every other week from the
    start, every week in Contest mode and the last weeks, and two a week just
    before the taper (backend/amc/planning.py `mocks_in_week`).

    The weeks run from the plan's own start (`created_at`), not from today:
    laid out from today, every visit made a new plan whose first 40% was
    Foundations, so a student never left Foundations until the last few weeks.

    The focus moves on with the weeks. Each week's focus is kept as it stands
    while the week is on (`settings['kept']`, {Monday: [{'id', 'mode'}]},
    from store.kept_weeks; backend/amc/plan_view.py keeps it), and the
    schedule carries on from the weeks gone by as they ended: laid out afresh
    from each week instead, the coach's order was dealt again from the top
    every Monday and this week's focus was last week's. A week gone by that was
    never kept has no focus of its own. This week and the weeks ahead are
    worked out again from the latest results each time, as are the phase
    lengths (from how far the student now is from the goal, `stage`).

    With `priorities` (backend/amc/planning.py `analyze`), each week takes the
    topics worth the most expected points still to be had, as many as the
    student asked for (`topics_per_week`, two unless they said), a topic's value
    shrinking once scheduled so the most valuable come back spaced out; each
    carries how to train it (`mode`, from its kind of weakness). Without, the
    older rule: how often a topic appears times how much is not yet in hand.
    Each week from this one on also brings back one topic from an earlier week
    for a short spaced set (`revisit`), a different one each week.
    """
    from backend.amc import planning as _planning
    exam = date.fromisoformat(settings['exam_date'])
    level = settings['target']
    start = _monday(today)
    try:
        made = _monday(date.fromisoformat(str(settings.get('created_at') or '')[:10]))
        start = min(start, made)
    except ValueError:
        pass
    last = _monday(exam)
    count = max(1, (last - start).days // 7 + 1)
    # The week this is: the plan's focus is laid out from here on.
    now = max(0, min(count - 1, (_monday(today) - start).days // 7))

    relevant = [t for t in catalog.TOPICS if level in t['levels']]

    def priority(t):
        s = tstats[t['id']]
        known = (s['first_right'] / s['problems']) if s['problems'] else 0
        return t['weight'] * (1.05 - known)

    # The AI coach's order, when there is one, goes first: it has heard what
    # the arithmetic cannot (backend/amc/coach.py). Topics it left out follow
    # in the usual order.
    coached = (settings.get('coach') or {}).get('focus_order') or []
    # ...unless the answers since say the student has it: a topic the coach
    # put first that is now right first time 80% of the time stops leading.
    coached = [tid for tid in coached
               if not (tstats.get(tid, {}).get('attempted', 0) >= _planning.CLEARED_MIN
                       and tstats[tid]['first_right'] / tstats[tid]['attempted'] >= 0.8)]
    rows = priorities or [{**t, 'priority': priority(t)} for t in relevant]
    by_id = {r['id']: r for r in rows}

    def kept_week(week_start):
        """The focus kept for the week starting `week_start`, as rows, or None."""
        entry = (settings.get('kept') or {}).get(week_start.isoformat())
        if entry is None:
            return None
        return [{**by_id[f['id']], 'mode': f.get('mode') if f.get('mode') in _planning.MODE_LABEL else 'practice'}
                for f in entry if f.get('id') in by_id]

    # The weeks gone by as they were kept; the schedule carries on from them.
    kept = {i: kept_week(start + timedelta(days=7 * i)) for i in range(now)}
    kept = {i: focus for i, focus in kept.items() if focus}
    details = settings.get('details') or {}
    schedule = _planning.schedule(rows, count - now, per_week=topics_per_week(details), coached=coached,
                                  before=[[t['id'] for t in kept[i]] for i in sorted(kept)])
    style = drill_style(details)
    # How far the student is from the goal sets the plan's shape: far below it,
    # more weeks on skills; at it already, more under exam conditions
    # (backend/amc/planning.py SHAPES, from `starting_point`).
    shape = _planning.SHAPES.get(stage or 'unknown', _planning.SHAPES['unknown'])
    foundations = max(1, round(count * shape['foundations'])) if count >= 4 else 0
    core = max(1, round(count * shape['core'])) if count >= 3 else 0
    # About ten minutes a problem, but no more than a set of eight on each day
    # the student said they study: six hours over two days is not 36 problems.
    per_week = max(5, int(settings['hours']) * 6)
    days = (settings.get('details') or {}).get('days_per_week')
    if days:
        per_week = max(5, min(per_week, int(days) * 8))
    weekdays, minutes = study_schedule(settings)
    taken = [m['at'][:10] for m in mocks_taken]
    visits, seen = {}, {}

    weeks = []
    for i in range(count):
        week_start = start + timedelta(days=7 * i)
        if i == count - 1:
            phase = 'Taper'
        elif i < foundations:
            phase = 'Foundations'
        elif i < foundations + core:
            phase = 'Core'
        else:
            phase = 'Contest mode'
        if phase == 'Taper':
            focus, modes = [], []
        elif i in kept:
            # As it was when the week ended, trained as it was then.
            focus = kept[i]
            modes = [t['mode'] for t in focus]
        elif i < now:
            focus, modes = [], []
        else:
            focus = schedule[i - now]
            # Each return to a topic trains it a step further along, and the
            # later phases at contest pace (planning.week_mode).
            modes = [_planning.week_mode(t, phase, visits.get(t['id'], 0)) for t in focus]
        for t in focus:
            visits[t['id']] = visits.get(t['id'], 0) + 1
        # One topic from an earlier week comes back for a spaced set: the one
        # left alone longest, at least two weeks since it was last on.
        revisit = None
        if phase != 'Taper' and i >= now and focus:
            ids = {t['id'] for t in focus}
            back = [tid for tid, at in seen.items() if tid not in ids and i - at >= 2]
            if back:
                tid = min(back, key=lambda t: (seen[t], -by_id[t]['priority'], by_id[t]['name']))
                revisit = {'id': tid, 'name': by_id[tid]['name'], 'category': by_id[tid]['category'],
                           'mode': 'spaced', 'mode_label': _planning.MODE_LABEL['spaced'],
                           'mix': by_id[tid].get('mix'),
                           'reason': 'On the plan in week {}; back for a spaced review.'.format(seen[tid] + 1)}
                seen[tid] = i
        for t in focus:
            seen[t['id']] = i
        mocks = _planning.mocks_in_week(i, count, phase, len(weekdays))
        week_end = week_start + timedelta(days=6)
        sat = sum(1 for d in taken if week_start.isoformat() <= d <= week_end.isoformat())
        notes = {
            'Done': 'Gone by.',
            'Foundations': 'Learn each focus topic, then do its easier problems untimed.',
            'Core': 'Focus topics plus review. Aim for under 3 minutes on #1-15.',
            'Contest mode': '{} timed mock{}, then work on what you missed.'.format(
                'Two' if mocks == 2 else 'One', 's' if mocks == 2 else ''),
            'Taper': 'Light review only. Nothing new. Sleep well.',
        }
        weeks.append({
            'number': i + 1, 'start': week_start.isoformat(), 'end': week_end.isoformat(),
            'phase': phase, 'note': notes['Done' if i < now and not focus else phase],
            'focus': [{'id': t['id'], 'name': t['name'], 'category': t['category'],
                       'mode': mode, 'mode_label': _planning.MODE_LABEL[mode],
                       'gain': t.get('gain'), 'mix': t.get('mix'), 'reason': _reason(t)}
                      for t, mode in zip(focus, modes)],
            'revisit': revisit,
            # How its sets are drawn: one topic a set, or the week's topics shuffled together.
            'drills': style,
            'problems': 0 if phase == 'Taper' else per_week,
            'mock': mocks > 0, 'mocks': mocks, 'mocks_done': min(sat, mocks), 'sat': sat,
            'mock_done': mocks > 0 and sat >= mocks,
            'current': week_start <= today <= week_end,
            'past': week_end < today,
        })
    # Each week as seven days, sized to the time the student has a day; the
    # week's problem count is what its days hold.
    # From this week on, each day's minutes are scaled to how often the plan
    # has been kept (backend/amc/consistency.py `load`); weeks gone keep theirs.
    load = settings.get('load') or 1.0
    edits = settings.get('day_edits') or {}
    layouts = settings.get('layouts') or {}
    for w in weeks:
        day_minutes = minutes if w['past'] else max(15, int(round(minutes * load / 5.0)) * 5)
        w['days'] = week_days(w, weekdays, day_minutes, level, today, edits, layouts.get(w['start']))
        # A mock moved, added or taken off by a changed day: the week counts
        # the mocks its days now hold.
        held = sum(1 for d in w['days'] for b in d['blocks'] if b['kind'] == 'mock')
        if held != w['mocks']:
            w['mocks'], w['mock'] = held, held > 0
            w['mocks_done'] = min(w['sat'], held)
            w['mock_done'] = held > 0 and w['sat'] >= held
        # Days too short to hold it alongside the week's own sets: no revisit.
        if w['revisit'] and not any(b.get('topic') == w['revisit']['id'] for d in w['days'] for b in d['blocks']):
            w['revisit'] = None
        if w['phase'] != 'Taper':
            w['problems'] = sum(b.get('count', 0) for d in w['days'] for b in d['blocks']
                                if b['kind'] in ('practice', 'challenge'))
    _assign_papers(weeks, level, mocks_taken, settings.get('sat_papers') or set(), today)
    return weeks


# ---------------------------------------------------------------------------
# Which paper each mock is
# ---------------------------------------------------------------------------
#: The newest official papers, kept for the plan's last mocks (the double-mock
#: weeks before the taper): the closest to what the contest will be, so the
#: most telling just before it.
NEWEST_KEPT = 6


def _paper(contest_id, name, official, ready):
    if not official:
        detail = 'An AMC Guide mock, timed and graded here, as on the day.'
    elif ready:
        detail = 'An official paper, timed and graded here, as on the day.'
    else:
        detail = 'An official paper: bring it in on its page to sit it here, or sit it on paper and log your score.'
    return {'contest': contest_id, 'name': name, 'official': official, 'detail': detail,
            'to': '/contests/{}{}'.format(contest_id, '/take' if ready else '')}


def mock_papers(level, sat):
    """The papers a plan's mocks are sat on, in the order it deals them, none
    already sat or logged (`sat`, contest ids): the Step warm-up first, then
    AMC Guide mock sets and official papers taken in turn (the official ones
    oldest first), and then official papers that still have to be brought in
    or sat on paper. Returns (that queue, the NEWEST_KEPT newest official
    papers the site can grade, held out of it for the plan's last mocks)."""
    from backend.amc import official
    imported = official.imported_contests()
    past = sorted((c for c in catalog.PAST if c['level'] == level and c['id'] not in sat),
                  key=lambda c: (c['year'], c.get('season') == 'fall', c.get('paper') or ''))
    ready = [c for c in past if imported.get(c['id'], 0) >= c['count']]
    waiting = [c for c in past if c not in ready]
    ours = [_paper(m['id'], m['name'], False, True) for m in catalog.MOCKS
            if m['level'] == level and m['id'] not in sat]
    keep = ready[-NEWEST_KEPT:] if len(ready) > NEWEST_KEPT else []
    real = [_paper(c['id'], c['name'], True, True) for c in ready if c not in keep]
    queue = ours[:1]
    rest_ours = ours[1:]
    while rest_ours or real:
        if rest_ours:
            queue.append(rest_ours.pop(0))
        if real:
            queue.append(real.pop(0))
    # Still to come in: after every paper that can be sat here.
    queue += [_paper(c['id'], c['name'], True, False) for c in waiting]
    return queue, [_paper(c['id'], c['name'], True, True) for c in keep]


def _assign_papers(weeks, level, taken, sat, today):
    """Name the paper of each mock from this week on: one sat this week is the
    one sat; each still to come takes the next of `mock_papers`."""
    sat = set(sat) | {m['contest_id'] for m in taken if m.get('contest_id')}
    queue, newest = mock_papers(level, sat)
    # The newest papers take the last slots however many there are; the rest
    # are dealt in order before them.
    slots = sum(1 for w in weeks if not w['past']
                for d in w['days'] for b in d['blocks'] if b['kind'] == 'mock' and not b.get('done'))
    last = newest[-slots:] if slots else []
    queue = queue[:max(0, slots - len(last))] + last
    for w in weeks:
        if w['past']:
            continue
        this_week = [m for m in sorted(taken, key=lambda m: m['at'])
                     if w['start'] <= m['at'][:10] <= w['end'] and m.get('contest_id')]
        blocks = [b for d in w['days'] for b in d['blocks'] if b['kind'] == 'mock']
        for i, b in enumerate(blocks):
            if b.get('done') and i < len(this_week):  # sat: the paper it was
                c = this_week[i]['contest_id']
                found = catalog.MOCK_BY_ID.get(c) or catalog.PAST_BY_ID.get(c) or {}
                paper = _paper(c, found.get('name') or c, c in catalog.PAST_BY_ID, True)
                paper['to'] = '/mocks/{}'.format(this_week[i]['id']) if this_week[i].get('id') else paper['to']
            elif queue:
                paper = queue.pop(0)
            else:
                continue
            prefix = 'Timed mock {} of {}'.format(i + 1, len(blocks)) if len(blocks) > 1 else 'Timed mock'
            b.update(paper, label='{}: {}'.format(prefix, paper['name']))


# ---------------------------------------------------------------------------
# Days: each week as seven, sized to the time the student has
# ---------------------------------------------------------------------------
#: Which weekdays a student studies, by how many days a week they study
#: (Monday is 0): Saturday, Tuesday and Thursday first, so the rest days fall
#: on Friday and midweek before they reach a weekend.
STUDY_ORDER = (5, 1, 3, 6, 0, 2, 4)
WEEKDAY = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')

#: Minutes a problem takes in a plan: on the clock, and untimed (time to check).
PACE = {'AMC 10': 3, 'AMC 12': 3, 'AIME': 12}
UNTIMED_EXTRA = 2
#: How many focus topics a week holds, unless the student chose (`topics_per_week`), and the choices.
TOPICS_PER_WEEK = 2
TOPICS_RANGE = (1, 4)
#: How a week's sets are drawn (`drill_style`): each set one topic, or the
#: week's topics shuffled together in one set, unlabelled, so the student
#: has to tell which idea each problem wants, as on the day.
DRILL_STYLES = ('focused', 'mixed')
#: The most problems a mixed drill holds (backend/amc/practice.py SIZES).
MIXED_MAX = 12


def topics_per_week(details):
    """How many focus topics a week of the plan holds: the student's choice, or TOPICS_PER_WEEK."""
    try:
        n = int((details or {}).get('topics_per_week') or TOPICS_PER_WEEK)
    except (TypeError, ValueError):
        n = TOPICS_PER_WEEK
    return max(TOPICS_RANGE[0], min(TOPICS_RANGE[1], n))


def drill_style(details):
    """'focused' (each set one topic, the default) or 'mixed'."""
    style = (details or {}).get('drill_style')
    return style if style in DRILL_STYLES else DRILL_STYLES[0]


#: A challenge problem gets half as long again (backend/amc/practice.py).
CHALLENGE_PACE = 1.5
MOCK_MINUTES = {'AMC 10': 75, 'AMC 12': 75, 'AIME': 180}
#: The fewest and most problems a day's set holds; a challenge set holds up to five.
SET_RANGE = (3, 8)
CHALLENGE_MAX = 5


def study_schedule(settings):
    """(the weekdays studied, minutes on each), from the plan's hours a week
    and, if given, the weekdays chosen (`study_days`, 0 = Monday) or else days
    a week, taken in STUDY_ORDER. Without either, about an hour a day: two to six."""
    hours = max(1, int(settings.get('hours') or 1))
    details = settings.get('details') or {}
    chosen = sorted({int(d) for d in details.get('study_days') or [] if str(d).isdigit() and 0 <= int(d) <= 6})
    if chosen:
        days = chosen
    else:
        given = details.get('days_per_week')
        n = max(1, min(7, int(given) if given else min(6, max(2, hours))))
        days = sorted(STUDY_ORDER[:n])
    minutes = max(15, int(round(hours * 60 / len(days) / 5.0)) * 5)
    return tuple(days), minutes


def _fit(minutes, per, top):
    """How many problems at `per` minutes fit in `minutes`, within SET_RANGE and `top`."""
    return max(SET_RANGE[0], min(top, int(minutes // per)))


def _set_block(topic, mode, n, per, kind='practice'):
    tid, name = topic['id'], topic['name']
    timed = mode in ('timed', 'challenge')
    if kind == 'challenge':
        label, detail = 'Challenge set: ' + name, '{} harder problems, {:g} minutes each on the clock.'.format(n, per)
    else:
        label = '{}: {}'.format(SET_TITLE.get(mode, 'Practice set'), name)
        detail = '{} problems, {}.'.format(n, '{:g} minutes each, on one clock'.format(per) if timed else {
            'learn': 'easiest first, no clock', 'accuracy': 'no clock, check each answer',
            'mixed': 'topic hidden', 'spaced': 'ones you have seen before'}.get(mode, 'no clock'))
    levels = sorted({c['level'] for c in (topic.get('mix') or []) if c.get('share')})
    if levels and kind != 'challenge':
        detail = detail[:-1] + ', ' + ('level {}'.format(levels[0]) if len(levels) == 1
                                       else 'levels {}–{}'.format(levels[0], levels[-1])) + '.'
    if topic.get('reason'):
        detail += ' ' + topic['reason']
    return {'kind': kind, 'label': label, 'detail': detail, 'minutes': int(round(n * per)), 'count': n,
            'mode': mode, 'topic': tid, 'name': name, 'to': '/practice/{}?mode={}&n={}'.format(tid, mode, n)}


def _and(names):
    """'A', 'A and B', 'A, B and C'."""
    return names[0] if len(names) == 1 else '{} and {}'.format(', '.join(names[:-1]), names[-1])


def _mixed_block(topics, mode, n, per):
    """One set drawn from all of `topics` at once, shuffled together with the
    topic names hidden (backend/amc/practice.py `build_mixed`), in `mode`."""
    from backend.amc import practice
    ids, names = [t['id'] for t in topics], [t['name'] for t in topics]
    timed = mode == 'timed'
    detail = '{} problems from {}, shuffled together, names hidden: decide which idea each one wants. {}.'.format(
        n, _and(names), '{:g} minutes each, on one clock'.format(per) if timed else 'No clock')
    return {'kind': 'practice', 'label': 'Mixed drill: ' + _and(names), 'detail': detail,
            'minutes': int(round(n * per)), 'count': n, 'mode': mode, 'topic': practice.mix_id(ids),
            'topics': ids, 'name': ' + '.join(names),
            'to': '/practice/{}?mode={}&n={}'.format(practice.mix_id(ids), mode, n)}


#: A revisit set: a topic from an earlier week, back for a few spaced
#: problems, taking about this share of the day's time after its review set.
REVISIT_SHARE = 0.35
REVISIT_MAX = 5


def _study_day(week, minutes, k, level, challenge, mock_here, read, revisit=None):
    """What one study day holds, in order, within `minutes`.

    A mock day is the mock and going over it. The taper is light reading and
    review. Otherwise: a short review set, then a set in one of the week's
    focus topics (they take turns down the week), its key ideas first while
    it is still being learned, and a second set in the next topic if the
    time runs to it. A week of mixed drills (`week['drills']`) has one set
    from all its topics at once in place of the two, as long as it has more
    than one topic. One day a week the set is a challenge set: fewer, harder
    problems on a longer clock. On the day with the week's `revisit` topic, a
    short spaced set in it takes the second set's place, when the day has
    room for both."""
    pace = PACE.get(level, 3)
    if mock_here:
        mock = MOCK_MINUTES.get(level, 75)
        blocks = [{'kind': 'mock', 'label': 'Timed mock: a full {}'.format(level),
                   'detail': 'One sitting, on the clock, as on the day.', 'minutes': mock, 'to': '/mock-contests'}]
        if minutes - mock >= 15:
            blocks.append({'kind': 'review', 'label': 'Go over the mock',
                           'detail': 'Each problem you missed or guessed, with its solution.',
                           'minutes': min(30, minutes - mock), 'to': '/review'})
        return blocks
    if week['phase'] == 'Taper':
        blocks = [{'kind': 'read', 'label': 'Skim the key ideas', 'detail': 'A quick read, nothing new.',
                   'minutes': min(20, minutes), 'to': '/topics'}]
        if minutes >= 30:
            blocks.append({'kind': 'review', 'label': 'Review set', 'detail': 'A few problems you missed, for a fresh try.',
                           'minutes': min(15, minutes - 20), 'count': max(2, min(15, minutes - 20) // pace),
                           'to': '/review?start=1'})
        return blocks
    blocks, left = [], minutes
    if minutes >= 30:
        review = max(5, min(15, minutes // 4) // 5 * 5)
        blocks.append({'kind': 'review', 'label': 'Review set', 'detail': 'Problems you missed, back for a fresh try.',
                       'minutes': review, 'count': max(2, review // pace), 'to': '/review?start=1'})
        left -= review
    focus = week['focus']
    if not focus:
        n = _fit(left, pace + UNTIMED_EXTRA, SET_RANGE[1])
        blocks.append({'kind': 'practice', 'label': 'Practice set', 'detail': '{} problems at your level.'.format(n),
                       'minutes': n * (pace + UNTIMED_EXTRA), 'count': n, 'to': '/problems'})
        return blocks
    topic = focus[k % len(focus)]
    back = None
    per_back = pace + UNTIMED_EXTRA
    if revisit and not challenge and left - (10 if read else 0) >= 2 * SET_RANGE[0] * per_back:
        n = max(SET_RANGE[0], min(REVISIT_MAX, int(left * REVISIT_SHARE // per_back)))
        back = _set_block(revisit, 'spaced', n, per_back)
        left -= back['minutes']
    mixed = week.get('drills') == 'mixed' and len(focus) > 1
    if challenge:
        per = pace * CHALLENGE_PACE
        block = _set_block(topic, 'challenge', _fit(left, per, CHALLENGE_MAX), per, 'challenge')
    elif mixed:
        if read:
            blocks.append({'kind': 'read', 'label': 'Read the key ideas: ' + topic['name'],
                           'detail': 'The topic page: its ideas and worked examples.', 'minutes': 10,
                           'topic': topic['id'], 'name': topic['name'], 'to': '/topics/' + topic['id']})
            left -= 10
        # The day's topic sets the pace: learned, practised or timed together.
        mode = topic.get('mode', 'practice')
        mode = mode if mode in ('learn', 'timed') else 'practice'
        per = pace if mode == 'timed' else pace + UNTIMED_EXTRA
        block = _mixed_block(focus, mode, max(len(focus), _fit(left, per, MIXED_MAX)), per)
    else:
        mode = topic.get('mode', 'practice')
        if read:
            blocks.append({'kind': 'read', 'label': 'Read the key ideas: ' + topic['name'],
                           'detail': 'The topic page: its ideas and worked examples.', 'minutes': 10,
                           'topic': topic['id'], 'name': topic['name'], 'to': '/topics/' + topic['id']})
            left -= 10
        per = pace if mode == 'timed' else pace + UNTIMED_EXTRA
        block = _set_block(topic, mode, _fit(left, per, SET_RANGE[1]), per)
    blocks.append(block)
    left -= block['minutes']
    if back:
        blocks.append(back)
    elif len(focus) > 1 and not mixed:
        other = focus[(k + 1) % len(focus)]
        mode = other.get('mode', 'practice')
        per = pace if mode == 'timed' else pace + UNTIMED_EXTRA
        if left >= SET_RANGE[0] * per:
            blocks.append(_set_block(other, mode, _fit(left, per, SET_RANGE[1]), per))
    return blocks


def mock_days(week, weekdays):
    """The weekdays (Monday 0) a week's mocks fall on, in order: the last
    weekend study day (else the last study day), and a second mock, when the
    week has two, about three days before it."""
    studied = [d for d in range(7) if d in weekdays]
    count = week.get('mocks', 1 if week.get('mock') else 0)
    if not count or not studied:
        return []
    weekend = [d for d in studied if d >= 5]
    main = (weekend or studied)[-1]
    others = [d for d in studied if d != main]
    if count < 2 or not others:
        return [main]
    return sorted([main, min(others, key=lambda d: (abs(d - (main - 3)), d))])


#: A filled-up day holds about this many times the usual day's minutes, up to FILL_MAX.
FILL = 2.0
FILL_MAX = 180
#: How many sets a day can be given beyond the plan's, or taken off it.
EXTRA_MAX = 3
#: An added set's size: a short one, on top of what the day already holds.
EXTRA_SET = 5


def _extra_set(week, k, i, level):
    """The `i`-th set added to a day beyond the plan's: the week's focus topics
    in turn, starting with the one the day did not have, in each one's mode."""
    pace = PACE.get(level, 3)
    focus = week['focus']
    if not focus:
        per = pace + UNTIMED_EXTRA
        return {'kind': 'practice', 'label': 'Practice set', 'detail': '{} problems at your level.'.format(EXTRA_SET),
                'minutes': EXTRA_SET * per, 'count': EXTRA_SET, 'to': '/problems', 'added': True}
    topic = focus[(k + 1 + i) % len(focus)]
    mode = topic.get('mode', 'practice')
    if mode == 'challenge':
        mode = 'practice'
    per = pace if mode == 'timed' else pace + UNTIMED_EXTRA
    return {**_set_block(topic, mode, EXTRA_SET, per), 'added': True}


def _apply_extra(blocks, week, k, level, extra):
    """The day's blocks with `extra` sets added (or, below zero, its last sets
    taken off, never the day's only block or its mock)."""
    if extra > 0:
        return blocks + [_extra_set(week, k, i, level) for i in range(extra)]
    out = list(blocks)
    for _ in range(-extra):
        removable = [i for i, b in enumerate(out) if b['kind'] != 'mock']
        if len(out) <= 1 or not removable:
            break
        out.pop(removable[-1])
    return out


def _name_blocks(iso, blocks):
    """Give each of a day's blocks its `id`: the day it was dealt on and its
    key on the Today list ('practice', then 'practice-2'). The topic in it may
    change as answers come in; the place in the week it was moved to stays."""
    seen = {}
    for b in blocks:
        kind = 'formulas' if b['kind'] == 'read' and not b['to'].startswith('/topics/') else b['kind']
        seen[kind] = seen.get(kind, 0) + 1
        b['id'] = '{}:{}{}'.format(iso, kind, '' if seen[kind] == 1 else '-{}'.format(seen[kind]))


def arrange(days, layout):
    """Put a week's blocks where the student dragged them. `layout` is
    {'days': {date: [ids]}, 'off': [ids]} (store.layouts): each day it lists
    holds those blocks in that order, then any of its own not listed
    anywhere; a block the plan no longer deals is passed over."""
    layout = layout or {}
    order, off = layout.get('days') or {}, set(layout.get('off') or ())
    blocks = {b['id']: b for d in days for b in d['blocks'] if b['id'] not in off}
    dealt = {d['date']: [b['id'] for b in d['blocks']] for d in days}
    placed = {}
    for d in days:
        for i in order.get(d['date']) or ():
            if i in blocks and i not in placed:
                placed[i] = d['date']
    for d in days:
        ids = [i for i in dict.fromkeys(order.get(d['date']) or ()) if placed.get(i) == d['date']]
        ids += [i for i in dealt[d['date']] if i in blocks and i not in placed]
        d['blocks'] = [blocks[i] for i in ids]
        d['rest'] = not ids
        # A day with every set moved off it: a rest day until one comes back.
        d['emptied'] = bool(dealt[d['date']]) and not ids
        if ids != dealt[d['date']]:
            edit = d['edit'] or {'kind': '', 'extra': 0}
            if not ids:
                edit = {'kind': '', 'extra': 0}         # its sets went elsewhere: nothing left to say of them
            d['edit'] = {**edit, 'kind': '' if edit['kind'] == 'rest' and ids else edit['kind'], 'moved': True}


def _copy_layout(layout):
    layout = layout or {}
    return {'days': {d: list(ids) for d, ids in (layout.get('days') or {}).items()},
            'off': list(layout.get('off') or ())}


def _ids(day):
    return [b['id'] for b in day['blocks']]


def move_block(days, layout, block, to, index):
    """The week's layout with `block` (an id) at `index` of the day `to`."""
    layout = _copy_layout(layout)
    for d in days:
        if block in _ids(d):
            layout['days'][d['date']] = [i for i in _ids(d) if i != block]
    target = next(d for d in days if d['date'] == to)
    ids = [i for i in _ids(target) if i != block]
    ids.insert(max(0, min(len(ids), index)), block)
    layout['days'][to] = ids
    return layout


def swap_days(days, layout, one, other):
    """The week's layout with everything on the days `one` and `other` (dates)
    trading places: a rest day swapped with a study day moves the rest."""
    layout = _copy_layout(layout)
    held = {d['date']: _ids(d) for d in days}
    layout['days'][one], layout['days'][other] = held[other], held[one]
    return layout


def take_off(days, layout, date_iso, blocks):
    """The week's layout with `blocks` (ids) of the day `date_iso` taken off the plan."""
    layout = _copy_layout(layout)
    day = next(d for d in days if d['date'] == date_iso)
    layout['days'][date_iso] = [i for i in _ids(day) if i not in blocks]
    layout['off'] += [i for i in blocks if i not in layout['off']]
    return layout


def rest_day(days, layout, date_iso, today):
    """The week's layout with the day `date_iso` empty: its mock moves to the
    nearest study day still to come (a later one first), the rest come off."""
    day = next(d for d in days if d['date'] == date_iso)
    layout = take_off(days, layout, date_iso, [b['id'] for b in day['blocks'] if b['kind'] != 'mock'])
    open_days = [d for d in days if d['date'] != date_iso and d['date'] >= today.isoformat()]
    for b in [b for b in day['blocks'] if b['kind'] == 'mock']:
        to = min(open_days, default=None, key=lambda d: (
            d['rest'], any(x['kind'] == 'mock' for x in d['blocks']), d['date'] < date_iso, d['date']))
        layout['days'][date_iso].remove(b['id'])
        if to is None:
            layout['off'].append(b['id'])
        else:
            layout['days'].setdefault(to['date'], _ids(to)).insert(0, b['id'])
    return layout


def settle_day(layout, date_iso):
    """The week's layout with the day `date_iso` as the plan deals it: what was
    moved onto it goes back to its own day, and what was moved off it comes back."""
    layout = _copy_layout(layout)
    layout['days'].pop(date_iso, None)
    own = date_iso + ':'
    layout['days'] = {d: [i for i in ids if not i.startswith(own)] for d, ids in layout['days'].items()}
    layout['off'] = [i for i in layout['off'] if not i.startswith(own)]
    return layout


def week_days(week, weekdays, minutes, level, today, edits=None, layout=None):
    """The week's seven days: {'date', 'weekday', 'rest', 'minutes', 'blocks',
    'today', 'past', 'edit', 'planned_rest'}.

    The mocks go where `mock_days` puts them, the challenge set on the last
    study day before the last mock, and the week's revisit set (a topic from an
    earlier week) on one of the other days, a different weekday each week.

    `edits` ({date: {'kind', 'extra'}}, store.day_edits) are the days the
    student changed. A day made a rest day is one; a rest day made a study
    day ('study') or a full one ('fill': about twice the minutes, topped up
    with sets) is studied; a day made a mock day ('mock') has one of the
    week's mocks, and a day made a normal study day ('study' or 'fill') never
    does, so a mock moved off its day goes to another study day. `extra` adds
    sets on top, or takes the last ones off. `layout` is how the student
    dragged the week's sets about (`arrange`)."""
    edits = edits or {}
    start = date.fromisoformat(week['start'])
    dates = [(start + timedelta(days=d)).isoformat() for d in range(7)]
    edit_of = {d: edits.get(dates[d]) or {} for d in range(7)}
    kind_of = {d: edit_of[d].get('kind') or '' for d in range(7)}
    studied = [d for d in range(7)
               if (d in weekdays and kind_of[d] != 'rest') or kind_of[d] in ('study', 'fill', 'mock')]
    forced = [d for d in studied if kind_of[d] == 'mock']
    count = week.get('mocks', 1 if week.get('mock') else 0)
    # The plan's mocks fall on study days the student did not make normal days;
    # a mock day they chose counts as one of them.
    free = [d for d in studied if kind_of[d] not in ('study', 'fill', 'mock')]
    planned = mock_days({**week, 'mocks': max(0, count - len(forced))}, free) if count > len(forced) else []
    mocks_on = sorted(set(planned) | set(forced))
    rest_of = [d for d in studied if d not in mocks_on]
    challenge_day = rest_of[-1] if len(rest_of) >= 2 and week['phase'] != 'Taper' else None
    open_days = [d for d in rest_of if d != challenge_day]
    revisit_day = open_days[week['number'] % len(open_days)] if week.get('revisit') and open_days else None
    sat = week.get('sat', week.get('mocks_done', 1 if week.get('mock_done') else 0))
    days, k, met = [], 0, set()
    for d in range(7):
        day = start + timedelta(days=d)
        edit = edit_of[d]
        entry = {'date': dates[d], 'weekday': WEEKDAY[d], 'rest': d not in studied,
                 'today': day == today, 'past': day < today, 'blocks': [],
                 'planned_rest': d not in weekdays,
                 'edit': {'kind': edit.get('kind') or '', 'extra': int(edit.get('extra') or 0)} if edit else None}
        if d in studied:
            topic = week['focus'][k % len(week['focus'])] if week['focus'] else None
            read = bool(topic) and topic.get('mode') == 'learn' and topic['id'] not in met
            full = kind_of[d] == 'fill'
            day_minutes = min(FILL_MAX, int(round(minutes * FILL))) if full else minutes
            blocks = _study_day(week, day_minutes, k, level, d == challenge_day, d in mocks_on, read,
                                week.get('revisit') if d == revisit_day else None)
            if full and d not in mocks_on:
                # A full day: sets on top of the day's own until its time is used.
                i = 0
                while i < 2 * EXTRA_MAX and day_minutes - sum(b['minutes'] for b in blocks) >= \
                        EXTRA_SET * PACE.get(level, 3):
                    blocks.append(_extra_set(week, k, i, level))
                    i += 1
            entry['blocks'] = _apply_extra(blocks, week, k, level, int(edit.get('extra') or 0))
            if topic and d not in mocks_on:
                met.add(topic['id'])
                k += 1
        elif (edit.get('extra') or 0) > 0:
            # Sets added to a day off that holds one moved onto it.
            entry['blocks'] = _apply_extra([], week, k, level, int(edit['extra']))
        _name_blocks(dates[d], entry['blocks'])
        days.append(entry)
    arrange(days, layout)
    held = 0
    for entry in days:
        for b in entry['blocks']:
            if b['kind'] == 'mock':
                # The week's first mock is done once one is sat, the second once two are.
                b['done'] = sat > held
                held += 1
        entry['minutes'] = sum(b['minutes'] for b in entry['blocks'])
    return days


def _practice_label(focus, daily):
    """Today's practice for a focus topic, trained the way its weakness wants,
    at the difficulty its mix prescribes (backend/amc/planning.py)."""
    label, to = _practice_kind(focus, daily)
    mix = focus.get('mix')
    if mix:
        from backend.amc import planning
        split = planning.split_count(mix, daily)
        label += ': ' + ', '.join('{} at level {}'.format(c['count'], c['level']) for c in split)
    # The day's practice is the topic's own handpicked set of eight, in this
    # mode, all from the one topic (backend/amc/practice.py).
    mode = focus.get('mode', 'practice')
    to = '/practice/{}?mode={}'.format(focus['id'], mode)
    return label, to


def _practice_kind(focus, daily):
    name, tid = focus['name'], focus['id']
    mode = focus.get('mode', 'practice')
    if mode == 'learn':
        return ('Solve {} introductory {} problems, untimed, easiest first'.format(daily, name),
                '/problems?topic={}&sort=difficulty'.format(tid))
    if mode == 'accuracy':
        return ('Accuracy drill: {} {} problems, untimed, check each answer before submitting'.format(daily, name),
                '/problems?topic=' + tid)
    if mode == 'timed':
        return ('Timed set: {} {} problems, 3 minutes each'.format(daily, name), '/problems?topic=' + tid)
    if mode == 'mixed':
        return ('Mixed set: {} {} problems of every kind, topic hidden; name the technique first'.format(
            daily, name), '/problems?topic=' + tid)
    if mode == 'spaced':
        return ('Revisit {} {} problems you have solved before'.format(daily, name), '/problems?topic={}&status=solved'.format(tid))
    return 'Solve {} problems in {}'.format(daily, name), '/problems?topic=' + tid


#: Reviews come in sets: one set of this many a day, weakest topics first.
#: A backlog of hundreds is worked down a set at a time, never all at once.
#: An account can pick another size from REVIEW_SET_SIZES (Settings, "Review
#: set size"); this is the default and what an account that never chose gets.
REVIEW_SET = 12
REVIEW_SET_SIZES = (6, 8, 12, 16, 20)

#: What each kind of practice set is called on the Today list.
SET_TITLE = {'learn': 'Learning set', 'accuracy': 'Accuracy set', 'timed': 'Timed set', 'mixed': 'Mixed set',
             'spaced': 'Revisit set', 'practice': 'Practice set'}


def _reason(t):
    """Why a focus topic is on the plan, in a few words, from its priority row."""
    f = t.get('factors') or {}
    if f.get('mock_lost'):
        return 'You lost {:g} points here in recent mocks.'.format(f['mock_lost'])
    if f.get('answered'):
        return '{} of {} right on the first try so far.'.format(f.get('right', 0), f['answered'])
    if t.get('id'):
        return 'Not tried yet, and it comes up on most papers.' if (t.get('weight') or 0) >= 3 else 'Not tried yet.'
    return ''


def _set_detail(focus, daily):
    """The practice set's size, pace and difficulty, in one line."""
    mode = focus.get('mode', 'practice')
    bits = ['{} problems'.format(daily)]
    bits.append({'timed': '3 minutes each', 'learn': 'easiest first, no clock', 'accuracy': 'no clock, check each answer',
                 'mixed': 'topic hidden', 'spaced': 'ones you have seen before'}.get(mode, 'no clock'))
    levels = sorted({c['level'] for c in (focus.get('mix') or []) if c.get('share')})
    if levels:
        bits.append('level {}'.format(levels[0]) if len(levels) == 1 else 'levels {}–{}'.format(levels[0], levels[-1]))
    return ', '.join(bits).capitalize() + '.'


def today_items(settings, weeks, due_count, today, checks, practiced_today, reviewed_today=0, review_set=REVIEW_SET):
    """The checklist for today, from the current week of the plan.

    Each item is {'key', 'label', 'detail', 'minutes', 'to', 'done'} and, when
    it can be counted, 'progress' and 'goal'. `practiced_today` is the set of
    problem ids practised today; `reviewed_today` how many reviews were
    answered today. Reviews are one set of `review_set` (the account's review
    set size), not the whole backlog."""
    week = next((w for w in weeks if w['current']), weeks[0] if weeks else None)
    day = next((d for d in (week or {}).get('days') or [] if d['date'] == today.isoformat()), None)
    if day is not None:
        return _day_items(settings, week, day, due_count, today, checks, practiced_today, reviewed_today, review_set)
    level = settings['target']
    # One handpicked set of eight a day (backend/amc/practice.py SIZE).
    daily = 8 if week and week['problems'] else 0
    ticked = set(checks.get(today.isoformat(), []))
    pace = 12 if level == 'AIME' else 3
    items = []
    if due_count or reviewed_today:
        goal = min(review_set, due_count + reviewed_today)
        left = due_count + reviewed_today - goal
        items.append({'key': 'review', 'label': 'Review set: {} problem{} you missed'.format(goal, '' if goal == 1 else 's'),
                      'detail': ('Weakest topics first. One set a day is enough; the rest wait for later sets.'
                                 if left else 'Each one back for a fresh try.'),
                      'minutes': goal * pace, 'to': '/review?start=1', 'auto': False,
                      'progress': min(reviewed_today, goal), 'goal': goal})
    if week and week['focus']:
        focus = week['focus'][0]
        mode = focus.get('mode', 'practice')
        # Theory first only for a topic still being learned.
        if mode == 'learn':
            items.append({'key': 'read', 'label': 'Read the key ideas: {}'.format(focus['name']),
                          'detail': 'The topic page has the ideas and worked examples. About 10 minutes.',
                          'minutes': 10, 'to': '/topics/' + focus['id'], 'auto': False})
        done = sum(1 for pid in practiced_today
                   if bank_of.get(pid) and focus['id'] in [bank_of.get(pid)['topic']] + bank_of.get(pid)['also'])
        _, to = _practice_label(focus, daily)
        reason = focus.get('reason') or ''
        items.append({'key': 'practice', 'label': '{}: {}'.format(SET_TITLE.get(mode, 'Practice set'), focus['name']),
                      'detail': _set_detail(focus, daily) + (' ' + reason if reason else ''),
                      'minutes': daily * (pace if mode == 'timed' else pace + 2), 'to': to, 'auto': False,
                      'mode': mode, 'progress': min(done, daily), 'goal': daily})
    if week and week['mock'] and not week['mock_done']:
        minutes = 180 if level == 'AIME' else 75
        items.append({'key': 'mock', 'label': 'Timed mock: this week’s {}'.format(level),
                      'detail': 'In one sitting, on the clock. Your projected score comes from mocks.',
                      'minutes': minutes, 'to': '/mock-contests', 'auto': False})
    if week and week['phase'] == 'Taper':
        items.append({'key': 'formulas', 'label': 'Skim the key ideas for each topic',
                      'detail': 'A quick read, nothing new. Rest counts this week.', 'minutes': 20,
                      'to': '/topics', 'auto': False})
    _mark_done(items, ticked)
    return items


#: How an item unticked by hand is kept in a day's checks: its key with this in
#: front, so an item whose progress is met (a set's problems all answered) can
#: still be unticked, and stays unticked until ticked again.
UNTICKED = '!'


def _mark_done(items, ticked):
    """Each item's `done`: ticked by hand, or its progress met and not unticked by hand."""
    for item in items:
        met = 'goal' in item and item['goal'] > 0 and item['progress'] >= item['goal']
        item['done'] = item['key'] in ticked or (met and UNTICKED + item['key'] not in ticked)


def tick(keys, key, done):
    """`keys` (a day's checks) with `key` ticked or unticked by hand."""
    keys = set(keys)
    keys.discard(key)
    keys.discard(UNTICKED + key)
    keys.add(key if done else UNTICKED + key)
    return sorted(keys)


def _day_items(settings, week, day, due_count, today, checks, practiced_today, reviewed_today, review_set=REVIEW_SET):
    """Today's checklist from today's day of the plan (`week_days`): its blocks,
    with what has been done of each. A rest day has nothing on it but a
    review set when one is due; a mock not yet sat this week stays on."""
    level = settings['target']
    pace = PACE.get(level, 3)
    ticked = set(checks.get(today.isoformat(), []))
    items = []

    def key(b):
        """The item's key, which its tick is kept under: the same wherever on
        the day the block is moved, and its own for one moved here."""
        dealt, name = b['id'].split(':', 1)
        return name if dealt == day['date'] else '{}@{}'.format(name, dealt)

    def review_item(planned, name='review'):
        goal = min(review_set, due_count + reviewed_today)
        if not goal:
            return None
        left = due_count + reviewed_today - goal
        return {'key': name, 'label': 'Review set: {} problem{} you missed'.format(goal, '' if goal == 1 else 's'),
                'detail': ('Weakest topics first. One set a day is enough; the rest wait for later sets.'
                           if left else 'Each one back for a fresh try.'),
                'minutes': planned or goal * pace, 'to': '/review?start=1', 'auto': False,
                'progress': min(reviewed_today, goal), 'goal': goal}

    blocks = day['blocks']
    if day['rest'] and due_count:
        item = review_item(None)
        if item:
            items.append(item)
    for b in blocks:
        if b['kind'] == 'review' and b['to'].startswith('/review?'):
            item = review_item(b['minutes'], key(b))
            if item:
                items.append(item)
        elif b['kind'] == 'review':
            items.append({'key': key(b), 'label': b['label'], 'detail': b['detail'], 'minutes': b['minutes'],
                          'to': b['to'], 'auto': False})
        elif b['kind'] in ('practice', 'challenge'):
            # A mixed drill counts a problem in any of its topics.
            topics = set(b.get('topics') or [b.get('topic')]) - {None}
            done = sum(1 for pid in practiced_today
                       if bank_of.get(pid) and topics & set([bank_of.get(pid)['topic']] + bank_of.get(pid)['also']))
            items.append({'key': key(b), 'label': b['label'], 'detail': b['detail'], 'minutes': b['minutes'],
                          'to': b['to'], 'auto': False, 'mode': b.get('mode', 'practice'),
                          'progress': min(done, b['count']), 'goal': b['count']})
        elif b['kind'] == 'mock':
            items.append({'key': key(b), 'label': b['label'],
                          'detail': b['detail'], 'minutes': b['minutes'], 'to': b['to'], 'auto': False})
        else:
            items.append({'key': key(b), 'label': b['label'],
                          'detail': b['detail'], 'minutes': b['minutes'], 'to': b['to'], 'auto': False})
    # This week's mocks: one whose day has gone by unsat is still on, until it is.
    on = [d['date'] for d in week.get('days') or [] if any(b['kind'] == 'mock' for b in d['blocks'])]
    sat = week.get('mocks_done', 1 if week.get('mock_done') else 0)
    if sat < sum(1 for d in on if d < day['date']) and not any(i['key'].startswith('mock') for i in items):
        items.append({'key': 'mock', 'label': 'Timed mock: this week’s {}'.format(level),
                      'detail': 'Still to sit this week. One sitting, on the clock.',
                      'minutes': MOCK_MINUTES.get(level, 75), 'to': '/mock-contests', 'auto': False})
    _mark_done(items, ticked)
    # A mock sat is done: it cannot be unsat. Today's is done once as many are
    # sat as the week has had mock days so far, today's included.
    due = max(1, sum(1 for d in on if d <= day['date']))
    for item in items:
        if item['key'].startswith('mock') and sat >= due:
            item['done'] = True
    return items


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
PAGES = [
    {'name': 'Dashboard', 'to': '/dashboard', 'words': 'home overview progress score'},
    {'name': 'Review', 'to': '/review', 'words': 'error log mistakes spaced repetition due'},
    {'name': 'Problems', 'to': '/problems', 'words': 'practice problem bank drill'},
    {'name': 'Topics', 'to': '/topics', 'words': 'topics algebra geometry number theory counting probability'},
    {'name': 'Guide', 'to': '/guide', 'words': 'guide algebra outline levels learn lessons subtopics techniques order'},
    {'name': 'Mock Contests', 'to': '/mock-contests', 'words': 'mock contests practice test exam timed sets amc 10 amc 12 aime'},
    {'name': 'Past Contests', 'to': '/contests', 'words': 'contests past papers official exam amc aime'},
    {'name': 'Study Plan', 'to': '/study-plan', 'words': 'study plan schedule weeks calendar goal'},
    {'name': 'Score Plan', 'to': '/score-plan', 'words': 'score plan strategy guess guessing blank skip cutoff qualify points paper'},
    {'name': 'Techniques', 'to': '/techniques', 'words': 'techniques formulas formula sheet equations identities tricks theorems cheat sheet reference'},
    {'name': 'Settings', 'to': '/settings', 'words': 'settings account preferences theme'},
    {'name': 'Posts', 'to': '/posts', 'words': 'posts post write share problem test answer key'},
]


def _tokens(text):
    return [t for t in re.split(r'[^a-z0-9]+', text.lower()) if t]


def _score(query_tokens, haystack, title=''):
    """Points for a row matching every token: 3 a token in its title, 2 at the
    start of a word, 1 anywhere; 0 when any token is missing. `haystack` and
    `title` are lower case already when they come from the problem index."""
    hay = haystack.lower()
    head = title.lower()
    points = 0
    for tok in query_tokens:
        if tok in head:
            points += 3
        elif tok in hay:
            points += 2 if _word_start(tok).search(hay) else 1
        else:
            return 0
    return points


_WORD_START = {}


def _word_start(tok):
    """A pattern for `tok` at the start of a word, compiled once per token, not per problem."""
    pattern = _WORD_START.get(tok)
    if pattern is None:
        if len(_WORD_START) > 512:
            _WORD_START.clear()
        pattern = _WORD_START[tok] = re.compile(r'\b' + re.escape(tok))
    return pattern


#: The problems' search text, built once and kept until the problem lists
#: change. Building it means turning every statement's TeX into plain text,
#: which is nearly all of a search's time, so doing it per keystroke made the
#: top bar's search take a tenth of a second for every letter typed.
_INDEX = {'key': None, 'rows': []}
#: Each problem's row by id, with the statement it was built from: the imported
#: papers reload every minute as a new list of the same problems, and rebuilding
#: from these is a lookup each rather than a TeX conversion each.
_ROWS = {}


def _problem_index():
    """[(title, haystack, row)] for every problem, lower-cased, cached against
    the identity of the lists it was built from (the imported and AI problems
    are cached lists that are replaced, not changed, when they reload)."""
    key = (len(bank_of.bank.PROBLEMS), id(bank_of.official.all_problems()), id(bank_of.create.all_problems()))
    if _INDEX['key'] != key:
        rows = []
        for p in bank_of.all_problems():
            kept = _ROWS.get(p['id'])
            if kept and kept[0] == (p['statement'], p['topic'], tuple(p['also']), p['technique']):
                rows.append(kept[1])
                continue
            topic = catalog.TOPIC_BY_ID[p['topic']]
            sources = catalog.sources(p['id'])
            source = '{} #{}'.format(sources[0]['name'], sources[0]['number']) if sources else 'Drill'
            text = plain(p['statement'])
            # The subscripts and superscripts as plain digits too, so "a1" finds "a₁".
            hay = ' '.join([p['id'], p['level'], text, text.translate(_DIGITS), topic['name'], p['topic'],
                            catalog.technique_name(p['technique']),
                            ' '.join(catalog.TOPIC_BY_ID[t]['name'] for t in p['also']),
                            ' '.join('{} {}'.format(s['name'], s['number']) for s in sources)])
            # Its title is where it comes from and what it is about, so "circles"
            # puts a Circles problem above one that only mentions a circle, and
            # "2016 AMC 10A 12" puts that problem first.
            title = '{} {} {}'.format(source.replace('#', ''), topic['name'], p['id'])
            row = (title.lower(), hay.lower(), {
                'id': p['id'], 'level': p['level'], 'topic_name': topic['name'], 'difficulty': p['difficulty'],
                'rating': p.get('rating'), 'preview': text[:140], 'source': source})
            _ROWS[p['id']] = ((p['statement'], p['topic'], tuple(p['also']), p['technique']), row)
            rows.append(row)
        _INDEX.update(key=key, rows=rows)
    return _INDEX['rows']


def search(query, limit=20):
    """Problems, topics, contests and pages matching every word of `query`."""
    toks = _tokens(query)
    if not toks:
        return {'problems': [], 'topics': [], 'contests': [], 'pages': []}
    problems = []
    for title, hay, row in _problem_index():
        pts = _score(toks, hay, title)
        if pts:
            problems.append((pts, row))
    topics = []
    for t in catalog.TOPICS:
        pts = _score(toks, ' '.join([t['name'], t['summary'], ' '.join(t['ideas']), t['category'],
                                     catalog.CATEGORY_BY_ID[t['category']]['name']]), t['name'])
        if pts:
            topics.append((pts, {'id': t['id'], 'name': t['name'], 'summary': t['summary'],
                                 'category_name': catalog.CATEGORY_BY_ID[t['category']]['name']}))
    contests = []
    for c in catalog.MOCKS + catalog.PAST:
        name = c['name']
        pts = _score(toks, ' '.join([name, c['level'], c.get('blurb', ''), name.replace(' ', '')]), name)
        if pts:
            contests.append((pts, {'id': c['id'], 'name': name, 'level': c['level'],
                                   'kind': 'mock' if c['id'] in catalog.MOCK_BY_ID else 'past'}))
    pages = []
    for page in PAGES:
        pts = _score(toks, page['name'] + ' ' + page['words'], page['name'])
        if pts:
            pages.append((pts, {'name': page['name'], 'to': page['to']}))

    def top(rows, n):
        return [r for _, r in sorted(rows, key=lambda x: -x[0])[:n]]

    return {'problems': top(problems, limit), 'topics': top(topics, 8),
            'contests': top(contests, 8), 'pages': top(pages, 4)}
