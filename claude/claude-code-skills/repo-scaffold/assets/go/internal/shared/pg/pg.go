// Package pg holds what every repository needs from PostgreSQL.
package pg

import (
	"context"
	"errors"
	"fmt"
	"strings"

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
	if err := pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error { return work(db.New(tx)) }); err != nil {
		return fmt.Errorf("transaction: %w", err)
	}
	return nil
}

// Violates tells whether err is a violation of the named constraint.
func Violates(err error, constraint string) bool {
	e, ok := errors.AsType[*pgconn.PgError](err)
	return ok && e.ConstraintName == constraint
}
