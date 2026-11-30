"""The study plan's mocks name their papers, and the next plan after one is
over starts afresh with its blanks filled from the account's record.

Each mock from this week on is a paper to sit here on the clock: the Step
warm-up, then AMC Guide mock sets and official papers in turn, none sat twice,
the newest official papers kept for the last mocks (engine.mock_papers). A new
plan's blank answers about where the student starts are filled from every
answer and score since the account was made (backend/amc/intake.py).
"""
from datetime import date, timedelta

import pytest

from backend.amc import catalog, engine, intake, official, store
from backend.amc.bank import BY_ID

MONDAY = date(2026, 11, 16)


def _settings(**extra):
    return {'target': 'AMC 10', 'goal_score': 100, 'hours': 6, 'details': {}, 'coach': None,
            'created_at': MONDAY.isoformat(), **extra}


def _mocks(weeks):
    return [b for w in weeks for d in w['days'] for b in d['blocks'] if b['kind'] == 'mock']


def test_every_mock_names_a_paper_to_sit_here_and_none_twice():
    weeks = engine.plan_weeks(_settings(exam_date=(MONDAY + timedelta(weeks=30, days=3)).isoformat()),
                              engine.topic_stats({}, {}), [], MONDAY)
    papers = [b['contest'] for b in _mocks(weeks)]
    assert len(papers) == len(set(papers)) > 10
    assert papers[0] == 'step-mock-10'
    ours = [m['id'] for m in catalog.MOCKS if m['level'] == 'AMC 10']
    for b in _mocks(weeks):
        assert b['label'].endswith(b['name']) and b['to'].startswith('/contests/' + b['contest'])
        # One the site can time and grade is sat here; one not brought in yet goes to its page.
        assert b['to'].endswith('/take') == (b['contest'] in ours or not b['official'])
    # A paper sat or logged before is not dealt again.
    again = engine.plan_weeks(_settings(exam_date=(MONDAY + timedelta(weeks=30, days=3)).isoformat(),
                                        sat_papers={'step-mock-10', 'mock-10-1'}),
                              engine.topic_stats({}, {}), [], MONDAY)
    assert not {'step-mock-10', 'mock-10-1'} & {b['contest'] for b in _mocks(again)}


def test_official_papers_alternate_with_ours_and_the_newest_are_kept_for_the_end(monkeypatch):
    ready = {c['id']: c['count'] for c in catalog.PAST if c['level'] == 'AMC 10'}
    monkeypatch.setattr(official, 'imported_contests', lambda: ready)
    queue, newest = engine.mock_papers('AMC 10', set())
    assert queue[0]['contest'] == 'step-mock-10'
    assert [p['official'] for p in queue[1:5]] == [False, True, False, True]
    years = [catalog.PAST_BY_ID[p['contest']]['year'] for p in newest]
    assert len(newest) == engine.NEWEST_KEPT and min(years) >= max(
        catalog.PAST_BY_ID[p['contest']]['year'] for p in queue if p['official'])
    weeks = engine.plan_weeks(_settings(exam_date=(MONDAY + timedelta(weeks=30, days=3)).isoformat()),
                              engine.topic_stats({}, {}), [], MONDAY)
    last = [b['contest'] for b in _mocks(weeks)][-engine.NEWEST_KEPT:]
    assert last == [p['contest'] for p in newest]


def test_a_mock_sat_this_week_is_named_as_the_paper_it_was():
    sat = [{'id': 'm1', 'contest_id': 'mock-10-3', 'at': (MONDAY + timedelta(days=6)).isoformat() + 'T10:00:00'}]
    # Five weeks out: every week has a mock, the first included.
    weeks = engine.plan_weeks(_settings(exam_date=(MONDAY + timedelta(weeks=5, days=3)).isoformat()),
                              engine.topic_stats({}, {}), sat, MONDAY + timedelta(days=6))
    block = next(b for b in _mocks(weeks[:1]))
    assert block['done'] and block['contest'] == 'mock-10-3' and block['to'] == '/mocks/m1'


# ---------------------------------------------------------------------------
# Filling in the blanks
# ---------------------------------------------------------------------------
def _answer(pid, day, right=True):
    return {'problem_id': pid, 'answer': 'A', 'correct': right, 'seconds': 90, 'source': 'practice',
            'at': day.isoformat() + 'T10:00:00'}


def test_blanks_are_filled_from_the_record_and_what_was_given_is_kept():
    today = date(2026, 11, 20)
    scores = [{'id': str(i), 'contest_id': '2023-amc-10a', 'kind': 'logged', 'score': s,
               'at': (today - timedelta(days=400 - i)).isoformat() + 'T09:00:00'} for i, s in enumerate((90, 96, 105, 108))]
    # Three days a week, five weeks running.
    attempts = [_answer(pid, today - timedelta(weeks=w, days=d + 7))
                for w, pid in zip(range(5), sorted(BY_ID)[:5]) for d in (0, 2, 4)]
    out, filled = intake.fill({'grade': '10'}, 'AMC 10', attempts, engine.history(attempts), scores, today)
    assert out['grade'] == '10'
    assert out['last_score'] and 'newest' in filled['last_score']
    assert out['experience'] == 'qualified'                   # a logged 105 on a paper whose floor it beat
    assert out['days_per_week'] == 3 and out['filled'] == filled
    # What the student gives stays theirs.
    mine, filled = intake.fill({'last_score': 72, 'experience': 'first'}, 'AMC 10', attempts,
                               engine.history(attempts), scores, today)
    assert mine['last_score'] == 72 and mine['experience'] == 'first'
    assert 'last_score' not in filled and 'experience' not in filled
    # Nothing to go on: nothing filled.
    blank, filled = intake.fill({}, 'AMC 10', [], {}, [], today)
    assert blank == {} and filled == {}


@pytest.fixture
def today(monkeypatch):
    state = {'day': date(2026, 11, 12)}
    monkeypatch.setattr('backend.api.amc._today', lambda: state['day'])
    return state


def test_the_next_plan_after_one_is_over_starts_afresh_and_fills_its_blanks(client, today, monkeypatch):
    client.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': '2026-12-10', 'goal_score': 100, 'hours': 6,
                                      'details': {'last_score': 80, 'grade': '9'}})
    store.write([('UPDATE amc_plans SET created_at = ? WHERE user_id = ?', ('2026-11-12T09:00:00', 'tester'))])
    store.save_coach('tester', {'focus_order': ['casework']}, 'test')
    assert client.post('/api/amc/contests/2023-amc-10a/log', json={'score': 103.5}).json()['success']
    today['day'] = date(2027, 1, 5)                           # the contest has been
    monkeypatch.setattr('backend.amc.store._now', lambda: '2027-01-05T10:00:00')
    over = client.get('/api/amc/plan').json()
    assert over['plan']['days_left'] < 0
    body = client.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': '2027-11-10', 'goal_score': 110,
                                             'hours': 6, 'details': {'grade': '10'}}).json()
    plan = body['plan']
    assert plan['coach'] is None and plan['checks'] == {}
    assert plan['created_at'][:10] != '2026-11-12'              # its weeks start now
    assert next(w for w in body['weeks'] if w['current'])['number'] == 1
    # Not what was said last year: what the record says now.
    assert plan['details']['last_score'] != 80 and 'last_score' in plan['details']['filled']
    # 103.5 was the 2023 AMC 10A's AIME floor: a qualifier.
    assert plan['details']['experience'] == 'qualified' and plan['details']['grade'] == '10'
    # Edited later with the filled answer left as it was, it still says where it came from.
    edited = client.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': '2027-11-10', 'goal_score': 115,
                                               'hours': 7, 'details': plan['details']}).json()['plan']
    assert 'last_score' in edited['details']['filled']
    changed = client.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': '2027-11-10', 'goal_score': 115,
                                                'hours': 7, 'details': {**plan['details'], 'last_score': 99}}).json()['plan']
    assert 'last_score' not in (changed['details'].get('filled') or {})
