"""Which technique solves each official problem, and which topics it is in.

The bank's problems were written with their technique and topics. An imported
paper (backend/amc/official.py) comes in with neither: its topics were guessed
from keywords in the text, and its technique was just "official". A problem
tagged "official" cannot be matched with another that uses the same idea, so
the tutor's twin problem, the "couldn't find the approach" next step and the
Strategies page had nothing to go on for about 3,400 of the site's problems.

The tags are kept in technique_tags.json as {problem id: {"technique": id,
"topics": [ids]}}. They hold only ids, none of the MAA's text, so they live in
the repository beside maa_ratings.json. `topics` is there only for problems
without AMC Guide's own write-up (backend/amc/official_solutions.py), since a
write-up's topics are a person's reading and come first.

The file as shipped was sorted by hand, every problem read against the
catalog's technique and topic lists. `clean` drops any id the catalog does not
know, so a tag is always a technique the site has a lesson for.
scripts/tag_techniques.py tags a paper imported later, through the AI layer
(backend/amc/ai.py): the model chooses from the same ids, held to them by the
reply's schema, and reads AMC Guide's own solution where there is one. Until
it runs, such a paper keeps "official" and its keyword-guessed topics.
"""
import json
import os

from backend.amc import catalog

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'technique_tags.json')

#: Every technique a problem can be tagged with: the 92 in the strategy families.
TECHNIQUE_IDS = [tid for f in catalog.STRATEGY_FAMILIES for tid, _ in f['techniques']]
TOPIC_IDS = [t['id'] for t in catalog.TOPICS]
#: At most this many topics per problem, as in the bank (one, and up to two more).
MAX_TOPICS = 3


def load(path=PATH):
    """{problem id: {'technique': id, 'topics': [ids]}}, with anything unknown dropped."""
    try:
        with open(path) as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    out = {}
    for pid, tag in raw.items() if isinstance(raw, dict) else ():
        tag = clean(tag)
        if tag:
            out[pid] = tag
    return out


def clean(tag):
    """A tag with only known ids in it, or None when its technique is not one."""
    if not isinstance(tag, dict) or tag.get('technique') not in catalog.TECHNIQUE_FAMILY:
        return None
    topics = []
    for t in tag.get('topics') or []:
        if t in catalog.TOPIC_BY_ID and t not in topics:
            topics.append(t)
    out = {'technique': tag['technique']}
    if topics:
        out['topics'] = topics[:MAX_TOPICS]
    return out


def save(tags, path=PATH):
    """Write the tags sorted by id, one problem per line, so a re-run's diff is readable."""
    lines = ['  {}: {}'.format(json.dumps(pid), json.dumps(tags[pid], sort_keys=True)) for pid in sorted(tags)]
    with open(path, 'w') as f:
        f.write('{\n' + ',\n'.join(lines) + '\n}\n')


TAGS = load()


def technique_for(pid):
    """The technique the tags give `pid`, or None."""
    tag = TAGS.get(pid)
    return tag['technique'] if tag else None


def topics_for(pid):
    """The topics the tags give `pid` (main one first), or []."""
    tag = TAGS.get(pid)
    return list(tag.get('topics') or []) if tag else []


# ---------------------------------------------------------------------------
# Asking the model (scripts/tag_techniques.py)
# ---------------------------------------------------------------------------
SYSTEM = """\
You sort American math contest problems (AMC 10, AMC 12, AIME) for a practice
site. For each problem you name the one technique that cracks it, and, when
asked, the topics it belongs to. Pick ids only from the lists given.

The technique is the key move a strong student would make: the idea that turns
the problem from hard to routine. Not bookkeeping that every solution has.
Prefer the most specific technique that fits: "power-of-a-point" over
"auxiliary-lines", "stars-and-bars" over "casework", "vieta" over
"set-up-equations". Use "direct-computation" or "set-up-equations" only when the
problem really is just careful arithmetic or a translation into an equation.

Topics: the first is the main one; add up to two more only when the problem
really uses them."""


def technique_list():
    lines = []
    for f in catalog.STRATEGY_FAMILIES:
        lines.append('{}:'.format(f['name']))
        lines.extend('  {}: {}'.format(tid, idea) for tid, idea in f['techniques'])
    return '\n'.join(lines)


def topic_list():
    return '\n'.join('  {}: {} ({})'.format(t['id'], t['name'], t['summary']) for t in catalog.TOPICS)


def brief_for(problems, solution_of):
    """The model's brief for a batch. `solution_of(p)` gives AMC Guide's own
    steps (a list) or None; with them the topics are a person's and only the
    technique is asked."""
    parts = ['TECHNIQUES (id: idea)\n' + technique_list(), 'TOPICS (id: name)\n' + topic_list(), 'PROBLEMS']
    for p in problems:
        steps = solution_of(p)
        block = ['id: {}'.format(p['id']), 'contest: {}'.format(p['level']), 'statement: {}'.format(p['statement'][:1600])]
        if p.get('choices'):
            block.append('choices: ' + ' | '.join('({}) {}'.format('ABCDE'[i], c) for i, c in enumerate(p['choices'])))
        if steps:
            block.append('worked solution: ' + ' '.join(steps)[:1600])
            block.append('topics: not needed (already sorted)')
        else:
            block.append('topics: needed')
        parts.append('\n'.join(block))
    return '\n\n'.join(parts)


def schema():
    return {
        'type': 'object',
        'properties': {
            'tags': {
                'type': 'array',
                'items': {
                    'type': 'object',
                    'properties': {
                        'id': {'type': 'string'},
                        'technique': {'type': 'string', 'enum': TECHNIQUE_IDS},
                        'topics': {'type': 'array', 'items': {'type': 'string', 'enum': TOPIC_IDS}},
                    },
                    'required': ['id', 'technique'],
                },
            },
        },
        'required': ['tags'],
    }


INSTRUCTION = ('Return {"tags": [...]} with one entry per problem, in the order given: its id, its technique, '
               'and its topics where the problem says "topics: needed".')


def read_reply(reply, problems, needs_topics):
    """{pid: tag} from the model's reply, for the problems asked about only.
    `needs_topics(pid)` says whether a problem's topics were asked for; a tag
    without them then is dropped (asked again on the next run)."""
    asked = {p['id'] for p in problems}
    out = {}
    for item in (reply or {}).get('tags') or []:
        if not isinstance(item, dict) or item.get('id') not in asked:
            continue
        tag = clean(item)
        if not tag:
            continue
        if needs_topics(item['id']):
            if not tag.get('topics'):
                continue
        else:
            tag.pop('topics', None)
        out[item['id']] = tag
    return out
