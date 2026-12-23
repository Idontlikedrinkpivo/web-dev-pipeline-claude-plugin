// Package testdb gives a test a PostgreSQL database of its own, made by the project's migrations.
package testdb

import (
	"context"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
	"uuid"

	"example.com/service/internal/bootstrap"
	"example.com/service/internal/shared/pg"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

// prefix tells the databases of tests from all others; the plugin's search for leftovers knows it.
const prefix = "tmp_test_"

var dropAbandoned = sync.OnceFunc(drop) //nolint:gochecknoglobals // once per test program

// New creates tmp_test_<uuid> on the server of TEST_DATABASE_URL, runs the migrations and drops it after the test. Every
// test that needs the database calls it: tests then run in parallel and never see each other's rows.
func New(t *testing.T) *pgxpool.Pool {
	t.Helper()
	return Open(t, Address(t))
}

// Open makes one more pool to the same database: a second copy of the service in a test about two of them.
func Open(t *testing.T, address string) *pgxpool.Pool {
	t.Helper()
	pool, err := pg.Open(t.Context(), address)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(pool.Close)
	return pool
}

// Address is New without the pool.
func Address(t *testing.T) string {
	t.Helper()
	address := Empty(t)
	if err := bootstrap.Migrate(t.Context(), address, os.DirFS(Migrations(t))); err != nil {
		t.Fatal(err)
	}
	return address
}

// Empty is the address of a new database before any migration.
func Empty(t *testing.T) string {
	t.Helper()
	server := os.Getenv("TEST_DATABASE_URL")
	if why := refuse(server); why != "" {
		t.Fatal(why)
	}
	dropAbandoned()
	name := prefix + stamp(uuid.NewV7())
	if err := run(server, "CREATE DATABASE "+name); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		if err := run(server, "DROP DATABASE "+name+" WITH (FORCE)"); err != nil {
			t.Error(err)
		}
	})
	u, err := url.Parse(server)
	if err != nil {
		t.Fatal(err)
	}
	u.Path = "/" + name
	return u.String()
}

// Migrations finds the folder of the migrations from the folder of any package.
func Migrations(t *testing.T) string {
	t.Helper()
	dir, err := os.Getwd()
	if err != nil {
		t.Fatal(err)
	}
	for ; dir != filepath.Dir(dir); dir = filepath.Dir(dir) {
		found := filepath.Join(dir, "documentation", "db", "migrations")
		if _, err := os.Stat(found); err == nil {
			return found
		}
	}
	t.Fatal("no documentation/db/migrations above this package")
	return ""
}

// refuse says why tests must not run on this address: they would change the data of a stand.
func refuse(server string) string {
	cfg, err := pgx.ParseConfig(server)
	switch {
	case server == "" || err != nil:
		return "TEST_DATABASE_URL is not set or is not an address"
	case !strings.Contains(cfg.Database, "test"):
		return "the database of TEST_DATABASE_URL has no «test» in its name"
	case os.Getenv("CI") == "" && isStand(cfg):
		return "TEST_DATABASE_URL is the stand's DATABASE_URL, or that one cannot be read"
	default:
		return ""
	}
}

// isStand compares the server, the port and the name: one database has many addresses — localhost and 127.0.0.1, another login.
func isStand(test *pgx.ConnConfig) bool {
	address := os.Getenv("DATABASE_URL")
	if address == "" {
		return false
	}
	stand, err := pgx.ParseConfig(address)
	if err != nil {
		return true // nobody can say it is another database
	}
	return host(stand) == host(test) && stand.Port == test.Port && stand.Database == test.Database
}

func host(cfg *pgx.ConnConfig) string {
	if cfg.Host == "127.0.0.1" || cfg.Host == "::1" || cfg.Host == "0.0.0.0" {
		return "localhost"
	}
	return cfg.Host
}

func stamp(id uuid.UUID) string { return strings.ReplaceAll(id.String(), "-", "") }

// drop removes the databases of runs that were killed. A name begins with the time of its creation, so it sorts by age;
// what is younger than an hour may belong to a run that goes on now, between two connections.
func drop() {
	ctx, server := context.Background(), os.Getenv("TEST_DATABASE_URL")
	conn, err := pgx.Connect(ctx, server)
	if err != nil {
		return // the test that follows says it better
	}
	defer conn.Close(ctx)
	hourAgo := uuid.NewV7()
	ms := time.Now().Add(-time.Hour).UnixMilli()
	for i := range 6 {
		hourAgo[i] = byte(ms >> (40 - 8*i))
	}
	rows, err := conn.Query(ctx, "SELECT datname::text FROM pg_database WHERE starts_with(datname, $1) AND length(datname) = $2 AND datname < $3",
		prefix, len(prefix)+32, prefix+stamp(hourAgo))
	if err != nil {
		return
	}
	names, err := pgx.CollectRows(rows, pgx.RowTo[string])
	if err != nil {
		return
	}
	for _, name := range names {
		// no FORCE: a database that somebody is connected to is in use, however old, and the server refuses to drop it;
		// another run may be dropping it too
		_, _ = conn.Exec(ctx, "DROP DATABASE IF EXISTS "+pgx.Identifier{name}.Sanitize())
	}
}

func run(server, sql string) error {
	ctx := context.Background() // a cleanup runs after the test's own context has ended
	conn, err := pgx.Connect(ctx, server)
	if err != nil {
		return err
	}
	defer conn.Close(ctx)
	_, err = conn.Exec(ctx, sql)
	return err
}
