/**
 * Every AMC page renders from what the API really sends.
 *
 * The fixtures in src/test/fixtures/amc are responses captured from the
 * backend for an account seeded with scripts/seed_amc_history.py (trimmed to
 * keep them small), so a page that reads a field the server no longer sends,
 * or crashes on a shape it really gets, fails here rather than in the browser.
 */
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { NoticesProvider } from '@/components';
import { AuthContext, SettingsContext, type AuthValue } from '@/context/contexts';
import { settingsValue } from '@/test/render';
import { amc } from '@/services/amc';
import contest from '@/test/fixtures/amc/contest.json';
import contests from '@/test/fixtures/amc/contests.json';
import dashboard from '@/test/fixtures/amc/dashboard.json';
import insights from '@/test/fixtures/amc/insights.json';
import mock from '@/test/fixtures/amc/mock.json';
import plan from '@/test/fixtures/amc/plan.json';
import problem from '@/test/fixtures/amc/problem.json';
import problems from '@/test/fixtures/amc/problems.json';
import review from '@/test/fixtures/amc/review.json';
import scoreplan from '@/test/fixtures/amc/scoreplan.json';
import search from '@/test/fixtures/amc/search.json';
import strategies from '@/test/fixtures/amc/strategies.json';
import topic from '@/test/fixtures/amc/topic.json';
import topics from '@/test/fixtures/amc/topics.json';
import weak from '@/test/fixtures/amc/weak.json';
import Contests from './Contests';
import Dashboard from './Dashboard';
import MockContests from './MockContests';
import MockResult from './MockResult';
import Problem from './Problem';
import PracticeSet from './PracticeSet';
import RatingScale from './RatingScale';
import Problems from './Problems';
import { activePracticeSet, isActiveSetLink, writePracticeSet } from './practiceSetStore';
import Review from './Review';
import { writeReviewSet } from './reviewSet';
import { forgetAmcSummary } from '@/hooks/useAmcSummary';
import ScorePlan from './ScorePlan';
import Search from './Search';
import StudyPlan from './StudyPlan';
import Topic from './Topic';
import Topics from './Topics';

// The dashboard's greeting reads the nametag, which needs the settings and
// stats providers; the page's own data is what is under test here.
vi.mock('@/hooks/useNametag', () => ({
  useNametag: () => ({ name: 'student', avatar: '', title: null, rank: null, automatic: null, titles: [] }),
}));

/* eslint-disable @typescript-eslint/no-explicit-any */
const reply = (body: unknown) => vi.fn().mockResolvedValue(body as any);

/** The four position drills, as GET /api/amc/drills sends them. */
const DRILLS = [[1, 10, 42, 15], [11, 15, 57, 10], [16, 20, 70, 6], [21, 25, 100, 2]].map(([from, to, minutes, expected]) => ({
  id: `positions-${from}-${to}`, name: `Problems ${from}–${to}`, from, to, level: 'AMC 10', count: 20, about: 'About it.',
  total_seconds: minutes! * 60, minutes, contest_minutes: 60, expected, rating: [2, 4],
}));

beforeEach(() => {
  const stubs: Partial<Record<keyof typeof amc, unknown>> = {
    dashboard: reply(dashboard),
    insights: reply(insights),
    review: reply(review),
    weakBank: reply(weak),
    plan: reply(plan),
    problems: reply(problems),
    problem: reply(problem),
    topics: reply(topics),
    topic: reply(topic),
    strategies: reply(strategies),
    contests: reply(contests),
    contest: reply(contest),
    mock: reply(mock),
    scorePlan: reply(scoreplan),
    search: reply(search),
    aiStatus: reply({ success: true, available: false, provider: '', model: '', used: 0, limit: 0 }),
    startSet: vi.fn().mockImplementation((set: { problems: string[] }) =>
      Promise.resolve({ success: true, id: 'run-1', problems: set.problems })),
    finishSet: reply({ success: true, report: null }),
    check: reply({ success: false, message: 'stub' }),
    markDay: reply({ success: false, message: 'stub' }),
    sets: reply({ success: true, sets: [], by_mode: [] }),
    drills: reply({ success: true, level: 'AMC 10', drills: DRILLS }),
    editDay: reply({ success: false, message: 'stub' }),
    moveBlock: reply({ success: false, message: 'stub' }),
    tutor: reply({ success: true, teachable: false, run: null, lesson: null }),
  };
  const target = amc as unknown as Record<string, (...args: unknown[]) => unknown>;
  for (const [name, fn] of Object.entries(stubs)) vi.spyOn(target, name).mockImplementation(fn as any);
});

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
  sessionStorage.clear();
});

const SIGNED_IN = {
  status: 'authenticated', username: 'student', profileComplete: true, emailVerified: true, avatar: '',
} as unknown as AuthValue;

/** The route a test ended up on. */
function WhereAmI() {
  const at = useLocation();
  return <p data-testid="where">{at.pathname + at.search}</p>;
}

function show(path: string, route: string, element: React.ReactElement) {
  render(
    <AuthContext.Provider value={SIGNED_IN}>
      <NoticesProvider>
        <MemoryRouter initialEntries={[path]}>
          <Routes><Route path={route} element={element} /></Routes>
        </MemoryRouter>
      </NoticesProvider>
    </AuthContext.Provider>,
  );
}

/** The page settled: something from the fixture is on screen and no error is. */
async function settled(text: string | RegExp) {
  expect((await screen.findAllByText(text, undefined, { timeout: 3000 })).length).toBeGreaterThan(0);
  expect(screen.queryByText(/Could not load/i)).not.toBeInTheDocument();
}

describe('AMC pages render the API as it is', () => {
  it('Dashboard', async () => {
    show('/dashboard', '/dashboard', <Dashboard />);
    await settled(new RegExp(dashboard.weakest[0]!.name));
    expect(amc.dashboard).toHaveBeenCalled();
  });

  it('Dashboard: tick, untick, and mark the day complete once every item is ticked', async () => {
    const plan = dashboard.plan!;
    const ticked = plan.today.map((i) => ({ ...i, done: true }));
    const ready = { ...plan.day, ready: true };
    vi.spyOn(amc, 'check').mockImplementation((key: string, done: boolean) => Promise.resolve({
      success: true, today: done ? ticked : ticked.map((i) => (i.key === key ? { ...i, done: false } : i)),
      day: done ? ready : { ...plan.day, ready: false }, consistency: plan.consistency,
    } as any));
    vi.spyOn(amc, 'markDay').mockImplementation((done: boolean) => Promise.resolve({
      success: true, today: ticked, day: { ...ready, complete: done, completed_at: done ? '2026-11-12T20:00:00' : null },
      consistency: plan.consistency,
    } as any));
    show('/dashboard', '/dashboard', <Dashboard />);
    await settled(/2 of 3 ticked/);
    expect(screen.getByText(/trimmed to about 50 minutes/)).toBeInTheDocument();
    const open = plan.today.find((i) => !i.done)!;
    fireEvent.click(screen.getByRole('button', { name: `Mark "${open.label}" done` }));
    expect(amc.check).toHaveBeenCalledWith(open.key, true);
    fireEvent.click(await screen.findByRole('button', { name: 'Mark the day complete' }));
    // Asked first; nothing is stored until it is confirmed.
    expect(await screen.findByText('Mark today complete?')).toBeInTheDocument();
    expect(amc.markDay).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Mark complete' }));
    expect(await screen.findByText('Day complete.')).toBeInTheDocument();
    expect(amc.markDay).toHaveBeenCalledWith(true);
    // An item can still be unticked, which reopens the day.
    fireEvent.click(screen.getByRole('button', { name: `Mark "${plan.today[0]!.label}" not done` }));
    expect(amc.check).toHaveBeenLastCalledWith(plan.today[0]!.key, false);
    expect(await screen.findByText(/2 of 3 ticked/)).toBeInTheDocument();
  });

  it('Review: the error log and the weak-topics set', async () => {
    show('/review', '/review', <Review />);
    await settled(new RegExp(weak.topics[0]!.name));
    expect(amc.review).toHaveBeenCalled();
    expect(amc.weakBank).toHaveBeenCalledWith(true, 0);
  });

  it('Review: a long backlog is started twelve at a time', async () => {
    const due = Array.from({ length: 25 }, (_, i) => ({ ...review.due[0]!, id: `p-${i}` }));
    vi.spyOn(amc, 'review').mockResolvedValue({ ...review, due, success: true } as any);
    render(
      <AuthContext.Provider value={SIGNED_IN}>
        <NoticesProvider>
          <MemoryRouter initialEntries={['/review']}>
            <Routes>
              <Route path="/review" element={<Review />} />
              <Route path="/problems/:problemId" element={<p>opened problem</p>} />
            </Routes>
          </MemoryRouter>
        </NoticesProvider>
      </AuthContext.Provider>,
    );
    fireEvent.click(await screen.findByRole('button', { name: 'Start a review set (12)' }));
    expect(await screen.findByText('opened problem')).toBeInTheDocument();
    const walk = JSON.parse(sessionStorage.getItem('amc-review-set') ?? '{}');
    expect(walk.ids).toEqual(due.slice(0, 12).map((d) => d.id));
    // Recorded on the account as dealt, so its report is about these twelve.
    expect(walk.runId).toBe('run-1');
    expect(amc.startSet).toHaveBeenCalledWith({ kind: 'review', problems: due.slice(0, 12).map((d) => d.id) });
  });

  it('Study plan', async () => {
    show('/study-plan', '/study-plan', <StudyPlan />);
    await settled(/AMC 10/);
    expect(amc.plan).toHaveBeenCalled();
  });

  it('Study plan: clicking a day offers what it can become, and changes it', async () => {
    const block = { kind: 'review', label: 'Review set', detail: '', minutes: 15, count: 5, to: '/review?start=1' };
    const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((weekday, i) => ({
      date: `2030-01-${String(7 + i).padStart(2, '0')}`, weekday, rest: weekday === 'Wed', planned_rest: weekday === 'Wed',
      edit: null, minutes: weekday === 'Wed' ? 0 : 15, blocks: weekday === 'Wed' ? [] : [block], today: i === 0, past: false,
    }));
    const withDays = (ds: typeof days) => ({
      ...plan, weeks: plan.weeks.map((w) => (w.current ? { ...w, days: ds } : w)),
    });
    vi.spyOn(amc, 'plan').mockResolvedValue(withDays(days) as any);
    const changed = days.map((d) => (d.weekday === 'Wed'
      ? { ...d, rest: false, minutes: 15, blocks: [block], edit: { kind: 'study' as const, extra: 0 } } : d));
    vi.spyOn(amc, 'editDay').mockResolvedValue(withDays(changed as any) as any);
    show('/study-plan', '/study-plan', <StudyPlan />);
    fireEvent.click(await screen.findByRole('button', { name: /^Change Wed/ }));
    const menu = screen.getByRole('menu');
    // A rest day can become a study day, a full one, or a mock day.
    expect(within(menu).getAllByRole('menuitem').map((b) => b.textContent)).toEqual([
      expect.stringContaining('Make it a study day'), expect.stringContaining('Fill it up'),
      expect.stringContaining('Sit a mock this day'),
    ]);
    fireEvent.click(within(menu).getByRole('menuitem', { name: /Make it a study day/ }));
    await waitFor(() => expect(amc.editDay).toHaveBeenCalledWith('2030-01-09', 'study'));
    expect(await screen.findByText('Study day')).toBeInTheDocument();
    // A study day offers one more set, a break, a mock, and (once changed) back to the plan.
    fireEvent.click(screen.getByRole('button', { name: /^Change Wed/ }));
    const names = within(screen.getByRole('menu')).getAllByRole('menuitem').map((b) => b.textContent ?? '');
    expect(names.some((n) => n.includes('Add one more set'))).toBe(true);
    expect(names.some((n) => n.includes('Make it a break day'))).toBe(true);
    expect(names.some((n) => n.includes('Back to the plan'))).toBe(true);
  });

  it('Study plan: making a plan asks the study days, topics a week and the kind of drill', async () => {
    vi.spyOn(amc, 'plan').mockResolvedValue({ ...plan, plan: null, weeks: [], today: [] } as any);
    vi.spyOn(amc, 'topics').mockResolvedValue({ success: true, categories: [] } as any);
    const save = vi.spyOn(amc, 'savePlan').mockResolvedValue({ success: false, message: 'stop here' } as any);
    show('/study-plan', '/study-plan', <StudyPlan />);
    const days = await screen.findByRole('group', { name: 'Study days' });
    // Five hours a week to begin with: five study days, picked as the plan would.
    expect(within(days).getAllByRole('button').filter((b) => b.getAttribute('aria-pressed') === 'true')).toHaveLength(5);
    fireEvent.click(within(days).getByRole('button', { name: 'Sat: study day' }));
    fireEvent.click(within(days).getByRole('button', { name: 'Wed: break day' }));
    expect(within(days).getByRole('button', { name: 'Sat: break day' })).toHaveAttribute('aria-pressed', 'false');
    fireEvent.click(within(screen.getByRole('group', { name: 'Topics per week' })).getByRole('button', { name: '3' }));
    fireEvent.click(within(screen.getByRole('group', { name: 'Drills' })).getByRole('button', { name: 'Mixed' }));
    expect(screen.getByText(/shuffles the week's topics together/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Make my plan' }));
    await waitFor(() => expect(save).toHaveBeenCalled());
    expect(save.mock.calls[0]![0].details).toMatchObject({ study_days: [0, 1, 2, 3, 6], topics_per_week: 3, drill_style: 'mixed' });
  });

  it('Study plan: each day is a study day or a break day, switched in one tap', async () => {
    const block = { kind: 'review', label: 'Review set', detail: '', minutes: 15, count: 5, to: '/review?start=1' };
    const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((weekday, i) => ({
      date: `2030-01-${String(7 + i).padStart(2, '0')}`, weekday, rest: weekday === 'Wed', planned_rest: weekday === 'Wed',
      edit: null, minutes: weekday === 'Wed' ? 0 : 15, blocks: weekday === 'Wed' ? [] : [block], today: i === 1, past: i === 0,
    }));
    const withDays = (ds: typeof days) => ({ ...plan, weeks: plan.weeks.map((w) => (w.current ? { ...w, days: ds } : w)) });
    vi.spyOn(amc, 'plan').mockResolvedValue(withDays(days) as any);
    const rested = days.map((d) => (d.weekday === 'Thu'
      ? { ...d, rest: true, minutes: 0, blocks: [], edit: { kind: 'rest' as const, extra: 0 } } : d));
    vi.spyOn(amc, 'editDay').mockResolvedValue(withDays(rested as any) as any);
    show('/study-plan', '/study-plan', <StudyPlan />);
    const wed = await screen.findByRole('group', { name: /^Wed .*study or break/ });
    expect(within(wed).getByRole('button', { name: 'Break' })).toHaveAttribute('aria-pressed', 'true');
    // A day gone by has no switch.
    expect(screen.queryByRole('group', { name: /^Mon .*study or break/ })).toBeNull();
    const thu = screen.getByRole('group', { name: /^Thu .*study or break/ });
    fireEvent.click(within(thu).getByRole('button', { name: 'Break' }));
    await waitFor(() => expect(amc.editDay).toHaveBeenCalledWith('2030-01-10', 'rest'));
    await waitFor(() => expect(within(screen.getByRole('group', { name: /^Thu .*study or break/ }))
      .getByRole('button', { name: 'Break' })).toHaveAttribute('aria-pressed', 'true'));
    // The one already on is not sent again.
    fireEvent.click(within(screen.getByRole('group', { name: /^Wed .*study or break/ })).getByRole('button', { name: 'Break' }));
    expect(amc.editDay).toHaveBeenCalledTimes(1);
    // Back to a study day, as the plan had it: the change is dropped.
    fireEvent.click(within(screen.getByRole('group', { name: /^Thu .*study or break/ })).getByRole('button', { name: 'Study' }));
    await waitFor(() => expect(amc.editDay).toHaveBeenLastCalledWith('2030-01-10', 'reset'));
  });

  describe('Study plan: this week and the weakest topics', () => {
    const set = (id: string, name: string) => ({
      id, kind: 'practice', mode: 'timed', label: name, name, detail: '', minutes: 20, count: 5, to: `/practice/${id}` });
    const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((weekday, i) => ({
      date: `2030-01-${String(7 + i).padStart(2, '0')}`, weekday, rest: i === 2, planned_rest: i === 2, edit: null,
      minutes: i === 2 ? 0 : 40, blocks: i === 2 ? [] : [set(`${weekday}:a`, `${weekday} first`), set(`${weekday}:b`, `${weekday} second`)],
      today: i === 1, past: i === 0,
    }));
    const payload = (extra: object = {}) => ({
      ...plan, weeks: plan.weeks.map((w) => (w.current ? { ...w, days } : w)), ...extra,
    });

    it('a set is moved with Alt and the arrows, kept on the server, and a day gone by takes none', async () => {
      vi.spyOn(amc, 'plan').mockResolvedValue(payload() as any);
      const moved = vi.spyOn(amc, 'moveBlock').mockResolvedValue(payload() as any);
      show('/study-plan', '/study-plan', <StudyPlan />);
      const tue = (await screen.findByText('Tue first')).closest('a')!;
      fireEvent.keyDown(tue, { key: 'ArrowDown', altKey: true });
      await waitFor(() => expect(moved).toHaveBeenLastCalledWith('Tue:a', '2030-01-08', 1));
      fireEvent.keyDown(screen.getByText('Tue second').closest('a')!, { key: 'ArrowRight', altKey: true });
      await waitFor(() => expect(moved).toHaveBeenLastCalledWith('Tue:b', '2030-01-09', 0));
      await waitFor(() => expect(moved).toHaveBeenCalledTimes(2));
      // Not back to Monday, which has gone by, and nothing on Monday moves.
      fireEvent.keyDown(screen.getByText('Tue first').closest('a')!, { key: 'ArrowLeft', altKey: true });
      fireEvent.keyDown(screen.getByText('Mon first').closest('a')!, { key: 'ArrowRight', altKey: true });
      expect(moved).toHaveBeenCalledTimes(2);
    });

    it('a set is dragged to another day, and the drag does not open it', async () => {
      vi.spyOn(amc, 'plan').mockResolvedValue(payload() as any);
      const moved = vi.spyOn(amc, 'moveBlock').mockResolvedValue(payload() as any);
      show('/study-plan', '/study-plan', <StudyPlan />);
      const item = (await screen.findByText('Tue first')).closest('li')!;
      // Seven columns of 100 by 400, each day's two sets 50 high from 40 down.
      const rect = (left: number, top: number, width: number, height: number) => () => ({
        left, top, width, height, right: left + width, bottom: top + height, x: left, y: top, toJSON: () => ({}) });
      document.querySelectorAll<HTMLElement>('.am-wk-day').forEach((day, i) => {
        day.getBoundingClientRect = rect(i * 100, 0, 100, 400);
        day.querySelectorAll<HTMLElement>('[data-block]').forEach((el, n) => { el.getBoundingClientRect = rect(i * 100, 40 + n * 50, 100, 45); });
      });
      const mouse = { button: 0, isPrimary: true, pointerType: 'mouse', bubbles: true };
      const point = (type: string, x: number, y: number) => {
        const e = new MouseEvent(type, { ...mouse, clientX: x, clientY: y });
        Object.defineProperty(e, 'isPrimary', { value: true });
        Object.defineProperty(e, 'pointerType', { value: 'mouse' });
        return e;
      };
      fireEvent(item, point('pointerdown', 150, 50));
      fireEvent(window, point('pointermove', 350, 100));
      expect(document.querySelector('.am-wk-drag')).not.toBeNull();
      fireEvent(window, point('pointerup', 350, 100));
      expect(document.querySelector('.am-wk-drag')).toBeNull();
      await waitFor(() => expect(moved).toHaveBeenCalledWith('Tue:a', '2030-01-10', 1));
    });

    it('a rest day is dragged onto a study day, or moved with Alt and an arrow, and the two trade places', async () => {
      vi.spyOn(amc, 'plan').mockResolvedValue(payload() as any);
      const swapped = vi.spyOn(amc, 'swapDays').mockResolvedValue(payload() as any);
      const moved = vi.spyOn(amc, 'moveBlock').mockResolvedValue(payload() as any);
      show('/study-plan', '/study-plan', <StudyPlan />);
      const head = await screen.findByRole('button', { name: /^Change Wed/ });
      document.querySelectorAll<HTMLElement>('.am-wk-day').forEach((day, i) => {
        day.getBoundingClientRect = () => ({
          left: i * 100, top: 0, width: 100, height: 400, right: i * 100 + 100, bottom: 400, x: i * 100, y: 0, toJSON: () => ({}) });
      });
      const point = (type: string, x: number) => {
        const e = new MouseEvent(type, { button: 0, bubbles: true, clientX: x, clientY: 20 });
        Object.defineProperty(e, 'isPrimary', { value: true });
        Object.defineProperty(e, 'pointerType', { value: 'mouse' });
        return e;
      };
      const drag = (to: number) => {
        fireEvent(head, point('pointerdown', 250));
        fireEvent(window, point('pointermove', to));
        fireEvent(window, point('pointerup', to));
      };
      // Onto Monday, which has gone by: nothing. Onto Friday: the two trade.
      drag(50);
      expect(swapped).not.toHaveBeenCalled();
      drag(450);
      await waitFor(() => expect(swapped).toHaveBeenCalledWith('2030-01-09', '2030-01-11'));
      expect(moved).not.toHaveBeenCalled();
      // The reply (here, the week unchanged) is on the page before the next move.
      await waitFor(() => expect(document.querySelector('[data-day="2030-01-09"]')).toHaveClass('is-rest'));
      expect(swapped).toHaveBeenCalledTimes(1);
      fireEvent.keyDown(screen.getByRole('button', { name: /^Change Wed/ }), { key: 'ArrowRight', altKey: true });
      await waitFor(() => expect(swapped).toHaveBeenLastCalledWith('2030-01-09', '2030-01-10'));
    });

    it('each kind of weakness in a few words, and the five weakest topics or "Not enough data"', async () => {
      vi.spyOn(amc, 'plan').mockResolvedValue(payload({ weakest: [] }) as any);
      show('/study-plan', '/study-plan', <StudyPlan />);
      expect(await screen.findByText('Not enough data')).toBeInTheDocument();
      expect(screen.getByText('You get it right, but too slowly.')).toBeInTheDocument();
      cleanup();
      vi.spyOn(amc, 'plan').mockResolvedValue(payload({ weakest: [
        { id: 'circles', name: 'Weak circles', category: 'geometry', kind: 'speed', answered: 9, right: 2 }] }) as any);
      show('/study-plan', '/study-plan', <StudyPlan />);
      expect(await screen.findByText('Weak circles')).toBeInTheDocument();
      expect(screen.getByText('2 of 9 right')).toBeInTheDocument();
      expect(screen.queryByText('Not enough data')).toBeNull();
    });
  });

  it('Problems list', async () => {
    show('/problems', '/problems', <Problems />);
    await waitFor(() => expect(amc.problems).toHaveBeenCalled());
    await settled(new RegExp(problems.problems[0]!.topic_name));
  });

  it('One problem', async () => {
    show('/problems/step-10-01', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    expect(amc.problem).toHaveBeenCalledWith('step-10-01', {});
  });

  it('One problem, opened from a topic, asks for that topic\'s Previous and Next', async () => {
    show('/problems/step-10-01?topic=circles', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    expect(amc.problem).toHaveBeenCalledWith('step-10-01', { topic: 'circles' });
  });

  it('One problem, opened from a filtered list, asks for that list\'s Previous and Next', async () => {
    show('/problems/step-10-01?list=1&level=AMC+10&topic=circles&rating=3', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    expect(amc.problem).toHaveBeenCalledWith('step-10-01', { list: '1', level: 'AMC 10', topic: 'circles', rating: '3' });
  });

  it('The problems list links each problem with its filters', async () => {
    show('/problems?topic=circles&level=AMC+10', '/problems', <Problems />);
    await settled(new RegExp(problems.problems[0]!.topic_name));
    const link = document.querySelector(`a[href^="/problems/${problems.problems[0]!.id}?"]`);
    expect(link?.getAttribute('href')).toContain('list=1');
    expect(link?.getAttribute('href')).toContain('topic=circles');
    expect(link?.getAttribute('href')).toContain('level=AMC+10');
  });

  it('Topics: the four position drills lead the page, each timed and a link to its set', async () => {
    show('/topics', '/topics', <Topics />);
    expect(await screen.findByRole('heading', { name: 'Drills by position' })).toBeInTheDocument();
    for (const d of DRILLS) {
      expect(screen.getByRole('link', { name: `Start the ${d.name} drill` })).toHaveAttribute('href', `/practice/${d.id}?mode=timed`);
      expect(screen.getByText(`${d.minutes} min`)).toBeInTheDocument();
    }
  });

  it('Topics: a card per topic, no problem pills, and a dropdown to jump', async () => {
    show('/topics', '/topics', <Topics />);
    const first = topics.categories[0]!.topics[0]!;
    await settled(first.name);
    expect(document.querySelector('.am-pills')).toBeNull();
    const card = document.querySelector(`a.am-topic-card[href="/topics/${first.id}"]`);
    expect(card).not.toBeNull();
    expect(card).toHaveTextContent(String(first.problems));
    const menu = document.querySelector('details.am-jump-menu') as HTMLDetailsElement;
    expect(menu.open).toBe(false);
    fireEvent.click(screen.getByText('Jump to a topic'));
    expect(menu.open).toBe(true);
  });

  it('Topics: each card coloured by how often its problems are right first try', async () => {
    const [a, b, c, d, e] = topics.categories.flatMap((cat) => cat.topics);
    const tune = (t: typeof a, first_try: number | null, answered: number) => ({ ...t!, first_try, answered });
    const tuned = { ...topics, categories: [{ ...topics.categories[0]!, topics: [
      tune(a, 0.8, 10), tune(b, 0.65, 20), tune(c, 0.4, 5), tune(d, 0.39, 18), tune(e, null, 0),
    ] }] };
    vi.spyOn(amc, 'topics').mockResolvedValue({ ...tuned, success: true } as any);
    show('/topics', '/topics', <Topics />);
    await settled(a!.name);
    const band = (t: typeof a) => document.querySelector(`a.am-topic-card[href="/topics/${t!.id}"]`)?.getAttribute('data-acc');
    // Each band includes its lower edge.
    expect([band(a), band(b), band(c), band(d), band(e)]).toEqual(['blue', 'green', 'orange', 'red', 'none']);
    expect(document.querySelector(`a.am-topic-card[href="/topics/${a!.id}"]`)).toHaveTextContent('80% first try');
    expect(document.querySelector(`a.am-topic-card[href="/topics/${e!.id}"]`)).toHaveTextContent('Not tried');
    expect(screen.getByLabelText(/Card colours/)).toHaveTextContent('80–100%');
  });

  it('One topic, with its playbook', async () => {
    show('/topics/linear-equations', '/topics/:topicId', <Topic />);
    await settled(topic.topic.playbook[0]!.move);
    expect(amc.topic).toHaveBeenCalledWith('linear-equations');
  });

  it('Mock contests', async () => {
    show('/mock-contests', '/mock-contests', <MockContests />);
    await settled(contests.mocks[0]!.name);
  });

  it('Past contests', async () => {
    show('/contests', '/contests', <Contests />);
    await settled(String(contests.years[0]!.year));
    const first = contests.years[0]!.contests[0]!;
    expect(document.querySelector(`a[href="/contests/${first.id}"]`)).not.toBeNull();
  });

  it('A mock result', async () => {
    show(`/mocks/${mock.result.id}`, '/mocks/:mockId', <MockResult />);
    await settled(new RegExp(mock.contest.name));
    expect(screen.getAllByText(new RegExp(String(mock.result.score))).length).toBeGreaterThan(0);
  });

  it('Search', async () => {
    show('/search?q=triangle', '/search', <Search />);
    await waitFor(() => expect(document.querySelector(`a[href="/topics/${search.topics[0]!.id}"]`)).not.toBeNull());
    expect(amc.search).toHaveBeenCalledWith('triangle', 40);
    expect(screen.queryByText(/Could not load/i)).not.toBeInTheDocument();
  });
});

describe('Reviewing a miss', () => {
  const missed = {
    ...problem,
    attempts: [{ answer: 'B', at: '2026-11-01T17:00:00', correct: false, seconds: 60, source: 'practice' },
               { answer: 'D', at: '2026-11-04T17:00:00', correct: true, seconds: 40, source: 'review' }],
  };

  it("shows neither the old wrong answer nor the key before it is answered", async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue({ ...missed, success: true } as any);
    show('/problems/step-10-01?review=1', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    expect(await screen.findByText('missed')).toBeInTheDocument();
    expect(screen.getByText('right')).toBeInTheDocument();
    expect(screen.queryByText(/B ✗/)).not.toBeInTheDocument();
    expect(screen.queryByText(/D ✓/)).not.toBeInTheDocument();
  });

  it('says where it is in the review set', async () => {
    sessionStorage.setItem('amc-review-set', JSON.stringify(['step-10-00', 'step-10-01', 'step-10-02']));
    vi.spyOn(amc, 'problem').mockResolvedValue({ ...missed, success: true } as any);
    show('/problems/step-10-01?review=1', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    expect(screen.getByText(/Review set, 2 of 3/)).toBeInTheDocument();
    sessionStorage.removeItem('amc-review-set');
  });

  it('keeps the full history when browsing a problem already answered', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue({ ...missed, success: true } as any);
    show('/problems/step-10-01', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    expect(await screen.findByText(/B ✗/)).toBeInTheDocument();
  });
});

describe('A set keeps its answers through a refresh', () => {
  const walk = (runId: string | null) =>
    writePracticeSet({ ids: ['step-10-01', 'step-10-02'], topic: 'circles', mode: 'practice', title: 'Practice set',
                       seconds: null, hideTopic: false, size: null, deadline: null, runId });
  /** A choice by its letter (the math in its name is beyond jsdom's name lookup). */
  const choice = (letter: string) => document.querySelectorAll('.am-choice')['ABCDE'.indexOf(letter)]!;
  const withAttempt = (setId: string, answer = 'B', correct = false) => ({
    ...problem, success: true,
    attempts: [{ answer, correct, at: '2026-11-12T10:00:00', seconds: 95, source: 'practice', set_id: setId }],
  });

  it('shows the answer given in this set again, checked, after a refresh', async () => {
    walk('run-7');
    vi.spyOn(amc, 'problem').mockResolvedValue(withAttempt('run-7') as any);
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    expect(await screen.findByText('Not quite.')).toBeInTheDocument();
    expect(choice('B')).toHaveClass('is-wrong');
    expect(screen.queryByRole('button', { name: 'Check answer' })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Next problem →' })).toBeInTheDocument();
  });

  it('shows a right answer with the time it took', async () => {
    walk('run-7');
    vi.spyOn(amc, 'problem').mockResolvedValue(withAttempt('run-7', 'D', true) as any);
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    expect(await screen.findByText('Correct.')).toBeInTheDocument();
    expect(screen.getByText(/Solved in 1:35/)).toBeInTheDocument();
  });

  it('shows a solution revealed in this set as revealed', async () => {
    walk('run-7');
    vi.spyOn(amc, 'problem').mockResolvedValue({
      ...withAttempt('run-7', '', false), attempts: [{ answer: '', correct: false, at: '2026-11-12T10:00:00',
                                                       seconds: 0, source: 'reveal', set_id: 'run-7' }],
    } as any);
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    expect(await screen.findByText(/Revealed\./)).toBeInTheDocument();
  });

  it('starts fresh in a new set, or with an answer from another set', async () => {
    walk('run-8');
    vi.spyOn(amc, 'problem').mockResolvedValue(withAttempt('run-7') as any);
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    expect(screen.getByRole('button', { name: 'Check answer' })).toBeInTheDocument();
    expect(screen.queryByText('Not quite.')).not.toBeInTheDocument();
  });

  it('keeps a pick not yet checked through a refresh, and drops it once checked', async () => {
    walk('run-7');
    vi.spyOn(amc, 'problem').mockResolvedValue({ ...problem, attempts: [], success: true } as any);
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    fireEvent.click(choice('C'));
    cleanup();
    // The refresh: the same tab, a new page.
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    expect(choice('C')).toHaveAttribute('aria-checked', 'true');
    vi.spyOn(amc, 'attempt').mockResolvedValue({
      success: true, correct: false, given: 'C', problem: { ...problem.problem, answer: 'D' }, review: null, moved: false,
    } as any);
    fireEvent.click(screen.getByRole('button', { name: 'Check answer' }));
    await screen.findByText('Not quite.');
    expect(JSON.parse(sessionStorage.getItem('amc-set-drafts') ?? '{}')).toEqual({});
  });

  it('keeps a review set\'s answers too', async () => {
    writeReviewSet(['step-10-01', 'step-10-02'], 'run-r');
    vi.spyOn(amc, 'problem').mockResolvedValue({
      ...withAttempt('run-r', 'D', true),
      attempts: [{ answer: 'D', correct: true, at: '2026-11-12T10:00:00', seconds: 40, source: 'review', set_id: 'run-r' }],
    } as any);
    show('/problems/step-10-01?review=1', '/problems/:problemId', <Problem />);
    expect(await screen.findByText('Correct.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Next in the set →' })).toBeInTheDocument();
  });
});

describe('A mixed set', () => {
  const mixed = () => writePracticeSet({ ids: ['step-10-01', 'step-10-02'], topic: 'exponents', mode: 'mixed',
                                         title: 'Mixed set', seconds: null, hideTopic: true, size: null,
                                         deadline: null, runId: 'run-m' });

  it('shows neither the topic nor the technique until the problem is answered', async () => {
    mixed();
    vi.spyOn(amc, 'problem').mockResolvedValue({ ...problem, attempts: [], success: true } as any);
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    const p = problem.problem;
    expect(screen.queryByText(p.topic_name)).not.toBeInTheDocument();
    expect(screen.queryByText(p.technique_name)).not.toBeInTheDocument();
    expect(screen.queryByText(p.category_name)).not.toBeInTheDocument();
    expect(screen.queryByText('Same topic')).not.toBeInTheDocument();
    expect(screen.getByText('Hidden until you answer')).toBeInTheDocument();
  });

  it('shows them once it is answered', async () => {
    mixed();
    vi.spyOn(amc, 'problem').mockResolvedValue({
      ...problem, success: true,
      attempts: [{ answer: 'D', correct: true, at: '2026-11-12T10:00:00', seconds: 30, source: 'practice', set_id: 'run-m' }],
    } as any);
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    expect(await screen.findByText('Correct.')).toBeInTheDocument();
    expect(screen.getByText(problem.problem.technique_name)).toBeInTheDocument();
    expect(screen.getAllByText(problem.problem.topic_name).length).toBeGreaterThan(0);
  });
});

describe('Too challenging?', () => {
  const far = { level: 4, rating: 9, near: 1, out_of_reach: true, returns_at: 8 };

  it('is offered on a problem the model calls within reach too, in red', async () => {
    show('/problems/step-10-01', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    const button = await screen.findByRole('button', { name: 'Too challenging?' });
    expect(button).toHaveClass('am-btn-alarm');
  });

  it('asks first, then puts an out-of-reach problem on hold', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue({ ...problem, reach: far, success: true } as any);
    const park = vi.spyOn(amc, 'parkReview').mockResolvedValue({ success: true, reach: far } as any);
    show('/problems/step-10-01', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    // Cancelling changes nothing.
    fireEvent.click(await screen.findByRole('button', { name: 'Too challenging?' }));
    expect(await screen.findByText('Put this problem on hold?')).toBeInTheDocument();
    expect(screen.getByText(/reaches about 8/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Keep it' }));
    await waitFor(() => expect(screen.queryByText('Put this problem on hold?')).not.toBeInTheDocument());
    expect(park).not.toHaveBeenCalled();
    // Confirming sends it.
    fireEvent.click(screen.getByRole('button', { name: 'Too challenging?' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Put on hold' }));
    await waitFor(() => expect(park).toHaveBeenCalledWith('step-10-01'));
  });

  /** The problem page with the address shown, and the pages a skip can land on. */
  function walkFrom(path: string) {
    render(
      <AuthContext.Provider value={SIGNED_IN}>
        <NoticesProvider>
          <MemoryRouter initialEntries={[path]}>
            <Routes>
              <Route path="/problems/:problemId" element={<><Problem /><WhereAmI /></>} />
              <Route path="/practice/:topicId" element={<WhereAmI />} />
              <Route path="/review" element={<WhereAmI />} />
            </Routes>
          </MemoryRouter>
        </NoticesProvider>
      </AuthContext.Provider>,
    );
  }

  async function holdIt(say: RegExp) {
    vi.spyOn(amc, 'parkReview').mockResolvedValue({ success: true, reach: far } as any);
    fireEvent.click(await screen.findByRole('button', { name: 'Too challenging?' }));
    expect(await screen.findByText(say)).toBeInTheDocument();
    fireEvent.click(await screen.findByRole('button', { name: 'Put on hold' }));
  }

  it('goes straight on to the next problem in the set once confirmed', async () => {
    writePracticeSet({ ids: ['step-10-01', 'step-10-02'], topic: 'circles', mode: 'practice', title: 'Practice set',
                       seconds: null, hideTopic: false, size: null, deadline: null, runId: 'run-1' });
    vi.spyOn(amc, 'problem').mockResolvedValue({ ...problem, reach: far, success: true } as any);
    walkFrom('/problems/step-10-01?set=1');
    await settled(/What is the value of/);
    await holdIt(/go straight on to the next problem/);
    await waitFor(() => expect(screen.getByTestId('where')).toHaveTextContent('/problems/step-10-02?set=1'));
  });

  it('finishes the set when it was the last one', async () => {
    writePracticeSet({ ids: ['step-10-00', 'step-10-01'], topic: 'circles', mode: 'practice', title: 'Practice set',
                       seconds: null, hideTopic: false, size: null, deadline: null, runId: 'run-1' });
    vi.spyOn(amc, 'problem').mockResolvedValue({ ...problem, reach: far, success: true } as any);
    walkFrom('/problems/step-10-01?set=1');
    await settled(/What is the value of/);
    await holdIt(/the set finishes/);
    await waitFor(() => expect(screen.getByTestId('where')).toHaveTextContent('/practice/circles?mode=practice&done=1&run=run-1'));
    expect(amc.finishSet).toHaveBeenCalledWith('run-1', false);
  });

  it('goes on to the next problem in the list it was opened from', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue({ ...problem, reach: far, next: 'step-10-02', success: true } as any);
    walkFrom('/problems/step-10-01?topic=exponents');
    await settled(/What is the value of/);
    await holdIt(/go straight on to the next problem/);
    await waitFor(() => expect(screen.getByTestId('where')).toHaveTextContent('/problems/step-10-02?topic=exponents'));
  });

  it('says when a problem on hold comes back, and is not offered again', async () => {
    const held = { ...problem.related[0], stage: 0, due: '2026-11-12', review_status: 'parked', note: '', misses: 1,
                   overdue: false, is_due: false, topic_missed: 0, topic_tried: 0, parked_at: '2026-11-12T10:00:00' };
    vi.spyOn(amc, 'problem').mockResolvedValue({ ...problem, reach: far, review: held, success: true } as any);
    show('/problems/step-10-01', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    expect(await screen.findByText(/On hold\. It comes back when your level here reaches about 8 \(now 4\)/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Too challenging?' })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Bring it back now' })).toBeInTheDocument();
  });

  it('lists what is on hold on the Review page, with the level it comes back at', async () => {
    const held = { ...review.due[0]!, review_status: 'parked', is_due: false, overdue: false,
                   reach: { ...far, level: 6.2 } };
    vi.spyOn(amc, 'review').mockResolvedValue({ ...review, parked: [held], success: true } as any);
    show('/review', '/review', <Review />);
    fireEvent.click(await screen.findByRole('tab', { name: /On hold/ }));
    expect(await screen.findByText(/back at level 8 \(now 6.2\)/)).toBeInTheDocument();
  });
});


describe('A topic practice set', () => {
  const summary = (n: number) => ({
    ...problems.problems[0]!, id: `step-10-0${n}`, source: `Step drill #${n}`, topic: 'circles', topic_name: 'Circles',
    rating: 4, status: 'new', level_of: 2,
  });
  const payload = (mode: string) => ({
    success: true, topic: { id: 'circles', name: 'Circles', category: 'geometry' }, mode,
    title: mode === 'mixed' ? 'Mixed set' : 'Timed set', instructions: 'Eight problems.',
    seconds: mode === 'timed' ? 180 : null, hide_topic: mode === 'mixed', level: 'AMC 10',
    mix: [{ level: 2, share: 1 }], suggested: 'timed',
    modes: [{ id: 'timed', title: 'Timed set' }, { id: 'mixed', title: 'Mixed set' }],
    problems: Array.from({ length: 8 }, (_, i) => summary(i + 1)),
  });

  it('lists eight, hides the topic on a mixed set, and starts the walk', async () => {
    vi.spyOn(amc, 'topicSet').mockResolvedValue(payload('mixed') as any);
    show('/practice/circles?mode=mixed', '/practice/:topicId', <PracticeSet />);
    await settled('Mixed set');
    expect(screen.getAllByText(/Step drill #/)).toHaveLength(8);
    expect(screen.queryByText('Circles', { selector: '.am-set-main span' })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Start set' }));
    await waitFor(() => expect(sessionStorage.getItem('amc-practice-set')).not.toBeNull());
    const walk = JSON.parse(sessionStorage.getItem('amc-practice-set')!);
    expect(walk.ids).toHaveLength(8);
    expect(walk.runId).toBe('run-1');
    expect(amc.startSet).toHaveBeenCalledWith(expect.objectContaining({ kind: 'practice', topic: 'circles', mode: 'mixed' }));
  });

  it('starts the walk even when the set cannot be recorded', async () => {
    vi.spyOn(amc, 'topicSet').mockResolvedValue(payload('mixed') as any);
    vi.spyOn(amc, 'startSet').mockRejectedValue(new Error('offline'));
    show('/practice/circles?mode=mixed', '/practice/:topicId', <PracticeSet />);
    await settled('Mixed set');
    fireEvent.click(screen.getByRole('button', { name: 'Start set' }));
    await waitFor(() => expect(sessionStorage.getItem('amc-practice-set')).not.toBeNull());
    expect(JSON.parse(sessionStorage.getItem('amc-practice-set')!).runId).toBeNull();
  });

  it('reports a finished set from the set as stored, not from lifetime status', async () => {
    vi.spyOn(amc, 'topicSet').mockResolvedValue(payload('timed') as any);
    const row = (n: number, result: string, given: string, answer: string) => ({
      n, id: `step-10-0${n}`, source: `Step drill #${n}`, topic: 'circles', topic_name: 'Circles', category: 'geometry',
      technique_name: 'Power of a point', rating: 4, level_of: 2, result, given, answer, seconds: 90, par: 180,
      slow: false, over_pace: false, chance: 0.8, careless: result === 'wrong', stretch: false,
      seen_before: n === 1, before: n === 1 ? 'right' : null, review: null,
    });
    vi.spyOn(amc, 'setReport').mockResolvedValue({
      success: true,
      report: {
        id: 'run-9', kind: 'practice', mode: 'timed', title: 'Timed set', topic: 'circles', topic_name: 'Circles',
        started_at: '2026-11-12T10:00:00', finished_at: '2026-11-12T10:20:00', time_up: false,
        total: 3, right: 1, wrong: 1, revealed: 0, skipped: 1, unanswered: 0, answered: 2, accuracy: 0.5, finished: true,
        seconds: 540, per_problem: 180, used: 180, expected: 2.4, verdict: 'Below what you usually do.',
        notes: [{ kind: 'careless', text: '1 missed that you usually get right (#1).', ids: ['step-10-01'] }],
        problems: [row(1, 'wrong', '(B)', '(D)'), row(2, 'right', '(C)', '(C)'), row(3, 'skipped', '', '')],
        right_ids: ['step-10-02'], missed_ids: ['step-10-01'], skipped_ids: ['step-10-03'], unanswered_ids: [],
        level: { before: 4.2, after: 4.0, moved: -0.2 },
        topics: [{ id: 'circles', name: 'Circles', category: 'geometry', total: 3, right: 1, before: 4.2, after: 4.0, moved: -0.2 }],
        next: [{ topic: 'circles', topic_name: 'Circles', mode: 'accuracy', mode_title: 'Accuracy drill', kind: 'execution',
                 kind_name: 'Execution', approach: 'Check every answer.', evidence: '2 slips', mastery: 0.5, answered: 6,
                 mix: '100% level 2', rank: 1, of: 40, href: '/practice/circles?mode=accuracy' }],
      },
    } as any);
    show('/practice/circles?mode=timed&done=1&run=run-9', '/practice/:topicId', <PracticeSet />);
    await settled(/1 of 3/);
    expect(amc.setReport).toHaveBeenCalledWith('run-9');
    const missed = screen.getByRole('region', { name: 'What you missed' });
    expect(missed).toHaveTextContent('Step drill #1');
    expect(missed).toHaveTextContent('(B)');
    expect(missed).toHaveTextContent('answer (D)');
    expect(screen.getByRole('region', { name: 'What you got right' })).toHaveTextContent('Step drill #2');
    expect(screen.getByRole('region', { name: 'Skipped' })).toHaveTextContent('Skipped · still open');
    expect(screen.queryByRole('region', { name: 'Not reached' })).not.toBeInTheDocument();
    expect(screen.getByText(/Circles: Accuracy drill/)).toBeInTheDocument();
    // The page's own pick of eight is not what is reported on.
    expect(screen.queryByText('Step drill #8')).not.toBeInTheDocument();
  });

  it('walks a timed set on the problem page with its clock and position', async () => {
    writePracticeSet({ ids: ['step-10-01', 'step-10-02'], topic: 'circles', mode: 'timed', title: 'Timed set',
                       seconds: 180, hideTopic: false, size: null, deadline: null });
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    expect(screen.getByText('← Timed set')).toBeInTheDocument();
    expect(screen.getByText(/1 of 2/)).toBeInTheDocument();
    expect(screen.getByLabelText(/against the set's pace/)).toHaveTextContent('/ 3:00');
    // Stepping on stays inside the set, never on to the rest of the paper.
    expect(screen.getByRole('button', { name: 'Skip →' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Next →' })).not.toBeInTheDocument();
  });

  it('starts a timed set on one clock for the whole set', async () => {
    vi.spyOn(amc, 'topicSet').mockResolvedValue({ ...payload('timed'), total_seconds: 1440, size: 8 } as any);
    show('/practice/circles?mode=timed', '/practice/:topicId', <PracticeSet />);
    await settled('Timed set');
    expect(screen.getByText(/24:00 for the 8 problems/)).toBeInTheDocument();
    const before = Date.now();
    fireEvent.click(screen.getByRole('button', { name: 'Start set' }));
    await waitFor(() => expect(sessionStorage.getItem('amc-practice-set')).not.toBeNull());
    const { deadline } = JSON.parse(sessionStorage.getItem('amc-practice-set')!);
    expect(deadline).toBeGreaterThanOrEqual(before + 1440 * 1000);
    expect(deadline).toBeLessThan(before + 1440 * 1000 + 5000);
  });

  it('counts the set down on the problem page', async () => {
    writePracticeSet({ ids: ['step-10-01', 'step-10-02'], topic: 'circles', mode: 'timed', title: 'Timed set',
                       seconds: 180, hideTopic: false, size: null, deadline: Date.now() + 10 * 60 * 1000 });
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    expect(screen.getAllByRole('timer')[0]).toHaveTextContent(/^(10:00|9:59) left$/);
    expect(screen.getByLabelText(/Time left for the set, and time on this problem/)).toHaveTextContent('left for the set');
  });

  it('ends the set when its clock runs out', async () => {
    writePracticeSet({ ids: ['step-10-01'], topic: 'circles', mode: 'timed', title: 'Timed set',
                       seconds: 180, hideTopic: false, size: 5, deadline: Date.now() - 1000 });
    render(
      <AuthContext.Provider value={SIGNED_IN}>
        <NoticesProvider>
          <MemoryRouter initialEntries={['/problems/step-10-01?set=1']}>
            <Routes>
              <Route path="/problems/:problemId" element={<Problem />} />
              <Route path="/practice/:topicId" element={<WhereAmI />} />
            </Routes>
          </MemoryRouter>
        </NoticesProvider>
      </AuthContext.Provider>,
    );
    expect(await screen.findByTestId('where')).toHaveTextContent('/practice/circles?mode=timed&n=5&done=1&timeup=1&run=run-1');
    // Recorded at the end (it had not been), and closed as ended by its clock.
    expect(amc.startSet).toHaveBeenCalledWith(expect.objectContaining({ kind: 'practice', problems: ['step-10-01'] }));
    expect(amc.finishSet).toHaveBeenCalledWith('run-1', true);
  });

  it('offers to continue a set left part way, at the problem it was left on', async () => {
    vi.spyOn(amc, 'topicSet').mockResolvedValue(payload('timed') as any);
    const ids = Array.from({ length: 8 }, (_, i) => `step-10-0${i + 1}`);
    writePracticeSet({ ids, topic: 'circles', mode: 'timed', title: 'Timed set', seconds: 180, hideTopic: false,
                       size: null, deadline: Date.now() + 600_000, current: 'step-10-03', answered: ['step-10-01', 'step-10-02'] });
    show('/practice/circles?mode=timed', '/practice/:topicId', <PracticeSet />);
    await settled('Timed set');
    expect(screen.getByRole('button', { name: 'Continue set' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Start over' })).toBeInTheDocument();
    expect(screen.getByText(/2 of 8 answered/)).toBeInTheDocument();
    expect(document.querySelector('.am-set-row.is-current')).toHaveTextContent('Step drill #3');
  });

  it('asks before leaving a set part way', async () => {
    writePracticeSet({ ids: ['step-10-01', 'step-10-02'], topic: 'circles', mode: 'timed', title: 'Timed set',
                       seconds: 180, hideTopic: false, size: null, deadline: Date.now() + 600_000 });
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    fireEvent.click(screen.getByText('← Timed set'));
    expect(await screen.findByText('Leave this set?')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Keep going' })).toBeInTheDocument();
    expect(screen.getByText(/0 of 2 answered/)).toBeInTheDocument();
  });

  it('keeps a hint on the problem it was asked for', async () => {
    vi.spyOn(amc, 'aiStatus').mockResolvedValue({ success: true, available: true, provider: 'x', model: 'x', used: 0, limit: 9 } as any);
    vi.spyOn(amc, 'hint').mockResolvedValue({ success: true, hint: 'Draw the radius first.' } as any);
    writePracticeSet({ ids: ['step-10-01', 'step-10-02'], topic: 'circles', mode: 'practice', title: 'Practice set',
                       seconds: null, hideTopic: false, size: null, deadline: null });
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    fireEvent.click(await screen.findByRole('button', { name: 'Hint' }));
    expect(await screen.findByText('Draw the radius first.')).toBeInTheDocument();
    // On to the next problem in the set: the same page, a different problem, no hint.
    fireEvent.click(screen.getByRole('button', { name: 'Skip →' }));
    await waitFor(() => expect(screen.queryByText('Draw the radius first.')).not.toBeInTheDocument());
    expect(await screen.findByRole('button', { name: 'Hint' })).toBeInTheDocument();
  });

  it('counts a set as in progress until it is finished or its clock runs out', () => {
    const base = { ids: ['a'], topic: 'circles', mode: 'timed', title: 'Timed set', seconds: 180, hideTopic: false, size: null };
    writePracticeSet({ ...base, deadline: Date.now() + 1000 });
    expect(activePracticeSet()?.topic).toBe('circles');
    expect(isActiveSetLink('/practice/circles?mode=timed&n=5', activePracticeSet())).toBe(true);
    expect(isActiveSetLink('/practice/circles?mode=accuracy&n=5', activePracticeSet())).toBe(false);
    writePracticeSet({ ...base, deadline: Date.now() - 1 });
    expect(activePracticeSet()).toBeNull();
    writePracticeSet({ ...base, deadline: null, finished: true });
    expect(activePracticeSet()).toBeNull();
  });

  it('hides the topic on a mixed set until it is answered', async () => {
    writePracticeSet({ ids: ['step-10-01'], topic: 'circles', mode: 'mixed', title: 'Mixed set',
                       seconds: null, hideTopic: true, size: null, deadline: null });
    show('/problems/step-10-01?set=1', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    expect(screen.queryByRole('link', { name: problem.problem.topic_name })).not.toBeInTheDocument();
  });
});

describe('The problem page draws each part once', () => {
  it('gives no two parts the same key, so moving between problems never leaves copies behind', async () => {
    // AIHelp and the solution once shared the problem's id as their key, and
    // React kept a stale AI help bar on each move: a column of "More like this".
    const errors = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    vi.spyOn(amc, 'aiStatus').mockResolvedValue({ success: true, available: true, provider: 'x', model: 'x', used: 0, limit: 9 } as any);
    vi.spyOn(amc, 'problem').mockResolvedValue({
      ...problem, success: true,
      attempts: [{ id: 'att-1', answer: 'B', correct: false, at: '2026-11-12T10:00:00', seconds: 60, source: 'practice' }],
    } as any);
    show('/problems/step-10-01', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    await waitFor(() => expect(document.querySelectorAll('.am-aihelp')).toHaveLength(1));
    expect(errors.mock.calls.filter((c) => String(c[0]).includes('same key'))).toEqual([]);
  });
});

describe('A problem whose contest accepted two answers', () => {
  const choice = (letter: string) => document.querySelectorAll('.am-choice')['ABCDE'.indexOf(letter)]!;
  const both = { ...problem.problem, answer: 'B', also_accepted: ['E'] };

  async function give(letter: string, correct: boolean) {
    vi.spyOn(amc, 'problem').mockResolvedValue({ ...problem, success: true, attempts: [], miss: null } as any);
    vi.spyOn(amc, 'attempt').mockResolvedValue({
      success: true, correct, given: letter, problem: both, review: null, moved: false, set_id: '', attempt_id: 'att-1', reasons: [],
    } as any);
    show('/problems/step-10-01', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    fireEvent.click(choice(letter));
    fireEvent.click(screen.getByRole('button', { name: 'Check answer' }));
  }

  it('marks both as right, whichever was given', async () => {
    await give('E', true);
    await screen.findByText('Correct.');
    expect(choice('B')).toHaveClass('is-right');
    expect(choice('E')).toHaveClass('is-right');
    expect(document.querySelectorAll('.am-choice.is-wrong')).toHaveLength(0);
  });

  it('names both after a miss', async () => {
    await give('C', false);
    await screen.findByText(/The answer is \(B\) or \(E\)\./);
    expect(choice('C')).toHaveClass('is-wrong');
  });
});

describe('Step-by-step help after a miss', () => {
  const fresh = { ...problem, success: true, attempts: [], miss: null };
  const choice = (letter: string) => document.querySelectorAll('.am-choice')['ABCDE'.indexOf(letter)]!;
  const LESSON = {
    technique: { id: 'similarity-ratios', name: 'Similarity ratios', idea: 'Areas scale as the square of the ratio.' },
    insight: 'Triangle ADE is a scaled copy of ABC.',
    trap: 'Forgetting to subtract the small triangle.',
    steps: [
      { text: 'The ratio is $1:3$, so $[ABC] = 9 \\cdot 5 = 45$.',
        check: { prompt: 'The ratio is $1:3$, so $[ABC] = 9 \\cdot 5 = \\boxed{\\,?\\,}$.', value: '45' } },
      { text: 'Take away the small triangle: forty is left.', check: null },
    ],
    diagnosis: { kind: 'step', step: 0, value: '45' },
    aops_url: null,
  };
  const RUN = { id: 'run-1', problem_id: 'step-10-01', stage: 'idea', steps: ['', ''], broken: null, twins: [],
                outcome: '', can_retry: false };
  const TWIN = { id: 'step-10-09', short: 'S10·9', rating: 3, topic_name: 'Triangles', source: 'Step Mock AMC 10 #9',
                 preview: 'A triangle', why: 'Uses similarity ratios', result: '' };

  /** A wrong answer checked on the page, with the tutor's replies stubbed. */
  async function missIt(path = '/problems/step-10-01', settings?: ReturnType<typeof settingsValue>) {
    vi.spyOn(amc, 'problem').mockResolvedValue(fresh as any);
    vi.spyOn(amc, 'attempt').mockResolvedValue({
      success: true, correct: false, given: 'E', problem: problem.problem, review: null, moved: true, set_id: '',
      attempt_id: 'att-9', reasons: [],
    } as any);
    vi.spyOn(amc, 'tutor').mockResolvedValue({ success: true, teachable: true, run: null, lesson: null } as any);
    let run: any = { ...RUN };
    vi.spyOn(amc, 'startTutor').mockImplementation(async () => ({ success: true, run, lesson: LESSON }) as any);
    const save = vi.spyOn(amc, 'saveTutor').mockImplementation(async (_id: string, body: any) => {
      run = { ...run, ...(body.stage ? { stage: body.stage } : {}), ...(body.steps ? { steps: body.steps } : {}),
              ...(body.twin ? { twins: [TWIN] } : {}), ...(body.close ? { outcome: 'closed' } : {}) };
      return { success: true, run, none_left: false } as any;
    });
    const page = (
      <AuthContext.Provider value={SIGNED_IN}>
        <NoticesProvider>
          <MemoryRouter initialEntries={[path]}>
            <Routes><Route path="/problems/:problemId" element={<Problem />} /></Routes>
          </MemoryRouter>
        </NoticesProvider>
      </AuthContext.Provider>
    );
    render(settings ? <SettingsContext.Provider value={settings}>{page}</SettingsContext.Provider> : page);
    await settled(/What is the value of/);
    fireEvent.click(choice('E'));
    fireEvent.click(screen.getByRole('button', { name: 'Check answer' }));
    await screen.findByText('Not quite.');
    return save;
  }

  it('is offered, not opened, and goes idea → steps → a twin one stage at a time', async () => {
    const save = await missIt();
    const offer = await screen.findByRole('button', { name: 'Work through it step by step' });
    expect(screen.queryByText(/Areas scale as the square/)).not.toBeInTheDocument();
    // The full solution is on the page until it is opened.
    expect(screen.queryByText(/folded away/)).not.toBeInTheDocument();

    fireEvent.click(offer);
    expect(await screen.findByText(/Areas scale as the square/)).toBeInTheDocument();
    expect(screen.getByText(/is what step 1 works out to/)).toBeInTheDocument();
    expect(await screen.findByText(/folded away/)).toBeInTheDocument();
    // The problem's own idea waits until asked for.
    expect(screen.queryByText(/scaled copy of ABC/)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'How it applies here' }));
    expect(screen.getByText(/scaled copy of ABC/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Go through the steps' }));
    const box = await screen.findByRole('textbox', { name: /Step 1: the number in the box/ });
    expect(screen.queryByText(/Take away the small triangle/)).not.toBeInTheDocument();
    fireEvent.change(box, { target: { value: '40' } });
    fireEvent.click(screen.getByRole('button', { name: 'Check' }));
    expect(await screen.findByText(/Not that one/)).toBeInTheDocument();
    fireEvent.change(box, { target: { value: '45' } });
    fireEvent.click(screen.getByRole('button', { name: 'Check' }));
    // Right on the second try is marked as shown, not worked out.
    await waitFor(() => expect(save).toHaveBeenLastCalledWith('run-1', { steps: ['wrong', ''] }));

    fireEvent.click(await screen.findByRole('button', { name: 'Show step 2' }));
    expect(screen.getByText(/Take away the small triangle/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'I had this' }));
    await waitFor(() => expect(save).toHaveBeenLastCalledWith('run-1', { steps: ['wrong', 'had'] }));

    expect(await screen.findByText(/Forgetting to subtract/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Try one on your own' }));
    const open = await screen.findByRole('link', { name: 'Open it' });
    expect(open).toHaveAttribute('href', '/problems/step-10-09?tutor=step-10-01');

    fireEvent.click(screen.getByRole('button', { name: 'Close' }));
    await waitFor(() => expect(save).toHaveBeenLastCalledWith('run-1', { close: true }));
    expect(await screen.findByRole('button', { name: 'Pick up the step-by-step' })).toBeInTheDocument();
  });

  it('"Not now" hides it for this miss only', async () => {
    await missIt();
    fireEvent.click(await screen.findByRole('button', { name: 'Not now' }));
    expect(screen.queryByRole('button', { name: 'Work through it step by step' })).not.toBeInTheDocument();
    expect(sessionStorage.getItem('am-tutor-skip:step-10-01:att-9')).toBe('1');
  });

  it('is not offered when Settings turns it off, and "Don\'t offer this" turns it off', async () => {
    const off = settingsValue({ prefs: { tutor_offer: false } });
    await missIt('/problems/step-10-01', off);
    await screen.findByText('Not quite.');
    await new Promise((r) => setTimeout(r, 20));
    expect(screen.queryByRole('button', { name: 'Work through it step by step' })).not.toBeInTheDocument();
    cleanup();

    const on = settingsValue();
    await missIt('/problems/step-10-01', on);
    fireEvent.click(await screen.findByRole('button', { name: "Don't offer this" }));
    await waitFor(() => expect(on.update).toHaveBeenCalledWith({ tutor_offer: false }));
    expect(await screen.findByText(/Step-by-step help is off/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Settings → Solving problems/ })).toHaveAttribute('href', '/settings/solving');
  });

  it('is not offered after a miss put down to a slip', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue({
      ...problem, success: true,
      attempts: [{ id: 'att-3', answer: 'B', correct: false, at: '2026-11-12T10:00:00', seconds: 60, source: 'practice',
                   miss_reason: 'careless' }],
      miss: { attempt_id: 'att-3', reason: 'careless', choices: [], step: null },
    } as any);
    const asked = vi.spyOn(amc, 'tutor').mockResolvedValue({ success: true, teachable: true, run: null, lesson: null } as any);
    show('/problems/step-10-01', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    await waitFor(() => expect(asked).toHaveBeenCalled());
    expect(screen.queryByRole('button', { name: 'Work through it step by step' })).not.toBeInTheDocument();
  });

  it('a twin it dealt links back, and offers nothing of its own', async () => {
    await missIt('/problems/step-10-01?tutor=step-10-12');
    expect(screen.getByRole('link', { name: /Back to the step-by-step/ })).toHaveAttribute('href', '/problems/step-10-12');
    expect(screen.queryByRole('button', { name: 'Work through it step by step' })).not.toBeInTheDocument();
  });
});

describe('Why did you miss it?', () => {
  const CHOICES = [
    { id: 'careless', label: 'Calculation error', means: 'I knew how, but slipped.' },
    { id: 'method', label: 'Couldn’t find the approach', means: 'I didn’t see how to start.' },
    { id: 'misread', label: 'Misread question', means: 'I answered a different question.' },
    { id: 'time', label: 'Time pressure', means: 'I could have got it with more time.' },
    { id: 'guess', label: 'Incorrect guessing', means: 'I picked without working it out.' },
  ];
  const CARELESS = {
    reason: 'careless', label: 'Calculation error', title: 'Win back the slip', body: 'A slip is the cheapest point there is.',
    idea: null, problems: [], action: { label: 'Accuracy drill: Circles', to: '/practice/circles?mode=accuracy' }, more: null,
  };
  const METHOD = {
    reason: 'method', label: 'Couldn’t find the approach', title: 'Learn the idea, then use it twice',
    body: 'Read the worked solution below, then try two problems that use casework too.',
    idea: { technique: 'casework', name: 'Casework', text: 'Split into disjoint cases that cover everything, then add.' },
    problems: [{ id: 'step-10-05', short: 'S10·5', rating: 3, topic_name: 'Circles', source: 'Step Mock AMC 10 #5',
                 preview: 'How many ways', why: 'Uses casework' }],
    action: null, more: { label: 'Every casework problem', to: '/problems?technique=casework&sort=difficulty' },
  };
  const choice = (letter: string) => document.querySelectorAll('.am-choice')['ABCDE'.indexOf(letter)]!;
  const fresh = { ...problem, success: true, attempts: [], miss: null };

  it('asks after a wrong answer, and the reason picked decides the next step', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue(fresh as any);
    vi.spyOn(amc, 'attempt').mockResolvedValue({
      success: true, correct: false, given: 'B', problem: problem.problem, review: null, moved: true, set_id: '',
      attempt_id: 'att-1', reasons: CHOICES,
    } as any);
    const tag = vi.spyOn(amc, 'missReason').mockImplementation((_id: string, reason: string) =>
      Promise.resolve({ success: true, reason, step: reason === 'method' ? METHOD : CARELESS } as any));
    show('/problems/step-10-01', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    fireEvent.click(choice('B'));
    fireEvent.click(screen.getByRole('button', { name: 'Check answer' }));
    expect(await screen.findByText('Why did you miss it?')).toBeInTheDocument();
    expect(screen.getAllByRole('button', { pressed: false }).filter((b) => b.classList.contains('am-chip'))).toHaveLength(5);

    fireEvent.click(screen.getByRole('button', { name: 'Calculation error' }));
    expect(await screen.findByText('Win back the slip')).toBeInTheDocument();
    expect(tag).toHaveBeenCalledWith('att-1', 'careless');
    expect(screen.getByRole('link', { name: 'Accuracy drill: Circles' })).toHaveAttribute('href', '/practice/circles?mode=accuracy');

    // Changed: the method gets its idea and problems that use it.
    fireEvent.click(screen.getByRole('button', { name: 'Change reason' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Couldn’t find the approach' }));
    expect(await screen.findByText('Learn the idea, then use it twice')).toBeInTheDocument();
    expect(tag).toHaveBeenLastCalledWith('att-1', 'method');
    expect(screen.getByText(/Split into disjoint cases/)).toBeInTheDocument();
    expect(document.querySelector('a[href="/problems/step-10-05"]')).not.toBeNull();
    expect(screen.getByText('Uses casework')).toBeInTheDocument();
  });

  it('is not asked after a right answer', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue(fresh as any);
    vi.spyOn(amc, 'attempt').mockResolvedValue({
      success: true, correct: true, given: 'D', problem: problem.problem, review: null, moved: false, set_id: '',
      attempt_id: 'att-2', reasons: null,
    } as any);
    show('/problems/step-10-01', '/problems/:problemId', <Problem />);
    await settled(/What is the value of/);
    fireEvent.click(choice('D'));
    fireEvent.click(screen.getByRole('button', { name: 'Check answer' }));
    expect(await screen.findByText('Correct.')).toBeInTheDocument();
    expect(screen.queryByText('Why did you miss it?')).not.toBeInTheDocument();
  });

  it('shows the next step again when a missed problem is reopened', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue({
      ...problem, success: true,
      attempts: [{ id: 'att-3', answer: 'B', correct: false, at: '2026-11-12T10:00:00', seconds: 60, source: 'practice',
                   miss_reason: 'careless' }],
      miss: { attempt_id: 'att-3', reason: 'careless', choices: CHOICES, step: CARELESS },
    } as any);
    show('/problems/step-10-01', '/problems/:problemId', <Problem />);
    expect(await screen.findByText('Win back the slip')).toBeInTheDocument();
    expect(screen.getByText(/Next step · Calculation error/)).toBeInTheDocument();
  });

  it('asks for each wrong answer and blank on a mock report, and counts the ones left', async () => {
    const wrong = mock.rows.find((r) => r.result === 'wrong')!;
    vi.spyOn(amc, 'mock').mockResolvedValue({
      ...mock, success: true,
      rows: mock.rows.map((r) => (r.result === 'correct' ? { ...r, reasons: null, miss_reason: null }
        : { ...r, reasons: r.result === 'blank' ? CHOICES.filter((c) => c.id === 'method' || c.id === 'time') : CHOICES,
            miss_reason: null })),
    } as any);
    const tag = vi.spyOn(amc, 'mockMissReason').mockResolvedValue({
      success: true, reason: 'time', step: { ...CARELESS, reason: 'time', title: 'Practice under the clock',
                                            action: { label: 'Timed set: Circles', to: '/practice/circles?mode=timed' } },
    } as any);
    show(`/mocks/${mock.result.id}`, '/mocks/:mockId', <MockResult />);
    await settled(new RegExp(mock.contest.name));
    const missed = mock.rows.filter((r) => r.result !== 'correct').length;
    expect(screen.getByText(`${missed} of ${missed} mistakes still need an error type`)).toBeInTheDocument();
    fireEvent.click(screen.getAllByRole('button', { name: 'Time pressure' })[0]!);
    await waitFor(() => expect(tag).toHaveBeenCalledWith(mock.result.id, wrong.number, 'time'));
    expect(await screen.findByRole('link', { name: 'Timed set: Circles →' })).toHaveAttribute('href', '/practice/circles?mode=timed');
    const left = missed - 1;
    expect(screen.getByText(left ? `${left} of ${missed} mistakes still need an error type`
      : 'Every miss has a reason')).toBeInTheDocument();
  });
});

describe('The placement check on the dashboard', () => {
  it('is offered to an account that skipped it, and not otherwise', async () => {
    vi.spyOn(amc, 'dashboard').mockResolvedValue({ ...dashboard, placement: { offer: true, size: 12 } } as any);
    show('/dashboard', '/dashboard', <Dashboard />);
    expect(await screen.findByText('Find your level')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Start' })).toHaveAttribute('href', '/placement');
    cleanup();
    vi.spyOn(amc, 'dashboard').mockResolvedValue({ ...dashboard, placement: { offer: false, size: 12 } } as any);
    show('/dashboard', '/dashboard', <Dashboard />);
    await settled(new RegExp(dashboard.weakest[0]!.name));
    expect(screen.queryByText('Find your level')).not.toBeInTheDocument();
  });
});

const ERRORS = [
  { id: 'careless', label: 'Calculation error', means: '' },
  { id: 'misread', label: 'Misread question', means: '' },
];
const MISS = (n: number, type: string | null = null) => ({
  mock_id: 'm9', mock: 'Mock 9', at: '2026-11-01', number: n, problem_id: `p-${n}`, topic: 'angles', topic_name: 'Angles',
  subject: 'geometry', result: 'wrong', zone: 'bank', expected: true, type,
  type_label: type ? 'Calculation error' : null, choices: ERRORS, lost: 6,
});
const DECIDED = {
  strategy: {
    rows: [
      { id: 'secure', name: 'Secure', questions: '1–12', strategy: 'Solve and double-check.', minutes: 20 },
      { id: 'skip', name: 'Skip', questions: '13–25', strategy: 'Leave blank unless you can solve them.', minutes: null },
    ],
    position: { average: 93.6, estimate: 97.5, target: 120 },
    opportunity: { kind: 'execution', text: 'Recovering points from questions you should already be getting right.', points: 48 },
    action: { text: 'Review your mistakes on #4 and #7.', links: [{ label: '#4 Algebra', to: '/problems/p-4' }] },
  },
  execution: {
    sittings: 3, mistakes: [MISS(4, 'careless'), ...[7, 2, 1, 3, 5, 6, 8, 9].map((n) => MISS(n))], lost: 54,
    types: [{ id: 'careless', label: 'Calculation error', phrase: 'calculation errors', count: 1, lost: 6, numbers: [4] }],
    unmarked: { count: 8, lost: 48 },
    trends: [{ id: 'geometry', name: 'Geometry', before: 50, now: 72, change: 'up' }], focus: 'execution',
    title: 'Your biggest weakness isn’t what you know.', body: 'It cost you 54 points.', summary: 'You lost 6 points.',
    advice: [{ text: 'Spend more time checking your calculations.', to: '/practice/angles?mode=accuracy', label: 'Accuracy drill: Angles' }],
  },
  confidence: {
    tagged: 12, needed: 10, ready: true, kind: 'over', headline: 'You are overconfident.', advice: 'Check each one.',
    levels: [
      { id: 'certain', label: 'Certain', count: 10, right: 6, accuracy: 60 },
      { id: 'somewhat', label: 'Somewhat confident', count: 2, right: 1, accuracy: 50 },
      { id: 'guessed', label: 'Guessed', count: 0, right: 0, accuracy: null },
    ],
    topics: [{ id: 'angles', name: 'Angles', count: 6, claimed: 90, right: 50, kind: 'over' }],
    recheck: [{ id: 'p-1', short: '10A #1', topic_name: 'Angles' }],
  },
};

describe('The score plan, decision first', () => {
  const open = async () => {
    vi.spyOn(amc, 'scorePlan').mockResolvedValue({ ...scoreplan, ...DECIDED } as any);
    show('/score-plan', '/score-plan', <ScorePlan />);
    await screen.findByRole('heading', { name: 'Your Exam Strategy' });
  };

  it('opens on the strategy, the three numbers, the opportunity and the next action', async () => {
    await open();
    const card = screen.getByRole('region', { name: 'Your Exam Strategy' });
    expect(within(card).getByRole('row', { name: /Secure 1–12 Solve and double-check/ })).toBeInTheDocument();
    for (const n of ['93.6', '97.5', '120']) expect(within(card).getByText(n)).toBeInTheDocument();
    expect(within(card).getByText(/questions you should already be getting right/)).toBeInTheDocument();
    expect(within(card).getByRole('link', { name: '#4 Algebra' })).toHaveAttribute('href', '/problems/p-4');
    expect(card.closest('details')).toBeNull();
  });

  it('puts why and the details away until they are asked for, and loses nothing', async () => {
    await open();
    const folds = [...document.querySelectorAll('details.am-st-fold')] as HTMLDetailsElement[];
    expect(folds.map((f) => f.querySelector('.am-st-fold-title')!.textContent))
      .toEqual(['Why should I do it?', 'Show me the details']);
    expect(folds.every((f) => !f.open)).toBe(true);
    const [why, details] = folds;
    for (const h of ['Your score', 'Execution Analysis', 'Confidence', 'Your paper', 'What 100 takes', 'On the day']) {
      expect(within(why!).getByText(h)).toBeInTheDocument();
    }
    for (const h of ['Your sittings against the plan', 'How this is worked out']) {
      expect(within(details!).getByText(h)).toBeInTheDocument();
    }
  });

  it('lists each mistake with its topic, error type and lost points, and saves a type given there', async () => {
    const save = vi.spyOn(amc, 'mockMissReason').mockResolvedValue({ success: true, reason: 'misread', step: null } as any);
    await open();
    document.querySelectorAll('details').forEach((d) => { d.open = true; });
    expect(screen.getByLabelText('Error type for #4, Mock 9')).toHaveValue('careless');
    expect(screen.queryByLabelText('Error type for #9, Mock 9')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Show all 9' }));
    expect(screen.getByLabelText('Error type for #9, Mock 9')).toHaveValue('');
    fireEvent.change(screen.getByLabelText('Error type for #7, Mock 9'), { target: { value: 'misread' } });
    await waitFor(() => expect(save).toHaveBeenCalledWith('m9', 7, 'misread'));
    // The page is read again, so the totals and the advice keep up.
    await waitFor(() => expect(amc.scorePlan).toHaveBeenCalledTimes(2));
  });

  it('puts an error type back, and says so, when it could not be saved', async () => {
    vi.spyOn(amc, 'mockMissReason').mockResolvedValue({ success: false, message: 'No such mock.' } as any);
    await open();
    document.querySelectorAll('details').forEach((d) => { d.open = true; });
    const pick = screen.getByLabelText('Error type for #7, Mock 9');
    fireEvent.change(pick, { target: { value: 'misread' } });
    expect(await screen.findByText('No such mock.')).toBeInTheDocument();
    expect(pick).toHaveValue('');
  });

  it('compares confidence with results', async () => {
    await open();
    document.querySelectorAll('details').forEach((d) => { d.open = true; });
    expect(screen.getByText('You are overconfident.')).toBeInTheDocument();
    expect(screen.getByText('6 of 10 right')).toBeInTheDocument();
    expect(screen.getByText('Too confident')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: '10A #1 · Angles' })).toHaveAttribute('href', '/problems/p-1');
  });
});

describe('Saying how sure you are', () => {
  it('is optional, asked once there is an answer, and sent with it', async () => {
    const send = vi.spyOn(amc, 'attempt').mockResolvedValue({ success: false, message: 'x' } as any);
    vi.spyOn(amc, 'problem').mockResolvedValue({
      ...problem, success: true, attempts: [], miss: null, confidence_nudge: 'Check this one again first.',
    } as any);
    show('/problems/step-10-01', '/problems/:problemId', <Problem />);
    await screen.findByRole('button', { name: 'Check answer' });
    expect(screen.queryByText(/How sure are you/)).not.toBeInTheDocument();
    fireEvent.click(document.querySelectorAll('.am-choice')[0]!);
    expect(screen.queryByText('Check this one again first.')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Certain' }));
    expect(screen.getByText('Check this one again first.')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Check answer' }));
    await waitFor(() => expect(send.mock.calls[0]![5]).toBe('certain'));
  });
});

describe('The score plan', () => {
  it('lays out the paper by zone, what the goal takes, and each sitting against the plan', async () => {
    show('/score-plan', '/score-plan', <ScorePlan />);
    await settled(scoreplan.plan.headline);
    expect(amc.scorePlan).toHaveBeenCalledWith(undefined, undefined);
    // One cell a problem, each with its chance.
    const strip = screen.getByRole('list', { name: 'The paper, problem by problem' });
    expect(strip.querySelectorAll('li')).toHaveLength(25);
    expect(strip.querySelector('li')).toHaveClass('is-bank');
    expect(screen.getByText('Bank it')).toBeInTheDocument();
    expect(screen.getByText('#1–12')).toBeInTheDocument();
    // Drawn from a sitting, so it says what following it scores.
    expect(screen.getByText('Following the plan')).toBeInTheDocument();
    expect(screen.getByText(`≈ ${scoreplan.plan.expected}`)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'What 100 takes' })).toBeInTheDocument();
    expect(screen.getByText(/every three of them cost you one right answer/)).toBeInTheDocument();
    expect(screen.getByText(scoreplan.sittings[0]!.review.headline)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: scoreplan.sittings[0]!.name })).toHaveAttribute('href', `/mocks/${scoreplan.sittings[0]!.id}`);
  });

  it('says the level is read from the scores and from which problems were right', async () => {
    vi.spyOn(amc, 'scorePlan').mockResolvedValue({
      ...scoreplan, plan: { ...scoreplan.plan, source: 'sittings', reading: { scores: 3.7, shift: 0.3, answers: 50 } },
    } as any);
    show('/score-plan', '/score-plan', <ScorePlan />);
    await settled(scoreplan.plan.headline);
    expect(screen.getByText(/on the latest A and B papers for how hard its own paper was, show 3\.7/)).toBeInTheDocument();
    expect(screen.getByText(/each at its own difficulty, lifts that by 0\.3/)).toBeInTheDocument();
  });

  it('says what each rule for the day has cost in the sittings, and their totals', async () => {
    show('/score-plan', '/score-plan', <ScorePlan />);
    await settled(scoreplan.plan.headline);
    const r = scoreplan.sittings[0]!.review;
    expect(screen.getByText(new RegExp(`Guessing cost you ${r.lost_guessing} points in 1 of your 1 sitting`))).toBeInTheDocument();
    expect(screen.getByText(new RegExp(`Slips there cost you ${r.lost_slips} points`))).toBeInTheDocument();
    expect(screen.getByText('Played to the plan')).toBeInTheDocument();
    expect(screen.getByText(new RegExp(`would have added ${r.lost_guessing + r.lost_slips} points`))).toBeInTheDocument();
  });

  it('asks for that goal, or that contest, when one is picked', async () => {
    show('/score-plan', '/score-plan', <ScorePlan />);
    await settled(scoreplan.plan.headline);
    expect(screen.getByRole('button', { name: '100 · AIME' })).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(screen.getByRole('button', { name: '120' }));
    await waitFor(() => expect(amc.scorePlan).toHaveBeenLastCalledWith(undefined, 120));
    fireEvent.click(screen.getByRole('button', { name: 'AIME' }));
    await waitFor(() => expect(amc.scorePlan).toHaveBeenLastCalledWith('AIME', undefined));
  });

  it('from practice alone, shows the positions but no score', async () => {
    const { expected: _e, chance: _c, answer_all: _a, ...rest } = scoreplan.plan;
    vi.spyOn(amc, 'scorePlan').mockResolvedValue({
      ...scoreplan, sittings: [], plan: { ...rest, source: 'practice', sittings: 0 },
    } as any);
    show('/score-plan', '/score-plan', <ScorePlan />);
    await settled(scoreplan.plan.headline);
    expect(screen.getByText(/Drawn at your practice level/)).toBeInTheDocument();
    expect(screen.queryByText('Following the plan')).not.toBeInTheDocument();
    expect(screen.getByText(/No timed AMC 10 sittings yet/)).toBeInTheDocument();
  });

  it('before there is a level, gives the arithmetic and asks for answers', async () => {
    const p = scoreplan.plan;
    vi.spyOn(amc, 'scorePlan').mockResolvedValue({
      ...scoreplan, sittings: [],
      plan: { level: p.level, goal: p.goal, max: p.max, count: p.count, arithmetic: p.arithmetic, needs: p.needs,
              qualify: p.qualify, goals: p.goals, line: p.line, zones: p.zones, ready: false, answered: 2, needed: 5 },
    } as any);
    show('/score-plan', '/score-plan', <ScorePlan />);
    expect(await screen.findByText('Answer a few problems first')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'What 100 takes' })).toBeInTheDocument();
    expect(screen.queryByRole('list', { name: 'The paper, problem by problem' })).not.toBeInTheDocument();
  });

  it('a mock report reads the sitting against the plan, problem by problem', async () => {
    const zones = ['bank', 'bank', 'work'] as const;
    vi.spyOn(amc, 'mock').mockResolvedValue({
      ...mock, plan: scoreplan.sittings[0]!.review,
      rows: mock.rows.map((r, i) => ({ ...r, plan_zone: zones[i] ?? 'skip' })),
    } as any);
    show(`/mocks/${mock.result.id}`, '/mocks/:mockId', <MockResult />);
    expect(await screen.findByRole('heading', { name: 'Against your score plan' })).toBeInTheDocument();
    expect(screen.getByText(scoreplan.sittings[0]!.review.headline)).toBeInTheDocument();
    expect(screen.getByText('Played to the plan')).toBeInTheDocument();
    expect(screen.getAllByText('Bank it').length).toBeGreaterThan(0);
  });
});

describe('Skipping a problem in a set', () => {
  /** The problem page, with where it went to after the click. */
  function walk(path: string) {
    render(
      <AuthContext.Provider value={SIGNED_IN}>
        <NoticesProvider>
          <MemoryRouter initialEntries={[path]}>
            <Routes>
              <Route path="/problems/:problemId" element={<><Problem /><WhereAmI /></>} />
              <Route path="/practice/:topicId" element={<WhereAmI />} />
              <Route path="/review" element={<WhereAmI />} />
            </Routes>
          </MemoryRouter>
        </NoticesProvider>
      </AuthContext.Provider>,
    );
  }

  beforeEach(() => {
    vi.spyOn(amc, 'skipInSet').mockResolvedValue(true);
  });

  const practice = (runId: string) => writePracticeSet({
    ids: ['step-10-01', 'step-10-02'], topic: 'circles', mode: 'practice', title: 'Practice set',
    seconds: null, hideTopic: false, size: null, deadline: null, runId,
  });

  it('counts the problem as skipped in the set and goes on to the next', async () => {
    practice('run-7');
    walk('/problems/step-10-01?set=1');
    fireEvent.click(await screen.findByRole('button', { name: 'Skip →' }));
    await waitFor(() => expect(screen.getByTestId('where')).toHaveTextContent('/problems/step-10-02?set=1'));
    expect(amc.skipInSet).toHaveBeenCalledWith('run-7', 'step-10-01');
  });

  it('can skip the last problem too, which finishes the set', async () => {
    practice('run-7');
    walk('/problems/step-10-02?set=1');
    fireEvent.click(await screen.findByRole('button', { name: 'Skip and finish' }));
    await waitFor(() => expect(screen.getByTestId('where')).toHaveTextContent('/practice/circles?mode=practice&done=1&run=run-7'));
    expect(amc.skipInSet).toHaveBeenCalledWith('run-7', 'step-10-02');
    expect(amc.finishSet).toHaveBeenCalledWith('run-7', false);
  });

  it('can skip in a review set', async () => {
    writeReviewSet(['step-10-01', 'step-10-02'], 'run-r');
    walk('/problems/step-10-01?review=1');
    fireEvent.click(await screen.findByRole('button', { name: 'Skip →' }));
    await waitFor(() => expect(screen.getByTestId('where')).toHaveTextContent('/problems/step-10-02?review=1'));
    expect(amc.skipInSet).toHaveBeenCalledWith('run-r', 'step-10-01');
  });

  it('records the set first when it was not recorded at its start', async () => {
    practice('');
    walk('/problems/step-10-01?set=1');
    fireEvent.click(await screen.findByRole('button', { name: 'Skip →' }));
    await waitFor(() => expect(amc.skipInSet).toHaveBeenCalledWith('run-1', 'step-10-01'));
  });
});

describe('The rating out of 12', () => {
  // The chrome's shared dashboard read is only made for a signed-in account.
  const SIGNED_IN_NOW = { ...SIGNED_IN, status: 'signed-in' } as AuthValue;

  function open(path: string) {
    render(
      <AuthContext.Provider value={SIGNED_IN_NOW}>
        <NoticesProvider>
          <MemoryRouter initialEntries={[path]}>
            <Routes>
              <Route path="/problems/:problemId" element={<Problem />} />
            </Routes>
          </MemoryRouter>
        </NoticesProvider>
      </AuthContext.Provider>,
    );
  }

  afterEach(() => forgetAmcSummary());

  it('is on the dashboard, with what it is made of', async () => {
    show('/dashboard', '/dashboard', <Dashboard />);
    await settled(new RegExp(dashboard.weakest[0]!.name));
    const tile = screen.getByText('Your rating').closest('div')!;
    expect(tile).toHaveTextContent('5.4 / 12');
    expect(tile).toHaveTextContent('80% contests, 20% sets');
    expect(tile.getAttribute('title')).toMatch(/80% from 5 contest results \(5\.3\), 20% from sets \(6\.0\)/);
  });

  it('is in the same place on every set', async () => {
    writePracticeSet({ ids: ['step-10-01', 'step-10-02'], topic: 'circles', mode: 'practice', title: 'Practice set',
                       seconds: null, hideTopic: false, size: null, deadline: null });
    open('/problems/step-10-01?set=1');
    expect(await screen.findByLabelText('Your rating: 5.4 out of 12')).toBeInTheDocument();
    cleanup();
    writeReviewSet(['step-10-01', 'step-10-02'], 'run-r');
    open('/problems/step-10-01?review=1');
    expect(await screen.findByLabelText('Your rating: 5.4 out of 12')).toBeInTheDocument();
  });

  it('stays off the sets when Settings says to practise without it', async () => {
    writePracticeSet({ ids: ['step-10-01', 'step-10-02'], topic: 'circles', mode: 'practice', title: 'Practice set',
                       seconds: null, hideTopic: false, size: null, deadline: null });
    render(
      <AuthContext.Provider value={SIGNED_IN_NOW}>
        <SettingsContext.Provider value={settingsValue({ prefs: { show_set_rating: false } })}>
          <NoticesProvider>
            <MemoryRouter initialEntries={['/problems/step-10-01?set=1']}>
              <Routes>
                <Route path="/problems/:problemId" element={<Problem />} />
              </Routes>
            </MemoryRouter>
          </NoticesProvider>
        </SettingsContext.Provider>
      </AuthContext.Provider>,
    );
    await settled(/What is the value of/);
    await waitFor(() => expect(amc.dashboard).toHaveBeenCalled());
    expect(screen.queryByLabelText(/Your rating/)).not.toBeInTheDocument();
  });

  it('is not on a problem opened on its own', async () => {
    open('/problems/step-10-01');
    await settled(/What is the value of/);
    expect(screen.queryByLabelText(/Your rating/)).not.toBeInTheDocument();
  });
});

describe('What does my rating correspond to scorewise?', () => {
  const cut = (key: string, label: string, top: number | null, score: number, rating: number, estimated = false) =>
    ({ key, label, top, score, rating, papers: estimated ? 0 : 4, estimated });
  const curve = (max: number): [number, number][] =>
    Array.from({ length: 49 }, (_, i) => [i / 4, Math.round((max / (1 + Math.exp(-0.8 * (i / 4 - 5)))) * 10) / 10]);
  const scale = {
    success: true,
    target: 'AMC 10',
    rating: { value: 5.3, out_of: 12, contests: 4.9, sets: 6.0, contest_share: 0.66, sittings: 5, answered: 600 },
    contests: [
      { level: 'AMC 10', max: 150, curve: curve(150), you: 94, papers: ['2025 AMC 10A', '2025 AMC 10B'],
        cutoffs: [cut('mean', 'Average', 50, 60, 3.4), cut('top25', 'Top 25%', 25, 69, 3.9), cut('top10', 'Top 10%', 10, 90, 5.1),
                  cut('aime', 'AIME cutoff', null, 100, 5.6), cut('hr', 'Top 5%', 5, 105, 5.9), cut('top2_5', 'Top 2.5%', 2.5, 120, 6.9)] },
      { level: 'AMC 12', max: 150, curve: curve(150), you: 90, papers: ['2025 AMC 12A', '2025 AMC 12B'],
        cutoffs: [cut('mean', 'Average', 50, 62, 3.6), cut('top25', 'Top 25%', 25, 72, 4.2), cut('aime', 'AIME cutoff', null, 85, 5.0),
                  cut('top10', 'Top 10%', 10, 92, 5.4), cut('hr', 'Top 5%', 5, 103.5, 6.2), cut('top2_5', 'Top 2.5%', 2.5, 120, 7.4)] },
      { level: 'AIME', max: 15, curve: curve(15), you: 2.3, papers: ['2026 AIME I', '2026 AIME II'],
        cutoffs: [cut('mean', 'Average', 50, 5.5, 7.4), cut('top25', 'Top 25%', 25, 9, 9.3, true), cut('top10', 'Top 10%', 10, 11, 10.5, true),
                  cut('top5', 'Top 5%', 5, 11.5, 10.8), cut('top2_5', 'Top 2.5%', 2.5, 12.5, 11.6)] },
    ],
  };

  it('is linked from the rating on the dashboard', async () => {
    show('/dashboard', '/dashboard', <Dashboard />);
    await settled(new RegExp(dashboard.weakest[0]!.name));
    expect(screen.getByRole('link', { name: 'What does my rating correspond to scorewise?' })).toHaveAttribute('href', '/rating');
  });

  it('draws the three contests with their cutoffs, where you land, and the rating each cutoff takes', async () => {
    vi.spyOn(amc, 'ratingScale').mockResolvedValue(scale as any);
    show('/rating', '/rating', <RatingScale />);
    expect(await screen.findByRole('heading', { name: 'What does my rating correspond to scorewise?' })).toBeInTheDocument();
    for (const level of ['AMC 10', 'AMC 12', 'AIME']) {
      expect(screen.getByRole('region', { name: level })).toBeInTheDocument();
    }
    const amc10 = screen.getByRole('region', { name: 'AMC 10' });
    expect(amc10).toHaveTextContent('You land at about 94: past the top 10% (90), 6 short of the AIME cutoff (100).');
    for (const label of ['Average · 60', 'Top 25% · 69', 'Top 10% · 90', 'AIME cutoff · 100', 'Top 5% · 105', 'Top 2.5% · 120']) {
      expect(amc10).toHaveTextContent(label);
    }
    expect(screen.getByRole('region', { name: 'AIME' })).toHaveTextContent('Top 25% (est.) · 9');
    // A gauge: a circle at either end, each cutoff marked with the rating it takes, and a knob where you land.
    const gauge = amc10.querySelector('svg')!;
    expect(gauge.querySelectorAll('.am-rs-bulb')).toHaveLength(2);
    expect(gauge.querySelectorAll('.am-rs-mark')).toHaveLength(6);
    expect(amc10).toHaveTextContent('rating 5.1');
    expect(amc10).toHaveTextContent('You · 94 · rating 5.3');
    expect(amc10).toHaveTextContent('Cutoffs from the 2025 AMC 10A and 2025 AMC 10B');
    expect(screen.getByRole('region', { name: 'AIME' })).toHaveTextContent('Cutoffs from the 2026 AIME I and 2026 AIME II');
    const table = screen.getByRole('table');
    const row = (name: string) => screen.getAllByRole('row').find((r) => r.querySelector('th')?.textContent === name)!;
    expect(table).toHaveTextContent('The rating each takes');
    expect(row('Top 10%')).toHaveTextContent('5.1 · 90');
    expect(row('Top 10%')).toHaveTextContent('✓ reached');                     // 5.3 is past 5.1 on the AMC 10
    expect(row('AIME cutoff')).toHaveTextContent('—');                         // none on the AIME itself
    expect(screen.getByText(/66% from 5 contest results/)).toBeInTheDocument();
  });
});

describe('ratingAt', () => {
  it('reads the rating a score takes back off the curve', async () => {
    const { ratingAt } = await import('@/components/Amc/RatingScale');
    const curve: [number, number][] = [[0, 0], [4, 40], [8, 120], [12, 150]];
    expect(ratingAt(20, curve)).toBe(2);
    expect(ratingAt(80, curve)).toBe(6);
    expect(ratingAt(-5, curve)).toBe(0);
    expect(ratingAt(200, curve)).toBe(12);
  });
});

describe('Problems list, a page at a time', () => {
  it('draws the first page of rows, and more on request', async () => {
    const { LIST_PAGE } = await import('./Problems');
    const many = Array.from({ length: LIST_PAGE + 5 }, (_, i) => ({ ...problems.problems[0]!, id: `p-${i}` }));
    vi.spyOn(amc, 'problems').mockResolvedValue({ ...problems, problems: many } as any);
    show('/problems', '/problems', <Problems />);
    await settled(new RegExp(problems.problems[0]!.topic_name));
    const rows = () => document.querySelectorAll('a[href^="/problems/p-"]').length;
    expect(rows()).toBe(LIST_PAGE);
    expect(screen.getByText(`${LIST_PAGE} of ${LIST_PAGE + 5} shown`)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Show 5 more' }));
    expect(rows()).toBe(LIST_PAGE + 5);
    expect(screen.queryByRole('button', { name: /^Show \d+ more$/ })).toBeNull();
  });
});

describe('The problem page by keyboard', () => {
  const fresh = { ...problem, attempts: [], status: 'new', review: null, success: true };

  function open(path: string) {
    render(
      <AuthContext.Provider value={SIGNED_IN}>
        <NoticesProvider>
          <MemoryRouter initialEntries={[path]}>
            <Routes><Route path="/problems/:problemId" element={<><Problem /><WhereAmI /></>} /></Routes>
          </MemoryRouter>
        </NoticesProvider>
      </AuthContext.Provider>,
    );
  }
  const press = (key: string, extra: Record<string, unknown> = {}) => fireEvent.keyDown(document.body, { key, ...extra });
  const choice = (letter: string) => screen.getAllByRole('radio')['ABCDE'.indexOf(letter)]!;

  it('A-E picks a choice and again clears it; Enter checks the one picked', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue(fresh as any);
    const attempt = vi.spyOn(amc, 'attempt').mockResolvedValue(
      { success: true, correct: true, given: 'C', problem: problem.problem, review: null, moved: false } as any);
    open('/problems/step-10-01');
    await settled(/What is the value of/);
    expect(document.querySelector('.am-key-hints')).toHaveTextContent('A–E pick Enter check');
    press('b');
    expect(choice('B')).toHaveAttribute('aria-checked', 'true');
    press('B');
    expect(choice('B')).toHaveAttribute('aria-checked', 'false');
    press('Enter');                                   // nothing picked: nothing to check
    expect(attempt).not.toHaveBeenCalled();
    press('c', { metaKey: true });                    // the browser's, not the page's
    expect(choice('C')).toHaveAttribute('aria-checked', 'false');
    press('c');
    press('Enter');
    await waitFor(() => expect(attempt).toHaveBeenCalledWith('step-10-01', 'C', expect.any(Number), 'practice', '', ''));
  });

  it('→ and ← go where Next and Previous go, keeping the list', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue({ ...fresh, prev: 'step-10-00', next: 'step-10-03' } as any);
    open('/problems/step-10-01?list=1&topic=circles');
    await settled(/What is the value of/);
    press('ArrowRight');
    await waitFor(() => expect(screen.getByTestId('where')).toHaveTextContent('/problems/step-10-03?list=1&topic=circles'));
  });

  it('inside a set, → waits for an answer: skipping stays a click', async () => {
    writePracticeSet({ ids: ['step-10-01', 'step-10-02'], topic: 'circles', mode: 'practice', title: 'Practice set',
                       seconds: null, hideTopic: false, size: null, deadline: null, runId: 'run-1' });
    vi.spyOn(amc, 'problem').mockResolvedValue(fresh as any);
    open('/problems/step-10-01?set=1');
    await settled(/What is the value of/);
    press('ArrowRight');
    press('n');
    expect(screen.getByTestId('where')).toHaveTextContent('/problems/step-10-01?set=1');
    expect(document.querySelector('.am-key-hints')).not.toHaveTextContent('next');
  });
});

describe('Settings that change a problem page', () => {
  const fresh = { ...problem, attempts: [], status: 'new', review: null, success: true };

  /** A page with the account's preferences set as given, the rest at their defaults. */
  function withPrefs(path: string, route: string, element: React.ReactElement, prefs: Record<string, unknown>) {
    render(
      <AuthContext.Provider value={SIGNED_IN}>
        <SettingsContext.Provider value={settingsValue({ prefs })}>
          <NoticesProvider>
            <MemoryRouter initialEntries={[path]}>
              <Routes><Route path={route} element={<>{element}<WhereAmI /></>} /></Routes>
            </MemoryRouter>
          </NoticesProvider>
        </SettingsContext.Provider>
      </AuthContext.Provider>,
    );
  }
  const onProblem = (prefs: Record<string, unknown>, path = '/problems/step-10-01') =>
    withPrefs(path, '/problems/:problemId', <Problem />, prefs);

  it('asks before showing a solution, and only shows it once confirmed', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue(fresh as any);
    const reveal = vi.spyOn(amc, 'reveal').mockResolvedValue({ success: true, problem: problem.problem } as any);
    onProblem({});
    await settled(/What is the value of/);
    fireEvent.click(screen.getByRole('button', { name: 'Show solution' }));
    expect(await screen.findByText('Show the solution?')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Keep trying' }));
    await waitFor(() => expect(screen.queryByText('Show the solution?')).not.toBeInTheDocument());
    expect(reveal).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Show solution' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Show the solution' }));
    await waitFor(() => expect(reveal).toHaveBeenCalledWith('step-10-01', ''));
  });

  it('shows a solution straight away when asked not to check first', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue(fresh as any);
    const reveal = vi.spyOn(amc, 'reveal').mockResolvedValue({ success: true, problem: problem.problem } as any);
    onProblem({ confirm_reveal: false });
    await settled(/What is the value of/);
    fireEvent.click(screen.getByRole('button', { name: 'Show solution' }));
    await waitFor(() => expect(reveal).toHaveBeenCalled());
    expect(screen.queryByText('Show the solution?')).toBeNull();
  });

  it('blind practice hides the topic, technique and rating until it is answered', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue(fresh as any);
    onProblem({ blind_practice: true });
    await settled(/What is the value of/);
    expect(screen.queryByRole('link', { name: problem.problem.topic_name })).toBeNull();
    expect(screen.getAllByText('Hidden until you answer')).toHaveLength(2);   // topic, rating
    expect(screen.queryByRole('button', { name: 'Too challenging?' })).toBeNull();
  });

  it('turns off the keys, the stopwatch and the "how sure" question', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue(fresh as any);
    onProblem({ keyboard_shortcuts: false, show_stopwatch: false, ask_confidence: false });
    await settled(/What is the value of/);
    fireEvent.keyDown(document.body, { key: 'b' });
    expect(screen.getAllByRole('radio')[1]).toHaveAttribute('aria-checked', 'false');
    expect(document.querySelector('.am-key-hints')).toBeNull();
    expect(screen.queryByLabelText('Time on this problem')).toBeNull();
    fireEvent.click(screen.getAllByRole('radio')[1]!);
    expect(screen.queryByText(/How sure are you/)).toBeNull();
  });

  it('keeps the keys but drops their line when only the hints are off', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue(fresh as any);
    onProblem({ key_hints: false });
    await settled(/What is the value of/);
    expect(document.querySelector('.am-key-hints')).toBeNull();
    fireEvent.keyDown(document.body, { key: 'b' });
    expect(screen.getAllByRole('radio')[1]).toHaveAttribute('aria-checked', 'true');
  });

  it('opens a solution one step at a time, the main idea after the last', async () => {
    onProblem({ solution_steps: 'one' });              // the fixture was solved before: its solution shows
    await settled(/What is the value of/);
    const steps = problem.problem.solution as string[];
    expect(document.querySelectorAll('.am-steps-solution li')).toHaveLength(1);
    expect(screen.queryByText('Main idea')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: `Next step (2 of ${steps.length})` }));
    expect(document.querySelectorAll('.am-steps-solution li')).toHaveLength(2);
    fireEvent.click(screen.getByRole('button', { name: 'Show the rest' }));
    expect(document.querySelectorAll('.am-steps-solution li')).toHaveLength(steps.length);
    expect(screen.getByText('Main idea')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Next step/ })).toBeNull();
  });

  it('opens the Problems list in the order Settings names, and the address still wins', async () => {
    withPrefs('/problems', '/problems', <Problems />, { problems_sort: 'difficulty' });
    await settled(new RegExp(problems.problems[0]!.topic_name));
    expect(amc.problems).toHaveBeenLastCalledWith({ sort: 'difficulty' });
    expect(screen.getByRole('combobox', { name: 'Sort' })).toHaveValue('difficulty');
    cleanup();
    withPrefs('/problems?sort=hardest', '/problems', <Problems />, { problems_sort: 'difficulty' });
    await settled(new RegExp(problems.problems[0]!.topic_name));
    expect(amc.problems).toHaveBeenLastCalledWith({ sort: 'hardest' });
  });

  it('keeps Contest order in the address when another order is the default', async () => {
    withPrefs('/problems', '/problems', <Problems />, { problems_sort: 'difficulty' });
    await settled(new RegExp(problems.problems[0]!.topic_name));
    fireEvent.change(screen.getByRole('combobox', { name: 'Sort' }), { target: { value: 'source' } });
    await waitFor(() => expect(screen.getByTestId('where')).toHaveTextContent('/problems?sort=source'));
    await waitFor(() => expect(amc.problems).toHaveBeenLastCalledWith({}));
  });

  it('deals a review set of the size Settings names', async () => {
    const recordSet = vi.spyOn(amc, 'recordSet').mockResolvedValue('run-9' as any);
    const one = (review as { due: { id: string }[] }).due[0]!;
    const due = Array.from({ length: 10 }, (_, i) => ({ ...one, id: `due-${i}` }));
    vi.spyOn(amc, 'review').mockResolvedValue({ ...review, due } as any);
    withPrefs('/review', '/review', <Review />, { review_set_size: 6 });
    const start = await screen.findByRole('button', { name: 'Start a review set (6)' });
    expect(screen.getByText(/Work through them 6 at a time/)).toBeInTheDocument();
    fireEvent.click(start);
    await waitFor(() => expect(recordSet).toHaveBeenCalledWith({ kind: 'review', problems: due.slice(0, 6).map((d) => d.id) }));
  });
});

describe('An AIME problem outside a timed sitting', () => {
  const aime = {
    ...problem, success: true, attempts: [], miss: null,
    problem: { ...problem.problem, id: 'mockaime-1-10', level: 'AIME', choices: null,
               int_choices: ['625', '630', '635', '645', '735'] },
  };
  const page = (settings?: ReturnType<typeof settingsValue>) => {
    const tree = (
      <AuthContext.Provider value={SIGNED_IN}>
        <NoticesProvider>
          <MemoryRouter initialEntries={['/problems/mockaime-1-10']}>
            <Routes><Route path="/problems/:problemId" element={<Problem />} /></Routes>
          </MemoryRouter>
        </NoticesProvider>
      </AuthContext.Provider>
    );
    render(settings ? <SettingsContext.Provider value={settings}>{tree}</SettingsContext.Provider> : tree);
  };

  it('offers five choices and sends the number picked, not its letter', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue(aime as any);
    const sent = vi.spyOn(amc, 'attempt').mockResolvedValue({
      success: true, correct: true, given: '635', problem: aime.problem, review: null, moved: false, set_id: '',
      attempt_id: 'att-1', reasons: [],
    } as any);
    page();
    await settled(/What is the value of/);
    const choices = document.querySelectorAll('.am-choice');
    expect(choices).toHaveLength(5);
    fireEvent.click(choices[2]!);
    fireEvent.click(screen.getByRole('button', { name: 'Check answer' }));
    await waitFor(() => expect(sent).toHaveBeenCalled());
    expect(sent.mock.calls[0]![1]).toBe('635');
  });

  it('is a typed answer when the choices are turned off', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue(aime as any);
    page(settingsValue({ prefs: { aime_choices: false } }));
    await settled(/What is the value of/);
    expect(document.querySelectorAll('.am-choice')).toHaveLength(0);
  });
});

describe('The technique at the top', () => {
  const fresh = { ...problem, success: true, attempts: [], miss: null };
  const page = (path: string, settings?: ReturnType<typeof settingsValue>) => {
    const tree = (
      <AuthContext.Provider value={SIGNED_IN}>
        <NoticesProvider>
          <MemoryRouter initialEntries={[path]}>
            <Routes><Route path="/problems/:problemId" element={<Problem />} /></Routes>
          </MemoryRouter>
        </NoticesProvider>
      </AuthContext.Provider>
    );
    render(settings ? <SettingsContext.Provider value={settings}>{tree}</SettingsContext.Provider> : tree);
  };
  const chip = () => document.querySelector('.am-tag-technique');

  it('is shown on a single problem only when Settings says so', async () => {
    vi.spyOn(amc, 'problem').mockResolvedValue(fresh as any);
    page('/problems/step-10-01');
    await settled(/What is the value of/);
    expect(chip()).toBeNull();
    cleanup();
    page('/problems/step-10-01', settingsValue({ prefs: { technique_in: ['single'] } }));
    await settled(/What is the value of/);
    expect(chip()).toHaveTextContent(`Technique · ${problem.problem.technique_name}`);
  });

  it('is never shown in a mixed set before the answer, whatever Settings says', async () => {
    writePracticeSet({ ids: ['step-10-01', 'step-10-02'], topic: 'exponents', mode: 'mixed', title: 'Mixed set',
                       seconds: null, hideTopic: true, size: null, deadline: null, runId: 'run-m' });
    vi.spyOn(amc, 'problem').mockResolvedValue(fresh as any);
    page('/problems/step-10-01?set=1', settingsValue({ prefs: { technique_in: ['mixed', 'single'] } }));
    await settled(/What is the value of/);
    expect(chip()).toBeNull();
  });
});
