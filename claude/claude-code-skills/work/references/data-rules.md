# Data rules every stack shares: conflicts, reruns, double actions

`fastapi`, `fastapi-sqlalchemy`, `typescript-fastify`, `typescript-drizzle-orm` and the Go page
(`repo-scaffold/references/stack-go.md`) point here; each keeps only its own tool. One text, because copies of a rule
drift at the next change. The contract's side — problem+json, never a bare 409, 503 with `Retry-After` after the
server's reruns, the named error where a repeat could act twice — is `openapi-spec-generator` → Step 6; what a
scenario may rerun is written in its Ошибки table (`clean-architecture-design/references/use-cases-and-boundaries.md` →
Side effects and domain events); this file is how the code keeps both.

| Rule | Python (`fastapi-sqlalchemy`, `fastapi`) | TypeScript (`typescript-drizzle-orm`, `typescript-fastify`) | Go (`repo-scaffold/references/stack-go.md`) |
|---|---|---|---|
| SQLSTATE source | `e.orig.sqlstate` on SQLAlchemy's `DBAPIError`; where the constraint name sits is a version check | the `cause` chain walked by `sqlState(e)` (`typescript-drizzle-orm/references/repository-adapter.md` → Reading the SQLSTATE); the constraint name from the same driver error | `Code` and `ConstraintName` of `*pgconn.PgError`, taken by `errors.AsType`; `pg.Violates(err, "<constraint>")` |
| 1. Named error | `raise BookingOverlap(room_id=…) from e` — a domain exception with fields | `throw new EmailAlreadyTaken(email, { cause: e })` — a class with a literal `kind` | the domain's `ErrNumberTaken`, returned by the repository when `pg.Violates` says so |
| 2. Rerun helper | one async helper wired in `bootstrap/` around the use case, a fresh `AsyncSession` per attempt | `rerunOnConflict(run)` (`repository-adapter.md`), wired in `bootstrap/`, a fresh transaction per attempt | `pg.Rerun`, wired in `internal/bootstrap/` around the use case's method, a fresh `pg.InTx` per attempt |
| 2. No safe rerun | its sibling without the loop: `raise OutcomeUnknown(order_id=…) from e` | `outcomeUnknownOnConflict(run, unknown)` (`repository-adapter.md`) | `pg.NoRerun(run, domain.ErrOutcomeUnknown)`, joined with the cause; a passed request limit ends the same way |
| 3. The 500 | the exception handler for unnamed errors in `bootstrap/` (`fastapi` → Errors as problem+json) | the global error handler's third case (`typescript-fastify` → Errors) | an error without a row in `answerFor` (`internal/bootstrap/problem.go`) |
| 4. Idempotent insert | `insert(...).on_conflict_do_nothing(...)` from `sqlalchemy.dialects.postgresql`, or catch `23505`, then re-select | `.onConflictDoNothing()`, or catch `23505`, then re-read (`repository-adapter.md`) | `ON CONFLICT … DO NOTHING RETURNING …` in the sqlc query; `pgx.ErrNoRows` means the row was there — re-read it |
| 5. Race test | `pytest-patterns`, `asyncio.gather` | `vitest`, `Promise.all` | `testdb.New(t)`, two goroutines, each on its own connection of the pool |

1. **An expected violation becomes a named error.** A unique (`23505`), foreign-key (`23503`) or check (`23514`)
   violation the repository can expect — a duplicate email, a dangling reference, an overlap the database refuses —
   is classified by its SQLSTATE and, when the table has several constraints, its constraint name, never by the
   message: the message changes with the driver version and the server's locale, and a duplicate slug must not be
   reported as a duplicate email. The repository (or the db-error helper it calls, never a route) raises a named
   error with fields and the driver error as its cause; the answer is the status the contract gives that named
   error — never a bare 409 from a SQLSTATE, which the contract does not declare and no client can tell apart. A
   check violation is usually a bug — the entity should have refused first — so rethrow it unless the schema names
   it as an expected refusal. Keep an app-side pre-check if it gives a nicer error, and classify the violation as
   well: two instances can pass the check together.
2. **A serialization failure or deadlock is rerun, whole, a bounded number of times — when a second run is safe.**
   `40001` and `40P01` propagate unchanged from the repository: the repository never loops, and the use case knows no
   driver codes. One shared helper, wired in `bootstrap/` around each use case whose transaction can lose to a
   concurrent one, reruns the use case's whole run — load → decide → save, with a fresh session or connection — three
   times with a short random wait. Never one statement: the decision was made on rows the lost transaction read, so
   replaying only the write keeps the stale decision. What is left after the attempts is the contract's 503 with
   `Retry-After`, written by the error handler, never by the helper.
   - **Safe** is a use case where no action outside this database — a payment, a booking at a partner, a message —
     can happen twice. One of three: it has no such action; the action leaves through the outbox, whose row is written
     in the same transaction; or the call carries one key for all attempts and the outside system deduplicates on it.
     A rollback takes back the rows, never the charge.
   - **The key is made once, before the helper**, and reaches the use case in its input: the client's
     `Idempotency-Key`, or one built from an id stored before the request (`order:<id>:capture`). Made inside the use
     case, or inside the function handed to the helper, it is a new key on every attempt, and the second attempt
     charges again. A key the server invents for this one request does not count: the client never sees it, so the
     repeat that `Retry-After` asks for would come with another.
   - **A rerun decides anew.** When it refuses what the lost attempt had already done outside — the last seat went to
     the other request — the use case undoes that action under the same key, by the architecture's compensation helper.
   - **Not safe — not rerun.** The use case is wired without the loop, and a lost transaction becomes the contract's
     named error «исход неизвестен, проверьте перед повтором» (`OUTCOME_UNKNOWN`), never the 503: `Retry-After` would
     ask the client for the second charge. A call to the partner that timed out without a key gets
     the same answer: in Go `pg.NoRerun` gives it, in Python and TypeScript the partner's adapter raises that error.
     The contract has no such error — the unit stops with that question; it does not pick 503 or 500 by itself.
3. **Anything else propagates unchanged** and ends as the contract's 500; the client gets the generic `detail`. The
   log line of a database error names its class, SQLSTATE and constraint — never the driver's message, its `detail`
   or the parameters: they quote the row (a duplicate's `detail` carries the email), and the ORM copies the
   parameters into its own message and so into the traceback. Any other error is logged with its message, cause and
   stack. The driver message never reaches a client answer either — it carries SQL and parameter values. An
   unexpected constraint violation is this case, not a 409. Never swallow a driver error (`except Exception: pass`,
   an empty `catch`) and never re-raise it as the answer.
4. **A double action is settled by a unique constraint.** An idempotency key (a create with `Idempotency-Key`) or
   any «only once» action is stored under a unique index; the insert does nothing on conflict (or catches `23505`)
   and re-reads the winner. Never an in-process map — a second instance or a restart does not see it — and never a
   read-then-insert alone: two requests read «absent» together.
   - **Same key, same request**: the replay returns the first call's status and resource instead of a conflict.
   - **Same key, other data** is the contract's named error (`IDEMPOTENCY_KEY_REUSED`), never the first result, which
     would tell the client its new request was done. A fingerprint of the request — SHA-256 of its path parameters and
     validated body, keys sorted — is stored with the key, and every replay compares it, the loser of a race included.
   - The contract has no such error, or the table has no column for the key or the fingerprint — the unit stops with
     that question: the columns come from `db-schema-design` (`references/schema-patterns.md` → An action that happens
     once), not from the unit.
5. **The race test proves it** — `typescript/references/shared-test-rules.md` → 2: two concurrent calls, each with
   its own session or connection, then count the effect.
