/**
 * The Techniques page (pages/amc/Techniques.tsx) from what GET /api/amc/techniques
 * sends: src/test/fixtures/amc/techniques.json is the sheet trimmed to the first
 * entry of each tier in each subject, plus Vieta's formulas.
 */
import { fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { NoticesProvider } from '@/components';
import { amc } from '@/services/amc';
import sheet from '@/test/fixtures/amc/techniques.json';
import Techniques from './Techniques';

function WhereAmI() {
  const at = useLocation();
  return <p data-testid="where">{at.pathname + at.search}</p>;
}

function show(path = '/techniques') {
  render(
    <NoticesProvider>
      <MemoryRouter initialEntries={[path]}>
        <Routes><Route path="/techniques" element={<><Techniques /><WhereAmI /></>} /></Routes>
      </MemoryRouter>
    </NoticesProvider>,
  );
}

beforeEach(() => {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  vi.spyOn(amc, 'techniques').mockResolvedValue(sheet as any);
});

afterEach(() => vi.restoreAllMocks());

const entry = (name: string) => screen.getByRole('heading', { level: 4, name }).closest('li') as HTMLElement;

describe('The Techniques page', () => {
  it('lists every subject in order, each from the basics to the advanced', async () => {
    show();
    expect(await screen.findByRole('heading', { level: 2, name: /Algebra/ })).toBeInTheDocument();
    const subjects = screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent?.trim());
    expect(subjects).toEqual(sheet.sections.map((s) => s.name));
    const algebra = screen.getByRole('heading', { level: 2, name: /Algebra/ }).closest('section') as HTMLElement;
    const tiers = within(algebra).getAllByRole('heading', { level: 3 }).map((h) => h.textContent);
    expect(tiers.map((t) => t?.split(' ')[0])).toEqual(['Basics', 'Core', 'Advanced']);
    expect(screen.getByRole('navigation', { name: 'Subjects' })).toHaveTextContent('Trigonometry');
  });

  it('draws the formulas and links a technique to its problems with the count solved', async () => {
    show();
    await screen.findByRole('heading', { level: 4, name: "Vieta's formulas" });
    const vieta = entry("Vieta's formulas");
    expect(vieta.querySelector('.katex')).not.toBeNull();
    const vietaRow = sheet.sections[0]!.entries.find((e) => e.name === "Vieta's formulas")!;
    const link = within(vieta).getByRole('link', { name: new RegExp(`${vietaRow.technique!.problems} problems · 3 solved`) });
    expect(link).toHaveAttribute('href', '/problems?technique=vieta');
    // A formula with no technique of its own has nothing to link to.
    expect(within(entry('Right-triangle trig')).queryByRole('link')).toBeNull();
  });

  it('filters every subject at once, and says when nothing matches', async () => {
    show();
    const box = await screen.findByRole('searchbox', { name: 'Filter techniques' });
    fireEvent.change(box, { target: { value: 'vieta' } });
    expect(screen.getAllByRole('heading', { level: 4 }).map((h) => h.textContent)).toEqual(["Vieta's formulas"]);
    expect(screen.getByTestId('where')).toHaveTextContent('q=vieta');
    fireEvent.change(box, { target: { value: 'nothing like this' } });
    expect(screen.getByText(/Nothing matches/)).toBeInTheDocument();
  });

  it('keeps one level when asked', async () => {
    show();
    fireEvent.click(await screen.findByRole('button', { name: 'Advanced' }));
    expect(screen.getByTestId('where')).toHaveTextContent('level=3');
    const shown = screen.getAllByRole('heading', { level: 4 }).map((h) => h.textContent);
    const advanced = sheet.sections.flatMap((s) => s.entries.filter((e) => e.tier === 3).map((e) => e.name));
    expect(shown).toEqual(advanced);
    expect(screen.getByRole('button', { name: 'Advanced' })).toHaveAttribute('aria-pressed', 'true');
  });
});
