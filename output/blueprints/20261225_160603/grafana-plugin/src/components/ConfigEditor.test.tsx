import * as React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import "@testing-library/jest-dom";
import { ConfigEditor } from "./ConfigEditor";

describe("ConfigEditor", () => {
  const onConfigChange = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("renders form fields", () => {
    const { container } = render(
      <ConfigEditor onConfigChange={onConfigChange} initialConfig={{}} />
    );
    screen.getByPlaceholderText(/http:\/\/localhost:8000/i);
    screen.getByPlaceholderText(/Enter API key/i);
    const inputs = container.querySelectorAll("input");
    expect(inputs.length).toBeGreaterThanOrEqual(3);
  });

  it("handles URL input change", () => {
    const { container } = render(
      <ConfigEditor onConfigChange={onConfigChange} initialConfig={{}} />
    );
    const urlInput = screen.getByPlaceholderText(/http:\/\/localhost:8000/i);
    fireEvent.change(urlInput, { target: { value: "http://localhost:8000" } });
    expect(urlInput).toHaveValue("http://localhost:8000");
  });

  it("handles API key input change", () => {
    const { container } = render(
      <ConfigEditor onConfigChange={onConfigChange} initialConfig={{}} />
    );
    const apiKeyInput = screen.getByPlaceholderText(/Enter API key/i);
    fireEvent.change(apiKeyInput, { target: { value: "test-key-123" } });
    expect(apiKeyInput).toHaveValue("test-key-123");
  });

  it("handles timeout input change", () => {
    const { container } = render(
      <ConfigEditor onConfigChange={onConfigChange} initialConfig={{}} />
    );
    const inputs = container.querySelectorAll("input");
    const timeoutInput = inputs[2];
    fireEvent.change(timeoutInput, { target: { value: "60" } });
    expect(timeoutInput).toHaveValue(60);
  });

  it("calls onConfigChange when Save & Test clicked", () => {
    const { container } = render(
      <ConfigEditor onConfigChange={onConfigChange} initialConfig={{ url: "http://localhost:8000" }} />
    );
    const button = screen.getByRole("button", { name: /Save & Test/i });
    fireEvent.click(button);
    // Form is submitted via submit button, triggers onConfigChange
    expect(onConfigChange).toHaveBeenCalled();
  });

  it("uses initial config values", () => {
    const { container } = render(
      <ConfigEditor
        onConfigChange={onConfigChange}
        initialConfig={{ url: "http://example.com", apiKey: "initial-key", timeout: 45 }}
      />
    );
    const inputs = container.querySelectorAll("input");
    expect(inputs[0]).toHaveValue("http://example.com");
    expect(inputs[1]).toHaveValue("initial-key");
    expect(inputs[2]).toHaveValue(45);
  });
});
