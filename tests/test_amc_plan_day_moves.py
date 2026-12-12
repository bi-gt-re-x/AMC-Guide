"""Dragging the sets of the study plan: to another place on a day or to another
day of the week (amc_plan_layouts, applied by backend/amc/engine.py `arrange`).
What is dragged is kept, and the Today list, the days' minutes and the mocks follow."""
from datetime import timedelta

from backend.amc import consistency
from tests.test_amc_plan_day_edits import DAY, FRIDAY, SATURDAY, _day, _edit, planned  # noqa: F401

TODAY = DAY.isoformat()
SUNDAY = (DAY + timedelta(days=3)).isoformat()


def _ids(body, iso):
    return [b['id'] for b in _day(body, iso)['blocks']]


def _move(client, block, iso, index=0):
    body = client.post('/api/amc/plan/day/move', json={'block': block, 'date': iso, 'index': index}).json()
    assert body['success'], body
    return body


def _plan(client):
    return client.get('/api/amc/plan').json()


def test_a_set_moves_within_its_day_and_stays_there(planned):
    before = _ids(_plan(planned), TODAY)
    assert len(before) > 1
    body = _move(planned, before[-1], TODAY, 0)
    want = [before[-1]] + before[:-1]
    assert _ids(body, TODAY) == want == _ids(_plan(planned), TODAY)
    # A tick follows its item, not its place.
    key = body['today'][0]['key']
    body = planned.post('/api/amc/plan/check', json={'key': key, 'done': True}).json()
    body = _move(planned, want[0], TODAY, len(want) - 1)
    assert [i['key'] for i in body['today'] if i['done']] == [key]


def test_a_set_moved_to_another_day_changes_both_days_and_today(planned):
    start = _plan(planned)
    here, there = _day(start, TODAY), _day(start, SATURDAY)
    block = here['blocks'][-1]
    body = _move(planned, block['id'], SATURDAY, 0)
    assert _ids(body, SATURDAY) == [block['id']] + [b['id'] for b in there['blocks']]
    assert _day(body, TODAY)['minutes'] == here['minutes'] - block['minutes']
    assert _day(body, SATURDAY)['minutes'] == there['minutes'] + block['minutes']
    assert len(body['today']) == len(start['today']) - 1
    # And what the dashboard shows is the same list.
    assert [i['key'] for i in planned.get('/api/amc/dashboard').json()['plan']['today']] == [i['key'] for i in body['today']]


def test_a_set_moved_to_today_is_on_todays_list_under_its_own_key(planned):
    block = next(b for b in _day(_plan(planned), SATURDAY)['blocks'] if b['kind'] in ('practice', 'challenge', 'mock'))
    body = _move(planned, block['id'], TODAY, 99)
    last = body['today'][-1]
    assert last['label'] == block['label'] and last['key'].endswith('@' + SATURDAY)
    keys = [i['key'] for i in body['today']]
    assert len(set(keys)) == len(keys)


def test_a_rest_day_takes_a_set_and_a_day_left_empty_rests(planned):
    ids = _ids(_plan(planned), TODAY)
    body = None
    for n, i in enumerate(ids):
        body = _move(planned, i, FRIDAY, n)
    assert _ids(body, FRIDAY) == ids and not _day(body, FRIDAY)['rest']
    assert _day(body, TODAY)['rest'] and _day(body, TODAY)['minutes'] == 0 and body['today'] == []
    # The record of kept days reads them the same way.
    moved = {'days': {TODAY: [], FRIDAY: ids}, 'off': []}
    plan = {'layouts': {'2026-11-09': moved}}
    rows = consistency._window(plan, [], {}, DAY, DAY + timedelta(days=1), (0, 1, 3, 5, 6))[0]
    assert [r['status'] for r in rows] == ['rest', 'missed']
    # Back to the plan, for both days.
    body = _edit(planned, TODAY, 'reset')
    assert _ids(body, TODAY) == ids and _day(body, FRIDAY)['rest']
    assert _day(body, TODAY)['edit'] is None and _day(body, FRIDAY)['edit'] is None


def test_a_mock_moved_keeps_its_paper_and_the_week_its_count(planned):
    start = _plan(planned)
    week = next(w for w in start['weeks'] if w['mock'] and not w['current'])
    day = next(d for d in week['days'] if any(b['kind'] == 'mock' for b in d['blocks']))
    mock = next(b for b in day['blocks'] if b['kind'] == 'mock')
    to = next(d for d in week['days'] if d['rest'])
    body = _move(planned, mock['id'], to['date'])
    moved = next(b for b in _day(body, to['date'])['blocks'] if b['kind'] == 'mock')
    assert moved['name'] == mock['name']
    assert next(w for w in body['weeks'] if w['start'] == week['start'])['mocks'] == week['mocks']
    # Its new day made a rest day: the mock goes to another day.
    body = _edit(planned, to['date'], 'rest')
    days = next(w for w in body['weeks'] if w['start'] == week['start'])['days']
    assert _day(body, to['date'])['rest']
    assert sum(1 for d in days for b in d['blocks'] if b['kind'] == 'mock') == week['mocks']


def test_one_set_fewer_takes_off_what_the_day_shows(planned):
    here, there = _ids(_plan(planned), TODAY), _ids(_plan(planned), SATURDAY)
    _move(planned, here[-1], SATURDAY, 99)
    body = _edit(planned, SATURDAY, 'less')
    assert here[-1] not in _ids(body, SATURDAY) and _ids(body, SATURDAY) == there
    assert _ids(body, TODAY) == here[:-1]
    # One more on the day it came from puts it back.
    assert here[-1] in _ids(_edit(planned, TODAY, 'more'), TODAY)


def test_one_more_set_and_a_rest_in_a_week_already_moved_about(planned):
    here = _ids(_plan(planned), TODAY)
    _move(planned, here[0], FRIDAY)
    body = _edit(planned, FRIDAY, 'more')
    assert _ids(body, FRIDAY)[0] == here[0] and len(_ids(body, FRIDAY)) == 2
    body = _edit(planned, FRIDAY, 'rest')
    assert _day(body, FRIDAY)['rest']
    assert _ids(body, TODAY) == here[1:]
    assert len(_ids(_edit(planned, TODAY, 'fill'), TODAY)) > len(here)


def test_moves_that_cannot_be_made_are_refused(planned):
    block = _ids(_plan(planned), TODAY)[0]

    def refused(**body):
        reply = planned.post('/api/amc/plan/day/move', json=body).json()
        assert not reply['success']
        return reply['message']
    assert 'gone by' in refused(block=block, date=(DAY - timedelta(days=1)).isoformat())
    assert 'week' in refused(block=block, date=(DAY + timedelta(days=7)).isoformat())
    assert refused(block='nothing', date=TODAY) and refused(block=block, date='2030-01-01')
    gone = _ids(_plan(planned), (DAY - timedelta(days=2)).isoformat())
    if gone:
        assert 'gone by' in refused(block=gone[0], date=TODAY)


def test_a_new_plan_starts_with_nothing_moved(planned):
    here = _ids(_plan(planned), TODAY)
    _move(planned, here[0], FRIDAY)
    planned.delete('/api/amc/plan')
    body = planned.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': (DAY + timedelta(days=60)).isoformat(),
                                              'goal_score': 100, 'hours': 5}).json()
    assert _day(body, FRIDAY)['rest'] and _ids(body, TODAY) == here


def _swap(client, one, other):
    return client.post('/api/amc/plan/day/swap', json={'date': one, 'to': other}).json()


def test_a_rest_day_dragged_onto_a_study_day_trades_places_and_stays(planned):
    start = _plan(planned)
    saturday = _ids(start, SATURDAY)
    assert _day(start, FRIDAY)['rest'] and saturday
    body = _swap(planned, FRIDAY, SATURDAY)
    assert body['success']
    for seen in (body, _plan(planned)):
        assert _day(seen, SATURDAY)['rest'] and _day(seen, SATURDAY)['minutes'] == 0
        assert _ids(seen, FRIDAY) == saturday and not _day(seen, FRIDAY)['rest']
        assert _ids(seen, TODAY) == _ids(start, TODAY)
    # Dragged back, the week is as it was.
    body = _swap(planned, FRIDAY, SATURDAY)
    assert _day(body, FRIDAY)['rest'] and _ids(body, SATURDAY) == saturday


def test_today_traded_for_a_rest_day_empties_todays_list(planned):
    assert _swap(planned, TODAY, FRIDAY)['today'] == []


def test_a_day_changed_by_hand_takes_its_change_with_it(planned):
    _edit(planned, SATURDAY, 'fill')
    full = _day(_plan(planned), SATURDAY)
    body = _swap(planned, SATURDAY, FRIDAY)
    assert _day(body, FRIDAY)['minutes'] == full['minutes']
    assert _day(body, SATURDAY)['rest'] and _day(body, SATURDAY)['edit']['kind'] == ''
    # A day rested by hand, then traded, is studied again.
    _edit(planned, SUNDAY, 'rest')
    body = _swap(planned, SUNDAY, FRIDAY)
    assert _day(body, FRIDAY)['rest'] and not _day(body, SUNDAY)['rest']


def test_days_that_cannot_trade_are_refused(planned):
    gone = (DAY - timedelta(days=1)).isoformat()
    assert 'gone by' in _swap(planned, gone, TODAY)['message'] and 'gone by' in _swap(planned, TODAY, gone)['message']
    for other in (TODAY, (DAY + timedelta(days=7)).isoformat(), 'never'):
        assert not _swap(planned, TODAY, other)['success']
    assert not _swap(planned, '2030-01-01', TODAY)['success']
