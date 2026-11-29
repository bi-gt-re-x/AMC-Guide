"""The rating out of 12: contest results weighed by how much of them there is.

`smart.current_rating` is the one number the dashboard, every set, the set
reports, Insights and the study plan show. It is one fit over two kinds of
answer: every answer given outside a sitting (the sets), and the recent
contest results (`contest_points`), each contest answer counting
CONTEST_WEIGHT times a set answer, the contests never more than CONTEST_CAP
of the whole while there are set answers. A timed sitting is read answer by
answer at each problem's own rating; a logged score, which has no answers,
stands for the answers a student at the rating that scores it would give.
"""
from datetime import date, timedelta

import pytest

from backend.amc import catalog, engine, results, smart
from backend.amc import problems as pb
from backend.amc.bank import BY_ID
from backend.amc.scale import SCALE_BY_NUMBER

TODAY = date(2026, 11, 20)
AMC10 = [pid for pid, p in BY_ID.items() if p['level'] == 'AMC 10']
MOCK = catalog.MOCK_BY_ID['mock-10-1']


def _answers(n, right_every, source='practice', days_ago=3):
    at = (TODAY - timedelta(days=days_ago)).isoformat() + 'T10:00:00'
    return [{'problem_id': pid, 'answer': 'A', 'correct': int(i % right_every == 0), 'seconds': 120,
             'source': source, 'at': at} for i, pid in enumerate(AMC10[:n])]


def _logged(score, days_ago=5, contest='mock-10-1'):
    return {'id': 'l{}{}'.format(score, days_ago), 'contest_id': contest, 'kind': 'logged', 'score': score,
            'correct': None, 'blank': None, 'answers': {},
            'at': (TODAY - timedelta(days=days_ago)).isoformat() + 'T09:00:00'}


def _sat(given, days_ago=5):
    """A timed sitting of AMC Guide Mock AMC 10 Set 1: `given` is {number: 'right' | 'wrong' | 'blank'}."""
    answers, right, blank = {'_ids': list(MOCK['problems'])}, 0, 0
    for n, pid in enumerate(MOCK['problems'], start=1):
        how = given.get(n, 'blank')
        key = str(pb.get(pid)['answer'])
        answers[str(n)] = key if how == 'right' else ('' if how == 'blank' else ('B' if key != 'B' else 'C'))
        right += how == 'right'
        blank += how == 'blank'
    return {'id': 's{}'.format(len(given)), 'contest_id': MOCK['id'], 'kind': 'mock', 'score': 6 * right + 1.5 * blank,
            'correct': right, 'blank': blank, 'answers': answers,
            'at': (TODAY - timedelta(days=days_ago)).isoformat() + 'T09:00:00'}


def _sets(hist):
    return [pt[:3] for pt in smart.ability_points(hist, TODAY, keep_answer=lambda s: s != 'mock')]


def test_one_fit_with_each_contest_answer_worth_several_set_answers():
    hist = engine.history(_answers(40, 2))
    mocks = [_logged(80, days_ago=60)]                  # old enough to stay under the cap
    r = smart.current_rating(hist, mocks, TODAY)
    contest, _ = smart.contest_points(mocks, TODAY)
    expected = smart.fit(_sets(hist) + [(x, y, w * smart.CONTEST_WEIGHT) for x, y, w in contest])
    assert r['contest_share'] < smart.CONTEST_CAP
    assert (r['theta'], r['se']) == expected
    share = smart.CONTEST_WEIGHT * sum(w for *_, w in contest)
    assert r['contest_share'] == pytest.approx(share / (share + sum(w for *_, w in _sets(hist))), abs=0.001)


def test_contests_carry_at_most_80_percent_while_there_are_sets():
    hist = engine.history(_answers(4, 2))
    r = smart.current_rating(hist, [_logged(110, days_ago=d) for d in (1, 2, 3)], TODAY)
    assert r['contest_share'] == smart.CONTEST_CAP


def test_how_much_contests_carry_follows_how_recent_they_are():
    hist = engine.history(_answers(60, 2))
    old = smart.current_rating(hist, [_logged(100, days_ago=170)], TODAY)
    new = smart.current_rating(hist, [_logged(100, days_ago=1)], TODAY)
    assert old['contest_share'] < new['contest_share']


def test_without_contest_results_the_sets_are_the_whole_rating():
    hist = engine.history(_answers(30, 2))
    r = smart.current_rating(hist, [], TODAY)
    assert r['contests'] is None and r['contest_share'] == 0.0
    assert r['theta'] == smart.fit(_sets(hist))[0]


def test_without_sets_the_contests_are_the_whole_rating():
    r = smart.current_rating({}, [_logged(105)], TODAY)
    assert r['sets'] is None and r['contest_share'] == 1.0
    assert r['theta'] == pytest.approx(smart.level_for_score('AMC 10', results.mock_adjusted('mock-10-1', 105)),
                                       abs=0.05)


def test_a_sitting_is_read_answer_by_answer_at_each_problems_own_rating():
    sat = _sat({n: 'right' for n in range(1, 13)} | {13: 'wrong'})
    points, counted = smart.contest_points([sat], TODAY)
    assert counted == 1 and len(points) == 25
    ratings = [pb.get(pid)['rating'] for pid in MOCK['problems']]
    assert [x for x, _, _ in points] == ratings                     # a mock set: its own ratings, no shift
    assert [y for _, y, _ in points] == [True] * 12 + [False] * 13


def test_a_blank_is_not_a_solve_whatever_it_scores():
    # The same twelve right; a blank scores 1.5 where a wrong answer scores 0,
    # but neither is a problem solved.
    blanks = _sat({n: 'right' for n in range(1, 13)})
    wrongs = _sat({n: 'right' for n in range(1, 13)} | {n: 'wrong' for n in range(13, 26)})
    assert blanks['score'] > wrongs['score']
    assert smart.current_rating({}, [blanks], TODAY)['theta'] == smart.current_rating({}, [wrongs], TODAY)['theta']


def test_a_logged_score_reads_as_the_rating_that_scores_it():
    # A 96 logged on a mock set is first read for how hard that mock is.
    points, _ = smart.contest_points([_logged(96)], TODAY)
    assert [x for x, _, _ in points] == list(SCALE_BY_NUMBER['AMC 10'])
    on_real = results.mock_adjusted('mock-10-1', 96)
    assert smart.fit([(x, y, 1) for x, y, _ in points], sd=100)[0] == pytest.approx(
        smart.level_for_score('AMC 10', on_real), abs=0.05)


def test_a_graded_mock_is_not_moved_twice():
    # Its problems' own ratings already carry how hard it is, so a sitting is
    # read at them, whatever its score reads as on a real paper.
    sat = _sat({n: 'right' for n in range(1, 16)})
    assert results.on_latest(sat) != sat['score']
    points, _ = smart.contest_points([sat], TODAY)
    assert [x for x, _, _ in points] == [pb.get(pid)['rating'] for pid in MOCK['problems']]


def test_a_sittings_answers_count_on_the_contest_side_only():
    practice = _answers(20, 2)
    sat = _answers(25, 1, source='mock')[20:]
    with_mock = smart.current_rating(engine.history(practice + sat), [], TODAY)
    without = smart.current_rating(engine.history(practice), [], TODAY)
    assert with_mock['sets'] == without['sets']


def test_a_result_older_than_six_months_no_longer_counts():
    hist = engine.history(_answers(30, 2))
    r = smart.current_rating(hist, [_logged(130, days_ago=200)], TODAY)
    assert r['contests'] is None and r['contest_share'] == 0.0


@pytest.mark.parametrize('level,score', [('AMC 10', 60), ('AMC 10', 96), ('AMC 12', 110), ('AIME', 7)])
def test_a_score_reads_back_as_the_rating_that_scores_it(level, score):
    theta = smart.level_for_score(level, score)
    assert smart._expected(theta, level) == pytest.approx(score, abs=0.1)


def test_a_score_under_all_blank_stays_on_the_scale():
    assert smart.level_for_score('AMC 10', 20) == smart.level_for_score('AMC 10', 37.5)
    assert 0 < smart.level_for_score('AMC 10', 20) < 2
    assert smart.level_for_score('AIME', 0) > 0


def test_the_dashboard_shows_the_rating_out_of_12(client):
    for pid in AMC10[:6]:
        client.post('/api/amc/problems/{}/attempt'.format(pid), json={'answer': BY_ID[pid]['answer']})
    shown = client.get('/api/amc/dashboard').json()['rating']
    assert shown['out_of'] == 12 and 0 <= shown['value'] <= 12
    assert shown['contest_share'] == 0.0 and shown['sets'] is not None


def test_an_official_paper_carries_how_hard_that_year_was(monkeypatch):
    # The 2022 AMC 10B was hard (its top 5% 100.5 against the 2025 papers'
    # 108.75), so a 94.5 there reads higher on the 2025 papers, and every
    # problem on it counts as that much harder than its number alone says.
    from backend.amc import mockscore
    ids = AMC10[:25]
    rows = [{'number': n, 'problem_id': pid, 'result': 'correct' if n <= 14 else 'blank'}
            for n, pid in enumerate(ids, start=1)]
    monkeypatch.setattr(mockscore, '_graded', lambda m: {'rows': rows})
    sat = {'id': 'hard', 'contest_id': '2022-amc-10b', 'kind': 'mock', 'score': 94.5, 'correct': 14, 'blank': 11,
           'answers': {}, 'at': (TODAY - timedelta(days=3)).isoformat() + 'T09:00:00'}
    adjusted = results.of_row(sat)['adjusted']
    assert adjusted > 94.5
    shift = smart.level_for_score('AMC 10', adjusted) - smart.level_for_score('AMC 10', 94.5)
    points, _ = smart.contest_points([sat], TODAY)
    assert shift > 0
    assert [x for x, _, _ in points] == pytest.approx([BY_ID[pid]['rating'] + shift for pid in ids])


# ---------------------------------------------------------------------------
# What a rating comes to, scorewise
# ---------------------------------------------------------------------------
def test_the_latest_papers_cutoffs_run_in_order_with_the_aime_cutoff_on_the_amc():
    for level in ('AMC 10', 'AMC 12', 'AIME'):
        cuts = results.latest_cutoffs(level)
        labels = [c['label'] for c in cuts]
        assert {'Average', 'Top 25%', 'Top 10%', 'Top 5%', 'Top 2.5%'} <= set(labels)
        assert [c['score'] for c in cuts] == sorted(c['score'] for c in cuts)
        shares = [c['top'] for c in cuts if c['top'] is not None]
        assert shares == sorted(shares, reverse=True)          # higher score, fewer above it
        assert ('AIME cutoff' in labels) == (level != 'AIME')
    aime = {c['label']: c for c in results.latest_cutoffs('AIME')}
    assert aime['Top 25%']['estimated'] and aime['Top 10%']['estimated'] and not aime['Top 5%']['estimated']
    # The 2026 AIME I and II: averages 6.27 and 6.56, top 5% 13 on both.
    assert aime['Average']['score'] == 6.5 and aime['Top 5%']['score'] == 13
    amc10 = {c['key']: c['score'] for c in results.latest_cutoffs('AMC 10')}
    # The 2025 AMC 10A and 10B, averaged: top 10% 94.5 and 87, top 2.5% 124.5 and 120.
    assert amc10['top10'] == 91 and amc10['top2_5'] == 122 and amc10['mean'] == 57
    assert amc10['aime'] == 100.0
    assert {c['key']: c['score'] for c in results.latest_cutoffs('AMC 12')}['aime'] == 85.0


def test_the_scale_page_reads_each_cutoff_as_a_rating_and_places_yours(client):
    for pid in AMC10[:8]:
        client.post('/api/amc/problems/{}/attempt'.format(pid), json={'answer': BY_ID[pid]['answer']})
    body = client.get('/api/amc/rating/scale').json()
    assert body['success'] and [c['level'] for c in body['contests']] == ['AMC 10', 'AMC 12', 'AIME']
    assert [c['papers'] for c in body['contests']] == [['2025 AMC 10A', '2025 AMC 10B'],
                                                       ['2025 AMC 12A', '2025 AMC 12B'],
                                                       ['2026 AIME I', '2026 AIME II']]
    value = body['rating']['value']
    assert value == client.get('/api/amc/dashboard').json()['rating']['value']
    for c in body['contests']:
        assert len(c['curve']) == 49 and c['curve'][0][0] == 0 and c['curve'][-1][0] == 12
        assert [s for _, s in c['curve']] == sorted(s for _, s in c['curve'])
        assert c['you'] == pytest.approx(smart._expected(value, c['level']), abs=0.05)
        for cut in c['cutoffs']:
            assert cut['rating'] == pytest.approx(smart.level_for_score(c['level'], cut['score']), abs=0.05)


def test_the_scale_page_is_a_signed_in_page(client, app):
    from fastapi.testclient import TestClient
    assert client.get('/rating').status_code == 200
    stranger = TestClient(app).get('/rating', follow_redirects=False)
    assert stranger.status_code in (302, 303, 307, 401)
