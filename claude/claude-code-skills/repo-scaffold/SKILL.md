---
name: repo-scaffold
description: >-
  Turns the architecture's file tree and stack into an empty runnable repo with linters and quality gates. Use for
  «каркас репозитория», «создай каркас проекта», «скелет проекта». Not business code or CI.
---

# Repository Scaffold

Turn the architecture foundation's **tree + stack** into files on disk
and write `documentation/project-map/project-map.md` — one page that points at the
docs and how to run. Stop when an empty app starts, answers its service
endpoints (`/health/live`, `/health/ready`, `/metrics`) and stops cleanly
on SIGTERM, the boundary linter is green, and the map exists. Do not write
domain or application logic.

## Not for

- Choosing or re-opening the stack — that was decided in architecture
- Entities, use cases, controllers that implement OpenAPI, UI
- Production CI/CD, Kubernetes, a secrets manager
- The two stands (test with mocked externals, dev) and the release kit for
  prod — this skill's compose, if any, is a single dev-shaped convenience
  file; `deploy-topology`, the next stage, grows it into the two stands, and
  builds the kit at the end
- Rewriting a repo that already has application code — see the
  Already-a-repo gate below

## Input

Resolve `<repo-root>` via `git rev-parse --show-toplevel` (cwd if not a
git repo). Write application files there. The one documentation file
this skill writes is `documentation/project-map/project-map.md` (section 6).

The architecture is three documents in `documentation/architecture/`.
This skill reads the foundation, `architecture.md`; the domain model
(`domain.md`) and the scenarios documents (`scenarios/<area>/<group>.md`)
hold no folders or lint rules it needs.

| Required | Source |
|---|---|
| Stack | Foundation §1 Стек — language, HTTP framework. Local run — §5 «Локальный запуск». Boundary linter — §6 |
| Database | `documentation/db/schema.md` «Решения по базе», first line — the DBMS and its major, when the system stores data |
| File tree | Foundation §5 — real area and file names, not `<area>` |
| Import-direction table + lint rule table | Foundation §6 |
| Composition-root pattern | Foundation §4 Сборка, matching the chosen framework |

| Optional | Source |
|---|---|
| Migration files | `documentation/db/migrations/*.sql` from `db-schema-design` (`0001_init.sql` first) |
| Variable names | Foundation §4 «Конфигурация» — names only, never values |
| Entity file names | Domain model `documentation/architecture/domain.md` — the path in each entity heading; read it only when a stub or a lint path needs an entity file name |

If §1 Стек or the tree is missing, stop and say what is missing. Do
not invent a stack or a different folder layout (no Nx or generic
starter): the next stages build on exactly the tree architecture drew.

**Already-a-repo gate.** If `src/`, `internal/`, or a lockfile already
contains application modules (not just this skill's empty stubs), do
**not** rewrite the tree. If the user asked for a project map, go to
section 6, commit it (section 7) and stop. If a foundation changelog row's «Кого затрагивает»
cell names `repo-scaffold`, go to "Increment mode". Otherwise stop and
tell the user, in Russian: «В репозитории уже есть код приложения — каркас
его перезапишет. Назовите папку для нового сервиса или остановимся.» When the user names a path
(`services/billing/`), scaffold there as if it were an empty repo: that
directory is the root for this run, and nothing outside it is touched.

## Increment mode

Trigger: a foundation changelog row names this skill in «Кого
затрагивает» and the repo already has application code. The pipeline
sends an architecture change here when the tree or the stack moved; without this mode a new area
would get neither folders nor a lint contract.

- Diff the new §5 against the disk. Create only the folders and stubs §5
  names and the disk lacks.
- Add each new area or layer to the boundary lint (a new `layers`
  contract, a new go-arch-lint component, a new ArchUnit / NetArchTest
  rule). Do not rewrite existing rules.
- Touch nothing else except the manifest (a dependency the new §1 Стек
  names), the config schema (new entries only, then env:doc re-renders `.env.example`), and
  `documentation/project-map/project-map.md`.
- A §5 change that renames, moves, or deletes an existing folder is not
  scaffold work — it moves live code. Stop and name `plan`.
- Run the Quality gate (lint with the canary, the service check), then section 7.
  Commit and Closing.

## Progress file

Before section 1, create `documentation/plans/<version>/progress-scaffold.md`
per `pipeline` → `references/progress-files.md` — sections 1–7 below as rows, `⏳ ждёт`.
Set each row `🔄 в работе` → `✅ готово` as you go; the «Состояние:» line under the
table names the section that runs and the quality gate (its time is stamped by
`progress_link.py`). Then, and after each section, paste in the
chat the one line `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/progress_link.py" documentation/plans/<version>/progress-scaffold.md`
prints (`--desktop` when the session has the built-in browser), as it is
— never a link written by hand. Installing the
tooling and running the first lint and tests take minutes.

## 1. Folders

Create every directory in foundation §5 with its real name. Do not add
`utils/`, `helpers/`, `common/`, or extra `shared/` when the tree
omitted it.

One stub per package so the tree is real on disk (the stack's
`__init__.py`, `.gitkeep`, or empty `.csproj`). Do not create
placeholder entity or use-case files "for later" — those names appear
when business code is written, not now.

## 2. Manifest and tooling

Read `references/stack-files.md` for the chosen stack only (Go with the skeleton's libraries is ready: a script lays the files, and
`references/stack-go.md` leads through sections 1–6; another Go set — the stack file). Install the
minimum: language toolchain, HTTP framework, DB driver, test runner,
boundary linter named in §6, the dead-code detector (`knip` /
`vulture`), and the quality gates — the code linter with its thresholds,
types over tests, duplicates, test hygiene, the backend's contract test
against `documentation/api/openapi.yaml`, and the coverage threshold in the
test tool's config (`references/quality-gates.md`) — for every part of the
repository, the frontend included.

Both files, and this one, take code and rule sets from the language and
library skills (`typescript`, `react`, `vitest`, `fastapi`, …). A name or
a path `<skill>/references/…` there is a file under
`${CLAUDE_SKILL_DIR}/..`: read it, do not call the `Skill` tool for it —
these skills are not in its list. A config written from memory instead
lacks the rules the later stages count on.

Pin versions in the lockfile. Install the majors §1 Стек names; a
lockfile that resolves a different major is a stop, not a silent
upgrade, because the lint rules target those majors. Do not add
ORMs, queues, or admin UIs §1 Стек did not name. A major, a tool, a port or
a variable that ends up different from the architecture — the user picks
the other major, a version assumption checks out differently — is a
changed decision: §1 Стек or §4 is fixed and committed at once, with no
version change, before the next section (`pipeline` →
`references/decision-changes.md`).

The manifest's own `version` is the service version: on a new repo the
open iteration's, the name of `documentation/plans/<version>/` (`0.1.0`
on greenfield) — so the first plan needs no bump unit. Increment mode
leaves it alone; a later iteration's plan moves it with its bump unit
(`pipeline` → Service version).

## 3. Boundary lint

Build the config from the foundation's lint rule table (§6:
one row per rule, from → must not import) in the shape the stack's
reference shows (`clean-architecture-design/references/machine-checkable-boundaries.md`).
An older architecture that pasted a config instead is a starting point,
not a file to copy blind. Use the real area names and the real root
package — no leftover `<area>` / `<root>`. Keep Host / `bootstrap/` exempt from inward-only rules.

Every production folder from §5 must appear in the config. A
folder the linter does not know is an unguarded door.

Wire a single command (`lint-boundaries` or the stack equivalent) and
run it. If it fails on the empty tree, fix the config (usually a
leftover placeholder), not the tree.

Also wire the three check targets `ci-pipeline` later calls verbatim:
`make lint` (runs `lint-boundaries`, the code linter, dead code and duplicates — `references/quality-gates.md`),
`make typecheck`, and `make test` — or `npm run lint` / `npm run
typecheck` / `npm test` for a Node-only repo. Use hyphens, not colons,
in Make target names: `lint:boundaries` breaks Make.

## 4. Local run and schema

Every variable of foundation §4 «Конфигурация» is described once — an entry of the config schema
(`deploy-topology` → `references/env-and-config-contract.md`): its own module beside config (`env-schema.ts`,
`env_schema.py`, `internal/config/describe.go`), config parses the environment from it and
re-exports it. With it come the project's generator
(`backend/scripts/env-doc.ts` with `npm run env:doc` / `env:check`, `scripts/env_doc.py`, or `cmd/envdoc` in Go), its tests and the
root `.env.example` it renders — templates in `deploy-topology` → `references/env-doc-typescript.md`,
`env-doc-python.md`, `env-doc-go.md`; DEPLOY.md's tables join the render when the kit writes that document.
`.env.example` is never written by hand. The linters, the type check and knip cover `scripts/**`.
`TEST_DATABASE_URL` is an entry when the system stores data — the host tests' own database, required, no default
(`work` → `references/run-hygiene.md`); with Redis in the architecture `TEST_REDIS_URL` is one too. No `.env*.local` committed, no values invented. `LOG_LEVEL` and
`SHUTDOWN_TIMEOUT_SEC` are always entries — optional, defaults `info` and `25` — because every service reads them
(section 5); a §4 table without them gets the two rows as a changed decision (section 2).

`.gitignore` carries, from the first commit, the lines for this machine's files in `documentation/plans/` —
the ones `pipeline/scripts/open_iteration.py` writes; the plans, reviews, progress files, reports and summaries
themselves are in git (`pipeline/references/service-version.md` → The iteration's files in git).

`docker-compose.yml` whenever the system stores data (a schema exists): a
database service of the DBMS and major `schema.md` «Решения по базе» names
— the image at that major — and nothing else unless
§1 Стек / §5 «Локальный запуск» named it,
documented port, its non-secret values in `environment:`; secrets and per-machine values in a gitignored
`.env.dev.local`, read via `env_file` (the file `deploy-topology` keeps when
it renames this compose to `docker-compose.dev.yml`, one of the two stands). `work` runs the
integration tests against this database, so it is here even when the user
refuses the stands. The `test` target documents how to start
it (`docker compose up -d`) when a test needs it. Write it ready for
copies (`ui-test-cases` → `references/parallel-stands.md` → A stand that can
be copied): ports and addresses from variables with defaults, no
`container_name`, no fixed host volume path, and a Playwright `baseURL`
read from a variable when the project has browser tests.

**Migrations run from the documentation folder.** The SQL files in
`documentation/db/migrations/` (`db-schema-design`) are the migrations —
reviewed, numbered `NNNN_<slug>.sql`, never edited once released (main or a `v*` tag). Do not
copy them into the code tree: a copy drifts from the reviewed file. Point
the project's migration tool at that folder (runner config or a small
script) and wire one command (`make migrate` or `npm run migrate`) for a run from the repository; in the image the same
runner starts without npm (`node dist/…`, `references/stack-files.md`). A plain
runner applies the files in name order, each once, records it in a version
table in the project schema, and applies a file that contains
`CONCURRENTLY` outside a transaction, statement by statement — a driver that
sends the file as one query string runs it as one implicit transaction, and
PostgreSQL refuses `CREATE INDEX CONCURRENTLY` there. A tool with its own format (Alembic,
EF, Liquibase) gets one entry per file that executes that file's text —
`references/stack-files.md`.

Several copies may start the runner at once, so a run takes its turn: by the
tool's own lock or, when the tool has none (a plain runner, Alembic), by an
advisory lock asked for in short tries — a query that waits for it deadlocks
with `CREATE INDEX CONCURRENTLY`. Then, before any file, it looks in the
project schema for indexes such a statement left unfinished and stops with
the command that drops them: a retry would trip over them or skip them, and
what is dropped in a working database is a person's decision. The code for
TypeScript and Python and the test of simultaneous runs on an empty database,
which every project with a database gets: `references/migrate-runner.md`; the
Go skeleton has them.

The runner reads the folder by its
repo-relative path, so the backend image carries it at that same path
(`deploy-topology`). If no migration file exists, wire the runner
over the empty folder — do not invent `CREATE TABLE`, because tables nobody
designed become a schema the next stages must honour.

Check that `0001_init.sql` opens with `CREATE SCHEMA IF NOT EXISTS <schema>;`
and `SET search_path TO <schema>;`, and every later file with the `SET` line
(`db-schema-design` §0, the rule's home) — run
`python3 "${CLAUDE_SKILL_DIR}/../db-schema-design/scripts/table_docs.py" . --check`
and read its migration lines. If a line is missing, do not edit the file — it
belongs to `db-schema-design`, and a released one is frozen — do not apply
it either: name the gap for `db-schema-design` in the report. Point
`DATABASE_URL`'s `search_path` (and the migration tool's own version-table
config) at that same schema.

## 5. Composition root with the service endpoints only

Follow the wiring pattern the architecture already named for this
framework (router factory, `Program.cs`, `cmd/` + bootstrap). The platform
the service is handed to (Kubernetes) probes it, scrapes its metrics,
collects its stdout and stops it with SIGTERM, so the empty app already
does all four — the stack skill has the code (`typescript-fastify` /
`fastapi` → `references/service-endpoints.md`; in Go the skeleton has it). Its files take the names
the architecture §5 tree gives (`bootstrap/` is only the default); on an
existing project they are a changed architecture decision — §5 gains
them, committed `docs: решение изменено — …` first (`pipeline` →
`references/decision-changes.md`). The process:

- reads config from the environment, `LOG_LEVEL` and
  `SHUTDOWN_TIMEOUT_SEC` included
- connects to the database only if a URL is present
- serves on the app port, outside the OpenAPI contract (the contract
  test's `NOT_IN_CONTRACT`) and outside auth:
  - `GET /health/live` → 200 `{"status":"ok"}`, touching nothing — a
    database outage must not restart every pod
  - `GET /health/ready` → 200 `{"status":"ready"}` when the database
    answers a ping within 2 s (and each other store the app cannot serve
    without), else 503 `{"status":"not ready","checks":{"db":"down"}}` —
    no database URL counts as down; never a third-party API; a system
    without a database is ready once it listens
  - `GET /metrics` → Prometheus text: the library's default process
    metrics and the histogram `http_request_duration_seconds` labelled
    `method`, `route` (the route template, never the raw path) and
    `status_code`
- logs JSON lines to stdout, one object per record: `time` (ISO-8601
  UTC), `level`, `msg`, `logger`, `request_id` (from `X-Request-Id`, else
  generated, echoed in the response header), and `err` with type,
  message and stack for an error, a database error with type, SQLSTATE and
  constraint only (its text quotes the row) — never a secret, token or
  personal data
- on SIGTERM and SIGINT stops accepting, finishes in-flight requests
  within `SHUTDOWN_TIMEOUT_SEC` (default 25, under Kubernetes' 30 s grace
  period), closes the database pool and exits 0
- runs as one worker process — replicas scale it
- does not construct a use case or a repository

## 6. Project map

Write (or update in place) `documentation/project-map/project-map.md`. Create
`documentation/project-map/` if missing. One file per repo — never a dated sibling.

This is an index, not a second architecture. Do not copy the
foundation's §5 tree or §2 modules table. Do not invent product behavior, screens,
or tables. One sentence from the SRS Summary (or architecture digest);
everything else is a path, a command, or «нет».

If the file already exists, refresh paths and «Как запустить» / «Где
код» to match the disk. Leave the one-sentence product line unless the
SRS Summary changed.

No `version`. No changelog. `updated:` today. `sources:` is the
architecture path with no `@<version>` pin. See `doc-versioning`.

```markdown
---
title: <Name> — карта проекта
updated: YYYY-MM-DD
sources:
  - documentation/architecture/architecture.md
---

# Карта проекта: <Name>

<одно предложение из Summary SRS>

## Документы

| Что | Путь |
|---|---|
| Бизнес-требования | `documentation/requirements/business-requirements/business-requirements.md` или «нет» |
| SRS | `documentation/requirements/srs/srs.md` — оглавление; группы требований — `documentation/requirements/srs/areas/` |
| Архитектура — основа | `documentation/architecture/architecture.md` — §5 дерево, §2 модули; схемы встроены в разделы |
| Доменная модель | `documentation/architecture/domain.md` |
| Сценарии по областям | `documentation/architecture/scenarios/<area>/<group>.md`, по строке на группу SRS из §2 |
| Экраны | `documentation/ui/` — `frames-register.md`, `screen-specs/` (файл на экран), `test-cases/` (`README.md` и файл на раздел), или «нет UI» |
| Схема БД | `documentation/db/schema.md` или «нет» |
| Миграции БД | `documentation/db/migrations/` или «нет» |
| OpenAPI | `documentation/api/openapi.yaml` — корень; операции — `paths/`, схемы — `components/`; или «нет» |
| Открытые вопросы | `open-questions.md` в папке каждого документа |

## Как устроено

Стек: <одна строка из arch §1 Стек>.
Дерево и владельцы состояния — в основе архитектуры (§5, §2), не здесь.

## Как запустить

- процесс: <команда из §5 / манифеста>
- проверки: `GET /health/live` → 200; `GET /health/ready` → 200 (503, пока нет базы); метрики — `GET /metrics`
- остановка: SIGTERM, не дольше `SHUTDOWN_TIMEOUT_SEC` (25 с)
- compose: <файлы или «нет»>; контейнеры: <`frontend`, `backend`, разовый `migrate`, `postgres` — каждый сервис из compose-файлов>
- переменные: каждая описана один раз — в схеме `<path>`; env:doc собирает из неё `.env.example` (что может лежать в `.local`, без значений)

## Где код

- composition root: <path>
- `make lint` → `lint-boundaries` (или эквивалент); `make typecheck`, `make test`
- миграции: `documentation/db/migrations/`, команда <`make migrate` / `npm run migrate`>, в образе — <`node dist/…/migrate.js` / `alembic upgrade head`> (или «пусто»)
```

### Point every session to the map

Claude Code reads the repo's `CLAUDE.md` at the start of every session, so a
pointer there tells any model — and any person — where the documents are
before it starts searching. Add this section to `CLAUDE.md` at the repo root
(create the file when there is none; in an existing one, add or refresh only
this section and leave the rest as the owner wrote it):

```markdown
## Где что лежит

Карта документов и кода — `documentation/project-map/project-map.md`.
Большие документы разложены по файлам, у каждого есть оглавление:
SRS — `documentation/requirements/srs/srs.md`, OpenAPI —
`documentation/api/openapi.yaml`, тест-кейсы —
`documentation/ui/test-cases/README.md`. Ищите id и operationId по папке
документа, а не только в оглавлении.
```

## Quality gate

The one final check. Items 1–3 skip on a map-only run.

1. Every folder foundation §5 names exists on disk under its real name,
   each with its stub (section 1); compare folders only — the files §5 lists
   (ports, adapters, entities) arrive with business code, not here. No
   top-level application folder exists that §5 does not name (tooling
   output — `node_modules/`, `.venv/`, build folders — and
   `documentation/` aside). Manifest and lockfile hold only the minimum
   at the §1 majors (section 2).
2. `lint-boundaries` (or equivalent) exits 0 — and it can fail. On an
   empty tree every rule is green, so green alone proves nothing. Write
   one throwaway file in the first area's `domain/` that imports that
   area's `adapters/` in the import style the tree uses (alias or
   relative). Run the lint, expect a non-zero exit naming the domain
   rule, delete the file, run again, expect 0. A lint that stays green
   on the canary guards nothing: fix the config (unresolved alias, wrong
   root package, a layer missing from the config, a rule left at
   warning severity).
3. Local run (sections 4–5):
   1. The service check passes, run on the server process itself — the
      manifest's start command without its `npm` / `uv run` wrapper
      (`node dist/src/index.js` after the build, or `node src/index.ts`
      where Node runs the `.ts` files directly;
      `.venv/bin/python -m <package>.bootstrap.serve`), because the
      signal must reach the process that handles it:
      `python3 "${CLAUDE_SKILL_DIR}/scripts/service_check.py" --port <port> -- <command>`.
      It starts the process, checks the three service paths, the request
      id echoed and logged, JSON on every log line, no query string in the log
      or in the 404 body, then sends SIGTERM and expects exit 0 within `SHUTDOWN_TIMEOUT_SEC` + 5 s. Set the
      required variables for the run; with no database yet `DATABASE_URL` names an address where nobody listens
      (`…@127.0.0.1:1/x`), and `/health/ready` answers 503 and passes. Each `FAIL` is a
      section 5 defect to fix, not an environment quirk.
   2. The schema (with `LOG_LEVEL` and `SHUTDOWN_TIMEOUT_SEC`), env:check passing,
      compose, and the migration runner match section 4; the runner reads
      `documentation/db/migrations/` and nothing in the code tree holds a
      copy of a migration file.
   3. When §5 «Локальный запуск» says Compose and a migration file
      exists, start only the database service and apply the files with
      the wired migrate command.
   4. Run the service check again with that database's `DATABASE_URL` in
      the environment and `--expect-ready`: `/health/ready` is 200 now.
      The tables sit in the project schema, not `public`.
   5. With no Docker, skip 3–4 and say «миграция не применялась» in
      Closing.
4. No entity, use-case, repository, or OpenAPI handler files were added
   (section 5). `make test` is green, the contract test included — on the
   scaffold it lists the contract's operations as not served yet and
   passes. The coverage threshold sits once, in each part's test-tool
   config (`references/quality-gates.md`, the Coverage gate); the scaffold's own
   run is not measured against it.
5. No stack was chosen or changed here.
6. `documentation/project-map/project-map.md` exists, and
   `python3 "${CLAUDE_SKILL_DIR}/scripts/map_check.py" .` exits 0: every path in it is a real
   file or the explicit «нет» / «нет UI» / «пусто», every container is named. The body does not
   paste foundation §5 or §2 (section 6).

If the app cannot be started in this environment (no runtime), say what
was created and what was not verified. Do not skip the lint run or the
service check when the toolchain is present.

## 7. Commit

The next stages build on these files, and the tag that closes the
iteration carries only what is committed. Check the branch first
(`git branch --show-current`): it is `iteration/<version>`; on `main` or
anything else, open the iteration before committing:
`python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/open_iteration.py" <version>`. Stage the files this run created or changed by path —
never `documentation/plans/` — and commit:
`chore(scaffold): каркас репозитория` (increment mode: `chore(scaffold):
<what was added>`; a map-only run: `docs: карта проекта`). Nothing staged
— nothing changed — means no commit, said in Closing.

## Closing

List the paths created (manifest, lint config, compose, composition root,
migration runner config or script, `documentation/project-map/project-map.md`)
and the commit. A map-only run names the map path and the commit and
stops — it does not ask the next stage again if a plan already exists.

Read `pipeline` and ask about the next stage per "What to offer at a close":
the stands (`deploy-topology`, `MODE stands`) on this skeleton, per "Asking before a transition". Do not list the rest of the pipeline,
and do not start the next stage on a no.
