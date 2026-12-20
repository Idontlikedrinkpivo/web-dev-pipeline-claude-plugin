package bootstrap

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net"
	"net/http"
	"strconv"
	"time"

	"example.com/service/internal/config"
	"example.com/service/internal/shared/pg"
)

// Limits of one request. A client that sends its body byte by byte, or a query that waits for a lock, gives its place
// back in the end; requestLimit is shorter than the shutdown timeout, so a stop waits for every answer.
const (
	readLimit    = 30 * time.Second
	requestLimit = 20 * time.Second
	writeLimit   = 60 * time.Second
)

var errNotReady = errors.New("the service is not ready")

// Run serves until ctx is cancelled, then finishes the requests that have begun and closes the pool.
func Run(ctx context.Context, cfg config.Service, log *slog.Logger) error {
	pool, err := pg.Open(ctx, cfg.URL)
	if err != nil {
		return fmt.Errorf("start: %w", err)
	}
	defer pool.Close()
	handler, err := NewHandler(pool, cfg, log)
	if err != nil {
		return err
	}
	srv := &http.Server{
		Addr: net.JoinHostPort("", strconv.Itoa(int(cfg.Port))), Handler: handler,
		ReadHeaderTimeout: 5 * time.Second, ReadTimeout: readLimit, WriteTimeout: writeLimit, IdleTimeout: 2 * time.Minute,
		ErrorLog: slog.NewLogLogger(log.Handler(), slog.LevelWarn),
	}
	failed := make(chan error, 1)
	go func() { failed <- srv.ListenAndServe() }()
	log.InfoContext(ctx, "listening", "port", cfg.Port, "version", cfg.Version)
	select {
	case err := <-failed:
		return fmt.Errorf("serve: %w", err)
	case <-ctx.Done():
	}
	limit, cancel := context.WithTimeout(context.WithoutCancel(ctx), time.Duration(cfg.ShutdownTimeout))
	defer cancel()
	if err := srv.Shutdown(limit); err != nil {
		return fmt.Errorf("shut down: %w", err)
	}
	return nil
}

// Healthcheck asks the service on this machine whether it is ready: an image without a shell has nothing else to ask with.
func Healthcheck(ctx context.Context, port uint16) error {
	ctx, cancel := context.WithTimeout(ctx, 3*time.Second)
	defer cancel()
	r, err := http.NewRequestWithContext(ctx, http.MethodGet, fmt.Sprintf("http://127.0.0.1:%d/health/ready", port), nil)
	if err != nil {
		return fmt.Errorf("ask the service: %w", err)
	}
	answer, err := (&http.Client{}).Do(r) // the time is bounded by ctx
	if err != nil {
		return fmt.Errorf("ask the service: %w", err)
	}
	defer answer.Body.Close()
	if answer.StatusCode != http.StatusOK {
		return errNotReady
	}
	return nil
}
