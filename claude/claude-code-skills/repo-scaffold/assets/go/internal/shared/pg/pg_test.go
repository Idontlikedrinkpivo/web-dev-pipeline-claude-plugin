package pg_test

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"testing"
	"time"

	"example.com/service/internal/shared/db"
	"example.com/service/internal/shared/pg"
	"example.com/service/internal/testdb"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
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
		"CREATE TABLE things (id int CONSTRAINT things_pkey PRIMARY KEY, n int NOT NULL DEFAULT 0)",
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

// count reads one number, outside any transaction of the test.
func count(t *testing.T, pool *pgxpool.Pool, sql string) (n int) {
	t.Helper()
	if err := pool.QueryRow(t.Context(), sql).Scan(&n); err != nil {
		t.Fatal(err)
	}
	return n
}

func TestTransactionStoresAllTheWritesOrNone(t *testing.T) {
	pool, errWork := thingsOf(t), errors.New("no")
	write := func(then func() error) error {
		return pg.InTxSQL(t.Context(), pool, func(tx pgx.Tx) error {
			if _, err := tx.Exec(t.Context(), "INSERT INTO things (id) VALUES (1), (2)"); err != nil {
				return err
			}
			return then()
		})
	}
	if err := write(func() error { return errWork }); !errors.Is(err, errWork) {
		t.Fatal(err)
	}
	if n := count(t, pool, "SELECT count(*) FROM things"); n != 0 {
		t.Errorf("an error leaves %d rows", n)
	}
	func() {
		defer func() { _ = recover() }()
		_ = write(func() error { panic("stop") })
	}()
	if n := count(t, pool, "SELECT count(*) FROM things"); n != 0 {
		t.Errorf("a panic leaves %d rows", n)
	}
	if err := write(func() error { return nil }); err != nil {
		t.Fatal(err)
	}
	if n := count(t, pool, "SELECT count(*) FROM things"); n != 2 {
		t.Errorf("%d rows are stored, not 2", n)
	}
}

// together runs two use cases at once, each through Rerun, and holds their first attempts until both have done their
// first half: so they meet for certain. Each attempt that follows goes straight on.
func together(t *testing.T, pool *pgxpool.Pool, first, second func(tx pgx.Tx, meet func()) error) {
	t.Helper()
	var met, done sync.WaitGroup
	met.Add(2)
	for _, work := range []func(pgx.Tx, func()) error{first, second} {
		done.Go(func() {
			meet := sync.OnceFunc(func() { met.Done(); met.Wait() })
			err := pg.Rerun(t.Context(), func() error {
				return pg.InTxSQL(t.Context(), pool, func(tx pgx.Tx) error { return work(tx, meet) })
			})
			if err != nil {
				t.Error(err)
			}
		})
	}
	done.Wait()
}

func TestRerunAfterADeadlock(t *testing.T) {
	pool := thingsOf(t)
	if _, err := pool.Exec(t.Context(), "INSERT INTO things (id) VALUES (1), (2)"); err != nil {
		t.Fatal(err)
	}
	add := func(one, other int) func(pgx.Tx, func()) error {
		return func(tx pgx.Tx, meet func()) error {
			if _, err := tx.Exec(t.Context(), "UPDATE things SET n = n + 1 WHERE id = $1", one); err != nil {
				return err
			}
			meet()
			_, err := tx.Exec(t.Context(), "UPDATE things SET n = n + 1 WHERE id = $1", other)
			return err
		}
	}
	together(t, pool, add(1, 2), add(2, 1))
	if n := count(t, pool, "SELECT sum(n)::int FROM things"); n != 4 {
		t.Errorf("two writes of two rows gave %d, not 4", n)
	}
}

func TestRerunReadsAndDecidesAnew(t *testing.T) {
	pool := thingsOf(t)
	if _, err := pool.Exec(t.Context(), "INSERT INTO things (id) VALUES (1)"); err != nil {
		t.Fatal(err)
	}
	add := func(tx pgx.Tx, meet func()) error { // the number is decided by the program, from what it has read
		var n int
		if _, err := tx.Exec(t.Context(), "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"); err != nil {
			return err
		}
		if err := tx.QueryRow(t.Context(), "SELECT n FROM things WHERE id = 1").Scan(&n); err != nil {
			return err
		}
		meet()
		_, err := tx.Exec(t.Context(), "UPDATE things SET n = $1 WHERE id = 1", n+1)
		return err
	}
	together(t, pool, add, add)
	if n := count(t, pool, "SELECT n FROM things"); n != 2 {
		t.Errorf("two additions gave %d, not 2", n)
	}
}

// refused is a driver's error as a repository passes it up.
func refused(code string) error { return fmt.Errorf("update: %w", &pgconn.PgError{Code: code}) }

func TestRerunOnlyWhatLostToAnotherTransaction(t *testing.T) {
	other := errors.New("no")
	for name, c := range map[string]struct {
		errs []error // of the attempts, in turn
		want error
		runs int
	}{
		"done":                  {[]error{nil}, nil, 1},
		"another error":         {[]error{other}, other, 1},
		"a unique violation":    {[]error{refused("23505")}, nil, 1},
		"serialization, passes": {[]error{refused("40001"), nil}, nil, 2},
		"deadlock, passes":      {[]error{refused("40P01"), refused("40P01"), nil}, nil, 3},
		"all attempts lost":     {[]error{refused("40001"), refused("40001"), refused("40001"), nil}, pg.ErrConflict, 3},
	} {
		runs := 0
		err := pg.Rerun(t.Context(), func() error { runs++; return c.errs[runs-1] })
		want := c.want
		if want == nil {
			want = c.errs[runs-1]
		}
		if runs != c.runs || !errors.Is(err, want) || !errors.Is(err, c.errs[runs-1]) {
			t.Errorf("%s: %d runs, %v", name, runs, err)
		}
	}
}

func TestRerunStopsWhenTheTimeIsOut(t *testing.T) {
	cancelled, cancel := context.WithCancel(t.Context())
	defer cancel()
	short, stop := context.WithTimeout(t.Context(), time.Millisecond)
	defer stop()
	for name, ctx := range map[string]context.Context{"cancelled": cancelled, "no time for a pause": short} {
		runs := 0
		err := pg.Rerun(ctx, func() error { runs++; cancel(); return refused("40001") })
		if runs != 1 || !errors.Is(err, pg.ErrConflict) {
			t.Errorf("%s: %d runs, %v", name, runs, err)
		}
	}
}

func TestNoRerunTellsThatTheOutcomeIsUnknown(t *testing.T) {
	unknown, other := errors.New("check before you repeat"), errors.New("no")
	for name, c := range map[string]struct {
		err  error
		lost bool
	}{
		"done":          {nil, false},
		"another error": {other, false},
		"serialization": {refused("40001"), true},
		"deadlock":      {refused("40P01"), true},
		"out of time":   {fmt.Errorf("charge: %w", context.DeadlineExceeded), true},
	} {
		runs := 0
		err := pg.NoRerun(func() error { runs++; return c.err }, unknown)
		if runs != 1 || errors.Is(err, unknown) != c.lost || !errors.Is(err, c.err) || errors.Is(err, pg.ErrConflict) {
			t.Errorf("%s: %d runs, %v", name, runs, err)
		}
	}
}

func TestNoRerunKnowsTheDriversTimeLimit(t *testing.T) {
	pool, unknown := thingsOf(t), errors.New("check before you repeat")
	ctx, cancel := context.WithTimeout(t.Context(), 200*time.Millisecond)
	defer cancel()
	err := pg.NoRerun(func() error {
		return pg.InTxSQL(ctx, pool, func(tx pgx.Tx) error {
			_, err := tx.Exec(ctx, "SELECT pg_sleep(5)")
			return err
		})
	}, unknown)
	if !errors.Is(err, unknown) || !errors.Is(err, context.DeadlineExceeded) {
		t.Error(err)
	}
}
