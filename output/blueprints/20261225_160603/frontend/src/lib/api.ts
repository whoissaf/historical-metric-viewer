import { getActiveStrings } from './locale';
import type { AnalyzeError, AnalyzeErrorCode, AnalyzeResponse, Annotation, CompareResponse, HealthResponse, MetricOption } from './types';

const ANALYZE_TIMEOUT_MS = 10_000;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

/** Error code contract lengkap (PRD 6.2). */
export function mapErrorCode(code: string | undefined, status: number): AnalyzeError {
  const ui = getActiveStrings();
  switch (code) {
    case 'INVALID_METRIC':
      return { code: 'INVALID_METRIC', message: ui.errorInvalidMetric };
    case 'INVALID_RANGE':
      return { code: 'INVALID_RANGE', message: ui.errorInvalidRange };
    case 'NO_DATA':
      return { code: 'NO_DATA', message: ui.errorNoData };
    case 'FRESHNESS_BLOCK':
      return { code: 'FRESHNESS_BLOCK', message: ui.errorFreshnessBlock };
    case 'NOT_FOUND':
      return { code: 'NOT_FOUND', message: ui.errorNotFound };
    case 'INTERNAL':
      return { code: 'INTERNAL', message: ui.errorServer };
    case 'TIMEOUT':
      return { code: 'TIMEOUT', message: ui.errorTimeout };
    case 'NETWORK':
      return { code: 'NETWORK', message: ui.errorNetwork };
    case 'UNKNOWN':
      return { code: 'UNKNOWN', message: ui.errorUnknown };
    default:
      if (status === 404) return { code: 'NOT_FOUND', message: ui.errorNotFound };
      if (status === 423) return { code: 'FRESHNESS_BLOCK', message: ui.errorFreshnessBlock };
      if (status === 408) return { code: 'TIMEOUT', message: ui.errorTimeout };
      if (status === 500) return { code: 'UNKNOWN', message: ui.errorUnknown };
      return { code: 'UNKNOWN', message: ui.errorUnknown };
  }
}

async function parseError(response: Response): Promise<AnalyzeError> {
  try {
    const body: unknown = await response.json();
    if (isRecord(body) && isRecord(body.detail) && typeof body.detail.code === 'string') {
      return mapErrorCode(body.detail.code, response.status);
    }
    if (isRecord(body) && typeof body.code === 'string') {
      return mapErrorCode(body.code, response.status);
    }
  } catch {
    // Response tanpa JSON: gunakan status HTTP.
  }
  return mapErrorCode(undefined, response.status);
}

export class ApiError extends Error {
  readonly info: AnalyzeError;

  constructor(info: AnalyzeError) {
    super(info.message);
    this.name = 'ApiError';
    this.info = info;
  }
}

function validateSchema<T>(data: unknown, requiredKeys: string[]): T {
  if (!isRecord(data) || requiredKeys.some((key) => !(key in data))) {
    throw new ApiError({ code: 'UNKNOWN', message: getActiveStrings().errorUnknown });
  }
  return data as T;
}

async function requestJson<T>(path: string, init?: RequestInit, requiredKeys?: string[]): Promise<T> {
  try {
    const response = await fetch(path, {
      ...init,
      headers: {
        Accept: 'application/json',
        ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
        ...init?.headers,
      },
    });
    if (!response.ok) {
      throw new ApiError(await parseError(response));
    }
    let data: unknown;
    try {
      data = await response.json();
    } catch {
      // JSON parse error -> UNKNOWN (PRD 6.2)
      throw new ApiError({ code: 'UNKNOWN', message: getActiveStrings().errorUnknown });
    }
    return requiredKeys ? validateSchema<T>(data, requiredKeys) : (data as T);
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && (error.name === 'TimeoutError' || error.name === 'AbortError')) {
      throw new ApiError({ code: 'TIMEOUT', message: getActiveStrings().errorTimeout });
    }
    throw new ApiError({ code: 'NETWORK', message: getActiveStrings().errorNetwork });
  }
}

export interface AnalyzePayload {
  metric_name: string;
  time_range_start: string;
  time_range_end: string;
  granularity?: 'day' | 'week';
  anomaly_config?: { p95_threshold?: number; stddev_multiplier?: number };
}

export function fetchMetrics(): Promise<MetricOption[]> {
  return requestJson<MetricOption[]>('/api/v1/metrics');
}

export function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/api/v1/health');
}

export function postAnalyze(payload: AnalyzePayload): Promise<AnalyzeResponse> {
  return requestJson<AnalyzeResponse>(
    '/api/v1/analyze',
    {
      method: 'POST',
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(ANALYZE_TIMEOUT_MS),
    },
    ['query_log_id', 'buckets', 'anomalies', 'baseline']
  );
}

export function postAnalyzeCompare(payload: AnalyzePayload): Promise<CompareResponse> {
  return requestJson<CompareResponse>(
    '/api/v1/analyze/compare',
    {
      method: 'POST',
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(ANALYZE_TIMEOUT_MS),
    },
    ['current', 'previous', 'delta']
  );
}

export function fetchAnalyzeById(queryLogId: number): Promise<AnalyzeResponse> {
  return requestJson<AnalyzeResponse>(
    `/api/v1/analyze/${queryLogId}`,
    { signal: AbortSignal.timeout(ANALYZE_TIMEOUT_MS) },
    ['query_log_id', 'buckets', 'anomalies', 'baseline']
  );
}

export function fetchAnnotations(metricName: string, start: string, end: string): Promise<Annotation[]> {
  const params = new URLSearchParams({ metric_name: metricName, start, end });
  return requestJson<Annotation[]>(`/api/v1/annotations?${params.toString()}`);
}

export function postAnnotation(payload: {
  metric_name: string;
  bucket_start: string;
  note: string;
}): Promise<Annotation> {
  return requestJson<Annotation>('/api/v1/annotations', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function deleteAnnotation(id: number): Promise<{ ok: boolean; id: number }> {
  return requestJson<{ ok: boolean; id: number }>(`/api/v1/annotations/${id}`, {
    method: 'DELETE',
  });
}

export type { AnalyzeErrorCode };
