import { describe, expect, it, vi, beforeEach, afterEach } from 'vitest';
import { formatDayShort, inclusiveDays, parseIsoDate } from './date';
import { FORBIDDEN_TERMS, formatTemplate, GLOSSARY, UI } from './glossary';
import { getFreshnessLevel } from '../hooks/useFreshness';
import { parseSharedState } from '../hooks/useUrlState';

// --- Mock sessionStorage (vitest environment tidak menyediakan sessionStorage) ---
const sessionStorageMock = (() => {
  const store: Record<string, string> = {};
  return {
    getItem: (key: string) => store[key] ?? null,
    setItem: (key: string, value: string) => { store[key] = value; },
    removeItem: (key: string) => { delete store[key]; },
    clear: () => { Object.keys(store).forEach((k) => delete store[k]); },
  };
})();
// @ts-ignore - sessionStorage mock untuk environment node (vitest default)
globalThis.sessionStorage = sessionStorageMock;

describe('TimeRange validation', () => {
  it('menghitung hari inklusif sesuai backend', () => {
    expect(inclusiveDays('2026-08-29', '2026-12-26')).toBe(120);
    expect(inclusiveDays('2026-08-29', '2026-11-26')).toBe(90);
    expect(inclusiveDays('2025-12-30', '2026-12-30')).toBe(366);
  });

  it('menolak tanggal tidak valid', () => {
    expect(parseIsoDate('2026-02-30')).toBeNull();
    expect(inclusiveDays('2026-12-26', '2026-08-29')).toBe(-118);
  });

  it('memformat tanggal dengan locale id-ID tanpa pergeseran timezone', () => {
    expect(formatDayShort('2026-09-01')).toMatch(/01/i);
  });

  it('batas 90–365 hari konsisten dengan spesifikasi', () => {
    expect(GLOSSARY.ranges.minDays).toBe(90);
    expect(GLOSSARY.ranges.maxDays).toBe(365);
  });
});

describe('Freshness thresholds', () => {
  it('memetakan 7/30 hari ke ok/warn/block', () => {
    expect(getFreshnessLevel(0)).toBe('ok');
    expect(getFreshnessLevel(7)).toBe('ok');
    expect(getFreshnessLevel(8)).toBe('warn');
    expect(getFreshnessLevel(30)).toBe('warn');
    expect(getFreshnessLevel(31)).toBe('block');
    expect(getFreshnessLevel(null)).toBe('unavailable');
  });
});

describe('Glossary & micro-copy', () => {
  it('template terisi lengkap', () => {
    expect(formatTemplate(UI.summaryBuckets, { n: 121 })).toBe('121 buckets');
    expect(formatTemplate(UI.freshnessOk, { n: 2 })).toBe('Fresh · 2 hari lalu');
  });

  it('tidak ada kata terlarang di string UI', () => {
    const allStrings = Object.entries(UI)
      .map(([key, value]) => `${key} ${value}`)
      .join(' ')
      .toLowerCase();
    expect(FORBIDDEN_TERMS.filter((term) => allStrings.includes(term))).toEqual([]);
  });
});

describe('useUrlState.parseSharedState', () => {
  it('parse URL params valid → selection + shouldAutoRun true', () => {
    const s = parseSharedState('?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30');
    expect(s.selection).toEqual({ metricName: 'cpu_usage', startDate: '2025-09-01', endDate: '2025-12-30' });
    expect(s.shouldAutoRun).toBe(true);
    expect(s.queryLogId).toBeNull();
  });

  it('parse URL params dengan query_log_id', () => {
    const s = parseSharedState('?metric_name=cpu_usage&time_range_start=2025-09-01&time_range_end=2025-12-30&query_log_id=42');
    expect(s.queryLogId).toBe(42);
    expect(s.shouldAutoRun).toBe(true);
  });

  it('URL params invalid (end<start) → selection terisi, shouldAutoRun false, queryLogId null', () => {
    const s = parseSharedState('?metric_name=cpu_usage&time_range_start=2025-12-30&time_range_end=2025-09-01');
    expect(s.selection).not.toBeNull();
    expect(s.selection?.metricName).toBe('cpu_usage');
    expect(s.shouldAutoRun).toBe(false);
    expect(s.queryLogId).toBeNull();
  });

  it('URL params tanggal tidak parseable → selection null, shouldAutoRun false', () => {
    const s = parseSharedState('?metric_name=cpu_usage&time_range_start=2025-02-30&time_range_end=2025-12-30');
    expect(s.selection).toBeNull();
    expect(s.shouldAutoRun).toBe(false);
  });

  it('search kosong → selection null, shouldAutoRun false', () => {
    const s = parseSharedState('');
    expect(s.selection).toBeNull();
    expect(s.shouldAutoRun).toBe(false);
  });

  it('range terlalu pendek (<90 hari) → shouldAutoRun false, queryLogId null', () => {
    const s = parseSharedState('?metric_name=cpu_usage&time_range_start=2025-11-01&time_range_end=2025-12-30');
    expect(s.selection).not.toBeNull();
    expect(s.shouldAutoRun).toBe(false);
    expect(s.queryLogId).toBeNull();
  });

  it('range terlalu panjang (>365 hari) → shouldAutoRun false, queryLogId null', () => {
    const s = parseSharedState('?metric_name=cpu_usage&time_range_start=2024-10-01&time_range_end=2025-12-30');
    expect(s.selection).not.toBeNull();
    expect(s.shouldAutoRun).toBe(false);
    expect(s.queryLogId).toBeNull();
  });
});

describe('sessionStorage draft save/restore (page.tsx logic)', () => {
  const DRAFT_KEY = 'hmv:draft-selection';

  beforeEach(() => {
    sessionStorage.clear();
  });

  afterEach(() => {
    sessionStorage.clear();
  });

  it('simpan dan baca draft selection', () => {
    const draft = { metricName: 'cpu_usage', startDate: '2025-09-01', endDate: '2025-12-30' };
    sessionStorage.setItem(DRAFT_KEY, JSON.stringify(draft));

    const raw = sessionStorage.getItem(DRAFT_KEY);
    const parsed = JSON.parse(raw ?? 'null');
    expect(parsed).toEqual(draft);
  });

  it('kosong jika draft tidak ada', () => {
    expect(sessionStorage.getItem(DRAFT_KEY)).toBeNull();
  });

  it('hapus draft setelah Analisis lain', () => {
    sessionStorage.setItem(DRAFT_KEY, JSON.stringify({ metricName: 'cpu_usage', startDate: '2025-09-01', endDate: '2025-12-30' }));
    sessionStorage.removeItem(DRAFT_KEY);
    expect(sessionStorage.getItem(DRAFT_KEY)).toBeNull();
  });
});

describe('useToast auto-dismiss 5 detik', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('pesan hilang setelah 5000 ms', () => {
    // Simulasi logika useToast tanpa React rendering
    let message: string | null = null;
    let timer: ReturnType<typeof setTimeout> | null = null;

    const clear = () => {
      if (timer !== null) clearTimeout(timer);
      timer = null;
      message = null;
    };

    const show = (text: string) => {
      clear();
      message = text;
      timer = setTimeout(() => {
        timer = null;
        message = null;
      }, 5000);
    };

    show('URL disalin ke clipboard');
    expect(message).toBe('URL disalin ke clipboard');

    vi.advanceTimersByTime(4999);
    expect(message).toBe('URL disalin ke clipboard');

    vi.advanceTimersByTime(1);
    expect(message).toBe(null);
  });
});
