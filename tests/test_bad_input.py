"""Bad input to every endpoint: refused in words, never a crash.

Walks `app.routes`, so an endpoint added later is covered the day it is
written. Each one is sent bodies, path ids and query values no honest page
would send. What it may not do is raise (a 500), or let the input change what
a query means.
"""
import json

import pytest
from fastapi.testclient import TestClient

from tests.conftest import make_account, sign_in

#: Values sent where an id, a word or a number was expected.
NASTY = ["' OR '1'='1", '"; DROP TABLE users; --', '../../../etc/passwd', '%00', '\x00', '‮', '🦊' * 50,
         'A' * 5000, '-1', '99999999999999999999', 'NaN', '1e999', '{{7*7}}', '<script>alert(1)</script>']

#: Whole bodies, whatever the endpoint wanted.
BODIES = [b'', b'{', b'[]', b'null', b'"text"', b'12', b'{"a":' + b'[' * 500 + b']' * 500 + b'}', b'\xff\xfe\x00',
          b'{"x": NaN}', b'{}']

#: Not asked here: these talk to Google, or end the session every other request needs.
SKIP = {'/api/logout', '/auth/google', '/auth/google/callback', '/api/settings/reset'}


def routes(app, methods=('GET', 'POST', 'PUT', 'DELETE', 'PATCH')):
    out = []
    for route in app.routes:
        path = getattr(route, 'path', '')
        if getattr(route, 'dependant', None) is None or path in SKIP:
            continue
        for method in sorted((getattr(route, 'methods', None) or set()) & set(methods)):
            out.append((method, path, route))
    return out


def fill(path, value):
    from urllib.parse import quote
    out = path
    while '{' in out:
        start, end = out.index('{'), out.index('}')
        out = out[:start] + quote(value, safe='') + out[end + 1:]
    return out


def _fields(route):
    """Every body field the endpoint declares."""
    names = []
    for param in route.dependant.body_params:
        model = getattr(param, 'type_', None) or param.field_info.annotation
        names += list(getattr(model, 'model_fields', {}) or {})
    return names


@pytest.fixture
def account(app):
    """Signed in, and a crash comes back as a 500 rather than out of the test client."""
    make_account('fuzzed')
    signed = sign_in(app, 'fuzzed')
    quiet = TestClient(app, raise_server_exceptions=False)
    quiet.cookies.update(signed.cookies)
    quiet.put('/api/amc/plan', json={'target': 'AMC 10', 'exam_date': '2030-01-01', 'goal_score': 100, 'hours': 5})
    return quiet


@pytest.fixture(autouse=True)
def _no_limits(monkeypatch):
    """The budgets would answer 429 before the endpoint saw anything."""
    from backend.middleware import limit
    monkeypatch.setattr(limit, 'LIMITS', {})
    monkeypatch.setattr(limit, 'PREFIXES', {})
    monkeypatch.setattr(limit, 'EVERYTHING', None)


def test_a_body_of_the_wrong_shape_never_crashes(app, account):
    broke = []
    for method, path, _ in routes(app, ('POST', 'PUT', 'PATCH', 'DELETE')):
        for body in BODIES:
            reply = account.request(method, fill(path, 'step-10-04'), content=body,
                                    headers={'Content-Type': 'application/json'})
            if reply.status_code >= 500:
                broke.append((method, path, body[:20]))
    assert not broke, broke


def test_a_field_of_the_wrong_kind_never_crashes(app, account):
    broke = []
    for method, path, route in routes(app, ('POST', 'PUT', 'PATCH')):
        fields = _fields(route)
        for value in NASTY + [None, True, -1, 10 ** 30, 1e308, [], [[]], {}, {'a': {'b': []}}, [None], ['x'] * 50]:
            body = {name: value for name in fields}
            reply = account.request(method, fill(path, 'step-10-04'),
                                    content=json.dumps(body), headers={'Content-Type': 'application/json'})
            if reply.status_code >= 500:
                broke.append((method, path, repr(value)[:30]))
    assert not broke, broke


def test_a_single_bad_field_among_good_ones_never_crashes(app, account):
    """One field at a time, so a check on another field cannot hide it."""
    good = {'target': 'AMC 10', 'exam_date': '2030-01-01', 'goal_score': 100, 'hours': 5, 'level': 'AMC 10',
            'kind': 'practice', 'topic': 'circles', 'mode': 'timed', 'problems': ['step-10-04'], 'answer': 'A',
            'seconds': 10, 'date': '2029-12-31', 'action': 'more', 'key': 'review', 'done': True, 'score': 90,
            'note': 'x', 'reason': '', 'answers': {'1': 'A'}, 'used': 1, 'flags': [1], 'block': 'x', 'index': 0,
            'title': 't', 'statement': 's', 'choices': ['1', '2', '3', '4', '5'], 'solution': 's', 'theme': 'dark',
            'problem_id': 'step-10-04', 'number': 1, 'save': False, 'text': '', 'details': {}}
    broke = []
    for method, path, route in routes(app, ('POST', 'PUT', 'PATCH')):
        fields = _fields(route)
        base = {name: good[name] for name in fields if name in good}
        for name in fields:
            for value in ['\x00', 'A' * 5000, '99999999999999999999', -1, 10 ** 30, 1e308, None, [], {}, [None], [{}],
                          {'a': 1}, {'99': 'A'}, {'x': None}, '9999-99-99', '0001-01-01', '9999-12-31']:
                reply = account.request(method, fill(path, 'step-10-04'), content=json.dumps({**base, name: value}),
                                        headers={'Content-Type': 'application/json'})
                if reply.status_code >= 500:
                    broke.append((method, path, name, repr(value)[:30]))
    assert not broke, broke


def test_a_bad_id_or_query_never_crashes(app, account):
    broke = []
    for method, path, route in routes(app):
        query = [p.alias for p in route.dependant.query_params]
        for value in NASTY:
            if '{' in path:
                reply = account.request(method, fill(path, value), json={})
                if reply.status_code >= 500:
                    broke.append((method, path, 'path', value[:20]))
            for name in query:
                reply = account.request(method, fill(path, 'step-10-04'), params={name: value}, json={})
                if reply.status_code >= 500:
                    broke.append((method, path, name, value[:20]))
    assert not broke, broke


def test_the_accounts_are_all_still_there_afterwards(app, account):
    """What an injection that worked would have changed."""
    from backend.database import connection as db
    before = len(db.users())
    for value in NASTY:
        account.get('/api/amc/search', params={'q': value})
        account.get('/api/amc/problems', params={'topic': value, 'level': value, 'status': value})
        account.post('/api/login', json={'username': value, 'password': value})
    assert len(db.users()) == before
