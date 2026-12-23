package bootstrap

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"example.com/service/internal/api"
	"example.com/service/internal/shared/pg"
	"github.com/getkin/kin-openapi/openapi3"
	"github.com/getkin/kin-openapi/openapi3filter"
	"github.com/go-chi/chi/v5/middleware"
	"github.com/jackc/pgx/v5/pgconn"
	mw "github.com/oapi-codegen/nethttp-middleware"
)

const thingsContract = `
openapi: 3.0.3
info: {title: things, version: "1"}
paths:
  /things:
    post:
      parameters: [{name: limit, in: query, schema: {type: integer, maximum: 50}}]
      requestBody:
        required: true
        content: {application/json: {schema: {type: object, required: [name, size], properties: {name: {type: string, minLength: 1}, size: {type: integer}}}}}
      responses: {"201": {description: made}}
  /secret:
    get:
      security: [{token: []}]
      responses: {"200": {description: read}}
components: {securitySchemes: {token: {type: http, scheme: bearer}}}
`

func things(t *testing.T, then http.HandlerFunc) http.Handler {
	t.Helper()
	spec, err := openapi3.NewLoader().LoadFromData([]byte(thingsContract))
	if err != nil {
		t.Fatal(err)
	}
	p := problems{slog.New(slog.DiscardHandler)}
	check := mw.OapiRequestValidatorWithOptions(spec, &mw.Options{
		DoNotValidateServers: true, SilenceServersWarning: true, Options: openapi3filter.Options{MultiError: true, AuthenticationFunc: signIn},
		ErrorHandlerWithOpts: func(_ context.Context, err error, w http.ResponseWriter, r *http.Request, _ mw.ErrorHandlerOpts) {
			p.fail(w, r, err)
		},
	})
	return observe(p.log, newMetricsForTest())(p.recoverer(middleware.RequestSize(100)(check(then))))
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
		"too long":       {"POST", "/things", `{"size":1,"name":"` + strings.Repeat("a", 200) + `"}`, http.StatusRequestEntityTooLarge, "", ""},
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

func TestErrorsOfTheGeneratedCode(t *testing.T) {
	for name, c := range map[string]struct {
		err    error
		status int
	}{
		"a parameter of a wrong format": {unreadable{&api.InvalidParamFormatError{ParamName: "id", Err: io.EOF}}, statusInvalid},
		"a body that cannot be read":    {unreadable{io.ErrUnexpectedEOF}, statusUnreadable},
		"not served yet":                {errNotServed, http.StatusNotImplemented},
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
