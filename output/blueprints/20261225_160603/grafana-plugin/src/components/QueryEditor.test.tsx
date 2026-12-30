import * as React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import "@testing-library/jest-dom";
import { QueryEditor } from "./QueryEditor";

describe("QueryEditor", () => {
  const onQueryChange = jest.fn();
  const availableMetrics = ["cpu_usage", "mem_usage", "disk_io"];

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("renders without crashing", () => {
    render(
      <QueryEditor
        onQueryChange={onQueryChange}
        initialQuery={{}}
        availableMetrics={availableMetrics}
      />
    );
    screen.getByRole("button", { name: /Run Query/i });
  });

  it("disables Run Query when no metric selected", () => {
    render(
      <QueryEditor
        onQueryChange={onQueryChange}
        initialQuery={{}}
        availableMetrics={availableMetrics}
      />
    );
    const button = screen.getByRole("button", { name: /Run Query/i });
    expect(button).toBeDisabled();
  });

  it("enables Run Query when metric is selected", () => {
    render(
      <QueryEditor
        onQueryChange={onQueryChange}
        initialQuery={{ metric: "cpu_usage", from: "2026-01-01", to: "2026-03-31" }}
        availableMetrics={availableMetrics}
      />
    );
    const button = screen.getByRole("button", { name: /Run Query/i });
    expect(button).not.toBeDisabled();
  });

  it("calls onQueryChange when Run Query clicked with all valid fields", () => {
    render(
      <QueryEditor
        onQueryChange={onQueryChange}
        initialQuery={{ metric: "cpu_usage", from: "2026-01-01", to: "2026-03-31", granularity: "day" }}
        availableMetrics={availableMetrics}
      />
    );
    const button = screen.getByRole("button", { name: /Run Query/i });
    fireEvent.click(button);
    expect(onQueryChange).toHaveBeenCalled();
  });
});
