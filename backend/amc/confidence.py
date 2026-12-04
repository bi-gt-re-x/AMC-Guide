"""How sure the student was, against how often they were right.

Before an answer is checked the student can say how sure they are of it:
certain, somewhat confident, or guessed (`LEVELS`). It is optional, and it is
asked before the key is shown, because afterwards everyone was certain.

What the marks add up to (`analysis`):

    over     they are certain of answers that are often wrong: check more
    under    they are right on answers they were not sure of: answer more
    steady   how sure they say they are matches how often they are right

The same comparison is made topic by topic (`topics`), and the answers they
were certain of and got wrong, and have not put right since, are the ones to
look at again (`recheck`). Nothing is said before `MIN_TAGGED` marked answers:
three lucky guesses are not a pattern.

A problem's page reads `nudge`: a topic where "certain" has often been wrong
asks for one more look before the answer goes in.
"""
from collections import defaultdict

from backend.amc import catalog
from backend.amc import problems as pb

#: (id, label, how often an answer marked so should be right).
LEVELS = [('certain', 'Certain', 0.9), ('somewhat', 'Somewhat confident', 0.6), ('guessed', 'Guessed', 0.2)]
IDS = [row[0] for row in LEVELS]
LABEL = {row[0]: row[1] for row in LEVELS}
CLAIM = {row[0]: row[2] for row in LEVELS}

#: Marked answers before anything is said, in all and for one level or topic.
MIN_TAGGED = 10
MIN_LEVEL = 5
MIN_TOPIC = 5
#: How far what they claim and what they get may part before it is worth saying.
GAP = 0.15
TOPIC_GAP = 0.2
RECHECK = 6


def clean(value):
    """`value` as one of IDS, or '' for anything else."""
    text = str(value or '').strip().lower()
    return text if text in IDS else ''


def clean_map(values, count):
    """{number: level} kept to the paper's numbers and to levels that exist."""
    out = {}
    for key, value in (values or {}).items():
        level = clean(value)
        if level and str(key).isdigit() and len(str(key)) < 4 and 1 <= int(key) <= count:
            out[str(int(key))] = level
    return out


def _tagged(attempts):
    return [a for a in attempts if a.get('confidence') in CLAIM and pb.get(a['problem_id'])]


def _pct(x):
    return round(x * 100)


def _topic_rows(rows):
    by = defaultdict(list)
    for a in rows:
        by[pb.get(a['problem_id'])['topic']].append(a)
    out = []
    for tid, mine in by.items():
        if len(mine) < MIN_TOPIC or tid not in catalog.TOPIC_BY_ID:
            continue
        claimed = sum(CLAIM[a['confidence']] for a in mine) / len(mine)
        right = sum(1 for a in mine if a['correct']) / len(mine)
        if abs(claimed - right) < TOPIC_GAP:
            continue
        out.append({'id': tid, 'name': catalog.TOPIC_BY_ID[tid]['name'], 'count': len(mine),
                    'claimed': _pct(claimed), 'right': _pct(right), 'kind': 'over' if claimed > right else 'under'})
    return sorted(out, key=lambda t: (-abs(t['claimed'] - t['right']), t['name']))


def _recheck(attempts):
    """Answers they were certain of, got wrong, and have not got right since, newest first."""
    right_since = set()
    out, seen = [], set()
    for a in reversed(attempts):
        pid = a['problem_id']
        if a['correct']:
            right_since.add(pid)
        elif a.get('confidence') == 'certain' and pid not in right_since and pid not in seen and pb.get(pid):
            seen.add(pid)
            out.append({'id': pid, 'short': catalog.short_label(pid),
                        'topic_name': catalog.TOPIC_BY_ID[pb.get(pid)['topic']]['name']})
    return out[:RECHECK]


def analysis(attempts):
    """{'tagged', 'needed', 'ready', 'kind', 'headline', 'advice', 'levels', 'topics', 'recheck'}
    from the account's answers, oldest first."""
    rows = _tagged(attempts)
    levels = []
    for lid, label, _ in LEVELS:
        mine = [a for a in rows if a['confidence'] == lid]
        right = sum(1 for a in mine if a['correct'])
        levels.append({'id': lid, 'label': label, 'count': len(mine), 'right': right,
                       'accuracy': _pct(right / len(mine)) if mine else None})
    out = {'tagged': len(rows), 'needed': MIN_TAGGED, 'ready': len(rows) >= MIN_TAGGED, 'levels': levels,
           'kind': None, 'headline': None, 'advice': None, 'topics': [], 'recheck': _recheck(attempts)}
    if not out['ready']:
        return out
    out['topics'] = _topic_rows(rows)
    by = {row['id']: row for row in levels}
    enough = lambda lid: by[lid]['count'] >= MIN_LEVEL
    # Certain and wrong costs the most: a wrong answer nobody goes back to.
    if enough('certain') and by['certain']['accuracy'] < _pct(CLAIM['certain'] - GAP):
        out.update(kind='over',
                   headline='You are overconfident: answers you marked Certain were right {}% of the time.'.format(
                       by['certain']['accuracy']),
                   advice='Check each Certain answer once more before you submit it.')
        return out
    shy = [by[lid] for lid in ('somewhat', 'guessed')
           if enough(lid) and by[lid]['accuracy'] > _pct(CLAIM[lid] + GAP)]
    if shy:
        row = shy[0]
        out.update(kind='under',
                   headline='You underestimate yourself: answers you marked {} were right {}% of the time.'.format(
                       row['label'], row['accuracy']),
                   advice='Trust your work more. Answer these instead of leaving them blank.')
        return out
    out.update(kind='steady', headline='How sure you feel matches how often you are right.',
               advice='Keep using it: check the Somewhat confident ones first when you have time left.')
    return out


def nudge(attempts, problem):
    """A line for a problem in a topic where Certain has often been wrong, or None."""
    mine = [a for a in _tagged(attempts)
            if a['confidence'] == 'certain' and pb.get(a['problem_id'])['topic'] == problem['topic']]
    wrong = sum(1 for a in mine if not a['correct'])
    if len(mine) < MIN_TOPIC or wrong / len(mine) < 1 - CLAIM['certain'] + GAP:
        return None
    # The topic is not named: a mixed set hides it until the answer is in.
    return 'You were certain of {} answers in this topic, and {} of them were wrong. Check this one again first.'.format(
        len(mine), wrong)
