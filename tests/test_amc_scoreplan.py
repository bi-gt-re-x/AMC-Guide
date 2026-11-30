"""The score plan (backend/amc/scoreplan.py): how to sit the paper.

What a goal takes (right answers, and what wrong ones cost), which positions
to bank, work, answer only if sure or leave blank, what the clock moves to
the end, and every timed sitting checked against the plan the student had
that day: the points guessing cost, and the banked problems missed.
"""
import math
from datetime import date

import pytest

from backend.amc import catalog, engine, scoreplan, smart
from backend.amc.bank import BY_ID
from backend.amc.scale import SCALE_BY_NUMBER

DEFAULT_PACE = (math.log(smart.PACE['AMC 10']), 0.21, 0)


@pytest.fixture
def today(monkeypatch):
    monkeypatch.setattr('backend.api.amc._today', lambda: date(2026, 11, 12))


@pytest.fixture
def clock(monkeypatch):
    """Each write a second after the last, so "before the sitting" is exact."""
    tick = {'n': 0}

    def now():
        tick['n'] += 1
        return '2026-11-12T{:02d}:{:02d}:{:02d}'.format(8 + tick['n'] // 3600, tick['n'] // 60 % 60, tick['n'] % 60)
    monkeypatch.setattr('backend.amc.store._now', now)


def _wrong(pid):
    return 'A' if str(BY_ID[pid]['answer']) != 'A' else 'B'


def _practice(client, n=50, right=None):
    """`n` AMC 10 problems from sets 1-2 answered as a student at about 3.5
    on the 1-12 scale would: right up to a 3, wrong above (or all right, or
    all wrong, with `right`)."""
    done = []
    pool = sorted(q['id'] for q in BY_ID.values() if q['id'].startswith(('mock10-1-', 'mock10-2-')))
    for pid in pool[:n]:
        ok = BY_ID[pid]['rating'] <= 3 if right is None else right
        given = str(BY_ID[pid]['answer']) if ok else _wrong(pid)
        assert client.post('/api/amc/problems/{}/attempt'.format(pid),
                           json={'answer': given, 'seconds': 120}).json()['success']
        done.append(pid)
    return done


def _sit(client, contest_id, answers):
    reply = client.post('/api/amc/contests/{}/submit'.format(contest_id), json={'answers': answers, 'seconds': 3600}).json()
    assert reply['success'], reply
    return reply['id']


# ---------------------------------------------------------------------------
# The arithmetic
# ---------------------------------------------------------------------------
def test_a_hundred_on_the_amc_10_is_fourteen_right_and_three_wrong_cost_one_more():
    rows = scoreplan.arithmetic('AMC 10', 100)
    assert rows[0] == {'right': 14, 'wrong': 0, 'blank': 11, 'score': 100.5}
    assert rows[3]['wrong'] == 3 and rows[3]['right'] == 15
    for r in rows:
        assert r['right'] + r['wrong'] + r['blank'] == 25 and r['score'] >= 100
        # The fewest: one right fewer falls short.
        assert 6 * (r['right'] - 1) + 1.5 * (r['blank'] + 1) < 100
    assert scoreplan.arithmetic('AMC 12', 85)[0]['right'] == 11
    assert scoreplan.arithmetic('AIME', 7) == [{'right': 7, 'wrong': 0, 'blank': 8, 'score': 7}]


def test_a_higher_goal_needs_a_higher_level_and_a_perfect_one_is_out_of_reach():
    levels = [scoreplan.needed_level('AMC 10', g) for g in (75, 100, 120, 140)]
    assert levels == sorted(levels) and len(set(levels)) == 4
    # At the level it names, the best play expects the goal.
    assert smart._expected(levels[1], 'AMC 10') >= 100
    assert scoreplan.needed_level('AMC 10', 150) is None


# ---------------------------------------------------------------------------
# Positions
# ---------------------------------------------------------------------------
ORDER = ['bank', 'work', 'sure', 'skip']


@pytest.mark.parametrize('level', ['AMC 10', 'AMC 12', 'AIME'])
@pytest.mark.parametrize('theta', [3.0, 5.5, 8.0])
def test_the_zones_run_down_the_paper_and_answering_stops_where_it_stops_paying(level, theta):
    rows = scoreplan.positions(level, theta, theta, DEFAULT_PACE)
    assert [r['number'] for r in rows] == list(range(1, len(SCALE_BY_NUMBER[level]) + 1))
    zones = [r['zone'] for r in rows if r['zone'] != 'later']
    assert zones == sorted(zones, key=ORDER.index)
    for r in rows:
        if r['zone'] == 'skip':
            assert r['chance'] <= scoreplan.LINE[level]
        else:
            assert r['chance'] > scoreplan.LINE[level]
        if r['zone'] == 'bank':
            assert r['chance'] >= scoreplan.BANK


def test_on_the_amc_a_blank_beats_answering_below_a_quarter():
    # 6 x 0.25 is the 1.5 of a blank: the line is exactly where answering stops paying.
    right, blank = scoreplan.worth('AMC 10')
    assert right * scoreplan.LINE['AMC 10'] == blank


def test_a_slow_student_s_plan_fits_the_clock_by_moving_the_least_paying_to_the_end():
    slow = (math.log(420), 0.3, 20)          # seven minutes a problem at their own level
    rows = scoreplan.positions('AMC 10', 6.0, 6.0, slow)
    later = [r for r in rows if r['zone'] == 'later']
    assert later and all(r['chance'] > scoreplan.LINE['AMC 10'] for r in later)
    assert sum(r['minutes'] for r in rows) <= smart.TIME_LIMIT['AMC 10'] / 60 + 1e-6
    # The banked problems stay; what moves pays least per minute.
    kept = [r for r in rows if r['zone'] in ('work', 'sure')]
    pay = lambda r: (6 * r['chance'] - 1.5) / r['seconds']
    assert not kept or max(pay(r) for r in later) <= min(pay(r) for r in kept) + 1e-9
    fast = scoreplan.positions('AMC 10', 6.0, 6.0, DEFAULT_PACE)
    assert not [r for r in fast if r['zone'] == 'later']


def test_stretches_cover_the_paper_once():
    rows = scoreplan.positions('AMC 10', 5.5, 5.5, DEFAULT_PACE)
    runs = scoreplan.stretches('AMC 10', rows)
    covered = [n for s in runs for n in range(s['from'], s['to'] + 1)]
    assert covered == list(range(1, 26))
    assert runs[0]['zone'] == 'bank' and runs[0]['label'] == 'Bank it'


# ---------------------------------------------------------------------------
# The page
# ---------------------------------------------------------------------------
def test_a_new_account_gets_the_arithmetic_but_not_yet_a_plan(client, today):
    reply = client.get('/api/amc/score-plan').json()
    assert reply['success'] and reply['target'] == 'AMC 10' and reply['default_goal'] == 100
    plan = reply['plan']
    assert plan['ready'] is False and plan['arithmetic'][0]['right'] == 14 and plan['needs']
    assert reply['sittings'] == []


def test_practice_draws_the_positions_but_gives_no_score(client, today, clock):
    _practice(client)
    plan = client.get('/api/amc/score-plan').json()['plan']
    assert plan['ready'] and plan['source'] == 'practice'
    assert len(plan['positions']) == 25 and plan['stretches'][0]['from'] == 1
    # A projected score comes from a sitting, never from practice alone.
    assert 'expected' not in plan and 'chance' not in plan
    assert plan['headline'].startswith('100 takes 14 right')


def test_a_sitting_draws_the_plan_at_the_level_it_showed_and_scores_it(client, today, clock):
    _practice(client)
    paper = catalog.MOCK_BY_ID['mock-10-6']['problems']
    _sit(client, 'mock-10-6', {str(n): str(BY_ID[pid]['answer']) for n, pid in enumerate(paper[:10], start=1)})
    reply = client.get('/api/amc/score-plan').json()
    plan = reply['plan']
    assert plan['source'] == 'sittings' and plan['sittings'] == 1
    assert 0 < plan['expected'] <= 150 and 0 <= plan['chance'] <= 1
    # Answering everything does no better than the plan.
    assert plan['answer_all'] <= plan['expected'] + 1.5
    assert len(reply['sittings']) == 1 and reply['sittings'][0]['review']['score'] == 82.5


def test_another_contest_and_goal_can_be_asked_for(client, today, clock):
    _practice(client)
    reply = client.get('/api/amc/score-plan', params={'level': 'AIME', 'goal': 10}).json()
    assert reply['plan']['level'] == 'AIME' and reply['plan']['goal'] == 10 and len(reply['plan']['positions']) == 15
    assert reply['default_goal'] == engine.DEFAULT_GOALS['AIME']
    # A goal past the paper is held to it.
    assert client.get('/api/amc/score-plan', params={'goal': 400}).json()['plan']['goal'] == 150


# ---------------------------------------------------------------------------
# A sitting against the plan
# ---------------------------------------------------------------------------
def test_a_mock_report_counts_what_guessing_and_slips_cost(client, today, clock):
    _practice(client)
    paper = catalog.MOCK_BY_ID['mock-10-7']['problems']
    answers = {str(n): str(BY_ID[pid]['answer']) for n, pid in enumerate(paper[:17], start=1)}
    answers['2'] = _wrong(paper[1])                       # a slip on an easy one
    for n in (23, 24, 25):                                # guesses at the hard end
        answers[str(n)] = _wrong(paper[n - 1])
    mock_id = _sit(client, 'mock-10-7', answers)
    report = client.get('/api/amc/mocks/' + mock_id).json()
    zones = {r['number']: r['plan_zone'] for r in report['rows']}
    assert zones[1] == 'bank' and zones[2] == 'bank'
    review = report['plan']
    assert [s['number'] for s in review['slips']] == [2] and review['lost_slips'] == 6
    skipped = [n for n in (23, 24, 25) if zones[n] == 'skip']
    assert skipped and review['guesses'] == skipped and review['lost_guessing'] == 1.5 * len(skipped)
    assert review['score'] == report['result']['score']
    assert review['plan_score'] == review['score'] + review['lost_guessing']
    assert review['banked_score'] == review['plan_score'] + 6
    assert '#2' in review['headline']


def test_a_wrong_answer_the_student_called_a_guess_counts_as_one(client, today, clock):
    _practice(client)
    paper = catalog.MOCK_BY_ID['mock-10-7']['problems']
    answers = {str(n): str(BY_ID[pid]['answer']) for n, pid in enumerate(paper[:8], start=1)}
    answers['14'] = _wrong(paper[13])
    mock_id = _sit(client, 'mock-10-7', answers)
    before = client.get('/api/amc/mocks/' + mock_id).json()['plan']
    assert client.post('/api/amc/mocks/{}/reason'.format(mock_id), json={'number': 14, 'reason': 'guess'}).json()['success']
    after = client.get('/api/amc/mocks/' + mock_id).json()['plan']
    # #14 is one to work, so a wrong answer there is a miss, not a guess, until the student says so.
    assert 14 not in before['guesses'] and not any(s['number'] == 14 for s in before['slips'])
    assert 14 in after['guesses'] and after['lost_guessing'] == before['lost_guessing'] + 1.5


def test_a_clean_sitting_says_it_went_to_plan(client, today, clock):
    _practice(client)
    paper = catalog.MOCK_BY_ID['mock-10-6']['problems']
    mock_id = _sit(client, 'mock-10-6', {str(n): str(BY_ID[pid]['answer']) for n, pid in enumerate(paper[:17], start=1)})
    review = client.get('/api/amc/mocks/' + mock_id).json()['plan']
    assert not review['guesses'] and not review['slips'] and 'went to plan' in review['headline']


def test_the_plan_for_a_sitting_is_the_one_the_student_had_that_day(client, today, clock):
    """Answers given after a sitting do not change how it is read."""
    _practice(client)
    paper = catalog.MOCK_BY_ID['mock-10-6']['problems']
    mock_id = _sit(client, 'mock-10-6', {'1': str(BY_ID[paper[0]]['answer'])})
    first = client.get('/api/amc/mocks/' + mock_id).json()['plan']
    _practice(client, 40, right=False)
    assert client.get('/api/amc/mocks/' + mock_id).json()['plan']['theta'] == first['theta']


def test_a_sitting_with_nothing_before_it_has_no_plan_to_be_read_against(client, today, clock):
    paper = catalog.MOCK_BY_ID['mock-10-6']['problems']
    mock_id = _sit(client, 'mock-10-6', {'1': str(BY_ID[paper[0]]['answer'])})
    report = client.get('/api/amc/mocks/' + mock_id).json()
    assert report['success'] and report['plan'] is None and report['rows'][0]['plan_zone'] is None


def test_the_cover_page_carries_the_plan_in_a_line(client, today, clock):
    assert client.get('/api/amc/contests/mock-10-6').json()['score_plan'] is None
    _practice(client)
    cover = client.get('/api/amc/contests/mock-10-6').json()['score_plan']
    assert cover['level'] == 'AMC 10' and cover['stretches'][0]['zone'] == 'bank'
    assert sum(s['to'] - s['from'] + 1 for s in cover['stretches']) == 25


# ---------------------------------------------------------------------------
# By subject and by topic
# ---------------------------------------------------------------------------
def test_each_number_is_shared_by_the_subjects_as_the_mock_sets_share_it():
    for level in ('AMC 10', 'AMC 12', 'AIME'):
        mix = scoreplan.subject_mix(level)
        assert sorted(mix) == list(range(1, len(SCALE_BY_NUMBER[level]) + 1))
        for shares in mix.values():
            assert set(shares) == set(scoreplan.SUBJECTS) and abs(sum(shares.values()) - 1) < 1e-9
            assert min(shares.values()) > 0                     # none is ruled out


def test_a_strong_subject_is_worked_further_up_the_paper_than_a_weak_one():
    levels = {s: {'offset': 0.0, 'answers': 40} for s in scoreplan.SUBJECTS}
    levels['counting']['offset'], levels['geometry']['offset'] = 1.5, -1.5
    cells = scoreplan.subject_plan('AMC 10', 5.5, 5.5, DEFAULT_PACE, levels)
    assert len(cells) == 25 * len(scoreplan.SUBJECTS)
    rows = {s: scoreplan._subject_row('AMC 10', s, levels[s], 5.5, [c for c in cells if c['subject'] == s])
            for s in scoreplan.SUBJECTS}
    assert rows['counting']['work_to'] > rows['algebra']['work_to'] > rows['geometry']['work_to']
    assert [c['number'] for c in rows['geometry']['cells']] == list(range(1, 26))
    # The clock is the whole paper's, as the subjects share it.
    assert sum(c['share'] * c['minutes'] for c in cells) <= smart.TIME_LIMIT['AMC 10'] / 60 + 1e-6


def test_of_equal_pay_the_clock_moves_the_one_furthest_up_the_paper():
    rows = [{'number': n, 'zone': 'work', 'chance': 0.5, 'seconds': 2000, 'share': 1.0, 'offset': 0.0}
            for n in (1, 2, 3)]
    scoreplan._clock('AMC 10', rows)
    assert [r['zone'] for r in rows] == ['work', 'work', 'later']


def _topic_problems(topic, n):
    """`n` AMC 10 problems in `topic`, none from the sets `_practice` answers."""
    found = sorted(p['id'] for p in BY_ID.values() if p['level'] == 'AMC 10' and p['topic'] == topic
                   and not p['id'].startswith(('mock10-1-', 'mock10-2-')))[:n]
    assert len(found) == n, (topic, len(found))
    return found


def test_the_plan_says_how_far_up_the_paper_each_topic_goes(client, today, clock):
    _practice(client)
    for pid in _topic_problems('probability', 9):
        client.post('/api/amc/problems/{}/attempt'.format(pid), json={'answer': str(BY_ID[pid]['answer']), 'seconds': 120})
    for pid in _topic_problems('circles', 9):
        client.post('/api/amc/problems/{}/attempt'.format(pid), json={'answer': _wrong(pid), 'seconds': 120})
    plan = client.get('/api/amc/score-plan').json()['plan']
    topics = {t['id']: t for t in plan['topics']}
    assert topics['probability']['work_to'] > plan['work_to'] > topics['circles']['work_to']
    assert all(t['answers'] >= scoreplan.TOPIC_MIN for t in plan['topics'])
    assert [t['work_to'] for t in plan['topics']] == sorted((t['work_to'] for t in plan['topics']), reverse=True)
    assert 'By topic: work' in plan['headline'] and 'Probability' in plan['headline']
    assert {s['id'] for s in plan['subjects']} == set(scoreplan.SUBJECTS)


# ---------------------------------------------------------------------------
# How sure the score is
# ---------------------------------------------------------------------------
def _sittings(scores):
    return [{'score': s} for s in scores]


def test_papers_differ_from_year_to_year():
    for level, theta in (('AMC 10', 5.5), ('AMC 12', 6.5), ('AIME', 7.5)):
        assert 0.1 < scoreplan.paper_spread(level, theta) < 2.0, level


def test_more_sittings_make_the_level_surer_and_a_steady_student_swings_no_more_than_luck():
    rows = scoreplan.positions('AMC 10', 5.5, 5.5, DEFAULT_PACE)
    one = scoreplan.spread('AMC 10', rows, 5.5, 0.1, _sittings([96]))
    five = scoreplan.spread('AMC 10', rows, 5.5, 0.1, _sittings([96, 96, 96, 96, 96]))
    assert one['level'] > five['level'] > 0.1 and one['form'] == 0 and five['form'] == 0
    assert five['total'] < one['total']
    swinging = scoreplan.spread('AMC 10', rows, 5.5, 0.1, _sittings([60, 125, 58, 130, 62]))
    assert 0 < swinging['form'] <= scoreplan.FORM_MAX and swinging['total'] > five['total']
    # Getting steadily better is not swinging.
    rising = scoreplan.spread('AMC 10', rows, 5.5, 0.1, _sittings([110, 104, 98, 92, 86]))
    assert rising['form'] < swinging['form']


def test_a_wider_spread_widens_the_likely_range_but_not_its_middle():
    rows = scoreplan.positions('AMC 10', 5.5, 5.5, DEFAULT_PACE)
    sure, unsure = (scoreplan._distribution('AMC 10', rows, 5.5, sd) for sd in (0.0, 1.0))
    assert abs(sum(sure.values()) - 1) < 1e-9 and abs(sum(unsure.values()) - 1) < 1e-9
    width = lambda d: scoreplan._quantile(d, 0.9) - scoreplan._quantile(d, 0.1)
    assert width(unsure) > width(sure)
    assert abs(scoreplan._mean_var(unsure)[0] - scoreplan._mean_var(sure)[0]) < 3


def test_a_sitting_gives_a_likely_range_and_what_makes_it_that_wide(client, today, clock):
    _practice(client)
    paper = catalog.MOCK_BY_ID['mock-10-6']['problems']
    _sit(client, 'mock-10-6', {str(n): str(BY_ID[pid]['answer']) for n, pid in enumerate(paper[:12], start=1)})
    plan = client.get('/api/amc/score-plan').json()['plan']
    low, high = plan['range']
    assert low <= plan['expected'] <= high and high - low >= 15
    spread = plan['spread']
    assert spread['sittings'] == 1 and spread['form'] is None
    assert spread['luck'] > 0 and spread['level'] > 0 and spread['paper'] > 0
