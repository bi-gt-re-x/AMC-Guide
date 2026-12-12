import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { amc } from '@/services/amc';
import { WrittenSolution } from './WrittenSolution';

const status = (available: boolean) => ({ success: true, available, provider: '', label: '', used_today: 0, limit: 80, setup: '' });
const show = () => render(<WrittenSolution problemId="2008-amc-10a-3" aopsUrl="https://example.org/p3" stepwise={false} />);

afterEach(() => { cleanup(); vi.restoreAllMocks(); });

it('the Solution button shows the written solution, says who wrote it, and folds it away again', async () => {
  vi.spyOn(amc, 'aiStatus').mockResolvedValue(status(true) as any);
  const asked = vi.spyOn(amc, 'solution').mockResolvedValue(
    { success: true, message: '', solution: ['Add them up.', 'That makes nine.'], insight: 'Pair them.', trap: 'Off by one.' } as any);
  show();
  fireEvent.click(await screen.findByRole('button', { name: 'Solution' }));
  expect(await screen.findByText('That makes nine.')).toBeInTheDocument();
  expect(screen.getByText(/Written by AI/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole('button', { name: 'Hide solution' }));
  expect(screen.queryByText('That makes nine.')).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: 'Solution' }));
  expect(screen.getByText('That makes nine.')).toBeInTheDocument();
  expect(asked).toHaveBeenCalledTimes(1);
});

it('with none to show it says why and links AoPS', async () => {
  vi.spyOn(amc, 'aiStatus').mockResolvedValue(status(true) as any);
  vi.spyOn(amc, 'solution').mockResolvedValue({ success: false, message: 'No solution yet.' } as any);
  show();
  fireEvent.click(await screen.findByRole('button', { name: 'Solution' }));
  expect(await screen.findByText('No solution yet.')).toBeInTheDocument();
  expect(screen.getByRole('link', { name: /AoPS/ })).toBeInTheDocument();
});

it('without a model key there is no button, only the AoPS link', async () => {
  vi.spyOn(amc, 'aiStatus').mockResolvedValue(status(false) as any);
  show();
  expect(await screen.findByText(/no AMC Guide write-up yet/)).toBeInTheDocument();
  expect(screen.queryByRole('button')).toBeNull();
});
