# The migration runner: one run at a time, a stop at an unfinished index

Read this when wiring the migrate command (SKILL.md §4), or when an existing runner lacks one of the two protections.
In Go the skeleton has both (`assets/go/internal/bootstrap/migrate.go`). An existing runner gets the two functions and
keeps its own table of versions: under a new name the table is empty, and every file would be applied again.

Contents: What a run does · The tool's own lock · TypeScript · Python · What is easy to break.

## What a run does

Two replicas, or a job restarted while the first one still works, run the migrations at once. So each run:

1. **Takes its turn.** The first gets an advisory lock of the session, the rest wait, then find everything applied. The
   lock is asked for by short tries: a run that waits inside a query is itself waited for by `CREATE INDEX
   CONCURRENTLY` of the run that works, and PostgreSQL stops one of them as a deadlock. The end of the session gives the
   turn away, so a run that was killed locks nobody out.
2. **Looks for unfinished indexes** of the project's schema and stops at one. A `CREATE INDEX CONCURRENTLY` that failed
   (duplicate rows under a unique index, a lock timeout) leaves its index behind: a retry would stop at its name or,
   with `IF NOT EXISTS`, record a migration whose index does not work. The message names the index with its schema and
   gives the ready command `DROP INDEX CONCURRENTLY …;`. The runner never drops it: what happens in a working database is a
   person's decision, and the cause has to go first. An index that another session is building looks the same in the
   catalog; the query tells them apart by the build in progress on the same table, and the message then says to wait.
3. **Creates the schema, then the table of versions**, and applies what is missing, a file with `CONCURRENTLY` outside a
   transaction.

## The tool's own lock

A tool that lets one run work at a time keeps its own lock; a second one beside it only adds a way to wait for
each other. Step 2 is needed all the same, before the tool starts: a lock says nothing about indexes.

| Tool | Its lock |
|---|---|
| a plain runner, Alembic, Django, Drizzle's `migrate()` | none — take the turn as below |
| Flyway | has one; with `CONCURRENTLY` in the files set `flyway.postgresql.transactional.lock=false`, or the run hangs |
| Liquibase | the table `DATABASECHANGELOGLOCK`; after a killed run it stays locked until `liquibase release-locks` |
| EF Core 9 and later | has one for `database update`, a bundle and `Migrate()`; a generated SQL script has none |

Another tool or version: its documentation, then the test of simultaneous runs below, with a `CONCURRENTLY` file in it.

## TypeScript

`src/bootstrap/migrations.ts`, with `pg` as the driver. The names follow the architecture's tree.

```typescript
import { readdir, readFile } from "node:fs/promises"
import path from "node:path"
import { setTimeout as sleep } from "node:timers/promises"

import { Client, escapeIdentifier } from "pg"

/** Runs the files the database has not seen yet, in name order, and records them in <schema>.schema_migrations. */
export async function runMigrations(databaseUrl: string, folder: string): Promise<string[]> {
  const db = new Client({ connectionString: databaseUrl })
  db.on("error", () => undefined) // a connection lost between two queries: the next query reports it
  await db.connect()
  try {
    const schema = await schemaOf(db)
    await takeTurn(db, schema)
    await refuseUnfinishedIndexes(db, schema)
    const table = `${escapeIdentifier(schema)}.schema_migrations`
    // the table of versions is made before the first file, so the schema has to be there already
    await db.query(`CREATE SCHEMA IF NOT EXISTS ${escapeIdentifier(schema)}`)
    await db.query(`CREATE TABLE IF NOT EXISTS ${table} (name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())`)
    const { rows } = await db.query<{ name: string }>(`SELECT name FROM ${table}`)
    const applied = new Set(rows.map((row) => row.name))
    const waiting = (await readdir(folder)).filter((name) => /^\d{4}_.+\.sql$/.test(name) && !applied.has(name)).sort()
    for (const name of waiting) {
      await apply(db, await readFile(path.join(folder, name), "utf8"), () =>
        db.query(`INSERT INTO ${table} (name) VALUES ($1)`, [name]),
      )
    }
    return waiting
  } finally {
    await db.end() // the session's end gives the turn to the next copy
  }
}

/** The schema of the service, from the address: options=-csearch_path%3D<schema>. */
async function schemaOf(db: Client): Promise<string> {
  const { rows } = await db.query<{ search_path: string }>("SHOW search_path")
  const schema = rows[0]?.search_path ?? ""
  if (!/^[a-z_][a-z0-9_]*$/.test(schema)) {
    throw new Error("the database address must name one schema (options=-csearch_path%3D<schema>): the tables would go to public")
  }
  return schema
}

/**
 * Waits for its turn by short tries. A query that waits (pg_advisory_lock) would be waited for by CREATE INDEX
 * CONCURRENTLY of the copy that works, and PostgreSQL would stop one of them as a deadlock.
 */
async function takeTurn(db: Client, schema: string): Promise<void> {
  for (;;) {
    const { rows } = await db.query<{ ok: boolean }>("SELECT pg_try_advisory_lock(hashtext($1)) AS ok", [`${schema}.migrate`])
    if (rows[0]?.ok === true) return
    await sleep(200)
  }
}

/** CREATE INDEX CONCURRENTLY that failed leaves its index behind: a retry would stop at the name, or skip it unbuilt. */
async function refuseUnfinishedIndexes(db: Client, schema: string): Promise<void> {
  const { rows } = await db.query<{ name: string; building: boolean }>(UNFINISHED_INDEXES, [schema])
  if (rows.length === 0) return
  throw new Error(
    rows
      .map(({ name, building }) =>
        building
          ? `index ${name} is not ready, and another session is building an index on its table now: wait for it, then run the migrations again`
          : `index ${name} is unfinished: its CREATE INDEX CONCURRENTLY failed. Remove the cause (the log of that run names it: ` +
            `duplicate rows, a timeout), run DROP INDEX CONCURRENTLY ${name}; and then the migrations again`,
      )
      .join("; "),
  )
}

// Every account sees who builds an index and who holds which lock, but not always which index it is: hence the table.
const UNFINISHED_INDEXES = `
  SELECT format('%I.%I', n.nspname, c.relname) AS name,
         EXISTS (SELECT FROM pg_stat_progress_create_index p JOIN pg_locks l ON l.pid = p.pid
                 WHERE p.datname = current_database() AND l.relation = i.indrelid
                   AND l.mode = 'ShareUpdateExclusiveLock' AND l.granted) AS building
  FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE n.nspname = $1 AND c.relkind = 'i' AND NOT i.indisvalid
  ORDER BY name`

/** One file and its record. RESET ALL: the next file does not inherit the timeouts and the search_path of this one. */
async function apply(db: Client, sql: string, record: () => Promise<unknown>): Promise<void> {
  if (/\bCONCURRENTLY\b/i.test(sql.replace(/--.*/g, ""))) {
    // outside a transaction, and one by one: several statements in one query are a transaction too
    for (const statement of statements(sql)) await db.query(statement)
    await db.query("RESET ALL")
    await record()
    return
  }
  await db.query("BEGIN") // a failure ends the session, and PostgreSQL rolls the file back
  await db.query(sql)
  await db.query("RESET ALL")
  await record()
  await db.query("COMMIT")
}

/** Cuts at the semicolons that are not inside a comment, a quoted text or a $tag$ body. */
function statements(sql: string): string[] {
  const token = /--.*|\/\*[\s\S]*?\*\/|'[^']*'|"[^"]*"|\$(\w*)\$[\s\S]*?\$\1\$|;/g
  const ends = [...sql.matchAll(token)].filter(([text]) => text === ";").map((match) => match.index)
  return [...ends, sql.length].map((end, i) => sql.slice(i === 0 ? 0 : (ends[i - 1] ?? 0) + 1, end))
}
```

`src/migrate.ts` — the entry the image runs; `pino` becomes a dependency of the backend's own:

```typescript
import pino from "pino"

import { runMigrations } from "./bootstrap/migrations.js"
import { ENV_SCHEMA } from "./shared/providers/env-schema.js"

// the same lines as the service's (bootstrap/server.ts); only the two variables this container is given
const log = pino({
  level: ENV_SCHEMA.LOG_LEVEL.parse.parse(process.env["LOG_LEVEL"] ?? ENV_SCHEMA.LOG_LEVEL.default),
  base: { logger: "<project>.migrate" },
  timestamp: () => `,"time":"${new Date().toISOString()}"`,
  formatters: { level: (label) => ({ level: label }) },
  // a duplicate's values come in `detail`, and they may be personal data
  serializers: { err: (err: Error) => ({ ...pino.stdSerializers.err(err), detail: undefined }) },
})
try {
  const applied = await runMigrations(ENV_SCHEMA.DATABASE_URL.parse.parse(process.env["DATABASE_URL"]), "documentation/db/migrations")
  log.info({ applied }, "database is up to date")
} catch (err) {
  log.error({ err }, "migration failed")
  process.exitCode = 1
}
```

`tests/bootstrap/migrations.test.ts`; `testServer()` is the project's database helper, which refuses an address that is
not a test one (`vitest` → rule 11):

```typescript
import { randomUUID } from "node:crypto"
import { mkdtemp, rm, writeFile } from "node:fs/promises"
import { tmpdir } from "node:os"
import path from "node:path"

import { Client } from "pg"
import { afterEach, beforeEach, expect, it } from "vitest"

import { runMigrations } from "../../src/bootstrap/migrations.js"
import { testServer } from "../support/database.js" // TEST_DATABASE_URL, refused when it is not a test database

const LIMITS = "SET search_path TO app;\nSET lock_timeout = '5s';\nSET statement_timeout = '15min';\n"
let server: Client, db: Client, address: string, folder: string

beforeEach(async () => {
  const name = `tmp_test_${randomUUID().replaceAll("-", "")}`
  const url = new URL(testServer())
  server = new Client({ connectionString: url.href })
  await server.connect()
  await server.query(`CREATE DATABASE ${name}`)
  url.pathname = `/${name}`
  url.search = "?options=-csearch_path%3Dapp"
  address = url.href
  db = new Client({ connectionString: address })
  await db.connect()
  folder = await mkdtemp(path.join(tmpdir(), "migrations-"))
  await file("0001_init.sql", "CREATE SCHEMA IF NOT EXISTS app;\nSET search_path TO app;\nCREATE TABLE things (id int, name text);")
})

afterEach(async () => {
  await db.end()
  await server.query(`DROP DATABASE ${new URL(address).pathname.slice(1)} WITH (FORCE)`)
  await server.end()
  await rm(folder, { recursive: true })
})

const file = (name: string, sql: string): Promise<void> => writeFile(path.join(folder, name), sql)
const recorded = async (): Promise<string[]> =>
  (await db.query<{ name: string }>("SELECT name FROM app.schema_migrations ORDER BY name")).rows.map((row) => row.name)

it("lets several copies migrate an empty database at once", async () => {
  await file("0002_index.sql", `-- one at a time; not in a transaction\n${LIMITS}CREATE INDEX CONCURRENTLY IF NOT EXISTS things_name ON things (name);`)
  await file("0003_check.sql", `${LIMITS}ALTER TABLE things ADD CONSTRAINT things_name_set CHECK (name <> '') NOT VALID;`)

  const runs = await Promise.all([1, 2, 3].map(() => runMigrations(address, folder)))

  const files = ["0001_init.sql", "0002_index.sql", "0003_check.sql"]
  expect(runs.flat().sort()).toEqual(files) // each file once, whichever copy ran it
  expect(await recorded()).toEqual(files)
  expect((await db.query("SELECT FROM pg_indexes WHERE schemaname = 'app' AND indexname = 'things_name'")).rowCount).toBe(1)
})

it("stops at an unfinished index until a person has dropped it", async () => {
  await runMigrations(address, folder)
  await db.query("INSERT INTO app.things VALUES (1, 'twin'), (2, 'twin')")
  await file("0002_index.sql", `${LIMITS}CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS things_name_key ON things (name);`)
  await expect(runMigrations(address, folder)).rejects.toThrow("could not create unique index")

  const command = "DROP INDEX CONCURRENTLY app.things_name_key;"
  await expect(runMigrations(address, folder)).rejects.toThrow(command)
  expect(await recorded()).toEqual(["0001_init.sql"])

  await db.query("DELETE FROM app.things WHERE id = 2")
  await db.query(command)
  expect(await runMigrations(address, folder)).toEqual(["0002_index.sql"])
})
```

## Python

`<package>/bootstrap/migrations.py`:

```python
"""What Alembic does not do by itself: one run at a time, a stop at an unfinished index, a SQL file as a revision."""

import re
import time
from contextlib import nullcontext
from pathlib import Path

from alembic import op
from sqlalchemy import Connection, text

MIGRATIONS = Path("documentation/db/migrations")  # from the repository's root; the same path in the image

# Every account sees who builds an index and who holds which lock, but not always which index it is: hence the table.
_UNFINISHED_INDEXES = text("""
    SELECT format('%I.%I', n.nspname, c.relname) AS name,
           EXISTS (SELECT FROM pg_stat_progress_create_index p JOIN pg_locks l ON l.pid = p.pid
                   WHERE p.datname = current_database() AND l.relation = i.indrelid
                     AND l.mode = 'ShareUpdateExclusiveLock' AND l.granted) AS building
    FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = :schema AND c.relkind = 'i' AND NOT i.indisvalid
    ORDER BY name""")


def take_turn(connection: Connection, schema: str) -> None:
    """Wait for the turn by short tries; the end of the session gives it to the next copy.

    A query that waits (pg_advisory_lock) would be waited for by CREATE INDEX CONCURRENTLY of the copy that works, and
    PostgreSQL would stop one of them as a deadlock.
    """
    query = text("SELECT pg_try_advisory_lock(hashtext(:key))")
    while True:
        mine = connection.scalar(query, {"key": f"{schema}.migrate"})
        connection.commit()  # the lock is the session's and stays
        if mine:
            return
        time.sleep(0.2)


def refuse_unfinished_indexes(connection: Connection, schema: str) -> None:
    """CREATE INDEX CONCURRENTLY that failed leaves its index behind: a retry would stop at the name, or skip it."""
    found = connection.execute(_UNFINISHED_INDEXES, {"schema": schema}).all()
    connection.commit()
    if found:
        raise RuntimeError("; ".join(
            f"index {name} is not ready, and another session is building an index on its table now: "
            "wait for it, then run the migrations again"
            if building else
            f"index {name} is unfinished: its CREATE INDEX CONCURRENTLY failed. Remove the cause (the log of that run "
            f"names it: duplicate rows, a timeout), run DROP INDEX CONCURRENTLY {name}; and then the migrations again"
            for name, building in found
        ))


def run_file(name: str) -> None:
    """The body of a revision's upgrade(): the statements of one file, one by one, as asyncpg takes them."""
    sql = (MIGRATIONS / name).read_text(encoding="utf-8")
    concurrently = re.search(r"\bCONCURRENTLY\b", re.sub(r"--.*", "", sql), re.IGNORECASE)
    with op.get_context().autocommit_block() if concurrently else nullcontext():
        for statement in _statements(sql):
            op.execute(text(statement.replace(":", r"\:")))  # «:name» in a file is not a parameter
        op.execute("RESET ALL")  # the next file does not inherit the timeouts of this one


def _statements(sql: str) -> list[str]:
    """Cut at the semicolons that are not inside a comment, a quoted text or a $tag$ body."""
    token = re.compile(r"""--[^\n]*|/\*.*?\*/|'[^']*'|"[^"]*"|\$(\w*)\$.*?\$\1\$|;""", re.DOTALL)
    ends = [match.start() for match in token.finditer(sql) if match[0] == ";"]
    parts = [sql[start:end] for start, end in zip([0, *(end + 1 for end in ends)], [*ends, len(sql)], strict=True)]
    return [part for part in parts if re.sub(r"--[^\n]*|/\*.*?\*/", "", part, flags=re.DOTALL).strip()]
```

The part of `env.py` that runs online (the async engine; with a sync one `run` is the same):

```python
from <package>.bootstrap.migrations import refuse_unfinished_indexes, take_turn

SCHEMA = "<schema>"


def run(connection: Connection) -> None:
    take_turn(connection, SCHEMA)
    refuse_unfinished_indexes(connection, SCHEMA)
    # the table of versions is made before the first revision, so the schema has to be there already
    connection.exec_driver_sql(f'CREATE SCHEMA IF NOT EXISTS "{SCHEMA}"')
    connection.commit()  # every query above configure() ends with it: see below
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        version_table_schema=SCHEMA,
        transaction_per_migration=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_online() -> None:
    engine = create_async_engine(os.environ["DATABASE_URL"], poolclass=NullPool)
    async with engine.connect() as connection:
        await connection.run_sync(run)
    await engine.dispose()
```

A revision is its number and one call; `downgrade()` — `fastapi-sqlalchemy` → Migrations:

```python
"""0002_index"""

from <package>.bootstrap.migrations import run_file

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    run_file("0002_index.sql")
```

`tests/integration/test_migrations.py`, beside the `conftest.py` of `pytest-patterns`, comes with the first migration file. A `conftest.py`
written before the fixture `no_leftover_databases` gets it, with its imports, from `pytest-patterns/references/conftest-template.py`
in the same commit. The test starts the project's own
command as processes, because an async `env.py` calls `asyncio.run`:

```python
"""Two copies of the service start together, and both run `alembic upgrade head` on an empty database."""

import os
import re
import subprocess
from collections.abc import AsyncIterator
from pathlib import Path
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import make_url, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine
from sqlalchemy.pool import NullPool

from tests.conftest import MIGRATE_COMMAND, PROJECT_SCHEMA, TEST_DATABASE_URL, _refuse_unsafe_test_database

LAST = max(file.name[:4] for file in Path("documentation/db/migrations").glob("*.sql"))


@pytest_asyncio.fixture
async def empty(no_leftover_databases: None) -> AsyncIterator[AsyncConnection]:
    """An autocommit connection to a database of its own: the session's schema is migrated already."""
    _refuse_unsafe_test_database()
    name = f"tmp_test_{uuid4().hex}"
    server = create_async_engine(TEST_DATABASE_URL, isolation_level="AUTOCOMMIT", poolclass=NullPool)
    own = create_async_engine(make_url(TEST_DATABASE_URL).set(database=name), isolation_level="AUTOCOMMIT", poolclass=NullPool)
    async with server.connect() as admin:
        await admin.execute(text(f"CREATE DATABASE {name}"))
        try:
            async with own.connect() as connection:
                yield connection
        finally:
            await admin.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))


def start(connection: AsyncConnection) -> subprocess.Popen[str]:
    address = connection.engine.url.render_as_string(hide_password=False)
    return subprocess.Popen(MIGRATE_COMMAND, env={**os.environ, "DATABASE_URL": address}, stderr=subprocess.PIPE, text=True)


async def test_several_copies_migrate_an_empty_database_at_once(empty: AsyncConnection) -> None:
    runs = [start(empty) for _ in range(3)]
    errors = [run.communicate(timeout=120)[1] for run in runs]
    assert [run.returncode for run in runs] == [0, 0, 0], errors
    assert (await empty.scalars(text(f"SELECT version_num FROM {PROJECT_SCHEMA}.alembic_version"))).all() == [LAST]
    tables = "SELECT count(*) FROM pg_tables WHERE schemaname = :schema AND tablename <> 'alembic_version'"
    assert await empty.scalar(text(tables), {"schema": PROJECT_SCHEMA})


async def test_an_unfinished_index_stops_the_run_until_a_person_has_dropped_it(empty: AsyncConnection) -> None:
    assert start(empty).wait(timeout=120) == 0
    await empty.execute(text(f"CREATE TABLE {PROJECT_SCHEMA}.twins AS SELECT 1 AS n FROM generate_series(1, 2)"))
    with pytest.raises(IntegrityError):
        await empty.execute(text(f"CREATE UNIQUE INDEX CONCURRENTLY twins_n_key ON {PROJECT_SCHEMA}.twins (n)"))

    stopped = start(empty)
    error = stopped.communicate(timeout=120)[1]
    command = re.search(r"DROP INDEX CONCURRENTLY \S+\.twins_n_key;", error)
    assert command, error
    assert stopped.returncode != 0

    await empty.execute(text(command[0]))
    assert start(empty).wait(timeout=120) == 0
```

## What is easy to break

- **`connection.commit()` in `env.py`.** SQLAlchemy opens a transaction with the first query. If one is open when
  `context.configure()` is called, Alembic takes it for the caller's and commits nothing: the command exits with 0, and
  the database has neither the tables nor the version. So every query above `configure()` is followed by a commit; the
  lock belongs to the session and stays.
- **The connection stays one** from the lock to the end of the run: a pool may give the next query another session, and
  the lock is not there. Hence `Client` and not `Pool`, `NullPool` and one `connect()`. For the same reason the
  address leads to PostgreSQL itself, not to a pooler in transaction mode.
- **The cut into statements** knows comments, quotes and `$tag$` bodies, not a function body written as `BEGIN ATOMIC …
  END`: write it with `$$`. Nor a backslash before a quote (`E'it\'s'`): double the quote, `'it''s'`.
- **asyncpg takes no `options` in the address**: `connect()` refuses the argument. The files set the schema themselves
  (`SET search_path`), and Alembic's table has `version_table_schema`.
- **The test proves the protection only with a `CONCURRENTLY` file** among the migrations, as in the TypeScript test. The
  Python one runs the project's files, so it does so from the first such file on.

Checked on PostgreSQL 16 and 18 with pg 8.23, Alembic 1.20, SQLAlchemy 2.1, asyncpg 0.32 and psycopg 3.3.
