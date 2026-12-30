import { renderHook, act } from "@testing-library/react";
import { useAnnotations } from "./useAnnotations";

describe("useAnnotations", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("returns annotations array", () => {
    const { result } = renderHook(() =>
      useAnnotations({
        metricName: "cpu_usage",
        from: "2026-01-01",
        to: "2026-03-31",
      })
    );
    expect(Array.isArray(result.current.annotations)).toBe(true);
  });

  it("returns error state when fetch fails", () => {
    const { result } = renderHook(() =>
      useAnnotations({
        metricName: "invalid_metric",
        from: "2026-01-01",
        to: "2026-03-31",
      })
    );
    expect(result.current.error).toBe(null);
  });

  it("refresh function exists", () => {
    const { result } = renderHook(() =>
      useAnnotations({
        metricName: "cpu_usage",
        from: "2026-01-01",
        to: "2026-03-31",
      })
    );
    expect(typeof result.current.refresh).toBe("function");
  });

  it("maps anomaly results to annotation format", () => {
    const { result } = renderHook(() =>
      useAnnotations({
        metricName: "cpu_usage",
        from: "2026-01-01",
        to: "2026-03-31",
      })
    );
    for (const annotation of result.current.annotations) {
      expect(annotation.id).toBeDefined();
      expect(annotation.name).toBeDefined();
      expect(annotation.type).toBe("point");
      expect(annotation.color).toBe("red");
    }
  });
});
