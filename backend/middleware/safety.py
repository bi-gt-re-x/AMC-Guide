"""The last line: what happens when something else goes wrong.

Three failsafes, as plain ASGI so they also cover the other middleware:

  * `HostCheck` refuses a request sent to a host name this install does not
    have. Links are built for the host the caller names, so a made-up one is
    never answered once deployed.
  * `BodyLimit` refuses a body too big to be honest before any of it is
    parsed, so one request cannot fill the server's memory, and one holding
    text that cannot be saved.
  * `CatchAll` turns a crash into a short reply in the app's own shape. The
    details go to the log under a short id and the id goes to the reader, so a
    report can be matched to its log line and nothing about the code leaks.
"""
import json
import logging
import secrets
import sqlite3

from starlette.datastructures import Headers

from backend.config import settings
from backend.middleware import security_log

logger = logging.getLogger('summit.errors')

#: The most a request body may hold, in bytes.
BODY_LIMIT = 4 * 1024 * 1024

#: Paths allowed more. Importing a file of contests is the one that needs it.
BIG_BODIES = {'/api/amc/official/import': 48 * 1024 * 1024}

#: Answered whatever host was named: a load balancer asks by address.
ANY_HOST = ('/api/health',)

BUSY = 'The server is busy right now. Wait a moment, then try again.'


async def _reply(send, status, body, extra=()):
    raw = json.dumps(body).encode()
    await send({'type': 'http.response.start', 'status': status, 'headers': [
        (b'content-type', b'application/json'),
        (b'content-length', str(len(raw)).encode()), *extra]})
    await send({'type': 'http.response.body', 'body': raw})


class HostCheck:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or scope['path'] in ANY_HOST:
            return await self.app(scope, receive, send)
        names = settings.allowed_hosts()
        host = Headers(scope=scope).get('host', '').lower()
        name = host.rsplit(':', 1)[0] if not host.endswith(']') else host
        if names and name.strip('[]') not in names:
            return await _reply(send, 400, {'success': False, 'message': 'Unknown host.'})
        return await self.app(scope, receive, send)


def _unsaveable(body):
    """Whether a JSON body holds text no database can keep: a NUL, which
    Postgres refuses, or half of a surrogate pair, which is not text at all."""
    if b'\\u' not in body:
        return False                        # the only way JSON can spell either
    try:
        waiting = [json.loads(body)]
    except (ValueError, RecursionError):
        return False                        # not JSON; the endpoint will say so
    while waiting:
        value = waiting.pop()
        if isinstance(value, str):
            if '\x00' in value or any('\ud800' <= c <= '\udfff' for c in value):
                return True
        elif isinstance(value, dict):
            waiting += list(value) + list(value.values())
        elif isinstance(value, list):
            waiting += value
    return False


class BodyLimit:
    """Reads the body, stopping at the limit, and hands it on whole."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or scope['method'] in ('GET', 'HEAD', 'OPTIONS'):
            return await self.app(scope, receive, send)
        most = BIG_BODIES.get(scope['path'], BODY_LIMIT)
        declared = Headers(scope=scope).get('content-length', '0')
        # Refused on its word, before any of it is read.
        if not declared.isdigit() or len(declared) > 12 or int(declared) > most:
            return await self._refuse(send)

        chunks, total, more = [], 0, True
        while more:
            message = await receive()
            if message['type'] != 'http.request':
                return None                 # hung up halfway
            chunks.append(message.get('body', b''))
            total += len(chunks[-1])
            more = message.get('more_body', False)
            if total > most:
                return await self._refuse(send)
        body, sent = b''.join(chunks), False
        if _unsaveable(body):
            return await _reply(send, 200, {
                'success': False, 'message': 'That text has a character that cannot be saved. Remove it and try again.'})

        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {'type': 'http.request', 'body': body, 'more_body': False}

        return await self.app(scope, replay, send)

    async def _refuse(self, send):
        # The rest of the body is never read, so the connection is done.
        await _reply(send, 413, {'success': False, 'message': 'That is too big to send.'},
                     [(b'connection', b'close')])


#: What SQLite says when it cannot work just now. Its other errors are bugs.
SQLITE_BUSY = ('locked', 'busy', 'unable to open', 'disk', 'full', 'readonly')


def database_is_down(error):
    """Whether `error`, or what caused it, is the database not answering
    rather than a bug: locked, full, unreachable, or out of connections."""
    seen = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        kind = type(error)
        if kind.__module__.split('.')[0] in ('psycopg', 'psycopg_pool') and kind.__name__ in (
                'OperationalError', 'PoolTimeout', 'PoolClosed', 'TooManyRequests', 'ConnectionTimeout',
                'AdminShutdown', 'CannotConnectNow', 'TooManyConnections', 'QueryCanceled', 'DiskFull',
                'LockNotAvailable', 'DeadlockDetected'):
            return True
        if kind is sqlite3.OperationalError and any(s in str(error).lower() for s in SQLITE_BUSY):
            return True
        error = error.__cause__ or error.__context__
    return False


class CatchAll:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        started = False

        async def watched(message):
            nonlocal started
            started = started or message['type'] == 'http.response.start'
            await send(message)

        try:
            await self.app(scope, receive, watched)
        except Exception as error:          # noqa: BLE001 - this is the last line
            code = secrets.token_hex(4)
            down = database_is_down(error)
            logger.error('error %s on %s %s%s', code, scope['method'],
                         security_log._clean(scope['path']),
                         ' (database unavailable)' if down else '', exc_info=error)
            if started:
                raise                       # half sent already; nothing to say
            if down:
                return await _reply(send, 503, {'success': False, 'message': BUSY, 'busy': True, 'error_id': code},
                                    [(b'retry-after', b'5')])
            return await _reply(send, 500, {
                'success': False, 'error_id': code,
                'message': 'Something went wrong on our side. Try again. '
                           'If it keeps happening, report error {}.'.format(code)})
