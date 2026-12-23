---
name: zod-skill
description: >-
  Internal: Zod at the boundary (parse untrusted input once, no zod in the domain); read by work's executors before
  zod code.
disable-model-invocation: true
license: MIT
compatibility: "TypeScript projects using zod"
metadata:
  author: Anivar Aravind
  author_url: https://anivar.net
  upstream_version: 1.1.0
  tags: zod, validation, schema, typescript, parsing, boundaries, testing
---

# Zod

Adapted from Anivar Aravind's zod skill (MIT, see `LICENSE`).

Zod validates at **runtime** data the app does not control: request bodies, query strings, forms,
env vars, external API responses, queue messages. Compile-time-only types stay plain TypeScript.

**Which layout applies.** The cases (architecture document, Framework-first, existing repo) are in
`typescript/references/which-layout-governs.md`, shared by the backend and test skills of both stacks — read it
first. Zod's placement in them: with an architecture document, schemas live in the adapters the §5 tree names
(HTTP, config, gateways); `domain/` and `application/` never import zod or a wire schema — the boundary lint refuses
it (`clean-architecture-design/references/machine-checkable-boundaries.md`). At Framework-first the route's schema
is the boundary and there is no separate input type. In an existing repo, keep its schema files and the types its
services already take.

## Essentials

Read first, in full; the sections below hold the detail — the packet names the ones this unit needs.

- Parse once, at the entry point; no service or repository parses again — two error paths, the second a 500
  → Boundary rules.
- A request body or query is the strict object form: an undeclared owner, role or price is refused, not stored;
  responses stay non-strict → Boundary rules.
- `safeParse` for untrusted input, a throwing `parse` only for startup config; never throw in a refinement
  → Boundary rules.
- The use case gets its own input type, mapped from the parsed value without a cast; `domain/` never imports zod
  → Boundary rules.
- Wire types come from the schema or the generated contract, never a hand-written mirror → Boundary rules.
- A failed parse is the contract's validation Problem, built by the global handler; no raw input or issues in a
  response or a log → Failure response.
- A new enum value is safe in a request, not in a response: a client that does not know it must read it as unknown,
  not fail → Schema evolution and tests.
- Tests go through `safeParse` and assert issue path and code, unknown keys included → Schema evolution and tests.

## Boundary rules

- **Parse once, at the boundary.** The entry point turns `unknown` into a typed value; nothing
  further in sees `unknown`, and no service or repository parses again (two error paths, the second
  usually a generic 500).
- **The use case receives its own input type**, declared in `application/`. The HTTP adapter maps
  the parsed wire value to it (snake_case wire names to the input's names, strings to value objects),
  so a wire rename never reaches the domain. Keep the mapping type-checked: the schema's output must
  be assignable to the input type without a cast.
- **Wire types come from the schema** (`z.infer` / output type) or from the spec by a generator,
  never a hand-written interface that mirrors a schema.
- **`safeParse` for untrusted input**; a throwing `parse` only for startup config, where crashing is
  the point. Never throw inside a refinement or transform; report an issue through the context.
- **A request body or query refuses unknown keys.** Use the strict object form for request schemas, so a sent
  field the contract does not declare — an owner, a role, a price — is refused with the validation answer, not
  dropped or stored, and the emitted JSON Schema carries the contract's `additionalProperties: false`
  (`typescript-fastify` → check 10). Plain object schemas strip unknown keys silently. Which helper
  the installed major names for it is a version check (`references/version-checks.md` → Object strictness).
  Response schemas and external API responses stay non-strict: a partner adding a field must not break the parse —
  nor may a new status of theirs (→ Schema evolution and tests).
- **Fastify routes:** the route `schema` through the Zod type provider parses, not `safeParse` in the
  handler (`typescript-fastify`). Env: once at startup, fail fast with every bad variable named.
  External API responses: right after fetch, log the mismatch with the schema name. DB rows from a
  typed ORM need no second parse.

## Failure response

A request that fails its schema answers with the body and status `documentation/api/openapi.yaml` declares for a
field validation failure (a Problem with per-field errors as `application/problem+json`); malformed
JSON gets the spec's status for an unparsable request. In a brownfield repo: the status and body its
error handler already sends. The global error handler builds it, never the route:

```typescript
const result = CreateUserBody.safeParse(input) // outside Fastify: a handler or middleware
if (!result.success) throw new RequestValidationFailed(toFieldErrors(result.error)) // field paths + messages
await registerUser.execute(toRegisterUserInput(result.data)) // use case gets its own type
```

- Never return raw issues or attach raw input to issues outside development (passwords, tokens, PII
  end up in logs and responses). Log structured: request id, schema name, failing field paths.

## Schema evolution and tests

- **What is safe to add depends on the direction.**
  - *What the server accepts* may widen at once: a new optional field, a looser constraint, a new enum value — every
    request sent before still parses. Narrowing it breaks callers, and so does removing a field: the strict schema
    refuses a client still sending it.
  - *What the server sends* may gain a field, because response schemas are non-strict. A new value of a closed set (a
    status, a type, a union member) is safe only for a client that expects unknown ones: in any other the enum schema
    refuses the whole response — one order with the new status empties the list — or an exhaustive `switch` throws
    while rendering and takes the page down. A field that may now be absent or `null` breaks a client the same way; a
    removed one fails silently.
  - A change that breaks ships optional or deprecated first; the removal waits for the next major.
- **Before a new value goes out in a response, list who reads the field** and what each does with a value it does not
  know. The changelog type stays «добавляет», with no new API path (`doc-versioning/references/change-types.md`).
  - The project's web client ships its handling in the same release. A tab opened earlier runs the old build until it
    is reloaded: with an unknown branch it shows the neutral label; released without one, it fails on that screen until
    the reload («Повторить» does not help, the build is the same).
  - An installed app, a partner, another service: the value goes out once they read it or have an unknown branch.
    Until then the server sends the known value the user picks as the nearest, and the exact one in a new optional
    field.
- **A closed set read from a server released apart has an unknown branch** — the web client included, for its open
  tabs; a partner's status read by the backend too. The boundary turns a value it does not know into `"unknown"`, a
  member of the client's own union, so the `switch` inside stays exhaustive and the next contract value still breaks
  the build:

  ```typescript
  // parsed by a schema; ORDER_STATUSES comes from the generated contract
  const status = z.enum(ORDER_STATUSES).or(z.string().transform(() => "unknown" as const))

  // typed by the generated client, which checks nothing at run time
  const KNOWN = { new: true, paid: true } satisfies Record<OrderStatus, true>
  const isKnown = (value: string): value is OrderStatus => Object.hasOwn(KNOWN, value)
  const readStatus = (value: string) => (isKnown(value) ? value : "unknown") // `string` on purpose
  ```

  - Unknown shows a neutral label, offers no action that depends on the value, is never taken for a known one (an
    unknown payment status is not «paid») and is never sent back.
  - Not `.catch("unknown")`: it also hides a missing field or a wrong type. Not `LABELS[status] ?? "…"` on the
    generated type: the lint calls that fallback unnecessary, and the next edit removes it.
- Test through `safeParse`. Cover valid data, each invalid case, and boundaries (min/max, empty,
  optional vs nullable, unknown keys). Assert on issue path and code, not message text, unless the
  message is the contract. For boundary code, test the handler's error response too.

## On the frontend

A form's format rule comes from the schema generated from the contract (or the one rules module the domain model's
«Кто ещё применяет» names), never a regex typed into the form — a copy of a server rule drifts from it (`react` →
«A form is one library (React Hook Form) and one schema»).

**Version-sensitive points** — [references/version-checks.md](./references/version-checks.md). In a `work` packet
their answers come in `CURRENT LIB DOCS`; where it says `none`, probe the installed version in the project instead
of fetching docs. Outside `work`, read the file and check each point you rely on against the installed version.

## The reviewer checks

1. **Untrusted data is parsed once, at the entry point**; no service or repository parses it again.
2. **The use case receives its own input type**, mapped from the parsed wire value without a cast.
3. **Wire types come from the schema or the generated contract**, never a hand-written interface mirroring one.
4. **`safeParse` for untrusted input**, a throwing `parse` only for startup config; no throw inside a refinement or
   transform.
5. **No raw input or raw issues in a response or a log line** — field paths and the schema name only.
6. **A form's format rule comes from the generated schema or the rules module**, never a regex typed into the form.
7. **A request schema is the strict object form**, so an undeclared field is refused, not dropped or stored.
8. **A closed set read from a server released apart has an unknown branch**, made at the boundary; a diff that adds a
   value to a response names the clients that read it.
