import { useCallback, useState } from 'react';
import { inclusiveDays, parseIsoDate } from '../lib/date';
import { GLOSSARY } from '../lib/glossary';
import type { InputSelection } from '../lib/types';

export interface SharedState {
  selection: InputSelection | null;
  queryLogId: number | null;
  shouldAutoRun: boolean;
}

export function parseSharedState(search: string): SharedState {
  const params = new URLSearchParams(search);
  const metricName = params.get('metric_name') ?? '';
  const startDate = params.get('time_range_start') ?? '';
  const endDate = params.get('time_range_end') ?? '';
  const rawId = params.get('query_log_id');
  const parsedId = rawId && /^\d+$/.test(rawId) ? Number(rawId) : null;
  const days = inclusiveDays(startDate, endDate);

  if (!parseIsoDate(startDate) || !parseIsoDate(endDate)) {
    return { selection: null, queryLogId: null, shouldAutoRun: false };
  }

  const selection: InputSelection = { metricName, startDate, endDate };
  const rangeValid =
    days !== null &&
    days >= GLOSSARY.ranges.minDays &&
    days <= GLOSSARY.ranges.maxDays;

  return {
    selection,
    queryLogId: rangeValid ? parsedId : null,
    shouldAutoRun: Boolean(metricName && rangeValid),
  };
}

export function useUrlState() {
  const [shared, setShared] = useState<SharedState>(() =>
    parseSharedState(typeof window !== 'undefined' ? window.location.search : '')
  );

  const writeSharedState = useCallback((selection: InputSelection, queryLogId?: number) => {
    const params = new URLSearchParams({
      metric_name: selection.metricName,
      time_range_start: selection.startDate,
      time_range_end: selection.endDate,
    });
    if (queryLogId !== undefined) params.set('query_log_id', String(queryLogId));
    const nextUrl = `${window.location.pathname}?${params.toString()}`;
    window.history.replaceState(null, '', nextUrl);
    setShared({ selection, queryLogId: queryLogId ?? null, shouldAutoRun: true });
  }, []);

  const clearSharedState = useCallback(() => {
    window.history.replaceState(null, '', window.location.pathname);
    setShared({ selection: null, queryLogId: null, shouldAutoRun: false });
  }, []);

  return { shared, writeSharedState, clearSharedState };
}
