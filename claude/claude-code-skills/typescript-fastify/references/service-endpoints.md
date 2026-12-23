# Service endpoints, logs and shutdown — the Fastify form

Read this when writing or changing `bootstrap/` (`repo-scaffold` writes it once), the logger options, the entry
point or a readiness check. What the platform expects of every service is fixed in `repo-scaffold` → SKILL.md §5;
this is how Fastify does it. The file names are the architecture §5 tree's — `bootstrap/…` and `src/index.ts`
below are only the defaults (a flat tree has, say, `src/server.ts`, `src/service-routes.ts`); adding these files to
an existing project is a changed architecture decision (`pipeline` → `references/decision-changes.md`).

Contents:

- The logger and the request id — inside `buildServer()` in `bootstrap/server.ts`
- The service routes and the histogram — `bootstrap/service-routes.ts`
- The entry point — the one file that calls `listen` (`src/index.ts`)
- Configuration
- The check

## The logger and the request id — inside `buildServer()` in `bootstrap/server.ts`

```typescript
import { randomUUID } from "node:crypto"
import { STATUS_CODES } from "node:http"

import Fastify, { type FastifyBaseLogger, type FastifyInstance, type FastifyReply, type FastifyRequest,
  LogController } from "fastify"
import { stdSerializers } from "pino" // list pino in package.json: the err serializer hands it the other errors

// A database error quotes row values in its message, its `detail`, the query's parameters and so in its stack: the
// log gets the codes. Follows `cause`, where Drizzle keeps the driver's error.
function databaseError(error: unknown): { sqlstate?: string; constraint?: string } | undefined {
  let found: { sqlstate?: string; constraint?: string } | undefined
  const chain = new Set([error]) // a Set also visits what is added while it is walked, and each error once
  for (const current of chain) {
    if (typeof current !== "object" || current === null) continue
    if ("severity" in current && "code" in current && typeof current.code === "string") { // the driver's own error
      found = { ...found, sqlstate: current.code }
      if ("constraint" in current && typeof current.constraint === "string") found.constraint = current.constraint // pg
      if ("constraint_name" in current && typeof current.constraint_name === "string") // postgres
        found.constraint = current.constraint_name
    } else if ("query" in current && "params" in current) found ??= {} // Drizzle's wrapper: its text holds the values
    if ("cause" in current) chain.add(current.cause)
    if (current instanceof AggregateError) for (const one of current.errors) chain.add(one)
  }
  return found
}

// Fastify's own lines that quote the whole address or the raw request: they keep the route template and a code
class QueryFreeLog extends LogController {
  override replyAlreadySent(_error: Error, request: FastifyRequest, reply: FastifyReply) {
    reply.log.warn({ route: request.routeOptions.url }, "reply already sent: a handler lacks `return reply`")
  }
  override headersAlreadySent(error: Error, request: FastifyRequest, reply: FastifyReply) {
    this.replyAlreadySent(error, request, reply)
  }
  override clientError(logger: FastifyBaseLogger, _server: FastifyInstance, error: Error, label: string) {
    logger.trace({ code: (error as NodeJS.ErrnoException).code }, `client ${label}`)
  }
}

const app = Fastify({
  logger: {
    level: deps.logLevel, // LOG_LEVEL, default "info"; the tests pass "silent"
    base: { logger: "<project>" }, // the logger name; replaces pid and hostname
    timestamp: () => `,"time":"${new Date().toISOString()}"`, // ISO-8601 UTC, not epoch milliseconds
    formatters: { level: (label) => ({ level: label }) }, // "info", not 30
    serializers: {
      // in place of Fastify's own: the address without its query string — a `?token=…` must not reach the log
      req: (request) => ({
        method: request.method,
        url: request.url.replace(/\?.*/, ""),
        host: request.host,
        remoteAddress: request.ip,
      }),
      err: (err) => {
        const database = databaseError(err)
        if (database === undefined) return stdSerializers.err(err)
        // Fastify's type asks for `message` and `stack`; both of the error's own carry the values
        return { type: err.constructor.name, message: "database error", stack: "", ...database }
      },
    },
    // with no message pino copies the error's into `msg`, and Fastify's own error handler passes it as the message
    hooks: {
      logMethod(args, method) {
        const first: unknown = args[0]
        const error = typeof first === "object" && first !== null && "err" in first ? first.err : first
        if (error instanceof Error && databaseError(error)) {
          if (args[1] === undefined || String(args[1]).includes(error.message)) args[1] = "database error"
        }
        method.apply(this, args)
      },
    },
  },
  trustProxy: deps.trustedProxies.length > 0 ? deps.trustedProxies : false, // TRUSTED_PROXIES; empty — believe nobody
  requestIdHeader: "x-request-id", // the caller's id when present...
  genReqId: () => randomUUID(), // ...else a new one
  logController: new QueryFreeLog({ requestIdLogLabel: "request_id" }),
  // An address that cannot be decoded (`/a/%zz`) or a parameter longer than the router takes is refused before the
  // hooks and the error handler; Fastify's own body is not the contract's and quotes the address with its query string
  frameworkErrors: (error, request, reply: FastifyReply) => {
    const status = error.statusCode ?? 500
    void reply
      .header("x-request-id", request.id)
      .code(status)
      .type("application/problem+json")
      .send({ type: "about:blank", title: STATUS_CODES[status], status })
  },
})
app.addHook("onRequest", (request, reply, done) => {
  reply.header("x-request-id", request.id) // echoed, on errors and 404s too
  done()
})
// Fastify's own 404 writes the whole address, query string included, into the log and the body
app.setNotFoundHandler((_request, reply) =>
  reply.code(404).type("application/problem+json").send({ type: "about:blank", title: "Not Found", status: 404 }),
) // the members are those the contract's Problem requires
registerServiceRoutes(app, deps) // before the area routes, so the histogram hook covers them
```

- Every line is then `{"level","time","logger","msg"}`, plus `request_id` inside a request and `err` (`type`,
  `message`, `stack` — pino's serializer) when an error is logged as `{ err }`; a database error has `type`,
  `sqlstate` and `constraint` only.
- A module that logs on its own takes a child logger, `app.log.child({ logger: "<area>.<module>" })`, so the
  `logger` field says where a line came from. Code logs through `request.log` or such a child, never `console`.
- No `transport` and no `pino-pretty` in the app's options: a local `dev` script may pipe through it
  (`tsx watch src/index.ts | pino-pretty`), so every other run writes JSON.
- A log line carries ids and codes — never a secret, a token, a password or personal data: no request body, no
  `authorization` or `cookie` header, no query string. The `req` serializer, the two handlers above and
  `QueryFreeLog` see to it; code of the project names the route template, never `request.url`.
- A database error keeps its class, SQLSTATE and constraint name (`work/references/data-rules.md` → rule 3): pino's
  serializer would copy `detail`, `params` and every `cause`'s message. Give the error as `{ err }`, never formatted
  into the message or another field — the serializer and the hook look only there. `severity`, `query` and `params`
  are `pg`'s and Drizzle's names: with another driver in §1, log a real duplicate insert and read the line. The pool's
  warning below may keep `err.message`: a lost connection's message names no row.
- `LogController` exists in recent Fastify 5 releases; an older one takes `requestIdLogLabel` as a top-level option
  (`version-checks.md`) and cannot replace its own lines, so upgrade it rather than drop `QueryFreeLog`.

## The service routes and the histogram — `bootstrap/service-routes.ts`

```typescript
import type { FastifyInstance, LogLevel } from "fastify"
import { collectDefaultMetrics, Gauge, Histogram, Registry } from "prom-client"

export type CheckState = "up" | "down"
/** Each store the app cannot serve without, by name: `{ db: "up" }`. Never a third-party API. */
export type ReadinessChecks = () => Promise<Record<string, CheckState>>

export type ServiceDeps = {
  ready: ReadinessChecks
  build: { version: string; commit: string } // APP_VERSION, CI_COMMIT_SHORT_SHA of the image, through the config module
  poolStats: (() => { total: number; idle: number; waiting: number }) | undefined // undefined: no database
}

const SERVICE_PATHS = new Set(["/health/live", "/health/ready", "/metrics"])
/** The levels quieter than warn: the service routes follow the app down to them. */
const QUIETER_THAN_WARN: Partial<Record<string, LogLevel>> = { error: "error", fatal: "fatal", silent: "silent" }

/** "up" when the check settles within the bound, "down" when it fails or hangs — a hung pool must not hang the probe. */
export async function probe(check: () => Promise<unknown>, ms = 2000): Promise<CheckState> {
  let timer: NodeJS.Timeout | undefined
  const late = new Promise<CheckState>((resolve) => {
    timer = setTimeout(resolve, ms, "down")
  })
  try {
    return await Promise.race([check().then(() => "up" as const, () => "down" as const), late])
  } finally {
    clearTimeout(timer)
  }
}

/** /health/live, /health/ready, /metrics and the request-duration histogram. Register before the area routes. */
export function registerServiceRoutes(app: FastifyInstance, { ready, build, poolStats }: ServiceDeps): void {
  const registry = new Registry() // one per app: tests build many servers, and the global one refuses a second metric
  collectDefaultMetrics({ register: registry })
  new Gauge({
    name: "app_build_info",
    help: "The running build",
    labelNames: ["version", "commit"] as const,
    registers: [registry],
  }).set(build, 1)
  if (poolStats !== undefined) {
    new Gauge({
      name: "db_pool_connections",
      help: "Database pool connections by state",
      labelNames: ["state"] as const,
      registers: [registry],
      collect() {
        const { total, idle, waiting } = poolStats()
        this.set({ state: "total" }, total)
        this.set({ state: "idle" }, idle)
        this.set({ state: "waiting" }, waiting)
      },
    })
  }
  const duration = new Histogram({
    name: "http_request_duration_seconds",
    help: "HTTP request duration by route template",
    labelNames: ["method", "route", "status_code"] as const,
    registers: [registry],
  })
  app.addHook("onResponse", (request, reply, done) => {
    const route = request.routeOptions.url ?? "unmatched" // the template; never request.url — no unbounded labels
    if (!SERVICE_PATHS.has(route)) {
      duration.observe({ method: request.method, route, status_code: String(reply.statusCode) }, reply.elapsedTime / 1000)
    }
    done()
  })

  // Probes every few seconds would flood the log: the service routes log at warn, or quieter when the app is
  // (a route's own level overrides the app's, so the tests' "silent" must reach it too).
  const quiet = { logLevel: QUIETER_THAN_WARN[app.log.level] ?? "warn" }
  app.get("/health/live", quiet, () => ({ status: "ok" })) // touches nothing: a database outage must not restart every pod
  app.get("/health/ready", quiet, async (request, reply) => {
    const checks = await ready()
    if (!Object.values(checks).includes("down")) return { status: "ready" }
    request.log.warn({ checks }, "not ready")
    return reply.code(503).send({ status: "not ready", checks })
  })
  app.get("/metrics", quiet, async (_request, reply) => reply.type(registry.contentType).send(await registry.metrics()))
}
```

- The three routes answer their bodies themselves: they are status answers outside the contract, not errors, so
  the global error handler and the Problem body do not apply. No auth hook covers them — register the auth hook on
  the API prefix, not the root.
- They are in the contract test's `NOT_IN_CONTRACT`; no spec operation describes them.
- A new store the app cannot serve without (object storage, a queue) adds one key to `ready`; a partner's API never
  does — its outage would take every pod out of rotation at once. A new route needs nothing here.

## The entry point — the one file that calls `listen` (`src/index.ts`)

```typescript
import { Pool } from "pg" // the driver §1 «Стек» names

import { loadConfig } from "./bootstrap/config.js"
import { buildServer } from "./bootstrap/server.js"
import { probe } from "./bootstrap/service-routes.js"

const config = loadConfig(process.env)
const pool =
  config.databaseUrl === undefined
    ? undefined
    : new Pool({ connectionString: config.databaseUrl, connectionTimeoutMillis: 5000 }) // unset, it waits for ever
const app = buildServer({
  logLevel: config.logLevel,
  trustedProxies: config.trustedProxies,
  ready: async () => ({ db: pool === undefined ? "down" : await probe(() => pool.query("select 1")) }),
  build: { version: config.appVersion, commit: config.commitSha },
  poolStats: pool && (() => ({ total: pool.totalCount, idle: pool.idleCount, waiting: pool.waitingCount })),
  // ...the dependencies the routes take
})
// A connection the server closes (a restart, a failover) raises `error`, and an `error` nobody listens to ends the
// process. The pool reports an idle connection; a checked-out one (a transaction) needs a listener of its own.
pool?.on("error", (err) => {
  app.log.warn({ reason: err.message }, "idle database connection lost") // not { err }: pg puts the client on it
})
pool?.on("connect", (client) => {
  client.on("error", () => {
    // nothing to do here: the transaction's next query fails and is logged with its request
  })
})
app.addHook("onClose", async () => {
  await pool?.end() // after the last in-flight request
})
await app.listen({ host: "0.0.0.0", port: config.port })

function shutDown(signal: NodeJS.Signals): void {
  app.log.info({ signal }, "shutting down")
  setTimeout(() => {
    app.log.error({ signal }, `shutdown took longer than ${config.shutdownTimeoutSec} s`)
    process.exit(1)
  }, config.shutdownTimeoutSec * 1000).unref()
  app.close().then(
    () => process.exit(0),
    (err: unknown) => {
      app.log.error({ err }, "shutdown failed")
      process.exit(1)
    },
  )
}
process.once("SIGTERM", shutDown)
process.once("SIGINT", shutDown)
```

- `connectionTimeoutMillis` bounds both opening a connection and waiting for a free one. No pool-wide
  `query_timeout`: it would cut the operations that are long by design — a time limit belongs to the operation.
- The two listeners and the option are `pg`'s. With another driver in §1, find on the installed version what a lost
  connection does, idle and inside a transaction, by restarting the database under the running app.
- Node as PID 1 has no default SIGTERM handling: without these handlers the container ignores the stop and is
  killed at the end of the grace period, mid-request.
- `app.close()` stops accepting (a request that arrives meanwhile gets 503), finishes the in-flight ones, then runs
  the `onClose` hooks — the pool ends there. The timer exits 1 past `SHUTDOWN_TIMEOUT_SEC` and is `unref`'d, so it
  never holds a finished process open.
- A system without a database passes `ready: () => Promise.resolve({})` — ready as soon as it listens.

## Configuration

`LOG_LEVEL` (optional; one of pino's levels, default `info`) and `SHUTDOWN_TIMEOUT_SEC` (optional; a positive
integer, default `25` — under Kubernetes' default 30 s grace period) are entries of the config schema with the other
variables, and the config module parses the environment from it. So is `TRUSTED_PROXIES` (`trustedProxies`: a
comma-separated list of networks, empty by default) and `PORT` (`port`, default `3000`). Each variable is described once, as a schema entry (`block`,
`required`, `secret`, `purpose`, `default`, `prod`, `example`, `details`); a new one is a new entry and
`npm run env:doc`, which re-renders the kit file, DEPLOY.md's tables and `.env.example` — never a hand edit of those
(`deploy-topology` → `references/env-and-config-contract.md`, template `references/env-doc-typescript.md`).
`APP_VERSION` and `CI_COMMIT_SHORT_SHA` (`appVersion`, `commitSha`) come from the image, `dev` and `unknown` outside
one, and are not schema entries. The template's `loadConfig` returns the variables under their own names
(`LOG_LEVEL`): the project's config module gives them the names the entry point above uses, once.

## The check

`repo-scaffold`'s quality gate runs `repo-scaffold/scripts/service_check.py` against the started entry point: the
three paths, the request id echoed and logged, JSON on every line, no query string in the log or the 404 body, exit 0
on SIGTERM within the timeout + 5 s. Run it again after changing any of the code above.
