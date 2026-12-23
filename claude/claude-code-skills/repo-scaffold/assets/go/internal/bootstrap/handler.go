// Package bootstrap assembles the service: the only place that knows every area.
package bootstrap

import (
	"context"
	"fmt"
	"log/slog"
	"maps"
	"net/http"
	"net/netip"
	"reflect"
	"slices"
	"strings"
	"time"

	"example.com/service/internal/api"
	"example.com/service/internal/config"
	"example.com/service/internal/shared/db"
	"github.com/getkin/kin-openapi/openapi3"
	"github.com/getkin/kin-openapi/openapi3filter"
	"github.com/getkin/kin-openapi/routers"
	"github.com/go-chi/chi/v5"
	"github.com/go-chi/chi/v5/middleware"
	"github.com/jackc/pgx/v5/pgxpool"
	mw "github.com/oapi-codegen/nethttp-middleware"
)

// maxBody is the largest request body the service reads. An operation that takes more has its row in bodyLimits.
const maxBody = 1 << 20

// bodyLimits are those rows: the operation by its Go name, as api.gen.go has it, and the bytes the architecture gives
// it, for example "UploadScan": 5 << 20.
func bodyLimits() map[string]int64 {
	return map[string]int64{}
}

// operations is the contract, served. An area adds a field of a type of its own here:
//
//	type orderOperations struct{ ordershttp.Handlers }
//
// Handlers of two areas have one name, so each is embedded through its own type. An operation that no area has falls
// through to notServed and answers 501.
type operations struct {
	notServed
}

// notServed holds the contract's methods deeper than any area does, so an area's own method always wins.
type (
	notServed struct{ deeper }
	deeper    struct{ deepest }
	deepest   struct{ api.StrictServerInterface }
)

// served lists the operations that some area has.
func served(ops any) map[string]bool {
	contract, found := reflect.TypeFor[api.StrictServerInterface](), map[string]bool{}
	for area := range reflect.TypeOf(ops).Fields() {
		for method := range contract.Methods() {
			if _, ok := area.Type.MethodByName(method.Name); ok && area.Type != reflect.TypeFor[notServed]() {
				found[method.Name] = true
			}
		}
	}
	return found
}

// NewHandler builds the whole HTTP side of the service over the pool.
func NewHandler(pool *pgxpool.Pool, cfg config.Service, log *slog.Logger) (http.Handler, error) {
	p, m := problems{log}, newMetrics(pool, cfg.Version, cfg.Commit)
	root := chi.NewRouter()
	root.Use(clientIP(cfg.TrustedProxies), observe(log, m), p.recoverer, ownHost(cfg.AllowedHosts, p))
	root.NotFound(func(w http.ResponseWriter, r *http.Request) { p.fail(w, r, errNoRoute) })
	root.MethodNotAllowed(wrongMethod(root, p))
	root.Get("/health/live", func(w http.ResponseWriter, r *http.Request) { p.status(w, r, http.StatusOK, `{"status":"ok"}`) })
	root.Get("/health/ready", func(w http.ResponseWriter, r *http.Request) {
		ctx, cancel := context.WithTimeout(r.Context(), 2*time.Second)
		defer cancel()
		if _, err := db.New(pool).Ping(ctx); err != nil {
			log.WarnContext(ctx, "database is not ready", slog.Any("err", err))
			p.status(w, r, http.StatusServiceUnavailable, `{"status":"not ready","checks":{"db":"down"}}`)
			return
		}
		p.status(w, r, http.StatusOK, `{"status":"ready"}`)
	})
	root.Method(http.MethodGet, "/metrics", m.handler())
	return root, serveContract(root, operations{}, p)
}

// wrongMethod is the 405 of a path that has other methods, with Allow naming them: chi writes that header only in its
// own handler, whose answer has no body.
func wrongMethod(routes chi.Routes, p problems) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		path := r.URL.RawPath // the path chi routes by
		if path == "" {
			path = r.URL.Path
		}
		for _, method := range []string{http.MethodGet, http.MethodHead, http.MethodPost, http.MethodPut, http.MethodPatch, http.MethodDelete, http.MethodOptions} {
			if routes.Match(chi.NewRouteContext(), method, path) {
				w.Header().Add("Allow", method)
			}
		}
		p.fail(w, r, routers.ErrMethodNotAllowed)
	}
}

// serveContract puts the contract's operations behind its own check of requests. The four places that answer an error
// by themselves — the check, the chi wrapper, and the strict handler's reading and writing — all answer through p.
func serveContract(root chi.Router, ops operations, p problems) error {
	spec, err := api.GetSpec()
	if err != nil {
		return fmt.Errorf("read the contract: %w", err)
	}
	base, err := basePath(spec.Servers)
	if err != nil {
		return err
	}
	check, err := contractCheck(spec, base, bodyLimits(), p)
	if err != nil {
		return err
	}
	has := served(ops)
	refuse := func(next api.StrictHandlerFunc, operation string) api.StrictHandlerFunc {
		if has[operation] {
			return next
		}
		return func(context.Context, http.ResponseWriter, *http.Request, any) (any, error) { return nil, errNotServed }
	}
	root.Group(func(r chi.Router) {
		r.Use(check...)
		strict := api.NewStrictHandlerWithOptions(ops, []api.StrictMiddlewareFunc{refuse},
			api.StrictHTTPServerOptions{RequestErrorHandlerFunc: p.unreadable, ResponseErrorHandlerFunc: p.fail})
		api.HandlerWithOptions(strict, api.ChiServerOptions{BaseURL: base, BaseRouter: r, ErrorHandlerFunc: p.unreadable})
	})
	return nil
}

// contractCheck is what stands before the contract's operations, in this order: the body's limit, the request's time
// and the check against the contract, which reads the whole body.
func contractCheck(spec *openapi3.T, base string, limits map[string]int64, p problems) (chi.Middlewares, error) {
	size, err := sized(spec, base, limits)
	if err != nil {
		return nil, err
	}
	return chi.Middlewares{size, limited(requestLimit), mw.OapiRequestValidatorWithOptions(spec, &mw.Options{
		Prefix: base, DoNotValidateServers: true, SilenceServersWarning: true,
		Options: openapi3filter.Options{MultiError: true, AuthenticationFunc: signIn},
		ErrorHandlerWithOpts: func(_ context.Context, err error, w http.ResponseWriter, r *http.Request, _ mw.ErrorHandlerOpts) {
			p.fail(w, r, err)
		},
	})}, nil
}

// sized caps the body by maxBody or by the limit of the operation's row. It runs after the route is chosen, so the
// route's pattern names the operation. A row for an operation the contract does not have stops the start.
func sized(spec *openapi3.T, base string, limits map[string]int64) (func(http.Handler) http.Handler, error) {
	byRoute, unknown := map[string]int64{}, maps.Clone(limits)
	for path, item := range spec.Paths.Map() {
		for method, operation := range item.Operations() {
			if limit, ok := limits[operation.OperationID]; ok {
				byRoute[method+" "+base+path] = limit
				delete(unknown, operation.OperationID)
			}
		}
	}
	if len(unknown) > 0 {
		return nil, fmt.Errorf("%w: %v", errUnknownOperation, slices.Sorted(maps.Keys(unknown)))
	}
	return func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			limit, own := byRoute[r.Method+" "+chi.RouteContext(r.Context()).RoutePattern()]
			if !own {
				limit = maxBody
			}
			r.Body = http.MaxBytesReader(w, r.Body, limit)
			next.ServeHTTP(w, r)
		})
	}, nil
}

// ownHost refuses a request whose Host is none of the service's own names, as one from a page that points a name of its
// own at this server. Without the list nothing is checked. The probes and /metrics come by the pod's address.
func ownHost(hosts []config.HostName, p problems) func(http.Handler) http.Handler {
	return func(next http.Handler) http.Handler {
		if len(hosts) == 0 {
			return next
		}
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			switch r.URL.Path {
			case "/health/live", "/health/ready", "/metrics":
			default:
				if !slices.ContainsFunc(hosts, func(own config.HostName) bool { return own.Names(r.Host) }) {
					p.fail(w, r, errWrongHost)
					return
				}
			}
			next.ServeHTTP(w, r)
		})
	}
}

// basePath is where the routes begin: the path of the contract's first address, without the host when it names one.
func basePath(servers openapi3.Servers) (string, error) {
	base, err := servers.BasePath()
	if err != nil {
		return "", fmt.Errorf("read the server address of the contract: %w", err)
	}
	return strings.TrimSuffix(base, "/"), nil
}

// limited gives the request's context its time: a query that takes the context ends with it.
func limited(limit time.Duration) func(http.Handler) http.Handler {
	return func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			ctx, cancel := context.WithTimeout(r.Context(), limit)
			defer cancel()
			next.ServeHTTP(w, r.WithContext(ctx))
		})
	}
}

// signIn checks the contract's security requirement. Until the sign-in is built it lets nobody in.
func signIn(context.Context, *openapi3filter.AuthenticationInput) error { return errNotSignedIn }

// clientIP believes X-Forwarded-For only from the trusted networks. Read the address with middleware.GetClientIP.
func clientIP(trusted []netip.Prefix) func(http.Handler) http.Handler {
	if len(trusted) == 0 {
		return middleware.ClientIPFromRemoteAddr
	}
	networks := make([]string, len(trusted))
	for i, network := range trusted {
		networks[i] = network.String()
	}
	return middleware.ClientIPFromXFF(networks...)
}

func (p problems) status(w http.ResponseWriter, r *http.Request, status int, body string) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	if _, err := w.Write([]byte(body)); err != nil {
		p.log.WarnContext(r.Context(), "the answer is not written", slog.Any("err", err))
	}
}
