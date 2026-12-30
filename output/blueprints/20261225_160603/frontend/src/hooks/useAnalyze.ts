import { useCallback, useRef, useState } from 'react';
import { ApiError, fetchAnalyzeById, postAnalyze } from '../lib/api';
import { UI } from '../lib/glossary';
import type { AnalyzeError, AnalyzeResponse, InputSelection } from '../lib/types';

export type ChecklistKey = 'validation' | 'rollup' | 'baseline';
export type ChecklistStatus = 'pending' | 'active' | 'done' | 'failed';
export type AnalyzePhase = 'idle' | 'loading' | 'success' | 'error';

export type ChecklistState = Record<ChecklistKey, ChecklistStatus>;

const INITIAL_CHECKLIST: ChecklistState = {
  validation: 'pending',
  rollup: 'pending',
  baseline: 'pending',
};

const LOADING_CHECKLIST: ChecklistState = {
  validation: 'done',
  rollup: 'active',
  baseline: 'pending',
};

const DONE_CHECKLIST: ChecklistState = {
  validation: 'done',
  rollup: 'done',
  baseline: 'done',
};

function failureChecklist(code: AnalyzeError['code']): ChecklistState {
  if (code === 'INVALID_METRIC' || code === 'INVALID_RANGE') {
    return { validation: 'failed', rollup: 'pending', baseline: 'pending' };
  }
  return { validation: 'done', rollup: 'failed', baseline: 'pending' };
}

export function useAnalyze() {
  const [phase, setPhase] = useState<AnalyzePhase>('idle');
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [error, setError] = useState<AnalyzeError | null>(null);
  const [checklist, setChecklist] = useState<ChecklistState>(INITIAL_CHECKLIST);
  const [lastSelection, setLastSelection] = useState<InputSelection | null>(null);
  const runId = useRef(0);

  const execute = useCallback(
    async (selection: InputSelection, queryLogId?: number) => {
      const currentRun = ++runId.current;
      setLastSelection(selection);
      setPhase('loading');
      setError(null);
      setResult(null);
      setChecklist(LOADING_CHECKLIST);

      try {
        const payload = {
          metric_name: selection.metricName,
          time_range_start: selection.startDate,
          time_range_end: selection.endDate,
          ...(selection.granularity && selection.granularity !== 'day'
            ? { granularity: selection.granularity }
            : {}),
          ...(selection.anomalyConfig && Object.keys(selection.anomalyConfig).length > 0
            ? { anomaly_config: selection.anomalyConfig }
            : {}),
        };
        let response: AnalyzeResponse;
        if (queryLogId !== undefined) {
          try {
            response = await fetchAnalyzeById(queryLogId);
          } catch {
            response = await postAnalyze(payload);
          }
        } else {
          response = await postAnalyze(payload);
        }

        if (currentRun !== runId.current) return;
        setChecklist(DONE_CHECKLIST);
        setResult(response);
        setPhase('success');
        return response;
      } catch (caught) {
        if (currentRun !== runId.current) return;
        const info =
          caught instanceof ApiError
            ? caught.info
            : { code: 'UNKNOWN' as const, message: UI.errorGeneric };
        setChecklist(failureChecklist(info.code));
        setError(info);
        setPhase('error');
      }
    },
    []
  );

  const retry = useCallback(() => {
    if (lastSelection) void execute(lastSelection);
  }, [execute, lastSelection]);

  const reset = useCallback(() => {
    runId.current += 1;
    setPhase('idle');
    setResult(null);
    setError(null);
    setChecklist(INITIAL_CHECKLIST);
    setLastSelection(null);
  }, []);

  return { phase, result, error, checklist, execute, retry, reset };
}
