"""Put a backup back, or list the ones there are.

    .venv-fastapi/bin/python scripts/restore_backup.py                     # list
    .venv-fastapi/bin/python scripts/restore_backup.py auto-2026-12-03.db --yes

Stop the app first. This replaces everything in the live database, so it copies
what is there now to `before-restore-…` first, and does nothing without --yes.
"""
import argparse
import os
import shutil
import sqlite3
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from backend.config import settings                  # noqa: E402
from backend.database import backup                  # noqa: E402


def keep(url):
    """Copy what is there now. Returns where, or None when there is nothing.

    A lost or damaged database is the reason to be here, so neither may stop
    the restore: an empty one has nothing to keep, and a damaged SQLite file is
    kept as it is."""
    name = 'before-restore-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    if url:
        import psycopg
        with psycopg.connect(url) as con:
            if not con.execute('SELECT count(*) FROM information_schema.tables '
                               'WHERE table_schema = current_schema()').fetchone()[0]:
                return None
        return backup.make(name)
    if not os.path.exists(settings.DB_PATH) or not os.path.getsize(settings.DB_PATH):
        return None
    try:
        return backup.make(name)
    except backup.BackupFailed:
        kept = os.path.join(backup.folder(), name + '.db.damaged')
        for ending in ('', '-wal'):
            if os.path.exists(settings.DB_PATH + ending):
                os.close(os.open(kept + ending, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
                shutil.copyfile(settings.DB_PATH + ending, kept + ending)
        return kept


def restore(path):
    """Replace the live database with the copy at `path`. Returns where the
    data it replaced was kept, or None if there was none."""
    backup.check(path)
    url = settings.database_url()
    if bool(url) != path.endswith('.dump'):
        raise backup.BackupFailed('that copy is for the other kind of database (.dump is Postgres, .db is SQLite)')
    kept = keep(url)
    if url:
        arguments, env = backup.pg_environment(url)
        backup.run_tool('pg_restore', ['--clean', '--if-exists', '--no-owner', '--single-transaction',
                                       '--exit-on-error'] + arguments + [path], env)
        return kept
    source, target = sqlite3.connect(path), sqlite3.connect(settings.DB_PATH, timeout=10)
    try:
        source.backup(target)
        return kept
    except sqlite3.OperationalError:
        raise                               # in use: nothing has been changed
    except sqlite3.DatabaseError:
        pass                                # too damaged to write into
    finally:
        target.close()
        source.close()
    # Its old -wal goes first: left there, it would be replayed into the new file.
    for ending in ('-wal', '-shm', ''):
        if os.path.exists(settings.DB_PATH + ending):
            os.remove(settings.DB_PATH + ending)
    shutil.copyfile(path, settings.DB_PATH)
    return kept


def main(argv=None):
    parser = argparse.ArgumentParser(description='Put a backup back, or list the ones there are.')
    parser.add_argument('name', nargs='?', help='the file in data/backups, or a path')
    parser.add_argument('--yes', action='store_true', help='replace the live database')
    given = parser.parse_args(argv)
    settings.load_dotenv()
    if not given.name:
        copies = backup.existing()
        print('\n'.join(os.path.basename(p) for p in copies) if copies else 'No daily backups yet.')
        return 0
    path = given.name if os.path.exists(given.name) else os.path.join(backup.folder(), given.name)
    if not os.path.exists(path):
        print('There is no backup called {}.'.format(given.name))
        return 1
    if not given.yes:
        print('This replaces everything in the live database with {}. '
              'Add --yes to go ahead.'.format(os.path.basename(path)))
        return 1
    try:
        kept = restore(path)
    except backup.BackupFailed as error:
        print('Nothing was restored: {}.'.format(error))
        return 1
    print('Restored {}.{}'.format(os.path.basename(path), ' The data it replaced is in {}.'.format(kept) if kept else ''))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
