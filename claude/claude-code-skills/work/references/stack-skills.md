# Stack skills for a unit

A worker writes better code with the house rules of its language and libraries — and none of them reaches it
unless `work` names them in the packet. Pick them from the architecture's §1 «Стек» and the unit's `Файлы` (and
its «Цель» where the table says so), and list in `STACK SKILLS` the absolute path of each `SKILL.md` under
`SKILLS ROOT` (a `references/` file only where the table names it or the skill's text sends the worker to it for
this unit), plus any skill the user attached. The worker reads them from disk before it writes code. They are not
pasted: three or four skills are tens of kilobytes the session would type into every dispatch, two per unit for a
two-phase one (`executor-catalog` → Dispatch contract → Paths, not pasted documents). A skill's
`references/version-checks.md` is never listed: Step 2b turns it into the answers in `CURRENT LIB DOCS`
(`context7.md`).

The language and library skills (the rows of «Sections by subject») are files: do not call the `Skill` tool for them,
read the `SKILL.md` in the folder of that name beside this skill's own. They are kept out of the session's skill list,
since every project would carry their descriptions and only the executor of their stack needs them, so the tool refuses
them and adds not to work around the refusal — meant for commands only the user may start, not for these rules. A packet
names each by its real path from the disk's root, never by a placeholder the agent has to fill in.

| The unit's files | Stack skills |
|---|---|
| any `.ts` / `.tsx` | `typescript` |
| React components and hooks (`.tsx`, `use*.ts`; test files are the test row) | `react`; for a screen or component source file also `frontend` with its one profile and `web-design-guidelines` (SKILL.md → Inputs) |
| the app-wide handler, the common screen states, the route error boundary | `react` and `frontend` as above, and `frontend` → `references/common-states.md` |
| Fastify routes, plugins, the server factory, the error handler | `typescript-fastify` |
| the contract test (`tests/contract/openapi.contract.test.ts`) | `typescript-fastify` and its `references/contract-test-template.ts` |
| TypeScript login, registration, password hashing, tokens, the current-user and role guards | `typescript-fastify` and its `references/auth.md` |
| Drizzle tables, repositories, queries, migrations runner | `typescript-drizzle-orm` |
| Zod schemas, the wire boundary, a form schema, env parsing | `zod-skill` |
| `*.test.ts` / `*.test.tsx`, test helpers, `vitest.config` | `vitest`; a React test file or test helper also `react` — never `frontend` or `web-design-guidelines` |
| any `.py` | `python` |
| FastAPI routers, dependencies, the app factory, exception handlers, settings | `fastapi` |
| login, registration, password hashing, tokens, the current-user and role dependencies — by its files or its «Цель» | `fastapi` and its `references/jwt-auth.md` |
| the contract test (`tests/contract/test_openapi_contract.py`) | `fastapi` and its `references/contract-test-template.py` |
| SQLAlchemy models, repositories, sessions, the unit of work; Alembic revisions and `env.py` | `fastapi-sqlalchemy` |
| `tests/`, `conftest.py` | `pytest-patterns`; a new or rewritten `tests/conftest.py` also its `references/conftest-template.py` |
| code that works with Redis and its tests — a cache, a counter in a shared store, a lock, a session, a queue or live updates through it; by its files, its «Цель» or an import of the client | `redis` and the reference of its stack: `references/python.md`, `references/typescript.md` or `references/go.md` |
| any `.go` | no skill: the samples — «Go» below |
| Playwright specs and config | `playwright-cli`, but not its `SKILL.md` (the browser-driving loop): list `references/test-config.md` and `references/playwright-tests.md`; add `references/test-generation.md` when the unit records specs from the running app or heals failing ones — of it only its «Inside dev-pipeline» block, §0 and §3.1–3.3 apply, and the packet says so |
| code of any language that stores, computes, sends or shows a date or a time that means something to the user — a server, a hook, a schema, a test; by its files or its «Цель», not for a log line's stamp | `srs-writer` → `references/dates-and-times.md`, without that skill's `SKILL.md` |
| the frontend's build target or the Playwright browser projects — the build config, `browserslist`, `playwright.config.ts`; by its files or its «Цель» | `frontend` with `— sections: Browser support` (a unit that already gets `frontend` whole gets nothing extra) and `playwright-cli` → `references/test-config.md` |
| any — its `Подход` starts with «Причина не установлена», or it is a defect asked in chat whose cause is not obvious | also `references/diagnose.md` of `work` itself, read whole: reproduce, the cause, three attempts |

A unit that touches several kinds gets every skill that applies. A stack the table does not name gets no invented
pack: `none — no stack skill for <stack>`. The worker repeats it in its report, so that a reader of the run knows this
code was written and reviewed without the plugin's rules for its stack.

The reviewer of the unit reads «The reviewer checks» of each of these skills that has one — every language and library
skill above does — so the review looks at what the linter cannot. How the packet names them: `code-review-unit` → Inputs.

**Dates and browsers in the review.** The files of the two rows about dates and browsers are rules to review by as
well: `STACK REVIEW RULES` gets them under the same conditions, for any stack, Go included. They have no «The reviewer
checks»: a `references/…` file is read whole, and `frontend`'s `SKILL.md` is named with `— sections: Browser support`.

## Go

There is no Go skill: measured with and without one, the code came out the same, because the linters and the project's
own skeleton hold what the skill would say. That is true of a project on the skeleton's set (chi, pgx, sqlc, tern); Go
with other libraries gets `none`, like any stack the table does not name. What a unit does lack is the project's agreements, so `STACK SKILLS` gets:

- `repo-scaffold/references/stack-go.md` — always, the path alone: it is read whole;
- `db-schema-design/references/migration-safety.md` — the unit writes a migration of a table that already exists: a
  worker without it forgets `lock_timeout` and locks the table;
- a finished area of the project beside the unit's own — in `PATTERN TO MIRROR`; on the first area, the skeleton's
  `internal/bootstrap/` and `internal/shared/pg/`.

There is no «The reviewer checks» for Go either. `STACK REVIEW RULES` gets the same two files under the same conditions,
by path: they name what the linters do not see here — a query inside a loop, a payment rerun without a key,
a database past `testdb`, a migration that locks a table. The run report has a line for it: «Правила стека»
(`references/run-report.md`).

## Sections by subject

Every stack skill opens with `## Essentials`: the rules a unit breaks most or that cost most, each with a pointer to
its section. «Always» is read by every unit that gets the skill; a «by subject» section only when the unit's facts
match.

| Skill | Always | By subject: section — the unit facts that call for it |
|---|---|---|
| `typescript` | Essentials | «The machine checks» — lint or `tsconfig` config, a disable comment; «The reviewer checks» — source code, not only config |
| `react` | Essentials | «The machine checks» — lint config, a disable comment; «The reviewer checks» — a component, a hook, state or an effect (for the reviewer always) |
| `zod-skill` | Essentials | «Boundary rules» — a wire schema, env parsing; «Failure response» — a route or handler that answers a parse failure; «Schema evolution and tests» — a changed schema or its test; «On the frontend» — a form schema, a client parsing a response; «The reviewer checks» — any schema |
| `vitest` | Essentials | «The machine checks» — `vitest.config`, lint config; «House rules» — any test file or helper; «The reviewer checks» — any test file |
| `typescript-fastify` | Essentials, «Which contract and layout apply» | «Rules» — a route, a plugin, the server factory; «Errors» — the error handler, a new named error; «Collections and cursors» — a paged read; «Idempotency keys» — a create with the header; «Versions side by side» — an API with external consumers; «Service endpoints, logs and shutdown» — `bootstrap/`, health, metrics, logging; «The contract test» — a route added or changed; «The reviewer checks» — a route or `bootstrap/` code |
| `typescript-drizzle-orm` | Essentials, «Which layout applies» | «Rules» — a table, a query, a transaction, a migration; «Shape of a repository adapter» — a repository or its mapper; «The reviewer checks» — any Drizzle code |
| `python` | Essentials | «The machine checks» — Ruff or type-checker config, a `noqa` / `type: ignore`; «The reviewer checks» — source code, not only tests or config |
| `pytest-patterns` | Essentials, «Which layout governs», «Test layout» | «Real database, not mocks» — an integration or adapter test, a mock; «Fixtures» — conftest or factories, a race test; «API tests» — an HTTP test; «Coverage» — coverage config or its threshold; «References» — a new conftest or factory; «Properties and mutants» — a property test, a surviving mutant; «The reviewer checks» — any test |
| `fastapi` | Essentials, «Which layout governs» | «Use the `fastapi` CLI» — the entrypoint, `pyproject.toml`, the serve entry; «Conventions» — a route, a dependency, a request or response model; «Errors as problem+json» — the exception handlers, a new named error; «Idempotency keys» — a create with the header; «Auth and configuration» — login, tokens, a cookie, settings, CORS; «Service endpoints, logs and shutdown» — `bootstrap/`, health, metrics, logging; «The contract test» — a route added or changed; «Tooling and libraries» — a new dependency, an outbound call; «The reviewer checks» — a route or `bootstrap/` code |
| `fastapi-sqlalchemy` | Essentials, «Which layout governs», «Layout with an architecture document» | «Session and unit of work» — a session, a commit, a unit of work; «Models and column types» — a model or a column; «Relationships under AsyncSession» — a query or a model with relations; «Migrations» — a migration or `env.py`; «Driver errors and install» — a write that can conflict, a constraint violation, the install; «Raw SQL» — `text()`, `exec_driver_sql`; «The reviewer checks» — any SQLAlchemy code |
| `redis` | Essentials, «Keys and lifetimes», «The client», «When Redis does not answer» | «Is Redis needed here» — a lock, a queue of background tasks, live updates on the screen, or the first unit that brings Redis in; «Where the code lives» — a new adapter, `bootstrap/`; «Cache» — a cached read or a write that must clear it; «Counters» — a limit on requests, the login limit included; «Locks» — a lock, a scheduled job among several copies; «Sessions» — server-side sessions; «The server» — its settings, readiness; «Tests» — any of its code or tests; «The reviewer checks» — any of its code |
| `redis/references/` — the file of the stack | «The client», «Errors» | «Cache» — a cached read or a write that must clear it; «Counter» — a limit on requests, the login limit included; «Lock» — a lock, a scheduled job among several copies; «Tests» — any of its code or tests |

`work` writes after each `SKILL.md` path in `STACK SKILLS`, and after a `references/` file that has a row here, the
sections to read: `<path> — sections: <the «always» ones>, <the by-subject ones>`. Essentials and the «always»
sections are always named; a by-subject section is named when the unit's `Файлы`, «Цель» or «Тестовые сценарии»
match its facts; under doubt, the whole file — a path with no sections named is read whole. A `references/…` file is
read whole unless sections are named after its path, and then as its opening lines and those sections. Its
«Version-sensitive points» are never named: Step 2b puts their answers into `CURRENT LIB DOCS`. The
reason: the full set is about 500 lines of dense rules per unit for a hundred lines of code, and the rules in the
middle were the ones the worker lost; Essentials keeps the costly ones in front, the named sections keep the rest
that this unit needs. The reviewer reads the whole «The reviewer checks» of each picked
skill, whatever sections the worker was given.
