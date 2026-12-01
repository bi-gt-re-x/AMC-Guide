"""Inside any set (a practice set, a drill, a review set, the weak-topics set),
a problem answered before shows nothing of it: GET /api/amc/problems/:id with
`fresh=1` sends no answer key, no solution, none of the earlier answers and no
review note, only what was answered in this set run (`run`)."""
from backend.amc.bank import BY_ID

PID = 'step-10-04'


def _wrong(pid):
    key = str(BY_ID[pid]['answer'])
    if BY_ID[pid].get('choices'):
        return 'A' if key != 'A' else 'B'
    return '0' if key != '0' else '1'


def test_a_problem_answered_before_shows_nothing_of_it_in_a_set(client):
    client.post('/api/amc/problems/{}/attempt'.format(PID), json={'answer': _wrong(PID)})
    client.post('/api/amc/review/{}/note'.format(PID), json={'note': 'the answer is 42'})
    alone = client.get('/api/amc/problems/' + PID).json()
    assert 'answer' in alone['problem'] and alone['attempts'] and alone['review']['note']
    run = client.post('/api/amc/sets', json={'kind': 'review', 'problems': [PID]}).json()['id']
    inside = client.get('/api/amc/problems/' + PID, params={'fresh': '1', 'run': run}).json()
    assert inside['success']
    assert 'answer' not in inside['problem'] and 'solution' not in inside['problem']
    assert inside['attempts'] == [] and inside['miss'] is None and inside['review']['note'] == ''
    # Answered in this run: that answer, and only that one, comes back.
    client.post('/api/amc/problems/{}/attempt'.format(PID),
                json={'answer': str(BY_ID[PID]['answer']), 'source': 'review', 'set_id': run})
    after = client.get('/api/amc/problems/' + PID, params={'fresh': '1', 'run': run}).json()
    assert 'answer' in after['problem'] and [a['set_id'] for a in after['attempts']] == [run]
    # Another set run of the same problem starts blank again.
    other = client.post('/api/amc/sets', json={'kind': 'review', 'problems': [PID]}).json()['id']
    again = client.get('/api/amc/problems/' + PID, params={'fresh': '1', 'run': other}).json()
    assert 'answer' not in again['problem'] and again['attempts'] == []
