"""The rating out of 12: 80% contest results, 20% sets.

`smart.current_rating` is the one number the dashboard, every set, the set
reports, Insights and the study plan show. Contest results are the recent
timed sittings and logged scores, each read as the rating whose expected score
on a typical paper is that score (`level_for_score`, the projected score's own
model run backwards); the sets' part is the level fitted from every answer
given outside a sitting.
"""
from datetime import date, timedelta

import pytest

from backend.amc import engine, smart
from backend.amc.bank import BY_ID

TODAY = date(2026, 11, 20)
AMC10 = [pid for pid, p in BY_ID.items() if p['level'] == 'AMC 10']


def _answers(n, right_every, source='practice', days_ago=3):
    at = (TODAY - timedelta(days=days_ago)).isoformat() + 'T10:00:00'
    return [{'problem_id': pid, 'answer': 'A', 'correct': int(i % right_every == 0), 'seconds': 120,
             'source': source, 'at': at} for i, pid in enumerate(AMC10[:n])]


def _sitting(score, days_ago=5, kind='mock', contest='mock-10-1'):
    return {'id': 'm{}{}'.format(score, days_ago), 'contest_id': contest, 'kind': kind, 'score': score,
            'correct': None, 'blank': None, 'at': (TODAY - timedelta(days=days_ago)).isoformat() + 'T09:00:00'}


def test_contest_results_carry_80_percent_and_sets_20():
    hist = engine.history(_answers(30, 2))
    mocks = [_sitting(90)]
    r = smart.current_rating(hist, mocks, TODAY)
    sets = smart.fit([p[:3] for p in smart.ability_points(hist, TODAY)])[0]
    contests = smart.level_for_score('AMC 10', 90)
    assert r['sets'] == sets and r['contests'] == contests and r['contest_share'] == 0.8
    assert r['theta'] == pytest.approx(0.8 * contests + 0.2 * sets, abs=0.01)


def test_without_contest_results_the_sets_are_the_whole_rating():
    hist = engine.history(_answers(30, 2))
    r = smart.current_rating(hist, [], TODAY)
    assert r['contests'] is None and r['contest_share'] == 0.0
    assert r['theta'] == smart.fit([p[:3] for p in smart.ability_points(hist, TODAY)])[0]


def test_without_sets_the_contests_are_the_whole_rating():
    r = smart.current_rating({}, [_sitting(105)], TODAY)
    assert r['sets'] is None and r['contest_share'] == 1.0
    assert r['theta'] == smart.level_for_score('AMC 10', 105)


def test_a_sittings_answers_count_on_the_contest_side_only():
    practice = _answers(20, 2)
    sat = _answers(25, 1, source='mock')[20:]           # five more problems, all right, in a sitting
    with_mock = smart.current_rating(engine.history(practice + sat), [], TODAY)
    without = smart.current_rating(engine.history(practice), [], TODAY)
    assert with_mock['sets'] == without['sets']


def test_a_logged_score_is_a_contest_result_and_newer_ones_weigh_more():
    hist = engine.history(_answers(30, 2))
    logged = smart.current_rating(hist, [_sitting(96, kind='logged', contest='2024-amc-10a')], TODAY)
    assert logged['contests'] is not None and logged['sittings'] == 1
    newer_high = smart.current_rating(hist, [_sitting(120, days_ago=2), _sitting(80, days_ago=30)], TODAY)
    newer_low = smart.current_rating(hist, [_sitting(80, days_ago=2), _sitting(120, days_ago=30)], TODAY)
    assert newer_high['contests'] > newer_low['contests']


def test_a_sitting_older_than_six_months_no_longer_counts():
    hist = engine.history(_answers(30, 2))
    r = smart.current_rating(hist, [_sitting(130, days_ago=200)], TODAY)
    assert r['contests'] is None and r['contest_share'] == 0.0


@pytest.mark.parametrize('level,score', [('AMC 10', 60), ('AMC 10', 96), ('AMC 12', 110), ('AIME', 7)])
def test_a_score_reads_back_as_the_rating_that_scores_it(level, score):
    theta = smart.level_for_score(level, score)
    assert smart._expected(theta, level) == pytest.approx(score, abs=0.1)


def test_a_score_under_all_blank_stays_on_the_scale():
    # 37.5 is every AMC answer left blank; less says only "below problem 1".
    assert smart.level_for_score('AMC 10', 20) == smart.level_for_score('AMC 10', 37.5)
    assert 0 < smart.level_for_score('AMC 10', 20) < 2
    assert smart.level_for_score('AIME', 0) > 0


def test_the_dashboard_shows_the_rating_out_of_12(client):
    for pid in AMC10[:6]:
        client.post('/api/amc/problems/{}/attempt'.format(pid), json={'answer': BY_ID[pid]['answer']})
    shown = client.get('/api/amc/dashboard').json()['rating']
    assert shown['out_of'] == 12 and 0 <= shown['value'] <= 12
    assert shown['contest_share'] == 0.0 and shown['sets'] is not None
