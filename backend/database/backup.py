"""A copy of the database, made once a day while the app runs.

Kept in data/backups/ as `auto-2026-12-03.db` (SQLite) or `auto-2026-12-03.dump`
(Postgres), the last KEEP of them. That folder also holds copies a person made
by hand; only files named `auto-` and a date are ever deleted here.

A copy is written under a temporary name, checked by opening it, and only then
given its real one, so a file called `auto-…` is always a whole one. They hold
every account, so they are readable by this user only and git ignores them.

SUMMIT_BACKUPS=0 turns this off. `scripts/restore_backup.py` puts one back.
"""
import glob
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import threading
from datetime import date

from backend.config import settings

logger = logging.getLogger('summit.backup')

KEEP = 7
NAME = re.compile(r'^auto-\d{4}-\d{2}-\d{2}\.(db|dump)$')

#: How often the running app looks at whether today's copy exists.
CHECK_SECONDS = 60 * 60

#: The longest one copy may take.
TIMEOUT = 15 * 60

_stop = threading.Event()


class BackupFailed(RuntimeError):
    """No copy was made. Says why, never with a password in it."""


def folder():
    return os.environ.get('SUMMIT_BACKUP_DIR', '').strip() or os.path.join(settings.DATA_DIR, 'backups')


def enabled():
    return os.environ.get('SUMMIT_BACKUPS', '').strip().lower() not in ('0', 'false', 'no', 'off')


def find_tool(name):
    """pg_dump or pg_restore: on PATH, or where Homebrew keeps it."""
    found = shutil.which(name)
    if found:
        return found
    places = glob.glob('/opt/homebrew/opt/postgresql@*/bin/' + name) + ['/opt/homebrew/bin/' + name,
                                                                       '/usr/local/bin/' + name]
    return next((p for p in sorted(places, reverse=True) if os.path.exists(p)), None)


def pg_environment(url):
    """(arguments, environment) naming the database at `url` for a pg tool.

    The password goes in the environment: a command line can be read by every
    other program on the machine."""
    from psycopg.conninfo import conninfo_to_dict, make_conninfo

    parts = conninfo_to_dict(url)
    env = dict(os.environ)
    password = parts.pop('password', None)
    if password:
        env['PGPASSWORD'] = str(password)
    return ['--dbname', make_conninfo(**parts)], env


def run_tool(name, arguments, env):
    tool = find_tool(name)
    if not tool:
        raise BackupFailed('{} is not installed'.format(name))
    try:
        done = subprocess.run([tool] + arguments, env=env, capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise BackupFailed('{} did not finish ({})'.format(name, type(error).__name__)) from None
    if done.returncode:
        last = (done.stderr.strip().splitlines() or ['no reason given'])[-1]
        raise BackupFailed('{} failed: {}'.format(name, last[:200]))
    return done.stdout


def check(path):
    """Raise BackupFailed unless `path` is a whole copy of a database."""
    if path.endswith('.dump') or '.dump.' in path:
        if 'TABLE DATA' not in run_tool('pg_restore', ['--list', path], dict(os.environ)):
            raise BackupFailed('the copy has no tables in it')
        return
    try:
        con = sqlite3.connect('file:{}?mode=ro'.format(path), uri=True)
        try:
            fine = con.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
            con.execute('SELECT count(*) FROM users').fetchone()
        finally:
            con.close()
    except sqlite3.Error as error:
        raise BackupFailed('the copy cannot be read ({})'.format(error)) from None
    if not fine:
        raise BackupFailed('the copy is damaged')


def _write(path):
    """Copy the live database to `path`."""
    # Made first, empty and private, so there is no moment when the copy can be
    # read by anyone else.
    os.close(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    url = settings.database_url()
    if url:
        arguments, env = pg_environment(url)
        run_tool('pg_dump', ['--format=custom', '--no-owner', '--file', path] + arguments, env)
        return
    if not os.path.exists(settings.DB_PATH):
        raise BackupFailed('there is no database yet')
    # SQLite's own backup, which is safe while the app is writing. Copying the
    # file is not: it would miss what is still in the -wal file.
    source = sqlite3.connect(settings.DB_PATH, timeout=10)
    target = sqlite3.connect(path)
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()


def make(name):
    """Make one checked copy called `name` (no ending). Returns its path."""
    where = folder()
    os.makedirs(where, exist_ok=True)
    ending = '.dump' if settings.database_url() else '.db'
    path = os.path.join(where, name + ending)
    if os.path.exists(path):
        raise BackupFailed('there is already a copy called {}'.format(name + ending))
    # Named by process, so two workers starting together do not share a file.
    half = '{}.{}.part'.format(path, os.getpid())
    try:
        if os.path.exists(half):
            os.remove(half)
        _write(half)
        check(half)
        os.replace(half, path)
    except (OSError, sqlite3.Error) as error:
        raise BackupFailed(str(error)) from error
    finally:
        for left in (half, half + '-wal', half + '-shm', half + '-journal'):
            if os.path.exists(left):
                os.remove(left)
    return path


def existing():
    """The daily copies, oldest first."""
    try:
        return [os.path.join(folder(), n) for n in sorted(os.listdir(folder())) if NAME.match(n)]
    except OSError:
        return []


def daily(today=None):
    """Make today's copy unless there is one, then drop all but the last KEEP.

    Returns the new copy's path, or None when today already had one. A copy
    that fails is raised before anything is deleted, so a run of failures
    never eats the good copies."""
    name = 'auto-' + (today or date.today()).isoformat()
    if any(os.path.basename(p).startswith(name) for p in existing()):
        return None
    path = make(name)
    for old in existing()[:-KEEP]:
        os.remove(old)
    return path


def _loop():
    while True:
        try:
            made = daily()
            if made:
                logger.info('backup made: %s', os.path.basename(made))
        except BackupFailed as error:
            logger.warning('backup not made: %s', error)
        except Exception:                   # noqa: BLE001 - a backup must never stop the app
            logger.exception('backup not made')
        if _stop.wait(CHECK_SECONDS):
            return


def start():
    """Start the daily copies. Called when the server starts, never by tests."""
    if not enabled():
        return None
    _stop.clear()
    thread = threading.Thread(target=_loop, name='backups', daemon=True)
    thread.start()
    return thread


def stop():
    _stop.set()
