import { renderHook, act } from "@testing-library/react";
import { useTemplateVars } from "./useTemplateVars";

describe("useTemplateVars", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("initializes with default values", () => {
    const { result } = renderHook(() =>
      useTemplateVars({
        from: "",
        to: "",
        metric: "",
        auto: true,
      })
    );
    expect(result.current.from).toBe("");
    expect(result.current.to).toBe("");
    expect(result.current.metric).toBe("");
  });

  it("initializes with provided values", () => {
    const { result } = renderHook(() =>
      useTemplateVars({
        from: "2026-01-01",
        to: "2026-03-31",
        metric: "cpu_usage",
        auto: true,
      })
    );
    expect(result.current.from).toBe("2026-01-01");
    expect(result.current.to).toBe("2026-03-31");
    expect(result.current.metric).toBe("cpu_usage");
  });

  it("setFrom updates from value", () => {
    const { result } = renderHook(() =>
      useTemplateVars({
        from: "",
        to: "",
        metric: "",
        auto: true,
      })
    );
    act(() => {
      result.current.setFrom("2026-02-01");
    });
    expect(result.current.from).toBe("2026-02-01");
  });

  it("setTo updates to value", () => {
    const { result } = renderHook(() =>
      useTemplateVars({
        from: "",
        to: "",
        metric: "",
        auto: true,
      })
    );
    act(() => {
      result.current.setTo("2026-02-28");
    });
    expect(result.current.to).toBe("2026-02-28");
  });

  it("setMetric updates metric value", () => {
    const { result } = renderHook(() =>
      useTemplateVars({
        from: "",
        to: "",
        metric: "",
        auto: true,
      })
    );
    act(() => {
      result.current.setMetric("mem_usage");
    });
    expect(result.current.metric).toBe("mem_usage");
  });

  it("getOptions returns array of metric options", async () => {
    const { result } = renderHook(() =>
      useTemplateVars({
        from: "",
        to: "",
        metric: "",
        auto: true,
      })
    );
    const options = await result.current.getOptions();
    expect(Array.isArray(options)).toBe(true);
    if (options.length > 0) {
      expect(options[0].label).toBeDefined();
      expect(options[0].value).toBeDefined();
    }
  });
});
