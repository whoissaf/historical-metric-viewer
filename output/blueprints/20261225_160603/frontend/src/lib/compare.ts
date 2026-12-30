import type { AnalyzeResponse, CompareDelta } from './types';

/** (current - previous) / previous * 100; bagi nol -> null (PRD 10.4). */
export function percentDelta(current: number | null | undefined, previous: number | null | undefined): number | null {
  if (
    current === null || current === undefined ||
    previous === null || previous === undefined ||
    previous === 0 ||
    !Number.isFinite(current) || !Number.isFinite(previous)
  ) {
    return null;
  }
  return Math.round(((current - previous) / previous) * 10000) / 100;
}

export function computeDelta(current: AnalyzeResponse, previous: AnalyzeResponse): CompareDelta {
  return {
    median_pct: percentDelta(current.baseline.median, previous.baseline.median),
    p95_pct: percentDelta(current.baseline.p95, previous.baseline.p95),
    anomaly_count: current.anomalies.length - previous.anomalies.length,
  };
}

export function formatDeltaPct(value: number | null): string {
  if (value === null) return '—';
  const sign = value > 0 ? '+' : '';
  return `${sign}${value}%`;
}

export function formatDeltaCount(value: number): string {
  return value > 0 ? `+${value}` : String(value);
}
