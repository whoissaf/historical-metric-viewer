import { inclusiveDays, presetRange } from './date';

export const PRESET_DAYS = [90, 180, 365] as const;
export type PresetDays = (typeof PRESET_DAYS)[number];

export { presetRange };

/** Hitung rentang preset dan pastikan panjang hari inklusif sesuai permintaan. */
export function calculatePreset(days: PresetDays, today: string) {
  const range = presetRange(days, today);
  return { ...range, inclusive: inclusiveDays(range.startDate, range.endDate) };
}
