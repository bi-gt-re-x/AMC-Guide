import { describe, expect, it } from 'vitest';
import { safeNext } from './safeNext';

describe('where signing in finishes', () => {
  it('is the page that was asked for', () => {
    expect(safeNext('/study-plan?week=2')).toBe('/study-plan?week=2');
  });

  it('is the front door when nothing was', () => {
    expect(safeNext(null)).toBe('/');
    expect(safeNext('')).toBe('/');
  });

  it('is never another site', () => {
    for (const bad of [
      'https://evil.example', '//evil.example', '/\\evil.example', '\\\\evil.example', 'javascript:alert(1)',
      '/\t/evil.example', '/\n/evil.example', 'evil.example', `/${'a'.repeat(600)}`,
    ]) {
      expect(safeNext(bad), bad).toBe('/');
    }
  });
});
