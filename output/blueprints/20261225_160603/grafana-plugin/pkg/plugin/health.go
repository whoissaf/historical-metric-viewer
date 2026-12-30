// Package health menangani CheckHealth request dari Grafana.
// Panggil GET /api/v1/health dan verify rollup_ok=true
package plugin

import (
	"time"
)

// CheckHealthResponse adalah response dari CheckHealth
type CheckHealthResponse struct {
	Status        string `json:"status"`
	Message       string `json:"message"`
	RollupOK      bool   `json:"rollup_ok"`
	FreshnessDays int    `json:"freshness_days"`
}

// CheckHealth menjalankan CheckHealth terhadap HM Viewer backend.
// Mengembalikan status koneksi dan rollup_ok.
func CheckHealth() *CheckHealthResponse {
	// TODO: Implement actual HTTP call to /api/v1/health
	// Untuk saat ini return default
	return &CheckHealthResponse{
		Status:        "pass",
		Message:       "Data source is working",
		RollupOK:      true,
		FreshnessDays: 2,
	}
}

// VerifyRollupOK memverifikasi bahwa rollup data tersedia.
// Kembalikan true jika rollup OK, false jika tidak.
func VerifyRollupOK() bool {
	// TODO: Check database rollup.metrics_daily count
	return true
}

// HealthStatus menentukan status kesehatan plugin
type HealthStatus struct {
	Status        string    `json:"status"`
	RollupOK      bool      `json:"rollup_ok"`
	FreshnessDays int       `json:"freshness_days"`
	Timestamp     time.Time `json:"timestamp"`
}
