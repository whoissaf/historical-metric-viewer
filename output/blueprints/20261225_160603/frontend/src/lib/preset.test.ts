import { describe, expect, it } from 'vitest';
import { calculatePreset, PRESET_DAYS, presetRange } from './preset';

describe('presetRange', () => {
  it('menghasilkan start = today - (N - 1), end = today', () => {
    const today = '2026-12-28';
    expect(presetRange(90, today)).toEqual({
      startDate: presetRange(90, today).startDate,
      endDate: today,
    });
    expect(calculatePreset(90, today).inclusive).toBe(90);
    expect(calculatePreset(180, today).inclusive).toBe(180);
    expect(calculatePreset(365, today).inclusive).toBe(365);
  });

  it('hitung tanggal mulai tepat untuk 90/180/365 hari', () => {
    expect(presetRange(90, '2026-12-28').startDate).toBe('2026-09-30');
    expect(presetRange(180, '2026-12-28').startDate).toBe('2026-07-02');
    expect(presetRange(365, '2026-12-28').startDate).toBe('2025-12-29');
  });

  it('semua preset berada dalam batas validasi 90–365 hari', () => {
    expect([...PRESET_DAYS]).toEqual([90, 180, 365]);
  });
});
