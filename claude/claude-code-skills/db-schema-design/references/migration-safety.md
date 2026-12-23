# Migration safety on a populated table

Read only in increment mode, when the target table already has rows. A
greenfield `0001_init.sql` needs none of this: an empty table locks for
microseconds, so the plain DDL in `SKILL.md` is the right call there.

Every step below that says "its own migration" or "the next migration" is
its own numbered file in `documentation/db/migrations/`
(`0004_add_bookings_room_fk.sql`, then `0005_validate_bookings_room_fk.sql`).
Each file starts with `SET search_path TO <db_schema>;`. A released file (main or a `v*` tag has it; one not
released yet is corrected in place) is never edited: a step that went wrong is undone by the next file.

On a table with rows and traffic, most one-step `ALTER TABLE` forms take an
`ACCESS EXCLUSIVE` lock, scan every row, or rewrite the table. Every query
behind that lock waits, so a "small" migration becomes an outage. Each row
below trades one blocking step for several short ones.

## Timeouts first

Every such migration file starts with, after its `SET search_path` line:

    SET lock_timeout = '5s';
    SET statement_timeout = '15min';

`lock_timeout` makes the migration fail fast instead of queueing behind a
long transaction and blocking everyone queued after it: a stalled migration
takes the application down, a failed one is run again.

## After a failure

A file that ran in a transaction leaves nothing behind: remove the cause and
run the migrations again. `CREATE INDEX CONCURRENTLY` is the exception. When it
fails — duplicate rows under a unique index, a lock timeout — its index stays
in the database unfinished, and a plain retry stops at its name or, with
`IF NOT EXISTS`, skips it and records the migration as done. So the project's
runner looks for unfinished indexes first and stops with the command
(`repo-scaffold/references/migrate-runner.md`); a person removes the cause,
runs `DROP INDEX CONCURRENTLY <db_schema>.<index>;` and starts the migrations
again. A project whose runner has no such check gets it before its first
index built this way.

Write the statement as `CREATE INDEX CONCURRENTLY IF NOT EXISTS`, one index
per file: when the runner is killed, PostgreSQL may still finish the index, and
without these words the retry stops at a healthy one.

## Safe sequences

| Change | Unsafe one step | Safe sequence | squawk rule |
|---|---|---|---|
| Add index | `CREATE INDEX` | `CREATE INDEX CONCURRENTLY IF NOT EXISTS`, in its own migration, outside a transaction | `require-concurrent-index-creation` |
| Add FK | `ADD CONSTRAINT … FOREIGN KEY` | `… NOT VALID`; `VALIDATE CONSTRAINT` in the next migration | `adding-foreign-key-constraint` |
| Add CHECK | `ADD CONSTRAINT … CHECK` | `… NOT VALID`; then `VALIDATE CONSTRAINT` | `constraint-missing-not-valid` |
| Add UNIQUE | `ADD CONSTRAINT … UNIQUE` | `CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS`; then `ADD CONSTRAINT … UNIQUE USING INDEX` | `disallowed-unique-constraint` |
| New NOT NULL column / set NOT NULL | `ADD COLUMN … NOT NULL`, `SET NOT NULL` | add nullable → backfill in batches → `CHECK (c IS NOT NULL) NOT VALID` → `VALIDATE` → `SET NOT NULL` (PG ≥ 12 skips the scan) → drop the CHECK | `adding-not-nullable-field` |
| Column with a volatile default | `ADD COLUMN … DEFAULT gen_random_uuid()` (rewrites the table) | add without default → backfill → `SET DEFAULT` | `adding-field-with-default` |
| Rename column / table | `RENAME` | expand/contract: add new → backfill and dual write → switch reads → drop old in a later release | `renaming-column`, `renaming-table` |
| Change column type | `ALTER COLUMN … TYPE` | new column + backfill + switch (a no-rewrite widening such as `varchar(n)` → `text` is fine) | `changing-column-type` |
| Drop column | `DROP COLUMN` while code reads it | stop reading it in code first; drop in a later migration | `ban-drop-column` |

`VALIDATE CONSTRAINT` scans existing rows under a lock that still allows
reads and writes, which is why it is split from the `ADD`. `CONCURRENTLY`
cannot run inside a transaction; when the migration tool wraps each file in
one, give the index its own file: the runner `repo-scaffold` wires applies
a file that contains `CONCURRENTLY` outside a transaction. Name that in the
report too, so the changelog row carries it.

## Record and lint

In the report, name which sequence this increment uses and whether each step
is reversible; the stamp writes it into the schema changelog row. Dropping or
renaming a column is `ломает` there, even when the sequence makes it safe for
the running code: other documents and the code cited the old name. A multi-step change spans several
migration files; list their file names in order. `schema.md` shows the
schema after the last of them.

When `squawk` is installed, run `squawk documentation/db/migrations/<NNNN>_<slug>.sql` on each new file and report its
findings in the stage close. Disable a rule only with the reason written in
the report (the changelog row carries it), so the next reader knows the lock was a decision and not an
oversight.
