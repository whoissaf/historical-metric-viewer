import { useQuery } from "./useQuery";

export interface AnomalyAnnotation {
  id: string;
  name: string;
  type: "line" | "point";
  color: string;
  label: string;
  value: number;
  raw: any;
}

export interface UseAnnotationsReturn {
  annotations: AnomalyAnnotation[];
  loading: boolean;
  error: Error | null;
  refresh: () => Promise<void>;
}

/**
 * Hook untuk mengambil anomaly annotations dari Grafana.
 * Mapping dari anomaly results di /api/v1/analyze response.
 */
export function useAnnotations(options: {
  metricName: string;
  from: string;
  to: string;
  granularity?: string;
  apiKey?: string;
  url?: string;
}): UseAnnotationsReturn {
  const { data, isLoading, isError, refetch } = useQuery({
    resource: "/api/v1/analyze",
    type: "post",
    parameters: {
      metricName: options.metricName,
      timeRangeStart: options.from,
      timeRangeEnd: options.to,
      granularity: options.granularity || "day",
    },
  });

  const annotations: AnomalyAnnotation[] = [];
  let error: Error | null = null;

  if (isError) {
    error = new Error("Failed to fetch annotations");
  } else if (data) {
    // Map anomalies ke annotation format Grafana
    const frames = data.getFrames();
    if (frames && frames.length > 0) {
      // Extract anomaly data dari frame
      const anomalyFrame = frames.find(f => f.refId === "anomalies");
      if (anomalyFrame && anomalyFrame.table) {
        const table = anomalyFrame.table;
        // Iterate rows dan buat annotations
        for (let i = 0; i < table.rows.length; i++) {
          const row = table.rows[i];
          const bucketStart = row[0] as string;
          const isAnomaly = row[1] as number;
          
          if (isAnomaly === 1) {
            annotations.push({
              id: `anomaly_${i}`,
              name: `Anomaly @ ${bucketStart}`,
              type: "point",
              color: "red",
              label: `Anomaly - ${bucketStart}`,
              value: isAnomaly,
              raw: {
                bucketStart,
                metric: options.metricName,
              },
            });
          }
        }
      }
    }
  }

  return {
    annotations,
    loading: isLoading,
    error,
    refresh: refetch,
  };
}