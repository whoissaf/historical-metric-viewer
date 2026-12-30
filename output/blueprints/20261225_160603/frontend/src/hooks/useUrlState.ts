import { useCallback, useState } from 'react';
import { inclusiveDays, parseIsoDate } from '../lib/date';
import { GLOSSARY } from '../lib/glossary';
import type { AnomalyConfig, Granularity, InputSelection } from '../lib/types';

export interface SharedOptions {
  granularity: Granularity;
  anomalyConfig?: AnomalyConfig;
  compare: boolean;
}

export interface SharedState {
  selection: InputSelection | null;
  options: SharedOptions;
  queryLogId: number | null;
  shouldAutoRun: boolean;
}

const NO_OPTIONS: SharedOptions = { granularity: 'day', compare: false };

function parseAnomalyConfig(params: URLSearchParams): AnomalyConfig | undefined {
  const p95 = params.get('p95_threshold');
  const stddev = params.get('stddev_multiplier');
  const config: AnomalyConfig = {};
  if (p95 !== null && p95 !== '' && Number.isFinite(Number(p95))) config.p95_threshold = Number(p95);
  if (stddev !== null && stddev !== '' && Number.isFinite(Number(stddev))) config.stddev_multiplier = Number(stddev);
  return Object.keys(config).length > 0 ? config : undefined;
}

export function parseSharedState(search: string): SharedState {
  const params = new URLSearchParams(search);
  const metricName = params.get('metric_name') ?? '';
  const startDate = params.get('time_range_start') ?? '';
  const endDate = params.get('time_range_end') ?? '';
  const rawId = params.get('query_log_id');
  const parsedId = rawId && /^\d+$/.test(rawId) ? Number(rawId) : null;
  const days = inclusiveDays(startDate, endDate);
  const granularity: Granularity = params.get('granularity') === 'week' ? 'week' : 'day';

  if (!parseIsoDate(startDate) || !parseIsoDate(endDate)) {
    return { selection: null, options: NO_OPTIONS, queryLogId: null, shouldAutoRun: false };
  }

  const selection: InputSelection = { metricName, startDate, endDate };
  const rangeValid =
    days !== null &&
    days >= GLOSSARY.ranges.minDays &&
    days <= GLOSSARY.ranges.maxDays;

  return {
    selection,
    options: {
      granularity,
      anomalyConfig: parseAnomalyConfig(params),
      compare: params.get('compare') === '1',
    },
    queryLogId: rangeValid ? parsedId : null,
    shouldAutoRun: Boolean(metricName && rangeValid),
  };
}

export function useUrlState() {
  const [shared, setShared] = useState<SharedState>(() =>
    parseSharedState(typeof window !== 'undefined' ? window.location.search : '')
  );

  const writeSharedState = useCallback(
    (selection: InputSelection, queryLogId?: number, options?: SharedOptions) => {
      const params = new URLSearchParams({
        metric_name: selection.metricName,
        time_range_start: selection.startDate,
        time_range_end: selection.endDate,
      });
      if (queryLogId !== undefined) params.set('query_log_id', String(queryLogId));
      if (options?.granularity === 'week') params.set('granularity', 'week');
      if (options?.anomalyConfig?.p95_threshold !== undefined) {
        params.set('p95_threshold', String(options.anomalyConfig.p95_threshold));
      }
      if (options?.anomalyConfig?.stddev_multiplier !== undefined) {
        params.set('stddev_multiplier', String(options.anomalyConfig.stddev_multiplier));
      }
      if (options?.compare) params.set('compare', '1');
      const nextUrl = `${window.location.pathname}?${params.toString()}`;
      window.history.replaceState(null, '', nextUrl);
      setShared({
        selection,
        options: options ?? NO_OPTIONS,
        queryLogId: queryLogId ?? null,
        shouldAutoRun: true,
      });
    },
    []
  );

  const clearSharedState = useCallback(() => {
    window.history.replaceState(null, '', window.location.pathname);
    setShared({ selection: null, options: NO_OPTIONS, queryLogId: null, shouldAutoRun: false });
  }, []);

  return { shared, writeSharedState, clearSharedState };
}
