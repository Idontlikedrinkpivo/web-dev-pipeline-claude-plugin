package config_test

import (
	"strings"
	"testing"
	"time"

	"example.com/service/internal/config"
)

func clear(t *testing.T) {
	t.Helper()
	vars, err := config.Variables() // fails when a field has no description or a description no field
	if err != nil {
		t.Fatal(err)
	}
	for _, v := range vars {
		t.Setenv(v.Name, "")
	}
}

func TestDefaultsOfAnEmptyEnvironment(t *testing.T) {
	clear(t)
	t.Setenv("APP_ENV", "test")
	t.Setenv("DATABASE_URL", "postgres://u@h/db")
	cfg, err := config.Load[config.Service]()
	if err != nil || cfg.Port != 8080 || time.Duration(cfg.ShutdownTimeout) != 25*time.Second || cfg.LogLevel != 0 || cfg.TrustedProxies != nil {
		t.Fatalf("%+v %v", cfg, err)
	}
}

func TestErrorNamesTheVariablesAndNotTheirValues(t *testing.T) {
	clear(t)
	t.Setenv("APP_ENV", "hunter2")
	t.Setenv("SHUTDOWN_TIMEOUT_SEC", "30s")
	_, err := config.Load[config.Service]()
	if err == nil {
		t.Fatal("started")
	}
	for _, name := range []string{"APP_ENV", "SHUTDOWN_TIMEOUT_SEC", "DATABASE_URL"} {
		if !strings.Contains(err.Error(), name) {
			t.Errorf("no %s in %v", name, err)
		}
	}
	if strings.Contains(err.Error(), "hunter2") {
		t.Error(err)
	}
}
