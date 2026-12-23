// Package pg holds what every repository needs from PostgreSQL.
package pg

import (
	"context"
	"errors"
	"fmt"
	"math/rand/v2"
	"strings"
	"time"

	"example.com/service/internal/shared/db"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
)

var (
	errNoSchema   = errors.New("the database address has no options=-csearch_path%3D<schema>: the tables would go to public")
	errManySchema = errors.New("search_path of the database address names several schemas: the service has one")
)

// Schema reads the schema of the service from the address, where every environment names it the same way.
func Schema(cfg *pgx.ConnConfig) (string, error) {
	_, rest, _ := strings.Cut(cfg.RuntimeParams["options"], "search_path=")
	schema, _, _ := strings.Cut(rest, " ")
	if schema == "" {
		return "", errNoSchema
	}
	if strings.Contains(schema, ",") {
		return "", errManySchema
	}
	return schema, nil
}

// Open makes the pool; it connects at the first query, so a database that is down does not stop the start.
func Open(ctx context.Context, url string) (*pgxpool.Pool, error) {
	cfg, err := pgxpool.ParseConfig(url)
	if err != nil {
		return nil, fmt.Errorf("read the database address: %w", err)
	}
	if _, err := Schema(cfg.ConnConfig); err != nil {
		return nil, err
	}
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		return nil, fmt.Errorf("open the pool: %w", err)
	}
	return pool, nil
}

// InTx is the only place that begins a transaction. An error or a panic of work rolls it back. Every repository takes
// *db.Queries, so the same one works inside a transaction and outside it.
func InTx(ctx context.Context, pool *pgxpool.Pool, work func(q *db.Queries) error) error {
	return inTx(ctx, pool, func(tx pgx.Tx) error { return work(db.New(tx)) })
}

// inTx is InTx over the transaction itself, so that its tests can write: export_test.go.
func inTx(ctx context.Context, pool *pgxpool.Pool, work func(tx pgx.Tx) error) error {
	if err := pgx.BeginFunc(ctx, pool, work); err != nil {
		return fmt.Errorf("transaction: %w", err)
	}
	return nil
}

// Rerun gives a use case this many attempts, with a short random pause between two of them.
const (
	attempts = 3
	minPause = 10 * time.Millisecond
	maxPause = 50 * time.Millisecond
)

// ErrConflict says that Rerun gave up: every attempt it made lost its transaction to a concurrent one. Nothing is
// stored and a repeat is safe, so the answer is 503 with Retry-After.
var ErrConflict = errors.New("the transaction lost to concurrent ones")

// Rerun runs a use case again, whole, while PostgreSQL gives its transaction up to a concurrent one (40001, 40P01).
// run is all of load → decide → save with its own InTx: every attempt reads and decides anew. It stops early when ctx
// ends or has no time for one more pause. Only for a use case that cannot act twice outside this database; the other
// kind takes NoRerun.
func Rerun(ctx context.Context, run func() error) error {
	for attempt := 1; ; attempt++ {
		err := run()
		if !lost(err) {
			return err
		}
		if attempt == attempts || !pause(ctx) {
			return fmt.Errorf("%w: %w", ErrConflict, err)
		}
	}
}

// NoRerun is Rerun's pair for a use case that must not run twice: it acts outside this database and has no key that
// makes a repeat harmless. It runs once. A lost transaction, or a run cut off by its time, comes back as unknown — the
// contract's named error «check before you repeat» — with the cause beside it: a 503 would ask for the second charge.
func NoRerun(run func() error, unknown error) error {
	err := run()
	if lost(err) || errors.Is(err, context.DeadlineExceeded) {
		return fmt.Errorf("%w: %w", unknown, err)
	}
	return err
}

// lost tells whether PostgreSQL gave the transaction up so that another one could go on.
func lost(err error) bool {
	e, ok := errors.AsType[*pgconn.PgError](err)
	return ok && (e.Code == "40001" || e.Code == "40P01") // serialization_failure, deadlock_detected
}

// pause waits a random time, so that the two that met do not meet again; false when ctx would end first.
func pause(ctx context.Context) bool {
	if end, ok := ctx.Deadline(); ok && time.Until(end) <= maxPause {
		return false
	}
	select {
	case <-ctx.Done():
		return false
	case <-time.After(minPause + rand.N(maxPause-minPause)): //nolint:gosec // a jitter, not a secret
		return true
	}
}

// Violates tells whether err is a violation of the named constraint.
func Violates(err error, constraint string) bool {
	e, ok := errors.AsType[*pgconn.PgError](err)
	return ok && e.ConstraintName == constraint
}
