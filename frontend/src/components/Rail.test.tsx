/**
 * The rail: the AMC site's seven destinations in two folding sections, the
 * count of reviews due on Review, how much of the bank is solved in the foot,
 * and, on a phone, nothing: the top bar's menu has the destinations there.
 */
import { fireEvent, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { Rail } from './Rail';
import { forgetAmcSummary } from '@/hooks/useAmcSummary';
import { amc, type Dashboard } from '@/services/amc';
import { renderWithProviders } from '@/test/render';
import { setMatchMedia } from '@/test/media';

function summary(overrides: Partial<Dashboard['stats']> = {}): Dashboard {
  return {
    rating: { value: 4.2, out_of: 12, contests: null, sets: 4.2, contest_share: 0, sittings: 0, answered: 15 },
    stats: {
      solved: 12, attempted: 15, total: 60, accuracy: 0.8, streak: 3, due: 4, in_review: 5,
      mastered: 1, minutes: 30, mocks: 1, ...overrides,
    },
    target: 'AMC 10',
    goal: 105,
    projected: { 'AMC 10': 96, 'AMC 12': 80, AIME: 4 },
    projection_min: 5,
    categories: [],
    weakest: [],
    next_problem: null,
    performance: {
      this_week: { answered: 0, correct: 0, accuracy: null, revealed: 0, minutes: 0, avg_seconds: null, days: 0, hardest: null },
      last_week: { answered: 0, correct: 0, accuracy: null, revealed: 0, minutes: 0, avg_seconds: null, days: 0, hardest: null },
      days: [],
      mocks: [],
      notes: [],
      summary: { tone: 'flat', text: 'Nothing answered in the last two weeks.' },
      latest: null,
    },
    plan: null,
    last_mock: null,
  };
}

beforeEach(() => {
  forgetAmcSummary();
  localStorage.clear();
  setMatchMedia({ '(max-width: 640px)': false });
  vi.spyOn(amc, 'dashboard').mockResolvedValue({ success: true, ...summary() });
});

afterEach(() => {
  vi.restoreAllMocks();
  forgetAmcSummary();
});

const nav = () => screen.getByRole('navigation', { name: 'Main' });

describe('the rail', () => {
  it('lists the AMC destinations under Prep and Practice', () => {
    renderWithProviders(<Rail />);
    const prep = within(screen.getByRole('region', { name: 'Prep' }));
    const practice = within(screen.getByRole('region', { name: 'Practice' }));
    expect(prep.getByRole('link', { name: /Dashboard/ })).toHaveAttribute('href', '/dashboard');
    expect(prep.getByRole('link', { name: /Review/ })).toHaveAttribute('href', '/review');
    expect(prep.getByRole('link', { name: /Study Plan/ })).toHaveAttribute('href', '/study-plan');
    // Resources (the formula sheet and the outside links) closes the Prep list.
    const prepLinks = prep.getAllByRole('link');
    expect(prepLinks[prepLinks.length - 1]).toHaveAccessibleName(/Resources/);
    expect(prepLinks[prepLinks.length - 1]).toHaveAttribute('href', '/resources');
    const practiceLinks: [string, string][] = [['Guide', '/guide'], ['Problems', '/problems'], ['Topics', '/topics'],
      ['Mock Contests', '/mock-contests'], ['Past Contests', '/contests']];
    for (const [name, href] of practiceLinks) {
      expect(practice.getByRole('link', { name: new RegExp(name) })).toHaveAttribute('href', href);
    }
    // Search is the top bar's job, and Posts is reached by its address.
    expect(practice.queryByRole('link', { name: /Posts/ })).toBeNull();
    expect(practice.queryByRole('link', { name: /^Search/ })).toBeNull();
  });

  it('shows the solved count in the foot, and no count of reviews due', async () => {
    renderWithProviders(<Rail />);
    expect(await screen.findByText('12 of 60 solved')).toBeInTheDocument();
    expect(within(nav()).queryByText('4')).toBeNull();
    expect(nav().querySelector('.rail-due')).toBeNull();
    expect(screen.getByText('AMC 10 ≈ 96')).toBeInTheDocument();
  });

  it('lights the section for a detail page under it', () => {
    renderWithProviders(<Rail />, { route: '/problems/step-10-01' });
    expect(screen.getByRole('link', { name: /Problems/ })).toHaveClass('active');
  });

  it('folds a section under its heading', () => {
    renderWithProviders(<Rail />);
    fireEvent.click(screen.getByRole('button', { name: 'Practice' }));
    expect(screen.queryByRole('link', { name: /Topics/ })).toBeNull();
    expect(screen.getByRole('link', { name: /Dashboard/ })).toBeInTheDocument();
  });

  it('draws nothing on a phone, where the top bar has the menu', () => {
    setMatchMedia({ '(max-width: 640px)': true });
    renderWithProviders(<Rail />);
    expect(screen.queryByRole('navigation', { name: 'Main' })).not.toBeInTheDocument();
  });
});

describe('Signing out from the rail', () => {
  it('is one click on the button beside Settings', async () => {
    const signOut = vi.fn(async () => {});
    renderWithProviders(<Rail />, { auth: { signOut } });
    fireEvent.click(await screen.findByRole('button', { name: 'Sign out' }));
    expect(signOut).toHaveBeenCalledTimes(1);
  });
});
