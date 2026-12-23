---
name: fastapi
description: >-
  Internal: FastAPI rules (routes from openapi.yaml, Depends, problem+json, login, settings); read by work's executors
  before FastAPI code.
disable-model-invocation: true
---

# FastAPI

The project's conventions for the FastAPI web layer: routes, dependencies, request and response models, the
problem+json error handlers, login and settings, tooling. The database layer (models, repositories, sessions,
Alembic) belongs to `fastapi-sqlalchemy`.

## Essentials

Read first, in full; the sections below hold the detail — the packet names the ones this unit needs.

- Errors reach the client only through the handlers in `bootstrap/` — one error format. → Errors as problem+json
- A handler parses, calls one use case, maps the result — no rule, no ORM record returned. → The reviewer checks 1
- Request models `extra="forbid"`, writes take fields by name — a client never sets a role. → The reviewer checks 9
- An `Idempotency-Key` is settled by a unique constraint — two requests read «absent» together. → Idempotency keys
- A session cookie needs one CSRF middleware in `bootstrap/` — browsers send it cross-site. → Auth and configuration
- Login is timing-safe: PyJWT, `pwdlib`, a dummy hash, the role read from the database. → The reviewer checks 3
- A secret has no default or literal; CORS names exact origins — a missing one stops the start. → Auth and configuration
- No blocking call inside `async def` — it stalls every request on the loop. → Conventions (Sync vs async)
- Every outbound HTTPX call has an explicit `timeout=` — a silent partner holds every request. → `python` → 11
- A unit that adds or changes a route keeps the contract test green, never loosening it. → The contract test

## Which layout governs — decide first

The cases (architecture document, Framework-first, existing repo) and the contract's authority are in
`typescript/references/which-layout-governs.md`, shared by the backend and test skills of both stacks — read it
first. FastAPI's placement in them:

- **An architecture document exists**: routers are factories in `<area>/adapters/http/` — `build_<area>_router(<use cases>) -> APIRouter` — and `bootstrap/` constructs the use cases, calls the factories and includes the routers (clean-architecture-design, FastAPI row). A handler parses the request, calls one use case or query, and maps the result to the response schema; it holds no rule and builds no use case. `Depends` resolves only request-scoped things: the session (handed to a use-case factory from `bootstrap/` when the use case needs it) and the auth context.
- **Framework-first**: a handler calls the `domain/` module and the ORM directly.
- **Existing repo**: the repo's routers and modules; a new rule imports neither FastAPI nor SQLAlchemy.

## Use the `fastapi` CLI

Start the app with `fastapi dev` locally (through `uv run`). Prefer declaring the entrypoint (the app object the §5 tree places in `bootstrap/`, or the repo's existing one such as `src.main:app`) in `pyproject.toml` over passing a file path on every call; pass the path only when the config cannot be added or the user asks not to.

The container, and any run the platform stops, starts through the production entry in `bootstrap/` (`python -m <package>.bootstrap.serve`), not `fastapi run`: the entry configures the JSON logs before uvicorn starts and passes it `log_config=None` and the graceful-shutdown timeout, which `fastapi run` does not (`references/service-endpoints.md`).

## Conventions

### Parameters and dependencies

- **`Annotated` everywhere** — machine-checked (Ruff `FAST002`, `python` → The machine checks); the why: signatures stay callable outside FastAPI and the types stay honest.
- **Dependency aliases.** Give each reusable dependency a type alias named as a noun without suffix — `DbSession = Annotated[AsyncSession, Depends(get_db)]`, `CurrentUser = Annotated[User, Depends(get_current_user)]`, `CurrentAdmin` — and use the alias in every signature, unless asked not to. Reuse the names the repo already has; the same names appear in `fastapi-sqlalchemy`.
- **No class dependencies.** Do not pass a class to `Depends()`. Write a function dependency that takes the parameters and returns the instance (a dataclass is fine), so the request parameters are explicit. The one exception is FastAPI's own `OAuth2PasswordRequestForm` in the login route (`Annotated[OAuth2PasswordRequestForm, Depends()]`, `references/jwt-auth.md`): it is the framework's parser of the login form, and its fields are fixed by the OAuth2 spec.

### Models and responses

- **No Ellipsis defaults.** Never write `name: str = ...`, `Field(..., gt=0)` or `Query(...)`. A field or parameter without a default is already required; `...` is noise.
- **No `RootModel`.** Annotate the plain type instead, e.g. `items: Annotated[list[int], Field(min_length=1), Body()]`. The wrapper class only adds `.root` indirection.
- **Declare the return type** (`async def get_item() -> ItemRead:`) so the response is validated, filtered and documented. Use `response_model=` on the decorator only when the returned object is not the public schema, e.g. an internal model carrying a secret field.
- **Response schemas are built, not borrowed.** With an architecture document the handler maps the entity or read model to the response schema explicitly; an ORM record is never the response. Brownfield: keep the repo's existing pattern.
- **Declare the contract's error statuses on the operation** (`responses=` from one shared helper that points at the Problem model), so the app's own OpenAPI lists what the contract lists — the contract test compares them.

### Routing

- **Self-contained routers.** Put `prefix`, `tags` and shared `dependencies=[Depends(...)]` on the `APIRouter` itself, not in `include_router()`, so every place that includes it gets the same prefix and auth. Exceptions are allowed; this is the default.
- **One function per HTTP operation.** Do not branch on `request.method` inside `@app.api_route(methods=[...])`; separate functions get their own parameters, response model and OpenAPI entry.

### Sync vs async

- **`def` unless sure.** Use `async def` only when everything awaited inside is async and nothing blocks; otherwise use plain `def`. The same rule applies to dependencies. Never call blocking code inside `async def` — use an async driver, `asyncio.to_thread`, or a plain `def` path operation: it works but stalls the event loop.

## Errors as problem+json

- Exception handlers, registered once in `bootstrap/` (brownfield: next to the app object), implement the contract's error answers, all as `application/problem+json`:
  - a named domain or use-case error → the status and `code` the contract gives it (foundation §4 named-error → HTTP table), in the contract's Problem body;
  - a request that fails its schema → the contract's validation status, `code` and per-field list, field names in the wire casing. FastAPI's default `{"detail": [...]}` body is not that answer, so the handler for `RequestValidationError` replaces it;
  - a request that cannot be parsed (malformed JSON, an undecodable cursor) → the contract's status for it;
  - a serialization failure (`40001`) or deadlock (`40P01`) left after the bounded reruns of the shared helper → the contract's 503 with `Retry-After` (`work/references/data-rules.md` → rule 2). A use case that acts outside the database past the outbox, with no operation key, is not rerun: it raises the contract's `OUTCOME_UNKNOWN`, a named error, instead of the 503;
  - anything unnamed → logged (a database error by class, SQLSTATE and constraint, any other with its cause and stack), the contract's 500 with a generic `detail` — never the message, stack or SQL. An unexpected constraint violation is this case; a duplicate the repository expects arrives as its named error, never a bare 409 (`data-rules.md` → rules 1 and 3).
- Routes and use cases raise named errors; they do not build bodies or `raise HTTPException(detail=...)`.
- Brownfield without `openapi.yaml`: keep the error format the repo already returns. Never introduce a second one.

## Idempotency keys

When the spec (or the task) declares an `Idempotency-Key` header on a create: requests without it behave as before;
with it (`idempotency_key: Annotated[UUID | None, Header()] = None`, no default where the contract requires it), the
key is stored under a unique index and a replay returns the first call's status and resource instead of a conflict.
The race is settled by the unique constraint, never an in-process map or a read-then-insert alone
(`work/references/data-rules.md` → rule 4). The repository inserts with `on_conflict_do_nothing(...).returning(...)`
and, when no row comes back, selects the winner by the key in the same session (`fastapi-sqlalchemy` → Driver errors
and install); a caught `23505` would need a rollback before that select, the failed statement having aborted the
transaction. A winner whose stored fingerprint differs from this request's is the contract's named error.

## Auth and configuration

- Token kind, lifetime, hashing and roles come from architecture §1 «Решения по безопасности»; brownfield: from the existing code or the user. Implementing registration, password login with JWT or the current-user dependencies: read [references/jwt-auth.md](references/jwt-auth.md) — libraries, the timing-safe check, `algorithms=[...]`, 401 with `WWW-Authenticate`, roles read from the database.
- **A session cookie needs CSRF protection; a Bearer token does not.** When architecture §1 sends the session as
  an API cookie (`react` → «The browser keeps no secret»), the cookie is `HttpOnly` (no script reads it), `Secure` (never over plain HTTP), has
  a `Path` scoped to the API, and `SameSite=Lax` or `Strict`; and every state-changing route (POST, PUT, PATCH,
  DELETE) is guarded against cross-site requests by one middleware registered once in `bootstrap/` that checks
  `Origin` (`Referer` when it is missing) against the exact allowed origins (settings, the app's own public address
  among them), or a CSRF token, as §1 says — never a check per route, which the next route forgets. Refused with the
  contract's 403: any other origin, `null` included, on the login route too, and a request that brings the cookie with
  neither header (a browser sends `Origin` with every write; a script or a test client that signs in by cookie adds
  it). The test: a write with a valid cookie and a foreign `Origin` gets 403, and the data has not changed. The
  reason: a browser attaches cookies to a form another site posts, so the cookie alone proves nothing about who sent
  the request; `SameSite` is not enough on its own (older browsers, a sibling subdomain counts as same-site). With a
  Bearer token held in memory nothing is needed: the browser never adds an `Authorization` header by itself, so a
  cross-site post arrives unauthenticated.
- Settings via `pydantic-settings`, built in `bootstrap/`. Each variable is described once, as a field of the settings schema (`bootstrap/env_schema.py`) with its description (`json_schema_extra`: block, required, secret, purpose, prod, example, details); a field is the variable's name in lower case, and the config is `env_ignore_empty=True`, `extra="ignore"`, `hide_input_in_errors=True` — an empty value is unset, an unknown name is ignored, an error never echoes a value. A new variable is a new field and `uv run python scripts/env_doc.py`, which re-renders the kit file, DEPLOY.md's tables and `.env.example`; never a hand edit of those (`deploy-topology` → `references/env-and-config-contract.md`, template `references/env-doc-python.md`). A secret (a signing key, an API token, a password) has no default, so a missing one stops the start. Touch only the settings the task needs: in an existing repo, keep the defaults of settings the task is not about (removing `DATABASE_URL`'s default breaks every command run without a `.local` file). CORS lists exact origins, never `*` with credentials.
- A signing or encryption key under 32 characters, or a placeholder (`change-me`), stops the start like a missing one. The first administrator comes from variables out of a Secret, never a default in code or a migration.
- Each integration is configured: its URL, connect and read timeouts (`httpx.Timeout`), its pool's size where it has one, and `<INTEGRATION>_ENABLE`. No address or personal email in code or defaults.
- Users' data goes to an outside service only as the requirements or the architecture name it — recipient, purpose, data — else the user is asked (`deploy-topology` → `references/env-and-config-contract.md` → What the application's code holds to).
- TLS verification stays on: `verify=False` and `ssl=False` never appear. A corporate CA comes as a file path (`SSL_CERT_FILE`, `<INTEGRATION>_SSL_FILE`).
- Behind a proxy: `TRUSTED_PROXIES` reaches uvicorn's `forwarded_allow_ips`, so the client's address and scheme are believed only from those networks; a link for the outside uses `PUBLIC_BASE_URL`.
- Nothing shared lives in the process: sessions, rate-limit counters, locks and caches go to the store architecture §1 names, unless its «Решения по NFR» says «одна реплика» with the reason. The one exception is the spare login counter while Redis is down (`redis/SKILL.md` → When Redis does not answer). In Redis they follow `redis/SKILL.md` and its `references/python.md`. A scheduled job that works with PostgreSQL takes `pg_advisory_lock` and keeps a mark «this period is done» in a table, because a lock does not stop a copy that starts after the first has finished; a Redis lock is for a job that does not (`redis/SKILL.md` → Is Redis needed here; `deploy-topology` → `references/env-and-config-contract.md` → What the application's code holds to).

## Service endpoints, logs and shutdown

The platform the service is handed to probes it, scrapes it, collects its stdout and stops it with SIGTERM. The code for all four is written once, in `bootstrap/`, from [references/service-endpoints.md](references/service-endpoints.md) — read it before touching them.

- `GET /health/live` touches nothing; `GET /health/ready` checks the database (2 s) and each store the app cannot serve without, never a partner's API; `GET /metrics` serves `prometheus-client`'s registry with `http_request_duration_seconds`, which one pure ASGI middleware fills, labelled by the route template. The three sit outside the contract (`NOT_IN_CONTRACT`, `include_in_schema=False`) and outside auth.
- Logs are stdlib `logging` with the JSON formatter from `bootstrap/`, configured before the server starts; uvicorn's loggers go through the same handler. One object per line with `time`, `level`, `msg`, `logger`, `request_id` (a contextvar the middleware sets from `X-Request-Id`) and `err` (for a database error: class, SQLSTATE and constraint only). Code logs through `logging.getLogger(__name__)`, never `print`. No secret, token or personal data in a line.
- `/metrics` also carries `app_build_info` (`APP_VERSION`, `CI_COMMIT_SHORT_SHA`) and `db_pool_connections`; `/docs`, `/redoc` and `/openapi.json` are off (`docs_url=None`, `redoc_url=None`, `openapi_url=None`): a generated API page does not belong in production, and the docs site shows the contract.
- Shutdown: uvicorn's `timeout_graceful_shutdown` from `SHUTDOWN_TIMEOUT_SEC`, the lifespan's shutdown disposes the engine, exit 0. One worker process per container; several workers need `prometheus_client`'s multiprocess mode.

## The contract test

`tests/contract/test_openapi_contract.py` compares the OpenAPI the app builds from its routes (`get_openapi`) with
`documentation/api/openapi.yaml`: every operation the app serves exists there with the same method, path and
`operationId`, the same error statuses, and the same request and success-response schemas. It is written once
from [references/contract-test-template.py](references/contract-test-template.py) (`repo-scaffold`); a unit that
adds or changes a route keeps it green — a red contract test is a route that differs from the contract, never a
reason to loosen the comparison.

## Tooling and libraries

- uv for dependencies, Ruff for lint and format (enable its FastAPI rules), the type checker the quality gates name
  (`repo-scaffold/references/quality-gates.md`). Language rules: `python`.
- `asyncio.to_thread` for a blocking call that must run inside `async def` (Sync vs async above) — the one tool,
  the same the conftest template uses, and no extra dependency.
- HTTPX for outbound HTTP, prefer it over Requests; always with an explicit `timeout=` (`python` → 11).
- SQLModel only if the user asks for it, and never beside an existing SQLAlchemy layer: that gives two model systems for one table.

**Version-sensitive points** — `references/version-checks.md`. In a `work` packet their answers come in
`CURRENT LIB DOCS`; where it says `none`, probe the installed version in the project instead of fetching docs.
Outside `work`, read the file and check each point you rely on against the installed version.

## The reviewer checks

1. **A handler parses, calls one use case or query, and maps the result** — no rule, no use-case construction, no
   ORM record as the response.
2. **Errors reach the client only through the handlers in `bootstrap/`**: no `HTTPException(detail=...)`, no body
   built in a route, a validation failure answers the contract's validation status, not FastAPI's default 422 body.
3. **Login is timing-safe and strict** — when the app runs its own password login (with SSO the token is the
   issuer's, checked by its keys as architecture §1 says, and this check does not apply): tokens through PyJWT and passwords through `pwdlib` (Argon2) — not
   `python-jose`, `passlib` or a bare `hashlib`; an unknown email still verifies against a dummy hash; decoding passes
   `algorithms=[...]`; a bad token is 401 with `WWW-Authenticate: Bearer`; a role is read from the database on each
   request, never from a token claim; the token's session number is compared there too, and a test holds a refresh or a
   login open while the number is raised (`references/jwt-auth.md` → Ending sessions); login and registration are
   rate-limited by address and by account where architecture §1 puts it, answering the contract's 429 with `Retry-After`.
4. **Secrets have no default and no literal anywhere**; CORS names exact origins.
5. **No blocking call inside `async def`** (a sync driver, `requests`, file IO, a password hash) — `def`, a thread,
   or an async library.
6. **A new or changed operation matches the contract** — the contract test covers it and passes.
7. **`/health/live` touches nothing; `/health/ready` checks only stores the app cannot serve without**, each bounded,
   never a partner's API — a partner outage must not take every pod out of rotation.
8. **No metric label or log field comes from raw input**: `route` is the template (`scope["route"].path`), never
   the request path; no user id, email, token or body in a label or a log line. A label takes a small fixed set of values (the route template, the method, the status class): an id from the path or a user's value in a label makes a new series per value.
9. **A write takes the request model's fields by name**: no `**body.model_dump()` into a record or an update, and
   a field the client may not set — the owner, a role, a status, a price — is not in the request model; request
   models forbid extra fields (`extra="forbid"`), so a sent one is refused, not stored. A test sends an extra
   field and finds the contract's validation status and nothing stored: the contract test does not compare
   `additionalProperties`. An upload takes such a model too (`Annotated[Upload, File()]`): a bare
   `file: UploadFile` lets an extra form field through.
10. **A database conflict answers what the contract declares** (`work/references/data-rules.md`):
    a duplicate is its named error, never a bare 409; `40001`/`40P01` is 503 with `Retry-After` only after the
    shared helper's bounded reruns; anything else is the generic 500, the driver message never in the body. A use case
    that acts outside the database (a payment, a booking, a message past the outbox) is rerun only with one operation key
    made before the helper — a key generated inside the use case or inside the function given to the helper is a
    finding, and so is a rerun without a key: it answers the contract's `OUTCOME_UNKNOWN` (rule 2). An idempotency
    key is settled by the unique constraint, and the same key with other data is a named error (rule 4).
11. **With a session cookie (a refresh token in a cookie is one), state-changing routes are CSRF-protected**
    by one middleware in `bootstrap/` (`Origin` / `Referer` against exact origins, or a token), and the cookie is
    `HttpOnly`, `Secure`, `SameSite=Lax` or `Strict`, with a `Path`; with a Bearer token in memory and no cookie no such
    check is added. A test sends a write with a valid cookie and a foreign `Origin` (or without the token) and finds 403
    and the data unchanged; no such test is a finding.
