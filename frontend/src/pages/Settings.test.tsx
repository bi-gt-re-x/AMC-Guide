/**
 * The settings a student needs and did not have: the bell's switches (read by
 * the server's sweep and the bell, but nowhere to change them) and whether a
 * set shows the rating out of 12.
 */
import { fireEvent, screen, waitFor, within } from '@testing-library/react';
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

describe('Solving problems', () => {
  it('has a switch for each part of a problem page, each saved as it is flipped', async () => {
    const update = open('solving');
    const switches: [string, keyof Prefs, boolean][] = [
      ['Keyboard shortcuts', 'keyboard_shortcuts', true],
      ['Show the keys under each problem', 'key_hints', true],
      ['Show the stopwatch', 'show_stopwatch', true],
      ['Ask before showing a solution', 'confirm_reveal', true],
      ['Blind practice', 'blind_practice', false],
      ['Ask how sure I am', 'ask_confidence', true],
      ['Ask why I missed', 'ask_miss_reason', true],
    ];
    for (const [name, key, on] of switches) {
      const control = await screen.findByRole('switch', { name });
      expect(control).toHaveAttribute('aria-checked', String(on));
      fireEvent.click(control);
      expect(update).toHaveBeenLastCalledWith({ [key]: !on });
    }
  });

  it('holds the key hints while the keys are off, and says why', async () => {
    open('solving', { keyboard_shortcuts: false });
    expect(await screen.findByRole('switch', { name: 'Show the keys under each problem' })).toBeDisabled();
    expect(screen.getByText('Turn keyboard shortcuts on to change this.')).toBeInTheDocument();
  });

  it('opens solutions a step at a time on request', async () => {
    const update = open('solving');
    const group = await screen.findByRole('radiogroup', { name: 'How solutions open' });
    expect(within(group).getByRole('radio', { name: 'All at once' })).toHaveAttribute('aria-checked', 'true');
    fireEvent.click(within(group).getByRole('radio', { name: 'One step at a time' }));
    expect(update).toHaveBeenCalledWith({ solution_steps: 'one' });
  });
});

describe('Practice sizes and order', () => {
  it('saves the review set size and the Problems order', async () => {
    const update = open('practice', { review_set_size: 12 });
    const sizes = await screen.findByRole('radiogroup', { name: 'Review set size' });
    expect(within(sizes).getAllByRole('radio').map((r) => r.textContent)).toEqual(['6', '8', '12', '16', '20']);
    expect(within(sizes).getByRole('radio', { name: '12' })).toHaveAttribute('aria-checked', 'true');
    fireEvent.click(within(sizes).getByRole('radio', { name: '6' }));
    expect(update).toHaveBeenCalledWith({ review_set_size: 6 });
    // Controls wait while a save is under way, as they do on the page.
    const order = screen.getByRole('radiogroup', { name: 'Problems list order' });
    await waitFor(() => expect(within(order).getByRole('radio', { name: 'Easiest first' })).toBeEnabled());
    fireEvent.click(within(order).getByRole('radio', { name: 'Easiest first' }));
    expect(update).toHaveBeenCalledWith({ problems_sort: 'difficulty' });
  });

  it('saves the problem text size under Appearance', async () => {
    const update = open('appearance');
    const sizes = await screen.findByRole('radiogroup', { name: 'Problem text size' });
    fireEvent.click(within(sizes).getByRole('radio', { name: 'Larger' }));
    expect(update).toHaveBeenCalledWith({ problem_text_size: 'larger' });
  });
});
