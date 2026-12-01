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
on the 1-12 scale). That score reads the sittings two ways: their totals, each
put on the latest A and B papers for how hard its own paper was, and their
answers problem by problem, each right, wrong or blank at its own rating, so
two sittings with the same total but different problems right read as the
levels they are (mockscore.combined; `reading` keeps both), and it shows what following it scores and the chance it
reaches the goal. With practice alone it is drawn at the practice level and
shows the positions, but no score: a projected score comes from a sitting.

## A sitting against the plan

`review` takes a graded sitting and the plan the student had that day (their
level from everything before it), and counts what the choices cost: wrong
answers where the plan said blank, or that the student said were guesses
(1.5 each against a blank), and banked problems missed (6 a wrong answer, 4.5
a blank). "Following the plan" is the score with those guesses left blank.

## By subject

A typical #21 is not what turns up on the day: the paper's #21 is a counting
problem, or a geometry one, and which it is is plain from reading it. So the
plan is also drawn for each subject (`subject_plan`): the student's level in
it against their overall one (`subject_levels`, from every answer in it,
sittings included, each fitted with the overall level as its prior), and so
each number's zone for a problem in that subject. "Answer counting to #21,
geometry only to #15" is a plan to sit a paper by; "#20-22: only if sure" is
not. How often each subject is the problem at each number (`subject_mix`)
comes from the AMC Guide Mock sets, written in the shape of the real papers,
and weighs each subject's minutes on the clock and its points in the score
the plan expects.

A student's subjects are often close to level with each other while their
topics are not (coordinate geometry and 3D geometry are both geometry), so
the plan also says how far up the paper each topic with enough answers is
worth working (`topic_reach`), and the headline names the topics that go
furthest and stop soonest.

## How sure the score is

What a sitting scores varies for three reasons besides luck on each problem,
and the chance of reaching the goal (`spread`) counts all three:

* **The level itself.** It is read from the sittings, so a level from one
  sitting is much less certain than one from five. Its uncertainty is a single
  sitting's (the problems' luck at that level, and the student's own swing
  from one sitting to the next), over the number of sittings behind it.
* **The paper.** Real papers differ from year to year: the same student scores
  more on an easy one. How much is read from the MAA's results for the recent
  A and B papers (backend/amc/results.py), at the student's own score.
* **The day.** With three or more sittings, how much more their scores swing
  than the problems' luck alone would make them: that swing comes again on
  the day.

The page shows the range the middle 80% of outcomes fall in, not only a
single number, and what makes it as wide as it is.
"""
import math
from datetime import date

from backend.amc import catalog, engine, mockscore, reach, results, smart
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
    """The level whose expected score on a typical paper is `score` (smart.level_for_score)."""
    return smart.level_for_score(level, score)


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
        # The projected score reads the sittings two ways (mockscore.combined):
        # their totals on the latest papers, and which problems were right at
        # each one's own difficulty. Both are kept to say so on the page.
        theta = _level_for_score(level, projection['score'])
        items = projection.get('items')
        reading = {'scores': round(_level_for_score(level, projection['mock']), 1),
                   'shift': items['shift'] if items else 0.0,
                   'answers': items['answers'] if items else 0}
        return {'theta': theta, 'practice': practice, 'se': max(se, 0.4), 'practice_se': se, 'source': 'sittings',
                'sittings': projection['sittings'], 'pace': pace, 'reading': reading}
    return {'theta': practice, 'practice': practice, 'se': se, 'practice_se': se, 'source': 'practice',
            'sittings': 0, 'pace': pace}


# ---------------------------------------------------------------------------
# The plan
# ---------------------------------------------------------------------------
#: The zones a problem is answered in (the rest are left blank, or come last).
ANSWER = ('bank', 'work', 'sure')


def positions(level, theta, practice, pace):
    """Every problem number on a typical paper with its chance, its zone and
    the minutes it is planned to take, the clock applied."""
    rows = []
    for number, rating in enumerate(SCALE_BY_NUMBER[level], start=1):
        c = smart.chance(theta, rating)
        rows.append({'number': number, 'rating': rating, 'chance': c, 'zone': zone_of(level, c),
                     'seconds': smart.seconds_for(pace, practice, rating, level), 'share': 1.0, 'offset': 0.0})
    _clock(level, rows)
    return rows


def _clock(level, rows):
    """What does not fit in the contest's time goes last ('later'), the least
    paying per minute first. Each row counts its `share` of a problem: a
    position's subjects share it by how often each is the problem there."""
    right, blank = worth(level)
    limit, skip = smart.TIME_LIMIT[level], smart.SKIP_COST[level]

    def used():
        return sum(r['share'] * (r['seconds'] if r['zone'] in ANSWER else skip) for r in rows)

    while used() > limit:
        left = [r for r in rows if r['zone'] in ANSWER and r['zone'] != 'bank']
        if not left:
            break
        # Of equal pay, the one furthest up the paper: it is reached last anyway.
        out = min(left, key=lambda r: ((right * r['chance'] - blank) / r['seconds'], -r['number']))
        out['zone'] = 'later'
    for r in rows:
        r['minutes'] = (r['seconds'] if r['zone'] in ANSWER else skip) / 60


# ---------------------------------------------------------------------------
# By subject
# ---------------------------------------------------------------------------
#: The subjects, in the order the page shows them (catalog.CATEGORIES).
SUBJECTS = [c['id'] for c in catalog.CATEGORIES]
SUBJECT_NAME = {c['id']: c['name'] for c in catalog.CATEGORIES}
#: Numbers in a band, when reading which subjects turn up where.
BAND = 5
#: Answers in a subject before its own level is told apart from the overall one on the page.
SUBJECT_MIN = 8
_MIX = {}


def subject_mix(level):
    """{number: {subject: share}}: how often each subject is the problem at
    each number, from the AMC Guide Mock sets (written in the shape of the real
    papers), counted by band of BAND numbers, with half a problem added to
    every subject in a band so none is ruled out."""
    if level not in _MIX:
        tally = {}
        for m in catalog.MOCKS:
            if m['level'] != level or m.get('family') != 'summit':
                continue
            for number, pid in enumerate(m['problems'], start=1):
                p = pb.get(pid)
                subject = catalog.TOPIC_BY_ID.get(p['topic'], {}).get('category') if p else None
                if subject:
                    band = tally.setdefault((number - 1) // BAND, {})
                    band[subject] = band.get(subject, 0) + 1
        out = {}
        for number in range(1, len(SCALE_BY_NUMBER[level]) + 1):
            raw = {s: tally.get((number - 1) // BAND, {}).get(s, 0) + 0.5 for s in SUBJECTS}
            total = sum(raw.values())
            out[number] = {s: v / total for s, v in raw.items()}
        _MIX[level] = out
    return _MIX[level]


def subject_levels(hist, today):
    """(practice level, {subject: {'offset', 'answers'}}): each subject's level
    against the overall practice level, from every first try and retest in it
    (sittings included), fitted with the overall level as its prior
    (smart.TOPIC_SD). A subject with fewer than SUBJECT_MIN answers is taken
    at the overall level: a few answers move a fit further than they tell."""
    points = smart.ability_points(hist, today)
    theta = smart.fit([pt[:3] for pt in points])[0]
    by = {}
    for rating, ok, w, p in points:
        subject = catalog.TOPIC_BY_ID.get(p['topic'], {}).get('category')
        if subject:
            by.setdefault(subject, []).append((rating, ok, w))
    out = {}
    for s in SUBJECTS:
        pts = by.get(s, [])
        own = smart.fit(pts, mean=theta, sd=smart.TOPIC_SD)[0] if len(pts) >= SUBJECT_MIN else theta
        out[s] = {'offset': own - theta, 'answers': len(pts)}
    return theta, out


def subject_plan(level, theta, practice, pace, levels):
    """Every (number, subject) of a paper with its share of that number, the
    chance on it at the student's level in the subject, its zone and minutes,
    the clock applied to the paper as the subjects share it."""
    mix = subject_mix(level)
    cells = []
    for number, rating in enumerate(SCALE_BY_NUMBER[level], start=1):
        for s in SUBJECTS:
            off = levels[s]['offset']
            c = smart.chance(theta + off, rating)
            cells.append({'number': number, 'subject': s, 'share': mix[number][s], 'rating': rating,
                          'offset': off, 'chance': c, 'zone': zone_of(level, c),
                          'seconds': smart.seconds_for(pace, practice + off, rating, level)})
    _clock(level, cells)
    return cells


def _last(rows, zones):
    """The last number whose zone is one of `zones`, or 0."""
    return max((r['number'] for r in rows if r['zone'] in zones), default=0)


#: Answers in a topic before the plan says how far up the paper to take it.
TOPIC_MIN = 8


def topic_reach(level, hist, theta, today):
    """How far up the paper a problem in each topic is worth taking, for the
    contest's topics with TOPIC_MIN answers or more: [{'id', 'name',
    'subject', 'offset', 'answers', 'work_to', 'answer_to'}], at the student's
    level in the topic (backend/amc/reach.py `levels`, as a sitting's review
    reads it) against the level the plan is drawn at. `work_to` is the last
    number worth working (bank or work), `answer_to` the last worth an answer
    at all; read from the chances alone, since the clock is the whole paper's."""
    practice, by_topic = reach.levels(hist, today)
    counts = {}
    for _, _, _, p in smart.ability_points(hist, today):
        for tid in [p['topic']] + list(p.get('also') or []):
            counts[tid] = counts.get(tid, 0) + 1
    table = SCALE_BY_NUMBER[level]
    out = []
    for tid, own in by_topic.items():
        topic = catalog.TOPIC_BY_ID.get(tid)
        if not topic or level not in topic['levels'] or counts.get(tid, 0) < TOPIC_MIN:
            continue
        chances = [smart.chance(theta + own - practice, r) for r in table]
        out.append({'id': tid, 'name': topic['name'], 'subject': topic['category'],
                    'offset': round(own - practice, 1), 'answers': counts[tid],
                    'work_to': max((n for n, c in enumerate(chances, 1) if c >= WORK), default=0),
                    'answer_to': max((n for n, c in enumerate(chances, 1) if c > LINE[level]), default=0)})
    return sorted(out, key=lambda t: (-t['work_to'], -t['offset'], t['name']))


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


def _outcomes(level, rows, t):
    """Per number, (P right, P blank) when the plan in `rows` is followed by a
    student at level `t`: a number's rows (one, or one per subject) share it,
    each answered at its chance or left blank as its zone says."""
    by = {}
    for r in rows:
        pr, pb_ = by.get(r['number'], (0.0, 0.0))
        if r['zone'] in ANSWER:
            pr += r['share'] * smart.chance(t + r['offset'], r['rating'])
        else:
            pb_ += r['share']
        by[r['number']] = (pr, pb_)
    return [by[n] for n in sorted(by)]


def _sitting(level, rows, t):
    """P(score) for one sitting at level `t`: each problem right, blank or
    wrong, on a lattice of the smallest step (1.5 on the AMC, 1 on the AIME)."""
    right, blank = worth(level)
    unit = blank or right
    r_u, b_u = int(round(right / unit)), int(round(blank / unit))
    dist = [1.0]
    for pr, pbk in _outcomes(level, rows, t):
        pw = max(0.0, 1.0 - pr - pbk)
        nxt = [0.0] * (len(dist) + r_u)
        for k, p in enumerate(dist):
            if p:
                nxt[k] += p * pw
                nxt[k + b_u] += p * pbk
                nxt[k + r_u] += p * pr
        dist = nxt
    return {k * unit: p for k, p in enumerate(dist) if p > 1e-12}


def _distribution(level, rows, theta, sd, steps=11):
    """P(score) when the plan is followed, the level spread over `sd` (its own
    uncertainty, the paper's and the day's: `spread`)."""
    if sd <= 1e-9:
        return _sitting(level, rows, theta)
    scores = {}
    grid = [(-2.5 + 5 * i / (steps - 1)) for i in range(steps)]
    weights = [math.exp(-z * z / 2) for z in grid]
    total_w = sum(weights)
    for z, w in zip(grid, weights):
        for s, p in _sitting(level, rows, theta + z * sd).items():
            scores[s] = scores.get(s, 0.0) + p * w / total_w
    return scores


def _mean_var(dist):
    mean = sum(s * p for s, p in dist.items())
    return mean, sum((s - mean) ** 2 * p for s, p in dist.items())


def _quantile(dist, q):
    run = 0.0
    for s in sorted(dist):
        run += dist[s]
        if run >= q - 1e-9:
            return s
    return max(dist)


#: Papers read for how much a paper's difficulty moves a score: the A and B
#: papers (I and II on the AIME) of this many recent years with MAA figures.
PAPER_YEARS = 10
#: The most a student's own swing between sittings is taken to be, in rating points.
FORM_MAX = 1.5
_PAPER = {}


def paper_spread(level, theta):
    """How much the paper moves a student at `theta`, as a standard deviation
    in rating points: on each recent paper with the MAA's figures, the score
    that reads as their typical one on the latest papers (results.adjusted),
    and the level that score stands for on a typical paper."""
    key = (level, round(theta, 1))
    if key not in _PAPER:
        typical = smart._expected(theta, level)
        top = maximum(level)
        # Only a paper with enough figures to read it by: one the MAA has not
        # published yet reads as no different, which is not the same thing.
        papers = sorted((cid for cid, r in results.RESULTS.items()
                         if catalog.PAST_BY_ID.get(cid, {}).get('level') == level
                         and sum(1 for k in results.MATCH_KEYS[level] if r.get(k) is not None) >= 3), reverse=True)
        years = sorted({cid[:4] for cid in papers}, reverse=True)[:PAPER_YEARS]
        shifts = []
        for cid in papers:
            if cid[:4] not in years:
                continue
            lo, hi = 0.0, float(top)
            for _ in range(30):
                mid = (lo + hi) / 2
                if results.adjusted(cid, mid) < typical:
                    lo = mid
                else:
                    hi = mid
            if 0 < hi < top:
                shifts.append(theta - smart.level_for_score(level, hi))
        if len(shifts) >= 3:
            mean = sum(shifts) / len(shifts)
            _PAPER[key] = math.sqrt(sum((d - mean) ** 2 for d in shifts) / (len(shifts) - 1))
        else:
            _PAPER[key] = 0.0
    return _PAPER[key]


def spread(level, rows, theta, practice_se, recent):
    """{'level', 'paper', 'form', 'total', 'slope', 'sittings'}: the standard
    deviations, in rating points, of what the next sitting is drawn from, for a
    plan drawn from `recent` sittings (mockscore.sittings, newest first).

    `slope` is how many points a rating point is worth there, to show each in
    points. The level's uncertainty is a single sitting's (the problems' luck
    at that level, plus the day's swing) over the sittings behind it, weighed
    as the projection weighs them (newest most); never below the practice fit's."""
    up, down = smart._expected(theta + 0.25, level), smart._expected(theta - 0.25, level)
    slope = max((up - down) / 0.5, 0.5)
    _, luck = _mean_var(_sitting(level, rows, theta))
    paper = paper_spread(level, theta)
    form = 0.0
    scores = [s['score'] for s in recent]
    if len(scores) >= 3:
        # From one sitting to the next, so a student getting steadily better
        # does not read as one who swings: half the mean squared step is the
        # variance of a single sitting, whatever the trend.
        seen = sum((a - b) ** 2 for a, b in zip(scores, scores[1:])) / (2 * (len(scores) - 1))
        form = min(FORM_MAX, math.sqrt(max(0.0, seen - luck)) / slope)
    weights = [mockscore.DECAY ** i for i in range(len(scores))]
    n_eff = (sum(weights) ** 2 / sum(w * w for w in weights)) if weights else 0
    single = math.sqrt(luck / slope ** 2 + form ** 2)
    level_sd = max(practice_se, single / math.sqrt(n_eff)) if n_eff else practice_se
    total = math.sqrt(level_sd ** 2 + paper ** 2 + form ** 2)
    return {'level': level_sd, 'paper': paper, 'form': form, 'total': total, 'slope': slope,
            'sittings': len(scores)}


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
    theta = found['theta']
    rows = positions(level, theta, found['practice'], found['pace'])
    # The plan to sit the paper by: each number's zone in each subject.
    _, levels = subject_levels(hist, today)
    cells = subject_plan(level, theta, found['practice'], found['pace'], levels)
    right, blank = worth(level)
    aim = base['arithmetic'][0]['right']
    banked = [r['number'] for r in rows if r['zone'] == 'bank']
    worked = [r['number'] for r in rows if r['zone'] in ('bank', 'work')]
    plan = {
        **base, 'ready': True, 'source': found['source'], 'sittings': found['sittings'],
        # How the level was read from the sittings: their totals, and their
        # answers problem by problem at each one's own difficulty.
        'reading': found.get('reading'),
        'theta': round(theta, 1), 'practice': round(found['practice'], 1),
        'positions': [{'number': r['number'], 'zone': r['zone'], 'chance': round(r['chance'], 2),
                       'minutes': round(r['minutes'], 1)} for r in rows],
        'stretches': stretches(level, rows),
        'subjects': [_subject_row(level, s, levels[s], theta, [c for c in cells if c['subject'] == s])
                     for s in SUBJECTS],
        # The finer cut: how far up the paper each topic with enough answers goes.
        'topics': topic_reach(level, hist, theta, today),
        'work_to': _last(rows, ('bank', 'work')),
        'aim': aim, 'banked': len(banked), 'worked': len(worked),
        # What following the plan by subject takes and expects.
        'expected_right': round(sum(c['share'] * c['chance'] for c in cells if c['zone'] in ANSWER), 1),
        'minutes': round(sum(c['share'] * c['minutes'] for c in cells)), 'limit': smart.TIME_LIMIT[level] // 60,
        'pace_answers': found['pace'][2],
    }
    # A score only from a sitting: practice alone is not one (mockscore.py).
    if found['source'] == 'sittings':
        sp = spread(level, cells, theta, found['practice_se'], mockscore.sittings(mocks, level, today))
        dist = _distribution(level, cells, theta, sp['total'])
        plan['expected'] = round(sum(s * p for s, p in dist.items()) * 2) / 2
        plan['chance'] = round(sum(p for s, p in dist.items() if s >= goal - 1e-9), 2)
        plan['range'] = [_quantile(dist, 0.1), _quantile(dist, 0.9)]
        _, luck = _mean_var(_sitting(level, cells, theta))
        points = lambda sd: round(sd * sp['slope'] * 2) / 2
        plan['spread'] = {'luck': round(math.sqrt(luck) * 2) / 2, 'level': points(sp['level']),
                          'paper': points(sp['paper']), 'form': points(sp['form']) if sp['sittings'] >= 3 else None,
                          'sittings': sp['sittings']}
        # The same paper answered all the way through: what guessing costs.
        every = sum(right * smart.chance(theta, r['rating']) for r in rows)
        plan['answer_all'] = round(every * 2) / 2
    plan['headline'] = _headline(plan)
    return plan


def _subject_row(level, subject, found, theta, cells):
    """One subject's plan for the page: its level against the overall one,
    each number's zone and chance, the runs of one zone, and how far up the
    paper it is worked (bank or work) and answered at all."""
    cells = sorted(cells, key=lambda c: c['number'])
    return {'id': subject, 'name': SUBJECT_NAME[subject], 'offset': round(found['offset'], 1),
            'level': round(theta + found['offset'], 1), 'answers': found['answers'],
            'told': found['answers'] >= SUBJECT_MIN,
            'cells': [{'number': c['number'], 'zone': c['zone'], 'chance': round(c['chance'], 2)} for c in cells],
            'stretches': stretches(level, cells),
            'work_to': _last(cells, ('bank', 'work')), 'answer_to': _last(cells, ANSWER)}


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
    third = _topic_text(plan) or _subject_text(plan)
    return ' '.join(t for t in (first, second, third) if t)


def _topic_text(plan):
    """Where the topics part ways, in a sentence: the three taken furthest up
    the paper beyond where a typical problem stops being worth working, and
    the three that stop soonest; '' without a topic on each side."""
    topics, at = plan.get('topics') or [], plan.get('work_to') or 0
    further = [t for t in topics if t['work_to'] > at][:3]
    sooner = sorted((t for t in topics if t['work_to'] < at), key=lambda t: (t['work_to'], t['offset']))[:3]
    if not further or not sooner:
        return ''
    return 'By topic: work {} through #{}, but {} only through #{}.'.format(
        _names([t['name'] for t in further]), further[0]['work_to'],
        _names([t['name'] for t in sooner]), sooner[0]['work_to'])


def _subject_text(plan):
    """Where the subjects part ways, in a sentence: how far up the paper the
    strongest is worth working, and the weakest; '' when they do not, or too
    few have answers enough to tell."""
    told = [s for s in plan.get('subjects') or [] if s['told']]
    if len(told) < 2:
        return ''
    hi, lo = max(s['work_to'] for s in told), min(s['work_to'] for s in told)
    if hi - lo < 2:
        return ''
    strong = _names([s['name'] for s in told if s['work_to'] == hi])
    weak = _names([s['name'] for s in told if s['work_to'] == lo])
    if not lo:
        return 'By subject: work {} through #{}; {} is not yours to work yet.'.format(strong, hi, weak)
    return 'By subject: work {} through #{}, but {} only through #{}.'.format(strong, hi, weak, lo)


def _names(names):
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]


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
