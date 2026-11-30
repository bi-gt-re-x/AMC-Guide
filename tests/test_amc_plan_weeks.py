"""The study plan's weeks move on, differ from one another, and bring the mocks
closer together as the contest comes.

Each week's focus is kept as it stands while the week is on (amc_plan_weeks),
and the schedule carries on from the weeks gone by as they ended, so next week
picks up where this one left off instead of dealing the coach's order again
from the top. No two weeks
are the same pair of topics, a week's two lean to two subjects, and each week
brings back one topic from an earlier week for a spaced set. Mocks come every
other week from the start, weekly in Contest mode, and two a week just before
the taper (backend/amc/planning.py `mocks_in_week`).
"""
from datetime import date, timedelta

import pytest

from backend.amc import engine, planning, store

# A Thursday. The plan is made on it, so it is the plan's first week.
DAY = date(2026, 11, 12)
MONDAY = DAY - timedelta(days=DAY.weekday())
ORDER = ['casework', 'circles', 'probability', 'area', 'divisibility', 'quadratics', 'exponents', 'linear-equations']


@pytest.fixture
def today(monkeypatch):
    state = {'day': DAY}
    monkeypatch.setattr('backend.api.amc._today', lambda: state['day'])
    return state


@pytest.fixture
def coached(client, today):
    """A plan on the account, with a coach's order of topics, as the coach endpoint leaves it."""
    reply = client.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': '2027-11-05',
                                              'goal_score': 100, 'hours': 6}).json()
    assert reply['success'], reply
    # Made on DAY: created_at is the real clock's, which the faked day is behind.
    store.write([('UPDATE amc_plans SET created_at = ? WHERE user_id = ?', (DAY.isoformat() + 'T09:00:00', 'tester'))])
    store.save_coach('tester', {'focus_order': ORDER}, 'test')
    return client


def _ids(week):
    return [f['id'] for f in week['focus']]


def _now(body):
    return next(w for w in body['weeks'] if w['current'])


def test_the_focus_moves_on_a_week_at_a_time(coached, today):
    first = coached.get('/api/amc/plan').json()
    assert _ids(_now(first)) == ['casework', 'circles']
    assert store.kept_weeks('tester') == {MONDAY.isoformat(): [{'id': f['id'], 'mode': f['mode']}
                                                               for f in _now(first)['focus']]}
    # A week on, the next two in the order, not the same two again.
    today['day'] = DAY + timedelta(days=7)
    second = coached.get('/api/amc/plan').json()
    assert _now(second)['number'] == 2 and _ids(_now(second)) == ['probability', 'area']
    # The week gone by still says what it was.
    assert _ids(second['weeks'][0]) == ['casework', 'circles'] and second['weeks'][0]['past']
    # A week not opened at all is skipped over in the dates, not in the topics:
    # the plan carries on from the last week that came round.
    today['day'] = DAY + timedelta(days=21)
    fourth = coached.get('/api/amc/plan').json()
    assert _now(fourth)['number'] == 4 and _ids(_now(fourth)) == ['divisibility', 'quadratics']
    assert not fourth['weeks'][2]['focus'] and fourth['weeks'][2]['note'] == 'Gone by.'
    # The plan's payload does not carry the bookkeeping.
    assert 'kept' not in fourth['plan'] and 'user' not in fourth['plan']


def test_this_week_follows_the_latest_and_the_next_carries_on_from_how_it_ended(coached, today):
    coached.get('/api/amc/plan')
    # A new order midweek is this week's focus at once...
    store.save_coach('tester', {'focus_order': ['quadratics', 'exponents'] + ORDER}, 'test')
    today['day'] = DAY + timedelta(days=2)
    assert _ids(_now(coached.get('/api/amc/plan').json())) == ['quadratics', 'exponents']
    # ...and what the week ended on is what it was, and what next week follows.
    today['day'] = DAY + timedelta(days=7)
    body = coached.get('/api/amc/plan').json()
    assert _ids(body['weeks'][0]) == ['quadratics', 'exponents']
    assert _ids(_now(body)) == ['casework', 'circles']


def test_saving_the_settings_keeps_this_week_again_and_the_weeks_gone_as_they_were(coached, today):
    coached.get('/api/amc/plan')
    today['day'] = DAY + timedelta(days=7)
    coached.get('/api/amc/plan')
    store.save_coach('tester', {'focus_order': ORDER[:2] + ['exponents', 'linear-equations']}, 'test')
    body = coached.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': '2027-11-05',
                                              'goal_score': 100, 'hours': 8}).json()
    assert _ids(body['weeks'][0]) == ['casework', 'circles']
    assert _ids(_now(body)) == ['exponents', 'linear-equations']


def test_a_new_contest_or_no_plan_starts_the_weeks_over(coached, today):
    coached.get('/api/amc/plan')
    today['day'] = DAY + timedelta(days=7)
    coached.get('/api/amc/plan')
    assert len(store.kept_weeks('tester')) == 2
    coached.put('/api/amc/plan', json={'target': 'AMC 12', 'exam_date': '2027-11-05', 'goal_score': 90, 'hours': 6})
    assert list(store.kept_weeks('tester')) == [(MONDAY + timedelta(days=7)).isoformat()]
    coached.delete('/api/amc/plan')
    assert store.kept_weeks('tester') == {}


def _rows(n_per_subject=4):
    subjects = ('algebra', 'counting', 'geometry', 'number-theory')
    return [{'id': '{}-{}'.format(s, k), 'name': '{}-{}'.format(s, k), 'category': s,
             'priority': round(3.0 - 0.4 * k - 0.1 * j, 2)}
            for j, s in enumerate(subjects) for k in range(n_per_subject)]


def test_no_two_weeks_are_the_same_pair_and_a_week_spans_two_subjects():
    weeks = planning.schedule(_rows(), 40)
    pairs = [frozenset(r['id'] for r in w) for w in weeks]
    assert len(set(pairs)) == len(pairs)
    for w, prev in zip(weeks[1:], weeks):
        assert not {r['id'] for r in w} & {r['id'] for r in prev}        # not two weeks running
    assert sum(1 for w in weeks if w[0]['category'] != w[1]['category']) >= 0.9 * len(weeks)


def test_the_schedule_carries_on_from_the_weeks_already_laid():
    rows = _rows()
    order = [r['id'] for r in rows[:6]]
    fresh = planning.schedule(rows, 3, coached=order)
    carried = planning.schedule(rows, 2, coached=order, before=[[r['id'] for r in fresh[0]]])
    assert [[r['id'] for r in w] for w in carried] == [[r['id'] for r in w] for w in fresh[1:]]


def _settings(**extra):
    return {'target': 'AMC 10', 'goal_score': 100, 'hours': 6, 'details': {}, 'coach': None, **extra}


def test_mocks_come_closer_together_as_the_contest_does():
    tstats = engine.topic_stats({}, {})
    made = date(2026, 11, 16)                                             # a Monday
    weeks = engine.plan_weeks(_settings(exam_date=(made + timedelta(weeks=30, days=3)).isoformat(),
                                        created_at=made.isoformat()), tstats, [], made)
    mocks = [w['mocks'] for w in weeks]
    assert weeks[-1]['phase'] == 'Taper' and mocks[-1] == 0
    assert mocks[-4:-1] == [2, 2, 2]                                      # two a week just before the taper
    assert all(m >= 1 for m, w in zip(mocks, weeks) if w['phase'] == 'Contest mode')
    assert all(m >= 1 for m in mocks[-1 - planning.WEEKLY_MOCKS:-1])
    early = [w for w in weeks[:-1 - planning.WEEKLY_MOCKS] if w['phase'] != 'Contest mode']
    assert early and [w['mocks'] for w in early] == [1 - w['number'] % 2 for w in early]   # weeks 2, 4, 6...
    # Three days a week has no room for two papers in one.
    light = engine.plan_weeks(_settings(exam_date=weeks[-1]['end'], created_at=made.isoformat(),
                                        details={'days_per_week': 3}), tstats, [], made)
    assert max(w['mocks'] for w in light) == 1


def test_two_mocks_a_week_each_have_a_day_and_are_done_in_turn():
    tstats = engine.topic_stats({}, {})
    made = date(2026, 11, 16)
    settings = _settings(exam_date=(made + timedelta(weeks=3, days=3)).isoformat(), created_at=made.isoformat())
    weeks = engine.plan_weeks(settings, tstats, [], made)
    week = weeks[0]
    assert week['mocks'] == 2
    days = [d for d in week['days'] if any(b['kind'] == 'mock' for b in d['blocks'])]
    assert [d['weekday'] for d in days] == ['Thu', 'Sun']
    papers = [b for d in days for b in d['blocks'] if b['kind'] == 'mock']
    assert [b['label'].split(':')[0] for b in papers] == ['Timed mock 1 of 2', 'Timed mock 2 of 2']
    assert papers[0]['contest'] != papers[1]['contest']                 # two different papers
    # One sat on the Thursday: the first is done, the second still to come.
    sat = [{'at': days[0]['date'] + 'T18:00:00'}]
    weeks = engine.plan_weeks(settings, tstats, sat, made)
    week = weeks[0]
    assert week['mocks_done'] == 1 and not week['mock_done']
    blocks = [b for d in week['days'] for b in d['blocks'] if b['kind'] == 'mock']
    assert [b['done'] for b in blocks] == [True, False]
    sunday = date.fromisoformat(days[1]['date'])
    item = next(i for i in engine.today_items(settings, weeks, 0, sunday, {}, set()) if i['key'] == 'mock')
    assert not item['done'] and item['label'].startswith('Timed mock 2 of 2: ')
    # None sat by the Saturday: the first is still on, once its day has gone.
    saturday = sunday - timedelta(days=1)
    unsat = engine.plan_weeks(settings, tstats, [], made)
    items = engine.today_items(settings, unsat, 0, saturday, {}, set())
    assert any(i['key'] == 'mock' and 'Still to sit' in i['detail'] for i in items)
    # Both sat: the week's mocks are done.
    both = engine.plan_weeks(settings, tstats, sat + [{'at': days[1]['date'] + 'T10:00:00'}], made)
    assert both[0]['mock_done'] and both[0]['mocks_done'] == 2


def test_each_week_brings_back_a_topic_from_an_earlier_week():
    tstats = engine.topic_stats({}, {})
    made = date(2026, 11, 16)
    weeks = engine.plan_weeks(_settings(exam_date='2027-06-04', created_at=made.isoformat(), hours=8), tstats, [], made)
    earlier = set()
    revisits = []
    for w in weeks[:-1]:
        if w['revisit']:
            back = w['revisit']['id']
            assert back in earlier and back not in _ids(w)
            sets = [b for d in w['days'] for b in d['blocks'] if b.get('topic') == back]
            assert len(sets) == 1 and sets[0]['mode'] == 'spaced' and sets[0]['label'].startswith('Revisit set: ')
            revisits.append(back)
        earlier |= set(_ids(w))
    assert len(revisits) >= len(weeks) - 4
    assert all(a != b for a, b in zip(revisits, revisits[1:]))
    # On a different day from one week to the next.
    day_of = [next(d['weekday'] for d in w['days'] for b in d['blocks'] if b.get('mode') == 'spaced'
                   and b.get('topic') == w['revisit']['id']) for w in weeks[:-1] if w['revisit']]
    assert len(set(day_of)) > 1
