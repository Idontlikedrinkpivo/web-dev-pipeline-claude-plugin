package bootstrap_test

import (
	"context"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/http/httptest"
	"net/netip"
	"testing"
	"time"

	"example.com/service/internal/bootstrap"
	"example.com/service/internal/config"
	"example.com/service/internal/testdb"
)

// freePort asks the system for a port; it is free again when the test starts the service on it.
func freePort(t *testing.T) uint16 {
	t.Helper()
	l, err := (&net.ListenConfig{}).Listen(t.Context(), "tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	port := netip.MustParseAddrPort(l.Addr().String()).Port()
	if err := l.Close(); err != nil {
		t.Fatal(err)
	}
	return port
}

func TestServiceStartsAnswersTheHealthcheckAndStopsOnASignal(t *testing.T) {
	cfg := config.Service{
		URL: testdb.Address(t), AppEnv: config.Test, Port: freePort(t), ShutdownTimeout: config.Seconds(5 * time.Second),
		TrustedProxies: []netip.Prefix{netip.MustParsePrefix("10.0.0.0/8")},
	}
	if err := bootstrap.Healthcheck(t.Context(), cfg.Port); err == nil {
		t.Fatal("ready before the start")
	}
	ctx, signal := context.WithCancel(t.Context())
	stopped := make(chan error, 1)
	go func() { stopped <- bootstrap.Run(ctx, cfg, bootstrap.NewLogger(io.Discard, slog.LevelInfo)) }()
	deadline := time.After(10 * time.Second)
	for bootstrap.Healthcheck(t.Context(), cfg.Port) != nil {
		select {
		case err := <-stopped:
			t.Fatalf("stopped by itself: %v", err)
		case <-deadline:
			t.Fatal("not ready in 10 s")
		case <-time.After(20 * time.Millisecond):
		}
	}
	signal()
	if err := <-stopped; err != nil {
		t.Errorf("a signal is not an error: %v", err)
	}
}

func TestHealthcheckFailsWhileTheServiceIsNotReady(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(http.StatusServiceUnavailable) }))
	defer srv.Close()
	if err := bootstrap.Healthcheck(t.Context(), netip.MustParseAddrPort(srv.Listener.Addr().String()).Port()); err == nil {
		t.Error("503 is taken for ready")
	}
}
