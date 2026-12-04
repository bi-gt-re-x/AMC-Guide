"""Whether the app is up: for a host, a load balancer or an uptime check.

Answers without signing in, so it says nothing but yes or no.
"""
import logging

from fastapi import APIRouter

from backend.api.reply import fail, ok
from backend.database import connection as db

router = APIRouter(tags=['health'])

logger = logging.getLogger('summit.errors')


@router.get('/api/health')
def health():
    """200 when the database answers, 503 when it does not."""
    try:
        con = db.connect()
        try:
            con.execute('SELECT 1 FROM users LIMIT 1').fetchone()
        finally:
            con.close()
    except Exception as error:              # noqa: BLE001 - any reason is "not up"
        logger.error('health check failed: %s', type(error).__name__)
        return fail('The database is not answering.', status=503)
    return ok(status='up')
