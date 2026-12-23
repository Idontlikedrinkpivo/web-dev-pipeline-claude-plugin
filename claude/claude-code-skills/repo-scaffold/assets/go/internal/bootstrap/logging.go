package bootstrap

import (
	"context"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"strings"

	"github.com/jackc/pgx/v5/pgconn"
)

type requestIDKey struct{}

// NewLogger writes one JSON object a line: time (UTC), level, msg, logger, request_id inside a request, and err with its
// type and message — a database error with its SQLSTATE and constraint instead of the message. Give an error as
// slog.Any("err", err). Never log a secret, a token, a body or personal data.
func NewLogger(w io.Writer, level slog.Leveler) *slog.Logger {
	json := slog.NewJSONHandler(w, &slog.HandlerOptions{Level: level, ReplaceAttr: logField})
	return slog.New(withRequestID{json}).With("logger", "app")
}

func logField(groups []string, a slog.Attr) slog.Attr {
	if len(groups) > 0 {
		return a
	}
	switch a.Key {
	case slog.TimeKey:
		return slog.String(a.Key, a.Value.Time().UTC().Format("2006-01-02T15:04:05.000000Z")) // one length: slog drops the zeros at the end
	case slog.LevelKey:
		return slog.String(a.Key, strings.ToLower(a.Value.String()))
	}
	if err, ok := a.Value.Any().(error); ok {
		if pg, refused := errors.AsType[*pgconn.PgError](err); refused {
			// the server's message, and every wrapper around it, can quote the row: the codes only
			return slog.Group(a.Key, "type", fmt.Sprintf("%T", pg), "sqlstate", pg.Code, "constraint", pg.ConstraintName)
		}
		return slog.Group(a.Key, "type", fmt.Sprintf("%T", cause(err)), "message", err.Error())
	}
	return a
}

// cause is the error at the bottom of the chain: the type of a wrapper says nothing.
func cause(err error) error {
	for next := errors.Unwrap(err); next != nil; next = errors.Unwrap(err) {
		err = next
	}
	return err
}

// withRequestID adds the id of the request that the context carries.
type withRequestID struct{ slog.Handler }

func (h withRequestID) Handle(ctx context.Context, r slog.Record) error {
	if id, ok := ctx.Value(requestIDKey{}).(string); ok {
		r.AddAttrs(slog.String("request_id", id))
	}
	return h.Handler.Handle(ctx, r) //nolint:wrapcheck // a handler passes the answer of the one inside it
}

func (h withRequestID) WithAttrs(attrs []slog.Attr) slog.Handler {
	return withRequestID{h.Handler.WithAttrs(attrs)}
}

func (h withRequestID) WithGroup(name string) slog.Handler {
	return withRequestID{h.Handler.WithGroup(name)}
}
