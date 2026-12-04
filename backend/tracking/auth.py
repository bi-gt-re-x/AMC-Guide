"""Accounts: who exists, who is signed in, and how they got there.

The journey the home page's popup walks through:

    Log In ──────────────────────────────┐
                                         │
    Create Account → name / e-mail /     │
    password → verification e-mail →     │
    "check your inbox" → verify ─────────┤
                                         │
                                  Complete Profile
                            (username, theme, daily goal)
                                         │
                                     Dashboard

Two things are deliberately environment-driven, so the app runs with nothing
configured and gains the real thing the moment credentials exist:

  * E-mail. With MAIL_USERNAME + MAIL_PASSWORD set, verification links are sent
    over SMTP (Gmail's server by default — any recipient works). Without them
    the app is in dev mode: the link is printed to the server log and handed
    back to the popup, so the flow can be walked end to end with no mail
    account at all.
  * Google sign-in. With GOOGLE_CLIENT_ID + GOOGLE_CLIENT_SECRET set, the
    "Continue with Google" button appears and works. Without them the button
    stays hidden rather than showing a control that cannot work.

Accounts live in the users table in users.sql. An account with no
`email_verified` field predates the e-mail flow and is treated as verified, so
nobody is locked out by a column that did not exist when they signed up.

Passwords are pbkdf2 hashes and nothing else: `check_password` has no plaintext
branch, and the note on it says why that branch could not survive the app being
reachable from anywhere but this machine.

This module holds the rules only. The HTTP endpoints are in
backend/routes/auth.py.

The session lives in a signed cookie, managed by Starlette's SessionMiddleware
(see backend/main.py). `request.session` is a plain dict, so the three
functions that touch it take the request rather than reaching for a global —
which is also what makes them testable without a live server.
"""
import hashlib
import json
import os
import re
import secrets
import smtplib
import ssl
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from html import escape

# werkzeug only for its password hashing. Accounts already in the database hold
# pbkdf2 hashes werkzeug wrote, so verifying them needs the same code — nothing
# else here depends on it, and no web framework comes with it.
from werkzeug.security import check_password_hash, generate_password_hash

from backend.config.settings import dev_mode
from backend.config.shared import RULES
from backend.database import connection as db
from backend.tracking.avatar import avatar_for, avatar_path

# scrypt (werkzeug's default) needs a hashlib build that isn't guaranteed here,
# so pin the hash to pbkdf2-sha256, which is available everywhere.
HASH_METHOD = 'pbkdf2:sha256'

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
USERNAME_RE = re.compile(r'^[A-Za-z0-9._-]{3,24}$')


# --------------------------------------------------------------------------
# Finding accounts
# --------------------------------------------------------------------------
#: Mail hosts that ignore dots in the name part: j.o.e@gmail.com is joe@gmail.com.
DOTLESS_DOMAINS = {'gmail.com': 'gmail.com', 'googlemail.com': 'gmail.com'}


def inbox_key(email):
    """The inbox an address really reaches, for telling whether two addresses
    are the same person's: lowercased, with any "+tag" dropped, and for Gmail
    with the dots dropped too. "J.Overdam+summit@Gmail.com" and
    "joverdam@gmail.com" are one inbox, so they can't be two accounts.

    Only for comparing. The address is stored as it was typed.
    """
    text = str(email or '').strip().lower()
    if '@' not in text:
        return text
    name, _, domain = text.rpartition('@')
    name = name.split('+', 1)[0]
    if domain in DOTLESS_DOMAINS:
        name, domain = name.replace('.', ''), DOTLESS_DOMAINS[domain]
    return '{}@{}'.format(name, domain)


def find_user(users, username=None, email=None):
    """The account matching a username (case-insensitive) or an e-mail (by the
    inbox it reaches, `inbox_key`)."""
    wanted = inbox_key(email) if email else ''
    for u in users:
        if username and str(u.get('username', '')).lower() == str(username).lower():
            return u
        if wanted and u.get('email') and inbox_key(u.get('email')) == wanted:
            return u
    return None


def email_in_use(email):
    """Whether any account already has this address, or another spelling of
    the same inbox."""
    return bool(email) and find_user(db.users(), email=email) is not None


def created_date_for(user):
    """When the account was made.

    Prefer the stored created_at; otherwise fall back to the account id, which
    is the creation timestamp in milliseconds. That way the day counter
    accumulates from the real creation date even for accounts that predate the
    created_at field.

    A bare date is a created_at too. scripts/seed_stages.py writes them, and
    without the last format here every one of those accounts fell through to
    the id — which for a seeded id band is a timestamp in 2008 — so the growth
    series walked nineteen years of empty days and shipped 1.5 MB of zeros on
    every analytics visit.
    """
    raw = user.get('created_at')
    if raw:
        for fmt in ('%Y-%m-%dT%H:%M:%S.%f', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d'):
            try:
                return datetime.strptime(raw, fmt).date()
            except (ValueError, TypeError):
                continue
    try:
        return datetime.fromtimestamp(int(user.get('id')) / 1000).date()
    except (ValueError, TypeError, OSError, OverflowError):
        return date.today()


# --------------------------------------------------------------------------
# Passwords and account state
# --------------------------------------------------------------------------
def _is_hashed(value):
    return isinstance(value, str) and value.startswith(('pbkdf2:', 'scrypt:', 'argon2', 'sha256$'))


def check_password(user, password):
    """True when `password` opens this account. Hashes only.

    ## Why there is no plaintext branch any more

    Accounts made before this module stored the password in the clear, and this
    function used to end `return stored == password` so those kept working,
    upgrading themselves to a hash on the next successful sign-in. That was a
    reasonable bargain while the app ran on one laptop and the only rows it
    could match were the author's own.

    It is not one for anything reachable from the internet. The branch means
    the column is trusted to say what it holds: any row whose `password_hash`
    is not recognisably a hash is compared literally, so a value that arrives
    there by any route — a seed file, an import, a restore, a bad migration —
    becomes a working password that is *also* readable by anyone who can see
    the row. data/sql/users.sql shipped exactly that: two accounts whose stored
    value was the password, in a file in the repository.

    So a stored value that is not a hash now opens nothing. The accounts that
    branch existed for are gone from the seed (see the note in users.sql), and
    an account that somehow still holds one is locked rather than guessable —
    it can be recovered through the e-mail flow, which is the path a forgotten
    password is supposed to take.
    """
    stored = user.get('password_hash') or ''
    if not stored or not _is_hashed(stored):
        return False
    try:
        return check_password_hash(stored, password)
    except (ValueError, TypeError):
        return False


#: Checked when there is no account to check, so both answers take as long.
_NOBODY = []


def check_sign_in(user, password):
    """Whether `password` signs `user` (an account or None) in.

    Takes the same time either way. With no account there used to be nothing
    to hash, so the reply came back a tenth of a second sooner and said which
    names have accounts. A password longer than any that can be set is wrong
    without being hashed.
    """
    password = str(password or '')[:PASSWORD['max_length'] + 1]
    stored = (user or {}).get('password_hash') or ''
    if not _is_hashed(stored):
        if not _NOBODY:
            _NOBODY.append(hash_password(secrets.token_urlsafe(16)))
        check_password_hash(_NOBODY[0], password)
        return False
    return check_password(user, password)


def hash_password(password):
    return generate_password_hash(password, method=HASH_METHOD)


#: What a new password needs — shared/rules.json `password`, which the sign-up
#: form lists live from the same entries.
PASSWORD = RULES['password']
PASSWORD_RULES = [(rule['label'], re.compile(rule['pattern'])) for rule in PASSWORD['rules']]


def password_missing(password):
    """The labels of the rules a password doesn't meet yet, in order."""
    text = str(password or '')
    return [label for label, pattern in PASSWORD_RULES if not pattern.search(text)]


COMMON_PASSWORD = 'That password is one of the first ones people try. Choose something less common.'

#: The words behind the passwords tried first. "Password1!" meets every rule.
COMMON_WORDS = frozenset((
    'password', 'passwort', 'passwd', 'qwerty', 'qwertyuiop', 'qwerty uiop', 'asdfghjkl', 'zxcvbnm', 'letmein',
    'welcome', 'admin', 'administrator', 'iloveyou', 'monkey', 'dragon', 'football', 'baseball', 'basketball',
    'sunshine', 'princess', 'abc', 'abcd', 'abcdef', 'abcdefg', 'abcdefgh', 'changeme', 'default', 'secret',
    'master', 'superman', 'batman', 'trustno', 'whatever', 'starwars', 'pokemon', 'minecraft', 'amcguide',
    'qaz', 'qazwsx', 'qwe', 'qweasd', 'aa', 'a', 'login', 'guest', 'test', 'hello', 'summer', 'winter',
    'spring', 'autumn', 'mathcounts'))

#: How people dress those words up: p@ssw0rd.
_UNDRESS = str.maketrans({'@': 'a', '4': 'a', '0': 'o', '3': 'e', '$': 's', '5': 's', '!': 'i', '|': 'l'})


def is_common(password):
    """Whether a password is a common word with digits and symbols on the ends."""
    text = str(password or '').lower()
    for spelled in (text, text.rstrip('0123456789!@#$%^&*()._-?').translate(_UNDRESS)):
        if re.sub(r'[^a-z]', '', spelled) in COMMON_WORDS:
            return True
    return False


def password_problem(password):
    """None when a new password is acceptable, else why it isn't."""
    if len(str(password or '')) > PASSWORD['max_length']:
        return 'Use {} characters or fewer.'.format(PASSWORD['max_length'])
    missing = password_missing(password)
    if not missing:
        return COMMON_PASSWORD if is_common(password) else None
    words = [label[0].lower() + label[1:] for label in missing]
    listed = words[0] if len(words) == 1 else '{} and {}'.format(', '.join(words[:-1]), words[-1])
    return 'Your password still needs {}.'.format(listed)


def is_verified(user):
    """Legacy accounts (no such field) count as verified — nobody gets locked out."""
    return bool(user.get('email_verified', True))


def profile_complete(user):
    """Same rule: an account that predates the profile step is already complete."""
    return bool(user.get('profile_complete', True))


def unique_username(users, wanted):
    """`wanted`, or the first free `wanted2`, `wanted3`… variant."""
    base = re.sub(r'[^A-Za-z0-9._-]', '', str(wanted or '')).strip('._-') or 'user'
    base = base[:24] or 'user'
    if not find_user(users, username=base):
        return base
    for n in range(2, 1000):
        candidate = '{}{}'.format(base[:22], n)
        if not find_user(users, username=candidate):
            return candidate
    return '{}{}'.format(base[:16], secrets.token_hex(3))


#: The columns that name an account by its username.
OWNER_COLUMNS = ('user_id', 'author', 'imported_by')


def rename_user(old, new):
    """Rename an account and everything it owns, in one transaction.

    Every table is asked, rather than a list kept here: the list had eight of
    the app's fifty in it and none of the AMC ones, so an account renamed after
    it had answered a problem lost every answer, plan and review.

    A parent's key cannot be changed while children point at it, on SQLite or
    Postgres, so a copy of the account is made under the new name, the rows are
    pointed at it, and the original goes. Any failure undoes all of it.
    """
    if old == new:
        return
    con = db.connect()
    try:
        columns = db.columns_named(con, OWNER_COLUMNS)
        fields = [c for c in db.table_columns(con, 'users')]
        listed = ', '.join('"{}"'.format(c) for c in fields)
        # Kept out of the copy until the original is gone: they are unique.
        given = {'username': '?', 'id': '?', 'email': 'NULL'}
        with con:
            row = con.execute('SELECT id, email FROM users WHERE username = ?', (old,)).fetchone()
            if row is None:
                raise LookupError('no account called that')
            account_id, email = row[0], row[1]
            holding = 'moving-{}'.format(secrets.token_hex(8))
            params = [holding if c == 'id' else new for c in fields if c in ('id', 'username')]
            con.execute('INSERT INTO users ({}) SELECT {} FROM users WHERE username = ?'.format(
                listed, ', '.join(given.get(c, '"{}"'.format(c)) for c in fields)), (*params, old))
            for table, column in columns:
                con.execute('UPDATE "{0}" SET "{1}" = ? WHERE "{1}" = ?'.format(table, column), (new, old))
            con.execute('DELETE FROM users WHERE id = ?', (account_id,))
            con.execute('UPDATE users SET id = ?, email = ? WHERE id = ?', (account_id, email, holding))
    finally:
        con.close()


# --------------------------------------------------------------------------
# The session
# --------------------------------------------------------------------------
def public_user(user):
    """The fields the client is allowed to see."""
    return {
        'username': user.get('username'),
        'name': user.get('name') or user.get('username'),
        'email': user.get('email'),
        'theme': user.get('theme') if user.get('theme') in ('light', 'dark') else 'light',
        'daily_goal': user.get('daily_goal'),
        'profile_complete': profile_complete(user),
        # The account's profile picture, worked out from its id rather than
        # stored — see tracking/avatar.py.
        'avatar': '/static/' + avatar_path(avatar_for(user)),
    }


def sign_in(request, user):
    """Put the account in the session and hand back its public shape."""
    # Afresh: nothing an earlier visitor left in this browser's session (a
    # reset link, a half-finished sign-in) may carry over to this account.
    request.session.clear()
    request.session['username'] = user['username']
    # Which account, not only which name: a name can be given up and taken.
    request.session['uid'] = str(user.get('id') or '')
    # When, so a password reset after this can end the session (`signed_in_user`).
    request.session['signed_in_at'] = datetime.now().isoformat(timespec='microseconds')
    return public_user(user)


def sign_out(request):
    """End the session, all of it."""
    request.session.clear()


def signed_in_user(request):
    """The signed-in account, or None. Drops a session pointing at a dead account."""
    username = request.session.get('username')
    if not username:
        return None
    user = db.user_named(username)
    if not user:
        request.session.clear()
        return None
    # Signed in to an earlier account with this name, since deleted or renamed.
    uid = request.session.get('uid')
    if uid and uid != str(user.get('id')):
        request.session.clear()
        return None
    # The password was reset after this session signed in (or the session is
    # older than sign-in times, and so older than the reset): it is someone
    # else's now, or an old device's, and it ends here.
    changed = user.get('password_changed_at')
    if changed and (request.session.get('signed_in_at') or '') < changed:
        request.session.clear()
        return None
    return user


# --------------------------------------------------------------------------
# E-mail verification
# --------------------------------------------------------------------------
def mail_configured():
    return bool(os.environ.get('MAIL_USERNAME') and os.environ.get('MAIL_PASSWORD'))


def base_url(request=None):
    """The origin links in outgoing e-mail point at.

    APP_BASE_URL wins when it is set, which is the only way to get this right
    once the app is reachable somewhere other than the machine it runs on.
    Otherwise it is taken from the request that is asking.
    """
    configured = os.environ.get('APP_BASE_URL')
    if configured:
        return configured.rstrip('/')
    if request is not None:
        return str(request.base_url).rstrip('/')
    return 'http://127.0.0.1:5050'


def _send_mail(to_address, subject, body, html=None):
    """Send over SMTP, with an HTML version when given. Returns True when it
    actually went out."""
    if not mail_configured():
        return False
    host = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    port = int(os.environ.get('MAIL_PORT', '587'))
    username = os.environ['MAIL_USERNAME']
    password = os.environ['MAIL_PASSWORD']
    sender = os.environ.get('MAIL_FROM', username)

    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = sender
    msg['To'] = to_address
    msg.set_content(body)
    if html:
        msg.add_alternative(html, subtype='html')

    context = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=context, timeout=20) as server:
            server.login(username, password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=20) as server:
            server.starttls(context=context)
            server.login(username, password)
            server.send_message(msg)
    return True


def send_verification(user, request=None):
    """Mail the account its verification link.

    Returns (sent, link). In dev mode `sent` is False and the link is handed
    back so the popup can show it — the flow stays walkable with no mail set up.
    """
    link = '{}/verify/{}'.format(base_url(request), user['verify_token'])
    name = user.get('name') or user.get('username') or 'there'
    body = (
        "Hi {},\n\n"
        "Thanks for signing up for AMC Guide. Confirm your email to finish setting "
        "up your account:\n\n"
        "{}\n\n"
        "If you didn't make an AMC Guide account, you can ignore this email. Nobody "
        "can use the account until the address is confirmed.\n\n"
        "AMC Guide\n"
    ).format(name, link)
    try:
        sent = _send_mail(user['email'], 'Confirm your email for AMC Guide', body,
                          verification_html(name, link))
    except Exception as exc:                  # noqa: BLE001 - report, don't crash signup
        print('[auth] verification e-mail failed: {}'.format(type(exc).__name__))
        sent = False
    # Only on a laptop: in a deployment's log the link is a working key to the
    # account, kept for as long as the log is.
    if not sent and dev_mode():
        print('[auth] DEV MODE - verification link for {}: {}'.format(user['email'], link))
    return sent, link


def verification_html(name, link):
    """The confirmation email's HTML half: one button, the link spelled out
    under it for mail apps that drop buttons. Inline styles only, since most
    mail apps strip <style>."""

    name, link = escape(str(name)), escape(link, quote=True)
    return (
        '<div style="font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;'
        'max-width:480px;margin:0 auto;padding:24px;color:#1f2933;line-height:1.5">'
        '<h1 style="font-size:20px;margin:0 0 16px">Confirm your email</h1>'
        '<p style="margin:0 0 16px">Hi {name}, thanks for signing up for AMC Guide. '
        'Tap the button to confirm this is your email and finish setting up.</p>'
        '<p style="margin:0 0 24px"><a href="{link}" style="display:inline-block;'
        'background:#2f6fde;color:#ffffff;text-decoration:none;font-weight:600;'
        'padding:12px 20px;border-radius:8px">Confirm my email</a></p>'
        '<p style="margin:0 0 8px;font-size:13px;color:#52606d">Button not working? '
        'Paste this into your browser:</p>'
        '<p style="margin:0 0 24px;font-size:13px;word-break:break-all">'
        '<a href="{link}" style="color:#2f6fde">{link}</a></p>'
        '<p style="margin:0;font-size:13px;color:#52606d">Didn\'t make an AMC Guide '
        'account? You can ignore this email.</p></div>'
    ).format(name=name, link=link)


def new_verify_token(user):
    """Give an account a fresh verification token, stamped now."""
    user['verify_token'] = secrets.token_urlsafe(32)
    user['verify_sent_at'] = datetime.now().isoformat()
    return user['verify_token']


def create_account(name, email, password):
    """Register a local account, unverified, with a pending profile."""
    users = db.users()
    now = datetime.now().isoformat()
    user = {
        'id': db.new_id('users'),
        'username': unique_username(users, email.split('@')[0]),
        'name': name,
        'email': email,
        'password_hash': hash_password(password),
        'provider': 'local',
        'email_verified': False,
        'verify_token': secrets.token_urlsafe(32),
        'verify_sent_at': now,
        'profile_complete': False,
        'xp': 0,
        'level': 1,
        'theme': 'light',
        'created_at': now,
    }
    db.insert_row('users', user)
    return user


#: How long a confirmation link works. It signs its reader in, so an old email
#: must not stay a key to the account for ever. Another is one press away.
VERIFY_TTL = timedelta(days=7)


def consume_verify_token(token, now=None):
    """Mark the account holding `token` verified. Returns the user or None
    (no such link, used, or older than VERIFY_TTL)."""
    given = str(token or '').encode()
    if not given or len(given) > 200:
        return None
    user = next((u for u in db.users() if u.get('verify_token')
                 and secrets.compare_digest(str(u['verify_token']).encode(), given)), None)
    if not user:
        return None
    try:
        sent = datetime.fromisoformat(str(user.get('verify_sent_at')))
    except ValueError:
        return None
    if (now or datetime.now()) - sent > VERIFY_TTL:
        return None
    user['email_verified'] = True
    user['verify_token'] = None
    user['verified_at'] = datetime.now().isoformat()
    db.save_user(user)
    return user


# --------------------------------------------------------------------------
# Password reset
# --------------------------------------------------------------------------
# "Forgot your password?" mails a link, `/reset/<token>`, to the account's
# address. The link is the credential, so:
#
# * Only a SHA-256 of the token is stored (data/sql/resets.sql), never the token.
# * It is good for RESET_TTL and once. Using it, or asking for a newer one,
#   marks every earlier link of the account's used.
# * Asking says the same thing whether or not an account has that address
#   (backend/routes/auth.py `forgot`), so the form is not a way to find out
#   who has an account here.
# * Setting the new password ends every other session of the account
#   (`password_changed_at`, read by `signed_in_user`), so someone who had the
#   old one is signed out wherever they are.
#
# A Google account (no password) can set one this way too: the link only
# reaches whoever reads that inbox, which is what Google's sign-in proves.
RESET_TTL = timedelta(hours=1)


def _token_hash(token):
    return hashlib.sha256(str(token).encode()).hexdigest()


def _reset_sql(statements):
    con = db.connect()
    try:
        with con:
            for sql, params in statements:
                con.execute(sql, params)
    finally:
        con.close()


def new_reset_token(user, now=None):
    """A fresh reset link's token for `user`; every earlier one is spent."""
    now = now or datetime.now()
    token = secrets.token_urlsafe(32)
    stamp = now.isoformat(timespec='seconds')
    _reset_sql([
        ("UPDATE password_resets SET used_at = ? WHERE user_id = ? AND used_at IS NULL",
         (stamp, user['username'])),
        ('INSERT INTO password_resets (token_hash, user_id, created_at, expires_at, used_at) '
         'VALUES (?, ?, ?, ?, NULL)',
         (_token_hash(token), user['username'], stamp, (now + RESET_TTL).isoformat(timespec='seconds'))),
    ])
    return token


def reset_user(token, now=None):
    """The account a reset token is still good for, or None (unknown, used or expired)."""
    if not token or len(str(token)) > 200:
        return None
    now = (now or datetime.now()).isoformat(timespec='seconds')
    con = db.connect()
    try:
        row = con.execute('SELECT user_id FROM password_resets WHERE token_hash = ? AND used_at IS NULL '
                          'AND expires_at > ?', (_token_hash(token), now)).fetchone()
    finally:
        con.close()
    return db.user_named(row[0]) if row else None


def consume_reset(token, password, now=None):
    """Set the account's new password from a good token, and spend every link
    it has. Returns the user, or None when the token is no good."""
    user = reset_user(token, now)
    if not user:
        return None
    now = now or datetime.now()
    user['password_hash'] = hash_password(password)
    user['password_changed_at'] = now.isoformat(timespec='microseconds')
    if not user.get('provider'):
        user['provider'] = 'local'
    # Following a link sent to the address proves the address, as the
    # verification link would.
    if not is_verified(user):
        user['email_verified'] = True
        user['verified_at'] = now.isoformat()
    db.save_user(user)
    _reset_sql([("UPDATE password_resets SET used_at = ? WHERE user_id = ? AND used_at IS NULL",
                 (now.isoformat(timespec='seconds'), user['username']))])
    return user


def send_reset(user, token, request=None):
    """Mail the reset link. Returns (sent, link), as `send_verification` does."""
    link = '{}/reset/{}'.format(base_url(request), token)
    name = user.get('name') or user.get('username') or 'there'
    minutes = int(RESET_TTL.total_seconds() // 60)
    body = (
        "Hi {},\n\n"
        "Someone asked to reset the password for your AMC Guide account. To choose a new one, "
        "open this link within {} minutes:\n\n"
        "{}\n\n"
        "If it wasn't you, ignore this email. Your password stays as it is.\n\n"
        "AMC Guide\n"
    ).format(name, minutes, link)
    try:
        sent = _send_mail(user['email'], 'Reset your AMC Guide password', body, reset_html(name, link, minutes))
    except Exception as exc:                  # noqa: BLE001 - report, don't crash the request
        print('[auth] reset e-mail failed: {}'.format(type(exc).__name__))
        sent = False
    if not sent and dev_mode():
        print('[auth] DEV MODE - password reset link for {}: {}'.format(user['email'], link))
    return sent, link


def reset_html(name, link, minutes):
    """The reset email's HTML half, styled like the confirmation email."""
    name, link = escape(str(name)), escape(link, quote=True)
    return (
        '<div style="font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;'
        'max-width:480px;margin:0 auto;padding:24px;color:#1f2933;line-height:1.5">'
        '<h1 style="font-size:20px;margin:0 0 16px">Reset your password</h1>'
        '<p style="margin:0 0 16px">Hi {name}, someone asked to reset the password for your AMC Guide '
        'account. The link works once, for {minutes} minutes.</p>'
        '<p style="margin:0 0 24px"><a href="{link}" style="display:inline-block;'
        'background:#2f6fde;color:#ffffff;text-decoration:none;font-weight:600;'
        'padding:12px 20px;border-radius:8px">Choose a new password</a></p>'
        '<p style="margin:0 0 8px;font-size:13px;color:#52606d">Button not working? '
        'Paste this into your browser:</p>'
        '<p style="margin:0 0 24px;font-size:13px;word-break:break-all">'
        '<a href="{link}" style="color:#2f6fde">{link}</a></p>'
        '<p style="margin:0;font-size:13px;color:#52606d">Didn\'t ask for this? Ignore this email; '
        'your password stays as it is.</p></div>'
    ).format(name=name, link=link, minutes=minutes)


# --------------------------------------------------------------------------
# Google sign-in
# --------------------------------------------------------------------------
GOOGLE_AUTH_URL = 'https://accounts.google.com/o/oauth2/v2/auth'
GOOGLE_TOKEN_URL = 'https://oauth2.googleapis.com/token'
GOOGLE_USERINFO_URL = 'https://www.googleapis.com/oauth2/v3/userinfo'


def google_configured():
    return bool(os.environ.get('GOOGLE_CLIENT_ID') and os.environ.get('GOOGLE_CLIENT_SECRET'))


def google_redirect_uri(request=None):
    return '{}/auth/google/callback'.format(base_url(request))


def google_consent_url(state, request=None):
    params = {
        'client_id': os.environ.get('GOOGLE_CLIENT_ID'),
        'redirect_uri': google_redirect_uri(request),
        'response_type': 'code',
        'scope': 'openid email profile',
        'state': state,
        'access_type': 'online',
        'prompt': 'select_account',
    }
    return '{}?{}'.format(GOOGLE_AUTH_URL, urllib.parse.urlencode(params))


def _post_form(url, fields):
    body = urllib.parse.urlencode(fields).encode('utf-8')
    req = urllib.request.Request(url, data=body, method='POST')
    req.add_header('Content-Type', 'application/x-www-form-urlencoded')
    with urllib.request.urlopen(req, timeout=20) as res:
        return json.loads(res.read().decode('utf-8'))


def _get_json(url, token):
    req = urllib.request.Request(url)
    req.add_header('Authorization', 'Bearer {}'.format(token))
    with urllib.request.urlopen(req, timeout=20) as res:
        return json.loads(res.read().decode('utf-8'))


def google_profile(code, request=None):
    """Trade an authorization code for the signer-in's Google profile."""
    token = _post_form(GOOGLE_TOKEN_URL, {
        'code': code,
        'client_id': os.environ.get('GOOGLE_CLIENT_ID'),
        'client_secret': os.environ.get('GOOGLE_CLIENT_SECRET'),
        'redirect_uri': google_redirect_uri(request),
        'grant_type': 'authorization_code',
    })
    return _get_json(GOOGLE_USERINFO_URL, token.get('access_token', ''))


def upsert_google_user(info, email):
    """The account behind a Google profile, created on first sign-in."""
    users = db.users()
    user = find_user(users, email=email)
    if not user:
        user = {
            'id': db.new_id('users'),
            'username': unique_username(users, email.split('@')[0]),
            'name': info.get('name') or email.split('@')[0],
            'email': email,
            'password_hash': '',
            'provider': 'google',
            # Google already proved the address — no second verification e-mail.
            'email_verified': True,
            'profile_complete': False,
            'xp': 0,
            'level': 1,
            'theme': 'light',
            'created_at': datetime.now().isoformat(),
        }
        db.insert_row('users', user)
    else:
        if not is_verified(user):
            # Whoever made this account never proved the address was theirs,
            # and Google has just proved whose it is. Their password must not
            # go on opening it, and neither may a session they left open.
            user['password_hash'] = ''
            user['password_changed_at'] = datetime.now().isoformat(timespec='microseconds')
            user['verify_token'] = None
        user['email_verified'] = True
        db.save_user(user)
    return user
