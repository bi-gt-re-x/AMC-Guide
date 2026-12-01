"""Position drills: twenty problems from one stretch of a real paper, on one clock.

The four stretches are the ones an AMC is sat in: #1-10 (the bank: quick and
sure), #11-15, #16-20 (where most qualifying scores are won or lost) and
#21-25 (pick the one or two that look familiar). A drill is twenty problems
that sat at those numbers on real papers of the student's contest, spread
evenly over the numbers (two of each of #1-10, four of each of the rest), so
it trains that stretch at the difficulty the paper really puts there, not
one topic at a time.

## Which problems

Official problems at those numbers, newest papers first (the latest
difficulty of each number), then AMC Guide's own mock sets for the shape of a
real paper where the officials run out. Dealt last, only when a drill cannot
be filled otherwise:

* the papers the study plan keeps for its mocks: the next ones it will deal
  (`HOLD_NEXT`) and the newest ones kept for its last weeks
  (backend/amc/engine.py `mock_papers`), so a drill does not spoil a paper
  about to be sat on the clock;
* problems the student solved in the last ten days or answered in the last
  four (engine.solved_recently / answered_recently): still remembered.

Problems not met before come first. A drill is the same all day (seeded by
account, drill and date), so reloading does not reshuffle it.

## The clock

Each problem gets the time the student's own pace gives a problem of its
rating at their level (backend/amc/smart.py `pace_model`, `seconds_for`),
and the drill's clock is the sum, to the whole minute: a #21-25 drill is
longer than a #1-10 one, and longer for a student those problems are hard for.
The contest's own pace (three minutes a problem on the AMC) is shown beside
it. The set runs through the topic practice set's page and walk
(pages/amc/PracticeSet.tsx) with the drill's id in place of a topic.
"""
import random
from datetime import date

from backend.amc import catalog, engine, smart
from backend.amc import problems as pb

#: (id, first number, last number) of each drill, top of the paper first.
DRILLS = (('positions-1-10', 1, 10), ('positions-11-15', 11, 15),
          ('positions-16-20', 16, 20), ('positions-21-25', 21, 25))
DRILL_BY_ID = {d[0]: d for d in DRILLS}
SIZE = 20
#: The study plan's next mock papers, kept out of drills.
HOLD_NEXT = 8
#: What each stretch is for, in a line.
ABOUT = {
    'positions-1-10': 'The bank: quick, sure points. Check each one.',
    'positions-11-15': 'Standard AMC problems: where a good score is built.',
    'positions-16-20': 'Where most qualifying scores are won or lost.',
    'positions-21-25': 'The hardest: pick the ones that look familiar.',
}


def is_drill(drill_id):
    return drill_id in DRILL_BY_ID


def drill_level(level):
    """Drills are AMC papers: the AMC 12's for an AIME plan."""
    return level if level in ('AMC 10', 'AMC 12') else 'AMC 12'


def name(drill_id):
    _, lo, hi = DRILL_BY_ID[drill_id]
    return 'Problems {}–{}'.format(lo, hi)


def _positions(level):
    """{problem id: (number on its paper, paper id, official)} for `level`."""
    out = {}
    for p in pb.all_problems():
        if p.get('level') == level and p.get('contest') and p.get('number'):
            out[p['id']] = (int(p['number']), p['contest'], True)
    for m in catalog.MOCKS:
        if m['level'] == level and len(m['problems']) == 25:
            for n, pid in enumerate(m['problems'], start=1):
                out.setdefault(pid, (n, m['id'], False))
    return out


def _held_papers(level, sat):
    """The papers the study plan keeps for its mocks: the next ones it deals
    and the newest it keeps for the last weeks."""
    queue, newest = engine.mock_papers(level, sat)
    return {p['contest'] for p in queue[:HOLD_NEXT]} | {p['contest'] for p in newest}


def _year(contest):
    found = catalog.PAST_BY_ID.get(contest)
    return found['year'] if found else 0


def build(drill_id, level, hist, user='', today=None, sat=()):
    """{'drill', 'level', 'problems': [ids], 'seconds': [per problem], 'theta'}
    for one drill: SIZE problems, spread over its numbers, easiest first."""
    today = today or date.today()
    level = drill_level(level)
    _, lo, hi = DRILL_BY_ID[drill_id]
    numbers = list(range(lo, hi + 1))
    each = SIZE // len(numbers)
    rng = random.Random('{}|{}|{}'.format(user, drill_id, today.isoformat()))
    held_papers = _held_papers(level, set(sat))
    found = _positions(level)
    pool = {n: [] for n in numbers}
    for pid, (n, paper, official) in found.items():
        if n in pool:
            pool[n].append((pid, paper, official))

    def rank(row):
        pid, paper, official = row
        h = hist.get(pid)
        remembered = engine.solved_recently(h, today) or engine.answered_recently(h, today)
        # The plan's mock papers and what is remembered last; then not met
        # before; real papers before mocks; newest first.
        return (paper in held_papers, remembered, pid in hist, not official, -_year(paper), rng.random())

    picked = []
    for n in numbers:
        picked += [r[0] for r in sorted(pool[n], key=rank)[:each]]
    # A number short of problems: the stretch's others fill it.
    if len(picked) < SIZE:
        rest = sorted((r for n in numbers for r in pool[n] if r[0] not in picked), key=rank)
        picked += [r[0] for r in rest[:SIZE - len(picked)]]
    theta, _ = smart.fit([(r, ok, w) for r, ok, w, _ in smart.ability_points(hist, today)])
    pace = smart.pace_model(hist, theta)
    picked.sort(key=lambda pid: (found[pid][0], pb.get(pid)['rating'], pid))
    seconds = [smart.seconds_for(pace, theta, pb.get(pid)['rating'], level) for pid in picked]
    return {'drill': drill_id, 'level': level, 'problems': picked, 'seconds': seconds, 'theta': theta}


def summary(drill_id, built):
    """The drill as the Topics page and the set page show it: its numbers,
    size, clock at the student's pace and at contest pace, and how many the
    student can expect to get right."""
    _, lo, hi = DRILL_BY_ID[drill_id]
    level = built['level']
    total = int(-(-sum(built['seconds']) // 60) * 60)
    expected = sum(smart.chance(built['theta'], pb.get(pid)['rating']) for pid in built['problems'])
    ratings = [pb.get(pid)['rating'] for pid in built['problems']]
    return {
        'id': drill_id, 'name': name(drill_id), 'from': lo, 'to': hi, 'level': level,
        'count': len(built['problems']), 'about': ABOUT[drill_id],
        'total_seconds': total, 'minutes': total // 60,
        'contest_minutes': len(built['problems']) * smart.PACE[level] // 60,
        'expected': round(expected, 1),
        'rating': [min(ratings), max(ratings)] if ratings else None,
    }


def as_set(drill_id, built):
    """The drill in the shape of a topic practice set (backend/amc/practice.py
    `build`), for the set page and the walk: one clock, the drill's id as its
    topic, timed."""
    info = summary(drill_id, built)
    n = info['count']
    return {
        'topic': {'id': drill_id, 'name': info['name'], 'category': ''},
        'mode': 'timed', 'title': '{} drill'.format(info['name']),
        'instructions': '{} problems that sat at #{}–{} on real {} papers, newest first. {} One clock for the '
                        'set: {} minutes, the time your pace gives each at your level (contest pace would be {}).'.format(
                            n, info['from'], info['to'], info['level'], info['about'], info['minutes'],
                            info['contest_minutes']),
        'seconds': round(info['total_seconds'] / n) if n else None,
        'hide_topic': False, 'level': info['level'], 'size': n, 'total_seconds': info['total_seconds'],
        'problems': built['problems'], 'challenges': [], 'pitched_at': round(built['theta'], 2),
        'drill': info,
    }
