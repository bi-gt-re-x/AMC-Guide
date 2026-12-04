"""What to do, and what keeps going wrong: the score plan turned into a decision.

backend/amc/scoreplan.py works out how to sit the paper and reads each timed
sitting against it. This turns those numbers into what a student does next:

* `strategy`: the paper in four rows (secure, solve, selective, skip), where
  they stand (average, expected, goal), the one place with the most points to
  win, and the next thing to do. It is read in ten seconds.
* `analysis`: every problem missed in the recent timed sittings with its topic,
  the kind of error the student said it was (backend/amc/misses.py) and the
  points it cost; which kinds of error cost the most; which subjects are
  getting better; and what to change.

The kind of error is only ever what the student said. A miss nobody has marked
is shown as not marked yet, and counted apart, rather than guessed at.

Points lost are against a right answer: 6 for a wrong answer and 4.5 for a
blank on the AMC (a blank still earns 1.5), and 1 for either on the AIME.
"""
from collections import Counter, defaultdict

from backend.amc import catalog, misses, scoreplan
from backend.amc import problems as pb

#: The plan's zones as the four rows of the strategy.
PRIORITIES = [
    ('secure', 'Secure', ('bank',), 'Solve and double-check.'),
    ('solve', 'Solve', ('work',), 'Work until confident.'),
    ('selective', 'Selective', ('sure', 'later'), 'Attempt after eliminating choices.'),
    ('skip', 'Skip', ('skip',), 'Leave blank unless you can solve them.'),
]
#: The AIME has no choices to rule out and no reason to leave one blank.
AIME_DO = {'selective': 'Attempt after the ones above.', 'skip': 'Do these last, then write your best guess.'}

#: Marked misses before a kind of error is called the biggest one.
MIN_MARKED = 3
#: Problems of a subject, on each side, before its accuracy is compared, and
#: how far it has to move to have changed.
MIN_TREND = 5
TREND = 0.15


def _points(value):
    return '{:g} point{}'.format(value, '' if value == 1 else 's')


def _mocks(n):
    return 'your last mock' if n == 1 else 'your last {} mocks'.format(n)


def _runs(numbers):
    """[1, 2, 3, 7] as '1–3, 7'."""
    out = []
    for n in sorted(numbers):
        if out and out[-1][1] == n - 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ', '.join(str(a) if a == b else '{}–{}'.format(a, b) for a, b in out)


def _numbers(numbers):
    """[1, 2, 3, 7, 9] as '#1–3, #7 and #9'."""
    parts = ['#' + part for part in _runs(numbers).split(', ')] if numbers else []
    return parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]


# ---------------------------------------------------------------------------
# The mistakes
# ---------------------------------------------------------------------------
def lost(level, result):
    """The points a miss cost against a right answer."""
    right, blank = scoreplan.worth(level)
    return right - blank if result == 'blank' else right


def mistakes(sittings):
    """Every miss in `sittings` ([{'id', 'name', 'at', 'level', 'rows',
    'zones', 'reason_of'}]), the newest sitting first, the dearest first
    within one; a problem the student should get before one past their line."""
    out = []
    for s in sittings:
        mine = []
        for row in s['rows']:
            p = pb.get(row['problem_id'])
            if row['result'] == 'correct' or not p:
                continue
            topic = catalog.TOPIC_BY_ID[p['topic']]
            kind = s['reason_of'](row) or None
            zone = s['zones'].get(row['number'])
            mine.append({'mock_id': s['id'], 'mock': s['name'], 'at': s['at'], 'number': row['number'],
                         'problem_id': row['problem_id'], 'topic': topic['id'], 'topic_name': topic['name'],
                         'subject': topic['category'], 'result': row['result'], 'zone': zone,
                         # One the plan counted on: a point lost, not a hard problem.
                         'expected': zone == 'bank',
                         'type': kind if kind in misses.LABEL else None, 'type_label': misses.LABEL.get(kind),
                         'choices': misses.choices(blank=row['result'] == 'blank'),
                         'lost': lost(s['level'], row['result'])})
        mine.sort(key=lambda m: (not m['expected'], m['zone'] == 'skip', -m['lost'], m['number']))
        out.append(mine)
    return out


def _types(rows):
    """The points lost to each kind of error, most first."""
    by = defaultdict(list)
    for m in rows:
        if m['type']:
            by[m['type']].append(m)
    out = [{'id': t, 'label': misses.LABEL[t], 'phrase': misses.PHRASE[t], 'count': len(mine),
            'lost': sum(m['lost'] for m in mine), 'numbers': sorted({m['number'] for m in mine})}
           for t, mine in by.items()]
    return sorted(out, key=lambda t: (-t['lost'], misses.IDS.index(t['id'])))


def _trends(sittings):
    """Each subject's share right in the newer half of the sittings against the
    older half: [{'id', 'name', 'before', 'now', 'change'}], the subjects with
    MIN_TREND problems on both sides, the biggest change first."""
    half = len(sittings) // 2
    if not half:
        return []
    # An odd one out, in the middle, counts with the newer sittings.
    newer, older = sittings[:len(sittings) - half], sittings[len(sittings) - half:]

    def tally(group):
        seen, right = Counter(), Counter()
        for s in group:
            for row in s['rows']:
                p = pb.get(row['problem_id'])
                if p:
                    subject = catalog.TOPIC_BY_ID[p['topic']]['category']
                    seen[subject] += 1
                    right[subject] += row['result'] == 'correct'
        return seen, right

    (now_n, now_r), (was_n, was_r) = tally(newer), tally(older)
    out = []
    for subject in scoreplan.SUBJECTS:
        if now_n[subject] < MIN_TREND or was_n[subject] < MIN_TREND:
            continue
        now, was = now_r[subject] / now_n[subject], was_r[subject] / was_n[subject]
        change = 'up' if now - was >= TREND else 'down' if was - now >= TREND else 'same'
        out.append({'id': subject, 'name': scoreplan.SUBJECT_NAME[subject], 'before': round(was * 100),
                    'now': round(now * 100), 'change': change, '_by': abs(now - was)})
    out.sort(key=lambda t: (-t['_by'], t['name']))
    for t in out:
        del t['_by']
    return out


def _trend_text(trends):
    """'Your geometry is improving (50% to 72% right), but your algebra has not changed.'"""
    if not trends:
        return None
    name = lambda t: t['name'].lower()
    moved = '({before}% to {now}% right)'.format
    up = next((t for t in trends if t['change'] == 'up'), None)
    down = next((t for t in trends if t['change'] == 'down'), None)
    same = next((t for t in sorted(trends, key=lambda t: t['now']) if t['change'] == 'same'), None)
    if up and down:
        return 'Your {} is improving {}, but your {} is slipping {}.'.format(
            name(up), moved(**up), name(down), moved(**down))
    if up and same:
        return 'Your {} is improving {}, but your {} has not changed (about {}% right).'.format(
            name(up), moved(**up), name(same), same['now'])
    if up:
        return 'Your {} is improving {}.'.format(name(up), moved(**up))
    if down:
        return 'Your {} is slipping {}.'.format(name(down), moved(**down))
    return 'Your accuracy has not changed much in any subject.'


def focus(flat, sittings):
    """(points, kind): where the most points are to be won back, one of
    'execution' (problems the plan counted on), 'guessing' (wrong guesses where
    a blank paid more) and 'learn' (the problems worth working, half of which
    would come right on a good day). The strategy's opportunity and the
    analysis's biggest weakness both read it, so the two never disagree."""
    options = [
        (sum(m['lost'] for m in flat if m['expected']), 'execution'),
        (sum(s.get('lost_guessing') or 0 for s in sittings), 'guessing'),
        (sum(m['lost'] for m in flat if not m['expected'] and m['zone'] == 'work') * 0.5, 'learn'),
    ]
    best = max(options, key=lambda o: o[0])
    # Nothing to win back on any of them: no focus.
    return best if best[0] else (0, None)


def _weakness(flat, types, early, n, level, kind):
    """(title, body) for the biggest weakness the records show."""
    total = sum(m['lost'] for m in flat)
    if not total:
        return 'You did not lose a point in {}.'.format(_mocks(n)), 'Keep doing what you are doing.'
    marked = sum(t['count'] for t in types)
    top = types[0] if types and marked >= MIN_MARKED and (len(types) == 1 or types[0]['lost'] > types[1]['lost']) else None
    expected = sum(m['lost'] for m in flat if m['expected'])
    # Problems the plan counted on: the cheapest points there are.
    if kind == 'execution':
        where = ' You keep losing points on {}.'.format(_numbers(early)) if early else ''
        return ('Your biggest weakness isn’t what you know. It’s losing points on problems you can already do.',
                'They cost you {} across {}.{}'.format(_points(expected), _mocks(n), where))
    if kind == 'guessing':
        return ('Your biggest weakness is guessing on problems you can’t solve yet.',
                'A blank would have scored more on those.')
    if top and top['id'] in ('concept', 'method'):
        topics = Counter(m['topic_name'] for m in flat if m['type'] == top['id'])
        return ('Your biggest weakness is {}.'.format(top['phrase']),
                'It cost you {}, most often in {}.'.format(_points(top['lost']), topics.most_common(1)[0][0]))
    if top:
        return ('Your biggest weakness is {}.'.format(top['phrase']),
                'It cost you {} across {}.'.format(_points(top['lost']), _mocks(n)))
    topics = Counter()
    for m in flat:
        if m['zone'] != 'skip':
            topics[m['topic_name']] += m['lost']
    if topics:
        name, points = topics.most_common(1)[0]
        return ('Your biggest weakness is {}.'.format(name),
                'It cost you {} across {}, more than any other topic.'.format(_points(points), _mocks(n)))
    return ('The problems you miss are the hardest ones.', 'Your early points are safe. Learn the next few up the paper.')


def _advice(flat, types, secure, level):
    """Up to four changes to make, the dearest first: [{'text', 'to', 'label'}]."""
    span = ' on {}'.format(_numbers(secure)) if secure else ''
    out = []

    def add(text, to=None, label=None):
        if all(a['text'] != text for a in out):
            out.append({'text': text, 'to': to, 'label': label})

    for t in types:
        mine = [m for m in flat if m['type'] == t['id']]
        topic_id, topic_name = Counter((m['topic'], m['topic_name']) for m in mine).most_common(1)[0][0]
        if t['id'] == 'careless':
            add('Spend more time checking your calculations{}.'.format(span),
                '/practice/{}?mode=accuracy'.format(topic_id), 'Accuracy drill: ' + topic_name)
        elif t['id'] == 'misread':
            add('Read the question again before you answer.')
            add('Check that your answer matches what the problem asks.')
        elif t['id'] == 'time':
            add('Move on from a problem that is stuck, and come back to it at the end.',
                '/practice/{}?mode=timed'.format(topic_id), 'Timed set: ' + topic_name)
        elif t['id'] == 'guess':
            add('Write your guesses only after everything you can solve.' if level == 'AIME' else
                'Leave it blank unless you can rule out two choices.')
        else:
            add('Study {} before your next mock.'.format(topic_name),
                '/practice/{}?mode=learn'.format(topic_id), 'Learn set: ' + topic_name)
    if any(m['expected'] for m in flat):
        add('Don’t give up accuracy to reach the harder questions faster.')
        if secure:
            add('Check{} before you move on.'.format(span.replace(' on', '')))
    topics = Counter()
    for m in flat:
        if not m['expected'] and m['zone'] in ('work', 'sure', 'later'):
            topics[(m['topic'], m['topic_name'])] += m['lost']
    if topics:
        (tid, name), _ = topics.most_common(1)[0]
        add('Practice {}: it has the most points you can win next.'.format(name),
            '/practice/{}?mode=learn'.format(tid), 'Learn set: ' + name)
    return out[:4]


def analysis(level, plan, sittings):
    """The execution analysis of the recent sittings, newest first (see `mistakes`)."""
    n = len(sittings)
    by_sitting = mistakes(sittings)
    # The problems the plan counted on first, newest mock first within each half.
    flat = sorted((m for mine in by_sitting for m in mine), key=lambda m: not m['expected'])
    types = _types(flat)
    unmarked = [m for m in flat if not m['type']]
    early = [k for k, c in Counter(m['number'] for m in flat if m['expected']).most_common(5) if c >= 2]
    secure = [p['number'] for p in plan.get('positions') or [] if p['zone'] == 'bank']
    trends = _trends(sittings)
    out = {'sittings': n, 'mistakes': flat, 'types': types, 'lost': sum(m['lost'] for m in flat),
           'unmarked': {'count': len(unmarked), 'lost': sum(m['lost'] for m in unmarked)},
           'trends': trends, 'focus': None, 'title': None, 'body': None, 'summary': None, 'advice': []}
    if not n:
        return out
    out['focus'] = focus(flat, sittings)[1]
    out['title'], out['body'] = _weakness(flat, types, sorted(early), n, level, out['focus'])
    parts = []
    if types:
        top = types[0]
        parts.append('You lost {} across {} because of {}.'.format(_points(top['lost']), _mocks(n), top['phrase']))
    trend = _trend_text(trends)
    if trend:
        parts.append(trend)
    out['summary'] = ' '.join(parts) or None
    out['advice'] = _advice(flat, types, secure, level)
    return out


# ---------------------------------------------------------------------------
# The strategy
# ---------------------------------------------------------------------------
def strategy(plan, sittings, found, scores, solved_since):
    """The top of the page: {'rows', 'position', 'opportunity', 'action'}, or
    None before there is a plan. `found` is `analysis`, `scores` what they
    scored in the sittings, and `solved_since(mistake)` whether they have got a
    missed problem right since."""
    if not plan.get('ready'):
        return None
    level = plan['level']
    rows = []
    for pid, name, zones, does in PRIORITIES:
        numbers = [p['number'] for p in plan['positions'] if p['zone'] in zones]
        if numbers:
            rows.append({'id': pid, 'name': name, 'questions': _runs(numbers),
                         'strategy': AIME_DO.get(pid, does) if level == 'AIME' else does,
                         'minutes': round(sum(p['minutes'] for p in plan['positions'] if p['number'] in numbers))
                         if pid != 'skip' else None})
    position = {'average': round(sum(scores) / len(scores), 1) if scores else None,
                'estimate': plan.get('expected'), 'target': plan['goal']}
    opportunity, action = _next(plan, sittings, found, solved_since)
    return {'rows': rows, 'position': position, 'opportunity': opportunity, 'action': action}


def _next(plan, sittings, found, solved_since):
    """(biggest opportunity, next action): where the most points are, and the one thing to do."""
    n = found['sittings']
    if not n:
        return ({'kind': 'sit', 'text': 'A timed mock. It shows where you lose points under the clock.', 'points': None},
                {'text': 'Sit a timed mock.', 'links': [{'label': 'Choose a mock', 'to': '/mock-contests'}]})
    flat = found['mistakes']
    expected = [m for m in flat if m['expected']]
    learn = [m for m in flat if not m['expected'] and m['zone'] == 'work']
    points, kind = focus(flat, sittings)
    each = lambda value: '{:g}'.format(round(value / n * 2) / 2)
    if not points:
        return ({'kind': 'grow', 'text': 'Solving harder problems. You already get the ones you should.', 'points': None},
                {'text': 'Work on the next problems up the paper.', 'links': [{'label': 'See your topics', 'to': '/analytics'}]})
    if kind == 'guessing':
        skip = next((r for r in plan.get('stretches') or [] if r['zone'] == 'skip'), None)
        where = ' ' + _numbers(list(range(skip['from'], skip['to'] + 1))) if skip else ' the ones you can’t solve'
        return ({'kind': kind, 'text': 'Guessing less. Wrong guesses cost you {}.'.format(_points(points)),
                 'points': points},
                {'text': 'Leave{} blank in your next mock unless you can solve them.'.format(where),
                 'links': [{'label': 'Choose a mock', 'to': '/mock-contests'}]})
    # What to look at again: the misses not put right since, the numbers that
    # come up most first, and the newest problem missed at each.
    pool = expected if kind == 'execution' else learn
    often = Counter(m['number'] for m in pool)
    open_, seen = [], set()
    for m in pool:
        if m['number'] not in seen and not solved_since(m):
            seen.add(m['number'])
            open_.append(m)
    open_.sort(key=lambda m: -often[m['number']])
    if kind == 'execution':
        opportunity = {'kind': kind, 'points': points,
                       'text': 'Recovering points from questions you should already be getting right, '
                               'about {} a mock.'.format(each(points))}
    else:
        topics = Counter()
        for m in learn:
            topics[m['topic_name']] += m['lost']
        opportunity = {'kind': kind, 'points': sum(m['lost'] for m in learn),
                       'text': 'Solving more of the middle questions, starting with {}.'.format(
                           topics.most_common(1)[0][0])}
    if not open_:
        return opportunity, {'text': 'You have fixed every one of these. Sit another mock.',
                             'links': [{'label': 'Choose a mock', 'to': '/mock-contests'}]}
    pick = open_[:3]
    names = ['#{}'.format(m['number']) for m in pick]
    listed = names[0] if len(names) == 1 else names[0] + ' and ' + names[1] if len(names) == 2 else \
        '{}, {}, and {}'.format(*names)
    return opportunity, {
        'text': 'Review your mistake{} on {}.'.format('' if len(names) == 1 else 's', listed),
        'links': [{'label': '#{} {}'.format(m['number'], m['topic_name']), 'title': m['mock'],
                   'to': '/problems/{}'.format(m['problem_id'])} for m in pick]}
