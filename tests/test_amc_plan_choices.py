"""What the student chooses when making a plan: which weekdays are study days
and which break days, how many topics a week, and whether a week's sets are
focused (one topic each) or mixed (the week's topics shuffled together;
backend/amc/practice.py build_mixed)."""
from datetime import date, timedelta

import pytest

from backend.amc import engine, practice
from backend.amc import problems as pb

DAY = date(2026, 11, 12)


@pytest.fixture
def today(monkeypatch):
    monkeypatch.setattr('backend.api.amc._today', lambda: DAY)
    return DAY


def _make(client, **details):
    reply = client.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': (DAY + timedelta(days=200)).isoformat(),
                                              'goal_score': 100, 'hours': 5, 'details': details}).json()
    assert reply['success'], reply
    return reply


def _now(reply):
    return next(w for w in reply['weeks'] if w['current'])


def test_the_choices_are_kept_and_kept_in_bounds(client, today):
    plan = _make(client, topics_per_week=9, drill_style='mixed', study_days=[0, 2, 4])['plan']
    assert plan['details']['topics_per_week'] == 4 and plan['details']['drill_style'] == 'mixed'
    assert plan['details']['study_days'] == [0, 2, 4] and plan['details']['days_per_week'] == 3
    plan = _make(client, topics_per_week='x', drill_style='shuffled')['plan']
    assert 'topics_per_week' not in plan['details'] and 'drill_style' not in plan['details']
    assert engine.topics_per_week({}) == 2 and engine.topics_per_week({'topics_per_week': 0}) == 2
    assert engine.drill_style({}) == 'focused' and engine.drill_style({'drill_style': 'nope'}) == 'focused'


@pytest.mark.parametrize('n', [1, 2, 3, 4])
def test_each_week_takes_as_many_topics_as_asked(client, today, n):
    reply = _make(client, topics_per_week=n)
    weeks = [w for w in reply['weeks'] if w['phase'] != 'Taper' and w['focus']]
    assert weeks and all(len(w['focus']) == n for w in weeks), [len(w['focus']) for w in weeks]


def test_the_weekdays_chosen_are_the_study_days_and_the_rest_break_days(client, today):
    days = _now(_make(client, study_days=[1, 3, 5]))['days']
    assert [not d['rest'] for d in days] == [False, True, False, True, False, True, False]
    assert all(d['blocks'] == [] for d in days if d['rest'])


def test_focused_drills_are_one_topic_a_set(client, today):
    week = _now(_make(client, topics_per_week=3, study_days=[0, 1, 2, 3, 4, 5]))
    sets = [b for d in week['days'] for b in d['blocks'] if b['kind'] == 'practice']
    focus = {f['id'] for f in week['focus']}
    assert sets and all(b['topic'] in focus and 'topics' not in b for b in sets)
    # The week's topics take turns down the days.
    assert {b['topic'] for b in sets} == focus


def test_mixed_drills_are_one_set_from_all_the_weeks_topics(client, today):
    week = _now(_make(client, topics_per_week=3, drill_style='mixed', study_days=[0, 1, 2, 3, 4, 5]))
    assert week['drills'] == 'mixed'
    ids = [f['id'] for f in week['focus']]
    for d in week['days']:
        sets = [b for b in d['blocks'] if b['kind'] == 'practice']
        if d['rest'] or any(b['kind'] in ('mock', 'challenge') for b in d['blocks']):
            continue
        # One set a day, from every topic of the week, its names hidden.
        assert len(sets) == 1, d
        mixed = sets[0]
        assert mixed['topics'] == ids and mixed['topic'] == practice.mix_id(ids)
        assert mixed['to'].startswith('/practice/' + practice.mix_id(ids) + '?')
        assert mixed['label'].startswith('Mixed drill') and 'shuffled' in mixed['detail']
        assert len(ids) <= mixed['count'] <= engine.MIXED_MAX


def test_one_topic_a_week_has_nothing_to_mix(client, today):
    week = _now(_make(client, topics_per_week=1, drill_style='mixed'))
    sets = [b for d in week['days'] for b in d['blocks'] if b['kind'] == 'practice']
    assert sets and all('topics' not in b for b in sets)


def test_a_mixed_set_shares_its_problems_among_its_topics():
    ids = ['probability', 'circles', 'modular-arithmetic']
    out = practice.for_user_mixed(ids, 'practice', [], {}, {}, 'AMC 10', 100, 'u', DAY, 9)
    assert out['title'] == 'Mixed drill' and out['hide_topic'] and out['topic']['id'] == practice.mix_id(ids)
    assert [t['id'] for t in out['mixed']['topics']] == ids
    probs = [pb.get(pid) for pid in out['problems']]
    assert len(probs) == 9 and len(set(out['problems'])) == 9
    for tid in ids:
        assert sum(1 for p in probs if p['topic'] == tid or tid in p['also']) >= 3, tid
    # Easiest first, and the same set all day.
    assert [p['rating'] for p in probs] == sorted(p['rating'] for p in probs)
    again = practice.for_user_mixed(ids, 'practice', [], {}, {}, 'AMC 10', 100, 'u', DAY, 9)
    assert again['problems'] == out['problems']
    timed = practice.for_user_mixed(ids, 'timed', [], {}, {}, 'AMC 10', 100, 'u', DAY, 6)
    assert timed['seconds'] and timed['total_seconds'] == timed['seconds'] * len(timed['problems'])


def test_a_mix_id_names_two_to_four_real_topics():
    assert practice.mix_topics('mix~probability~circles') == ['probability', 'circles']
    assert practice.mix_topics('mix~probability~probability') is None
    assert practice.mix_topics('mix~probability~nope') is None
    assert practice.mix_topics('mix~a~b~c~d~e') is None
    assert practice.mix_topics('probability') is None


def test_the_mixed_set_endpoint_and_its_record(client, today):
    body = client.get('/api/amc/topics/mix~probability~circles/set?mode=practice&n=8').json()
    assert body['success'] and body['title'] == 'Mixed drill' and body['hide_topic'] and body['modes'] == []
    assert {t['id'] for t in body['mixed']['topics']} == {'probability', 'circles'}
    assert len(body['problems']) == 8
    assert not client.get('/api/amc/topics/mix~probability~nope/set').json()['success']
    started = client.post('/api/amc/sets', json={'kind': 'practice', 'topic': body['topic']['id'], 'mode': 'practice',
                                                 'title': 'Mixed drill', 'problems': [p['id'] for p in body['problems']]}).json()
    assert started['success'], started
    listed = client.get('/api/amc/sets').json()
    run = next(r for r in listed['sets'] if r['id'] == started['id'])
    assert run['topic_name'] == 'Probability + Circles' and run['title'] == 'Mixed drill'


def test_todays_mixed_set_counts_a_problem_from_any_of_its_topics():
    settings = {'target': 'AMC 10', 'exam_date': (DAY + timedelta(days=200)).isoformat(), 'goal_score': 100,
                'hours': 5, 'created_at': DAY.isoformat(),
                'details': {'topics_per_week': 2, 'drill_style': 'mixed', 'study_days': list(range(7))}}
    weeks = engine.plan_weeks(settings, engine.topic_stats({}, {}), [], DAY)
    week = next(w for w in weeks if w['current'])
    first, second = (f['id'] for f in week['focus'])
    one = next(p['id'] for p in pb.all_problems() if p['topic'] == first and p['level'] == 'AMC 10')
    two = next(p['id'] for p in pb.all_problems() if p['topic'] == second and p['level'] == 'AMC 10')
    items = lambda done: engine.today_items(settings, weeks, 0, DAY, {}, done)
    item = next(i for i in items(set()) if i['key'].startswith('practice'))
    assert item['progress'] == 0 and item['label'].startswith('Mixed drill')
    after = next(i for i in items({one, two}) if i['key'] == item['key'])
    assert after['progress'] == 2


def test_a_day_switches_between_study_and_break(client, today):
    _make(client, study_days=[0, 2, 4])
    friday = (DAY + timedelta(days=1)).isoformat()            # a study day
    saturday = (DAY + timedelta(days=2)).isoformat()          # a break day
    body = client.post('/api/amc/plan/day/edit', json={'date': friday, 'action': 'rest'}).json()
    day = lambda b, iso: next(d for w in b['weeks'] if w.get('days') for d in w['days'] if d['date'] == iso)
    assert body['success'] and day(body, friday)['rest'] and day(body, friday)['blocks'] == []
    body = client.post('/api/amc/plan/day/edit', json={'date': saturday, 'action': 'study'}).json()
    assert body['success'] and not day(body, saturday)['rest'] and day(body, saturday)['blocks']
