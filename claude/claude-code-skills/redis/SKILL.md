---
name: redis
description: >-
  Internal: Redis rules (key names, lifetimes, cache, rate-limit counters, locks, sessions, behaviour when Redis is
  down); read by work's executors and reviewers before such code.
disable-model-invocation: true
---

# Redis in a web application

Redis here holds what several copies of the server must share and what may be lost: a cache, counters, locks,
sessions, messages that something changed. The facts of the business live in PostgreSQL.

## Essentials

Read first, in full; the sections below hold the detail — the packet names the ones this unit needs.

- Every key gets its lifetime in the same command that creates it — a crash between two commands leaves a key that
  never goes away: a full memory, or a user locked out for good. → Keys and lifetimes
- A key carries everything the value depends on: the user or role when the answer differs by them, every filter, the
  format's version — a missing part serves one person's data to another. → Keys and lifetimes
- Each use says what happens when Redis does not answer, and the code does that: a cache goes to the source, the login
  limit counts in the process's memory, a lock is not taken, a session answers 503. → When Redis does not answer
- Short timeouts are set by hand — the clients' defaults keep a request waiting for seconds or for ever. A lock's
  commands are never repeated: a repeat hears «busy» from its own lock. → The client
- The right to see the data is checked before the cache is read, and data that may not lag is not cached — a hit goes
  past every check the source would make. → Cache
- The cache is cleared after the commit, not before it — a read in between puts the old value back. → Cache
- A counter is raised first and compared after, in one atomic step — «read, compare, add» lets parallel requests
  through. → Counters
- A lock has a lifetime and a random token, and is released only if the token is still yours — otherwise you release
  the next owner's lock. → Locks
- A session is extended by `EXPIRE` alone, its value never written again — a rewrite brings a signed-out session back.
  → Sessions
- A lock stops a second run beside the first, not one after it: a scheduled job also keeps a mark «this period is
  done». Money and uniqueness are a constraint in PostgreSQL. → Locks
- `KEYS`, `FLUSHDB`, `FLUSHALL` appear nowhere, tests included — the first stops the server for everybody, the others
  wipe somebody else's data. → Tests

## Is Redis needed here

Redis is a decision of the architecture (foundation §1 «Хранилища» and «Решения по NFR»), not of a unit. Where it is
not there, do not add it: say in the report what is missing.

| The need | What to take |
|---|---|
| One run of a scheduled job among several copies, the job works with PostgreSQL | `pg_advisory_lock` and the mark «this period is done» (→ Locks) in a table — no new store |
| «Not twice»: a payment, a booking, a repeated request | a unique constraint, an idempotency key in PostgreSQL |
| A limit of requests, a cache, sessions shared by several copies | Redis, if the architecture has it |
| A queue of background tasks | a table in PostgreSQL, a worker takes a row with `FOR UPDATE SKIP LOCKED`; Redis only where the architecture says that the measured load is more than the database holds |
| Updates that reach the screen at once, with several copies of the server | Redis pub/sub between the copies, if the architecture has it; one copy needs no store |
| One copy of the server, and §1 says «одна реплика» with the reason | the process's memory, with a size limit and a lifetime |

**A message may be lost, the data may not.** Pub/sub delivers at most once: a copy that was reconnecting never hears of
the change. So a message says only what changed, and the screen reads the data again after every reconnection. A queue's
task stays a row in PostgreSQL and Redis carries only its id, in a stream with a consumer group: what nobody confirmed
stays there for another worker to claim, so a task done twice must do no harm; a regular pass over the rows picks up what
got lost. A stream has no lifetime, so each `XADD` trims it with `MAXLEN`. A channel's name begins with
`REDIS_KEY_PREFIX` too: channels are common to all the databases of one server.

## Where the code lives

- Redis is an adapter, like the database. `domain/` and `application/` do not import the client: they call a port
  named after the job (`LoanRulesCache`, `ReminderLock`), not after the tool (`RedisClient`). The file comes from the
  architecture's file tree; with no architecture document, the repository's own place for such code.
- One client per process, created at the start and closed at shutdown in `bootstrap/`; in Python a second one, without
  the repeat, for locks (→ The client). A client per request opens a connection each time and runs the server out of
  them.
- Key names are built in one place, by functions; a name typed by hand in two files drifts, and the clearing stops
  finding what the reading wrote.

## Keys and lifetimes

`<system>:<use>:<format version>:<what it depends on>` — for example `library:loan-rules:v1:branch:17`.

- **`<system>`** is the common prefix, from the configuration (`REDIS_KEY_PREFIX`): one Redis often serves several
  systems and stands, and tests give every test its own prefix.
- **The format version** goes up when the shape of the value changes. During an update the old and the new server work
  side by side, and each must read only what it understands.
- **What it depends on** is everything that changes the value: the object, the filters in one fixed order, the page,
  the tenant, the user or role when rights decide what is seen. Long or free-form parts go in as a SHA-256.
- **No personal data or secrets in a name**: names are seen in monitoring and in dumps. An email becomes a hash of the
  normalised email (trimmed, lower case), so `Ann@x.org` and `ann@x.org ` are also one key.
- **A lifetime on every key**, set by the command that writes it (`SET … EX`) or in the same transaction (`INCR` with
  `EXPIRE … NX`). A plain `SET` over a key removes the lifetime it had. The number comes from the requirements or the
  architecture; if neither gives one, choose it, name it as a constant with the reason, and say so in the report.
- **Values** are JSON, read back through a schema. Never `pickle` or anything that runs code when read: whoever writes
  to Redis would run code on the server.
- **Commands and options stay within Redis 7.2**: the customer's server may be older than the one on the stand. Newer
  ones — only when the architecture names the server's version.

## The client

The settings and their code are in the stack's reference: [references/python.md](references/python.md),
[references/typescript.md](references/typescript.md), [references/go.md](references/go.md). Common to all:

- The address comes from `REDIS_URL`. The password is inside it, so it is a secret with no default. TLS is the
  address's `rediss://`, with the certificate check on.
- Connecting and waiting for an answer have their own short limits — a fraction of a second on one network. The whole
  point of a cache is lost if the request waits for it longer than for the database.
- A command that ran out of time is not repeated: it may have been done, and the request has waited enough. One repeat
  after a broken connection is fine for a read, a `SET` and a limit's counter, which at worst becomes stricter by one.
  Where counting twice does harm, the repeat is switched off.
- **Taking, extending and releasing a lock are not repeated.** When only the answer was lost, the lock is already taken,
  and the repeat hears «busy» from its own key: nobody does the work until the lifetime ends, and the log says that
  another copy is running. A repeated release says «lost» in the same way. Without a repeat it is an honest error of
  connection. The Python client needs a second instance for this; node-redis and the Go settings repeat nothing.
- Text from Redis is decoded by the client, in one setting, so that `b"1"` and `"1"` never meet.

## Cache

Cache what is slow and read often, after it was measured or the architecture named it. A quick query by key needs no
cache: it needs an index.

**The right comes first.** Whether this user may see this object is checked before Redis is asked, by the data of the
database: a hit skips the source, and with it a check that lives in the source's query. The role in the key does not
replace it — the key says whose answer this is, not that the right still stands.

1. **Read**: look in Redis; nothing there, an error, or a value that does not pass the schema → ask the source, put
   the answer with a lifetime, return it. An error while putting does not spoil the answer.
2. **«Nothing found» is cached too** when it is asked often, with a short lifetime and as a value of its own, not
   confused with a miss.
3. **Clear after the commit.** Cleared before it, the cache is filled again with the old value by a read in between.
   Clear, do not overwrite: two writers would leave the value of the slower one. If clearing fails, the change still
   stands: log it; the lifetime limits how long the old value is seen.
4. **Every change of the source clears it** — each use case that writes the data, not only the one in front of you.
   Find them by the table, and say in the report which ones you covered.
5. **Deleting a key still leaves a small gap**: a read that started before the commit may write the old value after
   the delete. Where that is acceptable until the lifetime ends, delete the key. Where it is not, or where one change
   touches many keys (pages, filters), use a **group stamp**.
6. **Many misses at once** (the key of a heavy query expired) all go to the database. Let one of them compute: inside
   a process, requests for one key wait for one calculation. Lifetimes get a random addition of about a tenth, so that
   keys written together do not expire together.
7. **Data that may not lag is not cached**: a price at payment, a stock level, a right. How long each group of data may
   lag is in the architecture («Решения по NFR»), and its lifetime is not longer than that, the random addition
   included: a failed clearing (step 3) shows the old value for that long. Where such a read is too heavy without a
   cache, the row's version is part of the key: each change raises it in its own PostgreSQL transaction, and the reader
   takes it from the database first, then looks in the cache.

**The group stamp.** A key per group holds a random value; the stamp is part of every data key of the group. To clear
the group, after the commit delete the stamp — do not write a new one over it: with a full memory Redis still deletes
but refuses to write, and the old value would be seen until its lifetime ends. A read-only replica refuses the
deletion too: that is a failed clearing, as in step 3.

- The reader takes the stamp **before** it asks the source. A late reader then writes under the old stamp, and nobody
  looks there any more; the old keys go away by their lifetimes.
- The stamp is random, not a counter: a counter that expired starts from one and finds old keys again.
- The stamp lives longer than the data. With no stamp, the reader creates one, random again, with `SET … NX` and
  reads back what is there. Nothing there (it was cleared in between) — the reader takes a random stamp it does not
  store, never a constant: what it writes is then found by nobody, not by the next late reader.
- A reader that cannot create the stamp, because Redis is down or refuses to write, goes to the source and caches
  nothing.

## Counters

A limit on requests: at most N in a window, by address, by account, or both.

- **One atomic step**: `INCR` and `EXPIRE … NX` in one `MULTI`, with `TTL` beside them; then compare the new number
  with the limit. `EXPIRE` sent apart can be lost, and the user stays blocked for ever. `NX` keeps the window's end in
  place: without it each new attempt moves it, and a user who keeps trying never gets out.
- **Count before the work**, not after it: a hundred parallel guesses all see «zero so far» if the number is raised
  only after the password check.
- **What counts** is in the requirements: every attempt or failed ones. For «failed ones», raise before the check and
  give back on success — delete the account's counter, never the address's: one valid account would otherwise clear
  the limit for guessing the others.
- **An address and an account are two counters**, with their own limits: guesses come from many addresses at one
  account, and from one address at many accounts. The address is believed only from the trusted proxies.
- **The answer** is the contract's 429 with `Retry-After` from the key's `TTL`. An unknown account answers the same way
  as a known one, or the limit tells which accounts exist.

## Locks

For work that must not run twice at once, when PostgreSQL is not a fit (the table above).

- **Take**: one `SET key token NX PX <lifetime>`, with a new random token per run. Not taken → a scheduled job ends
  quietly with a line in the log; it does not stand in a queue.
- **Release**: a script on the server that compares the token and deletes — never `GET` and then `DEL`, never a bare
  `DEL`. The lock may have expired and belong to another run by now. It is released in `finally`.
- **The lifetime is longer than the work usually takes**, and the work is limited in time itself. Work whose length is
  not known extends the lock while it runs, by a script with the same comparison; a failed extension means the lock is
  lost, and the work stops.
- **«Lost» is not «busy».** At release the script says the lock is not yours: the work ran longer than its lifetime,
  and another run may have gone beside it. That is an error in the log, not a quiet end.
- **A lock lowers the chance of a double run, it does not exclude it**: a pause of the process or a restart of Redis
  loses it. So the work can be repeated without harm, or a constraint in PostgreSQL stops the second result.
- **A run after the first one is not the lock's business.** The copies' clocks differ; the one that wakes a little
  later finds the lock already released and does the whole job again. So a scheduled job keeps a mark «done for this
  period», with the period in its name: looked up after the lock is taken, written when the work succeeded and before
  the lock is released. A failed run leaves no mark, and the next one may try again. The mark lives in PostgreSQL where
  the job's data is there, in the same transaction; otherwise it is a Redis key whose lifetime covers every late or
  repeated start of that period.

## Sessions

Only when the architecture chose server-side sessions. The cookie's rules are the stack's: `fastapi/SKILL.md` → Auth
and configuration, `typescript-fastify/SKILL.md` → Rules, 9.

- The id is at least 128 random bits from the system's generator. The key holds its SHA-256, not the id: a dump of
  Redis then opens nobody's session.
- The value is the user's id and the times, nothing to trust later: the role is read from the database, or a removed
  right works until the session ends.
- Two limits: idle time, extended by use, and an absolute end kept in the value, which no use extends.
- **Extending is `EXPIRE` and nothing else**, for the shorter of the idle time and what is left to the absolute end;
  nothing left → 401. On a key that is gone it creates nothing and answers 0: the session ended a moment ago, so 401.
  Writing the value again (`GET`, then `SET … EX`) brings back a session that a logout deleted in between.
- The id changes at login and when rights change. A live session changes it by `RENAME`: the value and the lifetime go
  along, and a key that is gone is an error, so 401 — never a copy under a new name.
- Logout deletes the key, not only the cookie. No answer from Redis → 503, and the cookie stays: without it a second
  try has nothing to delete, and the user believes a session closed that is not.
- «Sign out everywhere», a changed password and a blocked user end all of the user's sessions: keep a session number in
  the user's row, raise it in the same `UPDATE`, put it into the session, compare on each request. Login takes the
  number from the read that gave it the password hash, not from a later one: otherwise a login with the old password
  that overlaps the change gets the new number. A list of sessions in Redis can lose an entry.

## When Redis does not answer

Decided per use, before the code, in the architecture, and what is written there wins over this table. Where it is
silent, take the table and name the choice in the report:

| Use | With no Redis | Why |
|---|---|---|
| Cache | go to the source; the user sees nothing | it only saves time |
| Limit on ordinary requests | let the request through | a failed helper must not stop the product |
| Limit on login | count in the process's memory by the same limit and window, and raise an alarm: a line at error level and a metric | refusing would let nobody sign in, letting everybody through would open guessing. Stricter — only by a requirement |
| Lock | not taken, the work does not run | two runs at once is what it guards against |
| Session | 503 with `Retry-After`, never 401 | 401 signs everybody out, though their sessions are fine |
| Message about a change, a queue's id | the change and the task are saved all the same; the next reading or pass over the rows finds them | the data is in PostgreSQL |

- **The spare login counter** is asked only after Redis failed: every attempt goes to Redis first, so the shared count
  comes back by itself, with no restart. It follows Counters: raised before the password check, the address and the
  account apart, a window that attempts do not move, the same 429 with `Retry-After`. Its table has a size limit (ten
  thousand entries, say), because the names in it come from outside; when it is full, the ended windows go first, then
  the one nearest its end — never a refusal to newcomers. It is not cleared when Redis returns: the entries end with
  their windows, and a Redis that comes and goes does not give a new set of attempts each time. The limit is then
  every process's own and starts from zero, so N of them let through up to N times more: that is what the alarm is for.
- Catch the client's own errors of connection and time — and let the rest fail: a wrong type or a mistake in a script
  is a defect, and caught as an outage it stays unseen for months. In the cache alone any Redis error may lead to the
  source, with the line in the log.
- **A refused write is an outage too.** Redis answers, but its memory is full (`OOM`) or it is a read-only replica
  after a switch (`READONLY`): nothing is wrong with the code, and a counter that lets this error up closes the login
  for everybody. It goes by the table, like a closed port; the references name the errors.
- Log the change of state, not every request: an outage under load writes thousands of equal lines.
- `/health/ready` asks Redis only when the application cannot work without it (sessions). With a cache or counters, a
  fallen Redis would otherwise take every copy of the server out.

## The server

`deploy-topology` sets up the stand; here is what the code must know.

- Memory runs out. With `noeviction` writes fail then (a refused write, above); with any other policy the
  server throws keys away, and locks, counters and sessions are among them, because each has a lifetime. So they live
  on `noeviction` with a memory alarm. A large cache needs its own Redis with `allkeys-lru`.
- A restart may lose the last writes or everything. Nothing here may exist only in Redis; if losing the sessions on a
  restart is not acceptable, the architecture asks for `appendonly yes`.
- `SCAN` in small portions is for a maintenance command. Code that serves a request never walks over the keys.

## Tests

- **On a real Redis**, at `TEST_REDIS_URL`: required, no default, never `REDIS_URL` — like the test database
  (`work/references/run-hygiene.md`, which also says where the address comes from). An imitation in memory does not
  show lifetimes, scripts or a broken connection as they are. Unit tests of a use case take a fake of the port.
- **Every test has its own random prefix.** Tests then run side by side and clean nothing up: their keys expire. No
  `FLUSHDB`: the address may be a stand's.
- What each use gets — only the uses this application has:
  - every one — the key has a lifetime after the call (`TTL` above zero), and the behaviour with Redis down: a client
    pointed at a closed port, the answer checked and the time it took. A refused write is tested on the adapter, with a
    client that raises that error: a full memory on a shared server would fail the other tests;
  - every one — Redis came back, and the same client works without a restart. The client is pointed at a free port
    where nobody listens; after the first failure the test opens a small forwarder on that port to the server of
    `TEST_REDIS_URL`, and asks again until a deadline of about five seconds, because a client may pause between its
    attempts to connect. The shared server itself is never stopped: the other tests need it;
  - cache — the second read does not reach the source; a change is visible at once; a broken value is a miss; two users
    do not share an entry; a user without the right is refused with the value already cached; with a group stamp or a
    version, a change made after the reader asked the source and before it wrote to the cache is what the next read sees;
  - counter — N parallel requests over the limit let through exactly the limit; the window does not move, and after its
    end (`PEXPIRE`) the count starts anew; two instances of the application count together. For login, with Redis down,
    an attempt over the limit is still 429, while an ordinary request passes; with Redis back, the shared count again;
  - lock — two at once, one runs; after the lifetime ran out the old owner does not release the new one's lock; a
    scheduled job started again after a success does nothing, after a failure it runs;
  - session — an ended or revoked one is 401, a failed Redis is 503; no use carries it past the absolute end; a logout
    at the same moment as an extension leaves the session ended: a client that deletes the key right after the
    adapter's read makes that moment, while two parallel requests hit it only sometimes;
  - message, queue — a change made while the subscriber was away is on the screen after the reconnection; a task whose
    id was lost is done by the regular pass.
- Waiting for a lifetime: set a short one through the parameter, or shorten it with `PEXPIRE`; do not sleep for real
  minutes.
- No Redis here to run on: write the tests, run the rest, and report that run as owed, as with the database
  (`typescript/references/shared-test-rules.md` → 6).

## The reviewer checks

1. **Every key is written with a lifetime in the same command or transaction.** Look for `SET` without one, `INCR`
   with a separate `EXPIRE`, a lock with no lifetime, a stream written without `MAXLEN`.
2. **The key holds everything the value depends on** — user, role, tenant, filters, format version, the system's
   prefix — and no email, token or other personal data in the open.
3. **The cache is cleared after the commit, by every use case that changes the source**; a failed clearing does not
   fail the change. The right is checked before the cache is read; data that may not lag is not cached, or its version
   from the database is in the key.
4. **A counter is raised before the comparison and before the work, atomically**; the window's end does not move; 429
   carries `Retry-After`.
5. **A lock is released by comparing the token on the server**, and its commands are not repeated by the client; «busy»
   and «lost» are told apart; a scheduled job has the mark «this period is done»; the work's result is protected by the
   database if a double run does harm.
6. **Redis down: each use does what the architecture or the table says**, login still has a limit, a test proves it and
   the return of Redis without a restart, and the client has short limits for connecting and for an answer. A refused
   write (`OOM`, `READONLY`) goes the same way. A caught error is the client's own, not a built-in one of the same name.
7. **Only the adapter and `bootstrap/` import the client**; one client per process, in Python one more for locks,
   closed at shutdown.
8. **No `KEYS`, `FLUSHDB`, `FLUSHALL`, `pickle`**; tests run on a real Redis at `TEST_REDIS_URL` with their own prefix.
9. **An ended session stays ended**: extending is `EXPIRE` with its answer checked, never a `SET` of the value, and not
   past the absolute end; the user's session number is compared on each request; the test with a logout inside an
   extension is there.
