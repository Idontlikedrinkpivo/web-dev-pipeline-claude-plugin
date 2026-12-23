---
name: typescript-fastify
description: >-
  Internal: Fastify rules (routes from openapi.yaml, problem+json errors, contract test); read by work's executors
  before Fastify code.
disable-model-invocation: true
---

# Fastify

## Essentials

Read first, in full; the sections below hold the detail — the packet names the ones this unit needs.

- A handler parses, calls one use case or query, maps the result; no business rule, no error body built in a route
  → Rules 2, The reviewer checks 1.
- One global handler renders the contract's Problem; a client's bad input is never a 500, an unknown error a generic
  500 → Errors.
- Every status a route answers is one the contract declares: a duplicate is a named error, never a bare 409; `40001`
  / `40P01` is 503 only after the bounded reruns → Errors, The reviewer checks 2.
- A cursor is decoded inside `try` and checked for shape, types and sort before the query — else the 400
  → Collections and cursors.
- An idempotency key or a duplicate is settled by the database constraint, never an in-process map
  → Idempotency keys.
- A write takes the contract's fields by name; the request schema refuses extra fields, so an owner or role sent is
  refused → The reviewer checks 10.
- Auth runs in a hook before validation on the prefix it protects; 401 missing, 403 not allowed → Rules 9.
- With a session cookie: `HttpOnly`, `Secure`, `SameSite`, and one CSRF hook in `bootstrap/` for every write
  → Rules 9, The reviewer checks 11.
- Passwords with Argon2id, a dummy hash for an unknown email, login rate-limited → The reviewer checks 9.
- A route keeps the contract's `operationId` and `tags`; the contract test stays green, never loosened
  → The contract test.

## Which contract and layout apply

The cases (architecture document, Framework-first, existing repo) and the contract's authority are in
`typescript/references/which-layout-governs.md`, shared by the backend and test skills of both stacks — read it
first. Fastify's placement in them:

- **An architecture document exists**: routes live where the §5 tree puts the HTTP adapter; a handler parses,
  calls one use case or query (at Modest a read is a query function in the adapters, no use case), and maps the
  result. Named errors map to statuses through the architecture's «Named error → HTTP» table — one module, an
  exhaustive `switch` over the errors' `kind` with `assertNever`, never a mapper per route (`typescript` →
  «Every named error is its own type», «One translation of failures to answers»).
  A failure of an outside call reaches the handler wrapped with its `cause`; where the client only sees a generic
  answer, the handler writes one warn line with the cause's name — never keys, addresses or secrets.
- **Framework-first**: the request and response schemas are the boundary.
- **Existing repo**: also its error body, validation status, casing and page shape, even where they differ from
  the spec defaults above; do not migrate the contract unasked. A new rule goes into the service or a domain module
  with no Fastify, Drizzle or Zod import.

## Rules

1. Read the owning package first: Fastify version, type provider, schema style, helpers, errors,
   lifecycle, test utilities. A second provider or schema style means two validation paths and two
   error shapes. Zod projects: [references/zod-type-provider.md](./references/zod-type-provider.md).
2. One explicit handler per route, no generic request executor, so schema, statuses, and inferred
   types stay visible where the route is declared. The handler holds no business rule.
3. A route implementing a spec operation carries its `operationId` and `tags` verbatim (and
   `summary` when present): `operationId` becomes the method name in generated clients. Change the
   spec first when the contract changes.
4. Internal refactors keep the public contract: paths, statuses, field names, error codes and
   bodies, headers. Suggested contract changes go into the answer as proposals, not into the diff.
5. Reuse registered schemas, format validators, auth hooks, and the global error handler; a duplicate
   schema `$id` is rejected at registration and a second handler answers the same failure twice.
6. Derive TypeScript types from the route schemas (or from the spec by a generator) when that is the
   project's pattern, so type and runtime validation cannot drift.
7. Plugins only for a real encapsulation, lifecycle, or shared-dependency need. Every plugin opens an
   encapsulation context; wrap with `fastify-plugin` only when its decorators or hooks must
   intentionally escape it. Add a close hook only for a resource the plugin owns.
8. Build the app in one module, call `listen` only in the entry point, so tests build the server with
   `inject` and no port. Wire use cases and adapters in the composition root, not inside plugins.
9. Auth: reuse the existing auth plugin or permission helper. Missing or invalid credentials are 401,
   missing permission 403. An auth check that must precede body validation runs in a hook that runs
   before validation, registered on the prefix it protects so sibling route plugins inherit it. Implementing
   registration, password login, tokens or a route guard: read [references/auth.md](./references/auth.md) —
   libraries, the timing-safe check, explicit algorithms, roles read from the database, rate limits.
   When architecture §1 sends the session as an API cookie (`react` → «The browser keeps no secret»), the cookie is `HttpOnly` (no script
   reads it), `Secure` (never over plain HTTP), has a `Path` scoped to the API and `SameSite=Lax` or `Strict`;
   and every state-changing route (POST, PUT, PATCH, DELETE) is guarded against cross-site requests by one
   `onRequest` hook registered once in `bootstrap/` that checks `Origin` (`Referer` when it is missing) against
   the exact allowed origins (settings, the app's own public address among them), or a CSRF token
   (`@fastify/csrf-protection`), as §1 says — never a check per route, which the next route forgets. Refused with the
   contract's 403: any other origin, `null` included, on the login route too, and a request that brings the cookie with
   neither header (a browser sends `Origin` with every write; a script or a test client that signs in by cookie adds
   it). The test: a write with a valid cookie and a foreign `Origin` gets 403, and the data has not changed. The
   reason: a browser attaches cookies to a form another site posts, so the cookie alone proves nothing about who sent
   it, and `SameSite` alone is not enough (older browsers, a sibling subdomain counts as same-site). With a Bearer
   token held in memory nothing is needed: the browser never adds an `Authorization` header by itself, so a cross-site
   post arrives unauthenticated.
10. Reuse canonical identifiers; change the id format only when the task selects it.

## Errors

- **One global error handler renders the spec's Problem shape** as `application/problem+json`;
  statuses come from the spec. Handlers and hooks throw named errors; they never build error bodies.
- Three cases in the handler: validation errors — the framework's schema and a schema parse inside a
  handler alike — with the status, `code`, and per-field list the contract defines (a brownfield repo
  without a contract: its own 400 or 422; a client's bad input is never a 500), named errors (status from the mapping table, or the existing `AppError`
  hierarchy in a brownfield repo), everything else (log it; 500 with a generic `detail`, never the
  internal message, stack, or SQL).
- A database conflict is answered the way the contract declares it, the same in both stacks
  (`work/references/data-rules.md`): an expected duplicate or dangling reference reaches the
  handler as its named error, never a bare 409 (rule 1); a `40001` / `40P01` left after the `bootstrap/` helper's
  bounded reruns is the contract's 503 with `Retry-After`, recognised through the persistence error helper
  (`sqlState`, rule 2); a use case that acts outside the database past the outbox, with no operation key,
  is not rerun and answers the contract's `OUTCOME_UNKNOWN` instead of the 503 (rule 2); any other driver error is
  the third case, logged by class, SQLSTATE and constraint, the 500 (rule 3).
- Every extension member an error can emit (`errors`, `retryable`, a context key) is declared in the
  spec's Problem schema and in the shared route response schema, or the serializer strips it. Do not
  open the schema to let undeclared members through; error context is not spread into the body
  unless the schema declares that member. 5xx context goes to logs only.

## Collections and cursors

- Page shape, parameter names, `limit` default and maximum come from the spec, including how the
  last page is marked; brownfield: the repo's existing casing and envelope. With neither a spec nor
  a precedent: `items` plus a next-cursor field that is null on the last page, in the repo's casing,
  no success/data wrapper. Never offset paging when the contract is keyset.
- The cursor is opaque (base64url of the last row's sort values plus the sort it was issued for),
  carries values at the column's full stored precision, and is **validated before it reaches the
  query**: decode inside `try`, check it is an object of the expected shape, each value has the
  column's type, and its sort equals the request's sort. Anything else is the spec's 400, never a 500.

```typescript
function decodeCursor(raw: string, sort: Sort): Cursor {
  let v: unknown
  try { v = JSON.parse(Buffer.from(raw, 'base64url').toString('utf8')) }
  catch (e) { throw new InvalidCursor('undecodable', { cause: e }) } // options second (`typescript` → errorClassNames)
  if (!isCursorFor(v, sort)) throw new InvalidCursor('shape') // shape, value types, same sort
  return v
}
```

The cursor is not signed: it only says where the caller's own page continues, and every query still applies the
caller's access predicate.

## Idempotency keys

When the spec (or the task) declares an `Idempotency-Key` header on a create: requests without it
behave as before; with it, the key is stored under a unique index and a replay returns the first
call's status and resource instead of a conflict. The race is settled by the unique constraint, never an
in-process map or a read-then-insert alone (`work/references/data-rules.md` → rule 4; the
insert itself is `typescript-drizzle-orm`'s). A repeat whose stored fingerprint differs from the request's is the
contract's named error.

## Versions side by side

Only for an API with external consumers — its spec carries the contract's own SemVer with the major
in the path (`openapi-spec-generator` → Contract version). An API called only by the project's own
client has no version prefix: a breaking change ships with the client in the same release.

A breaking change (renamed or removed field, changed status) ships as the next major path prefix
(`/api/v2`) registered next to the old one, with its own schemas and the same use cases or services;
the old major keeps its schemas and tests unchanged and stays until the sunset the spec announces —
its removal is its own change, never part of the one that adds the new major. No header or
query-parameter versioning unless the repo already does it. Both majors use the one global error
handler; `Location` headers point into the major that created the resource.

## Service endpoints, logs and shutdown

The platform the service is handed to probes it, scrapes it, collects its stdout and stops it with SIGTERM. The code
for all four is written once, in `bootstrap/` and the entry point, from
[references/service-endpoints.md](./references/service-endpoints.md) — read it before touching them.

- `GET /health/live` touches nothing; `GET /health/ready` checks the database (2 s) and each store the app cannot
  serve without, never a partner's API; `GET /metrics` serves the app's own `prom-client` registry with
  `http_request_duration_seconds` labelled by the route template. The three sit outside the contract
  (`NOT_IN_CONTRACT`) and outside auth.
- Logs are the built-in pino logger, one JSON object per line with `time`, `level`, `msg`, `logger`, `request_id`
  and `err` (for a database error: class, SQLSTATE and constraint only); code logs through `request.log` or a child of `app.log`, never `console`. No secret, token or personal
  data in a line.
- The entry point owns SIGTERM and SIGINT: `app.close()` within `SHUTDOWN_TIMEOUT_SEC`, a resource closed in an
  `onClose` hook, exit 0.
- `/metrics` also carries `app_build_info` (`APP_VERSION`, `CI_COMMIT_SHORT_SHA`) and `db_pool_connections`. No
  `@fastify/swagger-ui` in production: the docs site shows the contract.

The config module holds these too (`deploy-topology` → `references/env-and-config-contract.md` → What the
application's code holds to):

- A signing or encryption key under 32 characters, or a placeholder (`change-me`), stops the start like a missing
  one. The first administrator comes from variables out of a Secret, never a default in code or a migration.
- Each integration is configured: its URL, connect and response timeouts, its pool's size where it has one, and
  `<INTEGRATION>_ENABLE`. No address or personal email in code or defaults.
- Users' data goes to an outside service only as the requirements or the architecture name it — recipient, purpose,
  data — else the user is asked (`deploy-topology` → `references/env-and-config-contract.md` → What the application's
  code holds to).
- TLS verification stays on: `rejectUnauthorized: false` and `NODE_TLS_REJECT_UNAUTHORIZED` never appear. A corporate
  CA comes as a file path (`NODE_EXTRA_CA_CERTS`, `<INTEGRATION>_SSL_FILE`).
- Behind a proxy: `TRUSTED_PROXIES` reaches Fastify's `trustProxy`, so the client's address and scheme are believed
  only from those networks; a link for the outside uses `PUBLIC_BASE_URL`.
- Nothing shared lives in the process: sessions, rate-limit counters, locks and caches go to the store
  architecture §1 names, unless its «Решения по NFR» says «одна реплика» with
  the reason. The one exception is the spare login counter while Redis is down (`redis/SKILL.md` → When Redis does
  not answer). In Redis they follow
  `redis/SKILL.md` and its `references/typescript.md`. A scheduled job that works with PostgreSQL takes
  `pg_advisory_lock` and keeps a mark «this period is done» in a table, because a lock does not stop a copy that
  starts after the first has finished; a Redis lock is for a job that does not (`redis/SKILL.md` → Is Redis needed
  here).

## The contract test

`tests/contract/openapi.contract.test.ts` compares the OpenAPI the app builds (`@fastify/swagger` in dynamic mode,
`app.swagger()`) with `documentation/api/openapi.yaml`: every operation the app serves exists there with the same
method, path and `operationId`, the same error statuses, and the same request and success-response schemas. It is
written once from [references/contract-test-template.ts](./references/contract-test-template.ts)
(`repo-scaffold`); a unit that adds or changes a route keeps it green — a red contract test is a route that differs
from the contract, never a reason to loosen the comparison. Routes therefore declare the contract's error statuses
in their `response` schema with the shared Problem schema.

**Version-sensitive points** — [references/version-checks.md](./references/version-checks.md). In a `work` packet
their answers come in `CURRENT LIB DOCS`; where it says `none`, probe the installed version in the project instead
of fetching docs. Outside `work`, read the file and check each point you rely on against the installed version.

## The reviewer checks

1. **A handler parses, calls one use case or query, and maps the result** — no business rule, no body of an error
   built in a route or hook.
2. **Every status a route can answer is one the contract declares for that operation**: a duplicate is a named
   error, never a bare 409 from a SQLSTATE; a serialization failure or deadlock is 503 with `Retry-After` only
   after the bounded reruns, and `OUTCOME_UNKNOWN` where an outside action has no operation key
   (`work/references/data-rules.md` → rule 2).
3. **A cursor is decoded inside `try` and checked for shape, value types and sort before the query**; anything else
   is the contract's 400, never a 500.
4. **An idempotency key or a duplicate is settled by the database constraint**, never by an in-process map or a
   read-then-insert alone (`data-rules.md` → rule 4).
5. **Auth runs in a hook before validation, registered on the prefix it protects**; missing credentials 401, a
   missing permission 403.
6. **A new or changed route carries the contract's `operationId` and `tags`**, and the contract test passes.
7. **`/health/live` touches nothing; `/health/ready` checks only stores the app cannot serve without**, each bounded,
   never a partner's API — a partner outage must not take every pod out of rotation.
8. **No metric label or log field comes from raw input**: `route` is the template (`request.routeOptions.url`),
   never `request.url`; no user id, email, token or body in a label or a log line. A label takes a small fixed set of values (the route template, the method, the status class): an id from the path or a user's value in a label makes a new series per value.
9. **A password is hashed with Argon2id** (`@node-rs/argon2` or `argon2`), never a bare `crypto` digest or a
   hand-rolled salt; an unknown email still verifies against a dummy hash, so it costs the time a wrong password
   does. Login and registration are rate-limited by address and by account where architecture §1 puts it — in the
   app, `@fastify/rate-limit` on those routes or the counter of `redis/references/typescript.md`, answering the
   contract's 429 with `Retry-After`. With several copies («Решения по NFR» does not say «одна реплика») the count is
   shared between them, and a test with two instances of the application shows it. The token's session number is
   compared with the user's row on each request, and a test holds a refresh or a login open while the number is raised
   (`references/auth.md` → Ending sessions).
10. **A write takes the contract's fields by name**: the body is never spread into an insert or an update, and a
    field the client may not set — the owner, a role, a status, a price — is not in the request schema, and the
    schema refuses extra fields (`additionalProperties: false`; with Zod the strict object form, `zod-skill` →
    Boundary rules), so a sent one is refused, not stored. A test sends an extra field and finds the contract's
    validation status and nothing stored: with JSON Schema or TypeBox Fastify's default strips the field in silence,
    so the instance takes `ajv: { customOptions: { removeAdditional: false } }`.
11. **With a session cookie (a refresh token in a cookie is one), state-changing routes are CSRF-protected**
    by one hook in `bootstrap/` (`Origin` / `Referer` against exact origins, or a token), and the cookie is
    `HttpOnly`, `Secure`, `SameSite=Lax` or `Strict`, with a `Path`; with a Bearer token in memory and no cookie no such
    check is added. A test sends a write with a valid cookie and a foreign `Origin` (or without the token) and finds 403
    and the data unchanged; no such test is a finding.
