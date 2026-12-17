/** The Guide (pages/amc/Guide.tsx): an outline for each subject, sorted by difficulty, subtopic or technique. */
import { fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation, useParams } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { amc, type GuideEntry, type GuideLevel } from '@/services/amc';
import Guide, { topicTones } from './Guide';

const entry = (over: Partial<GuideEntry> & Pick<GuideEntry, 'id' | 'name' | 'level'>): GuideEntry => ({
  number: 1, topic: { id: 'quadratics', name: 'Quadratics' }, sheet: null, learn: ['Read the roots off the factors.'],
  sample: { problem: 'Find the sum of the roots.', steps: ['The sum is seven.'], answer: '$7$' }, tries: [], ...over,
});
const levels: GuideLevel[] = [
  { level: 1, name: 'First steps', where: 'AMC 10 #1–5', ratings: [1, 2] },
  { level: 8, name: 'Late AIME', where: 'AIME #11–15', ratings: [9.5, 12] },
];
const vieta = { id: 'vietas-formulas', name: "Vieta's formulas" };
const entries = [
  entry({ id: '1-a', name: 'Factoring', level: 1, sheet: vieta,
          tries: [{ id: 'p-1', short: '#4', rating: 2, solved: true, topic_name: 'Quadratics', source: '', preview: '' }] }),
  entry({ id: '1-b', name: 'Percents', level: 1, topic: { id: 'word-problems', name: 'Rates' } }),
  entry({ id: '8-c', name: 'Hidden roots', level: 8, sheet: vieta }),
];
const goals = (first: string) => [first, '', '', '', '', '', '', 'Finish.'];
const subjects = [
  { id: 'algebra', name: 'Algebra', color: 'blue', blurb: 'All of it.', goals: goals('Compute without slips.'), entries },
  { id: 'geometry', name: 'Geometry', color: 'rose', blurb: 'Figures.', goals: goals('Know the angle facts.'), entries: [
    entry({ id: '1-d', name: 'Angles on a line', level: 1, topic: { id: 'angle-chasing', name: 'Angles' },
            learn: ['They add to a half turn.'],
            sample: { problem: 'Find the third angle.', steps: ['They add to $180$.', 'So it is $40$.'], answer: '$40$' } }),
  ] },
];

/** Where the page went: an entry's own page stands in for pages/amc/GuideEntry.tsx. */
function Where() {
  const { subjectId, entryId } = useParams();
  const { search } = useLocation();
  return <p data-testid="where">{`${subjectId ?? ''}|${entryId ?? ''}|${search}`}</p>;
}
const show = (path = '/guide') => render(
  <MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route path="/guide" element={<><Guide /><Where /></>} />
      <Route path="/guide/:subjectId" element={<><Guide /><Where /></>} />
      <Route path="/guide/:subjectId/:entryId" element={<Where />} />
    </Routes>
  </MemoryRouter>,
);
const where = () => screen.getByTestId('where').textContent;
const headings = () => screen.getAllByRole('heading', { level: 3 }).map((h) => h.textContent);

beforeEach(() => {
  vi.spyOn(amc, 'guide').mockResolvedValue({
    success: true, levels, subjects,
  } as never);
});
afterEach(() => vi.restoreAllMocks());

describe('The guide', () => {
  it('runs through the levels in order, and sorts by subtopic or technique', async () => {
    show();
    expect(await screen.findByRole('heading', { level: 2, name: /Algebra/ })).toBeInTheDocument();
    expect(headings()).toEqual(['Level 1: First steps', 'Level 8: Late AIME']);
    fireEvent.click(screen.getByRole('button', { name: 'Subtopic' }));
    expect(headings()).toEqual(['Quadratics', 'Rates']);
    // Easiest first inside a subtopic.
    const quadratics = within(screen.getByRole('region', { name: 'Quadratics' }));
    expect(quadratics.getAllByText(/^Level/).map((n) => n.textContent)).toEqual(['Level 1', 'Level 8']);
    fireEvent.click(screen.getByRole('button', { name: 'Technique' }));
    // An entry the formula sheet has no page for stands under its own name.
    expect(headings()).toEqual(["Vieta's formulas", 'Percents']);
  });

  it('goes to another subject at its own address, with its own goals and entries', async () => {
    show('/guide?by=topic');
    expect(await screen.findByRole('button', { name: 'Algebra' })).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(screen.getByRole('button', { name: 'Geometry' }));
    expect(await screen.findByRole('heading', { level: 2, name: /Geometry/ })).toBeInTheDocument();
    // Its own page, and the sort stays as it was.
    expect(where()).toBe('geometry||?by=topic');
    expect(headings()).toEqual(['Angles']);
    expect(screen.getByText('They add to a half turn.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Angles on a line/ })).toHaveAttribute('href', '/guide/geometry/1-d');
    fireEvent.click(screen.getByRole('button', { name: 'Difficulty' }));
    expect(screen.getByText('Know the angle facts.')).toBeInTheDocument();
    expect(screen.queryByText('Compute without slips.')).toBeNull();
    expect(where()).toBe('geometry||');
  });

  it('still lands on a subject from its old address', async () => {
    show('/guide?subject=geometry&by=technique');
    expect(await screen.findByRole('heading', { level: 2, name: /Geometry/ })).toBeInTheDocument();
    expect(where()).toBe('geometry||?by=technique');
  });

  it('folds each level under its heading, open to begin with', async () => {
    show();
    const level = (await screen.findByRole('heading', { level: 3, name: /Level 1/ })).closest('details') as HTMLDetailsElement;
    expect(level.open).toBe(true);
    expect(within(level).getByText('Compute without slips.').closest('summary')).not.toBeNull();
    expect(within(level).getByText('Percents').closest('a')).toHaveAttribute('href', '/guide/algebra/1-b');
  });

  it('gives a subtopic one colour, and the first few different ones', () => {
    const at = (id: string) => entry({ id, name: id, level: 1, topic: { id, name: id } });
    const tones = topicTones(['a', 'b', 'a', 'c', 'd', 'e', 'f'].map(at));
    expect(tones.size).toBe(6);
    expect(new Set(['a', 'b', 'c', 'd', 'e'].map((id) => tones.get(id))).size).toBe(5);
  });

  it('opens each entry on a page of its own', async () => {
    show('/guide?by=topic');
    const row = (await screen.findByText('Factoring')).closest('a') as HTMLAnchorElement;
    expect(row).toHaveAttribute('href', '/guide/algebra/1-a');
    // What it teaches first, under its name; the rest is on its page.
    expect(within(row).getByText('Read the roots off the factors.')).toBeInTheDocument();
    expect(screen.queryByText('Find the sum of the roots.')).toBeNull();
    fireEvent.click(row);
    expect(where()).toBe('algebra|1-a|');
  });
});
