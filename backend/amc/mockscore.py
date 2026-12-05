"""The projected score, and where mock sittings lose points.

## Projected score: what the sittings say, not what practice suggests

A projected score has to be one the student would actually get, and the best
evidence of that is what they have actually got: timed sittings here and real
contest scores they logged. Practice flatters: the problems come labelled with
their topic, there is no clock running across 25 of them, and a problem tried
twice counts its better try. A projection from practice alone ran well above
what the same students then scored in a sitting.

So `projection` is

    95%  the recent sittings at that level (newest weighing most), read two
         ways and blended (`combined`):
           - their totals, each official paper's score put on the latest A
             and B papers for how hard its own paper was
             (backend/amc/results.py), and
           - their answers problem by problem (`item_reading`): which
             problems were right, wrong or left blank, each at its own
             rating, fitted to a level and read as a score on a typical
             latest paper
     5%  the practice model (backend/amc/smart.py: problems solved, at the
         difficulty they were solved at)

and with no sitting at that level there is no projected score at all: the
page asks for a timed mock or a logged score instead of showing a practice
number as if it were one. `MODEL_SHARE` is the 5%.

The second reading is there because a total cannot tell two sittings apart
that score the same: getting #1-12 right is not the same level as missing
three easy problems and getting three hard ones, though both score 72. The
site's ability model (backend/amc/smart.py) gives every problem one
difficulty and the same slope, and under it the count right is all a fit can
use, so the answers are also read allowing for slips (`SLIP`): a problem well
within reach is still missed now and then. Then an easy problem missed costs
little (likely a slip) and a hard one right counts in full. The level that
reading finds, against the level it finds for the same sitting with its right
answers on its easiest problems (what a total assumes), is how far the
pattern moves the level (`item_reading`'s 'shift'): nothing for a sitting
that got the easiest ones right. `combined` moves the
totals' level by that much, scaled by the share of the recent results that
have answers to read (logged scores do not), and reads it back as points.
A sitting whose right answers are the easy ones moves little; one whose
misses were easy problems and whose right answers were hard ones moves up.

## Mock mistakes: points lost in sittings, by topic

`mistakes` goes through every recent timed sitting answer by answer and counts,
per topic, the problems got wrong or left blank and the points they cost (6 a
wrong answer and 4.5 a blank against a right one on the AMC; 1 on the AIME).
Analytics lists them under Weaknesses, and the study plan's priorities weigh
them (backend/amc/planning.py `analyze`): a topic that costs points in
sittings gets studied, whatever practice says about it.
"""
from datetime import date, timedelta

from backend.amc import catalog, engine, results, smart

#: The practice model's share of a projected score; the sittings have the rest.
MODEL_SHARE = 0.05
#: The chance a problem well within reach is still missed: a slip.
SLIP = 0.08
#: How far the pattern of answers can move the level, either way (1-12 scale).
SHIFT_MAX = 1.5
#: A blank counts as not solved, at this much of a wrong answer: on the AMC a
#: blank is often a choice not to guess, not proof the problem was out of reach.
BLANK_WEIGHT = 0.5
#: Fewer graded answers than this and the totals alone are read.
ITEM_MIN = 10
#: How far back a sitting still counts toward the projected score, unless the
#: account chose another window in Settings (a sitting's `window_days`, set by
#: backend/amc/store.py `mocks`), and how many of the newest count.
RECENT_DAYS = 180
MAX_SITTINGS = 5
#: Each older sitting weighs this much of the one after it.
DECAY = 0.8


def contest_level(contest_id):
    """'AMC 10', 'AMC 12' or 'AIME' for a past paper or a mock set, else None."""
    found = catalog.PAST_BY_ID.get(contest_id) or catalog.MOCK_BY_ID.get(contest_id)
    return found['level'] if found else None


def counts(m, today):
    """Whether sitting `m` is recent enough to count toward the projected
    score: within its account's window (`window_days`), else RECENT_DAYS."""
    days = int(m.get('window_days') or RECENT_DAYS)
    return m['at'][:10] >= (today - timedelta(days=days)).isoformat()


def sittings(mocks, level, today):
    """The recent timed sittings and logged scores at `level`, newest first,
    each as {'id', 'contest_id', 'kind', 'at', 'score'}, the score put on the
    latest A and B papers for how hard its own paper was (results.on_latest).
    Recent is the account's score window (`counts`)."""
    out = []
    for m in sorted(mocks, key=lambda m: m['at'], reverse=True):
        if m['kind'] not in ('mock', 'logged') or not counts(m, today):
            continue
        if contest_level(m['contest_id']) != level:
            continue
        out.append({'id': m.get('id'), 'contest_id': m['contest_id'], 'kind': m['kind'], 'at': m['at'],
                    'score': results.on_latest(m)})
        if len(out) == MAX_SITTINGS:
            break
    return out


def blend(model, recent):
    """A projected score from the practice model's number and the sittings'
    totals alone (newest first): None with no sittings, whatever the model
    says. `combined` also reads their answers."""
    return combined(model, recent, None)


def _fit_slips(points, mean, sd=None):
    """The MAP level from [(rating, right, weight)] when a problem within reach
    is still missed SLIP of the time: a search over the scale in fifths."""
    import math
    sd = sd or smart.PRIOR_SD
    best, best_lp = mean, None
    for i in range(-20 * 5, 16 * 5 + 1):
        theta = i / 5
        lp = -((theta - mean) ** 2) / (2 * sd * sd)
        for rating, right, w in points:
            p = min(1 - 1e-9, max(1e-9, (1 - SLIP) * smart.chance(theta, rating)))
            lp += w * (math.log(p) if right else math.log(1 - p))
        if best_lp is None or lp > best_lp:
            best, best_lp = theta, lp
    return best


def item_reading(mocks, level, today=None, prior=None):
    """The recent timed sittings at `level` read answer by answer: each
    problem right, wrong or left blank at its own rating (official problems
    rated from how the students who sat them did, backend/amc/official.py;
    AMC Guide mock problems by their own review), the newest sitting weighing
    most. {'theta', 'base', 'shift', 'se', 'answers', 'sittings'}: `base` the
    plain fit (the count right is all it uses), `theta` the fit allowing for
    slips, `shift` how far the pattern of answers moves the level against the
    same answers right on the easiest problems, or None with fewer than
    ITEM_MIN answers."""
    today = today or date.today()
    from backend.amc import problems as pb
    # `typical`: the same answers with the right ones moved to each sitting's
    # easiest problems, the pattern a total alone stands for.
    points, typical, count = [], [], 0
    for m in sorted(mocks, key=lambda m: m['at'], reverse=True):
        if m['kind'] != 'mock' or not counts(m, today) or contest_level(m['contest_id']) != level:
            continue
        graded = _graded(m)
        if not graded:
            continue
        weight = DECAY ** count
        count += 1
        rows = []
        for row in graded['rows']:
            rating = pb.get(row['problem_id'])['rating']
            if row['result'] == 'blank':
                rows.append((rating, False, weight * BLANK_WEIGHT))
            else:
                rows.append((rating, row['result'] == 'correct', weight))
        points += rows
        right = sum(1 for r in rows if r[1])
        typical += [(rating, i < right, w) for i, (rating, _, w) in enumerate(sorted(rows, key=lambda r: r[0]))]
        if count == MAX_SITTINGS:
            break
    if len(points) < ITEM_MIN:
        return None
    mean = smart.PRIOR_MEAN if prior is None else prior
    base, se = smart.fit(points, mean=mean)
    theta = _fit_slips(points, mean)
    shift = max(-SHIFT_MAX, min(SHIFT_MAX, theta - _fit_slips(typical, mean)))
    return {'theta': round(theta, 2), 'base': base, 'shift': round(shift, 2), 'se': se,
            'answers': len(points), 'sittings': count}


def combined(model, recent, items, level=None):
    """A projected score from the practice model's number (`model`), the
    sittings' totals on the latest papers (`recent`, newest first) and their
    answers read problem by problem (`items`, from `item_reading`, at
    `level`): None with no sittings, whatever the model says."""
    if not recent:
        return None
    weights = [DECAY ** i for i in range(len(recent))]
    sat = sum(s['score'] * w for s, w in zip(recent, weights)) / sum(weights)
    if items and level and items['shift']:
        # The totals' level, moved as far as the pattern of answers says,
        # for the share of the results that have answers to read.
        share = min(1.0, items['sittings'] / len(recent))
        at = smart.level_for_score(level, sat)
        sat += smart._expected(at + share * items['shift'], level) - smart._expected(at, level)
    score = sat if model is None else (1 - MODEL_SHARE) * sat + MODEL_SHARE * model
    return round(score * 2) / 2


def projection(hist, level, mocks, today=None):
    """{'score', 'sittings', 'mock', 'model', 'model_share', 'items'} for
    `level`. `score` is None until there is a sitting at that level; `mock`
    is the sittings' totals alone, `items` their answers read problem by
    problem (`item_reading`, or None)."""
    today = today or date.today()
    model = engine.projected(hist, level, today) if len(hist) >= engine.PROJECTION_MIN else None
    recent = sittings(mocks, level, today)
    items = item_reading(mocks, level, today) if recent else None
    mock_avg = combined(None, recent, None)
    return {'score': combined(model, recent, items, level), 'sittings': len(recent), 'mock': mock_avg, 'model': model,
            'model_share': MODEL_SHARE if recent and model is not None else 0.0, 'items': items}


def projected_score(hist, level, mocks, today=None):
    return projection(hist, level, mocks, today)['score']


def _graded(m):
    """A timed sitting answer by answer: engine.score_mock's rows, or None
    when the sitting did not keep which problems it asked."""
    ids = (m.get('answers') or {}).get('_ids')
    level = contest_level(m['contest_id'])
    if not ids or not level:
        return None
    from backend.amc import problems as pb
    if not all(pb.get(pid) for pid in ids):
        return None
    return engine.score_mock({'level': level, 'problems': ids},
                             {k: v for k, v in m['answers'].items() if not k.startswith('_')})


def mistakes(mocks, level=None, today=None):
    """Points lost in recent timed sittings, by topic, most lost first.

    {'sittings': n, 'lost': total points lost, 'topics': [{'id', 'name',
    'category', 'wrong', 'blank', 'missed', 'asked', 'lost', 'per_sitting',
    'problems': [ids]}]}. `level` keeps only sittings at that contest. Always
    the last RECENT_DAYS, whatever the score window: this is what costs points
    now, and a weakness from years ago may well be gone."""
    today = today or date.today()
    since = (today - timedelta(days=RECENT_DAYS)).isoformat()
    by_topic, count = {}, 0
    for m in sorted(mocks, key=lambda m: m['at'], reverse=True):
        if m['kind'] != 'mock' or m['at'][:10] < since:
            continue
        lvl = contest_level(m['contest_id'])
        if level and lvl != level:
            continue
        graded = _graded(m)
        if not graded:
            continue
        count += 1
        full, blank_pts = (1, 0) if lvl == 'AIME' else (6, 1.5)
        for row in graded['rows']:
            t = by_topic.setdefault(row['topic'], {'wrong': 0, 'blank': 0, 'asked': 0, 'lost': 0.0, 'problems': []})
            t['asked'] += 1
            if row['result'] == 'correct':
                continue
            t[row['result']] += 1
            t['lost'] += full - (blank_pts if row['result'] == 'blank' else 0)
            if row['problem_id'] not in t['problems']:
                t['problems'].append(row['problem_id'])
        if count == MAX_SITTINGS * 2:
            break
    topics = []
    for tid, t in by_topic.items():
        if not t['lost']:
            continue
        info = catalog.TOPIC_BY_ID[tid]
        topics.append({'id': tid, 'name': info['name'], 'category': info['category'],
                       'wrong': t['wrong'], 'blank': t['blank'], 'missed': t['wrong'] + t['blank'],
                       'asked': t['asked'], 'lost': round(t['lost'], 1),
                       'per_sitting': round(t['lost'] / count, 1), 'problems': t['problems'][:12]})
    topics.sort(key=lambda t: (-t['lost'], -t['wrong'], t['name']))
    return {'sittings': count, 'lost': round(sum(t['lost'] for t in topics), 1), 'topics': topics}
