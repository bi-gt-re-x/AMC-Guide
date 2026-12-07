/**
 * The Resources page (pages/amc/Resources.tsx): its formula sheet, its outside
 * links, and one technique's page
 * (Technique.tsx), from what the API sends: src/test/fixtures/amc/techniques.json
 * is the list trimmed to the first entry of each tier in each subject, plus
 * Vieta's formulas, and technique.json is Vieta's formulas' page.
 */
import { fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { NoticesProvider } from '@/components';
import { amc } from '@/services/amc';
import sheet from '@/test/fixtures/amc/techniques.json';
import page from '@/test/fixtures/amc/technique.json';
import Technique from './Technique';
import Resources from './Resources';
import { RESOURCE_GROUPS } from './resourceLinks';

function WhereAmI() {
  const at = useLocation();
  return <p data-testid="where">{at.pathname + at.search}</p>;
}

function show(path = '/resources') {
  render(
    <NoticesProvider>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/resources" element={<><Resources /><WhereAmI /></>} />
          <Route path="/resources/:techniqueId" element={<><Technique /><WhereAmI /></>} />
        </Routes>
      </MemoryRouter>
    </NoticesProvider>,
  );
}

beforeEach(() => {
  /* eslint-disable @typescript-eslint/no-explicit-any */
  vi.spyOn(amc, 'techniques').mockResolvedValue(sheet as any);
  vi.spyOn(amc, 'technique').mockResolvedValue(page as any);
  /* eslint-enable @typescript-eslint/no-explicit-any */
});

afterEach(() => vi.restoreAllMocks());

const rowNames = () => screen.getAllByRole('link').filter((a) => a.classList.contains('am-tech-row'))
  .map((a) => a.querySelector('strong')?.textContent);

describe('The formula sheet', () => {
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

  it('makes each technique one row that opens its own page', async () => {
    show();
    // Found by address: jsdom cannot work out the name of a link with KaTeX in it.
    await screen.findByText("Vieta's formulas");
    const vieta = document.querySelector('a[href="/resources/vietas-formulas"]') as HTMLElement;
    expect(vieta).toHaveTextContent("Vieta's formulas");
    const row = sheet.sections[0]!.entries.find((e) => e.name === "Vieta's formulas")!;
    expect(vieta).toHaveTextContent(String(row.number));
    expect(vieta).toHaveTextContent(`${row.technique!.problems} problems`);
    // The list is the names and the gist; the formulas are on the technique's page.
    expect(vieta.querySelector('.am-tech-formulas')).toBeNull();
    fireEvent.click(vieta);
    expect(await screen.findByRole('heading', { level: 1, name: "Vieta's formulas" })).toBeInTheDocument();
    expect(screen.getByTestId('where')).toHaveTextContent('/resources/vietas-formulas');
  });

  it('filters every subject at once, formulas included, and says when nothing matches', async () => {
    show();
    const box = await screen.findByRole('searchbox', { name: 'Filter techniques' });
    fireEvent.change(box, { target: { value: 'vieta' } });
    expect(rowNames()).toEqual(["Vieta's formulas"]);
    expect(screen.getByTestId('where')).toHaveTextContent('q=vieta');
    fireEvent.change(box, { target: { value: 'nothing like this' } });
    expect(screen.getByText(/Nothing matches/)).toBeInTheDocument();
  });

  it('keeps one level when asked', async () => {
    show();
    fireEvent.click(await screen.findByRole('button', { name: 'Advanced' }));
    expect(screen.getByTestId('where')).toHaveTextContent('level=3');
    const advanced = sheet.sections.flatMap((s) => s.entries.filter((e) => e.tier === 3).map((e) => e.name));
    expect(rowNames()).toEqual(advanced);
    expect(screen.getByRole('button', { name: 'Advanced' })).toHaveAttribute('aria-pressed', 'true');
  });
});

describe("A technique's page", () => {
  it('shows the formulas, when to use it, and where it sits in its subject', async () => {
    show('/resources/vietas-formulas');
    expect(await screen.findByRole('heading', { level: 1, name: "Vieta's formulas" })).toBeInTheDocument();
    expect(amc.technique).toHaveBeenCalledWith('vietas-formulas');
    expect(screen.getByText(`Algebra · ${page.entry.number} of ${page.section.count}`)).toBeInTheDocument();
    const formulas = screen.getByRole('region', { name: 'The formulas' });
    expect(formulas.querySelectorAll('.katex').length).toBeGreaterThan(0);
    expect(screen.getByRole('region', { name: 'When to use it' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: `All ${page.entry.technique.problems} problems` }))
      .toHaveAttribute('href', '/problems?technique=vieta');
  });

  it('works an example, with the solution folded away until asked for', async () => {
    show('/resources/vietas-formulas');
    const example = await screen.findByRole('region', { name: 'Example' });
    expect(example).toHaveTextContent('Find');
    const solution = example.querySelector('details') as HTMLDetailsElement;
    expect(solution.open).toBe(false);
    fireEvent.click(within(example).getByText('Show the solution'));
    expect(solution.open).toBe(true);
    expect(within(example).getAllByRole('listitem')).toHaveLength(page.entry.example.steps.length);
    expect(within(example).getByText(/Answer:/)).toBeInTheDocument();
  });

  it('offers its problems to try, and the easier and harder techniques beside it', async () => {
    show('/resources/vietas-formulas');
    const tries = within(await screen.findByRole('region', { name: 'Try it on these' })).getAllByRole('link');
    expect(tries.map((a) => a.getAttribute('href'))).toEqual(page.tries.map((p) => `/problems/${p.id}`));
    expect(tries[2]).toHaveTextContent('Solved');
    const pager = screen.getByRole('navigation', { name: 'More in this subject' });
    expect(within(pager).getByRole('link', { name: /Easier/ })).toHaveAttribute('href', `/resources/${page.previous.id}`);
    expect(within(pager).getByRole('link', { name: /Harder/ })).toHaveAttribute('href', `/resources/${page.next.id}`);
    expect(screen.getByRole('link', { name: 'Algebra' })).toHaveAttribute('href', '/resources#tech-sec-algebra');
  });
});

describe('The outside links', () => {
  it('opens on the formula sheet and switches to the links', async () => {
    show();
    expect(await screen.findByRole('heading', { level: 1, name: 'Resources' })).toBeInTheDocument();
    expect(await screen.findByRole('heading', { level: 2, name: /Algebra/ })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Contests, forums & books' }));
    expect(screen.getByTestId('where')).toHaveTextContent('/resources?view=links');
    const groups = screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent);
    expect(groups).toEqual(RESOURCE_GROUPS.map((g) => g.name));
    expect(screen.queryByRole('heading', { level: 2, name: /Algebra/ })).toBeNull();
  });

  it('gives every link what it is for, and opens other sites in a new tab', () => {
    show('/resources?view=links');
    for (const g of RESOURCE_GROUPS) {
      for (const link of g.links) {
        expect(link.description.length).toBeGreaterThan(30);
        expect(Boolean(link.url) && Boolean(link.to)).toBe(false);
        if (link.url) {
          expect(link.url).toMatch(/^https:\/\//);
          const a = screen.getByRole('link', { name: new RegExp(link.name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')) });
          expect(a).toHaveAttribute('href', link.url);
          expect(a).toHaveAttribute('target', '_blank');
          expect(a).toHaveAttribute('rel', 'noopener noreferrer');
        }
      }
    }
    // The contests, their solutions, the mock contest forum and the books are all there.
    expect(screen.getByRole('link', { name: /American Mathematics Competitions/ })).toHaveAttribute('href', 'https://maa.org/student-programs/amc/');
    expect(screen.getByRole('link', { name: /AoPS Mock Contests forum/ })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /AIME Problems and Solutions/ })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 2, name: 'Books' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Mock contests in AMC Guide' })).toHaveAttribute('href', '/mock-contests');
  });
});
