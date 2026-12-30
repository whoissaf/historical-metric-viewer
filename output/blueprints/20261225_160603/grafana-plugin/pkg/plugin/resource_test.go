package plugin

import (
	"testing"
)

func TestCallResourceMetrics(t *testing.T) {
	result := CallResource()
	if result == nil {
		t.Fatal("expected non-nil result")
	}
	if len(result.Resources) == 0 {
		t.Error("expected at least one resource item")
	}
	if len(result.Resources) != 3 {
		t.Errorf("expected 3 resources, got %d", len(result.Resources))
	}
	if result.Resources[0].Value != "cpu_usage" {
		t.Errorf("expected first resource cpu_usage, got %s", result.Resources[0].Value)
	}
	if result.Resources[0].Text != "CPU Usage (%)" {
		t.Errorf("expected CPU Usage (%%), got %s", result.Resources[0].Text)
	}
}

func TestCallResourceItems(t *testing.T) {
	result := CallResource()
	if result == nil {
		t.Fatal("expected non-nil result")
	}

	expected := []struct {
		value string
		text  string
	}{
		{"cpu_usage", "CPU Usage (%)"},
		{"mem_usage", "Memory Usage (%)"},
		{"disk_io", "Disk I/O"},
	}

	for i, exp := range expected {
		if i >= len(result.Resources) {
			t.Errorf("expected resource at index %d", i)
			break
		}
		if result.Resources[i].Value != exp.value {
			t.Errorf("expected value %s at index %d, got %s", exp.value, i, result.Resources[i].Value)
		}
		if result.Resources[i].Text != exp.text {
			t.Errorf("expected text %s at index %d, got %s", exp.text, i, result.Resources[i].Text)
		}
	}
}

func TestResourceConfig(t *testing.T) {
	config := ResourceConfig{
		MetricName:     "cpu_usage",
		TimeRangeStart: "2026-01-01",
		TimeRangeEnd:   "2026-03-31",
		Granularity:    "day",
	}
	if config.MetricName != "cpu_usage" {
		t.Errorf("expected cpu_usage, got %s", config.MetricName)
	}
	if config.Granularity != "day" {
		t.Errorf("expected day, got %s", config.Granularity)
	}
}
