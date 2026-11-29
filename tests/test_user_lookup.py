"""Finding the signed-in account reads one row, not the users table.

Every signed-in request used to load every account (password hashes and all)
and scan them in Python for its own, so each API call cost more with every
sign-up. `db.user_named` reads the one row through the `lower(username)`
index, and must hand back exactly what the scan did.
"""
import pytest

from backend.database import connection as db
from backend.tracking.auth import find_user
from tests.conftest import make_account


def test_the_same_row_the_scan_found(fresh_db):
    make_account('Alpha')
    make_account('beta')
    for name in ('Alpha', 'alpha', 'ALPHA', 'beta', 'Beta'):
        assert db.user_named(name) == find_user(db.users(), username=name)
    # NULL columns are left out, as read_table leaves them out.
    assert 'verify_token' not in db.user_named('Alpha')


@pytest.mark.parametrize('name', ['', None, 'nobody', 'Alph', 'Alpha%', 'Alpha_'])
def test_no_one_else(fresh_db, name):
    make_account('Alpha')
    assert db.user_named(name) is None


def test_the_index_is_there(fresh_db):
    db.users()                                   # builds the database
    con = db.connect()
    try:
        names = {r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'users'")}
    finally:
        con.close()
    assert 'users_username_lower_idx' in names


def test_signed_in_requests_never_read_every_account(client, monkeypatch):
    def everyone():
        raise AssertionError('read the whole users table')
    monkeypatch.setattr(db, 'users', everyone)
    for path in ('/api/stats', '/api/settings', '/api/notifications',
                 '/api/auth/verify_status', '/api/amc/dashboard'):
        reply = client.get(path)
        assert reply.status_code == 200, (path, reply.text[:200])
    assert client.post('/api/notifications').json()['success']
    assert client.post('/api/set_theme', json={'theme': 'dark'}).json()['persisted']
