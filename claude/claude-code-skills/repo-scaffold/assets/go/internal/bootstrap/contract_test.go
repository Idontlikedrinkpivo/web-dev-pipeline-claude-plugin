package bootstrap

import (
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"os"
	"reflect"
	"slices"
	"strings"
	"testing"
	"unicode"

	"example.com/service/internal/api"
	"example.com/service/internal/config"
	"example.com/service/internal/shared/pg"
	"github.com/getkin/kin-openapi/openapi3"
	"github.com/getkin/kin-openapi/openapi3filter"
	"github.com/getkin/kin-openapi/routers/gorillamux"
	"github.com/go-chi/chi/v5"
)

// The text of these is not taken apart, only the status, the headers and the media type are held to the contract: the
// library reads CSV with commas alone and does not know the other two.
func TestMain(m *testing.M) {
	for _, kind := range []string{"text/csv", "text/html", "text/event-stream"} {
		openapi3filter.RegisterBodyDecoder(kind, openapi3filter.FileBodyDecoder)
	}
	m.Run()
}

// The generated code holds the paths, the fields and the statuses to the contract, so what is left to see is which
// operations no area serves yet. The list is in the log (go test -v). With CONTRACT_PENDING set, an operation it does not
// name fails the test: the plan's §5 sets it at the end of the run, to the operations its §1 defers or to an empty value.
func TestContractOperationsNotServedYet(t *testing.T) {
	has, missing := served(operations{}), []string{}
	for method := range reflect.TypeFor[api.StrictServerInterface]().Methods() {
		if !has[method.Name] {
			missing = append(missing, method.Name)
		}
	}
	slices.Sort(missing)
	t.Logf("not served yet: %d %v", len(missing), missing)
	deferred, set := os.LookupEnv("CONTRACT_PENDING")
	if !set {
		return
	}
	for _, name := range notDeferred(missing, deferred+" "+retired(t)) {
		t.Errorf("не обслуживается: %s", name)
	}
}

// retired names the operations the contract marks deprecated: their code may be gone while the contract still lists them.
func retired(t *testing.T) string {
	t.Helper()
	spec, err := api.GetSpec()
	if err != nil {
		t.Fatal(err)
	}
	var names []string
	for _, item := range spec.Paths.Map() {
		for _, operation := range item.Operations() {
			if operation.Deprecated {
				names = append(names, operation.OperationID)
			}
		}
	}
	return strings.Join(names, " ")
}

// notDeferred leaves the operations the text does not name. The text has the contract's operationId, the generated code
// its Go form (delete-order → DeleteOrder), so only letters and digits are compared, without their case.
func notDeferred(missing []string, deferred string) []string {
	sign := func(r rune) bool { return !unicode.IsLetter(r) && !unicode.IsDigit(r) }
	plain := func(name string) string { return strings.ToLower(strings.Join(strings.FieldsFunc(name, sign), "")) }
	var named []string
	for _, name := range strings.FieldsFunc(deferred, func(r rune) bool { return unicode.IsSpace(r) || r == ',' || r == ';' }) {
		named = append(named, plain(name))
	}
	return slices.DeleteFunc(slices.Clone(missing), func(name string) bool { return slices.Contains(named, plain(name)) })
}

func TestOnlyADeferredOperationMayStayUnserved(t *testing.T) {
	missing := []string{"DeleteOrder", "ExportOrders"}
	for deferred, want := range map[string][]string{
		"":                           missing,
		"deleteOrder":                {"ExportOrders"},
		"delete-order; exportOrders": {},
		"deleteOrders":               missing,
	} {
		if got := notDeferred(missing, deferred); !slices.Equal(got, want) {
			t.Errorf("%q: %v", deferred, got)
		}
	}
}

// Without it an operation of an area would silently answer «not served yet».
func TestOperationOfAnAreaIsServed(t *testing.T) {
	type area struct{ api.StrictServerInterface }
	if got := served(struct {
		area
		notServed
	}{}); len(got) != reflect.TypeFor[api.StrictServerInterface]().NumMethod() {
		t.Errorf("served: %v", got)
	}
}

func TestRoutesBeginAtThePathOfTheServerAddress(t *testing.T) {
	for address, want := range map[string]string{"/api": "/api", "/": "", "https://shop.example.org/v1/": "/v1", "https://shop.example.org": ""} {
		if got, err := basePath(openapi3.Servers{{URL: address}}); err != nil || got != want {
			t.Errorf("%s: %q %v", address, got, err)
		}
	}
	if got, err := basePath(nil); err != nil || got != "" {
		t.Errorf("no address: %q %v", got, err)
	}
}

// The paths of the service itself, which the contract does not have to list.
func servicePaths() []string { return []string{"/health/live", "/health/ready", "/metrics"} }

// answerCheck says what differs between an answer and the contract.
type answerCheck func(*http.Request, *httptest.ResponseRecorder) error

// ContractAnswers is that check over the service's own contract; newClient runs it on every answer.
func ContractAnswers() (answerCheck, error) {
	spec, err := api.GetSpec()
	if err != nil {
		return nil, fmt.Errorf("read the contract: %w", err)
	}
	return answers(spec)
}

// answers checks the status, the headers and the body against the operation. Passed over are only the answers the
// skeleton gives by itself and the operation does not list: the service paths, no route, and the statuses below.
func answers(spec *openapi3.T) (answerCheck, error) {
	base, err := basePath(spec.Servers)
	if err != nil {
		return nil, err
	}
	spec.Servers = openapi3.Servers{{URL: base + "/"}} // the path alone: a test's request has a host of its own
	router, err := gorillamux.NewRouter(spec)
	if err != nil {
		return nil, fmt.Errorf("read the contract's paths: %w", err)
	}
	noRoute := []int{http.StatusNotFound, http.StatusMethodNotAllowed, http.StatusMisdirectedRequest}
	ownStatuses := []int{
		http.StatusRequestEntityTooLarge, http.StatusMisdirectedRequest, http.StatusInternalServerError,
		http.StatusNotImplemented, http.StatusServiceUnavailable,
	}
	return func(r *http.Request, w *httptest.ResponseRecorder) error {
		res := w.Result() // a copy: the caller still reads w.Body
		defer res.Body.Close()
		route, params, err := router.FindRoute(r)
		if err != nil {
			if slices.Contains(servicePaths(), r.URL.Path) || slices.Contains(noRoute, res.StatusCode) {
				return nil
			}
			return fmt.Errorf("%d on a path outside the contract: %w", res.StatusCode, err)
		}
		if route.Operation.Responses.Status(res.StatusCode) == nil && slices.Contains(ownStatuses, res.StatusCode) {
			return nil
		}
		return openapi3filter.ValidateResponse(r.Context(), &openapi3filter.ResponseValidationInput{
			RequestValidationInput: &openapi3filter.RequestValidationInput{Request: r, PathParams: params, Route: route},
			Status:                 res.StatusCode, Header: res.Header, Body: res.Body,
			Options: &openapi3filter.Options{IncludeResponseStatus: true, MultiError: true},
		})
	}, nil
}

const answersContract = `
openapi: 3.0.3
info: {title: answers, version: "1"}
servers: [{url: "https://shop.example.org/api"}]
paths:
  /things/{id}:
    get:
      parameters: [{name: id, in: path, required: true, schema: {type: string}}]
      responses:
        "200":
          description: found
          content:
            application/json:
              schema:
                type: object
                required: [state, code, tags]
                properties:
                  state: {type: string, enum: [new, done]}
                  code: {type: string, pattern: "^[A-Z]-[0-9]+$"}
                  tags: {type: array, items: {type: string}}
        "503":
          description: the partner is away
          content: {application/problem+json: {schema: {type: object, required: [code]}}}
  /scan:
    get:
      responses:
        "200":
          description: the file
          content:
            application/pdf: {schema: {type: string, format: binary}}
            text/csv: {schema: {type: string}}
`

func TestAnswerThatDiffersFromTheContractIsRefused(t *testing.T) {
	spec, err := openapi3.NewLoader().LoadFromData([]byte(answersContract))
	if err != nil {
		t.Fatal(err)
	}
	check, err := answers(spec)
	if err != nil {
		t.Fatal(err)
	}
	const good, jsonType, problemType = `{"state":"new","code":"A-1","tags":[]}`, "application/json", "application/problem+json"
	for name, c := range map[string]struct {
		path, kind, body string
		status           int
		refused          bool
	}{
		"as written":                  {"/api/things/1", jsonType, good, 200, false},
		"a file":                      {"/api/scan", "application/pdf", "%PDF", 200, false},
		"a table for Excel":           {"/api/scan", "text/csv", "\ufeff\"a\";\"b\"\r\n1,5;2\r\n", 200, false},
		"a type the file has not":     {"/api/scan", "text/html", "<p>", 200, true},
		"a value outside the enum":    {"/api/things/1", jsonType, `{"state":"lost","code":"A-1","tags":[]}`, 200, true},
		"a value against the pattern": {"/api/things/1", jsonType, `{"state":"new","code":"a1","tags":[]}`, 200, true},
		"null for a list":             {"/api/things/1", jsonType, `{"state":"new","code":"A-1","tags":null}`, 200, true},
		"a field is missing":          {"/api/things/1", jsonType, `{"state":"new","code":"A-1"}`, 200, true},
		"an empty answer":             {"/api/things/1", jsonType, "", 200, true},
		"another media type":          {"/api/things/1", "text/plain", good, 200, true},
		"a status nobody declared":    {"/api/things/1", jsonType, good, 201, true},
		"404 nobody declared":         {"/api/things/1", problemType, `{}`, 404, true},
		"a declared 503 is checked":   {"/api/things/1", problemType, `{}`, 503, true},
		"the skeleton's own 501":      {"/api/things/1", problemType, `{}`, 501, false},
		"no such route":               {"/api/nothing", problemType, `{}`, 404, false},
		"an answer outside":           {"/api/nothing", jsonType, good, 200, true},
		"a service path":              {"/health/ready", jsonType, `{}`, 200, false},
	} {
		w := httptest.NewRecorder()
		w.Header().Set("Content-Type", c.kind)
		w.WriteHeader(c.status)
		if _, err := io.Copy(w, strings.NewReader(c.body)); err != nil {
			t.Fatal(err)
		}
		err := check(httptest.NewRequestWithContext(t.Context(), "GET", c.path, nil), w)
		if (err != nil) != c.refused {
			t.Errorf("%s: %v", name, err)
		}
		if w.Body.String() != c.body {
			t.Errorf("%s: the check took the body from the caller", name)
		}
	}
}

// strays lists the routes that are neither the contract's operations nor the service's own.
func strays(t *testing.T, routes chi.Routes) []string {
	t.Helper()
	spec, err := api.GetSpec()
	if err != nil {
		t.Fatal(err)
	}
	base, err := basePath(spec.Servers)
	if err != nil {
		t.Fatal(err)
	}
	known := map[string]bool{}
	for _, path := range servicePaths() {
		known[http.MethodGet+" "+path] = true
	}
	for path, item := range spec.Paths.Map() {
		for method := range item.Operations() {
			known[method+" "+base+path] = true
		}
	}
	var found []string
	err = chi.Walk(routes, func(method, route string, _ http.Handler, _ ...func(http.Handler) http.Handler) error {
		if !known[method+" "+route] {
			found = append(found, method+" "+route)
		}
		return nil
	})
	if err != nil {
		t.Fatal(err)
	}
	return found
}

// A route written by hand has no check of its request and of its answer: it goes into the contract first.
func TestNoRouteStandsOutsideTheContract(t *testing.T) {
	pool, err := pg.Open(t.Context(), "postgres://nobody@127.0.0.1:1/none?options=-csearch_path%3Ds") // nobody listens
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	h, err := NewHandler(pool, config.Service{AppEnv: config.Test}, slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatal(err)
	}
	routes, ok := h.(*chi.Mux)
	if !ok {
		t.Fatalf("NewHandler answers %T: the routes cannot be listed", h)
	}
	if got := strays(t, routes); len(got) > 0 {
		t.Errorf("routes outside the contract: %v", got)
	}
	routes.Get("/by-hand", func(http.ResponseWriter, *http.Request) {})
	if got := strays(t, routes); !slices.Equal(got, []string{"GET /by-hand"}) {
		t.Errorf("a route added by hand: %v", got)
	}
}
