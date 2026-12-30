import { useCallback, useState } from 'react';
import { ApiError, postAnalyzeCompare } from '../lib/api';
import { getActiveStrings } from '../lib/locale';
import type { CompareResponse, InputSelection } from '../lib/types';

export function useCompare() {
  const [result, setResult] = useState<CompareResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const execute = useCallback(async (selection: InputSelection): Promise<CompareResponse | null> => {
    setLoading(true);
    setError(null);
    try {
      const response = await postAnalyzeCompare({
        metric_name: selection.metricName,
        time_range_start: selection.startDate,
        time_range_end: selection.endDate,
        ...(selection.granularity && selection.granularity !== 'day'
          ? { granularity: selection.granularity }
          : {}),
        ...(selection.anomalyConfig && Object.keys(selection.anomalyConfig).length > 0
          ? { anomaly_config: selection.anomalyConfig }
          : {}),
      });
      setResult(response);
      return response;
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.info.message
          : getActiveStrings().errorGeneric
      );
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  const reset = useCallback(() => {
    setResult(null);
    setError(null);
    setLoading(false);
  }, []);

  return { result, loading, error, execute, reset };
}
