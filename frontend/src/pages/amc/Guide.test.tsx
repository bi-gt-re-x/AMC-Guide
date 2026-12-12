/** The Guide (pages/amc/Guide.tsx): one outline, sorted by difficulty, subtopic or technique. */
import { fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { amc, type GuideEntry, type GuideLevel } from '@/services/amc';
import Guide from './Guide';

const entry = (over: Partial<GuideEntry> & Pick<GuideEntry, 'id' | 'name' | 'level'>): GuideEntry => ({
  number: 1, topic: { id: 'quadratics', name: 'Quadratics' }, sheet: null, learn: ['Read the roots off the factors.'],
  sample: { problem: 'Find the sum of the roots.', steps: ['The sum is seven.'], answer: '$7$' }, tries: [], ...over,
});
const levels: GuideLevel[] = [
  { level: 1, name: 'First steps', where: 'AMC 10 #1–5', goal: 'Compute without slips.', ratings: [1, 2] },
  { level: 8, name: 'Late AIME', where: 'AIME #11–15', goal: 'Build the polynomial yourself.', ratings: [9.5, 12] },
];
const vieta = { id: 'vietas-formulas', name: "Vieta's formulas" };
const entries = [
  entry({ id: '1-a', name: 'Factoring', level: 1, sheet: vieta,
          tries: [{ id: 'p-1', short: '#4', rating: 2, solved: true, topic_name: 'Quadratics', source: '', preview: '' }] }),
  entry({ id: '1-b', name: 'Percents', level: 1, topic: { id: 'word-problems', name: 'Rates' } }),
  entry({ id: '8-c', name: 'Hidden roots', level: 8, sheet: vieta }),
];

const show = (path = '/guide') => render(<MemoryRouter initialEntries={[path]}><Guide /></MemoryRouter>);
const headings = () => screen.getAllByRole('heading', { level: 3 }).map((h) => h.textContent);

beforeEach(() => {
  vi.spyOn(amc, 'guide').mockResolvedValue({
    success: true, levels, subjects: [{ id: 'algebra', name: 'Algebra', color: 'blue', blurb: 'All of it.', entries }],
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

  it('opens an entry on its sample, with the solution folded away, and the way to more', async () => {
    show('/guide?by=topic');
    const name = await screen.findByText('Factoring');
    const box = name.closest('details') as HTMLDetailsElement;
    expect(box.open).toBe(false);
    const inside = within(box);
    expect(inside.getByText('Find the sum of the roots.')).toBeInTheDocument();
    expect((inside.getByText('Show the solution').closest('details') as HTMLDetailsElement).open).toBe(false);
    expect(box.querySelector('a[href="/problems/p-1"]')).toHaveTextContent('Solved');
    expect(box.querySelector('a[href="/resources/vietas-formulas"]')).not.toBeNull();
    expect(box.querySelector('a[href="/topics/quadratics"]')).not.toBeNull();
  });
});
