# Redis from Go: go-redis

Read with `SKILL.md`, which holds the rules; here is how they look with the client. The client is
`github.com/redis/go-redis/v9`, made by the Redis team, typed. It has no lock of its own: the one below is whole.

**Redis 7.2 works, but the client does not promise it.** go-redis supports the last releases of Redis 8; everything on this page was run against a 7.2
server. When the architecture names a 7.x server, say in the report that the pair is outside the client's
supported list, and let the tests run on that very version.

Contents: The client · Errors · Cache · Counter · Lock · Tests · Version-sensitive points.

## The client

```go
// bootstrap/redis.go
func openRedis(url string, log *slog.Logger) (*redis.Client, error) {
	opt, err := redis.ParseURL(url)
	if err != nil {
		return nil, errBadRedisURL // not err: it repeats the address, and the password is inside
	}
	opt.DialTimeout, opt.ReadTimeout, opt.WriteTimeout = limit, limit, limit // 500 * time.Millisecond
	opt.PoolTimeout = limit
	opt.DialerRetries, opt.MaxRetries = 1, -1
	opt.ContextTimeoutEnabled = true
	opt.MaintNotificationsConfig = &maintnotifications.Config{Mode: maintnotifications.ModeDisabled}
	redis.SetLogger(clientLog{log})
	return redis.NewClient(opt), nil
}

// clientLog takes the client's own lines: by default they go to stderr as plain text, past the JSON log.
type clientLog struct{ log *slog.Logger }

func (l clientLog) Printf(ctx context.Context, format string, v ...any) {
	l.log.WarnContext(ctx, fmt.Sprintf(format, v...))
}
```

- **Never the defaults.** Measured against a server that accepts a connection and is silent: one `GET` held the request
  for 5 seconds, with these settings — half a second.
- **`ContextTimeoutEnabled`.** Without it the deadline of `ctx` does not stop a command that has begun: a request
  limited to half a second waited the same 5 seconds.
- **`MaxRetries: -1` is «no repeats»** (`0` means the default, three). The client repeats a command that ran out of
  time too, and it may have been done. A lost connection needs no repeat here: the pool checks a connection before it
  gives it out, and a command after the server closed them all passed at once.
- `ModeDisabled`: maintenance notices are a feature of managed Redis; an ordinary server does not know the command.
- Create it once in `Run`, beside the database pool, and close it on shutdown. Creating does not connect, so a fallen
  Redis does not stop the start.

## Errors

```go
// Down tells that Redis does not answer or refuses to write. Everything else it answers is a defect of ours.
func Down(err error) bool {
	if err == nil || errors.Is(err, redis.Nil) || errors.Is(err, context.Canceled) {
		return false
	}
	_, answered := errors.AsType[redis.Error](err)
	return !answered || redis.IsOOMError(err) || redis.IsReadOnlyError(err) || redis.IsExecAbortError(err) ||
		redis.IsLoadingError(err) || redis.IsMaxClientsError(err)
}
```

- **`redis.Nil` is «no such key», not a failure**: check it first, with `errors.Is`. `SetArgs` with `NX` answers with
  it too when the key is there; `SetNX` answers `false`.
- `redis.Error` is an answer of the server; what is not one came from the network, the pool or the deadline.
- **A full memory inside a transaction is `EXECABORT`**, not `OOM`: without `IsExecAbortError` the counter below takes
  a full Redis for a defect and the request fails. A command written wrong in a transaction gives the same answer, so
  a test on a working server must pass first.
- The cache alone treats every error as «go to the source»; a counter, a lock and a session ask `Down`.

## Cache

The shape of a read with a group stamp; names come from the project.

```go
// Rules implements the port of the source, so the use case does not know about the cache.
func (c RulesCache) Rules(ctx context.Context, branch int64) (domain.LoanRules, error) {
	key, cached, err := c.read(ctx, branch) // the stamp is read before the source is asked
	if err != nil {
		c.log.WarnContext(ctx, "loan rules cache skipped", slog.Any("err", err))
	}
	if cached != nil {
		return *cached, nil
	}
	rules, err := c.source.Rules(ctx, branch)
	if err != nil {
		return domain.LoanRules{}, fmt.Errorf("loan rules: %w", err)
	}
	if key != "" {
		text, err := json.Marshal(rules)
		if err == nil {
			err = c.rdb.Set(ctx, key, text, rulesTTL+rand.N(rulesTTL/10)).Err() // math/rand/v2
		}
		if err != nil {
			c.log.WarnContext(ctx, "loan rules not cached", slog.Any("err", err))
		}
	}
	return rules, nil
}

// read gives the key to write under, empty when Redis failed, and the value when there is one.
func (c RulesCache) read(ctx context.Context, branch int64) (key string, cached *domain.LoanRules, err error) {
	stamp, err := c.rdb.Get(ctx, c.stampKey(branch)).Result()
	if errors.Is(err, redis.Nil) {
		stamp, err = c.newStamp(ctx, branch)
	}
	if err != nil {
		return "", nil, fmt.Errorf("read the stamp: %w", err)
	}
	key = fmt.Sprintf("%s:loan-rules:v1:%d:%s", c.prefix, branch, stamp)
	text, err := c.rdb.Get(ctx, key).Bytes()
	if errors.Is(err, redis.Nil) {
		return key, nil, nil
	}
	if err != nil {
		return "", nil, fmt.Errorf("read the rules: %w", err)
	}
	var rules domain.LoanRules
	if err := json.Unmarshal(text, &rules); err != nil || !rules.Valid() {
		return key, nil, errBadCachedRules
	}
	return key, &rules, nil
}

// newStamp keeps the stamp of whoever came first.
func (c RulesCache) newStamp(ctx context.Context, branch int64) (string, error) {
	stamp := crand.Text() // crypto/rand
	first, err := c.rdb.SetArgs(ctx, c.stampKey(branch), stamp, redis.SetArgs{Mode: "NX", Get: true, TTL: stampTTL}).Result()
	if errors.Is(err, redis.Nil) {
		return stamp, nil
	}
	return first, err
}

// Clear is called after the commit.
func (c RulesCache) Clear(ctx context.Context, branch int64) {
	ctx = context.WithoutCancel(ctx) // the change is saved, the client's leaving must not keep the old value
	if err := c.rdb.Del(ctx, c.stampKey(branch)).Err(); err != nil { // works with a full memory, a SET does not
		c.log.ErrorContext(ctx, "loan rules cache not cleared", "branch_id", branch, slog.Any("err", err))
	}
}
```

- The key is empty when Redis failed, at the stamp too, and then nothing is written: the request does not wait for it a
  second time.
- `json.Unmarshal` accepts any object, missing fields included, so the value is checked by the domain's own rule
  (`Valid` here) before it is believed.
- One key with no group: the same without the stamp, and `Clear` deletes the key.

## Counter

```go
func hit(ctx context.Context, rdb *redis.Client, key string, window time.Duration) (Hits, error) {
	var count *redis.IntCmd
	var ttl *redis.DurationCmd
	_, err := rdb.TxPipelined(ctx, func(p redis.Pipeliner) error {
		count = p.Incr(ctx, key)
		p.ExpireNX(ctx, key, window)
		ttl = p.TTL(ctx, key)
		return nil
	})
	if err != nil {
		return Hits{}, fmt.Errorf("count a hit: %w", err)
	}
	return Hits{Count: count.Val(), RetryAfter: max(ttl.Val(), time.Second)}, nil
}
```

`TxPipelined`, not `Pipelined`: the second is not a transaction, and a break between the two commands leaves a counter
that never ends. The limit is passed when `Count > limit`. On `Down` the caller does what `SKILL.md` → When Redis does
not answer says: for login, the spare counter in the process's memory, under a mutex.

## Lock

```go
var (
	errLockLost = errors.New("the lock is no longer ours")
	release     = redis.NewScript(`if redis.call("GET", KEYS[1]) == ARGV[1] then return redis.call("DEL", KEYS[1]) end return 0`)
	extend      = redis.NewScript(`if redis.call("GET", KEYS[1]) == ARGV[1] then return redis.call("PEXPIRE", KEYS[1], ARGV[2]) end return 0`)
)

type lock struct {
	rdb        *redis.Client
	key, token string
}

// tryLock does not wait; ok is false when another copy holds the lock.
func tryLock(ctx context.Context, rdb *redis.Client, key string, lifetime time.Duration) (l lock, ok bool, err error) {
	l = lock{rdb, key, crand.Text()}
	ok, err = rdb.SetNX(ctx, key, l.token, lifetime).Result()
	if err != nil {
		return lock{}, false, fmt.Errorf("take the lock: %w", err)
	}
	return l, ok, nil
}

func (l lock) release(ctx context.Context) error {
	return ours(release.Run(context.WithoutCancel(ctx), l.rdb, []string{l.key}, l.token))
}

func (l lock) extend(ctx context.Context, lifetime time.Duration) error {
	return ours(extend.Run(ctx, l.rdb, []string{l.key}, l.token, lifetime.Milliseconds()))
}

func ours(answer *redis.Cmd) error {
	done, err := answer.Int()
	if err != nil {
		return fmt.Errorf("the lock: %w", err)
	}
	if done == 0 {
		return errLockLost
	}
	return nil
}
```

- The token is new for every run and the scripts compare it: a plain `DEL` would remove the lock that another copy has
  taken after ours ended. The two scripts need `//nolint:gochecknoglobals` with the reason: they are constants.
- The work gets `context.WithTimeout(ctx, lifetime*8/10)`, so it stops before the lock ends. Long work calls `extend`
  between its steps, and `errLockLost` from it stops the work.
- `errLockLost` at release is an error in the log: somebody may have worked at the same time. `Down` at release is a
  warning: the lock ends by its lifetime.
- The mark «this day is done» for a job whose data is not in PostgreSQL is written under the lock, after the work
  (`SKILL.md` → Locks). If Redis fails at that moment the work is done all the same: log it, do not return it.

## Tests

The address is `TEST_REDIS_URL`, with no default: the test fails without it. Every test makes a prefix of its own,
`"test-" + crand.Text()`, and needs no cleaning: every key has a lifetime. «Redis is down» is a client to
`redis://127.0.0.1:1/0`, where nobody listens; «silent» is a `net.Listener` that accepts and says nothing. A race is
two adapters, each with its own client, in two goroutines: that is what two copies of the server are.

## Version-sensitive points

Checked on 2026-12-20 with go-redis 9.24.1 against Redis 7.2.17. Confirm against the installed version:

- the defaults of `DialTimeout`, `ReadTimeout`, `MaxRetries`, `DialerRetries`, and that `MaxRetries: -1` switches the
  repeats off;
- `ContextTimeoutEnabled` is still off by default;
- `SetArgs` with `Mode: "NX"` and `Get` together (the server takes them from 7.0);
- the names `IsOOMError`, `IsExecAbortError` and their neighbours;
- `maintnotifications.ModeDisabled` and the list of the supported Redis releases in the README.
