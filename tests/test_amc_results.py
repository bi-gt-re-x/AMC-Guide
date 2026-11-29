"""backend/amc/results.py: every official paper's real results, and a score read
against them, so standings, best scores and improvement follow how hard each
paper was rather than the raw number."""
from backend.amc import catalog, insights, results


def test_the_figures_cover_the_catalogue_and_hang_together():
    assert set(results.RESULTS) <= set(catalog.PAST_BY_ID)
    known = [c['id'] for c in catalog.PAST if c['id'] in results.RESULTS]
    assert len(known) >= len(catalog.PAST) - 8            # a few old AIMEs the page gives nothing for
    for cid, r in results.RESULTS.items():
        level = catalog.PAST_BY_ID[cid]['level']
        top = 15 if level == 'AIME' else 150
        for key in ('mean', 'median', 'floor', 'top25', 'top10', 'hr', 'top2_5', 'dhr', 'top5', 'top1'):
            if r.get(key) is not None:
                assert 0 < r[key] <= top, (cid, key)
        if r.get('mean') is not None and r.get('floor') is not None:
            assert r['floor'] > r['mean'], cid
        if r.get('hr') is not None and r.get('dhr') is not None:
            assert r['dhr'] >= r['hr'], cid
    # Since 2026 the floor is fixed, whatever the paper.
    assert results.floor('2026-amc-10a') == 100 and results.floor('2026-amc-12b') == 85


def test_every_score_is_put_on_the_latest_a_and_b_papers():
    # The latest papers with published statistics: the 2025 AMC 10A and 10B,
    # 12A and 12B, and the 2026 AIME I and II (the 2026 AMCs have only their
    # fixed floor so far). Their figures, averaged, are what every paper is read on.
    assert results.latest_papers('AMC 10') == ['2025-amc-10a', '2025-amc-10b']
    assert results.latest_papers('AMC 12') == ['2025-amc-12a', '2025-amc-12b']
    assert results.latest_papers('AIME') == ['2026-aime-i', '2026-aime-ii']
    assert results.reference('AMC 10')['top10'] == (94.5 + 87) / 2


def test_the_same_result_reads_the_same_on_papers_of_different_difficulty():
    # The top 10% on each 2025 AMC 10: a harder paper's 87, an easier one's 94.5.
    assert results.adjusted('2025-amc-10a', 94.5) == results.adjusted('2025-amc-10b', 87) == 91
    # The 2019 AMC 10A's top 1% (123) is the 2025 papers' (135); the 2024 AMC
    # 12A was hard, so its top 5% (108) reads as the 2025 papers' 127.5.
    assert results.adjusted('2019-amc-10a', 123) == 135
    assert results.adjusted('2024-amc-12a', 108) == 127.5
    # An AIME whose average was low reads higher.
    assert results.adjusted('2023-aime-i', 10) > 10
    # Higher scores stay higher, and the scale stays in bounds: a perfect paper is perfect.
    assert results.adjusted('2025-amc-10a', 120) > results.adjusted('2025-amc-10a', 105)
    assert results.adjusted('2024-amc-12a', 150) == 150 and results.adjusted('2024-amc-12a', 0) == 0
    # A paper with no figures yet (a 2026 AMC), a mock set or an unknown id keeps its score here.
    assert results.adjusted('2026-amc-10a', 100) == 100
    assert results.adjusted('mock-10-1', 90) == 90


def test_a_mock_is_read_by_its_own_problems_ratings():
    # The AMC Guide mocks' problems are reviewed easier than a real paper's at
    # the same number, so a score on one reads lower on a real paper, and a
    # warm-up lower still.
    real = results.mock_adjusted('mock-10-1', 90)
    assert real < 90 and results.mock_adjusted('step-mock-10', 90) < real
    from backend.amc import smart
    from backend.amc import problems as pb
    ratings = [pb.get(pid)['rating'] for pid in catalog.MOCK_BY_ID['mock-10-1']['problems']]
    theta = smart.level_for_score('AMC 10', 90, ratings)
    assert real == round(smart._expected(theta, 'AMC 10') * 2) / 2
    # A score at or under all-blank says nothing more, and stays as it is.
    assert results.mock_adjusted('mock-10-1', 37.5) == 37.5
    assert results.mock_adjusted('2025-amc-10a', 90) is None
    row = {'contest_id': 'mock-10-1', 'kind': 'logged', 'score': 90}
    assert results.on_latest(row) == real
    assert results.on_latest({**row, 'contest_id': '2025-amc-10b', 'correct': 0, 'blank': 0, 'score': 87}) == 91


def test_a_standing_places_the_score_among_the_real_field():
    st = results.standing('2025-amc-10b', 103.5)
    assert st['floor'] == 99 and st['vs_floor'] == 4.5 and st['award'] == 'AIME qualifier'
    assert 94 <= st['percentile'] <= 96 and st['top'] in (5, 6)
    dhr = results.standing('2025-amc-10a', 136.5)
    assert dhr['award'] == 'Distinguished Honor Roll' and dhr['top'] == 1
    low = results.standing('2025-amc-10a', 57.13)
    assert low['award'] == '' and low['vs_floor'] < 0 and 48 <= low['percentile'] <= 52
    # Percentiles rise with the score.
    pcts = [results.percentile('2023-amc-12b', s) for s in (30, 60, 90, 120, 145)]
    assert pcts == sorted(pcts)
    aime = results.standing('2025-aime-i', 12)
    assert aime['top'] in (2, 3) and aime['floor'] is None


def test_old_papers_are_read_under_their_own_scoring():
    # Until 2006 a blank was 2.5: 16 right and 8 blank was 116 then (108 here).
    st = results.standing('2005-amc-10a', 108, correct=16, blank=8)
    assert st['scored_as'] == 116 and st['vs_floor'] == -4
    assert results.blank_points('2005-amc-10a') == 2.5 and results.blank_points('2007-amc-10a') == 1.5
    # A logged score has no counts, so it is read as given.
    assert results.of_row({'contest_id': '2005-amc-10a', 'kind': 'logged', 'score': 120,
                           'correct': 0, 'blank': 0})['vs_floor'] == 0


def test_the_score_chart_and_weekly_best_use_the_adjusted_score():
    row = {'id': 'x', 'contest_id': '2025-amc-10a', 'kind': 'mock', 'score': 105, 'correct': 17, 'blank': 2,
           'at': '2026-11-10T18:00:00'}
    point = insights._mock_point(row)
    assert point['score'] == 105 and point['adjusted'] == results.adjusted('2025-amc-10a', 105) == 101
    assert point['vs_floor'] == 0
    mock_set = insights._mock_point({**row, 'contest_id': 'mock-10-1'})
    assert mock_set['adjusted'] == results.mock_adjusted('mock-10-1', 105) and mock_set['top'] is None


def test_the_api_carries_the_readings(client):
    log = client.post('/api/amc/contests/2025-amc-10b/log', json={'score': 103.5}).json()
    assert log['success']
    listing = client.get('/api/amc/contests').json()
    row = next(h for h in listing['history'] if h['contest_id'] == '2025-amc-10b')
    assert row['standing']['vs_floor'] == 4.5 and row['standing']['award'] == 'AIME qualifier'
    page = client.get('/api/amc/contests/2025-amc-10b').json()
    assert page['results']['floor'] == 99 and page['results']['students'] == 25195
    assert page['history'][0]['standing']['top'] in (5, 6)
    analytics = client.get('/api/amc/analytics').json()
    point = analytics['performance']['mocks'][0]
    assert point['adjusted'] == results.adjusted('2025-amc-10b', 103.5)
