# Redis from TypeScript: node-redis

Read with `SKILL.md`, which holds the rules; here is how they look with the client. The client is `redis`
(node-redis): the one the Redis documentation recommends for new projects, with its own types. A project that already
runs on `ioredis` stays on it: it is supported, the rules are the same, only the calls differ.

Contents: The client · Errors · Cache · Counter · Lock · Tests · Version-sensitive points.

## The client

```ts
// bootstrap/redis.ts
import { createClient } from 'redis';

export function createRedis(url: string, onError: (error: unknown) => void) {
  const client = createClient({
    url,
    disableOfflineQueue: true,
    socket: { connectTimeout: 500 },
    commandOptions: { timeout: 500, rejectInFlight: true },
  });
  client.on('error', onError);
  return client;
}

export type RedisClient = ReturnType<typeof createRedis>;
```

- **The `error` listener is required**: without one the first lost connection ends the process.
- **`disableOfflineQueue: true`** — with no connection a command fails at once. By default it waits in memory for the
  connection (measured on 6.4.0: five seconds per command), and the request waits with it.
- **`rejectInFlight: true`** — `timeout` alone bounds only the time before the command is sent. A server that took the
  command and went silent would hold the request with no limit. The option is marked experimental: check it on an
  update.
- **`await client.connect()` does not return while Redis is down**: the client goes on trying. Where the application
  works without Redis (a cache, a limit), start it without waiting — `client.connect().catch(onError)` — or a fallen
  Redis stops the start. Where it cannot (sessions), `/health/ready` says so.
- **A command that was sent is never sent again** (6.4.0, with the queue on or off): a lost answer is an error, so a
  counter, a cache and a lock share one client. The connection itself comes back alone, with pauses that grow to about
  two seconds; until then every command fails at once.
- On shutdown `await client.close()` lets the sent commands finish. In the `onClose` hook, as with the database.

## Errors

```ts
import {
  ClientClosedError, ClientOfflineError, ConnectionTimeoutError, DisconnectsClientError, ErrorReply,
  SocketClosedUnexpectedlyError, SocketTimeoutError, TimeoutError, TimeoutReadError,
} from 'redis';

const DOWN = [
  ClientClosedError, ClientOfflineError, ConnectionTimeoutError, DisconnectsClientError,
  SocketClosedUnexpectedlyError, SocketTimeoutError, TimeoutError, TimeoutReadError,
];

/** A full memory or a read-only replica: the server answers and does not write. */
const refusesToWrite = (error: unknown): boolean =>
  error instanceof ErrorReply && /^(OOM|READONLY) /.test(error.message);

/** The client's own classes, the network's error of Node.js (`read ECONNRESET`: it has `syscall`), a refusal. */
export const isRedisDown = (error: unknown): boolean =>
  DOWN.some((kind) => error instanceof kind) || (error instanceof Error && 'syscall' in error) || refusesToWrite(error);
```

These classes have no common parent of their own, hence the list. A server that dies under a sent command gives the bare
network error, hence `syscall`. Every refusal of the server is an `ErrorReply` whose code is only the first word of
`message`, from `multi` and `eval` too: `OOM` and `READONLY` are an outage, the rest (a wrong type, a mistake in a
script) is a defect and goes up. Only around the cache is every error caught.

## Cache

The shape of a read with a group stamp; names come from the project.

```ts
async getRules(branchId: number): Promise<LoanRules> {
  let key: string | undefined;
  try {
    const stamp = await this.stamp(branchId);            // before the source is asked
    key = this.keys.loanRules(branchId, stamp);
    const cached = await this.redis.get(key);
    const rules = cached === null ? undefined : this.parseRules(cached);
    if (rules !== undefined) return rules;
  } catch (error) {
    if (isRedisDown(error)) key = undefined;
    this.log.warn({ err: error }, 'loan rules cache skipped');
  }

  const rules = await this.source.getRules(branchId);
  if (key !== undefined) {
    await this.redis
      .set(key, JSON.stringify(rules), { expiration: { type: 'EX', value: withJitter(RULES_TTL_SEC) } })
      .catch((error: unknown) => this.log.warn({ err: error }, 'loan rules not cached'));
  }
  return rules;
}

/** An unfit value is a miss. It is logged without the error: the texts of JSON.parse and of Zod quote the value. */
private parseRules(cached: string): LoanRules | undefined {
  try {
    const parsed = loanRulesSchema.safeParse(JSON.parse(cached));
    if (parsed.success) return parsed.data;
  } catch {
    // not JSON: the same miss
  }
  this.log.warn('loan rules in the cache do not fit the schema');
  return undefined;
}

private async stamp(branchId: number): Promise<string> {
  const key = this.keys.loanRulesStamp(branchId);
  const current = await this.redis.get(key);
  if (current !== null) return current;
  const fresh = randomBytes(8).toString('hex');
  await this.redis.set(key, fresh, { condition: 'NX', expiration: { type: 'EX', value: STAMP_TTL_SEC } });
  return (await this.redis.get(key)) ?? fresh;
}

async clearRules(branchId: number): Promise<void> {      // called after the commit
  const key = this.keys.loanRulesStamp(branchId);
  await this.redis
    .del(key)                                              // works with a full memory, a SET does not
    .catch((error: unknown) => this.log.error({ err: error, branchId }, 'loan rules cache not cleared'));
}
```

- `key` is `undefined` when Redis failed, at the stamp too, and then nothing is written: the request does not wait for
  it a second time. A value that does not pass the schema is a miss and is written anew.
- One key with no group: the same without the stamp, and `clear` is `redis.del(key)`.
- The lifetime goes in `expiration`, the condition in `condition`; the short `{ EX, NX }` is deprecated.

## Counter

```ts
export async function hit(redis: RedisClient, key: string, windowSec: number) {
  const [count, , ttl] = await redis.multi().incr(key).expire(key, windowSec, 'NX').ttl(key).execTyped();
  return { count, retryAfterSec: Math.max(ttl, 1) };
}
```

The limit is passed when `count > limit`. On `isRedisDown(error)` the caller does what `SKILL.md` → When Redis does not
answer says: for login, the spare counter in the process's memory.

**`@fastify/rate-limit` does not take this client**: its `redis` option is made for `ioredis`. So a limit that counts
in Redis is this function behind a port, called before the password check. The plugin's `ioredis` is not added beside
node-redis — two clients are two sets of settings and two ways to fail.

A project already on `ioredis` may let the plugin count:

- ordinary requests — give it the client, with `skipOnError: true` and the system's prefix in `nameSpace`;
- login — not this way: while Redis is down, `skipOnError: true` lets every attempt through, and `false` answers every
  login with a 500. Give the plugin a `store` of your own instead: a class with `incr(key, done, timeWindow)`, which
  answers `done(null, { current, ttl })` with `ttl` in milliseconds, and `child(options)`, called for each limited
  route. `incr` counts in Redis by the same atomic step and, when Redis fails, in the process's memory with the alarm
  (`SKILL.md` → When Redis does not answer). With `store` set the plugin ignores `redis` and `nameSpace`, so the store
  puts the prefix and the route (`options.routeInfo`) into the key itself.

## Lock

The client has none, and one function each is enough:

```ts
const RELEASE = `if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('del', KEYS[1]) end return 0`;
const EXTEND = `if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('pexpire', KEYS[1], ARGV[2]) end return 0`;

export async function acquire(redis: RedisClient, key: string, lifetimeMs: number): Promise<string | null> {
  const token = randomUUID();
  const taken = await redis.set(key, token, { condition: 'NX', expiration: { type: 'PX', value: lifetimeMs } });
  return taken === null ? null : token;
}

/** false — the lock is no longer ours: the work outlived it. */
export async function release(redis: RedisClient, key: string, token: string): Promise<boolean> {
  return (await redis.eval(RELEASE, { keys: [key], arguments: [token] })) === 1;
}

export async function extend(redis: RedisClient, key: string, token: string, lifetimeMs: number): Promise<boolean> {
  return (await redis.eval(EXTEND, { keys: [key], arguments: [token, String(lifetimeMs)] })) === 1;
}
```

- `release` is called in `finally` and its answer is looked at: `false` is an error in the log. An exception from
  `release` itself is logged too, and does not replace the error of the work.
- A scheduled job looks up its mark «this period is done» after `acquire` and writes it after the work, before
  `release` (`SKILL.md` → Locks). If writing it fails, the work is done all the same: log the error, do not raise it.
- The work gets an `AbortSignal.timeout(...)` shorter than the lifetime, and passes it to what it calls.

## Tests

```ts
const url = process.env.TEST_REDIS_URL;
if (!url) throw new Error('TEST_REDIS_URL is not set: the tests need their own Redis');

const redis = createRedis(url, () => {});
beforeAll(() => redis.connect());
afterAll(() => redis.close());

const prefix = () => `test-${randomUUID()}`;                       // a new one in every test

const down = createRedis('redis://127.0.0.1:1/0', () => {});       // nobody listens there
down.connect().catch(() => {});                                    // afterAll: down.destroy()
```

A race is `Promise.all` over two adapters, each with its own client: that is what two copies of the server are.

## Version-sensitive points

Checked on 2026-12-20 with `redis` 6.4.0 (Node.js 20+; its README names the servers 7.2, 7.4 and 8.0). Confirm
against the installed version:

- the default of `commandOptions.timeout` (none in 5, five seconds in 6), that `rejectInFlight` is still there, and that
  a sent command is not repeated after a reconnection;
- `expiration` / `condition` in `set`, the mode argument of `expire`, `execTyped`;
- the list of error classes the package exports;
- `close()` and `destroy()` (before 5 — `quit()` and `disconnect()`);
- in `@fastify/rate-limit` — which client its `redis` option takes (11.3.0: `ioredis`), what a `store` of your own is
  called with, and that `skipOnError` still lets the request through uncounted.
