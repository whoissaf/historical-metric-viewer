import type { Anomaly, Bucket } from './types';

export const CSV_HEADERS = [
  'bucket_start',
  'avg_value',
  'p95_value',
  'max_value',
  'sample_count',
  'is_anomaly',
  'anomaly_rule',
] as const;

function escapeCsv(value: string | number | boolean | null | undefined): string {
  if (value === null || value === undefined) return '';
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

/** Export client-side (PRD 2.6): bucket + flag/rule anomali, tanpa server call. */
export function buildCsv(buckets: Bucket[], anomalies: Anomaly[]): string {
  const byDate = new Map(anomalies.map((a) => [a.bucket_start, a]));
  const lines: string[] = [CSV_HEADERS.join(',')];
  for (const bucket of buckets) {
    const anomaly = byDate.get(bucket.bucket_start);
    lines.push(
      [
        bucket.bucket_start,
        bucket.avg_value,
        bucket.p95_value,
        bucket.max_value,
        bucket.sample_count,
        anomaly ? 'true' : 'false',
        anomaly?.rule ?? '',
      ]
        .map(escapeCsv)
        .join(',')
    );
  }
  return `${lines.join('\n')}\n`;
}

export function csvFilename(metricName: string, start: string, end: string): string {
  return `hmv-${metricName}-${start}-${end}.csv`;
}

export function downloadCsv(content: string, filename: string): void {
  const blob = new Blob([content], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
