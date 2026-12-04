"""What happens when something goes wrong: a crash, a busy database, a damaged
row, a half-finished rename, a lost database.
"""
import json
import logging
import os
import sqlite3
import stat
import subprocess
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from backend.amc import create, engine, official, posts, store
from backend.config import settings
from backend.database import backup
from backend.database import connection as db
from backend.main import create_app
from backend.middleware import safety
from backend.tracking import auth
from tests.conftest import _TEST_PG, make_account, sign_in

sqlite_only = pytest.mark.skipif(bool(_TEST_PG), reason='about the SQLite file')


def run(sql, params=()):
    con = db.connect()
    try:
        with con:
            return con.execute(sql, params).fetchall() if sql.lstrip().startswith('SELECT') else con.execute(sql, params)
    finally:
        con.close()


# ---------------------------------------------------------------------------
# A crash
# ---------------------------------------------------------------------------
def break_with(monkeypatch, error):
    def broken(*args, **kwargs):
        raise error
    monkeypatch.setattr(store, 'plan', broken)


def test_a_crash_is_answered_in_the_apps_own_shape(client, monkeypatch, caplog):
    break_with(monkeypatch, RuntimeError('secret detail at /Users/someone/app.py'))
    with caplog.at_level(logging.ERROR, logger='summit.errors'):
        reply = client.get('/api/amc/plan')
    said = reply.json()
    assert reply.status_code == 500 and said['success'] is False
    assert 'secret detail' not in reply.text and 'Traceback' not in reply.text
    # The same id in both places, so a report can be matched to the log.
    assert said['error_id'] in said['message'] and said['error_id'] in caplog.text
    assert 'secret detail' in caplog.text


def test_a_crash_does_not_stop_the_next_request(client, monkeypatch):
    with monkeypatch.context() as patched:
        break_with(patched, RuntimeError('x'))
        assert client.get('/api/amc/plan').status_code == 500
    assert client.get('/api/amc/plan').status_code == 200


@pytest.mark.parametrize('error', [sqlite3.OperationalError('database is locked'),
                                   sqlite3.OperationalError('unable to open database file'),
                                   sqlite3.OperationalError('database or disk is full')])
def test_a_busy_database_says_try_again(client, monkeypatch, error):
    break_with(monkeypatch, error)
    reply = client.get('/api/amc/plan')
    assert reply.status_code == 503 and reply.json()['busy'] is True
    assert reply.headers['retry-after']


def test_a_mistake_in_a_query_is_not_called_busy(client, monkeypatch):
    break_with(monkeypatch, sqlite3.OperationalError('no such column: nope'))
    assert client.get('/api/amc/plan').status_code == 500


def test_a_lost_postgres_connection_is_busy_and_a_bad_query_is_not():
    import psycopg
    from psycopg_pool import PoolTimeout

    def mapped(cause):
        try:
            try:
                raise cause
            except type(cause) as error:
                raise sqlite3.OperationalError(str(error)) from error
        except sqlite3.OperationalError as error:
            return safety.database_is_down(error)

    assert mapped(psycopg.OperationalError('server closed the connection'))
    assert mapped(psycopg.errors.AdminShutdown('terminating connection'))
    assert safety.database_is_down(PoolTimeout('no connection in 30 sec'))
    assert not mapped(psycopg.errors.UndefinedColumn('column does not exist'))
    assert not safety.database_is_down(ValueError('x'))


def test_a_missing_endpoint_answers_in_the_apps_own_shape(client):
    for reply in (client.get('/api/no/such/thing'), client.delete('/api/login'), client.get('/api/logout')):
        assert reply.status_code in (404, 405) and reply.json()['success'] is False


# ---------------------------------------------------------------------------
# The health check
# ---------------------------------------------------------------------------
def test_the_health_check(anon, monkeypatch):
    reply = anon.get('/api/health')
    assert reply.status_code == 200 and reply.json() == {'success': True, 'status': 'up'}
    # A load balancer asks by address rather than by name.
    assert anon.get('/api/health', headers={'Host': '10.0.0.7'}).status_code == 200

    def down():
        raise sqlite3.OperationalError('could not connect to 10.1.2.3 as user summit')
    monkeypatch.setattr(db, 'connect', down)
    reply = anon.get('/api/health')
    assert reply.status_code == 503 and '10.1.2.3' not in reply.text


# ---------------------------------------------------------------------------
# Damaged rows
# ---------------------------------------------------------------------------
DAMAGE = ['', '{', 'null', '[]', '"text"', '12', '{"days": 5, "off": 5}', '{"days": {"2026-12-07": 5}, "off": [1, null]}',
          '{"days": [], "off": {}}', '{"days": {"2026-12-07": [null, 3, {}, "x"]}}']


@pytest.fixture
def plan(client):
    reply = client.put('/api/amc/plan', json={
        'target': 'AMC 10', 'exam_date': (date.today() + timedelta(days=90)).isoformat(), 'goal_score': 110, 'hours': 5})
    assert reply.json()['success']
    return client


@pytest.mark.parametrize('text', DAMAGE)
def test_a_damaged_layout_does_not_take_the_plan_down(plan, text):
    monday = date.today() - timedelta(days=date.today().weekday())
    for week in (monday.isoformat(), 'not a date'):
        run('INSERT INTO amc_plan_layouts (user_id, week, layout, updated_at) VALUES (?, ?, ?, ?)',
            ('tester', week, text, '2026-12-01'))
    reply = plan.get('/api/amc/plan').json()
    assert reply['success'] and reply['weeks']


@pytest.mark.parametrize('text', DAMAGE)
@pytest.mark.parametrize('column', ['checks', 'details', 'coach'])
def test_a_damaged_plan_still_opens(plan, column, text):
    run('UPDATE amc_plans SET {} = ?'.format(column), (text,))
    for path in ('/api/amc/plan', '/api/amc/dashboard', '/api/amc/insights'):
        assert plan.get(path).json()['success'], path


@pytest.mark.parametrize('text', ['{', '[]', 'null', '5', '{"1": null}'])
def test_a_damaged_mock_still_opens(client, text):
    run('INSERT INTO amc_mocks (id, user_id, contest_id, kind, answers, score, correct, wrong, blank, seconds, note, at) '
        "VALUES ('m', 'tester', 'amc10-2020-a', 'logged', ?, 90, 15, 5, 5, 0, '', '2026-12-01T00:00:00')", (text,))
    for path in ('/api/amc/dashboard', '/api/amc/contests', '/api/amc/score-plan', '/api/amc/mocks/m'):
        assert client.get(path).status_code == 200, path


def test_a_damaged_shared_row_is_skipped_and_the_rest_are_served(client):
    good = client.post('/api/amc/posts', json={
        'level': 'AMC 10', 'title': 'fine', 'statement': 'What is 1 + 1?', 'choices': ['1', '2', '3', '4', '5'],
        'answer': 'B', 'solution': 'Count.'}).json()['post']['id']
    for n, (choices, problems) in enumerate([('{', None), ('[]', '{'), (None, '[{}]'), (None, '5')]):
        run('INSERT INTO amc_posts (id, author, level, title, statement, choices, answer, solution, created_at, updated_at, '
            "kind, problems) VALUES (?, 'x', 'AMC 10', 't', 's', ?, 'A', '', '2026-12-01', '2026-12-01', ?, ?)",
            ('bad%d' % n, choices, 'test' if problems else 'problem', problems))
    run('INSERT INTO amc_official (contest_id, number, statement, choices, answer, imported_by, imported_at, topic) '
        "VALUES ((SELECT ?), 1, 's', '{', 'A', 'x', '2026-12-01', 'circles')", ('amc10-2020-a',))
    official.forget()
    create.forget()
    ids = [p['id'] for p in client.get('/api/amc/posts').json()['posts']]
    assert good in ids and 'bad0' not in ids
    assert client.get('/api/amc/posts/bad0').json()['success'] is False
    for path in ('/api/amc/problems', '/api/amc/contests', '/api/amc/dashboard'):
        assert client.get(path).json()['success'], path
    assert official.all_problems() == []


def test_every_set_stays_on_the_plan_whatever_was_saved(plan):
    """A layout that names sets the plan no longer deals changes nothing."""
    days = [{'date': '2026-12-07', 'blocks': [{'id': 'a'}, {'id': 'b'}], 'edit': None},
            {'date': '2026-12-08', 'blocks': [{'id': 'c'}], 'edit': None}]
    engine.arrange(days, store._layout({'days': {'2026-12-07': ['zz', 'b', 'b'], '2030-01-01': ['a']}, 'off': ['yy']}))
    assert [[b['id'] for b in d['blocks']] for d in days] == [['b', 'a'], ['c']]


# ---------------------------------------------------------------------------
# Choosing a new username
# ---------------------------------------------------------------------------
def test_a_rename_takes_everything_the_account_owns(app, plan):
    plan.post('/api/amc/problems/step-10-04/attempt', json={'answer': 'A'})
    plan.post('/api/amc/posts', json={'level': 'AMC 10', 'title': 'mine', 'statement': 'What is 1 + 1?',
                                      'choices': ['1', '2', '3', '4', '5'], 'answer': 'B', 'solution': 'x'})
    con = db.connect()
    columns = db.columns_named(con, auth.OWNER_COLUMNS)
    con.close()

    def owned(name):
        return {'{}.{}'.format(t, c): run('SELECT count(*) FROM "{}" WHERE "{}" = ?'.format(t, c), (name,))[0][0]
                for t, c in columns}

    before, account = owned('tester'), db.user_named('tester')
    assert before['amc_attempts.user_id'] and before['amc_plans.user_id'] and before['amc_posts.author']

    reply = plan.post('/api/auth/complete_profile', json={'username': 'renamed', 'theme': 'dark', 'daily_goal': 50}).json()
    assert reply['success'], reply
    assert owned('renamed') == before and not any(owned('tester').values())
    after = db.user_named('renamed')
    same = ('id', 'email', 'password_hash', 'xp', 'level', 'created_at')
    assert {k: after.get(k) for k in same} == {k: account.get(k) for k in same}
    assert db.user_named('tester') is None and len([u for u in db.users() if u['id'] == account['id']]) == 1
    # Still signed in, under the new name, with the plan.
    assert plan.get('/api/amc/plan').json()['plan']['goal_score'] == 110
    sign_in(app, 'renamed')


@sqlite_only
def test_a_rename_breaks_no_links_between_tables(plan):
    auth.rename_user('tester', 'renamed')
    con = sqlite3.connect(db.DB_PATH)
    assert con.execute('PRAGMA foreign_key_check').fetchall() == []
    con.close()


def test_a_rename_that_fails_changes_nothing(plan, monkeypatch):
    """Halfway through is the one outcome that loses work."""
    make_account('taken')
    with pytest.raises(sqlite3.IntegrityError):
        auth.rename_user('tester', 'taken')
    with pytest.raises(LookupError):
        auth.rename_user('nobody', 'someone')
    monkeypatch.setattr(db, 'columns_named', lambda con, names: [('amc_plans', 'user_id'), ('no_such_table', 'user_id')])
    with pytest.raises(sqlite3.OperationalError):
        auth.rename_user('tester', 'renamed')
    assert db.user_named('renamed') is None and len(db.users()) == len({u['id'] for u in db.users()})
    assert plan.get('/api/amc/plan').json()['plan']['goal_score'] == 110


def test_every_table_that_names_an_account_is_one_a_rename_moves(fresh_db):
    con = db.connect()
    moved = {t for t, _ in db.columns_named(con, auth.OWNER_COLUMNS)}
    if not _TEST_PG:
        keyed = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
                 if any(f[2] == 'users' for f in con.execute('PRAGMA foreign_key_list("{}")'.format(r[0])))}
        assert keyed <= moved
    con.close()
    assert {'amc_attempts', 'amc_plans', 'amc_plan_layouts', 'amc_posts', 'amc_official', 'notifications'} <= moved


# ---------------------------------------------------------------------------
# Connections are given back
# ---------------------------------------------------------------------------
def test_a_postgres_connection_is_counted_back_even_if_returning_it_fails(monkeypatch):
    from backend.database import pg

    class Pool:
        def getconn(self):
            return type('C', (), {'info': type('I', (), {
                'transaction_status': pg.psycopg.pq.TransactionStatus.IDLE})()})()

        def putconn(self, conn):
            raise RuntimeError('pool is closing')

    monkeypatch.setattr(pg, '_pool', lambda url: Pool())
    monkeypatch.setattr(pg._held, 'count', 0, raising=False)
    con = pg.Connection('postgresql://x')
    with pytest.raises(RuntimeError):
        con.close()
    assert pg._held.count == 0
    con.close()                              # a second close is nothing


# ---------------------------------------------------------------------------
# Backups
# ---------------------------------------------------------------------------
@pytest.fixture
def copies(tmp_path, monkeypatch):
    where = tmp_path / 'copies'
    monkeypatch.setenv('SUMMIT_BACKUP_DIR', str(where))
    return where


def names(where):
    return sorted(os.listdir(where)) if os.path.isdir(where) else []


@sqlite_only
def test_a_backup_holds_the_data_and_only_its_owner_can_read_it(client, copies):
    path = backup.daily(date(2026, 12, 3))
    assert names(copies) == ['auto-2026-12-03.db']
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    con = sqlite3.connect(path)
    assert con.execute("SELECT count(*) FROM users WHERE username = 'tester'").fetchone()[0] == 1
    con.close()


@sqlite_only
def test_one_a_day_and_the_last_seven_are_kept(client, copies):
    copies.mkdir()
    for mine in ('by-hand.db', 'amc-Alpha-2026-11-22.sql', 'auto-notes.txt', 'auto-2026-01-01.db.txt'):
        (copies / mine).write_text('mine')
    for n in range(10):
        day = date(2026, 12, 1) + timedelta(days=n)
        assert backup.daily(day)
        assert backup.daily(day) is None
    kept = [n for n in names(copies) if backup.NAME.match(n)]
    assert kept == ['auto-2026-12-%02d.db' % n for n in range(4, 11)]
    for mine in ('by-hand.db', 'amc-Alpha-2026-11-22.sql', 'auto-notes.txt', 'auto-2026-01-01.db.txt'):
        assert (copies / mine).read_text() == 'mine'


@sqlite_only
def test_a_backup_that_fails_leaves_the_good_ones_alone(client, copies, monkeypatch):
    for n in range(8):
        (copies / 'x').parent.mkdir(exist_ok=True)
        (copies / ('auto-2026-11-%02d.db' % (n + 1))).write_text('old')
    before = names(copies)
    monkeypatch.setattr(backup, 'check', lambda path: (_ for _ in ()).throw(backup.BackupFailed('damaged')))
    with pytest.raises(backup.BackupFailed):
        backup.daily(date(2026, 12, 3))
    assert names(copies) == before, 'nothing deleted and no half-written file left'


@sqlite_only
def test_a_damaged_copy_is_noticed(client, copies):
    path = backup.daily()
    with open(path, 'r+b') as handle:
        handle.seek(4096)
        handle.write(os.urandom(20000))
    with pytest.raises(backup.BackupFailed):
        backup.check(path)
    empty = copies / 'empty.db'
    empty.write_bytes(b'')
    with pytest.raises(backup.BackupFailed):
        backup.check(str(empty))


@sqlite_only
def test_putting_a_backup_back(client, copies, monkeypatch, capsys):
    from scripts import restore_backup
    path = backup.daily(date(2026, 12, 3))
    make_account('later')
    run("DELETE FROM users WHERE username = 'tester'")
    name = os.path.basename(path)

    assert restore_backup.main([]) == 0 and name in capsys.readouterr().out
    assert restore_backup.main([name]) == 1 and db.user_named('tester') is None, 'nothing without --yes'
    assert restore_backup.main(['no-such.db', '--yes']) == 1
    assert restore_backup.main([name, '--yes']) == 0
    assert db.user_named('tester') and db.user_named('later') is None
    # What it replaced was kept, and can be put back the same way.
    kept = [n for n in names(copies) if n.startswith('before-restore-')]
    assert len(kept) == 1 and restore_backup.main([kept[0], '--yes']) == 0
    assert db.user_named('later')


@sqlite_only
@pytest.mark.parametrize('damage', ['gone', 'empty', 'garbage', 'half'])
def test_a_lost_or_damaged_database_is_what_a_backup_is_for(client, copies, damage):
    from scripts import restore_backup
    path = backup.daily()
    for ending in ('-wal', '-shm'):
        if os.path.exists(db.DB_PATH + ending):
            os.remove(db.DB_PATH + ending)
    if damage == 'gone':
        os.remove(db.DB_PATH)
    else:
        whole = open(db.DB_PATH, 'rb').read()
        with open(db.DB_PATH, 'wb') as handle:
            handle.write({'empty': b'', 'garbage': b'not a database' * 5000, 'half': whole[:len(whole) // 2]}[damage])
    assert restore_backup.main([path, '--yes']) == 0
    assert db.user_named('tester')
    backup.check(db.DB_PATH)
    # Whatever was there is kept, in case some of it can be saved.
    kept = [n for n in names(copies) if n.startswith('before-restore-')]
    assert bool(kept) == (damage in ('garbage', 'half'))


@pytest.mark.skipif(not _TEST_PG, reason='about Postgres')
def test_an_emptied_postgres_database_is_put_back(client, copies):
    import psycopg
    from backend.database import pg
    from scripts import restore_backup
    path = backup.daily()
    pg.close_pools()
    with psycopg.connect(_TEST_PG, autocommit=True) as wipe:
        wipe.execute('DROP SCHEMA public CASCADE')
        wipe.execute('CREATE SCHEMA public')
    assert restore_backup.main([path, '--yes']) == 0
    assert db.user_named('tester')
    assert restore_backup.main([path, '--yes']) == 0, 'and over a full one'
    assert len([n for n in names(copies) if n.startswith('before-restore-')]) == 1


@sqlite_only
def test_a_bad_backup_is_never_put_back(client, copies):
    from scripts import restore_backup
    copies.mkdir()
    (copies / 'bad.db').write_text('not a database')
    assert restore_backup.main(['bad.db', '--yes']) == 1
    assert db.user_named('tester')


def test_the_password_is_never_on_a_command_line(monkeypatch):
    seen = {}

    def fake(command, env, **kwargs):
        seen.update(command=command, env=env)
        return subprocess.CompletedProcess(command, 1, '', 'connection refused')

    monkeypatch.setattr(subprocess, 'run', fake)
    monkeypatch.setattr(backup, 'find_tool', lambda name: '/bin/' + name)
    arguments, env = backup.pg_environment('postgresql://someone:hunter2@db.example:5433/summit')
    with pytest.raises(backup.BackupFailed, match='connection refused') as said:
        backup.run_tool('pg_dump', arguments, env)
    assert 'hunter2' not in ' '.join(seen['command']) and 'hunter2' not in str(said.value)
    assert seen['env']['PGPASSWORD'] == 'hunter2' and 'db.example' in ' '.join(seen['command'])


def test_no_tool_is_a_reason_not_a_crash(monkeypatch):
    monkeypatch.setattr(backup, 'find_tool', lambda name: None)
    with pytest.raises(backup.BackupFailed, match='not installed'):
        backup.run_tool('pg_dump', [], {})


def test_backups_start_with_the_server_and_can_be_turned_off(fresh_db, copies, monkeypatch):
    started = []
    monkeypatch.setattr(backup, 'start', lambda: started.append(1))
    TestClient(create_app())
    assert not started, 'building the app is not starting the server'
    with TestClient(create_app()):
        assert started
    monkeypatch.undo()
    monkeypatch.setenv('SUMMIT_BACKUPS', '0')
    assert backup.start() is None


def test_a_backup_that_crashes_does_not_stop_the_loop(monkeypatch):
    tries = []

    def broken(today=None):
        tries.append(1)
        raise (backup.BackupFailed('x') if len(tries) % 2 else ValueError('y'))

    monkeypatch.setattr(backup, 'daily', broken)
    monkeypatch.setattr(backup._stop, 'wait', lambda seconds: len(tries) >= 4)
    backup._loop()
    assert len(tries) == 4


def test_git_ignores_every_kind_of_backup():
    for name in ('auto-2026-12-03.db', 'auto-2026-12-03.dump', 'auto-2026-12-03.dump.12.part',
                 'before-restore-20261203-101010.db', 'before-restore-1.db.damaged', 'auto-2026-12-03.db.12.part'):
        done = subprocess.run(['git', 'check-ignore', '-q', 'data/backups/' + name], cwd=settings.ROOT_DIR)
        assert done.returncode == 0, name


def test_json_helpers_never_raise():
    for text in DAMAGE + [None]:
        assert isinstance(store._json_dict(text), dict)
        assert set(store._layout(store._json(text, {}))) == {'days', 'off'}
    assert posts and json.dumps(store._layout({'days': {'d': ['a']}, 'off': ['b']})) == '{"days": {"d": ["a"]}, "off": ["b"]}'
