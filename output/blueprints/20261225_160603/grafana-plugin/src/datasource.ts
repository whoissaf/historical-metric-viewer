// HM Viewer DataSource implementation for Grafana.
// Mengirim query ke backend HM Viewer (read-only) dan memetakan hasil ke DataFrame.

import {
  DataQuery,
  DataQueryRequest,
  DataQueryResponse,
  DataSourceApi,
  DataSourceInstanceSettings,
  DataSourceJsonData,
  LoadingState,
  MetricFindValue,
  TestDataSourceResponse,
} from '@grafana/data';

export interface HMVSettings extends DataSourceJsonData {
  url?: string;
  timeout?: number;
}

export interface HMVSecureSettings {
  apiKey?: string;
}

export interface HMVQuery extends DataQuery {
  metricName?: string;
  timeRangeStart?: string;
  timeRangeEnd?: string;
  granularity?: 'day' | 'week';
}

/** Petakan response POST /api/v1/analyze ke Grafana DataFrame */
export function mapBackendResponseToDataFrames(resp: any, refId = 'A'): any[] {
  const frames: any[] = [];

  if (Array.isArray(resp?.buckets) && resp.buckets.length > 0) {
    frames.push({
      refId,
      fields: [
        { name: 'time', type: 'time', values: resp.buckets.map((b: any) => b.bucket_start) },
        { name: 'value', type: 'number', values: resp.buckets.map((b: any) => b.avg_value) },
      ],
    });
  }

  if (Array.isArray(resp?.anomalies) && resp.anomalies.length > 0) {
    frames.push({
      refId: `${refId}-anomalies`,
      fields: [
        { name: 'time', type: 'time', values: resp.anomalies.map((a: any) => a.bucket_start) },
        { name: 'is_anomaly', type: 'number', values: resp.anomalies.map((a: any) => a.is_anomaly) },
        { name: 'rule', type: 'string', values: resp.anomalies.map((a: any) => a.rule) },
      ],
    });
  }

  return frames;
}

export class HMVDataSource extends DataSourceApi<HMVQuery, HMVSettings> {
  readonly url: string;
  readonly timeout: number;
  readonly apiKey: string;

  constructor(
    instanceSettings: DataSourceInstanceSettings<HMVSettings>,
    secureJsonData: HMVSecureSettings = {}
  ) {
    super(instanceSettings);
    // Gunakan proxy URL Grafana bila tersedia (same-origin, hindari CORS),
    // fallback ke jsonData.url untuk pemakaian langsung / pengujian lokal.
    this.url = (instanceSettings.url || instanceSettings.jsonData?.url || 'http://localhost:8000').replace(/\/$/, '');
    this.timeout = instanceSettings.jsonData?.timeout || 30;
    this.apiKey = secureJsonData.apiKey || '';
  }

  private headers(): Record<string, string> {
    return {
      'Content-Type': 'application/json',
      ...(this.apiKey ? { Authorization: `Bearer ${this.apiKey}` } : {}),
    };
  }

  async query(request: DataQueryRequest<HMVQuery>): Promise<DataQueryResponse> {
    const data: any[] = [];
    const errors: string[] = [];

    for (const target of request.targets) {
      if (target.hide) {
        continue;
      }
      const payload = {
        metric_name: target.metricName || '',
        time_range_start:
          target.timeRangeStart || request.range.from.toISOString().slice(0, 10),
        time_range_end: target.timeRangeEnd || request.range.to.toISOString().slice(0, 10),
        granularity: target.granularity || 'day',
      };

      try {
        const res = await fetch(`${this.url}/api/v1/analyze`, {
          method: 'POST',
          headers: this.headers(),
          body: JSON.stringify(payload),
        });
        const body = await res.json();
        if (!res.ok) {
          throw new Error(body?.message || `HM Viewer error: ${res.status}`);
        }
        data.push(...mapBackendResponseToDataFrames(body, target.refId));
      } catch (err: any) {
        errors.push(err?.message || String(err));
      }
    }

    return {
      data,
      state: LoadingState.Done,
      ...(errors.length > 0 ? { error: { message: errors.join('; ') } } : {}),
    };
  }

  async testDatasource(): Promise<TestDataSourceResponse> {
    try {
      const res = await fetch(`${this.url}/api/v1/health`, {
        method: 'GET',
        headers: this.headers(),
      });
      const body = await res.json();
      if (!res.ok) {
        return { status: 'error', message: body?.message || `Health check failed: ${res.status}` };
      }
      if (body.rollup_ok === false) {
        return { status: 'error', message: 'rollup_ok is false' };
      }
      return {
        status: 'success',
        message: `Data source is working (version ${body.version || '1.0.0'}, freshness ${body.freshness_days}d)`,
      };
    } catch (err: any) {
      return { status: 'error', message: err?.message || String(err) };
    }
  }

  async metricFindQuery(): Promise<MetricFindValue[]> {
    const res = await fetch(`${this.url}/api/v1/metrics`, {
      method: 'GET',
      headers: this.headers(),
    });
    if (!res.ok) {
      return [];
    }
    const body = await res.json();
    const metrics = Array.isArray(body) ? body : body?.metrics || [];
    return metrics.map((m: any) => ({
      text: m.metric_name || m.name,
      value: m.metric_name || m.name,
    }));
  }
}
