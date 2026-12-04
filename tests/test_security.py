"""The basic defences: who may ask, from where, how often, and what a reply says.

One section per defence. Each test is an attack and the refusal it should meet.
"""
import json
import logging
import re
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from backend.config import settings
from backend.database import connection as db
from backend.main import create_app
from backend.middleware import headers, limit, safety, security_log
from backend.routes.auth import safe_next
from backend.tracking import auth
from tests.conftest import PASSWORD, make_account, sign_in

GOOD = 'Correct-Horse-42!'


def sign_up(client, email='new@example.test', password=GOOD):
    return client.post('/api/auth/signup', json={'name': 'New', 'email': email, 'password': password}).json()


# ---------------------------------------------------------------------------
# Another site asking on the reader's behalf
# ---------------------------------------------------------------------------
@pytest.mark.parametrize('origin', ['https://evil.example', 'http://testserver.evil.example', 'null',
                                    'http://evil.example/testserver', 'http://testserver@evil.example',
                                    'http://localhost:5090', 'garbage', '', 'http://[bad'])
def test_a_change_asked_for_by_another_site_is_refused(client, origin):
    reply = client.post('/api/settings', json={'updates': {}}, headers={'Origin': origin})
    assert reply.status_code == 403 and reply.json()['success'] is False


@pytest.mark.parametrize('method', ['POST', 'PUT', 'PATCH', 'DELETE'])
def test_every_kind_of_change_is_covered(client, method):
    assert client.request(method, '/api/amc/plan', headers={'Origin': 'https://evil.example'}).status_code == 403


def test_a_sibling_site_is_another_site(client):
    for where in ('cross-site', 'same-site'):
        assert client.post('/api/logout', headers={'Sec-Fetch-Site': where}).status_code == 403


def test_the_sites_own_pages_still_work(client):
    for said in ({'Origin': 'http://testserver'}, {'Sec-Fetch-Site': 'same-origin'}, {'Sec-Fetch-Site': 'none'}, {}):
        assert client.post('/api/set_theme', json={'theme': 'dark'}, headers=said).json()['success'], said


def test_behind_a_proxy_the_public_address_is_this_site(client, monkeypatch):
    monkeypatch.setenv('APP_BASE_URL', 'https://amc.example/')
    monkeypatch.setenv('SUMMIT_ALLOWED_HOSTS', 'testserver')
    assert client.post('/api/set_theme', json={'theme': 'dark'}, headers={'Origin': 'https://amc.example'}).status_code == 200


def test_reading_is_not_blocked(client):
    """A link from another site has to open."""
    assert client.get('/api/amc/dashboard', headers={'Origin': 'https://evil.example'}).status_code != 403


def test_the_dev_server_is_allowed_only_in_development(monkeypatch, fresh_db):
    said = {'Origin': 'http://localhost:5090'}
    assert TestClient(create_app()).post('/api/logout', headers=said).status_code == 403
    monkeypatch.setenv('SUMMIT_DEV', '1')
    assert TestClient(create_app()).post('/api/logout', headers=said).status_code == 200
    assert TestClient(create_app()).post('/api/logout', headers={'Origin': 'https://evil.example'}).status_code == 403


def test_no_other_site_may_read_a_reply(client, monkeypatch, fresh_db):
    for origin in ('https://evil.example', 'http://localhost:5090'):
        reply = client.get('/api/auth/verify_status', headers={'Origin': origin})
        assert 'access-control-allow-origin' not in reply.headers
    monkeypatch.setenv('SUMMIT_DEV', '1')
    reply = TestClient(create_app()).get('/api/auth/verify_status', headers={'Origin': 'http://localhost:5090'})
    assert reply.headers['access-control-allow-origin'] == 'http://localhost:5090'


# ---------------------------------------------------------------------------
# The host that was named
# ---------------------------------------------------------------------------
def test_a_made_up_host_is_refused(anon):
    for host in ('evil.example', 'testserver.evil.example', ''):
        assert anon.get('/api/auth/providers', headers={'Host': host}).status_code == 400
    assert anon.get('/api/auth/providers', headers={'Host': 'testserver:8000'}).status_code == 200


def test_more_hosts_can_be_named(anon, monkeypatch):
    monkeypatch.setenv('SUMMIT_ALLOWED_HOSTS', 'www.amc.example, [::1]')
    assert anon.get('/api/auth/providers', headers={'Host': 'WWW.amc.example'}).status_code == 200


def test_a_laptop_answers_to_any_host(monkeypatch):
    monkeypatch.setenv('SUMMIT_DEV', '1')
    assert settings.allowed_hosts() == set()


# ---------------------------------------------------------------------------
# What a reply gives away
# ---------------------------------------------------------------------------
def test_a_refused_body_is_never_read_back(anon):
    """It used to carry the input, so a malformed sign-in came back with the password in it."""
    reply = anon.post('/api/login', json={'username': ['x'], 'password': {'secret': 'hunter2-hunter2'}})
    assert reply.status_code == 200 and reply.json()['message'] == 'Invalid request.'
    assert 'hunter2' not in reply.text


def test_the_list_of_endpoints_is_not_public(anon, monkeypatch):
    for path in ('/docs', '/redoc', '/openapi.json'):
        assert 'openapi' not in anon.get(path).text.lower(), path
    monkeypatch.setenv('SUMMIT_DEV', '1')
    assert TestClient(create_app()).get('/openapi.json').status_code == 200


def test_every_kind_of_reply_carries_the_headers(client, anon, monkeypatch):
    """Refusals included: the gate's redirect and the limiter's 429 used to go out bare."""
    monkeypatch.setattr(limit, 'EVERYTHING', limit.Policy(limit=1, seconds=60, message='Too many.'))
    limit.attempts.reset()
    client.get('/api/amc/plan')
    replies = [anon.get('/dashboard', follow_redirects=False), client.get('/api/amc/plan'),
               client.post('/api/logout', headers={'Origin': 'https://evil.example'}),
               anon.get('/', headers={'Host': 'evil.example'}), anon.get('/no-such-page'),
               anon.post('/api/login', content=b'x', headers={'Content-Length': '999999999'})]
    assert [r.status_code for r in replies[:4]] == [303, 429, 403, 400]
    for reply in replies:
        for name, value in headers.STATIC.items():
            assert reply.headers.get(name) == value, (reply.status_code, name)


def test_an_accounts_data_is_not_kept_by_the_browser(client):
    assert client.get('/api/amc/plan').headers['cache-control'] == 'no-store'


def test_exporting_hands_over_no_credentials(client):
    db.save_user({**db.user_named('tester'), 'verify_token': 'the-verify-token'})
    reply = client.get('/api/settings/export')
    assert reply.status_code == 200
    for secret in ('pbkdf2', 'password_hash', 'the-verify-token', 'token_hash'):
        assert secret not in reply.text


def test_no_reply_about_an_account_holds_its_hash(client):
    for path in ('/api/settings', '/api/auth/verify_status', '/api/stats', '/api/background', '/api/notifications'):
        assert 'pbkdf2' not in client.get(path).text, path


@pytest.mark.parametrize('path', [
    '/static/js/../../../.env', '/static/js/%2e%2e/%2e%2e/%2e%2e/.env', '/static/css/..%2f..%2f..%2f.env',
    '/static/js/....//....//.env', '/static/images//etc/passwd', '/static/js/%00', '/../.env', '/.env', '/.git/config',
    '/data/summit.db', '/data/.session_key', '/static/css/..\\..\\.env'])
def test_no_file_outside_the_site_is_served(anon, path):
    reply = anon.get(path)
    assert 'SECRET_KEY' not in reply.text and 'root:' not in reply.text and '[core]' not in reply.text
    assert not reply.content.startswith(b'SQLite format 3')


def test_the_session_cookie_is_locked_down(monkeypatch, fresh_db):
    monkeypatch.delenv('SUMMIT_INSECURE_COOKIES')
    make_account('tester')
    said = TestClient(create_app()).post('/api/login', json={'username': 'tester', 'password': PASSWORD})
    cookie = next(c for c in said.headers.get_list('set-cookie') if c.startswith(settings.SESSION_COOKIE)).lower()
    assert 'httponly' in cookie and 'secure' in cookie and 'samesite=lax' in cookie


def test_a_changed_session_cookie_is_nobody(client):
    good = client.cookies[settings.SESSION_COOKIE]
    client.cookies.clear()
    for bad in (good[:-4] + 'AAAA', 'x' + good, 'eyJ1c2VybmFtZSI6ICJ0ZXN0ZXIifQ==.aaaa.bbbb'):
        said = {'Cookie': '{}={}'.format(settings.SESSION_COOKIE, bad)}
        assert client.get('/api/amc/plan', headers=said).status_code == 401


# ---------------------------------------------------------------------------
# Too much, too fast
# ---------------------------------------------------------------------------
def test_signing_up_is_limited_even_when_it_works(anon, monkeypatch):
    """A sign-up that worked used to clear the budget it had spent."""
    monkeypatch.setattr(limit.LIMITS['/api/auth/signup'], 'limit', 2)
    assert [sign_up(anon, 'a%d@example.test' % i)['success'] for i in range(3)] == [True, True, False]


def test_asking_for_the_confirmation_again_is_limited(anon):
    sign_up(anon)
    asked = [anon.post('/api/auth/resend', json={}).status_code for _ in range(6)]
    assert asked == [200] * 5 + [429]


def test_a_path_with_an_id_is_limited(client, monkeypatch):
    """The limits match a whole path, so every hint was one path with no limit."""
    monkeypatch.setattr(limit.PREFIXES['/api/amc/ai/'], 'limit', 3)
    asked = [client.post('/api/amc/ai/hint/step-10-0%d' % n, json={}).status_code for n in range(1, 6)]
    assert asked == [200, 200, 200, 429, 429]


def test_a_flood_is_cut_off_for_one_account_only(client, stranger, monkeypatch):
    monkeypatch.setattr(limit.EVERYTHING, 'limit', 5)
    limit.attempts.reset()
    assert [client.get('/api/stats').status_code for _ in range(7)] == [200] * 5 + [429] * 2
    assert stranger.get('/api/stats').status_code == 200


def test_an_ordinary_page_is_nowhere_near_the_flood_limit():
    assert limit.EVERYTHING.limit >= 300


class _Asked:
    def __init__(self, forwarded):
        self.headers = {'x-forwarded-for': forwarded} if forwarded else {}
        self.client = type('C', (), {'host': '10.0.0.1'})()


@pytest.mark.parametrize('trust,forwarded,expected', [
    ('', '6.6.6.6', '10.0.0.1'),                         # nothing in front: the header is a lie
    ('1', '6.6.6.6, 203.0.113.9', '203.0.113.9'),        # the proxy wrote the last one
    ('1', '203.0.113.9', '203.0.113.9'),
    ('2', '6.6.6.6, 203.0.113.9, 172.16.0.1', '203.0.113.9'),
    ('2', '203.0.113.9', '203.0.113.9'),
    ('yes', '1.1.1.1, 2.2.2.2', '2.2.2.2'),
    ('1', ' , ', '10.0.0.1'),
    ('nonsense', '6.6.6.6', '10.0.0.1')])
def test_the_address_is_the_one_the_proxy_wrote(monkeypatch, trust, forwarded, expected):
    monkeypatch.setenv('SUMMIT_TRUST_PROXY', trust)
    assert limit.client_ip(_Asked(forwarded)) == expected


def test_a_made_up_address_does_not_buy_more_guesses(anon, monkeypatch):
    monkeypatch.setenv('SUMMIT_TRUST_PROXY', '1')
    codes = [anon.post('/api/login', json={'username': 'u%d' % n, 'password': 'x'},
                       headers={'X-Forwarded-For': '6.6.6.%d, 203.0.113.9' % n}).status_code for n in range(12)]
    assert codes[-1] == 429


# ---------------------------------------------------------------------------
# Too big
# ---------------------------------------------------------------------------
def test_a_huge_body_is_refused(anon, monkeypatch):
    monkeypatch.setattr(safety, 'BODY_LIMIT', 1000)
    assert anon.post('/api/login', json={'username': 'a' * 2000}).status_code == 413
    assert anon.post('/api/login', json={'username': 'a' * 100}).status_code == 200


def test_a_huge_body_that_hides_its_size_is_refused(anon, monkeypatch):
    monkeypatch.setattr(safety, 'BODY_LIMIT', 1000)

    def pieces(count):
        yield b'{"username": "'
        for _ in range(count):
            yield b'a' * 100
        yield b'"}'

    said = {'Content-Type': 'application/json'}
    assert anon.post('/api/login', content=pieces(50), headers=said).status_code == 413
    assert anon.post('/api/login', content=pieces(5), headers=said).status_code == 200


def test_the_import_page_may_send_more():
    assert safety.BIG_BODIES['/api/amc/official/import'] > safety.BODY_LIMIT


@pytest.mark.parametrize('text', ['\x00', 'a\x00b', '\ud800', '\udfff!'])
def test_text_no_database_can_keep_is_refused_in_words(client, text):
    for body in ({'username': text}, {text: 1}, {'a': [{'b': text}]}):
        reply = client.post('/api/login', content=json.dumps(body), headers={'Content-Type': 'application/json'})
        assert reply.status_code == 200 and 'cannot be saved' in reply.json()['message']


def test_ordinary_text_is_not(client):
    for text in ('π ≤ 4', '🦊', '\\u0000 in LaTeX', '\\\\ud800'):
        assert 'cannot be saved' not in client.post('/api/login', json={'username': text}).text


# ---------------------------------------------------------------------------
# Passwords and accounts
# ---------------------------------------------------------------------------
@pytest.mark.parametrize('password', ['Password1!', 'P@ssw0rd1!', 'Qwerty123!', 'Welcome2026!', 'Letmein1#',
                                      'Iloveyou1!', 'Abcdefg1!', 'Mathcounts1!'])
def test_a_password_everyone_tries_first_is_refused(anon, password):
    assert auth.password_problem(password) == auth.COMMON_PASSWORD
    assert sign_up(anon, password=password)['field'] == 'password'


@pytest.mark.parametrize('password', [GOOD, 'Testpass123!', 'Triangle-Orchard7', 'Pass the 2 pi!X', 'Welcome-to-the-Jungle9'])
def test_a_good_one_is_not(password):
    assert auth.password_problem(password) is None


def test_a_wrong_name_takes_as_long_as_a_wrong_password(fresh_db, monkeypatch):
    """Otherwise the quick answers say which names have accounts."""
    make_account('tester')
    hashed = []
    real = auth.check_password_hash
    monkeypatch.setattr(auth, 'check_password_hash', lambda *a: hashed.append(1) or real(*a))
    for user in (None, {'username': 'g', 'password_hash': ''}, db.user_named('tester')):
        hashed.clear()
        assert auth.check_sign_in(user, 'wrong') is False
        assert len(hashed) == 1
    assert auth.check_sign_in(db.user_named('tester'), PASSWORD) is True


def test_a_very_long_password_is_cut_before_it_is_hashed(fresh_db, monkeypatch):
    make_account('tester')
    seen = []
    monkeypatch.setattr(auth, 'check_password_hash', lambda stored, given: seen.append(len(given)) or False)
    auth.check_sign_in(db.user_named('tester'), 'x' * 2_000_000)
    assert seen[0] <= auth.PASSWORD['max_length'] + 1


@pytest.mark.parametrize('name', ['../../etc', 'a b', '<script>', 'x' * 40, 'ab', 'né', "a'--"])
def test_the_older_sign_up_holds_names_to_the_same_rule(anon, name):
    reply = anon.post('/api/signup', json={'username': name, 'password': GOOD}).json()
    assert reply['success'] is False and reply['field'] == 'username'


def test_a_confirmation_link_stops_working_after_a_week(anon):
    sign_up(anon)
    user = db.users()[-1]
    later = datetime.now() + auth.VERIFY_TTL + timedelta(minutes=1)
    assert auth.consume_verify_token(user['verify_token'], now=later) is None
    assert auth.consume_verify_token(user['verify_token'])['username'] == user['username']
    assert auth.consume_verify_token(user['verify_token']) is None, 'it works once'


def test_a_confirmation_link_with_no_date_does_not_work(anon):
    sign_up(anon)
    user = db.users()[-1]
    db.save_user({**user, 'verify_sent_at': None})
    assert auth.consume_verify_token(user['verify_token']) is None


@pytest.mark.parametrize('token', ['', None, 'x', 'x' * 5000, 'None', 'é'])
def test_a_made_up_link_confirms_nobody(anon, token):
    sign_up(anon)
    assert auth.consume_verify_token(token) is None


def test_links_are_not_written_to_a_deployments_log(anon, capsys):
    sign_up(anon)
    anon.post('/api/auth/forgot', json={'email': 'new@example.test'})
    said = capsys.readouterr().out
    assert '/verify/' not in said and '/reset/' not in said


# ---------------------------------------------------------------------------
# Sessions
# ---------------------------------------------------------------------------
def _session(client):
    import base64
    return json.loads(base64.b64decode(client.cookies[settings.SESSION_COOKIE].split('.')[0] + '=='))


def test_signing_out_leaves_nothing_behind(client):
    assert _session(client)['username'] == 'tester'
    client.post('/api/logout')
    assert settings.SESSION_COOKIE not in client.cookies
    assert client.get('/api/amc/plan').status_code == 401


def test_signing_in_starts_afresh(anon):
    """A reset link opened by whoever used this browser before must not carry over."""
    make_account('tester')
    token = auth.new_reset_token(db.user_named('tester'))
    anon.get('/reset/' + token, follow_redirects=False)
    assert 'reset_token' in _session(anon)
    make_account('other')
    anon.post('/api/login', json={'username': 'other', 'password': PASSWORD})
    assert set(_session(anon)) == {'username', 'uid', 'signed_in_at'}


def test_a_name_taken_over_does_not_open_the_new_account(app, client):
    """Delete an account, let someone else take its name: the old session is nobody's."""
    db.delete_row('users', db.user_named('tester')['id'])
    make_account('tester')
    assert client.get('/api/amc/plan').status_code == 401


def test_an_ended_session_is_ended_everywhere(app, client):
    """These read the name straight from the session, so a reset did not end them."""
    user = db.user_named('tester')
    db.save_user({**user, 'password_changed_at': '2999-01-01T00:00:00', 'email_verified': False})
    assert client.get('/api/auth/verify_status').json()['signed_in'] is False
    other = sign_in(app, 'tester')
    assert other.post('/api/set_theme', json={'theme': 'dark'}).json()['persisted'] is False
    assert db.user_named('tester')['theme'] == 'light'
    third = sign_in(app, 'tester')
    assert third.post('/api/auth/resend', json={}).json()['success'] is False


# ---------------------------------------------------------------------------
# Where a link may send someone
# ---------------------------------------------------------------------------
BAD_PLACES = ['https://evil.example', '//evil.example', '/\\evil.example', '\\\\evil.example', '/\t/evil.example',
              '/\n/evil.example', 'evil.example', 'javascript:alert(1)', '/' + 'a' * 600]


@pytest.mark.parametrize('place', BAD_PLACES)
def test_never_to_another_site(place):
    assert safe_next(place) == ''


def test_but_to_a_page_here():
    assert safe_next('/study-plan?week=2') == '/study-plan?week=2'


@pytest.fixture
def google(monkeypatch):
    monkeypatch.setenv('GOOGLE_CLIENT_ID', 'id')
    monkeypatch.setenv('GOOGLE_CLIENT_SECRET', 'secret')
    info = {'email': 'g@example.test', 'email_verified': True, 'name': 'G'}
    monkeypatch.setattr(auth, 'google_profile', lambda code, request: info)
    return info


def _through_google(client, nxt=''):
    start = client.get('/auth/google', params={'next': nxt}, follow_redirects=False)
    state = parse_qs(urlsplit(start.headers['location']).query)['state'][0]
    return client.get('/auth/google/callback', params={'state': state, 'code': 'c'}, follow_redirects=False)


@pytest.mark.parametrize('place', BAD_PLACES)
def test_google_sign_in_never_lands_on_another_site(anon, google, place):
    make_account('g')
    assert _through_google(anon, place).headers['location'] == '/'


def test_google_sign_in_lands_where_it_was_headed(anon, google):
    make_account('g')
    assert _through_google(anon, '/study-plan').headers['location'] == '/study-plan'


def test_google_sign_in_needs_the_state_this_browser_was_given(anon, google):
    make_account('g')
    anon.get('/auth/google', follow_redirects=False)
    for state in ('', 'guess', 'é'):
        said = anon.get('/auth/google/callback', params={'state': state, 'code': 'c'}, follow_redirects=False)
        assert 'oauth=state' in said.headers['location']
    assert anon.get('/api/amc/plan').status_code == 401


def test_google_takes_back_an_address_someone_else_signed_up_with(app, anon, google):
    """A squatter signs up with your address and waits. Their password and their
    open session must both stop working the moment you prove it is yours."""
    squatter = TestClient(app)
    assert sign_up(squatter, 'g@example.test')['success']
    assert squatter.get('/api/amc/plan').status_code == 200
    _through_google(anon)
    assert anon.get('/api/amc/plan').status_code == 200
    assert squatter.get('/api/amc/plan').status_code == 401
    assert squatter.post('/api/login', json={'username': 'g@example.test', 'password': GOOD}).json()['success'] is False


def test_google_leaves_a_confirmed_account_its_password(app, anon, google):
    make_account('g')
    _through_google(anon)
    sign_in(app, 'g')


def test_a_link_to_the_sign_in_page_cannot_be_given_extra_settings(anon, google):
    said = _through_google(anon, '/x&oauth=evil#y').headers['location']
    assert parse_qs(urlsplit(said).query)['next'] == ['/x&oauth=evil#y']


# ---------------------------------------------------------------------------
# The security log
# ---------------------------------------------------------------------------
def test_what_is_worth_noticing_is_logged_and_no_secret_is(anon, caplog):
    make_account('tester')
    with caplog.at_level(logging.WARNING, logger='summit.security'):
        anon.post('/api/login', json={'username': 'tester', 'password': 'my-wrong-password'})
        anon.post('/api/login', json={'username': 'my-actual-password', 'password': 'x'})
        anon.post('/api/auth/forgot', json={'email': 'tester@example.test'})
        anon.post('/api/logout', headers={'Origin': 'https://evil.example'})
    for event in ('sign_in_failed', 'reset_asked', 'cross_site_refused'):
        assert event in caplog.text
    assert 'my-wrong-password' not in caplog.text and 'my-actual-password' not in caplog.text
    assert 'account="tester"' in caplog.text


def test_a_log_line_cannot_be_forged(caplog):
    with caplog.at_level(logging.WARNING, logger='summit.security'):
        security_log.note('x', path='a\nevent=sign_in ip=1.1.1.1 account="root"', token='abc123')
    assert len(caplog.records) == 1
    line = caplog.records[0].getMessage()
    assert '\n' not in line and 'abc123' not in line and line.count('"') == 2


# ---------------------------------------------------------------------------
# What a deployment must set
# ---------------------------------------------------------------------------
@pytest.mark.parametrize('key', list(settings.PUBLISHED_KEYS) + ['x', 'a' * (settings.KEY_LENGTH - 1)])
def test_a_key_anyone_could_guess_does_not_start(monkeypatch, key):
    monkeypatch.setenv('SECRET_KEY', key)
    with pytest.raises(settings.Misconfigured, match='too easy to guess'):
        create_app()


def test_the_example_env_key_is_one_of_those_refused():
    import os
    text = open(os.path.join(settings.ROOT_DIR, '.env.example')).read()
    assert re.search(r'^SECRET_KEY=(.*)$', text, re.M).group(1) in settings.PUBLISHED_KEYS
