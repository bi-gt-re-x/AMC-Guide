/** A Guide entry's own page (pages/amc/GuideEntry.tsx): the idea explained, the example, its sets and problems. */
import { render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { amc, type GuideEntryPage, type ProblemSummary } from '@/services/amc';
import { plainMath } from '@/components/Amc/MathText';
import GuideEntry from './GuideEntry';

const problem = (id: string, status: ProblemSummary['status'], rating: number) => ({
  id, level: 'AMC 10', topic: 'quadratics', topic_name: 'Quadratics', category: 'algebra', difficulty: rating,
  rating, technique_name: 'Vieta', preview: `Problem ${id}.`, source: `2020 AMC 10A #${id}`, status, attempts: 0,
  level_of: 2,
}) as GuideEntryPage['problems']['level'][number];

const brief = (id: string, name: string, level: number) => ({ id, name, level, topic: { id: 'quadratics', name: 'Quadratics' } });

const page = (over: Partial<GuideEntryPage> = {}): GuideEntryPage => ({
  subject: { id: 'algebra', name: 'Algebra', color: 'blue' },
  level: { level: 3, name: 'Middle of the AMC 10', where: 'AMC 10 #11–15', ratings: [3.5, 4.5], goal: 'Use roots without finding them.' },
  entry: {
    id: '3-vieta', number: 11, level: 3, name: "Vieta's formulas",
    learn: ['Read the sum and product off the coefficients.'],
    sample: { problem: 'Find the sum of the roots.', steps: ['The sum is $7$.'], answer: '$7$' },
    explain: { idea: 'The roots of a quadratic are tied to its coefficients.', when: ['A symmetric expression in the roots.', 'Ugly roots.'],
               trap: 'The sum has a minus sign.' },
    topic: { id: 'quadratics', name: 'Quadratics', summary: 'Roots, factoring and the discriminant.' },
    sheet: { id: 'vietas-formulas', name: "Vieta's formulas", formulas: ['$r + s = -\\frac{b}{a}$'], tip: 'Use the sum and the product.' },
  },
  set_id: 'guide~3-vieta',
  sets: [
    { mode: 'learn', title: 'Warm-up', about: 'From the level below.', count: 5, minutes: null, level: 2 },
    { mode: 'practice', title: 'Practice set', about: 'At this level.', count: 8, minutes: null, level: 3 },
    { mode: 'timed', title: 'Timed set', about: 'On the clock.', count: 8, minutes: 24, level: 3 },
    { mode: 'challenge', title: 'Stretch', about: 'From the level above.', count: 0, minutes: null, level: 4 },
  ],
  problems: { level: [problem('1', 'solved', 4), problem('2', 'new', 4.5)], below: [problem('3', 'missed', 3)], above: [] },
  progress: { solved: 1, total: 2 },
  prev: brief('2-factoring', 'Factoring a quadratic', 2),
  next: null,
  ladder: [brief('2-factoring', 'Factoring a quadratic', 2), brief('3-vieta', "Vieta's formulas", 3)],
  ...over,
});

function Where() {
  return <p data-testid="where">{useLocation().pathname}</p>;
}
const show = (path = '/guide/algebra/3-vieta') => render(
  <MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route path="/guide/:subjectId/:entryId" element={<><GuideEntry /><Where /></>} />
    </Routes>
  </MemoryRouter>,
);

let found: GuideEntryPage;
beforeEach(() => {
  found = page();
  vi.spyOn(amc, 'guideEntry').mockImplementation(async () => ({ success: true, ...found }) as never);
});
afterEach(() => vi.restoreAllMocks());

describe('A Guide entry', () => {
  it('explains the idea: what to be able to do, when to use it and what to watch for', async () => {
    show();
    expect(await screen.findByRole('heading', { level: 1, name: "Vieta's formulas" })).toBeInTheDocument();
    expect(amc.guideEntry).toHaveBeenCalledWith('3-vieta');
    expect(screen.getByText('Algebra · Level 3: Middle of the AMC 10')).toBeInTheDocument();
    const idea = within(screen.getByRole('region', { name: 'The idea' }));
    expect(idea.getByText('The roots of a quadratic are tied to its coefficients.')).toBeInTheDocument();
    expect(idea.getByText('Read the sum and product off the coefficients.')).toBeInTheDocument();
    expect(idea.getByText('A symmetric expression in the roots.')).toBeInTheDocument();
    expect(idea.getByText('The sum has a minus sign.')).toBeInTheDocument();
    const formulas = within(screen.getByRole('region', { name: 'Formulas' }));
    expect(formulas.getByText('Use the sum and the product.')).toBeInTheDocument();
    expect(formulas.getByRole('link', { name: /on the formula sheet/ })).toHaveAttribute('href', '/resources/vietas-formulas');
    // The example's solution starts folded away.
    const example = within(screen.getByRole('region', { name: 'Worked example' }));
    expect(example.getByText('Find the sum of the roots.')).toBeInTheDocument();
    expect((example.getByText('Show the solution').closest('details') as HTMLDetailsElement).open).toBe(false);
    expect(screen.getByRole('link', { name: '← Guide: Algebra' })).toHaveAttribute('href', '/guide/algebra');
  });

  it('offers its own four sets, and its subtopic\'s', async () => {
    show();
    const sets = within(await screen.findByRole('region', { name: 'Practice sets' }));
    expect(sets.getByRole('link', { name: /Warm-up/ })).toHaveAttribute('href', '/practice/guide~3-vieta?mode=learn');
    expect(sets.getByRole('link', { name: /Timed set.*24 min/ })).toHaveAttribute('href', '/practice/guide~3-vieta?mode=timed');
    expect(sets.getByRole('link', { name: /Practice set.*8 problems · Level 3/ })).toBeInTheDocument();
    // A set with no problems is shown, but cannot be started.
    expect(sets.queryByRole('link', { name: /Stretch/ })).toBeNull();
    expect(sets.getByText('No problems for this set yet.')).toBeInTheDocument();
    expect(sets.getByRole('link', { name: 'Accuracy drill' })).toHaveAttribute('href', '/practice/quadratics?mode=accuracy');
    // Something solved at this level: start with the practice set.
    expect(screen.getByRole('link', { name: 'Start the practice set' })).toHaveAttribute('href', '/practice/guide~3-vieta?mode=practice');
  });

  it('starts with the warm-up when nothing at its level is solved yet', async () => {
    found = page({ progress: { solved: 0, total: 2 } });
    show();
    expect(await screen.findByRole('link', { name: 'Start the warm-up' })).toHaveAttribute('href', '/practice/guide~3-vieta?mode=learn');
  });

  it('lists the problems on it, at its level and a step either side', async () => {
    show();
    const problems = within(await screen.findByRole('region', { name: 'Practice problems' }));
    expect(problems.getByRole('heading', { name: /At this level\s*1 of 2 solved/ })).toBeInTheDocument();
    expect(problems.getByRole('heading', { name: /A step easier/ })).toBeInTheDocument();
    expect(problems.queryByRole('heading', { name: /A step harder/ })).toBeNull();
    expect(problems.getByRole('link', { name: /2020 AMC 10A #2/ })).toHaveAttribute('href', '/problems/2?topic=quadratics');
    expect(problems.getByRole('link', { name: 'All Quadratics problems' })).toHaveAttribute('href', '/problems?topic=quadratics');
    const progress = within(screen.getByRole('region', { name: 'Your progress' }));
    expect(progress.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '50');
  });

  it('shows where it sits in its subtopic, and the entry before it', async () => {
    show();
    const ladder = within(await screen.findByRole('region', { name: 'Quadratics' }));
    expect(ladder.getByRole('link', { name: 'Factoring a quadratic' })).toHaveAttribute('href', '/guide/algebra/2-factoring');
    expect(ladder.queryByRole('link', { name: "Vieta's formulas" })).toBeNull();
    expect(screen.getByRole('navigation', { name: 'Other entries' })).toHaveTextContent(/Before this.*Factoring a quadratic/);
  });

  it('names the tab with its math read out plainly', async () => {
    found = page({ entry: { ...page().entry, name: 'Powers of $x + \\frac1x$' } });
    show();
    await waitFor(() => expect(document.title).toMatch(/^Powers of x \+ 1\/x/));
    expect(plainMath('$\\frac{a + 1}{b}$ and $\\sqrt{2}$')).toBe('a + 1/b and 2');
  });

  it('puts a wrong subject in its address right', async () => {
    show('/guide/geometry/3-vieta');
    await waitFor(() => expect(screen.getByTestId('where')).toHaveTextContent('/guide/algebra/3-vieta'));
  });
});
