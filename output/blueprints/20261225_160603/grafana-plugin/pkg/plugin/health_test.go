package plugin

import (
	"encoding/json"
	"testing"
	"time"
)

func TestCheckHealthStatus(t *testing.T) {
	result := CheckHealth()
	if result == nil {
		t.Fatal("expected non-nil result")
	}
	if result.Status != "pass" {
		t.Errorf("expected status pass, got %s", result.Status)
	}
	if result.Message != "Data source is working" {
		t.Errorf("expected 'Data source is working', got %s", result.Message)
	}
}

func TestCheckHealthRollupOK(t *testing.T) {
	result := CheckHealth()
	if result == nil {
		t.Fatal("expected non-nil result")
	}
	if !result.RollupOK {
		t.Errorf("expected rollup_ok true, got false")
	}
}

func TestCheckHealthFreshnessDays(t *testing.T) {
	result := CheckHealth()
	if result == nil {
		t.Fatal("expected non-nil result")
	}
	if result.FreshnessDays != 2 {
		t.Errorf("expected freshness_days 2, got %d", result.FreshnessDays)
	}
}

func TestVerifyRollupOK(t *testing.T) {
	if !VerifyRollupOK() {
		t.Error("expected VerifyRollupOK to return true")
	}
}

func TestHealthStatusJSON(t *testing.T) {
	status := HealthStatus{
		Status:        "pass",
		RollupOK:      true,
		FreshnessDays: 2,
		Timestamp:     time.Time{},
	}
	data, err := json.Marshal(status)
	if err != nil {
		t.Fatalf("marshal error: %v", err)
	}
	var result map[string]interface{}
	if err := json.Unmarshal(data, &result); err != nil {
		t.Fatalf("unmarshal error: %v", err)
	}
	if result["status"] != "pass" {
		t.Errorf("expected status pass, got %v", result["status"])
	}
	if result["rollup_ok"] != true {
		t.Errorf("expected rollup_ok true, got %v", result["rollup_ok"])
	}
}

func TestHealthStatusFields(t *testing.T) {
	status := HealthStatus{
		Status:        "fail",
		RollupOK:      false,
		FreshnessDays: -1,
		Timestamp:     time.Time{},
	}
	if status.Status != "fail" {
		t.Errorf("expected status fail, got %s", status.Status)
	}
	if status.RollupOK != false {
		t.Errorf("expected rollup_ok false, got %v", status.RollupOK)
	}
	if status.FreshnessDays != -1 {
		t.Errorf("expected freshness_days -1, got %d", status.FreshnessDays)
	}
}
