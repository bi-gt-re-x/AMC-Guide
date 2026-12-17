/** The Guide (pages/amc/Guide.tsx): an outline for each subject, sorted by difficulty, subtopic or technique. */
import { fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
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

const show = (path = '/guide') => render(<MemoryRouter initialEntries={[path]}><Guide /></MemoryRouter>);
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

  it('goes to another subject, which has its own goals and its own sample problems', async () => {
    show('/guide?by=topic');
    expect(await screen.findByRole('button', { name: 'Algebra' })).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(screen.getByRole('button', { name: 'Geometry' }));
    expect(screen.getByRole('heading', { level: 2, name: /Geometry/ })).toBeInTheDocument();
    // The sort stays as it was.
    expect(headings()).toEqual(['Angles']);
    expect(screen.getByText('They add to a half turn.')).toBeInTheDocument();
    expect(screen.getByText('Find the third angle.')).toBeInTheDocument();
    // No problems from the bank at its level: no "Then try".
    expect(screen.queryByText('Then try')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Difficulty' }));
    expect(screen.getByText('Know the angle facts.')).toBeInTheDocument();
    expect(screen.queryByText('Compute without slips.')).toBeNull();
  });

  it('folds each level under its heading, open to begin with', async () => {
    show();
    const level = (await screen.findByRole('heading', { level: 3, name: /Level 1/ })).closest('details') as HTMLDetailsElement;
    expect(level.open).toBe(true);
    expect(within(level).getByText('Compute without slips.').closest('summary')).not.toBeNull();
    expect(within(level).getByText('Percents').closest('summary')?.closest('details')).not.toBe(level);
  });

  it('gives a subtopic one colour, and the first few different ones', () => {
    const at = (id: string) => entry({ id, name: id, level: 1, topic: { id, name: id } });
    const tones = topicTones(['a', 'b', 'a', 'c', 'd', 'e', 'f'].map(at));
    expect(tones.size).toBe(6);
    expect(new Set(['a', 'b', 'c', 'd', 'e'].map((id) => tones.get(id))).size).toBe(5);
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
