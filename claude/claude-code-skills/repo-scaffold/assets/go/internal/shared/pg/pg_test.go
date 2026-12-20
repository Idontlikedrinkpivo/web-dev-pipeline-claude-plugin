package pg_test

import (
	"context"
	"errors"
	"testing"

	"example.com/service/internal/shared/db"
	"example.com/service/internal/shared/pg"
	"example.com/service/internal/testdb"
	"github.com/jackc/pgx/v5/pgxpool"
)

func thingsOf(t *testing.T) *pgxpool.Pool {
	t.Helper()
	pool := testdb.Open(t, testdb.Empty(t))
	schema, err := pg.Schema(pool.Config().ConnConfig)
	if err != nil {
		t.Fatal(err)
	}
	for _, sql := range []string{
		"CREATE SCHEMA " + schema,
		"CREATE TABLE things (id int CONSTRAINT things_pkey PRIMARY KEY)",
	} {
		if _, err := pool.Exec(t.Context(), sql); err != nil {
			t.Fatal(err)
		}
	}
	return pool
}

func TestTransactionKeepsTheCauseAndGivesTheConnectionBack(t *testing.T) {
	pool, errWork := thingsOf(t), errors.New("no")
	work := func(ctx context.Context, fail error) error {
		return pg.InTx(ctx, pool, func(q *db.Queries) error {
			if _, err := q.Ping(ctx); err != nil {
				return err
			}
			return fail
		})
	}
	if err := work(t.Context(), errWork); !errors.Is(err, errWork) {
		t.Errorf("the cause is lost: %v", err)
	}
	if err := work(t.Context(), nil); err != nil {
		t.Error(err)
	}
	if busy := pool.Stat().AcquiredConns(); busy != 0 {
		t.Errorf("%d connections are not given back", busy)
	}
}

func TestViolatesNamesTheConstraint(t *testing.T) {
	_, err := thingsOf(t).Exec(t.Context(), "INSERT INTO things VALUES (1), (1)")
	if !pg.Violates(err, "things_pkey") || pg.Violates(err, "things_name") || pg.Violates(nil, "things_pkey") {
		t.Error(err)
	}
}

func TestAddressNamesOneSchema(t *testing.T) {
	for options, good := range map[string]bool{"?options=-csearch_path%3Dapp": true, "?options=-csearch_path%3Dapp,public": false, "": false} {
		pool, err := pg.Open(t.Context(), "postgres://nobody@127.0.0.1:1/none"+options)
		if (err == nil) != good {
			t.Errorf("%q: %v", options, err)
		}
		if pool != nil {
			pool.Close()
		}
	}
}
