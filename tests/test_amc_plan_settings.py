"""Every part of the study plan can be set, from the plan's form, Settings or
sign-up: the contest, date, goal, hours, days a week and which weekdays, and
the answers about the student (backend/api/amc.py `_details`)."""
from datetime import date, timedelta

import pytest

from backend.amc import engine

DAY = date(2026, 11, 12)     # a Thursday


@pytest.fixture
def today(monkeypatch):
    monkeypatch.setattr('backend.api.amc._today', lambda: DAY)


def _put(client, **details):
    return client.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': (DAY + timedelta(days=60)).isoformat(),
                                             'goal_score': 100, 'hours': 6, 'details': details}).json()


def _this_week(body):
    return next(w for w in body['weeks'] if w['current'])


def test_chosen_weekdays_are_the_days_studied(client, today):
    body = _put(client, study_days=[0, 2, 4])
    assert body['success'], body
    assert body['plan']['details']['study_days'] == [0, 2, 4]
    assert body['plan']['details']['days_per_week'] == 3
    studied = [date.fromisoformat(d['date']).weekday() for d in _this_week(body)['days'] if not d['rest']]
    assert studied == [0, 2, 4]


def test_bad_weekdays_are_dropped_and_without_them_days_a_week_decides(client, today):
    body = _put(client, study_days=[9, 'x', -1], days_per_week=2)
    assert 'study_days' not in body['plan']['details'] and body['plan']['details']['days_per_week'] == 2
    assert sum(1 for d in _this_week(body)['days'] if not d['rest']) == 2


def test_the_schedule_reads_the_weekdays_before_the_count():
    assert engine.study_schedule({'hours': 6, 'details': {'study_days': [1, 5], 'days_per_week': 5}}) == ((1, 5), 180)
    assert engine.study_schedule({'hours': 6, 'details': {'days_per_week': 3}})[0] == tuple(sorted(engine.STUDY_ORDER[:3]))


def test_every_answer_about_the_student_is_kept(client, today):
    given = {'experience': 'taken', 'grade': '9', 'last_score': 90, 'subjects': {'geometry': 'weak'},
             'subject_notes': {'geometry': 'circles'}, 'strong': ['circles'], 'weak': ['probability'],
             'resources': 'AoPS', 'notes': 'Busy on Fridays'}
    details = _put(client, **given)['plan']['details']
    for key, value in given.items():
        assert details[key] == value, key
    assert 'strong' not in _put(client, strong=['no-such-topic'])['plan']['details']
