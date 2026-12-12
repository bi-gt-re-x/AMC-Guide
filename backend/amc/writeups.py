"""Solutions for the official problems AMC Guide has not written up itself.

backend/amc/official_solutions.py holds the ones written by hand. Every other
imported problem gets its solution from the model (backend/amc/ai.py), once,
and it is kept for every account (table `amc_ai`, kind 'solution').

The model solves the problem without being told the key, and what it writes is
kept only if it lands on the official answer and a second, separate reading of
it finds every step sound. The second matters: these problems are famous, and a
model that knows an answer can reach it through steps that do not follow. One
that fails either is written again with what was wrong, and if none holds up the
page says there is none and links to AoPS instead.

So that it is there when the problem is answered, the page asks for it to be
written while the problem is still being worked on (`prepare`). Nothing of it
is sent until the problem has been answered (backend/api/amc_ai.py).
scripts/write_solutions.py writes a backlog ahead of time, and those are kept
in written_solutions.json beside this file.
"""
import functools
import json
import os
import re
import threading

from backend.amc import ai, create

KIND = 'solution'
#: Every try failed a check: not tried again unless asked for.
MISSED = 'solution-missed'
TRIES = 3
#: What Groq and Grok are given; Gemini takes more on its own (planner.GEMINI_MAX_TOKENS).
MAX_TOKENS = 6000

SYSTEM = """\
You write the worked solution to a contest problem for a middle or high school
student who has just tried it and may be stuck. Solve it completely and check
your work before writing. Then give:

* insight: the one idea that cracks it, in a sentence.
* solution: the whole way through, in steps, so that a student who could not
  start the problem can follow every line. Four to six steps for an easy
  problem, up to ten for a hard one. Each step does one thing: first say what
  you are doing and why, then show all of the working for it. Two to four short
  sentences a step.
  - Start by restating what is given and what is wanted, naming each variable.
  - Skip no algebra or arithmetic: write the intermediate results, one
    equation after another, not only the final one.
  - When you use a theorem or formula, name it and say in plain words what it
    states and why it applies here.
  - In a counting or casework problem, list the cases, show the count for each,
    and say why none is missed or counted twice.
  - In a geometry problem, say where each point is, since the student may have
    no drawing beside the solution.
  - The last step states the answer: "The answer is $\\textbf{(C)}\\ 12$." with
    the right letter and value, or "The answer is $\\boxed{042}$." on an AIME problem.
* trap: the mistake that costs the most people the points, and why it is wrong.

Use only methods an AMC or AIME student knows: no calculus. Every step must
really follow from the ones before: never quote the answer from memory or say
"it can be shown". Write the finished solution, not your search for it. Do not
number the steps. If the problem cannot be solved from what you are given (it
needs a figure that is missing), put "none" as the answer.
""" + ai.VOICE

SCHEMA = {
    'type': 'object',
    'properties': {
        'insight': {'type': 'string', 'description': 'The main idea, one sentence.'},
        'solution': {'type': 'array', 'items': {'type': 'string'}, 'description': 'The steps, in order.'},
        'trap': {'type': 'string', 'description': 'The most common mistake, one sentence.'},
        'answer': {'type': 'string', 'description': 'A letter A-E, or an integer 0-999 for an AIME problem.'},
    },
    'required': ['insight', 'solution', 'trap', 'answer'],
    'additionalProperties': False,
}

#: The model arguing with itself, which is not a solution to show anyone.
THINKING = re.compile(r"\b(wait,|hmm|oops|let me|let's re-?(check|read|examine|evaluate))", re.I)

#: The solutions written ahead of time (scripts/write_solutions.py --save), by
#: problem id, each with the answer it arrives at. In the repository, so every
#: install has them; one written since is in the database.
FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'written_solutions.json')

REVIEW_SYSTEM = """\
You check a worked solution to a contest problem before students see it. Its
final answer is known to be right, so do not grade that: check that the way
there is real. Work through every step yourself. It is not sound if any step
contains a false statement or a wrong calculation, does not follow from what
came before, hides a gap ("simplifies to", "it can be shown", "...") where the
real work should be, changes course midway, misses a case, contradicts itself,
or assumes something the problem does not give (a figure that is not there).
Small matters of style are fine. If it is not sound, say in one or two
sentences which step and what is wrong.
"""

REVIEW_SCHEMA = {
    'type': 'object',
    'properties': {
        'problem': {'type': 'string', 'description': 'What is wrong and where, or empty.'},
        'sound': {'type': 'boolean'},
    },
    'required': ['problem', 'sound'],
    'additionalProperties': False,
}

# One writer per problem in this process: a click while `prepare` is still
# writing waits for that solution instead of paying for a second one.
_guard = threading.Lock()
_writing = {}


def wanted(p):
    """Whether this problem's solution has to come from here."""
    return bool(p and p.get('official') and not p.get('solution'))


def _key(p):
    return ai.key_of(p['id'], p['statement'], p.get('choices'), str(p['answer']))


@functools.lru_cache(maxsize=1)
def _file():
    try:
        with open(FILE, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def stored(p):
    """{'solution', 'insight', 'trap'} as already written, or None. One in the
    file for another answer than the imported key's is passed over, as in
    official_solutions.for_problem."""
    filed = _file().get(p['id'])
    if filed and filed['answer'] == str(p['answer']):
        return {k: filed[k] for k in ('solution', 'insight', 'trap')}
    have = ai.cached(KIND, _key(p))
    return have['data'] if have else None


def _brief(p):
    text = 'Contest: {}.\n\n{}'.format(p['level'], p['statement'])
    if p.get('choices'):
        text += '\n\n' + '\n'.join('({}) {}'.format('ABCDE'[i], c) for i, c in enumerate(p['choices']))
    figure = (p.get('diagram') or '').strip()
    if figure:
        text += '\n\nThe figure, as {} source:\n{}'.format('SVG' if figure.startswith('<') else 'Asymptote', figure[:6000])
    return text


def _tidy(text):
    """The site's one math convention (frontend MathText): `$` inline, `$$` on its own line."""
    text = re.sub(r'\s*(?<!\\)\\\[\s*', '$$', text)
    text = re.sub(r'\s*(?<!\\)\\\]\s*', '$$', text)
    text = re.sub(r'(?<!\\)\\[()]', '$', text)
    return text.replace('**', '')


def _checked(found, p):
    """The model's write-up, or None if it misses the official answer or its shape is wrong."""
    if create._clean_answer(found.get('answer'), p['level'] == 'AIME') != str(p['answer']):
        return None
    steps = [_tidy(step) for step in ai.strings(found.get('solution'), limit=14, length=3000)]
    data = {'solution': steps, 'insight': _tidy(ai.text(found.get('insight'), 700)),
            'trap': _tidy(ai.text(found.get('trap'), 700))}
    if len(steps) < 3 or not data['insight']:
        return None
    if any(THINKING.search(step) for step in steps):
        return None
    for piece in steps + [data['insight'], data['trap']]:
        # An odd `$`, or a `\\frac` sent with one backslash, which JSON reads as a control character.
        if piece.replace('\\$', '').count('$') % 2 or any(c in piece for c in '\b\f\t\r\v'):
            return None
    return data


def _faults(user, p, data):
    """What a second reading finds wrong with the steps, or '' when they are sound."""
    brief = '{}\n\nOfficial answer: {}\n\nThe solution to check:\n{}'.format(_brief(p), p['answer'], '\n'.join(
        'Step {}. {}'.format(i, step) for i, step in enumerate(data['solution'], 1)))
    found = ai.ask(user, REVIEW_SYSTEM, brief, REVIEW_SCHEMA, instruction='Check this solution.', max_tokens=MAX_TOKENS)
    if found.get('sound') is True:
        return ''
    return ai.text(found.get('problem'), 600) or 'A step does not follow.'


def write(user, p):
    """The problem's solution: the stored one, or a new one, written and kept.
    Raises ai.AIUnavailable with the sentence the page shows."""
    key = _key(p)
    with _guard:
        lock = _writing.setdefault(key, threading.Lock())
    with lock:
        have = stored(p)
        if have:
            return have
        wrong = ''
        for _ in range(TRIES):
            brief = _brief(p) + ('\n\nAn earlier solution was turned down: {} Write a new one that is right '
                                 'all the way through.'.format(wrong) if wrong else '')
            found = ai.ask(user, SYSTEM, brief, SCHEMA, instruction='Write the solution.', max_tokens=MAX_TOKENS)
            if ai.text(found.get('answer')).lower() == 'none':
                break                       # it needs a figure that is missing: asking again will not help
            data = _checked(found, p)
            if not data:
                continue
            wrong = _faults(user, p, data)
            if not wrong:
                ai.remember(KIND, key, '', data)
                return data
        ai.remember(MISSED, key, '', {})
    raise ai.AIUnavailable('No solution yet: none written so far held up when it was checked, so none is shown.')


def _write_quietly(user, p):
    try:
        write(user, p)
    except ai.AIUnavailable:
        pass                    # the page asks again, and says why, on a click


def _start(user, p):
    """Write it on a thread of its own. Separate so tests can wait for it."""
    threading.Thread(target=_write_quietly, args=(user, p), name='write-up', daemon=True).start()


def prepare(user, p):
    """Start writing this problem's solution if it has none; say whether one is
    already there. Only the first half of the account's daily AI requests go on
    this, so reading through a paper leaves the rest for hints."""
    if not wanted(p):
        return True
    if stored(p):
        return True
    key = _key(p)
    with _guard:
        busy = key in _writing and _writing[key].locked()
    if not busy and ai.provider() and not ai.cached(MISSED, key) and ai.used_today(user) < ai._limit() // 2:
        _start(user, p)
    return False
