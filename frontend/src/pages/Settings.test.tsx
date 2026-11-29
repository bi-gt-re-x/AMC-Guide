/**
 * The settings a student needs and did not have: the bell's switches (read by
 * the server's sweep and the bell, but nowhere to change them) and whether a
 * set shows the rating out of 12.
 */
import { fireEvent, screen } from '@testing-library/react';
import { Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import Settings from './Settings';
import { renderWithProviders } from '@/test/render';
import { settings as service } from '@/services';
import type { Prefs } from '@/services/settings';

function open(section: string, prefs: Partial<Prefs> = {}) {
  const update = vi.fn(async () => null);
  renderWithProviders(
    <Routes>
      <Route path="/settings/:section" element={<Settings />} />
    </Routes>,
    { route: `/settings/${section}`, settings: { prefs, update } },
  );
  return update;
}

beforeEach(() => {
  vi.spyOn(service, 'getSettings').mockResolvedValue({
    success: true,
    settings: { name: 'Myles', username: 'myles', email: 'myles@example.test', created_at: '2026-01-01T09:00:00',
                daily_goal: 100, avatar: 'star' },
  } as never);
});

afterEach(() => vi.restoreAllMocks());

describe('Notifications', () => {
  it('has the master switch, pop-ups and every topic, each saved as it is flipped', async () => {
    const update = open('notifications');
    expect(await screen.findByRole('switch', { name: 'Notifications' })).toHaveAttribute('aria-checked', 'true');
    for (const name of ['Pop-ups', 'Study plan', 'Review', 'Mock contests', 'Streak milestones']) {
      expect(screen.getByRole('switch', { name })).toBeEnabled();
    }
    fireEvent.click(screen.getByRole('switch', { name: 'Review' }));
    expect(update).toHaveBeenCalledWith({ notify_review: false });
  });

  it('holds the topics while notifications are off, and says why', async () => {
    const update = open('notifications', { notifications_enabled: false });
    expect(await screen.findByRole('switch', { name: 'Notifications' })).toHaveAttribute('aria-checked', 'false');
    for (const name of ['Pop-ups', 'Study plan', 'Review', 'Mock contests', 'Streak milestones']) {
      expect(screen.getByRole('switch', { name })).toBeDisabled();
    }
    expect(screen.getAllByText(/Turn notifications on to change this/).length).toBe(4);
    fireEvent.click(screen.getByRole('switch', { name: 'Notifications' }));
    expect(update).toHaveBeenCalledWith({ notifications_enabled: true });
  });
});

describe('Practice', () => {
  it('turns the rating off during sets', async () => {
    const update = open('practice');
    fireEvent.click(await screen.findByRole('switch', { name: 'Show my rating during sets' }));
    expect(update).toHaveBeenCalledWith({ show_set_rating: false });
  });
});
