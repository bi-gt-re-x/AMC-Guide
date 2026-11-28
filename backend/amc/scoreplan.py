"""The score plan: how to sit the paper, not only what to practice.

The AMC rewards a strategy as well as the mathematics. A right answer is 6
points, a blank 1.5 and a wrong answer nothing, so a blind guess (right one
time in five, 1.2 points on average) loses to leaving it blank, and a student
who answers everything usually scores less than one who knows where to stop.
This turns the ability model the rest of the site uses (backend/amc/smart.py)
into that plan, and then checks every timed sitting against it.

## The plan, position by position

For each problem number on a typical paper (backend/amc/scale.py's
`RATING_BY_NUMBER`), the student's chance of getting it right sorts it into a
zone:

    bank    chance >= BANK      the points: take the time to check them
    work    chance >= WORK      answer once it is worked out
    sure    above the LINE      answer only an answer you trust
    later   above the LINE, but the clock will not reach it: last, if time
    skip    at or below LINE    leave it blank (on the AIME: guess, at the end)

The LINE is where answering stops paying: 25% on the AMC (6 x 0.25 is the
1.5 of a blank), and on the AIME, where a blank and a wrong answer both score
nothing, a small chance is still worth the time once the rest is done. "later"
comes from the clock: the student's own pace (smart.py's `pace_model`) costs
each problem out, and when the answerable ones do not fit in the contest's
time the ones that pay least per minute are moved to the end.

## Which level the plan is drawn at

Practice flatters (backend/amc/mockscore.py says why), so where there are
timed sittings or logged scores at the contest, the plan is drawn at the level
that would score what they did (the projected score, turned back into a level
on the 1-12 scale), and it shows what following it scores and the chance it
reaches the goal. With practice alone it is drawn at the practice level and
shows the positions, but no score: a projected score comes from a sitting.

## A sitting against the plan

`review` takes a graded sitting and the plan the student had that day (their
level from everything before it), and counts what the choices cost: wrong
answers where the plan said blank, or that the student said were guesses
(1.5 each against a blank), and banked problems missed (6 a wrong answer, 4.5
a blank). "Following the plan" is the score with those guesses left blank.
"""
import math
from datetime import date

from backend.amc import engine, mockscore, reach, smart
from backend.amc import problems as pb
from backend.amc.scale import SCALE_BY_NUMBER

#: The chance at or above which a problem is banked, and worked.
BANK = 0.75
WORK = 0.45
#: The chance at or below which answering does not pay, by contest.
LINE = {'AMC 10': 0.25, 'AMC 12': 0.25, 'AIME': 0.1}
#: The goals the page offers, by contest (any goal can be asked for).
GOALS = {'AMC 10': [75, 90, 100, 110, 120, 130, 140], 'AMC 12': [70, 85, 100, 110, 120, 130, 140],
         'AIME': [3, 5, 7, 9, 11, 13]}
#: The score that qualifies for the AIME (fixed from the 2026-27 contests).
QUALIFY = {'AMC 10': 100, 'AMC 12': 85}

ZONES = {
    'bank': {'label': 'Bank it', 'means': 'Your points. Take the time to check each one.'},
    'work': {'label': 'Work it', 'means': 'Answer once you have worked it out.'},
    'sure': {'label': 'Only if sure', 'means': 'Answer only an answer you trust, or one you have cut to three choices.'},
    'later': {'label': 'If there’s time', 'means': 'Worth a try, after everything above is done.'},
    'skip': {'label': 'Leave blank', 'means': 'A blank’s 1.5 points beat a guess here.'},
}
AIME_SKIP = {'label': 'Last, then guess', 'means': 'Get to it last. A wrong answer costs nothing, so put one down.'}


def worth(level):
    """(points for a right answer, points for a blank)."""
    return (1, 0) if level == 'AIME' else (6, 1.5)


def maximum(level):
    right, _ = worth(level)
    return right * len(SCALE_BY_NUMBER[level])


def clamp_goal(level, goal):
    return max(0.0, min(float(maximum(level)), float(goal)))


def zone_info(level, zone):
    return AIME_SKIP if zone == 'skip' and level == 'AIME' else ZONES[zone]


def zone_of(level, c):
    """The zone for a chance, before the clock has its say."""
    if c >= BANK:
        return 'bank'
    if c >= WORK:
        return 'work'
    return 'sure' if c > LINE[level] else 'skip'


# ---------------------------------------------------------------------------
# The arithmetic of a goal
# ---------------------------------------------------------------------------
def arithmetic(level, goal):
    """What a score of `goal` takes: [{'right', 'wrong', 'blank', 'score'}],
    the fewest right answers for 0, 1, 2 and 3 wrong ones (the AIME has no
    penalty, so one row)."""
    n = len(SCALE_BY_NUMBER[level])
    if level == 'AIME':
        right = min(n, math.ceil(goal - 1e-9))
        return [{'right': right, 'wrong': 0, 'blank': n - right, 'score': right}]
    rows = []
    for wrong in range(4):
        # 6r + 1.5(n - r - w) >= goal
        right = max(0, math.ceil((goal - 1.5 * n + 1.5 * wrong) / 4.5 - 1e-9))
        if right + wrong > n:
            break
        blank = n - right - wrong
        rows.append({'right': right, 'wrong': wrong, 'blank': blank, 'score': 6 * right + 1.5 * blank})
    return rows


def needed_level(level, goal):
    """The level (1-12 scale) at which the best answer-or-skip play expects
    `goal` on a typical paper, or None if no level does."""
    lo, hi = 0.0, 16.0
    if smart._expected(hi, level) < goal:
        return None
    for _ in range(40):
        mid = (lo + hi) / 2
        if smart._expected(mid, level) >= goal:
            hi = mid
        else:
            lo = mid
    # Up to the half: the level shown has to reach the goal.
    return math.ceil(hi * 2 - 1e-9) / 2


def _level_for_score(level, score):
    """The level whose expected score on a typical paper is `score`."""
    lo, hi = -4.0, 16.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if smart._expected(mid, level) >= score:
            hi = mid
        else:
            lo = mid
    return round((lo + hi) / 2, 2)


# ---------------------------------------------------------------------------
# The level the plan is drawn at
# ---------------------------------------------------------------------------
def standing(hist, level, mocks, today):
    """{'theta', 'practice', 'se', 'source', 'sittings', 'pace'} or None
    before there is enough to go on. `theta` is where the plan is drawn:
    from the sittings where there are some (source 'sittings'), else from
    practice; `practice` is the practice level the pace is measured against."""
    projection = mockscore.projection(hist, level, mocks, today)
    if len(hist) < engine.PROJECTION_MIN and projection['score'] is None:
        return None
    pts = smart.ability_points(hist, today)
    practice, se = smart.fit([(r, ok, w) for r, ok, w, _ in pts])
    pace = smart.pace_model(hist, practice)
    if projection['score'] is not None:
        theta = _level_for_score(level, projection['score'])
        return {'theta': theta, 'practice': practice, 'se': max(se, 0.4), 'source': 'sittings',
                'sittings': projection['sittings'], 'pace': pace}
    return {'theta': practice, 'practice': practice, 'se': se, 'source': 'practice', 'sittings': 0, 'pace': pace}


# ---------------------------------------------------------------------------
# The plan
# ---------------------------------------------------------------------------
def positions(level, theta, practice, pace):
    """Every problem number on a typical paper with its chance, its zone and
    the minutes it is planned to take, the clock applied."""
    table = SCALE_BY_NUMBER[level]
    right, blank = worth(level)
    rows = []
    for number, rating in enumerate(table, start=1):
        c = smart.chance(theta, rating)
        rows.append({'number': number, 'rating': rating, 'chance': c, 'zone': zone_of(level, c),
                     'seconds': smart.seconds_for(pace, practice, rating, level)})
    limit = smart.TIME_LIMIT[level]
    skip = smart.SKIP_COST[level]

    def answering(r):
        return r['zone'] in ('bank', 'work', 'sure')

    def used():
        return sum(r['seconds'] if answering(r) else skip for r in rows)

    # The clock: what does not fit goes last, the least paying per minute first.
    while used() > limit:
        left = [r for r in rows if answering(r) and r['zone'] != 'bank']
        if not left:
            break
        out = min(left, key=lambda r: (right * r['chance'] - blank) / r['seconds'])
        out['zone'] = 'later'
    for r in rows:
        r['minutes'] = r['seconds'] / 60 if answering(r) else skip / 60
    return rows


def stretches(level, rows):
    """Runs of the same zone, in paper order: [{'zone', 'label', 'means',
    'from', 'to', 'minutes', 'low', 'high'}] (chances as whole percents)."""
    out = []
    for r in rows:
        if out and out[-1]['zone'] == r['zone'] and out[-1]['to'] == r['number'] - 1:
            run = out[-1]
            run['to'] = r['number']
            run['minutes'] += r['minutes']
            run['low'] = min(run['low'], r['chance'])
            run['high'] = max(run['high'], r['chance'])
        else:
            info = zone_info(level, r['zone'])
            out.append({'zone': r['zone'], 'label': info['label'], 'means': info['means'],
                        'from': r['number'], 'to': r['number'], 'minutes': r['minutes'],
                        'low': r['chance'], 'high': r['chance']})
    for run in out:
        run['minutes'] = round(run['minutes'])
        run['low'] = round(run['low'] * 100)
        run['high'] = round(run['high'] * 100)
    return out


def _distribution(level, rows, theta, se, steps=9):
    """P(score) when the plan is followed: answered problems are right with
    their chance, the rest are blanks, theta spread over its uncertainty."""
    right, blank = worth(level)
    n = len(rows)
    scores = {}
    grid = [(-2 + 4 * i / (steps - 1)) for i in range(steps)]
    weights = [math.exp(-z * z / 2) for z in grid]
    total_w = sum(weights)
    for z, w in zip(grid, weights):
        t = theta + z * se
        answered = [smart.chance(t, r['rating']) for r in rows if r['zone'] in ('bank', 'work', 'sure')]
        dist = [1.0]
        for c in answered:
            nxt = [0.0] * (len(dist) + 1)
            for k, p in enumerate(dist):
                nxt[k] += p * (1 - c)
                nxt[k + 1] += p * c
            dist = nxt
        blanks = n - len(answered)
        for k, p in enumerate(dist):
            s = right * k + blank * blanks
            scores[s] = scores.get(s, 0.0) + p * w / total_w
    return scores


def build(hist, level, goal, mocks, today=None):
    """The score plan for `level` aiming at `goal`, or {'ready': False} before
    there is enough to go on."""
    today = today or date.today()
    goal = clamp_goal(level, goal)
    base = {'level': level, 'goal': goal, 'max': maximum(level), 'count': len(SCALE_BY_NUMBER[level]),
            'arithmetic': arithmetic(level, goal), 'needs': needed_level(level, goal),
            'qualify': QUALIFY.get(level), 'goals': GOALS[level], 'line': LINE[level],
            'zones': {z: zone_info(level, z) for z in ZONES}}
    found = standing(hist, level, mocks, today)
    if not found:
        return {**base, 'ready': False, 'answered': len(hist), 'needed': engine.PROJECTION_MIN}
    rows = positions(level, found['theta'], found['practice'], found['pace'])
    right, blank = worth(level)
    aim = base['arithmetic'][0]['right']
    banked = [r['number'] for r in rows if r['zone'] == 'bank']
    worked = [r['number'] for r in rows if r['zone'] in ('bank', 'work')]
    answered = [r for r in rows if r['zone'] in ('bank', 'work', 'sure')]
    plan = {
        **base, 'ready': True, 'source': found['source'], 'sittings': found['sittings'],
        'theta': round(found['theta'], 1), 'practice': round(found['practice'], 1),
        'positions': [{'number': r['number'], 'zone': r['zone'], 'chance': round(r['chance'], 2),
                       'minutes': round(r['minutes'], 1)} for r in rows],
        'stretches': stretches(level, rows),
        'aim': aim, 'banked': len(banked), 'worked': len(worked),
        'expected_right': round(sum(r['chance'] for r in answered), 1),
        'minutes': round(sum(r['minutes'] for r in rows)), 'limit': smart.TIME_LIMIT[level] // 60,
        'pace_answers': found['pace'][2],
    }
    # A score only from a sitting: practice alone is not one (mockscore.py).
    if found['source'] == 'sittings':
        dist = _distribution(level, rows, found['theta'], found['se'])
        plan['expected'] = round(sum(s * p for s, p in dist.items()) * 2) / 2
        plan['chance'] = round(sum(p for s, p in dist.items() if s >= goal - 1e-9), 2)
        # The same paper answered all the way through: what guessing costs.
        every = sum(right * smart.chance(found['theta'], r['rating']) for r in rows)
        plan['answer_all'] = round(every * 2) / 2
    plan['headline'] = _headline(plan)
    return plan


def _span(numbers):
    """'#1–9' for a run, '#3, #5' otherwise."""
    if not numbers:
        return ''
    if numbers == list(range(numbers[0], numbers[-1] + 1)):
        return '#{}'.format(numbers[0]) if len(numbers) == 1 else '#{}–{}'.format(numbers[0], numbers[-1])
    return ', '.join('#{}'.format(n) for n in numbers)


def _headline(plan):
    level, goal, aim = plan['level'], plan['goal'], plan['aim']
    worked = plan['worked']
    goal_text = '{:g}'.format(goal)
    if level == 'AIME':
        first = '{} on the AIME is {} right.'.format(goal_text, aim)
    else:
        row = plan['arithmetic'][0]
        first = '{} takes {} right with the other {} blank.'.format(goal_text, aim, row['blank'])
    if worked >= aim:
        second = 'You bank or work {}, so {} is in problems you can already do: it is won by care, not by the hard end.'.format(
            worked, goal_text)
    else:
        second = 'You bank or work {} today, so it takes {} more: the next ones up the paper are the ones to learn.'.format(
            worked, aim - worked)
    return first + ' ' + second


def brief(plan):
    """The plan in a line, for a contest's cover page: the stretches by name."""
    if not plan.get('ready'):
        return None
    return {'level': plan['level'], 'goal': plan['goal'],
            'stretches': [{k: s[k] for k in ('zone', 'label', 'from', 'to', 'minutes')} for s in plan['stretches']]}


# ---------------------------------------------------------------------------
# A sitting against the plan
# ---------------------------------------------------------------------------
def _before(rows, at):
    return [r for r in rows if str(r['at']) < str(at)]


def review(sitting, graded_rows, attempts, mocks, reason_of=lambda row: None, goal=None):
    """How the choices in one sitting went against the plan the student had
    that day: {'zones': {number: zone}, 'guesses', 'slips', 'past_line',
    'left', 'lost_guessing', 'lost_slips', 'score', 'plan_score',
    'banked_score', 'goal', 'headline', 'level', 'source'} or None when there
    was too little before it to say."""
    level = mockscore.contest_level(sitting['contest_id'])
    if not level:
        return None
    try:
        day = date.fromisoformat(str(sitting['at'])[:10])
    except ValueError:
        day = date.today()
    earlier = _before(attempts, sitting['at'])
    hist = engine.history(earlier)
    found = standing(hist, level, [m for m in _before(mocks, sitting['at']) if m.get('id') != sitting.get('id')], day)
    if not found:
        return None
    # The problem's own topic, against the student's level in it.
    practice, by_topic = reach.levels(hist, day)
    right, blank = worth(level)
    zones, guesses, slips, past, left = {}, [], [], [], []
    lost_guess = lost_slip = 0.0
    score = 0.0
    for row in graded_rows:
        p = pb.get(row['problem_id'])
        if not p:
            continue
        offset = by_topic.get(p['topic'], practice) - practice
        c = smart.chance(found['theta'] + offset, p['rating'])
        zone = zone_of(level, c)
        zones[row['number']] = zone
        result = row['result']
        score += right if result == 'correct' else blank if result == 'blank' else 0
        if result == 'correct':
            if zone in ('sure', 'skip'):
                past.append(row['number'])
            continue
        if zone == 'bank':
            slips.append({'number': row['number'], 'result': result, 'chance': round(c, 2)})
            lost_slip += right - (blank if result == 'blank' else 0)
        elif result == 'wrong' and level != 'AIME' and (zone == 'skip' or reason_of(row) == 'guess'):
            guesses.append(row['number'])
            lost_guess += blank
        elif result == 'blank' and zone == 'work':
            left.append(row['number'])
    plan_score = score + lost_guess
    banked = plan_score + lost_slip
    goal = clamp_goal(level, goal if goal is not None else engine.DEFAULT_GOALS[level])
    out = {'level': level, 'source': found['source'], 'theta': round(found['theta'], 1),
           'zones': zones, 'guesses': guesses, 'slips': slips, 'past_line': past, 'left': left,
           'lost_guessing': lost_guess, 'lost_slips': lost_slip,
           'score': score, 'plan_score': plan_score, 'banked_score': banked, 'goal': goal}
    out['headline'] = _review_headline(out)
    return out


def _review_headline(r):
    parts = []
    if r['guesses']:
        parts.append('You lost {:g} points guessing on {}; left blank, it was {:g}.'.format(
            r['lost_guessing'], _list(r['guesses']), r['plan_score']))
    if r['slips']:
        nums = [s['number'] for s in r['slips']]
        parts.append('{} {} you bank, and cost {:g}.'.format(
            _list(nums), 'is one' if len(nums) == 1 else 'are ones', r['lost_slips']))
    if not parts:
        return 'No guess cost you points and every problem you bank came in: this sitting went to plan.'
    if r['slips']:
        past = r['banked_score'] >= r['goal'] > r['score']
        parts.append('Played to the plan, it was {:g}{}.'.format(
            r['banked_score'], ', past your goal of {:g}'.format(r['goal']) if past else ''))
    return ' '.join(parts)


def _list(numbers):
    names = ['#{}'.format(n) for n in numbers]
    if len(names) <= 2:
        return ' and '.join(names)
    return ', '.join(names[:-1]) + ' and ' + names[-1]
