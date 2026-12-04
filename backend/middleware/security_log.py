"""One line in the log for each thing worth noticing: a failed sign-in, a
locked-out caller, a password reset, a refused cross-site request.

Never a password, a token or a cookie. A failed sign-in names the account only
when one exists, because a person sometimes types their password in the
username box.

The lines go to the `summit.security` logger at WARNING, so they reach the
server's output with no setup.
"""
import logging

logger = logging.getLogger('summit.security')

#: Field names that must never be logged, whoever asks.
SECRET = ('password', 'token', 'secret', 'cookie', 'key', 'code', 'link')


def _clean(value):
    """On one line and short, so a caller cannot forge a second log entry."""
    text = ''.join(c if c.isprintable() else ' ' for c in str(value))
    return text[:120]


def note(event, request=None, **fields):
    """Write one line. `request` adds the caller's address."""
    from backend.middleware.limit import client_ip

    parts = ['event={}'.format(_clean(event))]
    if request is not None:
        parts.append('ip={}'.format(_clean(client_ip(request))))
    for name, value in fields.items():
        if any(word in name.lower() for word in SECRET):
            continue
        parts.append('{}="{}"'.format(name, _clean(value).replace('"', "'")))
    logger.warning(' '.join(parts))
