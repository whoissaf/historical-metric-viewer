import { useQuery } from "./useQuery";

export interface CompareResult {
  current: Array<{ bucket_start: string; avg_value: number }>;
  previous: Array<{ bucket_start: string; avg_value: number }>;
  delta: Array<{ bucket_start: string; avg_value: number; is_positive: boolean }>;
}

export interface UseCompareReturn {
  compare: CompareResult | null;
  loading: boolean;
  error: Error | null;
  refresh: () => Promise<void>;
}

/**
 * Hook untuk perbandingan period (current vs previous).
 * Menggunakan endpoint /api/v1/analyze/compare.
 */
export function useCompare(options: {
  metricName: string;
  from: string;
  to: string;
  granularity?: string;
  apiKey?: string;
  url?: string;
}): UseCompareReturn {
  const { data, isLoading, isError, refetch } = useQuery({
    resource: "/api/v1/analyze/compare",
    type: "post",
    parameters: {
      metricName: options.metricName,
      timeRangeStart: options.from,
      timeRangeEnd: options.to,
      granularity: options.granularity || "day",
    },
  });

  let compare: CompareResult | null = null;
  let error: Error | null = null;
  let loading = isLoading;

  if (isError) {
    error = new Error("Failed to fetch comparison data");
    loading = true;
  } else if (data) {
    // Map compare response ke struktur CompareResult
    const frames = data.getFrames();
    if (frames && frames.length >= 2) {
      const currentFrame = frames[0]; // Frame current
      const previousFrame = frames[1]; // Frame previous
      
      const currentData: Array<{ bucket_start: string; avg_value: number }> = [];
      const previousData: Array<{ bucket_start: string; avg_value: number }> = [];
      
      // Extract current frame data
      if (currentFrame && currentFrame.table) {
        const table = currentFrame.table;
        for (let i = 0; i < table.rows.length; i++) {
          const row = table.rows[i];
          currentData.push({
            bucket_start: row[0] as string,
            avg_value: typeof row[1] === 'number' ? row[1] : 0,
          });
        }
      }
      
      // Extract previous frame data
      if (previousFrame && previousFrame.table) {
        const table = previousFrame.table;
        for (let i = 0; i < table.rows.length; i++) {
          const row = table.rows[i];
          previousData.push({
            bucket_start: row[0] as string,
            avg_value: typeof row[1] === 'number' ? row[1] : 0,
          });
        }
      }
      
      // Calculate delta
      const delta: Array<{ bucket_start: string; avg_value: number; is_positive: boolean }> = [];
      for (let i = 0; i < Math.min(currentData.length, previousData.length); i++) {
        const curr = currentData[i];
        const prev = previousData[i];
        const avgDiff = curr.avg_value - prev.avg_value;
        delta.push({
          bucket_start: curr.bucket_start,
          avg_value: curr.avg_value,
          is_positive: avgDiff >= 0,
        });
      }
      
      compare = { current: currentData, previous: previousData, delta };
    }
  }

  return {
    compare,
    loading,
    error,
    refresh: refetch,
  };
}