"""The AMC prep API end to end: answering, the review schedule, mocks, the
study plan, search, and that one account never sees another's rows."""
from datetime import date, timedelta

import pytest

from backend.amc import catalog, engine
from backend.amc import problems as pb
from backend.amc.bank import BY_ID


@pytest.fixture
def today(monkeypatch):
    """Pin the API's idea of today so the review schedule can be walked."""
    state = {'day': date(2026, 11, 12)}
    monkeypatch.setattr('backend.api.amc._today', lambda: state['day'])
    return state


def test_signed_out_is_refused(anon):
    assert anon.get('/api/amc/dashboard').status_code == 401


def test_dashboard_starts_empty(client, today):
    body = client.get('/api/amc/dashboard').json()
    assert body['success']
    assert body['stats']['attempted'] == 0 and body['stats']['due'] == 0
    assert body['next_problem'] is not None
    assert body['plan'] is None


def test_dashboard_weakest_topics_lead_with_misses_not_untried_topics(client, today):
    # One miss in one topic, one right answer in another: the miss leads the
    # card, the perfect topic is left off, and untried topics only fill in.
    missed, solved = BY_ID['step-10-04'], BY_ID['step-10-01']
    assert missed['topic'] != solved['topic']
    wrong = 'A' if missed['answer'] != 'A' else 'B'
    client.post('/api/amc/problems/step-10-04/attempt', json={'answer': wrong})
    client.post('/api/amc/problems/step-10-01/attempt', json={'answer': solved['answer']})
    weakest = client.get('/api/amc/dashboard').json()['weakest']
    assert weakest[0]['id'] == missed['topic']
    assert weakest[0]['attempted'] >= 1 and weakest[0]['accuracy'] < 1
    assert solved['topic'] not in [t['id'] for t in weakest]
    tried = [t['attempted'] > 0 for t in weakest]
    assert tried == sorted(tried, reverse=True)   # every missed topic before any untried one
    assert all(t['first_right'] < t['attempted'] for t in weakest if t['attempted'])


def test_problem_hides_answer_until_attempted(client, today):
    body = client.get('/api/amc/problems/step-10-01').json()
    assert 'answer' not in body['problem'] and 'solution' not in body['problem']
    reply = client.post('/api/amc/problems/step-10-01/attempt', json={'answer': 'D', 'seconds': 40}).json()
    assert reply['correct'] and reply['problem']['answer'] == 'D'
    body = client.get('/api/amc/problems/step-10-01').json()
    assert body['problem']['solution'] and body['status'] == 'solved'


def test_a_miss_comes_back_after_3_10_21_days(client, today):
    client.post('/api/amc/problems/step-10-04/attempt', json={'answer': 'A'})
    queue = client.get('/api/amc/review').json()
    assert queue['due'] == [] and queue['upcoming'][0]['id'] == 'step-10-04'
    assert queue['upcoming'][0]['due'] == '2026-11-15'

    # Right answer before it is due: no change.
    client.post('/api/amc/problems/step-10-04/attempt', json={'answer': 'B', 'source': 'review'})
    assert client.get('/api/amc/review').json()['upcoming'][0]['stage'] == 0

    for days, stage in ((3, 1), (10, 2)):
        today['day'] += timedelta(days=days)
        assert client.get('/api/amc/review').json()['due'][0]['id'] == 'step-10-04'
        client.post('/api/amc/problems/step-10-04/attempt', json={'answer': 'B', 'source': 'review'})
        row = client.get('/api/amc/review').json()['upcoming'][0]
        assert row['stage'] == stage

    today['day'] += timedelta(days=21)
    client.post('/api/amc/problems/step-10-04/attempt', json={'answer': 'B', 'source': 'review'})
    queue = client.get('/api/amc/review').json()
    assert queue['due'] == [] and queue['upcoming'] == []
    assert queue['mastered'][0]['id'] == 'step-10-04'


def test_a_wrong_review_starts_over(client, today):
    client.post('/api/amc/problems/step-10-03/attempt', json={'answer': 'A'})
    today['day'] += timedelta(days=3)
    client.post('/api/amc/problems/step-10-03/attempt', json={'answer': 'E', 'source': 'review'})
    today['day'] += timedelta(days=10)
    client.post('/api/amc/problems/step-10-03/attempt', json={'answer': 'B', 'source': 'review'})
    row = client.get('/api/amc/review').json()['upcoming'][0]
    assert row['stage'] == 0 and row['misses'] == 2


def test_reveal_counts_as_a_miss(client, today):
    body = client.post('/api/amc/problems/step-aime-01/reveal').json()
    assert body['problem']['answer'] == 55
    assert client.get('/api/amc/review').json()['upcoming'][0]['id'] == 'step-aime-01'


def test_blank_answer_is_refused(client, today):
    assert not client.post('/api/amc/problems/step-10-01/attempt', json={'answer': ''}).json()['success']


def test_mock_is_scored_like_the_real_thing(client, today):
    answers = {}
    for i, pid in enumerate(catalog.MOCK_BY_ID['step-mock-10']['problems'], start=1):
        if i <= 20:
            answers[str(i)] = BY_ID[pid]['answer']   # 20 right
        elif i <= 22:
            answers[str(i)] = ''                      # 2 blank
        else:
            right = BY_ID[pid]['answer']
            answers[str(i)] = 'A' if right != 'A' else 'B'  # 3 wrong
    reply = client.post('/api/amc/contests/step-mock-10/submit', json={'answers': answers, 'seconds': 3600}).json()
    result = client.get('/api/amc/mocks/' + reply['id']).json()
    assert result['result']['score'] == 20 * 6 + 2 * 1.5
    assert (result['result']['correct'], result['result']['wrong'], result['result']['blank']) == (20, 3, 2)
    # Wrong and blank problems all land in review.
    queue = client.get('/api/amc/review').json()
    assert len(queue['upcoming']) == 5


def test_aime_mock_scores_one_per_answer(client, today):
    aime = catalog.MOCK_BY_ID['step-mock-aime']['problems']
    answers = {str(i): BY_ID[pid]['answer'] for i, pid in enumerate(aime[:7], start=1)}
    reply = client.post('/api/amc/contests/step-mock-aime/submit', json={'answers': answers}).json()
    assert client.get('/api/amc/mocks/' + reply['id']).json()['result']['score'] == 7


def test_contest_pages(client, today):
    mock = client.get('/api/amc/contests/step-mock-12').json()
    assert mock['contest']['count'] == 25 and len(mock['problems']) == 25
    assert 'answer' not in mock['problems'][0] and mock['problems'][0]['number'] == 1
    past = client.get('/api/amc/contests/2021-fall-amc-10b').json()
    assert past['contest']['kind'] == 'past' and past['contest']['problems_url'].endswith('2021_Fall_AMC_10B_Problems')
    listing = client.get('/api/amc/contests').json()
    assert [m['count'] for m in listing['mocks']] == [25, 25, 15] + [25] * 20 + [15] * 10
    assert [m['id'] for m in listing['mocks'] if m['family'] == 'summit'][:2] == ['mock-10-1', 'mock-10-2']
    summit = client.get('/api/amc/contests/mock-12-3').json()
    assert [p['number'] for p in summit['problems']] == list(range(1, 26))
    # Each problem carries its own rating on AMC Guide's 1-12 scale (from the review in
    # backend/amc/sets/ratings.py), not its slot's: this set's #25 is an AoPS 3.5.
    ratings = [p['rating'] for p in summit['problems']]
    assert all(1 <= r <= 12 for r in ratings) and ratings[0] == 2 and ratings[-1] == 7


def test_logging_a_past_contest(client, today):
    assert client.post('/api/amc/contests/2023-amc-10a/log', json={'score': 103.5}).json()['success']
    assert not client.post('/api/amc/contests/2023-amc-10a/log', json={'score': 151}).json()['success']
    assert not client.post('/api/amc/contests/2023-amc-10a/submit', json={'answers': {}}).json()['success']
    body = client.get('/api/amc/contests').json()
    year = next(y for y in body['years'] if y['year'] == 2023)
    row = next(c for c in year['contests'] if c['id'] == '2023-amc-10a')
    assert row['logged']['score'] == 103.5


def test_study_plan(client, today):
    assert client.get('/api/amc/plan').json()['plan'] is None
    bad = client.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': '2020-01-01',
                                            'goal_score': 100, 'hours': 5}).json()
    assert not bad['success']
    body = client.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': '2027-02-01',
                                             'goal_score': 105, 'hours': 5}).json()
    assert body['success'] and body['plan']['days_left'] == (date(2027, 2, 1) - date(2026, 11, 12)).days
    phases = [w['phase'] for w in body['weeks']]
    assert phases[0] == 'Foundations' and phases[-1] == 'Taper'
    assert 'Contest mode' in phases and any(w['mock'] for w in body['weeks'])
    assert body['weeks'][0]['current']
    key = body['today'][0]['key']
    ticked = client.post('/api/amc/plan/check', json={'key': key, 'done': True}).json()
    assert next(i for i in ticked['today'] if i['key'] == key)['done']


def test_search_finds_problems_topics_and_contests(client, today):
    body = client.get('/api/amc/search', params={'q': 'modular'}).json()
    assert any(t['id'] == 'modular-arithmetic' for t in body['topics'])
    assert body['problems']
    body = client.get('/api/amc/search', params={'q': '2019 aime'}).json()
    assert {c['name'] for c in body['contests']} >= {'2019 AIME I', '2019 AIME II'}
    assert client.get('/api/amc/search', params={'q': 'review'}).json()['pages'][0]['to'] == '/review'



def test_search_puts_a_topic_match_first_and_finds_pages_off_the_rail(client, today):
    # A problem in the Circles topic outranks one that only mentions a circle.
    first = client.get('/api/amc/search', params={'q': 'circles'}).json()['problems'][0]
    assert first['topic_name'] == 'Circles'
    # Posts is no longer in the rail, so the top bar has to find it.
    assert client.get('/api/amc/search', params={'q': 'posts'}).json()['pages'][0]['to'] == '/posts'


def test_search_builds_its_index_once(client, today, monkeypatch):
    from backend.amc import engine
    client.get('/api/amc/search', params={'q': 'warm'})
    calls = []
    monkeypatch.setattr(engine, 'plain', lambda text: calls.append(text) or text)
    for q in ('circles', 'probability', '2019 aime'):
        assert client.get('/api/amc/search', params={'q': q}).json()['success']
    assert calls == []    # no statement is turned into text again per query

def test_accounts_are_separate(client, stranger, today):
    client.post('/api/amc/problems/step-10-04/attempt', json={'answer': 'A'})
    assert stranger.get('/api/amc/review').json()['upcoming'] == []
    assert stranger.get('/api/amc/dashboard').json()['stats']['attempted'] == 0


def test_projection_rises_with_results():
    assert engine.projected({}, 'AMC 10') is None                 # nothing to go on yet
    ids = sorted(BY_ID)[:40]
    weak = engine.history([{'problem_id': p, 'correct': 0, 'at': '2026-11-12T10:00:00', 'seconds': 60} for p in ids])
    strong = engine.history([{'problem_id': p, 'correct': 1, 'at': '2026-11-12T10:00:00', 'seconds': 60} for p in ids])
    assert 0 < engine.projected(weak, 'AMC 10') < engine.projected(strong, 'AMC 10') <= 150


def test_resetting_amc_progress_clears_only_amc_rows(client, today):
    client.post('/api/amc/problems/step-10-04/attempt', json={'answer': 'A'})
    client.put('/api/amc/plan', json={'target': 'AIME', 'exam_date': '2027-02-05',
                                      'goal_score': 7, 'hours': 4})
    assert not client.post('/api/settings/reset', json={'scope': 'amc'}).json()['success']
    reply = client.post('/api/settings/reset', json={'scope': 'amc', 'confirm': 'tester'}).json()
    assert reply['success'] and reply['removed']['amc_attempts'] == 1
    assert client.get('/api/amc/review').json()['upcoming'] == []
    assert client.get('/api/amc/plan').json()['plan'] is None
    assert client.get('/api/settings').json()['success']


def test_the_export_includes_amc_rows(client, today):
    client.post('/api/amc/problems/step-10-01/attempt', json={'answer': 'D'})
    body = client.get('/api/settings/export', params={'table': 'all', 'format': 'json'}).json()
    rows = body['export']['tables']['amc_attempts']
    assert rows and rows[0]['problem_id'] == 'step-10-01'


def test_topics_carry_counts_not_problems(client, today):
    """The Topics list is a card per topic: counts and the account's standing,
    and no per-problem rows (they were megabytes nobody drew)."""
    def topic(cats, tid):
        return next(t for c in cats for t in c['topics'] if t['id'] == tid)

    before = client.get('/api/amc/topics').json()['categories']
    client.post('/api/amc/problems/step-10-16/attempt', json={'answer': 'C'})
    cats = client.get('/api/amc/topics').json()['categories']
    circles, right = topic(cats, 'circles'), topic(cats, 'right-triangles')
    assert 'pills' not in circles
    counted = lambda tid: sum(1 for p in pb.all_problems() if tid in [p['topic']] + p['also'])
    # A problem counts toward its secondary topics too, as the pills did.
    assert circles['problems'] == counted('circles') and right['problems'] == counted('right-triangles')
    assert circles['solved'] == topic(before, 'circles')['solved'] + 1
    assert right['solved'] == topic(before, 'right-triangles')['solved'] + 1
    assert circles['summary'] and circles['levels']


def test_strategies_group_every_problem_by_technique(client, today):
    body = client.get('/api/amc/strategies').json()
    names = [f['name'] for f in body['families']]
    assert names[0] == 'Counting strategies'
    total = sum(len(t['pills']) for f in body['families'] for t in f['techniques'])
    from backend.amc.bank import PROBLEMS
    assert total == len(PROBLEMS) and body['untagged'] == 0
    vieta = next(t for f in body['families'] for t in f['techniques'] if t['id'] == 'vieta')
    assert vieta['idea'] and {'step-10-11', 'step-12-04'} <= {p['id'] for p in vieta['pills']}


def test_a_topic_groups_its_problems_by_strategy(client, today):
    body = client.get('/api/amc/topics/probability').json()
    groups = {g['id']: g for g in body['by_strategy']}
    assert 'complementary-counting' in groups
    pills = groups['complementary-counting']['pills']
    assert 'step-10-10' in [p['id'] for p in pills]
    ratings = [p['rating'] for p in pills]
    assert ratings == sorted(ratings)                              # easiest first


def test_problem_filters_by_mock_number_and_kind(client, today):
    rows = client.get('/api/amc/problems', params={'mock': 'mock-aime-2'}).json()['problems']
    assert [r['number'] for r in rows] == list(range(1, 16))
    sevens = client.get('/api/amc/problems', params={'number': '7', 'source': 'summit'}).json()
    # #7 of each AMC 10 and AIME set and of each AMC 12 set (none of the shared ones sit at #7).
    assert len(sevens['problems']) == 30
    body = client.get('/api/amc/problems').json()
    assert body['kinds'] == {'summit': 570, 'step': 65, 'official': 0, 'ai': 0}
    assert len(body['mocks']) == 33 and body['families'][0]['techniques']


def test_weak_topics_bank_is_twelve_unsolved_problems_spread_over_weak_topics(client, today):
    body = client.get('/api/amc/review/weak', params={'mocks': 1}).json()
    assert body['success'] and body['mocks'] and body['size'] == 12
    ids = [p['id'] for p in body['problems']]
    assert len(ids) == 12 and len(set(ids)) == 12
    per_topic = {}
    for p in body['problems']:
        per_topic[p['weak_topic']] = per_topic.get(p['weak_topic'], 0) + 1
    assert len(per_topic) == 4 and set(per_topic.values()) == {3}
    # The same set all day; a new draw is a different set.
    assert [p['id'] for p in client.get('/api/amc/review/weak', params={'mocks': 1}).json()['problems']] == ids
    assert [p['id'] for p in client.get('/api/amc/review/weak', params={'mocks': 1, 'draw': 1}).json()['problems']] != ids


def test_weak_topics_bank_follows_misses_and_skips_the_review_log(client, today):
    # Miss three problems in one topic and solve one in another.
    topic = BY_ID['step-10-04']['topic']
    missed = [p['id'] for p in BY_ID.values() if p['topic'] == topic and p['level'] == 'AMC 10'][:3]
    for pid in missed:
        wrong = 'A' if BY_ID[pid]['answer'] != 'A' else 'B'
        client.post('/api/amc/problems/{}/attempt'.format(pid), json={'answer': wrong})
    body = client.get('/api/amc/review/weak', params={'mocks': 1}).json()
    assert body['topics'][0]['id'] == topic and body['topics'][0]['attempted'] == 3
    picked = {p['id'] for p in body['problems']}
    assert not picked & set(missed)   # already in the error log
    assert any(p['weak_topic'] == topic for p in body['problems'])



def _wrong(pid):
    return 'A' if BY_ID[pid]['answer'] != 'A' else 'B'


def test_a_topic_never_missed_is_not_a_weakness(client, today):
    # One problem right in a topic: it drops below every untried topic, so a
    # perfect record never shows up as "weak" for lack of other answers.
    solved = BY_ID['step-10-01']
    client.post('/api/amc/problems/step-10-01/attempt', json={'answer': solved['answer']})
    body = client.get('/api/amc/review/weak', params={'mocks': 1}).json()
    assert solved['topic'] not in [t['id'] for t in body['topics']]


def test_the_most_missed_topic_gets_the_biggest_share(client, today):
    topic = BY_ID['step-10-04']['topic']
    missed = [p['id'] for p in BY_ID.values() if p['topic'] == topic and p['level'] == 'AMC 10'][:3]
    for pid in missed:
        client.post('/api/amc/problems/{}/attempt'.format(pid), json={'answer': _wrong(pid)})
    body = client.get('/api/amc/review/weak', params={'mocks': 1}).json()
    per_topic = {}
    for p in body['problems']:
        per_topic[p['weak_topic']] = per_topic.get(p['weak_topic'], 0) + 1
    assert body['topics'][0]['id'] == topic
    assert per_topic[topic] == max(per_topic.values()) > 3 and min(per_topic.values()) >= 2


def test_due_reviews_come_weakest_topic_first(client, today):
    # Three misses in one topic, one in another, all due on the same day: the
    # topic missed most leads the queue whatever order they were missed in.
    first = 'step-10-01'
    heavy = BY_ID['step-10-04']['topic']
    assert BY_ID[first]['topic'] != heavy
    client.post('/api/amc/problems/{}/attempt'.format(first), json={'answer': _wrong(first)})
    for pid in [p['id'] for p in BY_ID.values() if p['topic'] == heavy and p['level'] == 'AMC 10'][:3]:
        client.post('/api/amc/problems/{}/attempt'.format(pid), json={'answer': _wrong(pid)})
    today['day'] += timedelta(days=3)
    due = client.get('/api/amc/review').json()['due']
    assert len(due) == 4 and due[0]['topic'] == heavy and due[-1]['id'] == first
    assert due[0]['topic_missed'] == 3 and due[0]['topic_tried'] == 3

def test_weak_topics_bank_without_mocks_is_official_only(client, today):
    body = client.get('/api/amc/review/weak', params={'mocks': 0}).json()
    assert body['success'] and not body['mocks'] and body['pool']['mock'] == 0
    assert all(p['official'] for p in body['problems'])


def test_weak_topics_bank_takes_mock_problems_by_default(client, today):
    body = client.get('/api/amc/review/weak').json()
    assert body['success'] and body['mocks'] and body['pool']['mock'] > 0


def test_a_problem_opened_from_a_filtered_list_walks_only_that_list(client, today):
    params = {'level': 'AMC 10', 'topic': 'circles', 'sort': 'difficulty'}
    listed = [p['id'] for p in client.get('/api/amc/problems', params=params).json()['problems']]
    assert len(listed) >= 3
    walked, pid = [], listed[0]
    while pid:
        walked.append(pid)
        body = client.get('/api/amc/problems/' + pid, params={'list': '1', **params}).json()
        assert body['position'] == {'at': len(walked), 'of': len(listed)}
        pid = body['next']
    assert walked == listed                         # every one, in order, and nothing else
    # Filtered to new problems, one just answered keeps its place, so Next goes on.
    new = {'list': '1', 'status': 'new', **params}
    client.post('/api/amc/problems/{}/attempt'.format(listed[0]), json={'answer': 'A', 'seconds': 30})
    assert client.get('/api/amc/problems/' + listed[0], params=new).json()['next'] == listed[1]
    # A problem outside the list steps nowhere rather than off into its paper.
    outside = next(p['id'] for p in BY_ID.values() if p['level'] == 'AIME')
    body = client.get('/api/amc/problems/' + outside, params={'list': '1', **params}).json()
    assert body['prev'] is None and body['next'] is None and body['position'] is None


def test_real_and_mock_problems_are_mixed_not_mocks_first():
    from backend.amc import problems as pb
    real = [{'id': '2026-amc-10a-{}'.format(n), 'rating': 3} for n in range(1, 7)]
    mock = [{'id': 'step-10-0{}'.format(n), 'rating': 3} for n in range(1, 4)]
    mixed = pb.mix_sources(mock + real)
    kinds = ''.join('R' if pb.is_official(r['id']) else 'M' for r in mixed)
    assert kinds in ('RMRRMRRMR', 'MRRMRRMRR', 'RRMRRMRRM')       # spread through, in proportion
    assert [r['id'] for r in mixed if not pb.is_official(r['id'])] == [r['id'] for r in mock]
    assert [r['id'] for r in mixed if pb.is_official(r['id'])] == [r['id'] for r in real]
    # Within each step of the order, never across it.
    easy = [{'id': 'step-10-09', 'rating': 1}]
    assert pb.mix_sources(easy + real, key=lambda r: r['rating'])[0]['id'] == 'step-10-09'


def test_a_practice_set_holds_both_kinds_when_the_topic_has_both(monkeypatch):
    from backend.amc import practice
    from backend.amc import problems as pb
    bank = [p for p in BY_ID.values() if p['topic'] == 'circles' and p['level'] == 'AMC 10']
    fake = [{**bank[0], 'id': '2026-amc-10a-{}'.format(n), 'official': True, 'contest': '2026-amc-10a',
             'rating': 2 + n / 10} for n in range(1, 21)]
    monkeypatch.setattr(pb, 'all_problems', lambda: bank + fake)
    for mode in ('learn', 'practice', 'timed', 'accuracy', 'mixed'):
        ids = practice.build('circles', mode, 'AMC 10', 4.0, None, None, {}, {}, 'u', date(2026, 11, 24))['problems']
        real = sum(pb.is_official(i) for i in ids)
        assert len(ids) == practice.SIZE and real >= practice.MIN_EACH and len(ids) - real >= practice.MIN_EACH, (mode, ids)
