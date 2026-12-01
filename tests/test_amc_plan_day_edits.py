"""Changing a day of the study plan: any day from today on can be made a rest
day or a study day, filled up, given one set more or one fewer, made a mock
day, or put back to what the plan dealt (amc_plan_day_edits, applied by
backend/amc/engine.py week_days). A day gone by cannot be changed."""
from datetime import date, timedelta

import pytest

# A Thursday. A five-hour plan studies Mon, Tue, Thu, Sat and Sun; Wednesday
# and Friday are its rest days.
DAY = date(2026, 11, 12)
FRIDAY = (DAY + timedelta(days=1)).isoformat()
SATURDAY = (DAY + timedelta(days=2)).isoformat()


@pytest.fixture
def planned(client, monkeypatch):
    monkeypatch.setattr('backend.api.amc._today', lambda: DAY)
    reply = client.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': (DAY + timedelta(days=60)).isoformat(),
                                              'goal_score': 100, 'hours': 5}).json()
    assert reply['success'], reply
    return client


def _day(body, iso):
    return next(d for w in body['weeks'] for d in w.get('days') or [] if d['date'] == iso)


def _edit(client, iso, action):
    body = client.post('/api/amc/plan/day/edit', json={'date': iso, 'action': action}).json()
    assert body['success'], body
    return body


def test_a_rest_day_becomes_a_study_day_and_goes_back(planned):
    body = planned.get('/api/amc/plan').json()
    friday = _day(body, FRIDAY)
    assert friday['rest'] and friday['planned_rest'] and friday['edit'] is None
    friday = _day(_edit(planned, FRIDAY, 'more'), FRIDAY)
    assert not friday['rest'] and friday['blocks'] and friday['edit']['kind'] == 'study'
    friday = _day(_edit(planned, FRIDAY, 'reset'), FRIDAY)
    assert friday['rest'] and friday['edit'] is None


def test_a_day_filled_up_holds_about_twice_the_time(planned):
    body = planned.get('/api/amc/plan').json()
    usual = _day(body, DAY.isoformat())
    full = _day(_edit(planned, DAY.isoformat(), 'fill'), DAY.isoformat())
    assert full['edit']['kind'] == 'fill'
    assert full['minutes'] >= 1.6 * usual['minutes'] and len(full['blocks']) > len(usual['blocks'])


def test_one_set_more_one_fewer_and_a_day_down_to_nothing_rests(planned):
    usual = _day(planned.get('/api/amc/plan').json(), DAY.isoformat())
    more = _day(_edit(planned, DAY.isoformat(), 'more'), DAY.isoformat())
    assert len(more['blocks']) == len(usual['blocks']) + 1 and more['blocks'][-1]['added']
    assert more['minutes'] > usual['minutes']
    back = _day(_edit(planned, DAY.isoformat(), 'less'), DAY.isoformat())
    assert len(back['blocks']) == len(usual['blocks']) and back['edit'] is None
    body = None
    for _ in range(len(usual['blocks'])):
        body = _edit(planned, DAY.isoformat(), 'less')
    assert _day(body, DAY.isoformat())['rest']
    # Nothing more to take off a rest day.
    assert not planned.post('/api/amc/plan/day/edit', json={'date': DAY.isoformat(), 'action': 'less'}).json()['success']
    # Today's list follows the day as changed.
    assert body['today'] == [] or all(i['key'] == 'review' for i in body['today'])


def test_a_study_day_rests_and_a_rest_day_takes_a_mock(planned):
    saturday = _day(_edit(planned, SATURDAY, 'rest'), SATURDAY)
    assert saturday['rest'] and saturday['edit']['kind'] == 'rest'
    body = _edit(planned, FRIDAY, 'mock')
    friday = _day(body, FRIDAY)
    assert [b['kind'] for b in friday['blocks']][0] == 'mock'
    week = next(w for w in body['weeks'] if w['current'])
    assert week['mock'] and week['mocks'] == sum(1 for d in week['days'] for b in d['blocks'] if b['kind'] == 'mock')


def test_a_day_gone_by_and_an_unknown_change_are_refused(planned):
    gone = planned.post('/api/amc/plan/day/edit',
                        json={'date': (DAY - timedelta(days=1)).isoformat(), 'action': 'rest'}).json()
    assert not gone['success'] and 'gone by' in gone['message']
    odd = planned.post('/api/amc/plan/day/edit', json={'date': FRIDAY, 'action': 'nap'}).json()
    assert not odd['success']
    far = planned.post('/api/amc/plan/day/edit',
                       json={'date': (DAY + timedelta(days=400)).isoformat(), 'action': 'rest'}).json()
    assert not far['success']
