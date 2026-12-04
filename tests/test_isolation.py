"""One account cannot see, change or delete another's work by naming it.

tests/test_guard.py asks this of the mocks. Here it is asked of everything an
account makes that has an id: sets, attempts, mocks, posts, notifications,
reviews, sittings and the plan.
"""
import pytest

from backend.amc import store
from backend.database import connection as db
from backend.tracking import notify

PROBLEM = 'step-10-04'


@pytest.fixture
def made(client):
    """What `tester` has made, by kind."""
    set_id = client.post('/api/amc/sets', json={'kind': 'practice', 'topic': 'circles', 'problems': [PROBLEM]}).json()['id']
    # Every answer, until one is wrong: a miss is what can be given a reason.
    for answer in 'ABCDE':
        tried = client.post('/api/amc/problems/%s/attempt' % PROBLEM, json={'answer': answer, 'set_id': set_id}).json()
        if not tried['correct']:
            break
    post = client.post('/api/amc/posts', json={
        'level': 'AMC 10', 'title': 'mine', 'statement': 'What is 1 + 1?', 'choices': ['1', '2', '3', '4', '5'],
        'answer': 'B', 'solution': 'Count.'}).json()
    client.post('/api/amc/review/%s/note' % PROBLEM, json={'note': 'my private note'})
    client.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': '2027-11-03', 'goal_score': 111, 'hours': 5})
    note = db.add_notifications('tester', [{'title': 'private', 'fingerprint': 'f',
                                            'channel': list(notify.CHANNELS)[0]}])[0]
    return {'note': note['id'], 'set': set_id, 'attempt': tried['attempt_id'], 'post': post['post']['id']}


def test_a_set(client, stranger, made):
    for reply in (stranger.get('/api/amc/sets/' + made['set']),
                  stranger.post('/api/amc/sets/%s/skip' % made['set'], json={'problem_id': PROBLEM}),
                  stranger.post('/api/amc/sets/%s/finish' % made['set'], json={})):
        assert reply.json()['success'] is False
    mine = client.get('/api/amc/sets/' + made['set']).json()
    assert mine['success'] is True
    assert stranger.get('/api/amc/sets').json()['sets'] == []


def test_answering_inside_someone_elses_set_does_not_join_it(client, stranger, made):
    before = client.get('/api/amc/sets/' + made['set']).json()
    reply = stranger.post('/api/amc/problems/%s/attempt' % PROBLEM, json={'answer': 'A', 'set_id': made['set']}).json()
    assert reply['set_id'] != made['set']
    assert client.get('/api/amc/sets/' + made['set']).json() == before


def test_an_attempts_reason(client, stranger, made):
    reply = stranger.post('/api/amc/attempts/%s/reason' % made['attempt'], json={'reason': 'careless'})
    assert reply.json()['success'] is False


def test_a_post(client, stranger, made):
    changed = {'level': 'AMC 10', 'title': 'taken', 'statement': 'x', 'choices': ['1', '2', '3', '4', '5'], 'answer': 'A'}
    assert stranger.put('/api/amc/posts/' + made['post'], json=changed).json()['success'] is False
    assert stranger.delete('/api/amc/posts/' + made['post']).json()['success'] is False
    assert client.get('/api/amc/posts/' + made['post']).json()['post']['title'] == 'mine'


def test_a_note_on_a_problem(stranger, made):
    for path in ('/api/amc/problems/' + PROBLEM, '/api/amc/review', '/api/amc/search?q=private'):
        assert 'my private note' not in stranger.get(path).text, path


def test_a_review(client, stranger, made):
    before = store.review('tester', PROBLEM)
    stranger.delete('/api/amc/review/' + PROBLEM)
    stranger.post('/api/amc/review/%s/park' % PROBLEM, json={})
    assert store.review('tester', PROBLEM) == before


def test_the_plan(client, stranger, made):
    stranger.delete('/api/amc/plan')
    stranger.put('/api/amc/plan', json={'target': 'AMC 12', 'exam_date': '2027-11-03', 'goal_score': 50, 'hours': 2})
    assert client.get('/api/amc/plan').json()['plan']['goal_score'] == 111


def test_a_notification(client, stranger, made):
    assert stranger.delete('/api/notifications/' + made['note']).json()['success'] is False
    stranger.delete('/api/notifications')
    assert stranger.post('/api/notifications/mark', json={'shown': [made['note']], 'read': True}).json()['shown'] == 0
    mine = client.get('/api/notifications').json()['notifications']
    assert [(n['id'], n.get('read_at')) for n in mine] == [(made['note'], None)]
    assert made['note'] not in stranger.get('/api/notifications').text


def test_an_export(client, stranger, made):
    assert 'my private note' in client.get('/api/settings/export').text
    theirs = stranger.get('/api/settings/export', params={'username': 'tester'}).text
    assert 'my private note' not in theirs and made['set'] not in theirs


def test_resetting_ones_own_account_leaves_the_others(client, stranger, made):
    for scope in ('amc', 'tasks', 'progress', 'content', 'account'):
        stranger.post('/api/settings/reset', json={'scope': scope, 'confirm': 'stranger'})
    assert db.user_named('stranger') is None
    assert client.get('/api/amc/plan').json()['plan']['goal_score'] == 111
    assert client.get('/api/amc/sets/' + made['set']).json()['success'] is True


def test_deleting_needs_ones_own_name(client, stranger, made):
    for typed in ('', 'tester', None):
        reply = stranger.post('/api/settings/reset', json={'scope': 'account', 'confirm': typed}).json()
        assert reply['success'] is False
    assert db.user_named('stranger') and db.user_named('tester')
