"""Refuse a change another site asked for.

The session is a cookie, and a browser sends a cookie with every request to
this app whoever's page made it. So a form on some other site could post to
`/api/settings/reset` as whoever is signed in here. SameSite=Lax on the cookie
stops most of that; this is the second lock, for an older browser and for a
page on a sibling subdomain, which counts as the same "site" and not the same
origin.

A browser puts `Origin` on every POST, PUT, PATCH and DELETE, and a page cannot
change it. So a request that changes something and names an origin has to name
this one. A request with no `Origin` and no `Sec-Fetch-Site` did not come from
a page at all (curl, a test, a script), holds no reader's cookie, and goes
through.
"""
from urllib.parse import urlsplit

from starlette.responses import JSONResponse

from backend.config import settings
from backend.middleware import security_log

#: Methods that only read. Nothing here to forge.
SAFE = ('GET', 'HEAD', 'OPTIONS')

LOOPBACK = ('localhost', '127.0.0.1', '::1')

MESSAGE = 'This request came from another site, so it was refused.'


def register(app):
    app.middleware('http')(same_origin)


def _ours(origin, request):
    """Whether `origin` is this app."""
    parts = urlsplit(origin)
    if not parts.netloc:
        return False                        # "null": a sandboxed frame or a file
    if parts.netloc.lower() == request.headers.get('host', '').lower():
        return True
    if origin.rstrip('/').lower() == settings.app_base_url().lower():
        return True
    # Development runs the page on one port and the API on another.
    return settings.dev_mode() and (origin in settings.DEV_ORIGINS
                                    or parts.hostname in LOOPBACK)


def allowed(request):
    if request.method in SAFE:
        return True
    origin = request.headers.get('origin')
    if origin is not None:
        try:
            return _ours(origin, request)
        except ValueError:                  # not an address at all
            return False
    return request.headers.get('sec-fetch-site', 'none') in ('same-origin', 'none')


async def same_origin(request, call_next):
    if allowed(request):
        return await call_next(request)
    security_log.note('cross_site_refused', request, path=request.url.path,
                      origin=request.headers.get('origin', ''))
    return JSONResponse({'success': False, 'message': MESSAGE}, status_code=403)
