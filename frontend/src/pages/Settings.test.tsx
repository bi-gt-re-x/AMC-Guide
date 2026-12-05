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
import { amc } from '@/services/amc';

/* eslint-disable @typescript-eslint/no-explicit-any */
const DEFAULTS = { dates: { 'AMC 10': '2027-11-05', 'AMC 12': '2027-11-05', AIME: '2027-02-05' },
                   goals: { 'AMC 10': 100, 'AMC 12': 85, AIME: 7 } };
const PLAN = {
  success: true, ai: { available: false, label: '' }, defaults: DEFAULTS,
  plan: { target: 'AMC 10', exam_date: '2027-11-05', goal_score: 120, hours: 6,
          details: { days_per_week: 3, experience: 'taken', filled: { experience: 'your answers' } } },
  weeks: [{ current: true, days: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((weekday, i) => ({
    date: `2026-11-${String(9 + i).padStart(2, '0')}`, weekday, rest: ![0, 2, 4].includes(i), planned_rest: ![0, 2, 4].includes(i),
  })) }],
};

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

beforeEach(() => {
  vi.spyOn(amc, 'plan').mockResolvedValue({ success: true, plan: null, defaults: DEFAULTS, ai: { available: false } } as any);
  vi.spyOn(amc, 'topics').mockResolvedValue({ success: true, categories: [
    { id: 'geometry', name: 'Geometry', topics: [{ id: 'circles', name: 'Circles', levels: ['AMC 10', 'AMC 12'] }] },
  ] } as any);
});

afterEach(() => vi.restoreAllMocks());

describe('Study plan', () => {
  it('without a plan, links to make one and still has the score window', async () => {
    const update = open('plan');
    expect(await screen.findByRole('link', { name: 'Make a plan' })).toHaveAttribute('href', '/study-plan');
    fireEvent.click(screen.getByRole('radio', { name: '2 years' }));
    expect(update).toHaveBeenCalledWith({ score_window: '2y' });
  });

  it('changes each part of the plan, keeping the rest as it is', async () => {
    vi.spyOn(amc, 'plan').mockResolvedValue(PLAN as any);
    const save = vi.spyOn(amc, 'savePlan').mockResolvedValue(PLAN as any);
    open('plan');
    const days = await screen.findByRole('group', { name: 'Study days' });
    // The days the plan studies now are the ones on.
    expect(within(days).getByRole('button', { name: 'Wed' })).toHaveAttribute('aria-pressed', 'true');
    expect(within(days).getByRole('button', { name: 'Tue' })).toHaveAttribute('aria-pressed', 'false');
    fireEvent.click(within(days).getByRole('button', { name: 'Tue' }));
    await waitFor(() => expect(save).toHaveBeenCalledTimes(1));
    const body = save.mock.calls[0]![0] as any;
    expect(body).toMatchObject({ target: 'AMC 10', exam_date: '2027-11-05', goal_score: 120, hours: 6 });
    expect(body.details).toEqual({ days_per_week: 3, experience: 'taken', study_days: [0, 1, 2, 4] });

    // A typed value saves when the field is left.
    const goal = screen.getByRole('spinbutton', { name: 'Goal score' });
    fireEvent.change(goal, { target: { value: '126' } });
    expect(save).toHaveBeenCalledTimes(1);
    fireEvent.blur(goal);
    await waitFor(() => expect(save).toHaveBeenCalledTimes(2));
    expect((save.mock.calls[1]![0] as any).goal_score).toBe(126);

    // Changing the contest moves the date and goal to that contest's.
    fireEvent.click(screen.getByRole('radio', { name: 'AIME' }));
    await waitFor(() => expect(save).toHaveBeenCalledTimes(3));
    expect(save.mock.calls[2]![0]).toMatchObject({ target: 'AIME', exam_date: '2027-02-05', goal_score: 7 });

    for (const name of ['Exam date', 'Hours a week', 'Last real score', 'Books, courses, sites', 'Anything else']) {
      expect(screen.getByLabelText(name)).toBeInTheDocument();
    }
    expect(screen.getByRole('radiogroup', { name: 'Geometry' })).toBeInTheDocument();
    expect(screen.getByRole('group', { name: 'Topics you are weak at' })).toBeInTheDocument();
  });
});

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

describe('Solving: AIME choices and where the technique shows', () => {
  it('turns the AIME choices off', async () => {
    const update = open('solving');
    fireEvent.click(await screen.findByRole('switch', { name: 'Answer choices on AIME problems' }));
    expect(update).toHaveBeenCalledWith({ aime_choices: false });
  });

  it('adds and takes away the places the technique is shown', async () => {
    const update = open('solving', { technique_in: ['learn'] });
    const places = await screen.findByRole('group', { name: 'Show the technique at the top' });
    expect(within(places).getByRole('button', { name: 'Learn sets' })).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(within(places).getByRole('button', { name: 'Review sets' }));
    expect(update).toHaveBeenCalledWith({ technique_in: ['learn', 'review'] });
    // Held while it saves, then free again.
    const learn = within(places).getByRole('button', { name: 'Learn sets' });
    await waitFor(() => expect(learn).toBeEnabled());
    fireEvent.click(learn);
    expect(update).toHaveBeenLastCalledWith({ technique_in: [] });
  });
});
