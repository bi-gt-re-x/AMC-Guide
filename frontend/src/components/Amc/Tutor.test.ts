/** The step-by-step help's answer box (components/Amc/Tutor.tsx): a number typed
 *  the way a student would, matched against the number the step works out. */
import { describe, expect, it } from 'vitest';
import { parseValue, sameValue } from './Tutor';

describe('a typed step answer', () => {
  it('reads whole numbers, decimals, fractions and a sign', () => {
    expect(parseValue('84')).toEqual([84, 1]);
    expect(parseValue(' -3 ')).toEqual([-3, 1]);
    expect(parseValue('0.5')).toEqual([5, 10]);
    expect(parseValue('.25')).toEqual([25, 100]);
    expect(parseValue('2/3')).toEqual([2, 3]);
    expect(parseValue('+7')).toEqual([7, 1]);
    expect(parseValue('3.')).toEqual([3, 1]);
    for (const bad of ['', 'x', '1/0', '1/2/3', '-']) expect(parseValue(bad)).toBeNull();
  });

  it('matches the same number however it is written', () => {
    expect(sameValue('45', '45')).toBe(true);
    expect(sameValue('4/6', '2/3')).toBe(true);
    expect(sameValue('0.75', '3/4')).toBe(true);
    expect(sameValue('-11/3', '-11/3')).toBe(true);
    expect(sameValue('44', '45')).toBe(false);
    expect(sameValue('nope', '45')).toBe(false);
  });
});
