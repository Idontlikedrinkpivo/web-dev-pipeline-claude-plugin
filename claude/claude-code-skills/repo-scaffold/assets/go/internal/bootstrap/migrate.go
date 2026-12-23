package bootstrap

import (
	"context"
	"errors"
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
	if err := refuseUnfinishedIndexes(ctx, conn, schema); err != nil {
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

// Every account sees who builds an index and who holds which lock, but not always which index it is: hence the table.
const unfinishedIndexes = `
	SELECT format('%I.%I', n.nspname, c.relname),
	       EXISTS (SELECT FROM pg_stat_progress_create_index p JOIN pg_locks l ON l.pid = p.pid
	               WHERE p.datname = current_database() AND l.relation = i.indrelid
	                 AND l.mode = 'ShareUpdateExclusiveLock' AND l.granted)
	FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid JOIN pg_namespace n ON n.oid = c.relnamespace
	WHERE n.nspname = $1 AND c.relkind = 'i' AND NOT i.indisvalid
	ORDER BY 1`

// refuseUnfinishedIndexes stops the run when a CREATE INDEX CONCURRENTLY that failed has left its index behind: a retry
// would stop at the name, or skip the index unbuilt. Dropping it is for a person, who first removes the cause.
func refuseUnfinishedIndexes(ctx context.Context, conn *pgx.Conn, schema string) error {
	rows, err := conn.Query(ctx, unfinishedIndexes, schema)
	if err != nil {
		return fmt.Errorf("look for unfinished indexes: %w", err)
	}
	found, err := pgx.CollectRows(rows, func(row pgx.CollectableRow) (error, error) {
		var name string
		var building bool
		if err := row.Scan(&name, &building); err != nil {
			return nil, fmt.Errorf("read an index: %w", err)
		}
		if building {
			return fmt.Errorf("index %s is not ready, and another session is building an index on its table now: "+
				"wait for it, then run the migrations again", name), nil
		}
		return fmt.Errorf("index %s is unfinished: its CREATE INDEX CONCURRENTLY failed. Remove the cause (the log of that run "+
			"names it: duplicate rows, a timeout), run DROP INDEX CONCURRENTLY %s; and then the migrations again", name, name), nil
	})
	if err != nil {
		return fmt.Errorf("look for unfinished indexes: %w", err)
	}
	return errors.Join(found...)
}
