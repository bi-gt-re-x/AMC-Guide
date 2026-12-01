"""Reading an account's history: the dashboard's recent performance, and the
analytics page — how you are doing, what each contest tests, and how to get
from where you are to your goal.

Everything here is computed from the attempts and mocks the API already reads;
nothing is stored. The contest facts (GUIDE) are content, written for this
site, and kept beside the topic map in catalog.py.
"""
import math
from datetime import date, timedelta

from backend.amc import catalog, engine, planning, results
from backend.amc import official
from backend.amc import problems as pb

#: The buckets the analytics page groups answers by:
#: Whole points of AMC Guide's 1-12 scale (backend/amc/scale.py).
RATING_BUCKETS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
#: Seconds a problem may take at contest pace.
PACE = {'AMC 10': 180, 'AMC 12': 180, 'AIME': 720}


# ---------------------------------------------------------------------------
# Recent performance (the dashboard)
# ---------------------------------------------------------------------------
def _graded(attempts):
    """Answers that say something about ability: not 'show me the answer'."""
    return [a for a in attempts if a['source'] != 'reveal']


def _window(attempts, start, end):
    lo, hi = start.isoformat(), end.isoformat()
    inside = [a for a in attempts if lo <= a['at'][:10] <= hi]
    graded = _graded(inside)
    right = [a for a in graded if a['correct']]
    timed = [int(a.get('seconds') or 0) for a in graded if int(a.get('seconds') or 0) > 0]
    hardest = None
    for a in right:
        p = pb.get(a['problem_id'])
        if p and (hardest is None or p['rating'] > hardest['rating']):
            hardest = {'id': p['id'], 'rating': p['rating'], 'short': catalog.short_label(p['id'])}
    return {
        'answered': len(graded),
        'correct': len(right),
        'accuracy': round(len(right) / len(graded), 3) if graded else None,
        'revealed': len(inside) - len(graded),
        'minutes': round(sum(int(a.get('seconds') or 0) for a in inside) / 60),
        'avg_seconds': round(sum(timed) / len(timed)) if timed else None,
        'days': len({a['at'][:10] for a in inside}),
        'hardest': hardest,
    }


def _mock_point(row):
    """One score for the chart. `adjusted` is the score on the latest A and B
    papers (results.on_latest): an official paper through the MAA's figures,
    an AMC Guide mock through its problems' ratings, so a hard paper and an
    easy one compare fairly."""
    c = catalog.contest(row['contest_id']) or {'name': row['contest_id'], 'level': '', 'max': None}
    standing = results.of_row(row)
    return {'id': row['id'], 'contest_id': row['contest_id'], 'name': c['name'], 'level': c.get('level', ''),
            'kind': row['kind'], 'score': row['score'], 'max': c.get('max'), 'at': row['at'],
            'adjusted': results.on_latest(row),
            'top': standing['top'] if standing else None,
            'floor': standing['floor'] if standing else None,
            'vs_floor': standing['vs_floor'] if standing else None,
            'award': standing['award'] if standing else ''}


def _direction(now, before, ratio=None, points=None):
    """'up', 'down' or 'flat': a count against `ratio` (1.25 is a quarter more),
    a share against `points` percentage points."""
    if ratio is not None:
        if now >= before * ratio:
            return 'up'
        return 'down' if now * ratio <= before else 'flat'
    delta = round((now - before) * 100)
    return 'up' if delta >= points else 'down' if delta <= -points else 'flat'


#: Answers each window needs before their shares right are compared: below it,
#: one answer either way swings the share by ten points or more.
SHARE_MIN = 10


def _summary(now, before):
    """One sentence: the last 7 days against the 7 before, in words, with the
    earlier numbers to go by. {'tone', 'text'}. The share right is compared
    only when both windows have SHARE_MIN answers."""
    if not now['answered']:
        if before['answered']:
            return {'tone': 'down', 'text': 'Nothing answered in the last 7 days ({} the 7 days before).'.format(
                before['answered'])}
        return {'tone': 'flat', 'text': 'Nothing answered in the last two weeks.'}
    if not before['answered']:
        return {'tone': 'flat', 'text': 'Nothing in the 7 days before to compare with.'}
    count = _direction(now['answered'], before['answered'], ratio=1.25)
    lead = {'up': 'More problems than', 'down': 'Fewer problems than', 'flat': 'About as many problems as'}[count]
    if min(now['answered'], before['answered']) < SHARE_MIN:
        return {'tone': count, 'text': '{} the 7 days before ({} answered then).'.format(lead, before['answered'])}
    share = _direction(now['accuracy'], before['accuracy'], points=5)
    tail = {'up': 'a higher share right', 'down': 'a lower share right', 'flat': 'about the same share right'}[share]
    joined = 'but' if {count, share} == {'up', 'down'} else 'and'
    return {'tone': share if share != 'flat' else count,
            'text': '{} the 7 days before, {} {} ({} answered, {:.0%} right then).'.format(
                lead, joined, tail, before['answered'], before['accuracy'])}


def _latest(scored):
    """The newest score, and how it compares with the one before it of the
    same kind and contest, by the difficulty-adjusted score (results.py): a
    hard year is not read as a slump, nor an easy one as progress."""
    if not scored:
        return None
    latest = scored[0]
    out = dict(latest, change=None, change_text='')
    earlier = next((m for m in scored[1:] if m['kind'] == latest['kind'] and m['level'] == latest['level']), None)
    if earlier is None or not latest['level']:
        return out
    diff = round((latest['adjusted'] - earlier['adjusted']) * 2) / 2
    out['change'] = diff
    adjusted = latest['adjusted'] != latest['score'] or earlier['adjusted'] != earlier['score']
    allowing = ', allowing for how hard each paper was' if adjusted else ''
    if not diff:
        out['change_text'] = 'The same as your {} before it{}.'.format(earlier['name'], allowing)
    else:
        out['change_text'] = '{:g} {} your {} before it{}.'.format(
            abs(diff), 'above' if diff > 0 else 'below', earlier['name'], allowing)
    return out


def recent_performance(attempts, mocks, today):
    """The last 7 days against the 7 before, the fortnight day by day, and the
    latest contest score. The dashboard card shows two numbers, one sentence,
    the chart and the latest score; the rest is for anyone reading the API.

    The two windows are rolling 7 days ending today, not calendar weeks, so
    they are named that way. A revealed answer is not counted as answered."""
    this_week = _window(attempts, today - timedelta(days=6), today)
    last_week = _window(attempts, today - timedelta(days=13), today - timedelta(days=7))
    days = []
    for back in range(13, -1, -1):
        day = today - timedelta(days=back)
        graded = _graded([a for a in attempts if a['at'][:10] == day.isoformat()])
        days.append({'date': day.isoformat(), 'answered': len(graded),
                     'correct': sum(1 for a in graded if a['correct'])})
    scored = [_mock_point(m) for m in mocks[:5]]
    latest = _latest(scored)

    notes = []
    a, b = this_week['accuracy'], last_week['accuracy']
    if a is not None and b is not None:
        delta = round((a - b) * 100)
        if delta >= 5:
            notes.append({'tone': 'up', 'text': 'Accuracy up {} points from last week.'.format(delta)})
        elif delta <= -5:
            notes.append({'tone': 'down', 'text': 'Accuracy down {} points from last week.'.format(-delta)})
        else:
            notes.append({'tone': 'flat', 'text': 'Accuracy about the same as last week.'})
    if this_week['answered'] and last_week['answered']:
        if this_week['answered'] >= last_week['answered'] * 1.25:
            notes.append({'tone': 'up', 'text': 'More problems than last week ({} vs {}).'.format(
                this_week['answered'], last_week['answered'])})
        elif this_week['answered'] * 1.25 <= last_week['answered']:
            notes.append({'tone': 'down', 'text': 'Fewer problems than last week ({} vs {}).'.format(
                this_week['answered'], last_week['answered'])})
    # Like for like, by the adjusted score: see `_latest`.
    if latest and latest['change']:
        notes.append({'tone': 'up' if latest['change'] > 0 else 'down', 'text': 'Last {} score: {}'.format(
            latest['level'], latest['change_text'])})
    if this_week['revealed'] >= 3 and this_week['revealed'] > this_week['answered'] / 3:
        notes.append({'tone': 'down', 'text': '{} answers revealed this week. Try an answer first.'.format(
            this_week['revealed'])})
    return {'this_week': this_week, 'last_week': last_week, 'days': days, 'mocks': scored, 'notes': notes,
            'summary': _summary(this_week, last_week), 'latest': latest}


# ---------------------------------------------------------------------------
# What appears on each contest
# ---------------------------------------------------------------------------
#: Written for this site from the contests' published formats and the AoPS
#: competition ratings, given on AMC Guide's 1-12 scale (backend/amc/scale.py).
#: Shares are approximate for a typical recent paper.
GUIDE = {
    'AMC 10': {
        'who': 'For grade 10 and below.',
        'format': '25 multiple-choice problems in 75 minutes. 6 points for a right answer, 1.5 for a blank, 0 for '
                  'a wrong one. No calculator.',
        'qualify': 'Score 100 to qualify (fixed from 2026–27). It used to change each year, for example 103.5 on '
                   'the 2019 10A and 108 on the 10B.',
        'shares': {'algebra': 30, 'geometry': 25, 'counting': 20, 'number-theory': 20, 'misc': 5},
        'sections': [
            {'range': '1–10', 'rating': '2–4', 'minutes': 20,
             'what': 'Arithmetic, percents, rates, short word problems, easy counting and area. Go fast and '
                     'don’t make careless mistakes.'},
            {'range': '11–20', 'rating': '4–6', 'minutes': 35,
             'what': 'Casework, similar triangles, remainders, systems of equations, simple probability. Most '
                     'qualifying scores are won or lost here.'},
            {'range': '21–25', 'rating': '6–8', 'minutes': 20,
             'what': 'Harder counting and probability, number theory, geometry that needs an extra line. Try the '
                     'one or two that look familiar.'},
        ],
    },
    'AMC 12': {
        'who': 'For grade 12 and below.',
        'format': '25 multiple-choice problems in 75 minutes, scored like the AMC 10. The second half adds '
                  'precalculus.',
        'qualify': 'Score 85 to qualify (fixed from 2026–27). It used to change each year, for example 84 on the '
                   '2019 12A and 94.5 on the 12B.',
        'shares': {'algebra': 35, 'geometry': 25, 'counting': 18, 'number-theory': 17, 'misc': 5},
        'sections': [
            {'range': '1–10', 'rating': '2–4', 'minutes': 20,
             'what': 'Like the middle of the AMC 10: word problems, quick counting, ratios, coordinates.'},
            {'range': '11–20', 'rating': '4–7', 'minutes': 35,
             'what': 'Logs, trig, complex numbers and sequences on top of the usual topics. Know the identities '
                     'well.'},
            {'range': '21–25', 'rating': '7–9', 'minutes': 20,
             'what': 'Polynomial roots, roots of unity, 3D and trig geometry, hard counting. About as hard as the '
                     'early AIME.'},
        ],
    },
    'AIME': {
        'who': 'By invitation, from AMC 10 and AMC 12 scores.',
        'format': '15 problems in 3 hours. Every answer is a whole number from 0 to 999. One point each, and no '
                  'penalty for wrong answers, so always answer.',
        'qualify': 'USAJMO and USAMO use AMC score + 10 × AIME score. The cutoff changes every year.',
        'shares': {'geometry': 28, 'algebra': 25, 'counting': 25, 'number-theory': 22, 'misc': 0},
        'sections': [
            {'range': '1–5', 'rating': '5–7', 'minutes': 50,
             'what': 'Like the end of the AMC, with no answer choices: counting, digits, geometry.'},
            {'range': '6–10', 'rating': '8–10', 'minutes': 70,
             'what': 'Two or three steps each. Mods, recursion, coordinates or trig.'},
            {'range': '11–15', 'rating': '10–12', 'minutes': 60,
             'what': 'Very hard. Bijections, polynomials, complex numbers, hard geometry. Solving one is a good '
                     'result.'},
        ],
    },
}


def _imported_shares(level):
    """Category shares measured on the official papers this site has imported
    (topics guessed from the text), or None when there are none."""
    rows = [p for p in official.all_problems() if p['level'] == level]
    if not rows:
        return None
    counts = {c['id']: 0 for c in catalog.CATEGORIES}
    for p in rows:
        topic = catalog.TOPIC_BY_ID.get(p['topic'])
        if topic:
            counts[topic['category']] += 1
    total = sum(counts.values()) or 1
    return {'papers': len({p['contest'] for p in rows}), 'problems': len(rows),
            'shares': {k: round(100 * v / total) for k, v in counts.items()}}


def contest_guide(level):
    guide = GUIDE[level]
    return {
        'level': level, **catalog.FORMATS[level], **{k: guide[k] for k in ('who', 'format', 'qualify', 'sections')},
        'shares': [{'id': c['id'], 'name': c['name'], 'share': guide['shares'][c['id']]}
                   for c in catalog.CATEGORIES if guide['shares'][c['id']]],
        'measured': _imported_shares(level),
        'bands': [{'last': last, 'rating': rating} for last, rating in official.RATING_BANDS[level]],
        'key_topics': [{'id': t['id'], 'name': t['name'], 'category': t['category']}
                       for t in sorted(catalog.TOPICS, key=lambda t: -t['weight'])
                       if level in t['levels'] and t['weight'] >= 3],
    }


# ---------------------------------------------------------------------------
# Your performance
# ---------------------------------------------------------------------------
def _bucket(rating):
    for b in reversed(RATING_BUCKETS):
        if rating >= b:
            return b
    return RATING_BUCKETS[0]


def by_rating(attempts, hist):
    """First-try accuracy and time by whole point of AMC Guide's 1-12 rating."""
    rows = {b: {'rating': b, 'attempted': 0, 'first_right': 0, 'seconds': []} for b in RATING_BUCKETS}
    first_seconds = {}
    for a in attempts:
        if a['source'] != 'reveal' and a['problem_id'] not in first_seconds:
            first_seconds[a['problem_id']] = int(a.get('seconds') or 0)
    for pid, h in hist.items():
        p = pb.get(pid)
        if not p:
            continue
        row = rows[_bucket(p['rating'])]
        row['attempted'] += 1
        row['first_right'] += 1 if h['first_correct'] else 0
        if first_seconds.get(pid):
            row['seconds'].append(first_seconds[pid])
    out = []
    for row in rows.values():
        secs = row.pop('seconds')
        row['accuracy'] = round(row['first_right'] / row['attempted'], 3) if row['attempted'] else None
        row['avg_seconds'] = round(sum(secs) / len(secs)) if secs else None
        out.append(row)
    return out


def weekly(attempts, today, weeks=8, mocks=()):
    """Each of the last `weeks` weeks, oldest first: answers and accuracy, the
    answers split by category, the average 1-12 rating of what was answered,
    and the best contest score that week (adjusted for the paper's difficulty)
    as a share of the paper's maximum."""
    out = []
    for back in range(weeks - 1, -1, -1):
        end = today - timedelta(days=7 * back)
        start = end - timedelta(days=6)
        w = _window(attempts, start, end)
        lo, hi = start.isoformat(), end.isoformat()
        by_category, ratings = {}, []
        for a in _graded(a for a in attempts if lo <= a['at'][:10] <= hi):
            p = pb.get(a['problem_id'])
            if not p:
                continue
            cat = catalog.TOPIC_BY_ID[p['topic']]['category']
            by_category[cat] = by_category.get(cat, 0) + 1
            ratings.append(p['rating'])
        scores = []
        for m in mocks:
            if lo <= m['at'][:10] <= hi:
                point = _mock_point(m)
                if point['max']:
                    scores.append(point['adjusted'] / point['max'])
        out.append({'start': start.isoformat(), 'answered': w['answered'],
                    'correct': w['correct'], 'accuracy': w['accuracy'],
                    'minutes': w['minutes'], 'days': w['days'],
                    'by_category': by_category,
                    'avg_rating': round(sum(ratings) / len(ratings), 1) if ratings else None,
                    'score_share': round(max(scores), 3) if scores else None})
    return out


def recovery(attempts, hist):
    """Of the problems missed first time: how many were later solved."""
    missed = [pid for pid, h in hist.items() if not h['first_correct']]
    later = sum(1 for pid in missed if hist[pid]['solved'])
    return {'missed_first': len(missed), 'recovered': later, 'open': len(missed) - later,
            'revealed': sum(1 for a in attempts if a['source'] == 'reveal')}


def ceiling(rows):
    """The highest rating solved first time at least 70% of the time (two or
    more tries), or None."""
    best = None
    for row in rows:
        if row['attempted'] >= 2 and (row['accuracy'] or 0) >= 0.7:
            best = row['rating']
    return best


# ---------------------------------------------------------------------------
# How to prepare
# ---------------------------------------------------------------------------
def needed_right(level, goal):
    """Right answers needed to reach `goal` with every other problem blank
    (AMC), or right answers (AIME)."""
    if level == 'AIME':
        return max(0, min(15, math.ceil(goal)))
    return max(0, min(25, math.ceil((goal - 37.5) / 4.5)))


def phase(days_left):
    if days_left is None:
        return None
    weeks = days_left / 7
    if weeks > 16:
        return {'name': 'Foundation', 'weeks': round(weeks),
                'text': 'Learn new topics well. Speed comes later. Take a mock every 3 or 4 weeks.'}
    if weeks > 6:
        return {'name': 'Build', 'weeks': round(weeks),
                'text': 'Work on the problems that decide your score. A timed mock every 2 weeks.'}
    if weeks > 2:
        return {'name': 'Sharpen', 'weeks': round(weeks),
                'text': 'A timed paper every week. Past contests over new topics. Clear Review before each one.'}
    return {'name': 'Taper', 'weeks': max(0, round(weeks)),
            'text': 'Redo problems you know. Nothing new. Sleep well.'}


def prepare(level, goal, hours, days_left, projected, rating_rows, tstats, due, mocks_taken, avg_seconds):
    """The plan of attack: how the goal breaks down, which problems decide it,
    what to work on first, and how to spend the week."""
    right = needed_right(level, goal)
    count = catalog.FORMATS[level]['count']
    if level == 'AIME':
        split = '{} right answers out of 15.'.format(right)
    else:
        blanks = count - right
        split = '{} right and {} blank = {:g} points. Each wrong answer costs 1.5 compared with a blank.'.format(
            right, blanks, right * 6 + blanks * 1.5)
    need_rating = official.rating_at(level, max(1, right)) if right else None
    top = ceiling(rating_rows)

    if need_rating is None:
        reach = 'Your goal is very low. Raise it on Study Plan.'
    elif top is None:
        reach = ('You need to solve up to about #{} (rated {:g}). Answer more problems to see where you '
                 'stand.').format(right, need_rating)
    elif top >= need_rating:
        reach = ('You need to solve up to about #{} (rated {:g}). You are already solid up to {:g}, so work '
                 'on speed and fewer mistakes.').format(right, need_rating, top)
    else:
        lo = min(need_rating, top + 1)
        band = '{:g}'.format(lo) if lo == need_rating else '{:g}–{:g}'.format(lo, need_rating)
        reach = ('You need to solve up to about #{} (rated {:g}). You are solid up to {:g}, so practice '
                 'problems rated {}.').format(right, need_rating, top, band)

    gap = None if projected is None else round(goal - projected, 1)

    # Topics: common on this contest and not yet in hand, most points first.
    pool = [t for t in catalog.TOPICS if level in t['levels']]
    ranked = sorted(pool, key=lambda t: -(t['weight'] * (1 - tstats[t['id']]['mastery'])))
    focus = [{'id': t['id'], 'name': t['name'], 'category': t['category'], 'weight': t['weight'],
              'mastery': tstats[t['id']]['mastery'], 'accuracy': tstats[t['id']]['accuracy']}
             for t in ranked[:5]]

    steps = []
    if focus:
        steps.append({'title': 'Work on weak topics',
                      'body': 'Start with {}.'.format(', '.join(f['name'] for f in focus[:3])),
                      'to': '/topics/{}'.format(focus[0]['id'])})
    if need_rating is not None:
        hi = int(need_rating)
        lo = int(min(need_rating, top + 1 if top is not None else official.rating_at(level, 1)))
        steps.append({'title': 'Practice at your target level',
                      'body': 'Problems rated up to {:g}/10, until you get 80% right first try.'.format(need_rating),
                      'to': '/problems?level={}&rating={}'.format(
                          level.replace(' ', '+'), ','.join(str(d) for d in range(lo, hi + 1)))})
    if due:
        steps.append({'title': 'Clear Review',
                      'body': '{} missed problem{} due.'.format(due, ' is' if due == 1 else 's are'),
                      'to': '/review'})
    if not mocks_taken:
        steps.append({'title': 'Take a timed mock',
                      'body': 'See how you do under real timing.',
                      'to': '/contests'})
    pace = PACE[level]
    if avg_seconds and avg_seconds > pace * 1.2:
        steps.append({'title': 'Speed up',
                      'body': 'You take {} per problem. The {} gives you about {}. Time sets of five.'.format(
                          _clock(avg_seconds), level, _clock(pace)),
                      'to': '/problems?level={}'.format(level.replace(' ', '+'))})

    hours = max(1, hours or 1)
    week = [
        {'what': 'New problems', 'hours': round(hours * 0.45, 1)},
        {'what': 'Review', 'hours': round(hours * 0.2, 1)},
        {'what': 'Mocks and past papers', 'hours': round(hours * 0.35, 1)},
    ]
    return {'goal': goal, 'right_needed': right, 'split': split, 'need_rating': need_rating, 'ceiling': top,
            'reach': reach, 'gap': gap, 'focus': focus, 'steps': steps, 'week': week,
            'phase': phase(days_left)}


def _clock(seconds):
    m, s = divmod(int(seconds), 60)
    return '{}:{:02d}'.format(m, s)


SHORT_MODE = {'learn': 'learn the ideas', 'accuracy': 'accuracy drills', 'timed': 'timed sets',
              'mixed': 'mixed sets', 'spaced': 'spaced review', 'practice': 'practice'}


def takeaways(level, goal, projected, study):
    """The page in four lines: where you stand against the goal, what difficulty
    to practise at, what to study next, and the weakness holding you back most.
    Each is a label, one value and one short note, and a link where it leads."""
    out = []
    if projected is None:
        out.append({'id': 'projected', 'label': 'Projected', 'value': '—', 'tone': '',
                    'note': 'sit a timed mock first', 'to': '/mock-contests'})
    else:
        gap = round(goal - projected, 1)
        out.append({'id': 'projected', 'label': 'Projected', 'value': '{:g}'.format(projected),
                    'tone': 'good' if gap <= 0 else 'warn',
                    'note': 'goal {:g} · {}'.format(goal, 'on track' if gap <= 0 else '{:g} to go'.format(gap))})
    mix = study['mix']
    main = [m['level'] for m in mix if m['share'] >= 0.2] or [max(mix, key=lambda m: m['share'])['level']]
    out.append({'id': 'level', 'label': 'Practise at',
                'value': 'Level {}'.format(main[0]) if len(main) == 1 else 'Levels {}–{}'.format(main[0], main[-1]),
                'note': 'goal needs level {}'.format(study['ceiling']), 'mix': mix, 'tone': '',
                'to': '/problems?level={}&rating={}'.format(level.replace(' ', '+'), ','.join(
                    str(r) for L in main for r in next(x['ratings'] for x in planning.LEVELS if x['level'] == L)))})
    top = study['topics'][0] if study['topics'] else None
    worst = (study.get('mock') or {}).get('topics') or []
    if top:
        note = '+{:g} pts · {}'.format(top['gain'], SHORT_MODE[top['mode']])
        if worst and worst[0]['id'] == top['id']:
            # The topic to study next is the one costing the most in mocks: say
            # so here, and let the last tile name the next one rather than the
            # same topic twice.
            note = '+{:g} pts · −{:g} in mocks'.format(top['gain'], worst[0]['lost'])
            worst = worst[1:]
        out.append({'id': 'next', 'label': 'Study next', 'value': top['name'], 'tone': '',
                    'note': note, 'to': '/topics/' + top['id']})
    found = [k for k in study['kinds'] if k['topics']]
    if worst:
        # Points lost under exam conditions outrank what practice suggests.
        w = worst[0]
        out.append({'id': 'weakness', 'label': 'Costing you in mocks', 'value': w['name'], 'tone': 'bad',
                    'note': '−{:g} pts in {} mock{}'.format(w['lost'], study['mock']['sittings'],
                                                           '' if study['mock']['sittings'] == 1 else 's'),
                    'to': '/topics/' + w['id']})
    elif found:
        k = max(found, key=lambda k: (sum(t['score'] for t in k['topics']), len(k['topics'])))
        out.append({'id': 'weakness', 'label': 'Main weakness', 'value': k['name'], 'tone': 'bad',
                    'note': '{} topic{} · {}'.format(len(k['topics']), '' if len(k['topics']) == 1 else 's',
                                                    SHORT_MODE[k['mode']])})
    else:
        out.append({'id': 'weakness', 'label': 'Main weakness', 'value': 'Too early', 'tone': '',
                    'note': 'a few answers per topic first'})
    return out


def analytics(attempts, hist, review_by_id, reviews, mocks, plan, today):
    tstats = engine.topic_stats(hist, review_by_id)
    target = plan['target'] if plan else 'AMC 10'
    goal = plan['goal_score'] if plan else engine.DEFAULT_GOALS[target]
    rating_rows = by_rating(attempts, hist)
    # What the sittings say, 95%, and practice 5% (backend/amc/mockscore.py);
    # none at a level with no timed mock or logged score.
    from backend.amc import mockscore
    projected = {lvl: mockscore.projected_score(hist, lvl, mocks, today) for lvl in ('AMC 10', 'AMC 12', 'AIME')}
    graded = _graded(attempts)
    timed = [int(a.get('seconds') or 0) for a in graded if int(a.get('seconds') or 0) > 0]
    avg_seconds = round(sum(timed) / len(timed)) if timed else None
    first = list(hist.values())
    topics = [{'id': t['id'], 'name': t['name'], 'category': t['category'], 'weight': t['weight'],
               'levels': t['levels'], **{k: tstats[t['id']][k] for k in ('attempted', 'problems', 'accuracy',
                                                                          'mastery', 'review')}}
              for t in catalog.TOPICS if tstats[t['id']]['attempted']]
    topics.sort(key=lambda t: (t['accuracy'] if t['accuracy'] is not None else 1, -t['attempted']))
    due = sum(1 for r in reviews if r['status'] == 'active' and r['due'] <= today.isoformat())
    days_left = None
    if plan and plan.get('exam_date'):
        days_left = (date.fromisoformat(plan['exam_date']) - today).days
    mock_rows = [m for m in mocks if m['kind'] in ('mock', 'logged')]
    study = planning.analyze(attempts, hist, target, today, goal, (plan or {}).get('details'), mocks=mocks)
    return {
        # What to study for the most points, and the kinds of weakness behind
        # each topic, with the training each wants (backend/amc/planning.py).
        'priorities': study['topics'][:8],
        # Points lost in recent timed sittings, by topic: the Weaknesses card.
        'mock_mistakes': study['mock'],
        'kinds': study['kinds'],
        'difficulty': {'ceiling': study['ceiling'], 'mix': study['mix'], 'levels': planning.LEVELS},
        'takeaways': takeaways(target, goal, projected[target], study),
        'target': target,
        'goal': goal,
        'has_plan': bool(plan),
        'exam_date': plan['exam_date'] if plan else None,
        'days_left': days_left,
        'hours': plan['hours'] if plan else None,
        'performance': {
            'attempted': len(first),
            'solved': sum(1 for h in first if h['solved']),
            'accuracy': round(sum(1 for h in first if h['first_correct']) / len(first), 3) if first else None,
            'avg_seconds': avg_seconds,
            'minutes': round(sum(int(a.get('seconds') or 0) for a in attempts) / 60),
            'active_days': len({a['at'][:10] for a in attempts}),
            'projected': projected,
            'projection_min': engine.PROJECTION_MIN,
            'categories': engine.category_stats(tstats),
            'ratings': rating_rows,
            'ceiling': ceiling(rating_rows),
            'weeks': weekly(attempts, today, 12, mock_rows),
            'topics': topics,
            'recovery': recovery(attempts, hist),
            'mocks': [_mock_point(m) for m in reversed(mock_rows)],
        },
        'contests': {lvl: contest_guide(lvl) for lvl in ('AMC 10', 'AMC 12', 'AIME')},
        'prepare': prepare(target, goal, plan['hours'] if plan else 4, days_left, projected[target], rating_rows,
                           tstats, due, sum(1 for m in mocks if m['kind'] == 'mock'), avg_seconds),
    }
