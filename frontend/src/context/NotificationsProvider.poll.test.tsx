/**
 * The bell asks the server once per page, then once a minute, and only while
 * the tab is in view.
 *
 * Every ask is a sweep that builds the account's whole study plan on the
 * server, so a tab left behind other tabs used to cost the same as one being
 * read, every minute, for nothing anyone could see. And the mount used to ask
 * twice: once for the poll and once more for the notification switches.
 */
import { act, render } from '@testing-library/react';
import type { ReactNode } from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { NotificationsProvider } from './NotificationsProvider';
import { AuthContext, SettingsContext } from './contexts';
import { authValue, settingsValue } from '@/test/render';
import { notifications as service } from '@/services';

const MINUTE = 60_000;

let visibility: DocumentVisibilityState = 'visible';

function setVisibility(state: DocumentVisibilityState) {
  visibility = state;
  document.dispatchEvent(new Event('visibilitychange'));
}

function mount() {
  const wrap = ({ children }: { children: ReactNode }) => (
    <AuthContext.Provider value={authValue({ username: 'myles' })}>
      <SettingsContext.Provider value={settingsValue()}>{children}</SettingsContext.Provider>
    </AuthContext.Provider>
  );
  render(<NotificationsProvider>{null}</NotificationsProvider>, { wrapper: wrap });
}

beforeEach(() => {
  vi.useFakeTimers();
  visibility = 'visible';
  Object.defineProperty(document, 'visibilityState', {
    configurable: true,
    get: () => visibility,
  });
  vi.spyOn(service, 'list').mockResolvedValue({
    success: true,
    notifications: [],
    popups: false,
  } as never);
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

describe('the bell poll', () => {
  it('asks once on mount, then once a minute while in view', () => {
    mount();
    expect(service.list).toHaveBeenCalledTimes(1);
    act(() => vi.advanceTimersByTime(MINUTE));
    expect(service.list).toHaveBeenCalledTimes(2);
  });

  it('skips its turns while the tab is hidden', () => {
    mount();
    act(() => setVisibility('hidden'));
    act(() => vi.advanceTimersByTime(5 * MINUTE));
    expect(service.list).toHaveBeenCalledTimes(1);
  });

  it('asks again on coming back once a turn was missed, and only once', () => {
    mount();
    act(() => setVisibility('hidden'));
    act(() => vi.advanceTimersByTime(2 * MINUTE));
    act(() => setVisibility('visible'));
    expect(service.list).toHaveBeenCalledTimes(2);
    act(() => setVisibility('hidden'));
    act(() => setVisibility('visible'));
    expect(service.list).toHaveBeenCalledTimes(2);
  });

  it('does not ask on a quick switch away and back', () => {
    mount();
    act(() => vi.advanceTimersByTime(10_000));
    act(() => setVisibility('hidden'));
    act(() => setVisibility('visible'));
    expect(service.list).toHaveBeenCalledTimes(1);
  });
});
