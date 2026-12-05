r"""Working back through a miss one step at a time: the tutor.

A miss already shows the answer and the worked solution. Read in one go, that
is easy to nod along to and forget. The tutor is the same material taken in
stages, each one shown only when the student asks for it:

    idea     the technique that cracks the problem and its one-line idea
             (backend/amc/catalog.py TECHNIQUE_IDEA), then the problem's main
             idea when it has one
    steps    the worked solution one step at a time. Where a step ends in a
             number ("... $= 32$") that number is hidden and asked for first
             (`checkpoint`); a step without one is read, then marked "had it"
             or "missed it". The first step missed is where it went wrong.
    trap     the problem's common mistake, when it has one
    twin     one problem to do alone that uses the same idea (`twin`): a new
             version with new numbers where the problem has a template
             (backend/amc/variants.py), else one with the same technique near
             its rating. Missed, a second; missed twice, a learn set.

Nothing here is written for the tutor. Every word is the problem's own
write-up, its technique's idea and the template's trap, and every number
checked is one the write-up itself works out, so there is no model to be
wrong. The technique of an official problem is its hand-sorted tag
(backend/amc/tagging.py).

It is offered, never opened, after a miss the student could not have fixed by
being more careful: a reveal, or a wrong answer put down to a wrong idea, no
way in, or a guess (`offered`). A slip, a misreading or the clock keep their
own drills (backend/amc/misses.py). Settings can turn the offer off.

Before any step, the wrong answer is read against the write-up (`diagnose`):
one that is a template's usual slip says so and shows that trap; one that is
the number an earlier step works out says the work went off after that step.

Each run is kept in amc_tutor_runs (data/sql/amc.sql): which steps were had
and missed, where it broke, the twins and how they went. The twin's result is
the student's own next answer to it (`twin_result`), given on its page like
any other.
"""
import re
from fractions import Fraction as F

from backend.amc import catalog, engine, misses, variants
from backend.amc import problems as pb

#: Miss reasons the tutor is offered after (and a reveal, or no reason given).
#: The others mean the idea was there: misses.next_step's drills fit them.
SKIP_REASONS = ('careless', 'misread', 'time')
#: Twins tried before the tutor hands over to a learn set.
MAX_TWINS = 2
#: What a step can be marked. `right`/`wrong` answer a checked number;
#: `had`/`missed` are the student's word on a step without one.
STEP_MARKS = ('right', 'wrong', 'had', 'missed')
STAGES = ('idea', 'steps', 'twin', 'done')
OUTCOMES = ('', 'passed', 'failed', 'closed')

# ---------------------------------------------------------------------------
# Checked numbers
# ---------------------------------------------------------------------------
#: Inline maths, `$...$`, not an escaped dollar sign.
_MATH = re.compile(r'(?<!\\)\$(.+?)(?<!\\)\$', re.S)
_VALUE = r'-?\d+(?:\.\d+)?|-?\\[dt]?frac\{-?\d+\}\{\d+\}|-?\\[dt]?frac\d\d'
#: A segment that ends "= <number>" (a degree or percent sign may follow).
_TAIL = re.compile(r'(?<![<>\\!])=\s*(?P<v>' + _VALUE + r')\s*(?:\^\\circ|\^\{\\circ\}|\\%)?\s*[.,;]?\s*$')
_ANSWER = re.compile(r'\s*The answer is\b')


def value_of(text):
    """The number `text` writes ("84", "-3", "0.5", "\\frac{2}{3}",
    "-\\tfrac{11}{3}", "\\frac46"), as a Fraction, or None."""
    t = (text or '').strip().strip('$').strip()
    sign = 1
    if t.startswith('-'):
        sign, t = -1, t[1:].strip()
    m = re.fullmatch(r'\\[dt]?frac\{(-?\d+)\}\{(\d+)\}', t) or re.fullmatch(r'\\[dt]?frac(\d)(\d)', t)
    if m:
        den = int(m.group(2))
        return sign * F(int(m.group(1)), den) if den else None
    if re.fullmatch(r'\d+(?:\.\d+)?', t):
        return sign * F(t)
    return None


def fmt(v):
    """A Fraction as the page writes it back: "84", "-3", "2/3"."""
    v = F(v)
    return str(v.numerator) if v.denominator == 1 else '{}/{}'.format(v.numerator, v.denominator)


def _alone(value_text, text):
    """Whether `value_text` turns up in `text` as a number on its own."""
    return re.search(r'(?<![\d.])' + re.escape(value_text) + r'(?![\d.])', text) is not None


def checkpoint(step):
    """The number a step works out, to be asked for before the step is read:
    {'prompt': the step with that number hidden, 'value': "32"}, or None.

    The number is the last "= <number>" in the step's maths, before any "The
    answer is". A step that writes the same number twice (so hiding one would
    leave it showing) has none, and is read and marked instead."""
    cut = _ANSWER.search(step)
    body = step[:cut.start()] if cut else step
    for m in reversed(list(_MATH.finditer(body))):
        inner = m.group(1)
        t = _TAIL.search(inner)
        if not t:
            continue
        v = value_of(t.group('v'))
        if v is None:
            continue
        at, end = m.start(1) + t.start('v'), m.start(1) + t.end('v')
        prompt = (body[:at] + r'\boxed{\,?\,}' + body[end:]).strip()
        if _alone(t.group('v').lstrip('-'), prompt):
            return None
        return {'prompt': prompt, 'value': fmt(v)}
    return None


# ---------------------------------------------------------------------------
# The lesson
# ---------------------------------------------------------------------------
def _steps(p):
    s = p.get('solution') or []
    return [s] if isinstance(s, str) else list(s)


def given_value(p, given):
    """The wrong answer as a number: an AIME integer, or the value of the
    choice picked. None when it is not one (a reveal, a choice in words)."""
    given = str(given or '').strip()
    if not given:
        return None
    if p.get('choices'):
        i = 'ABCDE'.find(given.upper())
        if len(given) != 1 or i < 0 or i >= len(p['choices']):
            return None
        return value_of(p['choices'][i])
    return value_of(given)


def diagnose(p, given, steps):
    """What the wrong answer itself says, from the write-up alone:
    {'kind': 'slip'} for a template's usual slip (the trap says which), or
    {'kind': 'step', 'step': i, 'value': "9"} when it is what step `i`
    works out (so the work went off after it), or None."""
    v = given_value(p, given)
    if v is None or v == given_value(p, p.get('answer')):
        return None
    if p.get('trap') and v in variants.slips(p['id']):
        return {'kind': 'slip'}
    for i, s in enumerate(steps[:-1]):
        if s['check'] and F(s['check']['value']) == v:
            return {'kind': 'step', 'step': i, 'value': fmt(v)}
    return None


def technique_of(p):
    """{'id', 'name', 'idea'} for the problem's technique, or None (an
    official problem not tagged yet has the placeholder 'official')."""
    tid = p.get('technique')
    idea = catalog.TECHNIQUE_IDEA.get(tid)
    return {'id': tid, 'name': catalog.technique_name(tid), 'idea': idea} if idea else None


def teachable(p):
    """Whether there is anything to work through: steps, or at least the idea."""
    return bool(_steps(p) or technique_of(p))


def lesson(p, given=''):
    """Everything the tutor shows for problem `p`, missed with `given`."""
    steps = [{'text': s, 'check': checkpoint(s)} for s in _steps(p)]
    return {
        'technique': technique_of(p),
        'insight': p.get('insight') or None,
        'trap': p.get('trap') or None,
        'steps': steps,
        'diagnosis': diagnose(p, given, steps),
        # An official problem with no write-up: its solutions are on AoPS.
        'aops_url': None if steps else p.get('aops_url'),
    }


def offered(p, reason):
    """Whether to offer the tutor after a miss of `p` put down to `reason`
    ('' when none was given, 'reveal' for a reveal)."""
    return reason not in SKIP_REASONS and teachable(p)


# ---------------------------------------------------------------------------
# The twin
# ---------------------------------------------------------------------------
def _same_text(a, b):
    return engine.plain(a['statement']).strip() == engine.plain(b['statement']).strip()


def twin(p, hist, review_by_id, today, exclude=()):
    """One problem to do alone after the steps, as misses._brief gives it
    plus `why`; None when there is none. A new version of `p` first, then
    one with the same technique near its rating, then one with a technique of
    the same family in its topic. Never `p`, one in `exclude`, or the same
    problem on the other paper of its year."""
    exclude = set(exclude)
    v = variants.unseen(p['id'], set(hist) | exclude | {p['id']})
    if v:
        return {**misses._brief(v), 'why': 'The same problem with new numbers'}
    tech = p['technique']
    rating = float(p.get('rating') or 0)
    near = lambda q: abs(q['rating'] - (rating - 0.5))
    fresh = lambda q: q['id'] not in exclude and not _same_text(q, p)
    if tech in catalog.TECHNIQUE_FAMILY:
        found = misses._pick(p, lambda q: q['technique'] == tech and fresh(q), hist, review_by_id, today, near, n=1)
        if found:
            return {**found[0], 'why': 'Uses {}'.format(misses._lower(catalog.technique_name(tech)))}
        family = catalog.TECHNIQUE_FAMILY[tech]
        in_topic = lambda q: q['topic'] == p['topic'] or p['topic'] in q['also']
        found = misses._pick(p, lambda q: fresh(q) and in_topic(q) and catalog.TECHNIQUE_FAMILY.get(q['technique']) == family,
                             hist, review_by_id, today, near, n=1)
        if found:
            other = pb.get(found[0]['id'])['technique']
            return {**found[0], 'why': 'A related idea: {}'.format(misses._lower(catalog.technique_name(other)))}
    return None


def twin_result(attempts, twin_id, since):
    """'passed' or 'failed' from the first answer to `twin_id` given at or
    after `since` (a reveal is a miss), or '' while there is none."""
    for a in attempts:
        if a['problem_id'] == twin_id and a['at'] >= since:
            return 'passed' if a['correct'] else 'failed'
    return ''


# ---------------------------------------------------------------------------
# A run as the page sees it
# ---------------------------------------------------------------------------
def settle(run, attempts):
    """`run` with each twin's result read from the answers since it was
    dealt, and the outcome they make. Returns (run, changed)."""
    changed = False
    twins = []
    for t in run['twins']:
        result = t.get('result') or twin_result(attempts, t['id'], t.get('at') or run['started_at'])
        if result != (t.get('result') or ''):
            changed = True
        twins.append({**t, 'result': result})
    outcome = run['outcome']
    if any(t['result'] == 'passed' for t in twins):
        outcome = 'passed'
    elif sum(1 for t in twins if t['result'] == 'failed') >= MAX_TWINS:
        outcome = 'failed'
    if outcome != run['outcome']:
        changed = True
    return {**run, 'twins': twins, 'outcome': outcome}, changed


def view(run):
    """The run for the page: its stage, marks and twins (with their previews)."""
    twins = []
    for t in run['twins']:
        q = pb.get(t['id'])
        if q:
            twins.append({**misses._brief(q), 'why': t.get('why') or '', 'result': t.get('result') or ''})
    last = twins[-1] if twins else None
    return {
        'id': run['id'], 'problem_id': run['problem_id'], 'stage': run['stage'],
        'steps': run['steps'], 'broken': run['broken'], 'twins': twins, 'outcome': run['outcome'],
        # Another twin is on offer after a miss, until MAX_TWINS.
        'can_retry': bool(last and last['result'] == 'failed' and len(twins) < MAX_TWINS),
    }
