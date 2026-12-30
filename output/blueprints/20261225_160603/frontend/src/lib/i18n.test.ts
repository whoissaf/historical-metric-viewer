import { describe, expect, it } from 'vitest';
import { FORBIDDEN_TERMS, formatTemplate, stringsFor, UI } from './glossary';

describe('i18n English + Indonesia', () => {
  it('formatTemplate mendukung 2 locale untuk angka desimal', () => {
    expect(formatTemplate('{n}%', { n: 12.5 }, 'en')).toBe('12.5%');
    expect(formatTemplate('{n}%', { n: 12.5 }, 'id')).toBe('12,5%');
    expect(formatTemplate(UI.summaryBuckets, { n: 121 }, 'en')).toBe('121 buckets');
    expect(formatTemplate(UI.summaryBuckets, { n: 121 }, 'id')).toBe('121 buckets');
  });

  it('semua kunci UI memiliki terjemahan EN non-kosong', () => {
    const id = stringsFor('id');
    const en = stringsFor('en');
    for (const key of Object.keys(id) as Array<keyof typeof id>) {
      expect(en[key].length).toBeGreaterThan(0);
    }
    expect(en.inputTitle).toBe('Choose a metric and time range');
    expect(en.analyzeCta).toBe('Analyze');
    expect(en.datasetBadge).toBe('Sample Dataset');
    expect(en.anomalyEmpty).toBe('No Anomaly in this range.');
  });

  it('tidak ada kata terlarang di kedua locale', () => {
    for (const language of ['id', 'en'] as const) {
      const allStrings = Object.entries(stringsFor(language))
        .map(([key, value]) => `${key} ${value}`)
        .join(' ')
        .toLowerCase();
      expect(FORBIDDEN_TERMS.filter((term) => allStrings.includes(term))).toEqual([]);
    }
  });

  it('template placeholder yang tidak dikenal tetap utuh', () => {
    expect(formatTemplate('{date} — {missing}', { date: '2025-10-10' }, 'en')).toBe(
      '2025-10-10 — {missing}'
    );
  });
});
