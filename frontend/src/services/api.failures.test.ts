/**
 * What a reader is told when the network or the server fails, and what is
 * tried again: a read once, a write never.
 */
import { afterEach, describe, expect, it, vi } from 'vitest';
import { BROKEN, OFFLINE, TIMED_OUT, del, get, onUnauthorized, post, put } from './api';

const good = () => new Response(JSON.stringify({ success: true, n: 1 }));
const html = () => new Response('<h1>502</h1>', { status: 502 });

/** A fetch that answers with each of these in turn. */
function answers(...list: (() => Response)[]) {
  const fetch = vi.fn(async () => {
    const next = list.length > 1 ? list.shift()! : list[0]!;
    return next();
  });
  vi.stubGlobal('fetch', fetch);
  return fetch;
}

const down = () => {
  throw new TypeError('Failed to fetch');
};

afterEach(() => {
  onUnauthorized(null);
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe('a read that fails', () => {
  it('is asked once more, and the second answer is used', async () => {
    const fetch = answers(down, good);
    await expect(get('/api/amc/plan')).resolves.toMatchObject({ success: true, n: 1 });
    expect(fetch).toHaveBeenCalledTimes(2);
  });

  it('says so in plain words when both fail', async () => {
    const fetch = answers(down);
    await expect(get('/api/amc/plan')).rejects.toThrow(OFFLINE);
    expect(fetch).toHaveBeenCalledTimes(2);
  });

  it('never shows an error page or an empty answer as it came', async () => {
    answers(html);
    await expect(get('/api/amc/plan')).rejects.toThrow(BROKEN);
    answers(() => new Response(''));
    await expect(get('/api/amc/plan')).rejects.toThrow(BROKEN);
  });

  it('is asked again when the server says it is busy', async () => {
    const busy = () =>
      new Response(JSON.stringify({ success: false, busy: true, message: 'Busy.' }), { status: 503 });
    const fetch = answers(busy, good);
    await expect(get('/api/amc/plan')).resolves.toMatchObject({ success: true });
    expect(fetch).toHaveBeenCalledTimes(2);
  });

  it('is not asked again when the answer is an ordinary no', async () => {
    const fetch = answers(() => new Response(JSON.stringify({ success: false, message: 'No such set.' })));
    await expect(get('/api/amc/sets/x')).resolves.toMatchObject({ message: 'No such set.' });
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  it('is not asked again after it timed out', async () => {
    vi.useFakeTimers();
    const fetch = vi.fn(
      (_url: string, init?: RequestInit) =>
        new Promise<Response>((_resolve, reject) => {
          init?.signal?.addEventListener('abort', () => reject(new DOMException('x', 'AbortError')));
        }),
    );
    vi.stubGlobal('fetch', fetch);
    const settled = expect(get('/api/amc/plan', undefined, { timeoutMs: 100 })).rejects.toThrow(TIMED_OUT);
    await vi.advanceTimersByTimeAsync(5000);
    await settled;
    expect(fetch).toHaveBeenCalledTimes(1);
  });
});

describe('a write that fails', () => {
  it('is never sent twice', async () => {
    for (const send of [() => post('/x', {}), () => put('/x', {}), () => del('/x')]) {
      const fetch = answers(down);
      await expect(send()).rejects.toThrow(OFFLINE);
      expect(fetch).toHaveBeenCalledTimes(1);
    }
  });
});

describe('a refusal', () => {
  it('for too many requests is read like any other, with its message', async () => {
    answers(() => new Response(JSON.stringify({ success: false, message: 'Too many requests.' }), { status: 429 }));
    await expect(post('/api/login', {})).resolves.toMatchObject({ success: false, message: 'Too many requests.' });
  });

  it('for not being signed in is reported once and not asked again', async () => {
    const heard = vi.fn();
    onUnauthorized(heard);
    const fetch = answers(() => new Response(JSON.stringify({ success: false, message: 'Sign in.' }), { status: 401 }));
    await get('/api/amc/plan');
    expect(heard).toHaveBeenCalledTimes(1);
    expect(fetch).toHaveBeenCalledTimes(1);
  });
});
