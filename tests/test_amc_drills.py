"""Position drills (backend/amc/drills.py): twenty problems from one stretch of
real papers (#1-10, 11-15, 16-20, 21-25), spread over its numbers, on one clock
timed at the student's own pace, run through the practice set page and walk
with the drill's id as its topic, and recorded like any other set."""
from backend.amc import catalog, drills, engine
from backend.amc import problems as pb


def _number(pid, level):
    p = pb.get(pid)
    if p.get('contest') and p.get('number'):
        return int(p['number'])
    for m in catalog.MOCKS:
        if m['level'] == level and pid in m['problems']:
            return m['problems'].index(pid) + 1
    return None


def test_the_four_drills_are_twenty_problems_each_timed_at_the_students_pace(client):
    body = client.get('/api/amc/drills').json()
    assert body['success'] and [d['id'] for d in body['drills']] == [d[0] for d in drills.DRILLS]
    for d in body['drills']:
        assert d['count'] == drills.SIZE
        assert d['minutes'] * 60 == d['total_seconds'] and d['minutes'] > 0
        assert d['contest_minutes'] == 60 and 0 <= d['expected'] <= d['count']
    # Harder stretches take longer at the same student's pace.
    minutes = [d['minutes'] for d in body['drills']]
    assert minutes == sorted(minutes)


def test_a_drill_is_its_stretch_of_the_paper_spread_over_its_numbers(client):
    body = client.get('/api/amc/topics/positions-21-25/set', params={'mode': 'timed'}).json()
    assert body['success'] and body['mode'] == 'timed' and body['modes'] == []
    assert body['topic']['id'] == 'positions-21-25' and body['drill']['from'] == 21
    ids = [p['id'] for p in body['problems']]
    numbers = [_number(pid, body['level']) for pid in ids]
    assert len(ids) == 20 == len(set(ids))
    assert all(21 <= n <= 25 for n in numbers)
    assert all(numbers.count(n) == 4 for n in range(21, 26))
    assert body['total_seconds'] == body['drill']['total_seconds']


def test_a_drill_is_recorded_as_a_set_with_its_report(client):
    body = client.get('/api/amc/topics/positions-1-10/set').json()
    ids = [p['id'] for p in body['problems']]
    run = client.post('/api/amc/sets', json={'kind': 'practice', 'topic': 'positions-1-10', 'mode': 'timed',
                                             'title': body['title'], 'problems': ids,
                                             'seconds': body['total_seconds']}).json()
    assert run['success'], run
    report = client.get('/api/amc/sets/{}'.format(run['id'])).json()
    assert report['success'] and report['report']['total'] == 20
    # Not a topic: an unknown id is still refused.
    assert not client.post('/api/amc/sets', json={'kind': 'practice', 'topic': 'positions-9-99',
                                                  'problems': ids}).json()['success']


def test_the_plans_mock_papers_are_dealt_last():
    level = 'AMC 10'
    held = drills._held_papers(level, set())
    built = drills.build('positions-11-15', level, {}, 'u')
    papers = [pb.get(pid).get('contest') or next(m['id'] for m in catalog.MOCKS if pid in m['problems'])
              for pid in built['problems']]
    free = {pid for pid, (n, paper, _) in drills._positions(level).items() if 11 <= n <= 15 and paper not in held}
    # With enough problems off the held papers, none of the drill's is on one.
    if len(free) >= 40:
        assert not set(papers) & held
    assert engine.mock_papers(level, set())
