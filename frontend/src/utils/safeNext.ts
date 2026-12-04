/**
 * Where signing in finishes. Only a path on this site, never somewhere else.
 *
 * With nothing to go back to the answer is the front door, not the dashboard:
 * `/` is the one route that reads the account's chosen start page (FrontDoor
 * in App.tsx), so signing in without a `next` lands where the account asked.
 *
 * A browser reads `//evil.example` and `/\\evil.example` as another site, and
 * drops tabs and newlines before it decides. The server's rule is the same one
 * (`safe_next` in backend/routes/auth.py).
 */
export function safeNext(raw: string | null): string {
  if (!raw || !raw.startsWith('/') || raw.startsWith('//') || raw.length > 500) return '/';
  for (const char of raw) {
    const code = char.charCodeAt(0);
    if (char === '\\' || code < 32 || code === 127) return '/';
  }
  return raw;
}
