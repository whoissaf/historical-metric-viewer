//go:build mage
// +build mage

// Magefile untuk HM Viewer Grafana Plugin.
// Menjalankan build, test, dan dev helper.

package main

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
)

const pluginName = "gpx_hmviewer_datasource"

// Build membangun binary untuk OS/arch saat ini.
func Build() error {
	return buildFor(runtime.GOOS, runtime.GOARCH)
}

// BuildLinux membangun binary linux/amd64 ke dist/.
func BuildLinux() error {
	return buildFor("linux", "amd64")
}

// Test menjalankan Go unit test untuk paket plugin.
func Test() error {
	return run("go", "test", "./pkg/plugin/...", "-v")
}

// Dev menjalankan webpack dalam mode watch/build.
func Dev() error {
	return run("npm", "run", "build")
}

func buildFor(goos, goarch string) error {
	if err := os.MkdirAll("dist", 0o755); err != nil {
		return err
	}
	bin := filepath.Join("dist", fmt.Sprintf("%s_%s_%s", pluginName, goos, goarch))
	return run("go", "build", "-o", bin, "./cmd/plugin")
}

func run(name string, args ...string) error {
	cmd := exec.Command(name, args...)
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	fmt.Printf("> %s %v\n", name, args)
	return cmd.Run()
}
