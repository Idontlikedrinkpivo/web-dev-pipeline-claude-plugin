package bootstrap_test

import (
	"bytes"
	"encoding/json"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"slices"
	"strings"
	"testing"

	"example.com/service/internal/bootstrap"
	"example.com/service/internal/config"
	"example.com/service/internal/shared/pg"
	"example.com/service/internal/testdb"
	"github.com/jackc/pgx/v5/pgxpool"
)

// client sends requests to the whole service, without a network, and holds every answer to the contract.
type client struct {
	t     *testing.T
	h     http.Handler
	logs  *bytes.Buffer
	check func(*http.Request, *httptest.ResponseRecorder) error
}

func newClient(t *testing.T, pool *pgxpool.Pool) client {
	t.Helper()
	var logs bytes.Buffer
	h, err := bootstrap.NewHandler(pool, config.Service{AppEnv: config.Test, Version: "1.2.3", Commit: "abc"}, bootstrap.NewLogger(&logs, slog.LevelInfo))
	if err != nil {
		t.Fatal(err)
	}
	check, err := bootstrap.ContractAnswers()
	if err != nil {
		t.Fatal(err)
	}
	return client{t, h, &logs, check}
}

func (c client) send(method, path, body string) *httptest.ResponseRecorder {
	c.t.Helper()
	r := httptest.NewRequestWithContext(c.t.Context(), method, path, strings.NewReader(body))
	r.Header.Set("X-Request-Id", "from-the-proxy")
	if body != "" {
		r.Header.Set("Content-Type", "application/json")
	}
	w := httptest.NewRecorder()
	c.h.ServeHTTP(w, r)
	if err := c.check(r, w); err != nil {
		c.t.Errorf("%s %s: %d %s differs from the contract: %v", method, path, w.Code, w.Body, err)
	}
	return w
}

func (c client) want(method, path, body string, status int, answer string) {
	c.t.Helper()
	if w := c.send(method, path, body); w.Code != status || strings.TrimSpace(w.Body.String()) != answer {
		c.t.Errorf("%s %s: want %d %s, got %d %s", method, path, status, answer, w.Code, w.Body)
	}
}

func TestServiceIsReadyWhileTheDatabaseAnswers(t *testing.T) {
	c := newClient(t, testdb.New(t))
	c.want("GET", "/health/live", "", http.StatusOK, `{"status":"ok"}`)
	c.want("GET", "/health/ready", "", http.StatusOK, `{"status":"ready"}`)
}

func TestServiceLivesWithoutTheDatabaseAndIsNotReady(t *testing.T) {
	pool, err := pg.Open(t.Context(), "postgres://nobody@127.0.0.1:1/none?options=-csearch_path%3Ds")
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	c := newClient(t, pool)
	c.want("GET", "/health/live", "", http.StatusOK, `{"status":"ok"}`)
	c.want("GET", "/health/ready", "", http.StatusServiceUnavailable, `{"status":"not ready","checks":{"db":"down"}}`)
}

func TestAWrongMethodIsAProblemThatNamesTheAllowedOnes(t *testing.T) {
	c := newClient(t, testdb.New(t))
	for _, path := range []string{"/health/live", "/metrics"} {
		w := c.send("POST", path, "")
		if w.Code != http.StatusMethodNotAllowed || w.Header().Get("Content-Type") != "application/problem+json" ||
			!strings.Contains(w.Body.String(), `"status":405`) || !slices.Equal(w.Header().Values("Allow"), []string{"GET"}) {
			t.Errorf("%s: %d %v %s", path, w.Code, w.Header(), w.Body)
		}
	}
}

func TestRequestIDOfTheClientIsTakenOnlyWhenItLooksLikeOne(t *testing.T) {
	c := newClient(t, testdb.New(t))
	for id, taken := range map[string]bool{"0198c0de-0000:a_b.c": true, "a b": false, "<script>": false, strings.Repeat("a", 129): false} {
		r := httptest.NewRequestWithContext(t.Context(), "GET", "/health/live", nil)
		r.Header.Set("X-Request-Id", id)
		w := httptest.NewRecorder()
		c.h.ServeHTTP(w, r)
		if got := w.Header().Get("X-Request-Id"); got == "" || (got == id) != taken {
			t.Errorf("%q: answered %q", id, got)
		}
	}
}

func TestRequestLeavesOneLogLineAndOneMeasurement(t *testing.T) {
	c := newClient(t, testdb.New(t))
	w := c.send("GET", "/people/ann@example.org", "")
	if w.Code != http.StatusNotFound || w.Header().Get("X-Request-Id") != "from-the-proxy" || w.Header().Get("Content-Type") != "application/problem+json" {
		t.Errorf("got %d %v %s", w.Code, w.Header(), w.Body)
	}
	c.send("GET", "/health/live", "")
	var line map[string]any
	if err := json.Unmarshal(c.logs.Bytes(), &line); err != nil { // a second line would not parse
		t.Fatalf("%v in %s", err, c.logs)
	}
	if line["request_id"] != "from-the-proxy" || line["level"] != "info" || line["logger"] != "app" || line["route"] != "unmatched" || line["status"] != 404.0 {
		t.Error(line)
	}
	if at, _ := line["time"].(string); len(at) != len("2006-01-02T15:04:05.000000Z") || !strings.HasSuffix(at, "Z") {
		t.Errorf("time %q: want UTC with six digits of a second", at)
	}
	text := c.send("GET", "/metrics", "").Body.String()
	for _, want := range []string{
		`http_request_duration_seconds_count{method="GET",route="unmatched",status_code="404"} 1`,
		`app_build_info{commit="abc",version="1.2.3"} 1`, `db_pool_connections{state="idle"}`, "go_goroutines",
	} {
		if !strings.Contains(text, want) {
			t.Errorf("no %s in /metrics", want)
		}
	}
}
