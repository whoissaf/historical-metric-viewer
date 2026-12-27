export interface MetricOption {
  metric_name: string;
  description: string;
}

export interface HealthResponse {
  rollup_ok: boolean;
  freshness_days: number | null;
  demo_schema_ok: boolean;
}

export interface Bucket {
  bucket_start: string;
  avg_value: number | null;
  p95_value: number | null;
  max_value: number | null;
  sample_count: number;
  is_gap: boolean;
}

export interface Anomaly {
  bucket_start: string;
  value: number;
  baseline_median: number;
  baseline_p95: number;
  rule: string;
}

export interface Baseline {
  median: number | null;
  p95: number | null;
  stddev: number | null;
}

export interface AnalyzeResponse {
  query_log_id: number;
  metric_name: string;
  time_range: {
    start: string;
    end: string;
    days: number;
  };
  freshness: {
    days: number;
    status: 'ok' | 'warning' | 'blocked';
    max_bucket: string;
  };
  baseline: Baseline;
  buckets: Bucket[];
  anomalies: Anomaly[];
  gaps: string[];
  narration?: string | null;
}

export interface InputSelection {
  metricName: string;
  startDate: string;
  endDate: string;
}

export type WizardStep = 1 | 2 | 3;

export type FreshnessLevel = 'ok' | 'warn' | 'block' | 'unavailable';

export type AnalyzeErrorCode =
  | 'INVALID_METRIC'
  | 'INVALID_RANGE'
  | 'NO_DATA'
  | 'FRESHNESS_BLOCK'
  | 'INTERNAL'
  | 'TIMEOUT'
  | 'NETWORK'
  | 'UNKNOWN';

export interface AnalyzeError {
  code: AnalyzeErrorCode;
  message: string;
}
