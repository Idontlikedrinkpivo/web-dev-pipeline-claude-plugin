package bootstrap

import (
	"context"
	"log/slog"
	"net/http"
	"slices"
	"strconv"
	"strings"
	"time"
	"uuid"

	"github.com/go-chi/chi/v5"
	"github.com/go-chi/chi/v5/middleware"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/collectors"
	"github.com/prometheus/client_golang/prometheus/promhttp"
)

// metrics is the registry of one service: not the global one, so that a test builds as many services as it needs.
type metrics struct {
	registry *prometheus.Registry
	duration *prometheus.HistogramVec
}

func newMetrics(pool *pgxpool.Pool, version, commit string) metrics {
	m := metrics{prometheus.NewRegistry(), newDuration()}
	build := prometheus.NewGauge(prometheus.GaugeOpts{
		Name: "app_build_info", Help: "The running build", ConstLabels: prometheus.Labels{"version": version, "commit": commit},
	})
	build.Set(1)
	m.duration.WithLabelValues(http.MethodGet, "unmatched", "404") // a metric without a series is not shown at all
	m.registry.MustRegister(m.duration, build, collectors.NewGoCollector(), collectors.NewProcessCollector(collectors.ProcessCollectorOpts{}))
	for state, count := range map[string]func(*pgxpool.Stat) int32{"in_use": (*pgxpool.Stat).AcquiredConns, "idle": (*pgxpool.Stat).IdleConns} {
		m.registry.MustRegister(prometheus.NewGaugeFunc(prometheus.GaugeOpts{
			Name: "db_pool_connections", Help: "Database pool connections by state", ConstLabels: prometheus.Labels{"state": state},
		}, func() float64 { return float64(count(pool.Stat())) }))
	}
	return m
}

func newDuration() *prometheus.HistogramVec {
	return prometheus.NewHistogramVec(prometheus.HistogramOpts{
		Name: "http_request_duration_seconds", Help: "HTTP request duration by route template",
	}, []string{"method", "route", "status_code"})
}

func (m metrics) handler() http.Handler {
	return promhttp.HandlerFor(m.registry, promhttp.HandlerOpts{})
}

// observe gives a request its id, then counts and logs it by the template of its route: the raw path is a new label for
// every object and may hold personal data.
func observe(log *slog.Logger, m metrics) func(http.Handler) http.Handler {
	return func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			id := r.Header.Get("X-Request-Id")
			if !goodRequestID(id) {
				id = uuid.New().String()
			}
			w.Header().Set("X-Request-Id", id)
			r = r.WithContext(context.WithValue(r.Context(), requestIDKey{}, id))
			answer, started := middleware.NewWrapResponseWriter(w, r.ProtoMajor), time.Now()
			defer m.record(log, r, answer, started)
			next.ServeHTTP(answer, r)
		})
	}
}

// goodRequestID lets into the log only what ids are made of: the header is the client's, and may hold anything.
func goodRequestID(id string) bool {
	return id != "" && len(id) <= 128 && !strings.ContainsFunc(id, func(c rune) bool {
		return (c < 'a' || c > 'z') && (c < 'A' || c > 'Z') && (c < '0' || c > '9') && !strings.ContainsRune("-_.:", c)
	})
}

func (m metrics) record(log *slog.Logger, r *http.Request, answer middleware.WrapResponseWriter, started time.Time) {
	route := ""
	if routed := chi.RouteContext(r.Context()); routed != nil {
		route = routed.RoutePattern()
	}
	if slices.Contains([]string{"/health/live", "/health/ready", "/metrics"}, route) {
		return // probes and scrapes would drown the real traffic
	}
	if route == "" {
		route = "unmatched"
	}
	status, took := max(answer.Status(), http.StatusOK), time.Since(started)
	m.duration.WithLabelValues(r.Method, route, strconv.Itoa(status)).Observe(took.Seconds())
	log.InfoContext(r.Context(), "request", "method", r.Method, "route", route, "status", status, "duration_ms", took.Milliseconds())
}
