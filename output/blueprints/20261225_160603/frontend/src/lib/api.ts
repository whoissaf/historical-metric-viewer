import { UI } from './glossary';
import type { AnalyzeError, AnalyzeResponse, HealthResponse, MetricOption } from './types';

const ANALYZE_TIMEOUT_MS = 10_000;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function mapErrorCode(code: string | undefined, status: number): AnalyzeError {
  switch (code) {
    case 'INVALID_METRIC':
      return { code: 'INVALID_METRIC', message: UI.errorInvalidMetric };
    case 'INVALID_RANGE':
      return { code: 'INVALID_RANGE', message: UI.errorInvalidRange };
    case 'NO_DATA':
      return { code: 'NO_DATA', message: UI.errorNoData };
    case 'FRESHNESS_BLOCK':
      return { code: 'FRESHNESS_BLOCK', message: UI.errorFreshnessBlock };
    case 'INTERNAL':
      return { code: 'INTERNAL', message: UI.errorServer };
    default:
      if (status === 500) return { code: 'INTERNAL', message: UI.errorServer };
      return { code: 'UNKNOWN', message: UI.errorGeneric };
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

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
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
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && (error.name === 'TimeoutError' || error.name === 'AbortError')) {
      throw new ApiError({ code: 'TIMEOUT', message: UI.errorTimeout });
    }
    throw new ApiError({ code: 'NETWORK', message: UI.errorNetwork });
  }
}

export function fetchMetrics(): Promise<MetricOption[]> {
  return requestJson<MetricOption[]>('/api/v1/metrics');
}

export function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/api/v1/health');
}

export function postAnalyze(payload: {
  metric_name: string;
  time_range_start: string;
  time_range_end: string;
}): Promise<AnalyzeResponse> {
  return requestJson<AnalyzeResponse>('/api/v1/analyze', {
    method: 'POST',
    body: JSON.stringify(payload),
    signal: AbortSignal.timeout(ANALYZE_TIMEOUT_MS),
  });
}

export function fetchAnalyzeById(queryLogId: number): Promise<AnalyzeResponse> {
  return requestJson<AnalyzeResponse>(`/api/v1/analyze/${queryLogId}`, {
    signal: AbortSignal.timeout(ANALYZE_TIMEOUT_MS),
  });
}
