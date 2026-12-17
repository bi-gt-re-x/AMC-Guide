"""The AMC prep API: dashboard, problems, review, topics, contests, study plan
and search. One router, because every page reads the same history.

Content (problems, topics, contests) is in backend/amc/bank.py and
catalog.py; the rules are in backend/amc/engine.py; the account's rows are in
backend/amc/store.py. Every endpoint answers for the signed-in account only.
"""
from datetime import date, timedelta
from itertools import islice
from typing import Annotated, Dict, List, Optional, Union

from fastapi import APIRouter, Depends, Query, Request
from pydantic import AfterValidator, BaseModel

from backend.amc import catalog, coach, confidence, drills, engine, execution, insights, misses, mockscore, planning
from backend.amc import guide, practice, results, store, techniques, tutor, variants, weak
from backend.amc import intake, official, placement, plan_view, reach, scoreplan, setreport, smart
from backend.amc import problems as pb
from backend.amc.scale import TOP
from backend.api.guard import current_username
from backend.api.reply import fail, ok
from backend.config.settings import amc_importers
from backend.tracking import planner

router = APIRouter(tags=['amc'])


def _today():
    return date.today()


def _context(user):
    """The account's history, read once per request."""
    attempts = store.attempts(user)
    reviews = store.reviews(user)
    hist = engine.history(attempts)
    # Problems put on hold as too challenging come back once the account's
    # level is near them (backend/amc/reach.py). Free when nothing is on hold.
    released = reach.releases(reviews, hist, _today())
    if released:
        store.write([s for row in released for s in store.review_upsert(user, row)])
        back = {row['problem_id']: row for row in released}
        reviews = [back.get(r['problem_id'], r) for r in reviews]
    review_by_id = {r['problem_id']: r for r in reviews}
    return attempts, reviews, hist, review_by_id


#: How much of a statement a problem row shows: room for three lines on a
#: wide window, where the row wraps instead of cutting at one.
PREVIEW = 360


def _summary(_user, pid, hist, review_by_id):
    p = pb.get(pid)
    topic = catalog.TOPIC_BY_ID[p['topic']]
    sources = catalog.sources(pid)
    h = hist.get(pid)
    return {
        'id': pid, 'level': p['level'], 'topic': p['topic'], 'topic_name': topic['name'],
        'category': topic['category'], 'difficulty': p['difficulty'], 'rating': p.get('rating'),
        'technique_name': catalog.technique_name(p['technique']),
        'preview': engine.plain(p['statement'])[:PREVIEW],
        'source': '{} #{}'.format(sources[0]['name'], sources[0]['number']) if sources else (
            'AI practice' if p.get('ai') else 'Drill'),
        'short': catalog.short_label(pid),
        'contest_id': sources[0]['contest'] if sources else None,
        'number': sources[0]['number'] if sources else None,
        'technique': p['technique'],
        'official': bool(p.get('official')),
        'status': engine.status_of(pid, hist, review_by_id),
        'attempts': h['attempts'] if h else 0,
    }


def _pill(pid, hist, review_by_id):
    """The few fields a problem pill needs."""
    p = pb.get(pid)
    sources = catalog.sources(pid)
    return {'id': pid, 'short': catalog.short_label(pid), 'difficulty': p['difficulty'], 'rating': p.get('rating'),
            'status': engine.status_of(pid, hist, review_by_id),
            'title': '{} · {}'.format('{} #{}'.format(sources[0]['name'], sources[0]['number']) if sources else 'Drill',
                                      engine.plain(p['statement'])[:90])}


def _source_rank(pid):
    """Where a problem sits in contest order: the Step Mocks first, by mock and
    problem number, then the official papers newest first, by number."""
    found = catalog.sources(pid)
    if not found:
        return (2, 0, 0)
    src = found[0]
    if src['contest'] in catalog.MOCK_BY_ID:
        return (0, [m['id'] for m in catalog.MOCKS].index(src['contest']), src['number'])
    return (1, _PAST_ORDER.get(src['contest'], 10 ** 6), src['number'])


_PAST_ORDER = {c['id']: i for i, c in enumerate(catalog.PAST)}


def _pill_order(p):
    """Easiest first, then in contest order (S10·2 before S10·10)."""
    return (p['rating'] if p.get('rating') is not None else p['difficulty'], _source_rank(p['id']))


def _pills_sorted(rows):
    """Easiest first, with real and mock problems mixed at each rating."""
    return pb.mix_sources(sorted(rows, key=_pill_order), key=lambda r: _pill_order(r)[0])


def _easiest_first(rows):
    """Problems or summaries by rating, real and mock mixed at each rating."""
    return pb.mix_sources(sorted(rows, key=lambda q: (q['rating'], _source_rank(q['id']))),
                          key=lambda q: q['rating'])


def _review_view(row, hist, review_by_id, today):
    out = _summary(None, row['problem_id'], hist, review_by_id)
    active = row['status'] == 'active'
    out.update(stage=int(row['stage']), due=row['due'], review_status=row['status'],
               note=row.get('note') or '', misses=int(row.get('misses') or 0),
               overdue=active and row['due'] < today.isoformat(), is_due=active and row['due'] <= today.isoformat(),
               parked_at=row.get('parked_at') if row['status'] == 'parked' else None)
    return out


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
def _weakest_topics(relevant, tstats, n):
    """The dashboard's weakest topics: the ones with a miss, lowest first-try
    accuracy first (more misses breaking a tie), then untried ones by weight to
    fill the list. Sorting by mastery alone put every untried topic at the top,
    so the card listed topics never attempted rather than the ones going badly.
    A topic with no misses yet is not weak, so it is left off."""
    tried = sorted((t for t in relevant
                    if tstats[t['id']]['attempted'] and tstats[t['id']]['first_right'] < tstats[t['id']]['attempted']),
                   key=lambda t: (tstats[t['id']]['accuracy'],
                                  -(tstats[t['id']]['attempted'] - tstats[t['id']]['first_right']),
                                  -t['weight']))
    untried = sorted((t for t in relevant if not tstats[t['id']]['attempted']), key=lambda t: -t['weight'])
    return [{'id': t['id'], 'name': t['name'], 'category': t['category'],
             'mastery': tstats[t['id']]['mastery'], 'accuracy': tstats[t['id']]['accuracy'],
             'attempted': tstats[t['id']]['attempted'], 'first_right': tstats[t['id']]['first_right']}
            for t in (tried + untried)[:n]]


def _rating(hist, mocks, today):
    """The rating out of 12 as the pages show it (backend/amc/smart.py `current_rating`:
    contest results and sets), with what it is made of."""
    r = smart.current_rating(hist, mocks, today)
    return {'value': round(max(0.0, min(12.0, r['theta'])), 1), 'out_of': 12,
            'contests': r['contests'], 'sets': r['sets'], 'contest_share': r['contest_share'],
            'sittings': r['sittings'], 'answered': len(hist)}


#: The rating scale's top, and where along it the score curves are drawn.
RATING_TOP = 12
CURVE_STEP = 0.25


@router.get('/api/amc/rating/scale')
def rating_scale(username: str = Depends(current_username)):
    """What a rating comes to on each contest: the expected score at every
    rating on a real paper (the projected score's own model, smart._expected:
    answer where the chance beats a blank), the latest A and B papers' cutoffs
    (results.latest_cutoffs: the average, top 25%, 10%, 5% and 2.5%, and the
    AIME cutoff) with the rating each takes, which papers those are, and where
    the account's rating lands."""
    today = _today()
    _, _, hist, _ = _context(username)
    rating = _rating(hist, store.mocks(username), today)
    plan = store.plan(username)
    contests = []
    for lvl in ('AMC 10', 'AMC 12', 'AIME'):
        steps = int(RATING_TOP / CURVE_STEP)
        curve = [[round(i * CURVE_STEP, 2), round(smart._expected(i * CURVE_STEP, lvl), 2)] for i in range(steps + 1)]
        cutoffs = [{**c, 'rating': round(smart.level_for_score(lvl, c['score']), 1)}
                   for c in results.latest_cutoffs(lvl)]
        papers = [catalog.PAST_BY_ID[cid]['name'] for cid in results.latest_papers(lvl)]
        contests.append({'level': lvl, 'max': 15 if lvl == 'AIME' else 150, 'curve': curve, 'cutoffs': cutoffs,
                         'papers': papers,
                         'you': round(smart._expected(rating['value'], lvl), 1)})
    return ok(rating=rating, contests=contests, target=plan['target'] if plan else 'AMC 10')


@router.get('/api/amc/dashboard')
def dashboard(username: str = Depends(current_username)):
    today = _today()
    attempts, reviews, hist, review_by_id = _context(username)
    plan = store.plan(username)
    target = plan['target'] if plan else 'AMC 10'
    tstats = engine.topic_stats(hist, review_by_id)
    due = [r for r in reviews if r['status'] == 'active' and r['due'] <= today.isoformat()]
    first = [h for h in hist.values()]
    mocks = store.mocks(username)

    plan_view = None
    if plan:
        built = _build_plan(plan, today, attempts, reviews, hist, tstats, mocks, username)
        items = built['today']
        week = next((w for w in built['weeks'] if w['current']), None)
        plan_view = {'target': plan['target'], 'exam_date': plan['exam_date'], 'goal_score': plan['goal_score'],
                     'days_left': (date.fromisoformat(plan['exam_date']) - today).days,
                     'week': week, 'today': items, 'day': built['day'], 'consistency': built['consistency']}

    # The next problem: the easiest unseen one in the weakest relevant topic.
    relevant = [t for t in catalog.TOPICS if target in t['levels']]
    weakest = sorted(relevant, key=lambda t: (tstats[t['id']]['mastery'], -t['weight']))
    next_problem = None
    for t in weakest:
        pool = sorted((p for p in pb.all_problems() if p['topic'] == t['id'] and p['id'] not in hist),
                      key=lambda p: p['difficulty'])
        if pool:
            next_problem = _summary(username, pool[0]['id'], hist, review_by_id)
            break

    # The projected score is what the sittings say (backend/amc/mockscore.py):
    # none until there is a timed mock or a logged score at that level.
    projection = {lvl: mockscore.projected_score(hist, lvl, mocks, today)
                  for lvl in ('AMC 10', 'AMC 12', 'AIME')}
    return ok(
        stats={
            'solved': sum(1 for h in first if h['solved']),
            'attempted': len(first),
            'total': len(pb.all_problems()),
            'accuracy': round(sum(1 for h in first if h['first_correct']) / len(first), 3) if first else None,
            'streak': engine.streak(attempts, today),
            'due': len(due),
            'in_review': sum(1 for r in reviews if r['status'] == 'active'),
            'mastered': sum(1 for r in reviews if r['status'] == 'mastered'),
            'minutes': round(sum(int(a.get('seconds') or 0) for a in attempts) / 60),
            'mocks': sum(1 for m in mocks if m['kind'] == 'mock'),
        },
        target=target,
        goal=plan['goal_score'] if plan else engine.DEFAULT_GOALS[target],
        rating=_rating(hist, mocks, today),
        projected=projection,
        projection_min=engine.PROJECTION_MIN,
        categories=engine.category_stats(tstats),
        weakest=_weakest_topics(relevant, tstats, 5),
        next_problem=next_problem,
        performance=insights.recent_performance(attempts, mocks, today),
        plan=plan_view,
        last_mock=_mock_brief(mocks[0]) if mocks else None,
        # The placement check, offered to a new account that skipped it.
        placement={'offer': placement.offer(store.placement(username), attempts), 'size': placement.SIZE},
    )


@router.get('/api/amc/analytics')
def analytics(username: str = Depends(current_username)):
    attempts, reviews, hist, review_by_id = _context(username)
    return ok(**insights.analytics(attempts, hist, review_by_id, reviews, store.mocks(username),
                                   store.plan(username), _today()),
              # Why the misses happened, as the student said (backend/amc/misses.py).
              misses=misses.profile(store.miss_reasons(username), attempts, _today()))


def _mock_brief(row):
    c = catalog.contest(row['contest_id']) or {'name': row['contest_id'], 'level': ''}
    return {'id': row['id'], 'contest_id': row['contest_id'], 'name': c['name'], 'level': c.get('level', ''),
            'kind': row['kind'], 'score': row['score'], 'correct': row['correct'], 'wrong': row['wrong'],
            'blank': row['blank'], 'seconds': row['seconds'], 'note': row.get('note') or '', 'at': row['at'],
            'max': c.get('max'),
            # Read against the paper it was sat on: that year's AIME floor, about
            # what share of the field it beat, and the same score on the latest
            # A and B papers. `adjusted` is that score for a mock set too, read
            # from its problems' ratings (results.on_latest).
            'standing': results.of_row(row), 'adjusted': results.on_latest(row)}


# ---------------------------------------------------------------------------
# Problems
# ---------------------------------------------------------------------------
def _kind(pid):
    """'summit' (an AMC Guide Mock set), 'step' (the original Step bank), 'official' or 'ai'."""
    if official.split_id(pid):
        return 'official'
    if pid.startswith('ai-'):
        return 'ai'
    found = catalog.sources(pid)
    if found and catalog.MOCK_BY_ID.get(found[0]['contest'], {}).get('family') == 'summit':
        return 'summit'
    return 'step'


#: The Problems page's filters, by query parameter. The problem page takes
#: the same ones, so Previous and Next walk the list the problem was opened from.
LIST_FILTERS = ('level', 'category', 'topic', 'difficulty', 'status', 'technique', 'q', 'sort',
                'source', 'rating', 'number', 'year', 'mock')


def _filtered(username, hist, review_by_id, level='', category='', topic='', difficulty='', status='',
              technique='', q='', sort='source', source='', rating='', number='', year='', mock='',
              keep=None):
    """The Problems page's list for these filters, in its order. `keep` is a
    problem id kept whatever its status: one just answered still has its place
    in a list filtered to unsolved problems, so Next goes on from it."""
    wanted_diff = {int(d) for d in difficulty.split(',') if d.strip().isdigit()}
    # Ratings by whole step: "3" is everything rated 3 or 3.5.
    wanted_rating = {int(r) for r in rating.split(',') if r.strip().isdigit()}
    wanted_number = int(number) if number.strip().isdigit() else None
    wanted_year = int(year) if year.strip().isdigit() else None
    toks = engine._tokens(q)
    rows = []
    for p in pb.all_problems():
        if source and _kind(p['id']) != source:
            continue
        found = catalog.sources(p['id'])
        if mock and not any(f['contest'] == mock for f in found):
            continue
        if wanted_number is not None and not any(f['number'] == wanted_number for f in found):
            continue
        if wanted_year is not None and not any(catalog.PAST_BY_ID.get(f['contest'], {}).get('year') == wanted_year
                                               for f in found):
            continue
        tops = [p['topic']] + p['also']
        if level and p['level'] != level:
            continue
        if topic and topic not in tops:
            continue
        if category and catalog.TOPIC_BY_ID[p['topic']]['category'] != category:
            continue
        if wanted_diff and p['difficulty'] not in wanted_diff:
            continue
        if wanted_rating and int(p['rating']) not in wanted_rating:
            continue
        if technique and p['technique'] != technique and p['id'] not in techniques.SHEET_PROBLEMS.get(technique, ()):
            continue
        summary = _summary(username, p['id'], hist, review_by_id)
        if status and summary['status'] != status and p['id'] != keep:
            continue
        if toks and not engine._score(toks, ' '.join([p['id'], engine.plain(p['statement']),
                                                      summary['topic_name'], summary['technique_name']])):
            continue
        rows.append(summary)
    # Real contest problems and mock ones interleaved at each step of the
    # order, not every mock first (problems.mix_sources).
    if sort == 'difficulty':
        key = lambda r: r['rating']
    elif sort == 'hardest':
        key = lambda r: -r['rating']
    elif sort == 'topic':
        key = lambda r: (r['topic_name'], r['rating'])
    else:
        key = lambda r: 0
    rows.sort(key=lambda r: (key(r), _source_rank(r['id'])))
    return pb.mix_sources(rows, key)


@router.get('/api/amc/problems')
def list_problems(level: str = '', category: str = '', topic: str = '', difficulty: str = '',
                  status: str = '', technique: str = '', q: str = '', sort: str = 'source',
                  source: str = '', rating: str = '', number: str = '', year: str = '', mock: str = '',
                  username: str = Depends(current_username)):
    _, _, hist, review_by_id = _context(username)
    rows = _filtered(username, hist, review_by_id, level, category, topic, difficulty, status, technique, q, sort,
                     source, rating, number, year, mock)
    counts = {s: 0 for s in ('new', 'solved', 'missed', 'review')}
    rating_counts = {str(n): 0 for n in range(1, TOP + 1)}
    for p in pb.all_problems():
        counts[engine.status_of(p['id'], hist, review_by_id)] += 1
        rating_counts[str(min(TOP, max(1, int(p['rating']))))] += 1
    everything = pb.all_problems()
    kinds = {'summit': 0, 'step': 0, 'official': 0, 'ai': 0}
    years = {}
    for p in everything:
        kind = _kind(p['id'])
        kinds[kind] += 1
        if kind == 'official':
            y = catalog.PAST_BY_ID[p['contest']]['year']
            years[y] = years.get(y, 0) + 1
    return ok(problems=rows, total=len(everything), counts=counts, rating_counts=rating_counts,
              kinds=kinds,
              mocks=[{'id': m['id'], 'name': m['name'], 'level': m['level'], 'family': m['family'], 'set': m['set']}
                     for m in catalog.MOCKS],
              years=[{'year': y, 'count': n} for y, n in sorted(years.items(), reverse=True)],
              families=[{'id': f['id'], 'name': f['name'],
                         'techniques': [{'id': t, 'name': catalog.technique_name(t)} for t, _ in f['techniques']]}
                        for f in catalog.STRATEGY_FAMILIES],
              official=sum(1 for p in pb.all_problems() if p.get('official')),
              topics=[{'id': t['id'], 'name': t['name'], 'category': t['category']} for t in catalog.TOPICS],
              categories=catalog.CATEGORIES,
              techniques=[{'id': t, 'name': catalog.technique_name(t)}
                          for f in catalog.STRATEGY_FAMILIES for t, _ in f['techniques']]
              # A formula-sheet entry's problems open this list too (/problems?technique=percents-and-percent-change).
              + [{'id': eid, 'name': techniques.BY_ID[eid][0]['name']} for eid in sorted(techniques.SHEET_PROBLEMS)])


def _set_safe(view, hide):
    """A review row for a problem inside a set not yet answered in it: its note
    left out, since a note is often the answer or how to get it."""
    return {**view, 'note': ''} if hide else view


@router.get('/api/amc/problems/{problem_id}')
def get_problem(problem_id: str, request: Request, topic: str = '', in_list: str = Query('', alias='list'),
                fresh: str = '', run: str = '', username: str = Depends(current_username)):
    """One problem for its page. `fresh=1` is a problem inside a set (a practice
    set, a drill, a review set, the weak-topics set; `run` the set's stored id):
    nothing of an earlier try is sent, not the answer key, the solution, the
    answers given or the review note. Only what was answered in this set run
    comes back, so a set reopened part way still shows its own answers."""
    p = pb.get(problem_id)
    if not p:
        return fail('No such problem.')
    attempts, _, hist, review_by_id = _context(username)
    mine = sorted((a for a in attempts if a['problem_id'] == problem_id), key=lambda a: a['at'])
    in_set = fresh == '1'
    if in_set:
        mine = [a for a in mine if run and a.get('set_id') == run]
    revealed = bool(mine)
    rev = review_by_id.get(problem_id)
    # The first five on the same topic, picked before they are summarised: a
    # topic can have hundreds, and only five are shown.
    related = [_summary(username, q['id'], hist, review_by_id) for q in islice(
        (q for q in pb.all_problems()
         if q['id'] != problem_id and (q['topic'] == p['topic'] or p['topic'] in q['also'])), 5)]
    # Previous and next stay inside the set the problem was opened from. From a
    # topic (`?topic=`), that is the topic's own problems, easiest first as the
    # topic page lists them — not the rest of the paper, which walked a reader
    # who came for one topic through every problem of that year's contest.
    # Otherwise an official problem steps through its own contest, a bank
    # problem through the bank.
    #
    # From the Problems page (`?list=1` and its filters), that is the filtered
    # list itself, in the page's order, and nothing else: a problem outside it
    # has no Previous or Next rather than one from somewhere else.
    if in_list == '1':
        filters = {k: request.query_params.get(k, '') for k in LIST_FILTERS}
        filters['sort'] = filters['sort'] or 'source'
        order = [r['id'] for r in _filtered(username, hist, review_by_id, keep=problem_id, **filters)]
        in_topic = False
    else:
        in_topic = topic in catalog.TOPIC_BY_ID and (p['topic'] == topic or topic in p['also'])
        if in_topic:
            family = _easiest_first(q for q in pb.all_problems() if q['topic'] == topic or topic in q['also'])
        elif p.get('official'):
            family = [q for q in pb.all_problems() if q.get('contest') == p['contest']]
        else:
            family = sorted((q for q in pb.all_problems() if not q.get('official')),
                            key=lambda q: _source_rank(q['id']))
        order = [q['id'] for q in family]
    i = order.index(problem_id) if problem_id in order else -1
    # The level here, and where "Too challenging?" would hold it until.
    theta, topic_theta = reach.levels(hist, _today(), store.mocks(username))
    # The last answer, if it was a miss: why (if the student has said) and what
    # to do next, so the page shows it again after a refresh.
    last = mine[-1] if mine else None
    miss = None
    if last and not last['correct'] and last['source'] in ('practice', 'review', 'mock'):
        reason = last.get('miss_reason') or ''
        miss = {'attempt_id': last['id'], 'reason': reason or None, 'choices': misses.choices(),
                'step': misses.next_step(reason, p, hist, review_by_id, _today()) if reason else None}
    return ok(problem=engine.public(p, reveal=revealed),
              reach=reach.view(p, theta, topic_theta,
                               rev.get('parked_level') if rev and rev['status'] == 'parked' else None,
                               rev.get('parked_at') if rev and rev['status'] == 'parked' else None, _today()),
              status=engine.status_of(problem_id, hist, review_by_id),
              # `set_id`: the set run it was given in, so a set reopened (or
              # the page refreshed) part way shows what was answered in it.
              attempts=[{'id': a['id'], 'answer': a['answer'], 'correct': bool(a['correct']), 'at': a['at'],
                         'source': a['source'], 'seconds': a['seconds'], 'set_id': a.get('set_id') or '',
                         'miss_reason': a.get('miss_reason') or None}
                        for a in mine],
              miss=miss,
              # Said as they mark an answer Certain, in a topic where that has often been wrong.
              confidence_nudge=confidence.nudge(attempts, p),
              review=_set_safe(_review_view(rev, hist, review_by_id, _today()), in_set and not revealed) if rev else None,
              related=related,
              topic=topic if in_topic else None,
              prev=order[i - 1] if i > 0 else None,
              next=order[i + 1] if 0 <= i < len(order) - 1 else None,
              position={'at': i + 1, 'of': len(order)} if in_list == '1' and i >= 0 else None)


#: Time spent, as the page says it. Held to a day: a number the database cannot
#: hold used to crash the save, and a negative one took time off the totals.
DAY_SECONDS = 24 * 60 * 60
Seconds = Annotated[Optional[int], AfterValidator(
    lambda value: None if value is None else max(0, min(DAY_SECONDS, value)))]


class AttemptBody(BaseModel):
    answer: Union[str, int, None] = ''
    seconds: Seconds = 0
    source: Optional[str] = 'practice'
    #: The set it is answered in (POST /api/amc/sets), if any.
    set_id: Optional[str] = ''
    #: How sure they say they are: one of backend/amc/confidence.py IDS, or ''.
    confidence: Optional[str] = ''


class RevealBody(BaseModel):
    set_id: Optional[str] = ''


def _set_for(username, set_id, problem_id):
    """`set_id` if it is this account's set, still open, and deals this
    problem; else '' (the answer still counts, outside any set)."""
    if not set_id:
        return ''
    run = store.set_run(username, set_id)
    if not run or run['finished_at'] or problem_id not in run['problems']:
        return ''
    return set_id


@router.post('/api/amc/problems/{problem_id}/attempt')
def attempt(problem_id: str, body: AttemptBody, username: str = Depends(current_username)):
    p = pb.get(problem_id)
    if not p:
        return fail('No such problem.')
    given = engine.normalize_answer(p, body.answer)
    if not given:
        return fail('Pick an answer first.' if p['choices'] else 'Enter an integer from 0 to 999.')
    source = body.source if body.source in ('practice', 'review') else 'practice'
    correct = engine.accepts(p, given)
    today = _today()
    set_id = _set_for(username, body.set_id, problem_id)
    attempt_id = store.new_id()
    statements = [store.attempt_rows(username, problem_id, given, correct, body.seconds, source, set_id, attempt_id,
                                     confidence.clean(body.confidence))]
    existing = store.review(username, problem_id)
    new_review = engine.after_answer(existing, problem_id, correct, today)
    if new_review:
        statements += store.review_upsert(username, new_review)
    store.write(statements)
    rev = store.review(username, problem_id)
    return ok(correct=correct, given=given, problem=engine.public(p, reveal=True),
              review={'stage': int(rev['stage']), 'due': rev['due'], 'status': rev['status']} if rev else None,
              moved=bool(new_review), set_id=set_id,
              # A miss is asked why (POST /api/amc/attempts/{id}/reason).
              attempt_id=attempt_id, reasons=None if correct else misses.choices())


class ReasonBody(BaseModel):
    #: One of backend/amc/misses.py IDS, or '' to take the reason back.
    reason: Optional[str] = ''


class MockReasonBody(ReasonBody):
    number: int


def _reason_or_fail(reason, allowed):
    reason = (reason or '').strip()
    if reason and reason not in allowed:
        return None, fail('Pick one of the reasons.')
    return reason, None


# ---------------------------------------------------------------------------
# The placement check (backend/amc/placement.py)
# ---------------------------------------------------------------------------
class PlacementStart(BaseModel):
    level: str = 'AMC 10'


class PlacementAnswer(BaseModel):
    problem_id: str
    #: The answer, or '' for "Not sure".
    answer: Union[str, int, None] = ''
    seconds: Seconds = 0


@router.get('/api/amc/placement')
def placement_state(username: str = Depends(current_username)):
    row = store.placement(username)
    return ok(placement=placement.view(row), offer=placement.offer(row, store.attempts(username)),
              size=placement.SIZE)


@router.post('/api/amc/placement/start')
def placement_start(body: PlacementStart, username: str = Depends(current_username)):
    """Begin the check (or carry on with the one begun). One per account."""
    row = store.placement(username)
    if row:
        return ok(placement=placement.view(row))
    level = body.level if body.level in catalog.FORMATS else 'AMC 10'
    seen = {a['problem_id'] for a in store.attempts(username)}
    first = placement.next_problem(level, [], seen, seed=username)
    if not first:
        return fail('There are no problems to place you with.')
    store.write(store.placement_rows(username, level, [], first, store.now()))
    return ok(placement=placement.view(store.placement(username)))


@router.post('/api/amc/placement/answer')
def placement_answer(body: PlacementAnswer, username: str = Depends(current_username)):
    """Answer the problem dealt (or leave it as "Not sure") and get the next.
    The answer is an ordinary attempt; it is not put in the review log."""
    row = store.placement(username)
    if not row or row['finished_at']:
        return fail('There is no placement check under way.')
    if body.problem_id != row['next_id']:
        # A second tab, or a double tap: say where the check really is.
        return ok(placement=placement.view(row), stale=True)
    p = pb.get(body.problem_id)
    if not p:
        return fail('No such problem.')
    given = engine.normalize_answer(p, body.answer) if str(body.answer or '').strip() else ''
    correct = engine.accepts(p, given)
    answers = row['answers'] + [{'id': p['id'], 'answer': given, 'correct': correct,
                                 'seconds': max(0, int(body.seconds or 0))}]
    seen = {a['problem_id'] for a in store.attempts(username)}
    nxt = placement.next_problem(row['level'], answers, seen, seed=username)
    done = nxt is None
    theta = placement.estimate(row['level'], answers)[0] if done else None
    store.write([store.attempt_rows(username, p['id'], given, correct, body.seconds, 'practice')]
                + store.placement_rows(username, row['level'], answers, nxt or '', row['started_at'],
                                       finished=done, theta=theta))
    return ok(placement=placement.view(store.placement(username)))


@router.post('/api/amc/placement/stop')
def placement_stop(username: str = Depends(current_username)):
    """Finish the check now, with what has been answered (it all still counts)."""
    row = store.placement(username)
    if not row:
        # Never begun: remembered as declined, so it is not offered again.
        store.write(store.placement_rows(username, 'AMC 10', [], '', store.now(), finished=True))
        return ok(placement=placement.view(store.placement(username)))
    if not row['finished_at']:
        theta = placement.estimate(row['level'], row['answers'])[0] if row['answers'] else None
        store.write(store.placement_rows(username, row['level'], row['answers'], '', row['started_at'],
                                         finished=True, theta=theta))
    return ok(placement=placement.view(store.placement(username)))


@router.post('/api/amc/attempts/{attempt_id}/reason')
def miss_reason(attempt_id: str, body: ReasonBody, username: str = Depends(current_username)):
    """Why this wrong answer happened, and what to do next (backend/amc/misses.py)."""
    row = store.attempt(username, attempt_id)
    if not row:
        return fail('No such answer.')
    if row['correct'] or row['source'] not in ('practice', 'review', 'mock'):
        return fail('Only a wrong answer has a reason to give.')
    p = pb.get(row['problem_id'])
    if not p:
        return fail('No such problem.')
    reason, bad = _reason_or_fail(body.reason, misses.IDS)
    if bad:
        return bad
    number, level = misses.position(row['problem_id'])
    store.write(store.miss_reason_rows(username, attempt_id, row['problem_id'], reason, row['source'], number, level))
    if not reason:
        return ok(reason=None, step=None)
    _, _, hist, review_by_id = _context(username)
    return ok(reason=reason, step=misses.next_step(reason, p, hist, review_by_id, _today()))


@router.post('/api/amc/mocks/{mock_id}/reason')
def mock_miss_reason(mock_id: str, body: MockReasonBody, username: str = Depends(current_username)):
    """Why a sitting's wrong answer or blank happened. A wrong answer's reason
    goes on its attempt (so the study plan reads it with the rest); a blank,
    which has no attempt, is kept against the sitting."""
    row = store.mock(username, mock_id)
    if not row or row['kind'] != 'mock':
        return fail('No such mock.')
    graded = _graded_rows(row)
    if graded is None:
        return fail('That contest is no longer available.')
    hit = next((r for r in graded['rows'] if r['number'] == body.number), None)
    if not hit or hit['result'] == 'correct':
        return fail('Only a wrong answer or a blank has a reason to give.')
    blank = hit['result'] == 'blank'
    reason, bad = _reason_or_fail(body.reason, misses.BLANK_REASONS if blank else misses.IDS)
    if bad:
        return bad
    ref = _mock_ref(row, hit)
    store.write(store.miss_reason_rows(username, ref, hit['problem_id'], reason, 'mock', hit['number'],
                                       graded['level']))
    if not reason:
        return ok(reason=None, step=None)
    _, _, hist, review_by_id = _context(username)
    return ok(reason=reason, step=misses.next_step(reason, pb.get(hit['problem_id']), hist, review_by_id, _today()))


# ---------------------------------------------------------------------------
# The tutor: a miss worked back through one step at a time (backend/amc/tutor.py)
# ---------------------------------------------------------------------------
def _last_miss(attempts, problem_id):
    """The latest answer to `problem_id` if it was a miss (wrong, or a reveal), else None."""
    mine = [a for a in attempts if a['problem_id'] == problem_id]
    return mine[-1] if mine and not mine[-1]['correct'] else None


def _run_for(username, problem_id, miss):
    """The run begun after `miss` (the attempt it follows), or None: a run
    after an earlier miss of the same problem belonged to that one."""
    if not miss:
        return None
    runs = [r for r in store.tutor_runs(username, problem_id) if r['attempt_id'] == miss['id']]
    return runs[-1] if runs else None


def _settled(username, run, attempts):
    run, changed = tutor.settle(run, attempts)
    if changed:
        store.save_tutor_run(username, run)
    return run


@router.get('/api/amc/problems/{problem_id}/tutor')
def tutor_state(problem_id: str, username: str = Depends(current_username)):
    """Whether the tutor has something to offer after this problem's latest
    miss, and the run on it (with its lesson while it is open), if one began."""
    p = pb.get(problem_id)
    if not p:
        return fail('No such problem.')
    attempts = store.attempts(username)
    miss = _last_miss(attempts, problem_id)
    run = _run_for(username, problem_id, miss)
    if run:
        # Twin results are read from the answers, not saved: a GET never
        # writes (tests/test_get_requests_do_not_write.py). The next POST keeps them.
        run, _ = tutor.settle(run, attempts)
    open_run = run and run['outcome'] != 'closed'
    return ok(teachable=bool(miss) and tutor.teachable(p), run=tutor.view(run) if run else None,
              lesson=tutor.lesson(p, run['given']) if open_run else None)


@router.post('/api/amc/problems/{problem_id}/tutor')
def tutor_start(problem_id: str, username: str = Depends(current_username)):
    """Begin working back through this problem's latest miss, or pick up the
    run already begun on it. Only after a miss: the answer and the solution
    are on the page by then, so nothing is given away."""
    p = pb.get(problem_id)
    if not p:
        return fail('No such problem.')
    attempts = store.attempts(username)
    miss = _last_miss(attempts, problem_id)
    if not miss:
        return fail('Answer the problem or show its solution first.')
    if not tutor.teachable(p):
        return fail('There is nothing to work through on this one yet.')
    lesson = tutor.lesson(p, miss['answer'])
    run = _run_for(username, problem_id, miss)
    if run:
        if run['outcome'] == 'closed':
            run['outcome'] = ''
            store.save_tutor_run(username, run)
    else:
        found = lesson['diagnosis']
        code = '' if not found else 'slip' if found['kind'] == 'slip' else 'step:{}'.format(found['step'])
        reason = 'reveal' if miss['source'] == 'reveal' else (miss.get('miss_reason') or '')
        run_id = store.start_tutor_run(username, problem_id, miss['id'], p['technique'], reason, miss['answer'], code,
                                       [''] * len(lesson['steps']))
        run = store.tutor_run(username, run_id)
    run = _settled(username, run, attempts)
    return ok(run=tutor.view(run), lesson=lesson)


class TutorBody(BaseModel):
    #: The stage reached: one of backend/amc/tutor.py STAGES.
    stage: Optional[str] = None
    #: Every step's mark so far, one per step ('' for one not reached).
    steps: Optional[List[str]] = None
    #: Deal a problem to do alone (the first, or another after a miss).
    twin: bool = False
    #: Put the run away for now (it can be picked up again).
    close: bool = False


@router.post('/api/amc/tutor/{run_id}')
def tutor_update(run_id: str, body: TutorBody, username: str = Depends(current_username)):
    """Save where a run has got to: its stage, its step marks, a twin dealt."""
    run = store.tutor_run(username, run_id)
    if not run:
        return fail('No such run.')
    p = pb.get(run['problem_id'])
    if not p:
        return fail('No such problem.')
    attempts, _, hist, review_by_id = _context(username)
    run, _ = tutor.settle(run, attempts)
    if body.stage is not None:
        if body.stage not in tutor.STAGES:
            return fail('No such stage.')
        run['stage'] = body.stage
    if body.steps is not None:
        if len(body.steps) != len(run['steps']) or any(s not in tutor.STEP_MARKS + ('',) for s in body.steps):
            return fail('Those marks do not fit this solution.')
        run['steps'] = list(body.steps)
        run['broken'] = next((i for i, s in enumerate(run['steps']) if s in ('wrong', 'missed')), None)
    # Asked for a twin and none is left within reach: the page offers a learn set instead.
    none_left = False
    if body.twin and run['outcome'] in ('', 'closed') and len(run['twins']) < tutor.MAX_TWINS \
            and (not run['twins'] or run['twins'][-1]['result'] == 'failed'):
        q = tutor.twin(p, hist, review_by_id, _today(), exclude=[t['id'] for t in run['twins']])
        if q:
            run['twins'].append({'id': q['id'], 'why': q['why'], 'at': store.now(), 'result': ''})
        else:
            none_left = True
    if body.close:
        if run['outcome'] == '':
            run['outcome'] = 'closed'
    elif run['outcome'] == 'closed':
        run['outcome'] = ''
    store.save_tutor_run(username, run)
    return ok(run=tutor.view(run), none_left=none_left)


def _mock_ref(row, graded_row):
    """Where a sitting's miss keeps its reason: the attempt it was written as
    (sittings since attempt ids were kept), or the sitting and number."""
    ids = row['answers'].get('_attempts')
    if graded_row['result'] == 'wrong' and isinstance(ids, dict) and ids.get(str(graded_row['number'])):
        return ids[str(graded_row['number'])]
    return 'mock:{}:{}'.format(row['id'], graded_row['number'])


def _graded_rows(row):
    """A stored sitting graded against the problems it was sat on: {'rows', 'level', 'mock'}, or None."""
    mock = _gradable(row['contest_id'])
    if not mock:
        return None
    asked = row['answers'].get('_ids')
    if isinstance(asked, list) and asked and all(pb.get(pid) for pid in asked):
        mock = {**mock, 'problems': asked}
    graded = engine.score_mock(mock, row['answers'])
    return {**graded, 'level': mock['level'], 'mock': mock}


@router.post('/api/amc/problems/{problem_id}/reveal')
def reveal(problem_id: str, body: Optional[RevealBody] = None, username: str = Depends(current_username)):
    """Show the solution without answering. Counts as a miss, so it comes
    back for review like any other."""
    p = pb.get(problem_id)
    if not p:
        return fail('No such problem.')
    existing = store.review(username, problem_id)
    set_id = _set_for(username, body.set_id if body else '', problem_id)
    statements = [store.attempt_rows(username, problem_id, '', False, 0, 'reveal', set_id)]
    statements += store.review_upsert(username, engine.after_answer(existing, problem_id, False, _today()))
    store.write(statements)
    return ok(problem=engine.public(p, reveal=True))


# ---------------------------------------------------------------------------
# Sets walked one problem after another, and their reports
# ---------------------------------------------------------------------------
#: The most problems one set may deal.
SET_MAX = 40


class SetBody(BaseModel):
    kind: str = 'practice'
    topic: Optional[str] = ''
    mode: Optional[str] = ''
    title: Optional[str] = ''
    problems: List[str] = []
    #: The whole set's clock in seconds, if it has one.
    seconds: Seconds = None


class FinishBody(BaseModel):
    time_up: bool = False


def _set_report(username, run):
    attempts, _, _, review_by_id = _context(username)
    plan = store.plan(username)
    level = plan['target'] if plan else 'AMC 10'
    goal = plan['goal_score'] if plan else engine.DEFAULT_GOALS[level]
    return setreport.report(run, attempts, review_by_id, level, goal, store.mocks(username),
                            plan['details'] if plan else None, _today())


@router.post('/api/amc/sets')
def start_set(body: SetBody, username: str = Depends(current_username)):
    """Record a set as it is dealt, so its report is about these problems."""
    if body.kind not in ('practice', 'review', 'weak'):
        return fail('No such kind of set.')
    ids = []
    for pid in body.problems:
        if pb.get(pid) and pid not in ids:
            ids.append(pid)
    if not ids:
        return fail('A set needs at least one problem.')
    if len(ids) > SET_MAX:
        return fail('A set holds at most {} problems.'.format(SET_MAX))
    topic = body.topic or ''
    if body.kind == 'practice' and topic not in catalog.TOPIC_BY_ID and not drills.is_drill(topic) \
            and not practice.mix_topics(topic) and not guide.set_entry(topic):
        return fail('No such topic.')
    mode = body.mode if body.kind == 'practice' and body.mode in practice.MODES else ''
    seconds = int(body.seconds) if body.seconds and body.seconds > 0 else None
    run_id = store.start_set_run(username, body.kind, topic, mode, (body.title or '')[:80], ids, seconds)
    return ok(id=run_id, problems=ids)


@router.get('/api/amc/sets')
def list_sets(limit: int = 20, username: str = Depends(current_username)):
    """The account's recent sets, newest first, each with how it went, and accuracy by kind of set."""
    attempts = store.attempts(username)
    runs = store.set_runs(username)
    by_set = {}
    for a in attempts:
        if a['set_id']:
            by_set.setdefault(a['set_id'], []).append(a)
    shown = [setreport.brief(r, by_set.get(r['id'], [])) for r in runs[:max(1, min(100, int(limit)))]]
    return ok(sets=shown, by_mode=setreport.by_mode(runs, attempts))


@router.get('/api/amc/sets/{set_id}')
def get_set(set_id: str, username: str = Depends(current_username)):
    run = store.set_run(username, set_id)
    if not run:
        return fail('No such set.')
    return ok(report=_set_report(username, run))


class SkipBody(BaseModel):
    problem_id: str


@router.post('/api/amc/sets/{set_id}/skip')
def skip_in_set(set_id: str, body: SkipBody, username: str = Depends(current_username)):
    """Pass over one of a set's problems. It counts as skipped in the set's
    report, not as one never reached; answering it later in the set counts
    instead. Nothing else is touched: a skipped review stays due."""
    run = store.set_run(username, set_id)
    if not run:
        return fail('No such set.')
    if run['finished_at']:
        return fail('That set is over.')
    if body.problem_id not in run['problems']:
        return fail('That problem is not in this set.')
    store.skip_in_set_run(username, set_id, body.problem_id)
    return ok(skipped=store.set_run(username, set_id)['skipped'])


@router.post('/api/amc/sets/{set_id}/finish')
def finish_set(set_id: str, body: FinishBody, username: str = Depends(current_username)):
    """End a set (its last problem done, or its clock out) and return its report."""
    run = store.set_run(username, set_id)
    if not run:
        return fail('No such set.')
    store.finish_set_run(username, set_id, body.time_up)
    return ok(report=_set_report(username, store.set_run(username, set_id)))


# ---------------------------------------------------------------------------
# Review
# ---------------------------------------------------------------------------
@router.get('/api/amc/review')
def review_queue(username: str = Depends(current_username)):
    today = _today()
    _, reviews, hist, review_by_id = _context(username)
    views = [_review_view(r, hist, review_by_id, today) for r in reviews if pb.get(r['problem_id'])]
    # Weakest first: what is due goes in order of how much of its topic the
    # student has missed (backend/amc/weak.py's measure), then how often this
    # problem itself was missed, then oldest due. "Start review" walks it so.
    # One solved in the last ten days (engine.RECENT_SOLVE_DAYS) goes last,
    # whatever its topic: its answer is still remembered, so a set of twelve
    # takes everything else due first.
    tstats = engine.topic_stats(hist, review_by_id)
    for v in views:
        s = tstats[v['topic']]
        missed = s['attempted'] - s['first_right']
        v.update(topic_missed=missed, topic_tried=s['attempted'],
                 topic_weakness=round((missed + 1) / (s['attempted'] + 2), 3) if s['attempted'] else 0,
                 solved_recently=engine.solved_recently(hist.get(v['id']), today))
    due = sorted([v for v in views if v['review_status'] == 'active' and v['is_due']],
                 key=lambda v: (v['solved_recently'], -v['topic_weakness'], -v['misses'], v['due'], v['stage'], v['id']))
    upcoming = sorted([v for v in views if v['review_status'] == 'active' and not v['is_due']], key=lambda v: v['due'])
    mastered = sorted([v for v in views if v['review_status'] == 'mastered'], key=lambda v: v['id'])
    # On hold as too challenging: where the account is on each, and the level
    # it comes back at. Closest to coming back first.
    parked = [v for v in views if v['review_status'] == 'parked']
    if parked:
        theta, topic_theta = reach.levels(hist, today, store.mocks(username))
        for v in parked:
            row = review_by_id[v['id']]
            v['reach'] = reach.view(pb.get(v['id']), theta, topic_theta, row.get('parked_level'),
                                    row.get('parked_at'), today)
        # Closest to coming back first: by level for the ones that wait for it,
        # by days left for the ones held for a time.
        parked.sort(key=lambda v: (
            (v['reach']['returns_at'] - v['reach']['level']) if v['reach']['returns_at'] is not None
            else (date.fromisoformat(v['reach']['returns_on']) - today).days / 7.0, v['id']))
    # How many come due on each of the next 14 days.
    forecast = []
    for k in range(14):
        day = (today + timedelta(days=k)).isoformat()
        forecast.append({'date': day, 'count': sum(1 for v in upcoming + due
                                                   if (v['due'] == day) or (k == 0 and v['due'] < day))})
    by_topic = {}
    for v in due + upcoming:
        by_topic[v['topic_name']] = by_topic.get(v['topic_name'], 0) + 1
    return ok(due=due, upcoming=upcoming, mastered=mastered, parked=parked, forecast=forecast,
              by_topic=sorted(({'name': k, 'count': n} for k, n in by_topic.items()), key=lambda r: -r['count']),
              intervals=engine.INTERVALS)


@router.get('/api/amc/review/weak')
def review_weak(mocks: int = 1, draw: int = 0, username: str = Depends(current_username)):
    """Twelve problems from the account's weakest topics (backend/amc/weak.py):
    official papers and the AMC Guide and Step mocks, official papers only when `mocks=0`."""
    _, _, hist, review_by_id = _context(username)
    plan = store.plan(username)
    target = plan['target'] if plan else 'AMC 10'
    out = weak.bank(hist, review_by_id, target, bool(mocks), username, _today(), max(0, int(draw)),
                    sittings=store.mocks(username))
    problems = []
    for p, tid, chance in out['problems']:
        row = _summary(username, p['id'], hist, review_by_id)
        row.update(weak_topic=tid, weak_topic_name=catalog.TOPIC_BY_ID[tid]['name'], chance=round(chance, 2))
        problems.append(row)
    topics = [{k: t[k] for k in ('id', 'name', 'attempted', 'first_right', 'missed', 'accuracy', 'in_review', 'picked')}
              for t in out['topics']]
    return ok(target=target, mocks=bool(mocks), draw=max(0, int(draw)), size=weak.SIZE,
              topics=topics, problems=problems, pool=out['pool'])


@router.post('/api/amc/review/{problem_id}')
def add_review(problem_id: str, username: str = Depends(current_username)):
    if not pb.get(problem_id):
        return fail('No such problem.')
    row = engine.after_answer(store.review(username, problem_id), problem_id, False, _today(), manual=True)
    if row:
        store.write(store.review_upsert(username, row))
    return ok()


@router.post('/api/amc/review/{problem_id}/park')
def park_review(problem_id: str, username: str = Depends(current_username)):
    """"Too challenging?": put the problem on hold in the review log until the
    account's level has come near it (backend/amc/reach.py `returns_at`): near
    its rating, and grown past where it is now, so it never comes straight back."""
    p = pb.get(problem_id)
    if not p:
        return fail('No such problem.')
    _, _, hist, review_by_id = _context(username)
    theta, topic_theta = reach.levels(hist, _today(), store.mocks(username))
    existing = review_by_id.get(problem_id)
    if existing and existing['status'] == 'parked':
        return ok(reach=reach.view(p, theta, topic_theta, existing.get('parked_level'), existing.get('parked_at'),
                                   _today()),
                  review=_review_view(existing, hist, review_by_id, _today()))
    level = reach.level_for(p, theta, topic_theta)
    where = reach.view(p, theta, topic_theta, level, None, _today())
    today = _today().isoformat()
    row = {'problem_id': problem_id, 'stage': int((existing or {}).get('stage') or 0)
           if (existing or {}).get('status') == 'active' else 0,
           'due': today, 'status': store.PARKED, 'note': (existing or {}).get('note', ''),
           'misses': int((existing or {}).get('misses') or 0), 'added_at': (existing or {}).get('added_at'),
           # The day it went on hold: a problem held for a time counts its days from it.
           'parked_at': today, 'parked_level': round(level, 2)}
    store.write(store.review_upsert(username, row))
    saved = store.review(username, problem_id)
    return ok(reach=where, review=_review_view(saved, hist, {**review_by_id, problem_id: saved}, _today()))


@router.delete('/api/amc/review/{problem_id}')
def remove_review(problem_id: str, username: str = Depends(current_username)):
    store.review_delete(username, problem_id)
    return ok()


class NoteBody(BaseModel):
    note: str = ''


@router.post('/api/amc/review/{problem_id}/note')
def note_review(problem_id: str, body: NoteBody, username: str = Depends(current_username)):
    if not store.review(username, problem_id):
        return fail('That problem is not in your review log.')
    store.review_note(username, problem_id, body.note.strip()[:1000])
    return ok()


# ---------------------------------------------------------------------------
# Topics
# ---------------------------------------------------------------------------
@router.get('/api/amc/topics')
def topics(username: str = Depends(current_username)):
    """Every topic with the account's standing on it, by category.

    Counts only, no problems: the Topics page and the study plan's form show a
    card per topic (how many problems, how many solved, first-try accuracy) and
    nothing per problem. This used to carry a pill for each of a topic's
    problems as well, every problem once per topic it counts toward, which was
    2 MB and half a second of work on each visit for a list nobody drew. A
    topic's own problems are on its page (`/api/amc/topics/{id}`)."""
    _, _, hist, review_by_id = _context(username)
    tstats = engine.topic_stats(hist, review_by_id)
    cats = []
    for cat in engine.category_stats(tstats):
        cats.append({**cat, 'topics': [{**t, **tstats[t['id']]}
                                       for t in catalog.TOPICS if t['category'] == cat['id']]})
    return ok(categories=cats)


@router.get('/api/amc/strategies')
def strategies(username: str = Depends(current_username)):
    """The problems grouped by the technique that solves them, in families."""
    _, _, hist, review_by_id = _context(username)
    by_technique = {}
    untagged = []
    for p in pb.all_problems():
        if p['technique'] in catalog.TECHNIQUE_FAMILY:
            by_technique.setdefault(p['technique'], []).append(p)
        else:
            untagged.append(p['id'])
    families = []
    for fam in catalog.STRATEGY_FAMILIES:
        techniques = []
        for tid, idea in fam['techniques']:
            probs = by_technique.get(tid, [])
            pill_rows = _pills_sorted(_pill(p['id'], hist, review_by_id) for p in probs)
            topics = sorted({p['topic'] for p in probs})
            answered, right, share = engine.first_try([p['id'] for p in probs], hist)
            techniques.append({
                'id': tid, 'name': catalog.technique_name(tid), 'idea': idea,
                'pills': pill_rows,
                'solved': sum(1 for x in pill_rows if x['status'] == 'solved'),
                # How often its problems are right first time, blanks left out.
                'answered': answered, 'first_try': share,
                'topics': [{'id': t, 'name': catalog.TOPIC_BY_ID[t]['name']} for t in topics],
            })
        families.append({'id': fam['id'], 'name': fam['name'], 'color': fam['color'], 'blurb': fam['blurb'],
                         'techniques': techniques,
                         'problems': sum(len(t['pills']) for t in techniques),
                         'solved': sum(t['solved'] for t in techniques)})
    return ok(families=families, untagged=len(untagged))


@router.get('/api/amc/techniques')
def technique_sheet(username: str = Depends(current_username)):
    """The Techniques page (backend/amc/techniques.py): every formula and trick by
    subject, easiest first. An entry with problems (one of the bank's techniques,
    or tagged in sheet_tags.json) carries how many use it and how many of those
    this account has solved."""
    _, _, hist, _ = _context(username)
    counts = {}
    for p in pb.all_problems():
        # Its bank technique, and any sheet entries it is tagged with. Only the
        # problems this install serves count: a tagged official paper that was
        # never imported adds nothing.
        for tid in [p['technique']] + techniques.SHEET_TAGS.get(p['id'], []):
            row = counts.setdefault(tid, [0, 0])
            row[0] += 1
            row[1] += bool(hist.get(p['id'], {}).get('solved'))

    def entry(e):
        return {**e, 'technique': _entry_technique(e, counts)}

    return ok(tiers=techniques.TIERS,
              sections=[{**s, 'entries': [entry(e) for e in s['entries']]} for s in techniques.SECTIONS])


def _entry_technique(e, counts):
    """An entry's problems as the pages show them: {id, name, problems, solved},
    where `id` is what /problems?technique= filters on (the bank technique, or for
    an entry without one, its own id), or None when no problem it is served uses it."""
    if e['technique']:
        tid, name = e['technique'], catalog.technique_name(e['technique'])
    elif counts.get(e['id'], [0])[0]:
        tid, name = e['id'], e['name']
    else:
        return None
    problems, solved = counts.get(tid, [0, 0])
    return {'id': tid, 'name': name, 'problems': problems, 'solved': solved}


#: How many of a technique's own problems its page offers to try.
TRY_COUNT = 3


@router.get('/api/amc/techniques/{technique_id}')
def technique_page(technique_id: str, username: str = Depends(current_username)):
    """One technique's page (/techniques/:id): its formulas and tip, where it sits
    in its subject, the ones before and after it, and, when problems use it (its
    bank technique's, or its own in sheet_tags.json), a few of them to try: ones
    this account has not solved first, easiest first."""
    found = techniques.BY_ID.get(technique_id)
    if not found:
        return fail('No such technique.', 404)
    e, section = found
    _, _, hist, _ = _context(username)
    own = [p for p in pb.all_problems() if techniques.uses(e, p) and not p['id'].startswith(variants.PREFIX)]
    solved = lambda p: bool(hist.get(p['id'], {}).get('solved'))
    technique = _entry_technique(e, {(e['technique'] or e['id']): [len(own), sum(1 for p in own if solved(p))]})
    own.sort(key=lambda p: (solved(p), p.get('rating') or 0, p['id']))
    tries = [{**misses._brief(p), 'solved': solved(p)} for p in own[:TRY_COUNT]]
    near = lambda i: (lambda x: x and {'id': x['id'], 'name': x['name']})(
        section['entries'][i] if 0 <= i < len(section['entries']) else None)
    i = e['number'] - 1
    tier = next(t for t in techniques.TIERS if t['tier'] == e['tier'])
    return ok(entry={**e, 'technique': technique}, tier=tier, tries=tries,
              section={k: section[k] for k in ('id', 'name', 'color', 'blurb')} | {'count': len(section['entries'])},
              previous=near(i - 1), next=near(i + 1))


#: How many of the bank's problems the Guide offers beside each entry.
GUIDE_TRIES = 2
#: How many of the bank's problems an entry's own page lists, at its level and a level below and
#: above: (at least, when there are some near enough; at most).
GUIDE_LIST = {0: (guide.AT_LEAST, 20), -1: (6, 6), 1: (6, 6)}


def _guide_bank():
    """The bank's problems the Guide draws on: every one but the practice variants."""
    return [p for p in pb.all_problems() if not p['id'].startswith(variants.PREFIX)]


@router.get('/api/amc/guide')
def guide_outline(username: str = Depends(current_username)):
    """The Guide page (backend/amc/guide.py): each subject's outline in order, every
    entry with its sample problem, its page on the formula sheet, and a couple of
    the bank's problems on its subtopic at its level: the ones that use its
    technique first, then unsolved before solved, easiest first."""
    _, _, hist, _ = _context(username)
    bank = _guide_bank()

    def entry(e):
        sheet = techniques.BY_ID[e['sheet']][0] if e['sheet'] else None
        fits = [p for p in bank if guide.suits(e, p)]
        done = lambda p: bool(hist.get(p['id'], {}).get('solved'))
        fits.sort(key=lambda p: (not (sheet and techniques.uses(sheet, p)), done(p), p.get('rating') or 0, p['id']))
        return {**e, 'topic': {'id': e['topic'], 'name': catalog.TOPIC_BY_ID[e['topic']]['name']},
                'sheet': sheet and {'id': sheet['id'], 'name': sheet['name']},
                'tries': [{**misses._brief(p), 'solved': done(p)} for p in fits[:GUIDE_TRIES]]}

    return ok(levels=guide.LEVELS,
              subjects=[{**s, 'entries': [entry(e) for e in s['entries']]} for s in guide.SUBJECTS])


@router.get('/api/amc/guide/{entry_id}')
def guide_entry(entry_id: str, username: str = Depends(current_username)):
    """One entry's own page (backend/amc/guide.py): the entry in full, with its
    explanation and its formulas; where it sits in its subject; its four
    practice sets as they would be dealt now; and the bank's problems on it, up
    to twenty at its level and a few a level below and above, with how the
    account has done on each."""
    found = guide.BY_ID.get(entry_id)
    if not found:
        return fail('No such entry.')
    e, s = found
    _, _, hist, review_by_id = _context(username)
    bank = _guide_bank()
    status = lambda pid: engine.status_of(pid, hist, review_by_id)
    sheet = techniques.BY_ID[e['sheet']][0] if e['sheet'] else None
    topic = catalog.TOPIC_BY_ID[e['topic']]
    row = lambda p: {**_summary(username, p['id'], hist, review_by_id), 'level_of': planning.level_of(p['rating'])}
    # At its level first, so a problem near the edge of two levels is listed at the entry's,
    # and a problem set on two papers only once.
    lists, seen = {}, set()
    for step, (least, most) in GUIDE_LIST.items():
        rows = [p for p in guide.problems_for(e, bank, step, least) if guide.same(p) not in seen][:most]
        seen.update(guide.same(p) for p in rows)
        lists[step] = [row(p) for p in sorted(rows, key=lambda p: (p.get('rating') or 0, p['id']))]
    at = guide.at_level(e, bank)
    contest = guide.contest_of(e['level'])
    sets = []
    for kind in guide.SETS:
        dealt = guide.deal(e, kind['mode'], bank, status)
        seconds = practice.seconds_for(kind['mode'], contest)
        sets.append({'mode': kind['mode'], 'title': kind['title'], 'about': guide.about(e, kind), 'count': len(dealt),
                     'minutes': -(-seconds * len(dealt) // 60) if seconds else None,
                     'level': guide.set_level(e, kind)[0]})
    entries = s['entries']
    i = entries.index(e)
    brief = lambda x: {'id': x['id'], 'name': x['name'], 'level': x['level'],
                       'topic': {'id': x['topic'], 'name': catalog.TOPIC_BY_ID[x['topic']]['name']}}
    return ok(
        subject={'id': s['id'], 'name': s['name'], 'color': s['color']},
        level={**guide.LEVELS[e['level'] - 1], 'goal': s['goals'][e['level'] - 1]},
        entry={**e, 'explain': guide.explanation(e, s),
               'topic': {'id': topic['id'], 'name': topic['name'], 'summary': topic['summary']},
               'sheet': sheet and {'id': sheet['id'], 'name': sheet['name'], 'formulas': sheet['formulas'],
                                   'tip': sheet['tip']}},
        set_id=guide.set_id(e), sets=sets,
        problems={'level': lists[0], 'below': lists[-1], 'above': lists[1]},
        progress={'solved': sum(status(p['id']) == 'solved' for p in at), 'total': len(at)},
        prev=brief(entries[i - 1]) if i else None, next=brief(entries[i + 1]) if i + 1 < len(entries) else None,
        ladder=[brief(x) for x in entries if x['topic'] == e['topic']])


def _guide_set(found, mode, username):
    """One of a Guide entry's practice sets (backend/amc/guide.py `deal`), in the
    shape of a topic's practice set for the set page and the walk. The kind of
    set the account's answers at the entry's level suggest is marked: the
    warm-up before any is solved, the stretch once most are."""
    e, s = found
    _, _, hist, review_by_id = _context(username)
    status = lambda pid: engine.status_of(pid, hist, review_by_id)
    bank = _guide_bank()
    kind = guide.SET_BY_MODE.get(mode) or guide.SET_BY_MODE['practice']
    dealt = guide.deal(e, kind['mode'], bank, status)
    contest = guide.contest_of(e['level'])
    seconds = practice.seconds_for(kind['mode'], contest)
    at = guide.at_level(e, bank)
    solved = sum(status(p['id']) == 'solved' for p in at)
    suggested = 'learn' if not solved else 'challenge' if solved >= 0.75 * len(at) else 'practice'
    text = '{} Picked for {}: on {}, or using the same idea.'.format(
        guide.about(e, kind), engine.plain(e['name']), catalog.TOPIC_BY_ID[e['topic']]['name'])
    if seconds:
        text += ' {:g} minutes a problem, on one clock.'.format(seconds / 60)
    return {
        'topic': {'id': guide.set_id(e), 'name': e['name'], 'category': s['id']},
        'mode': kind['mode'], 'title': kind['title'], 'instructions': text, 'seconds': seconds,
        'total_seconds': seconds * len(dealt) if seconds else None, 'size': len(dealt),
        'hide_topic': False, 'level': contest, 'mix': None, 'suggested': suggested,
        'modes': [{'id': k['mode'], 'title': k['title']} for k in guide.SETS],
        'problems': [{**_summary(username, p['id'], hist, review_by_id), 'level_of': planning.level_of(p['rating'])}
                     for p in dealt],
        'challenges': [],
        'guide': {'entry': e['id'], 'name': e['name'], 'subject': s['id'], 'subject_name': s['name'],
                  'level': e['level']},
    }


def _topic_next(problems):
    """Up to three problems to do next on a topic, each with the reason: a miss
    to retry, the next step up from the hardest one solved here, and a stretch
    about a point and a half above that."""
    picks = []
    retry = next((p for p in problems if p['status'] in ('missed', 'review')), None)
    if retry:
        picks.append({**retry, 'kind': 'retry',
                      'reason': 'You missed this one. Try it again before you open the solution.'})
    fresh = [p for p in problems if p['status'] == 'new']
    best = max((p['rating'] or 0 for p in problems if p['status'] == 'solved'), default=0)
    step = next((p for p in fresh if (p['rating'] or 0) >= best), None) or (fresh[-1] if fresh else None)
    if step:
        picks.append({**step, 'kind': 'next', 'reason': (
            'The next step up from the hardest one you have solved here ({:g}/10).'.format(best) if best
            else 'The easiest problem here you have not tried. Start with it.')})
    floor = (step['rating'] or 0) if step else best
    aim = max(best, floor) + 1.5
    stretch = [p for p in fresh if (p['rating'] or 0) > floor]
    if stretch:
        far = min(stretch, key=lambda p: abs((p['rating'] or 0) - aim))
        picks.append({**far, 'kind': 'stretch',
                      'reason': 'A stretch, about {:g} on the scale. Give it 15 minutes before any hint.'.format(
                          far['rating'] or 0)})
    return picks


def _drill(drill_id, username):
    """One position drill for the account (backend/amc/drills.py), and the history it was picked from."""
    _, _, hist, review_by_id = _context(username)
    plan = store.plan(username)
    level = plan['target'] if plan else 'AMC 10'
    sat = {m['contest_id'] for m in store.mocks(username) if m.get('contest_id')}
    return drills.build(drill_id, level, hist, username, _today(), sat), hist, review_by_id


@router.get('/api/amc/drills')
def list_drills(username: str = Depends(current_username)):
    """The four position drills (#1-10, 11-15, 16-20, 21-25) for the account's
    contest, each with its clock at the student's pace and what to expect."""
    out = []
    for drill_id, _, _ in drills.DRILLS:
        built, _, _ = _drill(drill_id, username)
        out.append(drills.summary(drill_id, built))
    return ok(drills=out, level=out[0]['level'] if out else 'AMC 10')


@router.get('/api/amc/topics/{topic_id}/set')
def topic_set(topic_id: str, mode: str = 'practice', n: int = 0, username: str = Depends(current_username)):
    """Eight problems in this topic only, picked for one way of training it
    (backend/amc/practice.py): learn, accuracy, timed, mixed, spaced, practice.
    A position drill's id (backend/amc/drills.py) gives that drill, timed, a
    mixed drill's ('mix~' and its topics) one set from all of them, and a Guide
    entry's ('guide~' and its id) one of its four sets (backend/amc/guide.py)."""
    if drills.is_drill(topic_id):
        built, hist, review_by_id = _drill(topic_id, username)
        found = drills.as_set(topic_id, built)
        found['problems'] = [_summary(username, pid, hist, review_by_id) for pid in found['problems']]
        for row in found['problems']:
            row['level_of'] = planning.level_of(row['rating'])
        return ok(**found, mix=None, suggested='timed', modes=[])
    found = guide.set_entry(topic_id)
    if found:
        return ok(**_guide_set(found, mode, username))
    mixed = practice.mix_topics(topic_id)
    if topic_id not in catalog.TOPIC_BY_ID and not mixed:
        return fail('No such topic.')
    attempts, _, hist, review_by_id = _context(username)
    plan = store.plan(username)
    level = plan['target'] if plan else 'AMC 10'
    goal = plan['goal_score'] if plan else engine.DEFAULT_GOALS[level]
    if mixed:
        found = practice.for_user_mixed(mixed, mode, attempts, hist, review_by_id, level, goal, username,
                                        _today(), n or None)
        found['problems'] = [_summary(username, pid, hist, review_by_id) for pid in found['problems']]
        for row in found['problems']:
            row['level_of'] = planning.level_of(row['rating'])
        return ok(**found, modes=[])
    # `n`: the study plan's size for today's set (0 for the usual eight, five for a challenge).
    found = practice.for_user(topic_id, mode, attempts, hist, review_by_id, level, goal, username, _today(), n or None)
    found['problems'] = [_summary(username, pid, hist, review_by_id) for pid in found['problems']]
    for row in found['problems']:
        row['level_of'] = planning.level_of(row['rating'])
    return ok(**found, modes=[{'id': m, 'title': practice.TITLES[m]} for m in practice.MODES])


@router.get('/api/amc/topics/{topic_id}')
def topic(topic_id: str, username: str = Depends(current_username)):
    t = catalog.TOPIC_BY_ID.get(topic_id)
    if not t:
        return fail('No such topic.')
    _, _, hist, review_by_id = _context(username)
    tstats = engine.topic_stats(hist, review_by_id)
    problems = [_summary(username, p['id'], hist, review_by_id) for p in pb.all_problems()
                if p['topic'] == topic_id or topic_id in p['also']]
    problems = _easiest_first(problems)
    siblings = [{'id': s['id'], 'name': s['name']} for s in catalog.TOPICS
                if s['category'] == t['category'] and s['id'] != topic_id]
    techniques = {}
    for p in pb.all_problems():
        if p['topic'] == topic_id or topic_id in p['also']:
            techniques[p['technique']] = techniques.get(p['technique'], 0) + 1
    groups = {}
    for row in problems:
        key = row['technique']
        # The list view shows each problem in full, so a row carries its source and statement.
        groups.setdefault(key, []).append({**_pill(row['id'], hist, review_by_id), 'source': row['source'],
                                           'statement': pb.get(row['id'])['statement']})
    family_order = {tid: i for i, (tid, _) in enumerate(
        (pair for f in catalog.STRATEGY_FAMILIES for pair in f['techniques']))}
    by_strategy = [{'id': k, 'name': 'Official problems' if k == 'official' else catalog.technique_name(k),
                    'idea': catalog.TECHNIQUE_IDEA.get(k, 'Imported contest problems, not yet tagged by strategy.'),
                    'pills': _pills_sorted(v)}
                   for k, v in sorted(groups.items(), key=lambda kv: family_order.get(kv[0], 999))]
    return ok(by_strategy=by_strategy, next=_topic_next(problems),
              topic={**t, **tstats[topic_id],
                     'category_name': catalog.CATEGORY_BY_ID[t['category']]['name']},
              problems=problems, siblings=siblings,
              techniques=[{'id': k, 'name': catalog.technique_name(k), 'count': n}
                          for k, n in sorted(techniques.items(), key=lambda kv: -kv[1])])


# ---------------------------------------------------------------------------
# Contests
# ---------------------------------------------------------------------------
def can_import(username):
    """Only the importer accounts (`temu`) may add or remove official papers:
    they are stored once and shared by every account on this install."""
    return (username or '').strip().lower() in amc_importers()


NOT_IMPORTER = 'Only the temu account can bring contests into AMC Guide.'


def _gradable(contest_id):
    """A contest the site can time and grade: a Step Mock, or an official paper
    whose every problem and answer has been imported. None otherwise."""
    if contest_id in catalog.MOCK_BY_ID:
        return catalog.MOCK_BY_ID[contest_id]
    past = catalog.PAST_BY_ID.get(contest_id)
    if not past:
        return None
    ids = [official.problem_id(contest_id, n) for n in range(1, past['count'] + 1)]
    if not all(pb.get(pid) for pid in ids):
        return None
    return {'id': contest_id, 'name': past['name'], 'level': past['level'], 'problems': ids}


def _mock_difficulty(mock):
    """How hard a mock plays against a real paper of its level: the mean of its
    problems' own ratings and of a real paper's, on AMC Guide's 1-12 scale."""
    from backend.amc.scale import SCALE_BY_NUMBER
    ratings = [pb.get(pid)['rating'] for pid in mock['problems'] if pb.get(pid)]
    real = SCALE_BY_NUMBER[mock['level']]
    if not ratings:
        return None
    average, typical = sum(ratings) / len(ratings), sum(real) / len(real)
    return {'average': round(average, 1), 'real': round(typical, 1), 'vs_real': round(average - typical, 1)}


@router.get('/api/amc/contests')
def contests(username: str = Depends(current_username)):
    mocks = store.mocks(username)
    by_contest = {}
    for m in mocks:
        by_contest.setdefault(m['contest_id'], []).append(_mock_brief(m))
    mock_rows = []
    for m in catalog.MOCKS:
        mine = by_contest.get(m['id'], [])
        mock_rows.append({**{k: v for k, v in m.items() if k != 'problems'}, **catalog.FORMATS[m['level']],
                          'attempts': len(mine), 'best': max((x['score'] for x in mine), default=None),
                          'difficulty': _mock_difficulty(m)})
    imported = official.imported_contests()
    written = {}
    for p in official.all_problems():
        if p['solution']:
            written[p['contest']] = written.get(p['contest'], 0) + 1
    years = {}
    for c in catalog.PAST:
        mine = by_contest.get(c['id'], [])
        years.setdefault(c['year'], []).append({**c, 'logged': mine[0] if mine else None,
                                                'imported': imported.get(c['id'], 0),
                                                'written': written.get(c['id'], 0),
                                                'sittings': len(mine),
                                                'best': max((m['score'] for m in mine), default=None)})
    return ok(mocks=mock_rows,
              years=[{'year': y, 'contests': rows} for y, rows in sorted(years.items(), reverse=True)],
              history=[_mock_brief(m) for m in mocks][:20],
              formats=catalog.FORMATS,
              can_import=can_import(username),
              imported=sum(1 for cid, n in imported.items()
                           if n == catalog.PAST_BY_ID[cid]['count']))


@router.get('/api/amc/contests/{contest_id}')
def contest(contest_id: str, username: str = Depends(current_username)):
    c = catalog.contest(contest_id)
    if not c:
        return fail('No such contest.')
    mine = [_mock_brief(m) for m in store.mocks(username) if m['contest_id'] == contest_id]
    gradable = _gradable(contest_id)
    if c['kind'] == 'past' and not gradable:
        # Part brought in (the dataset imports leave gaps): those problems can
        # be practised one at a time, so the page says which they are.
        partial = sorted(p['number'] for p in official.all_problems() if p['contest'] == contest_id)
        return ok(contest={**c, 'imported': False}, problems=[], history=mine, can_import=can_import(username),
                  partial=partial, results=results.paper(contest_id))
    _, _, hist, review_by_id = _context(username)
    problems = []
    for number, pid in enumerate(gradable['problems'], start=1):
        p = engine.public(pb.get(pid))
        problems.append({'number': number, **p, 'status': engine.status_of(pid, hist, review_by_id),
                         'progress': _progress(hist.get(pid))})
    info = {k: v for k, v in c.items() if k != 'problems'}
    if c['kind'] == 'past':
        info['imported'] = True
    else:
        info['difficulty'] = _mock_difficulty(gradable)
    # The score plan in a line, for the cover page (backend/amc/scoreplan.py).
    level, plan = gradable['level'], store.plan(username)
    cover = scoreplan.brief(scoreplan.build(hist, level, _goal_for(plan, level), store.mocks(username), _today()))
    return ok(contest=info, problems=problems, history=mine, can_import=can_import(username),
              score_plan=cover,
              unlocked=c['kind'] == 'past' and store.unlocked(username, contest_id),
              sitting=store.sitting(username, contest_id),
              results=results.paper(contest_id) if c['kind'] == 'past' else None)


class SittingBody(BaseModel):
    used: float = 0
    answers: Dict[str, Union[str, int, None]] = {}
    flags: List[int] = []
    #: {number: how sure}, for the answers marked with one (backend/amc/confidence.py).
    confidence: Dict[str, Optional[str]] = {}


@router.put('/api/amc/contests/{contest_id}/sitting')
def save_sitting(contest_id: str, body: SittingBody, username: str = Depends(current_username)):
    """Keep a timed contest in progress, so a reload or another device resumes
    it where its clock left off. The answer sheet is checked against the paper:
    only its problem numbers, and only answers the bubble sheet could give."""
    mock = _gradable(contest_id)
    if not mock:
        return fail('That contest cannot be sat here.')
    count = len(mock['problems'])
    limit = 60 * ((catalog.contest(contest_id) or {}).get('minutes') or 180)
    answers = {}
    for key, value in body.answers.items():
        text = '' if value is None else str(value).strip().upper()
        if not key.isdigit() or not 1 <= int(key) <= count or len(text) > 3:
            return fail('That answer sheet does not fit this paper.')
        if text:
            answers[str(int(key))] = text
    flags = sorted({n for n in body.flags if 1 <= n <= count})
    store.save_sitting(username, contest_id, min(max(0.0, body.used), float(limit)), answers, flags,
                       confidence.clean_map(body.confidence, count))
    return ok(sitting=store.sitting(username, contest_id))


@router.delete('/api/amc/contests/{contest_id}/sitting')
def discard_sitting(contest_id: str, username: str = Depends(current_username)):
    """Leave a contest without handing it in: nothing is graded."""
    store.clear_sitting(username, contest_id)
    return ok()


class UnlockBody(BaseModel):
    on: bool = True


@router.put('/api/amc/contests/{contest_id}/unlock')
def unlock_contest(contest_id: str, body: UnlockBody, username: str = Depends(current_username)):
    """Show an official paper's problems before sitting it (or lock it again)."""
    if contest_id not in catalog.PAST_BY_ID:
        return fail('Only an official paper is locked before a sitting.')
    store.set_unlocked(username, contest_id, body.on)
    return ok(unlocked=body.on)


def _progress(h):
    """How a problem stands for the contest page's grid: 'first' (right first
    time), 'fixed' (right after a miss), 'open' (missed and not yet put right)
    or 'new'."""
    if not h:
        return 'new'
    if h['solved']:
        return 'first' if h['first_correct'] else 'fixed'
    return 'open'


@router.get('/api/amc/contests/{contest_id}/key')
def contest_key(contest_id: str, username: str = Depends(current_username)):
    """An official paper's answer key and AMC Guide's write-ups, for the contest
    page to unfold on request. Kept out of `contest` because the timed sitting
    loads that one."""
    past = catalog.PAST_BY_ID.get(contest_id)
    gradable = _gradable(contest_id) if past else None
    if not gradable:
        return fail('That paper is not in AMC Guide.')
    rows = []
    for number, pid in enumerate(gradable['problems'], start=1):
        p = pb.get(pid)
        rows.append({'number': number, 'id': pid, 'answer': str(engine.key_text(p)), 'solution': p['solution'],
                     'insight': p['insight'], 'trap': p['trap']})
    return ok(key=rows, written=sum(1 for r in rows if r['solution']))


class ImportBody(BaseModel):
    problems: str = ''
    key: str = ''
    save: bool = False


@router.post('/api/amc/contests/{contest_id}/import')
def import_contest(contest_id: str, body: ImportBody, username: str = Depends(current_username)):
    """Parse a pasted contest and its answer key. With `save`, store it.

    Without `save` this is a preview: what was found, and what is missing, so
    the page can show the reader the result before anything is written.
    """
    if not can_import(username):
        return fail(NOT_IMPORTER, status=403)
    c = catalog.PAST_BY_ID.get(contest_id)
    if not c:
        return fail('No such contest.')
    if len(body.problems) > 400_000 or len(body.key) > 20_000:
        return fail('That is far longer than one contest.')
    count = c['count']
    parsed, key, issues, complete = official.check(contest_id, body.problems, body.key)
    key_ok = len(key) == count
    preview = [{'number': p['number'], 'statement': p['statement'], 'choices': p['choices'],
                'diagram': bool(p['diagram']), 'topic': official.guess_topic(p['statement']),
                'answer': key[p['number'] - 1] if key_ok else None} for p in parsed]
    if body.save:
        if not complete:
            return fail(' '.join(issues) or 'Nothing to import.', issues=issues, preview=preview)
        official.save_contest(contest_id, parsed, key, username)
    return ok(preview=preview, issues=issues, saved=bool(body.save), count=count, complete=complete,
              diagrams=sum(1 for p in parsed if p['diagram']))


@router.get('/api/amc/official/batches')
def import_batches(username: str = Depends(current_username)):
    """Links that fetch the wiki source of every paper not yet imported, a
    batch of contests to a link, newest first."""
    if not can_import(username):
        return fail(NOT_IMPORTER, status=403)
    imported = official.imported_contests()
    missing = [c['id'] for c in catalog.PAST if imported.get(c['id'], 0) < c['count']]
    return ok(batches=official.batch_urls(missing), missing=len(missing), total=len(catalog.PAST))


class BundleBody(BaseModel):
    text: str = ''
    save: bool = False


@router.post('/api/amc/official/import')
def import_bundle(body: BundleBody, username: str = Depends(current_username)):
    """Check (and with `save`, store) every contest in pasted AoPS API pages."""
    if not can_import(username):
        return fail(NOT_IMPORTER, status=403)
    if len(body.text) > 40_000_000:
        return fail('That is more than this importer takes at once. Paste fewer batches.')
    rows = official.import_bundle(body.text, body.save, username)
    if not rows:
        return fail('No contest pages were found in that. Paste the whole page the batch link opens.')
    return ok(contests=rows, saved=sum(1 for r in rows if r['saved']))


@router.delete('/api/amc/contests/{contest_id}/import')
def remove_import(contest_id: str, username: str = Depends(current_username)):
    if not can_import(username):
        return fail(NOT_IMPORTER, status=403)
    if contest_id not in catalog.PAST_BY_ID:
        return fail('No such contest.')
    official.remove(contest_id)
    return ok()


class SubmitBody(BaseModel):
    answers: Dict[str, Union[str, int, None]] = {}
    seconds: Seconds = 0
    confidence: Dict[str, Optional[str]] = {}


@router.post('/api/amc/contests/{contest_id}/submit')
def submit(contest_id: str, body: SubmitBody, username: str = Depends(current_username)):
    mock = _gradable(contest_id)
    if not mock:
        return fail('Import this contest first, or log the score you got on it.')
    graded = engine.score_mock(mock, {k: ('' if v is None else str(v)) for k, v in body.answers.items()})
    today = _today()
    reviews = {r['problem_id']: r for r in store.reviews(username)}
    statements = []
    answers = {}
    attempt_ids = {}
    sure = confidence.clean_map(body.confidence, len(mock['problems']))
    for row in graded['rows']:
        answers[str(row['number'])] = row['given']
        correct = row['result'] == 'correct'
        if row['result'] != 'blank':
            attempt_ids[str(row['number'])] = store.new_id()
            statements.append(store.attempt_rows(username, row['problem_id'], row['given'], correct, 0, 'mock',
                                                 attempt_id=attempt_ids[str(row['number'])],
                                                 confidence=sure.get(str(row['number']), '')))
        # A blank is still a problem you could not do: it goes to review
        # without counting as an attempt.
        new_review = engine.after_answer(reviews.get(row['problem_id']), row['problem_id'], correct, today)
        if new_review:
            statements += store.review_upsert(username, new_review)
            reviews[row['problem_id']] = new_review
    # Which problems this sitting was, in order, so a mock that is later
    # reordered or revised is still graded against what was actually asked.
    answers['_ids'] = list(mock['problems'])
    # Each answer's attempt, so a miss's reason given on the report lands on it.
    answers['_attempts'] = attempt_ids
    mock_id, insert = store.mock_row(username, contest_id, 'mock', answers, graded['score'], graded['correct'],
                                     graded['wrong'], graded['blank'], body.seconds)
    statements.append(insert)
    # Handed in: the sitting in progress is over.
    statements.append(store.clear_sitting_sql(username, contest_id))
    store.write(statements)
    return ok(id=mock_id)


@router.get('/api/amc/mocks/{mock_id}')
def mock_result(mock_id: str, username: str = Depends(current_username)):
    row = store.mock(username, mock_id)
    if not row or row['kind'] != 'mock':
        return fail('No such mock.')
    graded = _graded_rows(row)
    if graded is None:
        return fail('That contest is no longer available.')
    mock = graded['mock']
    report = engine.mock_report(mock, graded)
    given = {(r['ref'], r['problem_id']): r['reason'] for r in store.miss_reasons(username)}
    # The sitting against the score plan the student had that day.
    attempts, mocks, plan = store.attempts(username), store.mocks(username), store.plan(username)
    against = scoreplan.review(row, graded['rows'], attempts, mocks,
                               reason_of=lambda g: given.get((_mock_ref(row, g), g['problem_id'])),
                               goal=_goal_for(plan, mock['level']))
    problems = []
    for r in graded['rows']:
        p = pb.get(r['problem_id'])
        missed = r['result'] != 'correct'
        problems.append({**r, 'rating': p.get('rating'), 'statement': p['statement'], 'topic_name': catalog.TOPIC_BY_ID[p['topic']]['name'],
                         'solution': p['solution'], 'insight': p['insight'], 'trap': p['trap'],
                         'choices': p['choices'], 'diagram': p.get('diagram') or '',
                         # Why it was missed, and the reasons that fit (a blank's are fewer).
                         'miss_reason': given.get((_mock_ref(row, r), r['problem_id'])) if missed else None,
                         'reasons': misses.choices(blank=r['result'] == 'blank') if missed else None,
                         'plan_zone': against['zones'].get(r['number']) if against else None})
    others = [m for m in mocks if m['contest_id'] == row['contest_id'] and m['kind'] == 'mock']
    return ok(result={**_mock_brief(row), **catalog.FORMATS[mock['level']]},
              contest={'id': mock['id'], 'name': mock['name'], 'level': mock['level'],
                       'official': mock['id'] in catalog.PAST_BY_ID},
              rows=problems, report=report,
              attempts=[_mock_brief(m) for m in others],
              plan=_plan_review(against))


# ---------------------------------------------------------------------------
# Score plan: how to sit the paper (backend/amc/scoreplan.py)
# ---------------------------------------------------------------------------
def _goal_for(plan, level):
    """The goal on `level`: the study plan's, when it is the plan's contest."""
    return plan['goal_score'] if plan and plan['target'] == level else engine.DEFAULT_GOALS[level]


def _plan_review(found):
    """A sitting's review against the plan, as the pages show it."""
    if not found:
        return None
    return {k: v for k, v in found.items() if k != 'zones'}


@router.get('/api/amc/score-plan')
def score_plan(level: str = '', goal: Optional[float] = None, username: str = Depends(current_username)):
    plan = store.plan(username)
    target = plan['target'] if plan else 'AMC 10'
    level = level if level in scoreplan.GOALS else target
    default = _goal_for(plan, level)
    attempts, _, hist, _ = _context(username)
    mocks = store.mocks(username)
    built = scoreplan.build(hist, level, default if goal is None else goal, mocks, _today())
    given = {(r['ref'], r['problem_id']): r['reason'] for r in store.miss_reasons(username)}
    sittings, read = [], []
    for m in sorted(mocks, key=lambda m: m['at'], reverse=True):
        if m['kind'] != 'mock' or mockscore.contest_level(m['contest_id']) != level:
            continue
        graded = _graded_rows(m)
        found = graded and scoreplan.review(
            m, graded['rows'], attempts, mocks, goal=built['goal'],
            reason_of=lambda g, m=m: given.get((_mock_ref(m, g), g['problem_id'])))
        if not found:
            continue
        sittings.append({**_mock_brief(m), 'review': _plan_review(found)})
        read.append({'id': m['id'], 'name': sittings[-1]['name'], 'at': m['at'], 'level': level,
                     'rows': graded['rows'], 'zones': found['zones'], 'lost_guessing': found['lost_guessing'],
                     'reason_of': lambda g, m=m: given.get((_mock_ref(m, g), g['problem_id']))})
        if len(sittings) == 5:
            break
    mistakes = execution.analysis(level, built, read)
    # The scores behind "average": the sittings read above, else the scores logged by hand.
    scores = [s['score'] for s in sittings] or [m['score'] for m in mocks if m['kind'] == 'logged'
                                                and mockscore.contest_level(m['contest_id']) == level][-5:]
    right_at = {}
    for a in attempts:
        if a['correct']:
            right_at[a['problem_id']] = max(str(a['at']), right_at.get(a['problem_id'], ''))
    return ok(target=target, default_goal=default, plan=built, sittings=sittings, execution=mistakes,
              strategy=execution.strategy(built, read, mistakes, scores,
                                          lambda m: right_at.get(m['problem_id'], '') > str(m['at'])),
              confidence=confidence.analysis(attempts))


class LogBody(BaseModel):
    score: float
    note: Optional[str] = ''


@router.post('/api/amc/contests/{contest_id}/log')
def log_score(contest_id: str, body: LogBody, username: str = Depends(current_username)):
    c = catalog.PAST_BY_ID.get(contest_id)
    if not c:
        return fail('No such contest.')
    if body.score < 0 or body.score > c['max']:
        return fail('A {} score is between 0 and {}.'.format(c['level'], c['max']))
    if c['level'] != 'AIME' and (body.score * 2) != int(body.score * 2):
        return fail('AMC scores are multiples of 1.5 (6 per right answer, 1.5 per blank).')
    _, insert = store.mock_row(username, contest_id, 'logged', {}, body.score, 0, 0, 0, 0,
                               (body.note or '').strip()[:300])
    store.write([insert])
    return ok()


@router.delete('/api/amc/mocks/{mock_id}')
def delete_mock(mock_id: str, username: str = Depends(current_username)):
    store.mock_delete(username, mock_id)
    return ok()


# ---------------------------------------------------------------------------
# Study plan
# ---------------------------------------------------------------------------
def _build_plan(plan, today, attempts, reviews, hist, tstats, every_score, username):
    """The weeks, today's checklist and what they were built from (backend/amc/plan_view.py),
    with today's review set at the account's own size."""
    return plan_view.build(plan, today, attempts, reviews, hist, tstats, every_score,
                           plan_view.review_set_size(username))


def _plan_payload(username):
    plan = store.plan(username)
    if not plan:
        return ok(plan=None, defaults=_defaults(),
                  ai={'available': coach.available(), 'label': coach.provider_label()})
    today = _today()
    attempts, reviews, hist, review_by_id = _context(username)
    tstats = engine.topic_stats(hist, review_by_id)
    built = _build_plan(plan, today, attempts, reviews, hist, tstats, store.mocks(username), username)
    study, weeks = built['study'], built['weeks']
    relevant = [t for t in catalog.TOPICS if plan['target'] in t['levels']]
    shown = {k: v for k, v in plan.items() if k not in ('kept', 'user')}
    return ok(plan={**shown, 'days_left': (date.fromisoformat(plan['exam_date']) - today).days},
              ai={'available': coach.available(), 'label': coach.provider_label()},
              weeks=weeks, today=built['today'], day=built['day'], consistency=built['consistency'],
              projected=built['projected'], start=built['start'], level=built['level'],
              coverage=[{'id': t['id'], 'name': t['name'], 'category': t['category'],
                         'mastery': tstats[t['id']]['mastery'], 'weight': t['weight'],
                         'attempted': tstats[t['id']]['attempted']}
                        for t in sorted(relevant, key=lambda t: (t['category'], t['name']))],
              priorities=study['topics'][:10], kinds=study['kinds'],
              weakest=planning.weakest(study['topics']),
              difficulty={'ceiling': study['ceiling'], 'mix': study['mix'], 'levels': planning.LEVELS},
              defaults=_defaults())


def _defaults():
    """Next November's AMC 10/12 and next February's AIME, as starting dates."""
    today = _today()
    amc = date(today.year, 11, 5)
    if amc <= today:
        amc = date(today.year + 1, 11, 5)
    aime = date(today.year, 2, 5)
    if aime <= today:
        aime = date(today.year + 1, 2, 5)
    return {'dates': {'AMC 10': amc.isoformat(), 'AMC 12': amc.isoformat(), 'AIME': aime.isoformat()},
            'goals': engine.DEFAULT_GOALS}


@router.get('/api/amc/plan')
def get_plan(username: str = Depends(current_username)):
    return _plan_payload(username)


class PlanBody(BaseModel):
    target: str
    exam_date: str
    goal_score: float
    hours: int
    #: What the student tells the coach. See `_details`.
    details: Optional[dict] = None


def _details(raw):
    """The intake answers, bounded: known keys only, lengths capped."""
    raw = raw or {}
    out = {}
    if raw.get('experience') in coach.EXPERIENCE:
        out['experience'] = raw['experience']
    if str(raw.get('grade') or '') in ('6', '7', '8', '9', '10', '11', '12', 'Other'):
        out['grade'] = str(raw['grade'])
    try:
        if raw.get('last_score') not in (None, ''):
            out['last_score'] = max(0.0, min(150.0, float(raw['last_score'])))
    except (TypeError, ValueError):
        pass
    try:
        if raw.get('days_per_week') not in (None, ''):
            out['days_per_week'] = max(1, min(7, int(raw['days_per_week'])))
    except (TypeError, ValueError):
        pass
    # How many topics a week, and whether a set is one topic or the week's shuffled together.
    try:
        if raw.get('topics_per_week') not in (None, ''):
            low, high = engine.TOPICS_RANGE
            out['topics_per_week'] = max(low, min(high, int(raw['topics_per_week'])))
    except (TypeError, ValueError):
        pass
    if raw.get('drill_style') in engine.DRILL_STYLES:
        out['drill_style'] = raw['drill_style']
    # Which weekdays they study (0 = Monday), if they chose: then that many days a week.
    days = sorted({d for d in (raw.get('study_days') or []) if isinstance(d, int) and 0 <= d <= 6})
    if days:
        out['study_days'] = days
        out['days_per_week'] = len(days)
    # How strong they feel in each subject, and a note on each (both optional).
    cats = {c['id'] for c in catalog.CATEGORIES}
    subjects = {k: v for k, v in (raw.get('subjects') or {}).items() if k in cats and v in ('weak', 'ok', 'strong')}
    if subjects:
        out['subjects'] = subjects
    notes = {k: str(v).strip()[:200] for k, v in (raw.get('subject_notes') or {}).items()
             if k in cats and str(v or '').strip()}
    if notes:
        out['subject_notes'] = notes
    for key in ('strong', 'weak'):
        ids = [t for t in (raw.get(key) or []) if isinstance(t, str) and t in catalog.TOPIC_BY_ID]
        if ids:
            out[key] = ids[:12]
    for key, limit in (('resources', 300), ('notes', 1000)):
        text = str(raw.get(key) or '').strip()
        if text:
            out[key] = text[:limit]
    return out


@router.put('/api/amc/plan')
def save_plan(body: PlanBody, username: str = Depends(current_username)):
    if body.target not in catalog.FORMATS:
        return fail('Pick AMC 10, AMC 12 or AIME.')
    try:
        exam = date.fromisoformat(body.exam_date)
    except ValueError:
        return fail('That date is not valid.')
    if exam <= _today():
        return fail('The exam date has to be in the future.')
    if exam > _today() + timedelta(days=730):
        return fail('Pick an exam within the next two years.')
    top = catalog.FORMATS[body.target]['max']
    if not 0 < body.goal_score <= top:
        return fail('A {} goal is between 0 and {}.'.format(body.target, top))
    hours = max(1, min(40, int(body.hours)))
    existing = store.plan(username)
    given = _details(body.details) if body.details is not None else None
    # The plan before is over once its contest has been: this one is the next,
    # started afresh (its weeks from today, no coach's plan, no ticks), and
    # like any new plan its blanks are filled from every answer and score
    # since the account was made (backend/amc/intake.py).
    over = bool(existing) and existing['exam_date'] < _today().isoformat()
    if not existing or over:
        attempts, _, hist, _ = _context(username)
        details, _ = intake.fill(given or {}, body.target, attempts, hist, store.mocks(username), _today(),
                                 existing)
        store.save_plan(username, body.target, exam.isoformat(), body.goal_score, hours, {}, details, fresh=over)
        return _plan_payload(username)
    if given is not None:
        # A filled-in answer left as it was still says where it came from.
        was = existing['details']
        kept = {k: how for k, how in (was.get('filled') or {}).items() if given.get(k) == was.get(k)}
        if kept:
            given['filled'] = kept
    store.save_plan(username, body.target, exam.isoformat(), body.goal_score, hours, existing['checks'], given)
    return _plan_payload(username)


class CoachBody(BaseModel):
    #: Answers to the coach's follow-up questions: {question: answer}.
    answers: Optional[Dict[str, str]] = None


@router.post('/api/amc/plan/coach')
def coach_plan(body: CoachBody, username: str = Depends(current_username)):
    """Have the configured AI model write (or refine) the study plan."""
    plan = store.plan(username)
    if not plan:
        return fail('Make a plan first.')
    today = _today()
    attempts, reviews, hist, review_by_id = _context(username)
    tstats = engine.topic_stats(hist, review_by_id)
    every_score = store.mocks(username)
    projected = mockscore.projected_score(hist, plan['target'], every_score, today)
    mocks = [_mock_brief(m) for m in every_score]
    counts = {'due': sum(1 for r in reviews if r['status'] == 'active' and r['due'] <= today.isoformat()),
              'active': sum(1 for r in reviews if r['status'] == 'active'),
              'mastered': sum(1 for r in reviews if r['status'] == 'mastered')}
    answers = {str(q)[:300]: str(a)[:600] for q, a in (body.answers or {}).items()}
    try:
        built = _build_plan(plan, today, attempts, reviews, hist, tstats, every_score, username)
        study = dict(built['study'], start=built['start'])
        # The week the plan is in, numbered as the page numbers it, so the
        # coach's phases and milestones line up with the weeks shown.
        current = next((w for w in built['weeks'] if w['current']), None)
        if current:
            study['week'] = {'number': current['number'], 'of': len(built['weeks']), 'phase': current['phase'],
                             'focus': ['{} ({})'.format(f['name'], f['mode_label'].lower()) for f in current['focus']]}
        written = coach.write_plan(plan, plan['details'], tstats, projected, mocks, counts, answers, today, study)
    except planner.PlannerUnavailable as exc:
        return fail(str(exc))
    store.save_coach(username, written, coach.provider_label())
    return _plan_payload(username)


@router.delete('/api/amc/plan')
def clear_plan(username: str = Depends(current_username)):
    store.delete_plan(username)
    return ok()


class CheckBody(BaseModel):
    key: str
    done: bool


@router.post('/api/amc/plan/check')
def check(body: CheckBody, username: str = Depends(current_username)):
    plan = store.plan(username)
    if not plan:
        return fail('Make a plan first.')
    day = _today().isoformat()
    # Only the last two weeks of ticks are kept; older ones say nothing.
    cutoff = (_today() - timedelta(days=14)).isoformat()
    checks = {d: keys for d, keys in plan['checks'].items() if d >= cutoff}
    # Ticked or unticked by hand: an untick holds even on an item whose
    # progress is met (engine.UNTICKED).
    checks[day] = engine.tick(checks.get(day, []), body.key[:40], body.done)
    store.save_plan(username, plan['target'], plan['exam_date'], plan['goal_score'], plan['hours'], checks)
    # Unticking anything reopens a day already marked complete.
    if not body.done and day in plan['days_done']:
        store.reopen_day(username, day)
    return _plan_payload(username)


class DayBody(BaseModel):
    done: bool = True


@router.post('/api/amc/plan/day')
def mark_day(body: DayBody, username: str = Depends(current_username)):
    """Mark today complete (every item on its list ticked, and confirmed), or reopen it."""
    plan = store.plan(username)
    if not plan:
        return fail('Make a plan first.')
    day = _today().isoformat()
    if not body.done:
        store.reopen_day(username, day)
        return _plan_payload(username)
    attempts, reviews, hist, review_by_id = _context(username)
    built = _build_plan(plan, _today(), attempts, reviews, hist, engine.topic_stats(hist, review_by_id),
                        store.mocks(username), username)
    items = built['today']
    if not items:
        return fail('Nothing is on today\'s list.')
    left = [i['label'] for i in items if not i['done']]
    if left:
        return fail('Tick off everything on today\'s list first: {} still open.'.format(len(left)))
    store.complete_day(username, day, len(items), sum(int(i.get('minutes') or 0) for i in items))
    return _plan_payload(username)


class DayEditBody(BaseModel):
    date: str
    action: str


#: What a day of the plan can be changed to: a rest day, a normal study day, a
#: full one, a mock day, one set more or fewer, or back to what the plan dealt.
DAY_ACTIONS = ('rest', 'study', 'fill', 'mock', 'more', 'less', 'reset')


def _plan_day(built, iso):
    """(the week, the day) of the built plan on the date `iso`, or (None, None)."""
    return next(((w, d) for w in built['weeks'] for d in w.get('days') or [] if d['date'] == iso), (None, None))


def _edit_arranged_day(username, plan, week, day, layout, action):
    """Change a day of a week whose sets the student has dragged about: what
    changes is the day as it now stands, not the day the plan dealt."""
    iso, days = day['date'], week['days']
    current = plan['day_edits'].get(iso) or {'kind': '', 'extra': 0}
    kind, extra = current['kind'], current['extra']
    last = next((b['id'] for b in reversed(day['blocks']) if b['kind'] != 'mock'), None)
    if action == 'rest':
        layout = engine.rest_day(days, layout, iso, _today())
    elif action in ('study', 'fill', 'mock', 'reset'):
        layout = engine.settle_day(layout, iso)
        kind, extra = ('' if action == 'reset' else action), 0
    elif action == 'more':
        back = next((i for i in reversed(layout['off']) if i.startswith(iso + ':')), None)
        if back:
            # A set taken off this day comes back before a new one is added.
            layout = {**layout, 'off': [i for i in layout['off'] if i != back]}
        elif day['rest'] and not day['emptied']:
            kind, extra = 'study', 0
        else:
            extra = min(engine.EXTRA_MAX, extra + 1)
    else:  # less
        if day['rest']:
            return fail('A rest day has nothing to take off.')
        if last is None:
            layout = engine.rest_day(days, layout, iso, _today())
        else:
            layout = engine.take_off(days, layout, iso, [last])
    store.set_day_edit(username, iso, kind, extra)
    store.set_layout(username, week['start'], layout)
    return _plan_payload(username)


@router.post('/api/amc/plan/day/edit')
def edit_day(body: DayEditBody, username: str = Depends(current_username)):
    """Change one day of the study plan, today or later (data/sql/amc.sql
    amc_plan_day_edits; backend/amc/engine.py week_days applies it), and
    return the plan as it now stands."""
    plan = store.plan(username)
    if not plan:
        return fail('Make a plan first.')
    if body.action not in DAY_ACTIONS:
        return fail('No such change.')
    try:
        day = date.fromisoformat(body.date)
    except ValueError:
        return fail('No such day.')
    if day < _today():
        return fail('A day gone by cannot be changed.')
    attempts, reviews, hist, review_by_id = _context(username)
    built = _build_plan(plan, _today(), attempts, reviews, hist, engine.topic_stats(hist, review_by_id),
                        store.mocks(username), username)
    week, found = _plan_day(built, body.date)
    if not found:
        return fail('That day is not in the plan.')
    layout = plan['layouts'].get(week['start'])
    if layout:
        return _edit_arranged_day(username, plan, week, found, layout, body.action)
    current = plan['day_edits'].get(body.date) or {'kind': '', 'extra': 0}
    kind, extra = current['kind'], current['extra']
    action = body.action
    if action == 'reset':
        kind, extra = '', 0
    elif action in ('rest', 'study', 'fill', 'mock'):
        kind, extra = action, 0
    elif action == 'more':
        if found['rest']:
            kind, extra = 'study', 0
        else:
            extra = min(engine.EXTRA_MAX, extra + 1)
    else:  # less
        if found['rest']:
            return fail('A rest day has nothing to take off.')
        if len(found['blocks']) <= 1:
            kind, extra = 'rest', 0
        else:
            extra = max(-engine.EXTRA_MAX, extra - 1)
    # A day changed to what the plan already had is no change.
    if kind == 'rest' and found['planned_rest']:
        kind = ''
    store.set_day_edit(username, body.date, kind, extra)
    return _plan_payload(username)


class BlockMoveBody(BaseModel):
    block: str
    date: str
    index: int = 0


@router.post('/api/amc/plan/day/move')
def move_block(body: BlockMoveBody, username: str = Depends(current_username)):
    """Move one set of the study plan to another place on its day or to another
    day of its week, today or later (data/sql/amc.sql amc_plan_layouts;
    backend/amc/engine.py arrange applies it), and return the plan as it now
    stands."""
    plan = store.plan(username)
    if not plan:
        return fail('Make a plan first.')
    attempts, reviews, hist, review_by_id = _context(username)
    built = _build_plan(plan, _today(), attempts, reviews, hist, engine.topic_stats(hist, review_by_id),
                        store.mocks(username), username)
    week, target = _plan_day(built, body.date)
    if not target:
        return fail('That day is not in the plan.')
    source, block = next(((d, b) for d in week['days'] for b in d['blocks'] if b['id'] == body.block), (None, None))
    if not block:
        return fail('That set is not in this week of the plan.')
    if target['past'] or source['past']:
        return fail('A day gone by cannot be changed.')
    if block.get('done'):
        return fail('A mock already sat stays where it is.')
    layout = engine.move_block(week['days'], plan['layouts'].get(week['start']), body.block, body.date, body.index)
    store.set_layout(username, week['start'], layout)
    return _plan_payload(username)


class DaySwapBody(BaseModel):
    date: str
    to: str


@router.post('/api/amc/plan/day/swap')
def swap_days(body: DaySwapBody, username: str = Depends(current_username)):
    """Trade two days of one week, today or later: how a rest day is dragged to
    the day the student wants off (backend/amc/engine.py swap_days). Returns
    the plan as it now stands."""
    plan = store.plan(username)
    if not plan:
        return fail('Make a plan first.')
    attempts, reviews, hist, review_by_id = _context(username)
    built = _build_plan(plan, _today(), attempts, reviews, hist, engine.topic_stats(hist, review_by_id),
                        store.mocks(username), username)
    week, one = _plan_day(built, body.date)
    if not one:
        return fail('That day is not in the plan.')
    other = next((d for d in week['days'] if d['date'] == body.to), None)
    if not other or other is one:
        return fail('A day trades places with another day of its own week.')
    if one['past'] or other['past']:
        return fail('A day gone by cannot be changed.')
    if any(b.get('done') for d in (one, other) for b in d['blocks']):
        return fail('A mock already sat stays where it is.')
    layout = engine.swap_days(week['days'], plan['layouts'].get(week['start']), body.date, body.to)
    store.set_layout(username, week['start'], layout)
    return _plan_payload(username)


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
@router.get('/api/amc/search')
def search(q: str = '', limit: int = 20, username: str = Depends(current_username)):
    return ok(query=q, **engine.search(q, max(1, min(60, limit))))
