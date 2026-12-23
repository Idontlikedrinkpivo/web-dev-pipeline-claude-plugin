package bootstrap

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"mime/multipart"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"example.com/service/internal/api"
	"example.com/service/internal/config"
	"example.com/service/internal/shared/pg"
	"github.com/getkin/kin-openapi/openapi3"
	"github.com/getkin/kin-openapi/openapi3filter"
	"github.com/go-chi/chi/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

// A request body is closed (additionalProperties: false), in nested objects too: Go reads the key NAME as name.
const thingsContract = `
openapi: 3.0.3
info: {title: things, version: "1"}
paths:
  /things:
    post:
      parameters:
        - {name: limit, in: query, schema: {type: integer, maximum: 50}}
        - {name: sort, in: query, schema: {type: string, enum: [name, -name]}}
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              additionalProperties: false
              required: [name, size]
              properties:
                name: {type: string, minLength: 1}
                size: {type: integer}
                owner: {type: object, additionalProperties: false, properties: {name: {type: string}}}
      responses: {"201": {description: made}}
  /scans/{thing_id}:
    put:
      operationId: UploadScan # the generated code carries the contract's «uploadScan» so
      parameters: [{name: thing_id, in: path, required: true, schema: {type: string}}]
      requestBody:
        required: true
        content:
          multipart/form-data:
            schema: {type: object, additionalProperties: false, required: [file], properties: {file: {type: string, format: binary}}}
      responses: {"201": {description: taken}}
  /secret:
    get:
      security: [{token: []}]
      responses: {"200": {description: read}}
components: {securitySchemes: {token: {type: http, scheme: bearer}}}
`

func thingsSpec(t *testing.T) *openapi3.T {
	t.Helper()
	spec, err := openapi3.NewLoader().LoadFromData([]byte(thingsContract))
	if err != nil {
		t.Fatal(err)
	}
	return spec
}

// things is the service's own chain before an operation, over the contract above.
func things(t *testing.T, then http.HandlerFunc) http.Handler {
	t.Helper()
	p := problems{slog.New(slog.DiscardHandler)}
	check, err := contractCheck(thingsSpec(t), "", map[string]int64{"UploadScan": 5 << 20}, p)
	if err != nil {
		t.Fatal(err)
	}
	r := chi.NewRouter()
	r.Use(observe(p.log, newMetricsForTest()), p.recoverer)
	r.Group(func(r chi.Router) {
		r.Use(check...)
		r.HandleFunc("/*", then)
		r.Put("/scans/{thing_id}", then)
	})
	return r
}

func newMetricsForTest() metrics { return metrics{duration: newDuration()} }

func TestRequestOutsideTheContractIsAnsweredByIt(t *testing.T) {
	h := things(t, func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(http.StatusCreated) })
	for name, c := range map[string]struct {
		method, path, body string
		status             int
		code, fields       string
	}{
		"good":           {"POST", "/things", `{"name":"a","size":1}`, http.StatusCreated, "", ""},
		"not JSON":       {"POST", "/things", `{"name":`, statusUnreadable, "", ""},
		"two bad fields": {"POST", "/things", `{"name":"","size":"x"}`, statusInvalid, codeInvalid, "name size"},
		"bad parameter":  {"POST", "/things?limit=51", `{"name":"a","size":1}`, statusInvalid, codeInvalid, "limit"},
		"too long":       {"POST", "/things", `{"size":1,"name":"` + strings.Repeat("a", maxBody) + `"}`, http.StatusRequestEntityTooLarge, "", ""},
		"another case":   {"POST", "/things", `{"name":"a","size":1,"NAME":""}`, statusInvalid, codeInvalid, "(body)"},
		"nested":         {"POST", "/things", `{"name":"a","size":1,"owner":{"Name":1}}`, statusInvalid, codeInvalid, "owner"},
		"unknown sort":   {"POST", "/things?sort=password", `{"name":"a","size":1}`, statusInvalid, codeInvalid, "sort"},
		"no such path":   {"GET", "/nothing", "", http.StatusNotFound, "", ""},
		"wrong method":   {"DELETE", "/things", "", http.StatusMethodNotAllowed, "", ""},
		"not signed in":  {"GET", "/secret", "", http.StatusUnauthorized, "", ""},
	} {
		r := httptest.NewRequestWithContext(t.Context(), c.method, c.path, strings.NewReader(c.body))
		r.Header.Set("Content-Type", "application/json")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		var body problem
		if c.status != http.StatusCreated {
			if err := json.Unmarshal(w.Body.Bytes(), &body); err != nil || body.Status != c.status {
				t.Errorf("%s: %s %v", name, w.Body, err)
			}
		}
		fields := map[string]bool{}
		for _, f := range body.Errors {
			if f.Field == "" { // a key the schema does not have: the field is the object, the key is in the message
				f.Field = "(body)"
			}
			fields[f.Field] = f.Message != ""
		}
		good := w.Code == c.status && body.Code == c.code && len(fields) == len(strings.Fields(c.fields))
		for field := range strings.FieldsSeq(c.fields) {
			good = good && fields[field]
		}
		if !good {
			t.Errorf("%s: want %d %s [%s], got %d %s", name, c.status, c.code, c.fields, w.Code, w.Body)
		}
	}
}

func TestBodyLimitIsTheOperationsOwn(t *testing.T) {
	h := things(t, func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(http.StatusCreated) })
	for name, c := range map[string]struct {
		method, path string
		size, status int
	}{
		"2 MB where 5 MB are allowed":   {"PUT", "/scans/1", 2 << 20, http.StatusCreated},
		"6 MB where 5 MB are allowed":   {"PUT", "/scans/1", 6 << 20, http.StatusRequestEntityTooLarge},
		"2 MB where nothing is written": {"POST", "/things", 2 << 20, http.StatusRequestEntityTooLarge},
	} {
		var body bytes.Buffer
		form := multipart.NewWriter(&body)
		part, err := form.CreateFormFile("file", "scan.pdf")
		if err != nil {
			t.Fatal(err)
		}
		if _, err := part.Write(make([]byte, c.size)); err != nil {
			t.Fatal(err)
		}
		if err := form.Close(); err != nil {
			t.Fatal(err)
		}
		r := httptest.NewRequestWithContext(t.Context(), c.method, c.path, &body)
		r.Header.Set("Content-Type", form.FormDataContentType())
		if c.path == "/things" {
			r.Header.Set("Content-Type", "application/json")
		}
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != c.status {
			t.Errorf("%s: want %d, got %d %s", name, c.status, w.Code, w.Body)
		}
	}
	if _, err := sized(thingsSpec(t), "", map[string]int64{"uploadScan": 5 << 20}); !errors.Is(err, errUnknownOperation) {
		t.Errorf("a row for no operation: %v", err)
	}
}

func TestOnlyTheServicesOwnHostsAreServed(t *testing.T) {
	t.Setenv("APP_ENV", "test")
	t.Setenv("DATABASE_URL", "postgres://nobody@127.0.0.1:1/none?options=-csearch_path%3Ds")
	t.Setenv("ALLOWED_HOSTS", "shop.example.org, WWW.Example.org,[::1]")
	cfg, err := config.Load[config.Service]()
	if err != nil {
		t.Fatal(err)
	}
	pool, err := pg.Open(t.Context(), cfg.URL) // nobody listens there, and nobody has to
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	h, err := NewHandler(pool, cfg, slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatal(err)
	}
	for _, c := range []struct {
		host, path string
		served     bool
	}{
		{"shop.example.org", "/nothing", true},
		{"Shop.Example.ORG:8443", "/nothing", true},
		{"shop.example.org.", "/nothing", true},
		{"www.example.org:80", "/nothing", true},
		{"[::1]:8080", "/nothing", true},
		{"evil.example.net", "/nothing", false},
		{"shop.example.org.evil.example.net", "/nothing", false},
		{"", "/nothing", false},
		{"evil.example.net", "/health/other", false},
		{"10.0.0.7:8080", "/health/live", true},
		{"10.0.0.7:8080", "/metrics", true},
	} {
		r := httptest.NewRequestWithContext(t.Context(), "GET", c.path, nil)
		r.Host = c.host
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if (w.Code != http.StatusMisdirectedRequest) != c.served {
			t.Errorf("%q %s: %d %s", c.host, c.path, w.Code, w.Body)
		}
	}
	for _, wrong := range []string{"https://shop.example.org", "shop.example.org:443", "*.example.org", "a.example.org,,b.example.org"} {
		t.Setenv("ALLOWED_HOSTS", wrong)
		if _, err := config.Load[config.Service](); err == nil || !strings.Contains(err.Error(), "ALLOWED_HOSTS") {
			t.Errorf("%q: %v", wrong, err)
		}
	}
}

func TestErrorsOfTheGeneratedCode(t *testing.T) {
	for name, c := range map[string]struct {
		err    error
		status int
	}{
		"a parameter of a wrong format": {unreadable{&api.InvalidParamFormatError{ParamName: "id", Err: io.EOF}}, statusInvalid},
		"a body that cannot be read":    {unreadable{io.ErrUnexpectedEOF}, statusUnreadable},
		"not served yet":                {errNotServed, http.StatusNotImplemented},
		"not allowed":                   {fmt.Errorf("cancel order: %w", errForbidden), http.StatusForbidden},
		"not allowed by signIn":         {&openapi3filter.SecurityRequirementsError{Errors: []error{errForbidden}}, http.StatusForbidden},
		"out of time":                   {fmt.Errorf("read orders: %w", context.DeadlineExceeded), http.StatusServiceUnavailable},
		"unknown":                       {errors.New("disk is full"), http.StatusInternalServerError},
		"every attempt lost":            {fmt.Errorf("create order: %w", pg.ErrConflict), http.StatusServiceUnavailable},
		// only pg.Rerun says that a repeat is safe: a use case nobody wired into it does not ask for one
		"lost and not rerun": {&pgconn.PgError{Code: "40001"}, http.StatusInternalServerError},
		// errNotServed stands for a use case's named error
		"a named error beside the time": {fmt.Errorf("%w: %w", errNotServed, context.DeadlineExceeded), http.StatusNotImplemented},
	} {
		if got := answerFor(c.err); got.Status != c.status {
			t.Errorf("%s: %+v", name, got)
		}
	}
}

func TestOnlyA503SaysWhenToAskAgain(t *testing.T) {
	for name, c := range map[string]struct {
		err  error
		want string
	}{
		"every attempt lost": {pg.ErrConflict, retryAfter},
		"out of time":        {context.DeadlineExceeded, retryAfter},
		"unknown":            {errors.New("disk is full"), ""},
	} {
		w := httptest.NewRecorder()
		problems{slog.New(slog.DiscardHandler)}.fail(w, httptest.NewRequestWithContext(t.Context(), "POST", "/things", nil), c.err)
		if got := w.Header().Get("Retry-After"); got != c.want {
			t.Errorf("%s: %d Retry-After %q", name, w.Code, got)
		}
	}
}

func TestRequestHasATimeLimit(t *testing.T) {
	var err error
	h := limited(time.Millisecond)(http.HandlerFunc(func(_ http.ResponseWriter, r *http.Request) {
		<-r.Context().Done()
		err = r.Context().Err()
	}))
	h.ServeHTTP(httptest.NewRecorder(), httptest.NewRequestWithContext(t.Context(), "GET", "/", nil))
	if !errors.Is(err, context.DeadlineExceeded) {
		t.Error(err)
	}
}

func TestPanicIsAnAnswerAndAHalfWrittenAnswerIsCut(t *testing.T) {
	send := func(then http.HandlerFunc) (w *httptest.ResponseRecorder, cut any) {
		defer func() { cut = recover() }()
		w = httptest.NewRecorder()
		r := httptest.NewRequestWithContext(t.Context(), "POST", "/things", strings.NewReader(`{"name":"a","size":1}`))
		r.Header.Set("Content-Type", "application/json")
		things(t, then).ServeHTTP(w, r)
		return w, nil
	}
	if w, cut := send(func(http.ResponseWriter, *http.Request) { panic("secret") }); w.Code != http.StatusInternalServerError || strings.Contains(w.Body.String(), "secret") || cut != nil {
		t.Errorf("%d %s %v", w.Code, w.Body, cut)
	}
	if w, cut := send(func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(http.StatusOK); panic("later") }); cut != any(http.ErrAbortHandler) {
		t.Errorf("%d %v", w.Code, cut)
	}
}
