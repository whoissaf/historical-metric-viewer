import { describe, expect, it } from 'vitest';
import { buildCsv, csvFilename, CSV_HEADERS } from './csv';
import type { Anomaly, Bucket } from './types';

const buckets: Bucket[] = [
  {
    bucket_start: '2025-10-01',
    avg_value: 62,
    p95_value: 65,
    max_value: 68,
    sample_count: 1440,
    is_gap: false,
  },
  {
    bucket_start: '2025-10-02',
    avg_value: null,
    p95_value: null,
    max_value: null,
    sample_count: 0,
    is_gap: true,
  },
];

const anomalies: Anomaly[] = [
  {
    bucket_start: '2025-10-01',
    value: 95,
    baseline_median: 62,
    baseline_p95: 65,
    rule: 'p95_exceeded',
  },
];

describe('CSV export', () => {
  it('header sesuai kontrak & menandai anomaly', () => {
    const csv = buildCsv(buckets, anomalies);
    const lines = csv.trim().split('\n');
    expect(lines[0]).toBe(CSV_HEADERS.join(','));
    expect(lines[1]).toBe('2025-10-01,62,65,68,1440,true,p95_exceeded');
    expect(lines[2]).toBe('2025-10-02,,,,0,false,');
  });

  it('filename mengikuti pola hmv-{metric}-{start}-{end}.csv', () => {
    expect(csvFilename('cpu_usage', '2025-09-01', '2025-12-30')).toBe(
      'hmv-cpu_usage-2025-09-01-2025-12-30.csv'
    );
  });
});
