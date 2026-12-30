export interface MetricOption {
  metric_name: string;
  description: string | null;
  unit: string | null;
  owner: string | null;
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

export interface Annotation {
  id: number;
  metric_name: string;
  bucket_start: string;
  note: string;
  created_at: string;
}

export interface Baseline {
  median: number | null;
  p95: number | null;
  stddev: number | null;
}

export interface AnalyzeResponse {
  query_log_id: number;
  metric_name: string;
  granularity?: 'day' | 'week';
  anomaly_config?: Record<string, number>;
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

export interface CompareDelta {
  median_pct: number | null;
  p95_pct: number | null;
  anomaly_count: number;
}

export interface CompareResponse {
  current: AnalyzeResponse;
  previous: AnalyzeResponse;
  delta: CompareDelta;
}

export interface AnomalyConfig {
  p95_threshold?: number;
  stddev_multiplier?: number;
}

export type Granularity = 'day' | 'week';

export interface InputSelection {
  metricName: string;
  startDate: string;
  endDate: string;
  granularity?: Granularity;
  anomalyConfig?: AnomalyConfig;
}

export type WizardStep = 1 | 2 | 3;

export type FreshnessLevel = 'ok' | 'warn' | 'block' | 'unavailable';

export type AnalyzeErrorCode =
  | 'INVALID_METRIC'
  | 'INVALID_RANGE'
  | 'NO_DATA'
  | 'FRESHNESS_BLOCK'
  | 'NOT_FOUND'
  | 'INTERNAL'
  | 'TIMEOUT'
  | 'NETWORK'
  | 'UNKNOWN';

export interface AnalyzeError {
  code: AnalyzeErrorCode;
  message: string;
}
