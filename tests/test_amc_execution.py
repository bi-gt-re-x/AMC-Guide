"""The exam strategy and the execution analysis (backend/amc/execution.py).

What to do first (the strategy rows, where the student stands, the biggest
opportunity and the next action), and what keeps going wrong: every miss with
its topic, the kind of error the student said it was and the points it cost.
"""
from datetime import date

import pytest

from backend.amc import catalog, execution, misses, scoreplan
from backend.amc import problems as pb
from backend.amc.bank import BY_ID
from tests.test_amc_scoreplan import _practice, _sit, _wrong


@pytest.fixture(autouse=True)
def today(monkeypatch):
    tick = {'n': 0}

    def now():
        tick['n'] += 1
        return '2026-11-12T{:02d}:{:02d}:{:02d}'.format(8 + tick['n'] // 3600, tick['n'] // 60 % 60, tick['n'] % 60)
    monkeypatch.setattr('backend.api.amc._today', lambda: date(2026, 11, 12))
    monkeypatch.setattr('backend.amc.store._now', now)


PAPER = catalog.MOCK_BY_ID['mock-10-6']['problems']


def _answers(wrong=(), blank=(), upto=12):
    out = {}
    for n, pid in enumerate(PAPER, start=1):
        if n in blank or (n > upto and n not in wrong):
            continue
        out[str(n)] = _wrong(pid) if n in wrong else str(BY_ID[pid]['answer'])
    return out


def _plan(client):
    reply = client.get('/api/amc/score-plan?level=AMC 10').json()
    assert reply['success'], reply
    return reply


def _tag(client, mock_id, number, reason):
    reply = client.post('/api/amc/mocks/{}/reason'.format(mock_id), json={'number': number, 'reason': reason}).json()
    assert reply['success'], reply


# -- The strategy ------------------------------------------------------------
def test_there_is_no_strategy_before_there_is_a_plan(client):
    reply = _plan(client)
    assert reply['strategy'] is None and reply['execution']['sittings'] == 0


def test_the_strategy_covers_every_question_once_in_order(client):
    _practice(client)
    reply = _plan(client)
    rows = reply['strategy']['rows']
    assert [r['id'] for r in rows] == [p[0] for p in execution.PRIORITIES if p[0] in {r['id'] for r in rows}]
    seen = []
    for r in rows:
        for part in r['questions'].split(', '):
            a, _, b = part.partition('–')
            seen += range(int(a), int(b or a) + 1)
    assert sorted(seen) == list(range(1, 26))
    # With practice alone there is no score to show, and the next step is a mock.
    assert reply['strategy']['position']['estimate'] is None
    assert reply['strategy']['opportunity']['kind'] == 'sit'


def test_a_sitting_gives_the_three_numbers_and_the_next_action(client):
    _practice(client)
    _sit(client, 'mock-10-6', _answers(wrong=(1, 2, 4)))
    reply = _plan(client)
    s = reply['strategy']
    assert s['position']['average'] == reply['sittings'][0]['score']
    assert s['position']['estimate'] == reply['plan']['expected'] and s['position']['target'] == reply['plan']['goal']
    assert s['opportunity']['kind'] == 'execution' and s['opportunity']['points'] > 0
    assert s['action']['text'].startswith('Review your mistake')
    assert {l['to'] for l in s['action']['links']} <= {'/problems/' + PAPER[n - 1] for n in (1, 2, 4)}


def test_a_mistake_put_right_is_not_the_next_action(client):
    _practice(client)
    _sit(client, 'mock-10-6', _answers(wrong=(1, 2, 3, 4)))
    links = _plan(client)['strategy']['action']['links']
    pid = links[0]['to'].rsplit('/', 1)[1]
    assert pid in PAPER[:4]
    client.post('/api/amc/problems/{}/attempt'.format(pid), json={'answer': str(BY_ID[pid]['answer'])})
    action = _plan(client)['strategy']['action']
    assert all(l['to'] != '/problems/' + pid for l in action['links'])


def test_on_the_aime_nothing_is_left_blank():
    plan = {'ready': True, 'level': 'AIME', 'goal': 5, 'positions': [
        {'number': n, 'zone': 'bank' if n < 3 else 'skip', 'minutes': 5} for n in range(1, 16)]}
    out = execution.strategy(plan, [], execution.analysis('AIME', plan, []), [], lambda m: False)
    assert [r['questions'] for r in out['rows']] == ['1–2', '3–15']
    assert 'guess' in out['rows'][1]['strategy'] and 'blank' not in out['rows'][1]['strategy'].lower()


# -- The mistakes ------------------------------------------------------------
def test_each_miss_has_its_topic_its_error_and_what_it_cost(client):
    _practice(client)
    mock_id = _sit(client, 'mock-10-6', _answers(wrong=(2,), blank=(4,)))
    _tag(client, mock_id, 2, 'careless')
    found = _plan(client)['execution']
    by = {m['number']: m for m in found['mistakes']}
    assert by[2]['type'] == 'careless' and by[2]['type_label'] == 'Calculation error' and by[2]['lost'] == 6
    assert by[2]['topic_name'] == catalog.TOPIC_BY_ID[pb.get(PAPER[1])['topic']]['name']
    # A blank keeps its 1.5, and one nobody has marked is not guessed at.
    assert by[4]['lost'] == 4.5 and by[4]['type'] is None
    assert [c['id'] for c in by[4]['choices']] == list(misses.BLANK_REASONS)
    assert found['lost'] == sum(m['lost'] for m in found['mistakes'])
    assert found['unmarked']['count'] == len(found['mistakes']) - 1


def test_the_kinds_of_error_add_up_and_the_dearest_leads(client):
    _practice(client)
    mock_id = _sit(client, 'mock-10-6', _answers(wrong=(1, 2, 3, 5)))
    for n in (1, 2, 3):
        _tag(client, mock_id, n, 'careless')
    _tag(client, mock_id, 5, 'misread')
    found = _plan(client)['execution']
    assert [(t['id'], t['count'], t['lost']) for t in found['types']] == [('careless', 3, 18), ('misread', 1, 6)]
    assert found['summary'].startswith('You lost 18 points across your last mock because of calculation errors.')
    texts = [a['text'] for a in found['advice']]
    assert texts[0].startswith('Spend more time checking your calculations')
    assert any('Read the question again' in t for t in texts) and len(texts) <= 4


def test_the_new_kind_of_error_can_be_chosen_and_leads_somewhere(client):
    _practice(client)
    mock_id = _sit(client, 'mock-10-6', _answers(wrong=(2,)))
    reply = client.post('/api/amc/mocks/{}/reason'.format(mock_id), json={'number': 2, 'reason': 'concept'}).json()
    assert reply['success'] and reply['step']['action']['to'].endswith('mode=learn')
    assert _plan(client)['execution']['types'][0]['label'] == 'Conceptual misunderstanding'


def test_another_account_sees_none_of_it(client, stranger):
    _practice(client)
    _sit(client, 'mock-10-6', _answers(wrong=(2,)))
    assert stranger.get('/api/amc/score-plan?level=AMC 10').json()['execution']['mistakes'] == []


# -- The wording --------------------------------------------------------------
def _sitting(results, zones=None, reasons=None):
    """A sitting of made-up results: {number: result}, on mock-10-6's problems."""
    return {'id': 'm', 'name': 'Mock', 'at': '2026-11-01', 'level': 'AMC 10', 'lost_guessing': 0,
            'rows': [{'number': n, 'problem_id': PAPER[n - 1], 'result': r} for n, r in results.items()],
            'zones': zones or {}, 'reason_of': lambda row: (reasons or {}).get(row['number'])}


def test_losing_points_on_easy_problems_is_called_execution():
    s = _sitting({1: 'wrong', 2: 'wrong', 3: 'wrong'}, zones={1: 'bank', 2: 'bank', 3: 'bank'})
    found = execution.analysis('AMC 10', {'positions': []}, [s, s])
    assert 'problems you can already do' in found['title'] and 'your last 2 mocks' in found['body']
    assert '#1–3' in found['body'] and found['focus'] == 'execution'


def test_the_weakness_and_the_opportunity_always_agree():
    # Few points on easy problems, many on the middle ones: both say the middle.
    s = _sitting({1: 'wrong', 14: 'wrong', 15: 'wrong', 16: 'wrong'},
                 zones={1: 'bank', 14: 'work', 15: 'work', 16: 'work'})
    plan = {'ready': True, 'level': 'AMC 10', 'goal': 100, 'expected': 90, 'positions': [
        {'number': n, 'zone': 'bank' if n < 13 else 'work', 'minutes': 2} for n in range(1, 26)]}
    found = execution.analysis('AMC 10', plan, [s])
    out = execution.strategy(plan, [s], found, [80], lambda m: False)
    assert found['focus'] == out['opportunity']['kind'] == 'learn'
    assert 'already do' not in found['title']
    # And guessing, when it costs the most.
    s = {**_sitting({1: 'correct'}), 'lost_guessing': 9}
    found = execution.analysis('AMC 10', plan, [s])
    assert found['focus'] == execution.strategy(plan, [s], found, [80], lambda m: False)['opportunity']['kind'] == 'guessing'


def test_missing_only_hard_problems_is_not():
    s = _sitting({1: 'correct', 23: 'wrong'}, zones={1: 'bank', 23: 'skip'})
    found = execution.analysis('AMC 10', {'positions': []}, [s])
    assert found['title'] == 'The problems you miss are the hardest ones.'


def test_a_perfect_sitting_has_nothing_to_fix():
    found = execution.analysis('AMC 10', {'positions': []}, [_sitting({1: 'correct'})])
    assert found['lost'] == 0 and found['mistakes'] == [] and found['advice'] == []


def test_a_subject_that_moved_and_one_that_did_not():
    by = {}
    for n, pid in enumerate(PAPER, start=1):
        by.setdefault(catalog.TOPIC_BY_ID[pb.get(pid)['topic']]['category'], []).append(n)
    up, same = [s for s, nums in sorted(by.items(), key=lambda x: -len(x[1])) if len(nums) >= execution.MIN_TREND][:2]
    older = _sitting({**{n: 'wrong' for n in by[up]}, **{n: 'correct' for n in by[same]}})
    newer = _sitting({**{n: 'correct' for n in by[up]}, **{n: 'correct' for n in by[same]}})
    trends = {t['id']: t for t in execution.analysis('AMC 10', {'positions': []}, [newer, older])['trends']}
    assert trends[up]['change'] == 'up' and trends[up]['before'] == 0 and trends[up]['now'] == 100
    assert trends[same]['change'] == 'same'


def test_one_sitting_shows_no_trend():
    assert execution.analysis('AMC 10', {'positions': []}, [_sitting({1: 'wrong'})])['trends'] == []


def test_numbers_read_as_a_list():
    assert execution._numbers([4, 7]) == '#4 and #7'
    assert execution._numbers([1, 2, 3, 7, 9]) == '#1–3, #7 and #9'
    assert execution._numbers([5]) == '#5'


def test_lost_points_by_contest():
    assert execution.lost('AMC 12', 'wrong') == 6 and execution.lost('AMC 12', 'blank') == 4.5
    assert execution.lost('AIME', 'wrong') == execution.lost('AIME', 'blank') == 1
    assert scoreplan.worth('AIME') == (1, 0)
