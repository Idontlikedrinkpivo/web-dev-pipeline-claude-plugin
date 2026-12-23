package bootstrap

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"runtime/debug"
	"strings"

	"example.com/service/internal/api"
	"example.com/service/internal/shared/pg"
	"github.com/getkin/kin-openapi/openapi3"
	"github.com/getkin/kin-openapi/openapi3filter"
	"github.com/getkin/kin-openapi/routers"
	"github.com/go-chi/chi/v5/middleware"
)

var (
	errNotSignedIn = errors.New("not signed in")
	errForbidden   = errors.New("not allowed") // signed in, and the role or the owner does not fit
	errNotServed   = errors.New("the operation is not served yet")
	errNoRoute     = errors.New("no such route")
	errWrongHost   = errors.New("not a host of this service")
	errPanic       = errors.New("panic")

	errUnknownOperation = errors.New("bodyLimits names operations api.gen.go does not have")
)

// The contract's answers to a request that did not pass it. They are the contract's, not this file's: change them here
// when its 400 and 422 say otherwise.
const (
	statusUnreadable = http.StatusBadRequest          // no JSON, a wrong media type
	statusInvalid    = http.StatusUnprocessableEntity // a field, a parameter
	codeInvalid      = "VALIDATION_ERROR"
)

// retryAfter is the header of every 503: after how many seconds to ask again.
const retryAfter = "1"

// problem is the error body of the contract (application/problem+json).
type problem struct {
	Type   string         `json:"type"`
	Title  string         `json:"title"`
	Status int            `json:"status"`
	Code   string         `json:"code,omitempty"`
	Errors []invalidField `json:"errors,omitempty"`
}

type invalidField struct {
	Field   string `json:"field"`
	Message string `json:"message"`
}

// answerFor is the only table from an error to an answer. A use case's named error gets its row here, from the
// architecture's table «Именованная ошибка → HTTP»; an error without a row is a 500 and a line in the log.
func answerFor(err error) problem {
	if _, ok := errors.AsType[*http.MaxBytesError](err); ok { // before the sign-in check: that one wraps it
		return answer(http.StatusRequestEntityTooLarge, "")
	}
	for _, known := range []struct {
		err    error
		status int
		code   string
	}{
		{errNotSignedIn, http.StatusUnauthorized, ""},
		{errForbidden, http.StatusForbidden, ""},
		{errWrongHost, http.StatusMisdirectedRequest, ""},
		{errNotServed, http.StatusNotImplemented, ""},
		{errNoRoute, http.StatusNotFound, ""},
		{routers.ErrPathNotFound, http.StatusNotFound, ""},
		{routers.ErrMethodNotAllowed, http.StatusMethodNotAllowed, ""},
		// A named error goes above the two rows below, and wins over them: «the outcome is unknown» carries its cause,
		// and a 503 here would ask the client to repeat what must be checked first.
		{pg.ErrConflict, http.StatusServiceUnavailable, ""},           // pg.Rerun gave up: nothing is stored
		{context.DeadlineExceeded, http.StatusServiceUnavailable, ""}, // requestLimit has passed
	} {
		if errors.Is(err, known.err) {
			return answer(known.status, known.code)
		}
	}
	refused, read := errors.AsType[unreadable](err)
	if read {
		err = refused.error
	}
	if fields := invalidFields(err); len(fields) > 0 {
		p := answer(statusInvalid, codeInvalid)
		p.Errors = fields
		return p
	}
	if _, ok := errors.AsType[*openapi3filter.RequestError](err); ok || read {
		return answer(statusUnreadable, "")
	}
	return answer(http.StatusInternalServerError, "")
}

func answer(status int, code string) problem {
	p := problem{Type: "about:blank", Title: http.StatusText(status), Status: status, Code: code}
	if code != "" {
		p.Type = "/problems/" + strings.ReplaceAll(strings.ToLower(code), "_", "-")
	}
	return p
}

// unreadable marks what the generated code refused while it read the request.
type unreadable struct{ error }

func (e unreadable) Unwrap() error { return e.error }

// invalidFields lists every field that did not pass the contract; none for a body that is not JSON. It goes level by
// level: errors.As would jump over the request's error straight into the list of the body's fields and lose them.
func invalidFields(err error) []invalidField {
	switch e := err.(type) { //nolint:errorlint // see above
	case openapi3.MultiError:
		var all []invalidField
		for _, one := range e {
			all = append(all, invalidFields(one)...)
		}
		return all
	case *api.InvalidParamFormatError:
		return []invalidField{{e.ParamName, "has a wrong format"}}
	case *openapi3filter.RequestError:
		if e.Parameter != nil {
			return []invalidField{{e.Parameter.Name, reason(e.Err)}}
		}
		return invalidFields(e.Err)
	case *openapi3.SchemaError:
		return []invalidField{{strings.Join(e.JSONPointer(), "."), e.Reason}}
	default:
		return nil
	}
}

func reason(err error) string {
	if e, ok := errors.AsType[*openapi3.SchemaError](err); ok {
		return e.Reason
	}
	return "has a wrong format"
}

// problems answers every error of the HTTP side.
type problems struct{ log *slog.Logger }

func (p problems) fail(w http.ResponseWriter, r *http.Request, err error) {
	body := answerFor(err)
	if body.Status == http.StatusInternalServerError || body.Status == http.StatusServiceUnavailable {
		p.log.ErrorContext(r.Context(), "request failed", slog.Any("err", err))
	}
	w.Header().Set("Content-Type", "application/problem+json")
	if body.Status == http.StatusServiceUnavailable {
		w.Header().Set("Retry-After", retryAfter)
	}
	w.WriteHeader(body.Status)
	if err := json.NewEncoder(w).Encode(body); err != nil {
		p.log.WarnContext(r.Context(), "the answer is not written", slog.Any("err", err))
	}
}

func (p problems) unreadable(w http.ResponseWriter, r *http.Request, err error) {
	p.fail(w, r, unreadable{err})
}

func (p problems) recoverer(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		defer p.recovered(w, r)
		next.ServeHTTP(w, r)
	})
}

func (p problems) recovered(w http.ResponseWriter, r *http.Request) {
	v := recover()
	if v == nil {
		return
	}
	if v == http.ErrAbortHandler { //nolint:errorlint // the very value net/http asks to pass on
		panic(v)
	}
	err := fmt.Errorf("%w: %v", errPanic, v)
	if begun, ok := w.(middleware.WrapResponseWriter); ok && begun.Status() != 0 {
		p.log.ErrorContext(r.Context(), "panic in the middle of an answer", slog.Any("err", err), slog.String("stack", string(debug.Stack())))
		panic(http.ErrAbortHandler) // break the connection, or half of an answer reads as a whole one
	}
	p.log.ErrorContext(r.Context(), "panic", slog.Any("err", err), slog.String("stack", string(debug.Stack())))
	p.fail(w, r, err)
}
