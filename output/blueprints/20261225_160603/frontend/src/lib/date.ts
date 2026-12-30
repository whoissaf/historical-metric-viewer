import type { Language } from './glossary';

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

/** Parse YYYY-MM-DD sebagai tanggal UTC agar tidak bergeser karena timezone lokal. */
export function parseIsoDate(value: string): Date | null {
  if (!ISO_DATE.test(value)) return null;
  const [year, month, day] = value.split('-').map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));
  if (
    date.getUTCFullYear() !== year ||
    date.getUTCMonth() !== month - 1 ||
    date.getUTCDate() !== day
  ) {
    return null;
  }
  return date;
}

export function toIsoDate(date: Date): string {
  return date.toISOString().slice(0, 10);
}

export function addDays(value: string, days: number): string {
  const date = parseIsoDate(value);
  if (!date) return '';
  date.setUTCDate(date.getUTCDate() + days);
  return toIsoDate(date);
}

/** Jumlah hari inklusif, sama dengan perhitungan backend `(end - start).days + 1`. */
export function inclusiveDays(start: string, end: string): number | null {
  const from = parseIsoDate(start);
  const to = parseIsoDate(end);
  if (!from || !to) return null;
  return Math.round((to.getTime() - from.getTime()) / 86_400_000) + 1;
}

/** Preset range inklusif: start = today - (days - 1), end = today (PRD 2.3). */
export function presetRange(
  days: number,
  today: string = toIsoDate(new Date())
): { startDate: string; endDate: string } {
  return { startDate: addDays(today, -(days - 1)), endDate: today };
}

export function formatDayShort(value: string, language: Language = 'id'): string {
  const date = parseIsoDate(value);
  const formatter = new Intl.DateTimeFormat(language === 'id' ? 'id-ID' : 'en-US', {
    day: '2-digit',
    month: 'short',
    timeZone: 'UTC',
  });
  return date ? formatter.format(date) : value;
}

export function formatDayLong(value: string, language: Language = 'id'): string {
  const date = parseIsoDate(value);
  const formatter = new Intl.DateTimeFormat(language === 'id' ? 'id-ID' : 'en-US', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  });
  return date ? formatter.format(date) : value;
}

export function formatNumber(
  value: number | null | undefined,
  unit = '',
  language: Language = 'id'
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  const formatted = new Intl.NumberFormat(language === 'id' ? 'id-ID' : 'en-US', {
    minimumFractionDigits: value % 1 === 0 ? 0 : 2,
    maximumFractionDigits: 2,
  }).format(value);
  return unit ? `${formatted}${unit === '%' ? '%' : ` ${unit}`}` : formatted;
}
