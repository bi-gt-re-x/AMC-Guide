"""The Solution button on an official problem AMC Guide has not written up
(backend/amc/writeups.py), with the model replaced by a fake: what it writes is
kept only when it reaches the official answer, is written once for everyone,
and is never sent before the problem has been answered."""
import json
import re

import pytest

from backend.amc import ai, catalog, official, writeups
from tests.test_amc_ai import fake_model  # noqa: F401
from tests.test_amc_official import _full_contest

PID = '2008-amc-10a-3'
URL = '/api/amc/ai/solution/' + PID
GOOD = {'insight': 'Count it.', 'solution': ['Let $n$ be the count.', r'First, $\frac{6}{2} = 3$.', r'So the answer is $\textbf{(A)}\ 3$.'],
        'trap': 'Counting twice.', 'answer': 'A'}


@pytest.fixture
def paper(client, monkeypatch):
    monkeypatch.setattr(writeups, '_file', lambda: {})       # not the ones already written
    monkeypatch.setenv('AMC_IMPORTERS', 'temu,tester')
    monkeypatch.setattr(writeups, '_start', writeups._write_quietly)     # written before `prepare` returns
    body, key = _full_contest()
    assert client.post('/api/amc/contests/2008-amc-10a/import',
                       json={'problems': body, 'key': key, 'save': True}).json()['saved']
    return client


SOUND = {'problem': '', 'sound': True}


def _answer(client):
    return client.post('/api/amc/problems/{}/attempt'.format(PID), json={'answer': 'B'}).json()


def test_written_while_the_problem_is_open_and_there_once_it_is_answered(paper, fake_model):  # noqa: F811
    calls, answers = fake_model
    answers.update({'Write the solution': GOOD, 'Check this': SOUND})
    prepared = paper.post(URL + '/prepare').json()
    assert prepared['success'] and set(prepared) <= {'success', 'ready', 'message'}
    early = paper.post(URL).json()
    assert not early['success'] and 'solution' not in early
    _answer(paper)
    got = paper.post(URL).json()
    assert got['success'] and got['solution'] == GOOD['solution'] and got['trap'] == GOOD['trap']
    assert paper.post(URL + '/prepare').json()['ready']
    assert len(calls) == 2          # written, and checked


def test_one_that_misses_the_official_answer_is_never_shown(paper, fake_model):  # noqa: F811
    calls, answers = fake_model
    answers['Write the solution'] = {**GOOD, 'answer': 'C'}
    _answer(paper)
    got = paper.post(URL).json()
    assert not got['success'] and 'held up' in got['message'] and len(calls) == writeups.TRIES
    # Not paid for again on every visit, only when asked for.
    paper.post(URL + '/prepare')
    assert len(calls) == writeups.TRIES
    answers.update({'Write the solution': GOOD, 'Check this': SOUND})
    assert paper.post(URL).json()['success']


def test_right_answer_by_steps_that_do_not_follow_is_written_again(paper, fake_model):  # noqa: F811
    calls, answers = fake_model
    better = {**GOOD, 'trap': 'The second one.'}
    briefs = []
    answers['Write the solution'] = lambda brief: briefs.append(brief) or (better if 'turned down' in brief else GOOD)
    reviews = iter([{'problem': 'Step 2 does not follow.', 'sound': False}, SOUND])
    answers['Check this'] = lambda brief: next(reviews)
    _answer(paper)
    assert paper.post(URL).json()['trap'] == better['trap']
    assert 'Step 2 does not follow.' in briefs[1] and len(calls) == 4


def test_one_that_needs_a_missing_figure_is_asked_for_once(paper, fake_model):  # noqa: F811
    calls, answers = fake_model
    answers['Write the solution'] = {**GOOD, 'answer': 'none'}
    _answer(paper)
    assert not paper.post(URL).json()['success'] and len(calls) == 1


def test_math_is_put_in_the_sites_one_convention():
    assert writeups._tidy('So:\n\\[ x = 1 \\]\nand \\(y\\) is **two**.') == 'So:$$x = 1$$and $y$ is two.'
    assert writeups._tidy(r'$a \\[2pt] b$') == r'$a \\[2pt] b$'


def test_broken_tex_is_refused():
    p = {'level': 'AMC 10', 'answer': 'A'}
    assert writeups._checked(GOOD, p)
    assert not writeups._checked({**GOOD, 'solution': ['One.', 'Half is $\x0crac12$.', 'Done.']}, p)
    assert not writeups._checked({**GOOD, 'solution': ['One.', 'An odd $ sign.', 'Done.']}, p)
    assert not writeups._checked({**GOOD, 'answer': 'none'}, p)
    assert not writeups._checked({**GOOD, 'solution': ['One.', 'Wait, that is wrong.', 'Done.']}, p)
    assert writeups._checked({**GOOD, 'answer': '042'}, {'level': 'AIME', 'answer': 42})


def test_preparing_leaves_half_the_days_requests_for_the_rest(paper, fake_model, monkeypatch):  # noqa: F811
    calls, answers = fake_model
    answers.update({'Write the solution': GOOD, 'Check this': SOUND})
    monkeypatch.setattr(ai, 'used_today', lambda user: ai._limit() // 2)
    assert paper.post(URL + '/prepare').json()['ready'] is False
    assert calls == []


def test_without_a_key_it_says_so(paper):
    _answer(paper)
    assert paper.post(URL + '/prepare').json()['ready'] is False
    assert not paper.post(URL).json()['success']


def test_every_filed_solution_is_whole_and_for_an_official_problem():
    for pid, entry in writeups._file().items():
        contest, number = official.split_id(pid)
        p = {'level': catalog.PAST_BY_ID[contest]['level'], 'answer': entry['answer']}
        assert writeups._checked(entry, p), pid


def test_a_filed_solution_for_another_answer_is_passed_over(monkeypatch, client):
    p = {'id': PID, 'statement': 'x', 'choices': None, 'answer': 'A'}
    monkeypatch.setattr(writeups, '_file', lambda: {PID: GOOD})
    assert writeups.stored(p)['solution'] == GOOD['solution']
    assert writeups.stored({**p, 'answer': 'B'}) is None


def test_every_filed_solution_is_whole():
    """backend/amc/written_solutions.json: each is several steps, its math is closed,
    and it would pass the same checks as one the model writes."""
    with open(writeups.FILE, encoding='utf-8') as f:
        filed = json.load(f)
    assert filed
    for pid, s in filed.items():
        assert set(s) == {'answer', 'insight', 'solution', 'trap'}, pid
        assert 3 <= len(s['solution']) <= 10 and s['insight'] and s['trap'], pid
        kept = writeups._checked(s, {'id': pid, 'answer': s['answer'], 'choices': None,
                                     'level': 'AIME' if '-aime-' in pid else 'AMC 10'})
        assert kept and kept['solution'] == s['solution'], pid
        for text in [s['insight'], s['trap']] + s['solution']:
            # A bare \prime draws full size; a backslash outside math would show.
            assert '\\prime' not in text and '\\' not in re.sub(r'\$[^$]+\$', '', text), (pid, text)
