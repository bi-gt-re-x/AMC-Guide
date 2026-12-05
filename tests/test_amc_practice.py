"""Topic practice sets (backend/amc/practice.py), the plan's starting point and
shape from the goal and current scores (planning.starting_point / SHAPES), and
the student's own subject ratings (planning.subject_lean)."""
from datetime import date, timedelta

from backend.amc import engine, pitch, planning, practice, results, smart
from backend.amc import problems as pb
from backend.amc.bank import PROBLEMS

TODAY = date(2026, 11, 20)


def _attempt(p, correct, days_ago=10, source='practice'):
    return {'problem_id': p['id'], 'answer': 'X', 'correct': 1 if correct else 0, 'seconds': 150,
            'source': source, 'at': (TODAY - timedelta(days=days_ago)).isoformat() + 'T17:00:00'}


def test_every_set_is_eight_from_the_one_topic_and_each_mode_picks_its_own(client):
    topic = 'probability'
    pool = [p for p in PROBLEMS if p['level'] == 'AMC 10' and (p['topic'] == topic or topic in p['also'])]
    # Some history: the easiest half right, a couple missed.
    rows = [_attempt(p, i % 3 != 0, days_ago=40 - i) for i, p in enumerate(sorted(pool, key=lambda p: p['rating'])[:8])]
    hist = engine.history(rows)
    sets = {}
    for mode in practice.MODES:
        s = practice.build(topic, mode, 'AMC 10', 4.5, 4.2, planning.difficulty_mix(4.2, 2), hist, {}, 'u', TODAY)
        ids = s['problems']
        size = practice.CHALLENGE_SIZE if mode == 'challenge' else practice.SIZE
        assert len(ids) == size and len(set(ids)) == size, mode
        assert all(pb.get(i)['topic'] == topic or topic in pb.get(i)['also'] for i in ids), mode
        sets[mode] = s
    ratings = {m: [pb.get(i)['rating'] for i in s['problems']] for m, s in sets.items()}
    # Learn: the easiest; mixed: the widest spread; spaced: problems met before.
    # (Practice brings back problems met before, which here are the easiest in the
    # topic by construction, so it is compared on its new problems only: as many
    # of learn's, easiest first, as practice has.)
    mean = lambda xs: sum(xs) / len(xs)
    new = lambda m: sorted(r for i, r in zip(sets[m]['problems'], ratings[m]) if i not in hist)
    assert mean(ratings['learn']) <= min(mean(ratings[m]) for m in ('timed', 'mixed'))
    k = min(len(new('learn')), len(new('practice')))
    assert mean(new('learn')[:k]) <= mean(new('practice')[:k])
    assert max(ratings['mixed']) - min(ratings['mixed']) >= max(ratings['timed']) - min(ratings['timed'])
    own_seen = {i for i in hist if pb.get(i)['topic'] == topic}
    assert own_seen <= set(sets['spaced']['problems'])
    # Accuracy puts the misses still open first in line.
    missed = {r['problem_id'] for r in rows if not r['correct'] and pb.get(r['problem_id'])['topic'] == topic}
    assert missed <= set(sets['accuracy']['problems'])
    # A timed set has a clock; a mixed set hides the topic; the same set all day.
    assert sets['timed']['seconds'] == 180 and sets['mixed']['hide_topic'] and not sets['learn']['hide_topic']
    again = practice.build(topic, 'mixed', 'AMC 10', 4.5, 4.2, planning.difficulty_mix(4.2, 2), hist, {}, 'u', TODAY)
    assert again['problems'] == sets['mixed']['problems']


def test_the_set_endpoint(client):
    body = client.get('/api/amc/topics/circles/set?mode=timed').json()
    assert body['success'] and body['mode'] == 'timed' and len(body['problems']) == 8
    assert all(p['topic'] == 'circles' or p['level_of'] for p in body['problems'])
    assert {m['id'] for m in body['modes']} == set(practice.MODES)
    assert not client.get('/api/amc/topics/nope/set').json()['success']
    # The topic's own problems first: none only tagged with it while there are
    # enough of its own the set can use. That is every one within reach, and
    # of the challenges only as many as a set holds (pitch.challenges_for);
    # nothing beyond reach is dealt, own or not.
    own = [p for p in pb.all_problems() if p['topic'] == 'circles' and p['level'] == 'AMC 10']
    band = {p['id']: pitch.band(smart.chance(body['pitched_at'], p['rating'])) for p in own}
    in_reach = [p['id'] for p in own if band[p['id']] == 'in']
    usable = len(in_reach) + min(sum(1 for b in band.values() if b == 'stretch'), pitch.challenges_for(8))
    dealt = [p for p in body['problems'] if p['topic'] == 'circles']
    if usable >= 8:
        assert len(dealt) == 8
    else:
        assert set(in_reach) <= {p['id'] for p in dealt} and len(dealt) == usable


def test_the_starting_point_comes_from_scores_and_answers():
    sittings = [{'contest_id': '2025-amc-10b', 'kind': 'logged', 'score': 99, 'correct': 0, 'blank': 0,
                 'at': '2026-11-01T18:00:00'},
                {'contest_id': '2024-amc-10a', 'kind': 'logged', 'score': 94.5, 'correct': 0, 'blank': 0,
                 'at': '2026-10-20T18:00:00'}]
    details = {'_exam': '2027-11-05'}
    both = planning.starting_point('AMC 10', 120, 90, sittings, details, TODAY)
    # Both sittings were exactly that year's floor, each put on the 2025 papers
    # for how hard its own was (103 and 97, newer first: 100.5); the model says 90.
    assert [results.adjusted(s['contest_id'], s['score']) for s in sittings] == [103, 97]
    assert 90 < both['current'] < 100.5 and 'recent sittings' in both['from'] and 'your answers' in both['from']
    assert both['gap'] == round(120 - both['current'], 1) and both['stage'] == 'far' and both['weeks'] > 40
    # The sittings are 95% of it: the model's 90 moves 100.5 by half a point, not ten.
    assert both['current'] == 100
    one = sittings[:1]
    near = planning.starting_point('AMC 10', 108, 100, one, details, TODAY)
    assert near['stage'] == 'near' and near['current'] == 103
    there = planning.starting_point('AMC 10', 95, 100, one, details, TODAY)
    assert there['stage'] == 'there'
    # Practice alone, however good, is not a starting score.
    assert planning.starting_point('AMC 10', 100, 120, [], details, TODAY)['stage'] == 'unknown'
    told = planning.starting_point('AMC 10', 100, None, [], {**details, 'last_score': 84}, TODAY)
    assert told['current'] == 84 and 'you gave' in told['from']
    assert planning.starting_point('AMC 10', 100, None, [], details, TODAY)['stage'] == 'unknown'


def test_the_plans_shape_follows_the_gap():
    settings = {'target': 'AMC 10', 'exam_date': (TODAY + timedelta(weeks=20)).isoformat(), 'hours': 6}
    tstats = engine.topic_stats({}, {})
    def phases(stage):
        weeks = engine.plan_weeks(settings, tstats, [], TODAY, None, stage)
        return [w['phase'] for w in weeks], sum(1 for w in weeks if w['mock'])
    far, far_mocks = phases('far')
    there, there_mocks = phases('there')
    assert far.count('Foundations') > there.count('Foundations')
    assert there.count('Contest mode') > far.count('Contest mode') and there_mocks > far_mocks


def test_subject_ratings_are_kept_and_lean_on_priorities_until_answers_come(client):
    reply = client.put('/api/amc/plan', json={
        'target': 'AMC 10', 'exam_date': '2027-11-05', 'goal_score': 110, 'hours': 6,
        'details': {'subjects': {'geometry': 'weak', 'algebra': 'strong', 'bogus': 'weak', 'counting': 'meh'},
                    'subject_notes': {'geometry': ' circles mostly ', 'misc': '', 'nope': 'x'}}}).json()
    details = reply['plan']['details']
    assert details['subjects'] == {'geometry': 'weak', 'algebra': 'strong'}
    assert details['subject_notes'] == {'geometry': 'circles mostly'}
    lean = planning.subject_lean(details, {})
    assert lean['circles'] > 1 > lean['quadratics'] and 'basic-counting' not in lean
    # With answers of its own, a topic leans on the rating less.
    assert planning.subject_lean(details, {'circles': 40})['circles'] < lean['circles']
    body = client.get('/api/amc/plan').json()
    assert body['start']['stage'] in ('far', 'near', 'there', 'unknown')


def _set(mode, topic_theta, theta=4.0, hist=None, topic='circles'):
    mix = planning.difficulty_mix(topic_theta if topic_theta is not None else theta - 0.3,
                                  planning.goal_level('AMC 10', 100))
    ids = practice.build(topic, mode, 'AMC 10', theta, topic_theta, mix, hist or {}, {}, 'u', date(2026, 11, 24))['problems']
    return [pb.get(i) for i in ids]


def test_every_set_gets_harder_as_it_goes():
    for mode in practice.MODES:
        for level in (2.5, 5.0):
            ratings = [p['rating'] for p in _set(mode, level)]
            assert ratings == sorted(ratings), (mode, level, ratings)


def test_a_set_is_pitched_to_the_students_level_in_the_topic():
    mean = lambda ps: sum(p['rating'] for p in ps) / len(ps)
    for mode in ('learn', 'timed', 'accuracy', 'practice'):
        weak, strong = _set(mode, 2.5), _set(mode, 6.0)
        assert mean(strong) > mean(weak), mode
    # A strong student new to a topic does not start at level 1: no topic
    # answers, so the set leans on their overall level.
    beginner = _set('learn', None, theta=2.5)
    expert = _set('learn', None, theta=7.0)
    assert mean(expert) > mean(beginner)


def test_a_ramped_set_opens_in_reach_and_ends_on_a_stretch():
    from backend.amc import smart
    ps = _set('timed', 4.5)
    first, last = smart.chance(4.5, ps[0]['rating']), smart.chance(4.5, ps[-1]['rating'])
    assert first > last and first >= 0.7


def test_the_weak_topics_set_is_pitched_to_each_topics_own_level():
    from backend.amc import smart, weak
    from backend.amc.bank import PROBLEMS
    # Strong overall (right on many problems), but wrong on every circles one.
    hist = {}
    for p in [p for p in PROBLEMS if p['level'] == 'AMC 10' and p['topic'] not in ('circles',)
              and 'circles' not in p['also']][:30]:
        hist[p['id']] = {'attempts': 1, 'first_correct': True, 'first_at': '2026-11-10T10:00:00',
                         'first_seconds': 60, 'first_source': 'practice', 'solved': True,
                         'last_correct': True, 'last_at': '2026-11-10T10:00:00', 'seconds': 60}
    circles = [p for p in PROBLEMS if p['level'] == 'AMC 10' and p['topic'] == 'circles']
    for p in circles[:4]:
        hist[p['id']] = {'attempts': 1, 'first_correct': False, 'first_at': '2026-11-10T10:00:00',
                         'first_seconds': 60, 'first_source': 'practice', 'solved': False,
                         'last_correct': False, 'last_at': '2026-11-10T10:00:00', 'seconds': 60}
    out = weak.bank(hist, {}, 'AMC 10', True, 'u', today=date(2026, 11, 24))
    ratings = [p['rating'] for p, _, _ in out['problems']]
    assert ratings == sorted(ratings)
    picked = [p['rating'] for p, tid, _ in out['problems'] if tid == 'circles']
    others = [p['rating'] for p, tid, _ in out['problems'] if tid != 'circles']
    assert picked and others and sum(picked) / len(picked) < sum(others) / len(others) + 0.01


def test_a_challenge_set_is_harder_and_a_set_takes_the_size_it_is_asked_for(client):
    topic = 'probability'
    mix = planning.difficulty_mix(4.2, 2)
    timed = practice.build(topic, 'timed', 'AMC 10', 4.5, 4.2, mix, {}, {}, 'u', TODAY)
    challenge = practice.build(topic, 'challenge', 'AMC 10', 4.5, 4.2, mix, {}, {}, 'u', TODAY)
    rating = lambda s: sum(pb.get(i)['rating'] for i in s['problems']) / len(s['problems'])
    assert rating(challenge) > rating(timed)
    # Longer a problem, on one clock for the whole set.
    assert challenge['seconds'] == 270 and challenge['total_seconds'] == 270 * 5 and challenge['title'] == 'Challenge set'
    assert timed['total_seconds'] == 180 * 8
    # The study plan's size for the day, within three to twelve.
    assert len(practice.build(topic, 'practice', 'AMC 10', 4.5, 4.2, mix, {}, {}, 'u', TODAY, 5)['problems']) == 5
    assert practice.size_for('timed', 1) == 3 and practice.size_for('timed', 40) == 12
    body = client.get('/api/amc/topics/circles/set?mode=challenge&n=4').json()
    assert body['success'] and len(body['problems']) == 4 and body['total_seconds'] == 270 * 4
    assert 'challenge' in [m['id'] for m in body['modes']]


def _missed_on(pids, day):
    return [{'problem_id': pid, 'answer': 'A', 'correct': False, 'seconds': 60, 'source': 'practice',
             'at': day.isoformat() + 'T10:00:00'} for pid in pids]


def test_a_problem_answered_stays_out_of_sets_for_the_next_three_days():
    from backend.amc import engine
    day = date(2026, 11, 2)
    mix = planning.difficulty_mix(4.2, 2)
    first = practice.build('probability', 'practice', 'AMC 10', 4.5, 4.2, mix, {}, {}, 'u', day)['problems'][:3]
    hist = engine.history(_missed_on(first, day))
    for later in range(4):
        for mode in practice.MODES:
            dealt = practice.build('probability', mode, 'AMC 10', 4.5, 4.2, mix, hist, {}, 'u',
                                   day + timedelta(days=later))['problems']
            assert not set(first) & set(dealt), (later, mode)
    # On the fourth day they are back: an accuracy set puts misses within reach first.
    back = practice.build('probability', 'accuracy', 'AMC 10', 4.5, 4.2, mix, hist, {}, 'u', day + timedelta(days=4))
    assert set(first) & set(back['problems'])
    assert engine.answered_recently(hist[first[0]], day + timedelta(days=3))
    assert not engine.answered_recently(hist[first[0]], day + timedelta(days=4))


def test_the_weak_topics_set_holds_a_problem_answered_in_the_last_days_too():
    from backend.amc import engine, weak
    day = date(2026, 11, 2)
    some = [p['id'] for p in pb.all_problems() if p['level'] == 'AMC 10'][:5]
    hist = engine.history(_missed_on(some, day))
    held = weak.bank(hist, {}, 'AMC 10', True, 'u', day + timedelta(days=2))
    back = weak.bank(hist, {}, 'AMC 10', True, 'u', day + timedelta(days=4))
    assert back['pool']['mock'] - held['pool']['mock'] == 5
    assert not set(some) & {p['id'] for p, _, _ in held['problems']}
