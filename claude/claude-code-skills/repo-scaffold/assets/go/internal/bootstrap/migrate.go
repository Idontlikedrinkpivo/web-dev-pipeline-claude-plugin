package bootstrap

import (
	"context"
	"fmt"
	"io/fs"
	"strings"
	"time"

	"example.com/service/internal/shared/pg"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/jackc/tern/v2/migrate"
)

// Migrate runs the files that the database has not seen yet, by number, and records them in <schema>.schema_version.
func Migrate(ctx context.Context, url string, files fs.FS) error {
	// read as a pool's: the address is the service's too, and its pool_max_conns would be an unknown setting to a lone connection
	pool, err := pgxpool.ParseConfig(url)
	if err != nil {
		return fmt.Errorf("read the database address: %w", err)
	}
	cfg := pool.ConnConfig
	schema, err := pg.Schema(cfg)
	if err != nil {
		return fmt.Errorf("migrate: %w", err)
	}
	conn, err := pgx.ConnectConfig(ctx, cfg)
	if err != nil {
		return fmt.Errorf("connect: %w", err)
	}
	defer conn.Close(context.WithoutCancel(ctx))
	if err := lock(ctx, conn, schema); err != nil {
		return err
	}
	// the table of versions is made before the first file, so the schema has to be there already
	if _, err := conn.Exec(ctx, "CREATE SCHEMA IF NOT EXISTS "+pgx.Identifier{schema}.Sanitize()); err != nil {
		return fmt.Errorf("create the schema: %w", err)
	}
	m, err := migrate.NewMigratorEx(ctx, conn, schema+".schema_version", &migrate.MigratorOptions{})
	if err != nil {
		return fmt.Errorf("start the migrator: %w", err)
	}
	names, err := migrate.FindMigrations(files)
	if err != nil {
		return fmt.Errorf("find the migrations: %w", err)
	}
	for _, name := range names {
		sql, err := fs.ReadFile(files, name)
		if err != nil {
			return fmt.Errorf("read a migration: %w", err)
		}
		m.AppendMigration(name, outsideTransaction(string(sql)), "")
	}
	if err := m.Migrate(ctx); err != nil {
		return fmt.Errorf("migrate: %w", err)
	}
	return nil
}

// outsideTransaction marks a file with CONCURRENTLY: PostgreSQL refuses such an index inside a transaction.
func outsideTransaction(sql string) string {
	for line := range strings.Lines(sql) {
		code, _, _ := strings.Cut(line, "--")
		if strings.Contains(strings.ToUpper(code), "CONCURRENTLY") {
			return "---- tern: disable-tx ----\n" + sql
		}
	}
	return sql
}

// lock waits for its turn by short tries. A query that waits (pg_advisory_lock, tern's own lock) would be waited for by
// CREATE INDEX CONCURRENTLY of the copy that works, and PostgreSQL would stop one of them as a deadlock.
func lock(ctx context.Context, conn *pgx.Conn, schema string) error {
	tick := time.NewTicker(200 * time.Millisecond)
	defer tick.Stop()
	for {
		var ok bool
		if err := conn.QueryRow(ctx, "SELECT pg_try_advisory_lock(hashtext($1))", schema+".migrate").Scan(&ok); err != nil {
			return fmt.Errorf("lock the migrations: %w", err)
		}
		if ok {
			return nil
		}
		select {
		case <-ctx.Done():
			return fmt.Errorf("lock the migrations: %w", ctx.Err())
		case <-tick.C:
		}
	}
}
