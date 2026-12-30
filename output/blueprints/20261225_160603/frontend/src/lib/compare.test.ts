import { describe, expect, it } from 'vitest';
import { computeDelta, formatDeltaCount, formatDeltaPct, percentDelta } from './compare';
import type { AnalyzeResponse } from './types';

function response(median: number | null, p95: number | null, anomalyCount: number): AnalyzeResponse {
  return {
    query_log_id: 1,
    metric_name: 'cpu_usage',
    time_range: { start: '2025-09-01', end: '2025-11-30', days: 91 },
    freshness: { days: 2, status: 'ok', max_bucket: '2025-12-30' },
    baseline: { median, p95, stddev: 1 },
    buckets: [],
    anomalies: Array.from({ length: anomalyCount }, (_, i) => ({
      bucket_start: `2025-10-${String(i + 1).padStart(2, '0')}`,
      value: 95,
      baseline_median: 62,
      baseline_p95: 62,
      rule: 'p95_exceeded',
    })),
    gaps: [],
  };
}

describe('compare delta calculation', () => {
  it('menghitung persentase (current - previous) / previous * 100', () => {
    expect(percentDelta(115, 100)).toBe(15);
    expect(percentDelta(92, 100)).toBe(-8);
  });

  it('handle division by zero (previous = 0)', () => {
    expect(percentDelta(10, 0)).toBeNull();
    const delta = computeDelta(response(10, 20, 2), response(0, 0, 0));
    expect(delta).toEqual({ median_pct: null, p95_pct: null, anomaly_count: 2 });
  });

  it('handle current = 0', () => {
    const delta = computeDelta(response(0, 0, 0), response(10, 20, 2));
    expect(delta).toEqual({ median_pct: -100, p95_pct: -100, anomaly_count: -2 });
  });

  it('format delta untuk panel', () => {
    expect(formatDeltaPct(12.5)).toBe('+12.5%');
    expect(formatDeltaPct(-8.3)).toBe('-8.3%');
    expect(formatDeltaPct(null)).toBe('—');
    expect(formatDeltaCount(2)).toBe('+2');
    expect(formatDeltaCount(-1)).toBe('-1');
  });
});
