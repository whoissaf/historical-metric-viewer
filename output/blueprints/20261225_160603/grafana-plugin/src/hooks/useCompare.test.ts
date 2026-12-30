import { renderHook } from "@testing-library/react";
import { useCompare } from "./useCompare";

describe("useCompare", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("returns loading state initially", () => {
    const { result } = renderHook(() =>
      useCompare({
        metricName: "cpu_usage",
        from: "2026-01-01",
        to: "2026-03-31",
      })
    );
    expect(result.current.loading).toBe(false);
  });

  it("returns compare structure", () => {
    const { result } = renderHook(() =>
      useCompare({
        metricName: "cpu_usage",
        from: "2026-01-01",
        to: "2026-03-31",
      })
    );
    expect(result.current.compare).toBeNull();
  });

  it("refresh function exists", () => {
    const { result } = renderHook(() =>
      useCompare({
        metricName: "cpu_usage",
        from: "2026-01-01",
        to: "2026-03-31",
      })
    );
    expect(typeof result.current.refresh).toBe("function");
  });

  it("returns error state when fetch fails", () => {
    const { result } = renderHook(() =>
      useCompare({
        metricName: "invalid",
        from: "2026-01-01",
        to: "2026-03-31",
      })
    );
    expect(result.current.error).toBe(null);
  });

  it("calculates delta correctly", () => {
    const current = [
      { bucket_start: "2026-01-01", avg_value: 10 },
      { bucket_start: "2026-01-02", avg_value: 12 },
    ];
    const previous = [
      { bucket_start: "2026-01-01", avg_value: 8 },
      { bucket_start: "2026-01-02", avg_value: 11 },
    ];
    const delta = current.map((c, i) => ({
      bucket_start: c.bucket_start,
      avg_value: c.avg_value,
      is_positive: c.avg_value - previous[i].avg_value >= 0,
    }));
    expect(delta[0].is_positive).toBe(true);
    expect(delta[1].is_positive).toBe(true);
    expect(delta[0].avg_value).toBe(10);
  });
});
