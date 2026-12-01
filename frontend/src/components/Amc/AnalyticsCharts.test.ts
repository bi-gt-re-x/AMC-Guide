/**
 * The Performance chart's count axis: a round step that keeps the labels to
 * about five, however busy the busiest week was (a 550-answer week once drew
 * a label every 25).
 */
import { describe, expect, it } from 'vitest';
import { niceStep } from './AnalyticsCharts';

describe('niceStep', () => {
  it('is 1, 2 or 5 times a power of ten', () => {
    expect([4, 8, 12, 30, 72, 100, 550, 4000].map((top) => niceStep(top))).toEqual([1, 2, 5, 10, 20, 20, 200, 1000]);
  });

  it('never needs more than about five gaps to reach the top', () => {
    for (let top = 1; top <= 5000; top += 7) {
      expect(Math.ceil(top / niceStep(top))).toBeLessThanOrEqual(5);
    }
  });
});
