# Redis from Python: redis-py

Read with `SKILL.md`, which holds the rules; here is how they look with the client. The client is `redis` (redis-py),
its `redis.asyncio` part under FastAPI: the one the Redis documentation recommends for Python, made by the Redis team,
typed, with a lock inside. `aioredis` is old and lives inside it now: do not install it.

Contents: The client · Errors · Cache · Counter · Lock · Tests · Version-sensitive points.

## The client

```python
# bootstrap/redis.py
from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import ConnectionError as RedisConnectionError


def create_redis(url: str, *, repeats: int = 1) -> Redis:
    return Redis.from_url(
        url,
        decode_responses=True,
        socket_connect_timeout=0.5,
        socket_timeout=0.5,
        health_check_interval=30,
        retry=Retry(NoBackoff(), repeats, supported_errors=(RedisConnectionError,)),
    )


redis = create_redis(settings.redis_url)                    # in the lifespan
redis_locks = create_redis(settings.redis_url, repeats=0)   # only where the application has locks
```

- **Never the defaults.** Measured on 8.2.1 against a server that accepts a connection and is silent: `Redis(...)`
  repeats a command ten times with five seconds each, so one `GET` held the request for over 40 seconds; `from_url` —
  five seconds. With these settings — half a second.
- **One repeat, after a lost connection only.** It hides a connection that breaks under a command. A command that ran
  out of time is not repeated: it may have been done.
- **Locks get their own client with no repeat.** Measured on 8.2.1 with the answer to `acquire` lost: with one repeat
  `acquire` returned `False`, though the key was this run's own, and `release` raised `LockNotOwnedError` for a lock
  that was not lost; with none, both raised `ConnectionError`. A connection the server closed while it lay in the pool
  is replaced before use, so the client without repeats does not trip over it.
- **The number of repeats is always written out.** With no `retry` argument `Redis(...)` repeats ten times and
  `from_url` never; `retry=None` means no repeats in both.
- Create each once in the lifespan, keep it where the other adapters are built, and close it on shutdown with
  `await redis.aclose()`. Creating does not connect, so a fallen Redis does not stop the start.
- The pool holds 100 connections unless `max_connections` says otherwise; above that a command fails with
  `MaxConnectionsError`, which is a connection error.

## Errors

```python
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import OutOfMemoryError, ReadOnlyError, RedisError
from redis.exceptions import TimeoutError as RedisTimeoutError

REDIS_DOWN = (RedisConnectionError, RedisTimeoutError, OutOfMemoryError, ReadOnlyError)
```

- Import them under their own names. The built-in `ConnectionError` and `TimeoutError` are other classes, and
  `except (ConnectionError, TimeoutError)` without the import catches nothing of Redis — silently.
- `REDIS_DOWN` is «Redis does not answer» and «Redis refuses to write»: a full memory is `OutOfMemoryError`, a
  read-only replica `ReadOnlyError`, from a pipeline and a script too. Both are subclasses of `ResponseError`, so they
  are named one by one: the rest of `ResponseError` (a wrong type, a mistake in a script) is a defect and goes up.
- `RedisError`, the base of them all, is caught only around the cache.

## Cache

The shape of a read with a group stamp; names come from the project.

```python
async def get_rules(self, branch_id: int) -> LoanRules:
    key: str | None = None
    try:
        stamp = await self._stamp(branch_id)              # before the source is asked
        key = self._keys.loan_rules(branch_id, stamp)
        cached = await self._redis.get(key)
        if cached is not None:
            return LoanRules.model_validate_json(cached)
    except ValidationError:
        self._log.warning("loan rules in the cache do not fit the schema")
    except RedisError as error:
        key = None
        self._log.warning("loan rules cache skipped: %s", type(error).__name__)

    rules = await self._source.get_rules(branch_id)
    if key is not None:
        try:
            await self._redis.set(key, rules.model_dump_json(), ex=with_jitter(RULES_TTL))
        except RedisError as error:
            self._log.warning("loan rules not cached: %s", type(error).__name__)
    return rules


async def _stamp(self, branch_id: int) -> str:
    key = self._keys.loan_rules_stamp(branch_id)
    stamp = await self._redis.get(key)
    if stamp is None:
        await self._redis.set(key, secrets.token_hex(8), ex=STAMP_TTL, nx=True)
        stamp = await self._redis.get(key) or secrets.token_hex(8)
    return stamp


async def clear_rules(self, branch_id: int) -> None:      # called after the commit
    try:
        await self._redis.delete(self._keys.loan_rules_stamp(branch_id))    # works with a full memory, a SET does not
    except RedisError:
        self._log.error("loan rules cache not cleared", extra={"branch_id": branch_id})
```

- `key` is `None` when Redis failed, at the stamp too, and then nothing is written: the request does not wait for it a
  second time.
- One key with no group: the same without the stamp, and `clear` is `await redis.delete(key)`.
- The source's own errors are outside both `try` blocks, so they are never taken for a cache failure.

## Counter

```python
async def hit(redis: Redis, key: str, window: timedelta) -> Hits:
    async with redis.pipeline(transaction=True) as pipe:
        pipe.incr(key)
        pipe.expire(key, window, nx=True)
        pipe.ttl(key)
        count, _, ttl = await pipe.execute()
    return Hits(count=count, retry_after=max(ttl, 1))
```

The limit is passed when `count > limit`. On `REDIS_DOWN` the caller does what `SKILL.md` → When Redis does not answer
says: for login, the spare counter in the process's memory. After a lost connection the repeat may count one attempt
twice: the limit becomes stricter by one, never looser.

## Lock

The client has one: it sets the key with `NX` and a lifetime, and compares a random token in a script at release.

```python
lock = redis_locks.lock(keys.reminders_lock(), timeout=LIFETIME_SEC, blocking=False)    # the client with no repeat
if not await lock.acquire():                  # raises REDIS_DOWN: the caller logs it, the work does not run
    log.info("skipped: another copy is running")
    return
try:
    if await redis.exists(keys.reminders_done(day)):
        log.info("skipped: this day is done")
        return
    await asyncio.wait_for(work(), timeout=LIFETIME_SEC * 0.8)
    try:
        await redis.set(keys.reminders_done(day), "1", ex=DONE_TTL)
    except REDIS_DOWN:
        log.error("the work is done, its mark is not written", extra={"day": day})
finally:
    try:
        await lock.release()
    except LockNotOwnedError:
        log.error("the lock was lost before the work ended")
    except REDIS_DOWN:
        log.warning("the lock was not released and ends by its lifetime")
```

- The mark is here for a job whose data is not in PostgreSQL (`SKILL.md` → Locks). It is written under the lock; if
  Redis fails at that moment the work is done all the same, so the error is logged and not raised.
- **`timeout` is the lock's lifetime, and by default there is none**: a process that died then holds the lock for
  ever. `blocking=False` is for a job that should not wait; a wait is bounded by `blocking_timeout`.
- **Not `async with` for a job that may find the lock busy**: «busy» comes as `LockError`, and «lost» is its subclass
  `LockNotOwnedError`, so one `except LockError` hides the second.
- A new lock object for every run. Tasks of one event loop share an object's token.
- Long work calls `await lock.extend(LIFETIME_SEC, replace_ttl=True)` between its steps, well before the end of the
  lifetime; `LockNotOwnedError` from it stops the work. `wait_for` then bounds one step, not the whole.

## Tests

```python
@pytest.fixture
async def redis() -> AsyncIterator[Redis]:
    client = create_redis(os.environ["TEST_REDIS_URL"])     # no default: the run stops without it
    yield client
    await client.aclose()


@pytest.fixture
def prefix() -> str:
    return f"test-{secrets.token_hex(6)}"


@pytest.fixture
async def redis_down() -> AsyncIterator[Redis]:
    client = create_redis("redis://127.0.0.1:1/0")          # nobody listens there
    yield client
    await client.aclose()
```

A race is `asyncio.gather` over two adapters, each with its own client: that is what two copies of the server are.

## Version-sensitive points

Checked on 2026-12-20 with redis-py 8.2.1 (Python 3.11+, servers from 7.2). Confirm against the installed version:

- the defaults of `socket_timeout`, `socket_connect_timeout` and `retry`, apart for `Redis(...)` and `from_url` — they
  changed in 8.0 — and what `retry=None` means;
- the arguments of `expire(nx=)`, `set(ex=, nx=)`, and whether they take a `timedelta`;
- the signature of `redis.lock(...)` and what `release` raises;
- `aclose()` (before 5.0.1 — `close()`).
