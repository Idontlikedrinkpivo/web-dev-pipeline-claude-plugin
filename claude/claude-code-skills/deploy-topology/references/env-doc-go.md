# The env schema, generator and tests — Go (caarlos0/env)

The template of `env-and-config-contract.md` for a Go backend. The code is in the project since the skeleton
(`repo-scaffold/assets/go`, laid by `go_scaffold.py`): `internal/config/` and `cmd/envdoc/`. A project without them
takes these files from there by hand, with its own module name.

## The schema: two halves of one description

| What | Where |
|---|---|
| type, default, «required» | the tag of the field in `internal/config/config.go`: `env:"NAME,notEmpty"` or `env:"NAME" envDefault:"…"` |
| block, secret, the kit's value, purpose, example, details | the row of the same name in `describe.go` |
| what only compose reads, the `.local` files, the frontend image's variables | `outside.go` |

`config.Variables()` joins the halves and refuses a field without a row, a row without a field and a name described
twice in `describe.go` or `outside.go`, so a variable is neither forgotten nor silently lost: the tests and env:check
both call it. A new variable is:

```go
// config.go
MailAPIURL   *url.URL `env:"MAIL_API_URL,notEmpty"`
MailAPIToken string   `env:"MAIL_API_TOKEN"`

// describe.go
{
	Name: "MAIL_API_TOKEN", Block: "почта", Secret: true, Purpose: "Токен почтового сервиса; пусто — письма не отправляются",
	Example: "`***`", Details: "Bearer-токен; без него процесс работает, писем нет",
},
```

- **`notEmpty`, not `required`**: compose passes an unset `${NAME}` as an empty string, and `required` takes it for a
  value. With `envDefault` an empty variable gets the default. `Load`'s error alone says «not set» or «set but empty»,
  which tells a missing line from an empty value; the application treats both the same.
- **A type that can refuse** instead of a check after reading: `AppEnv` and `Seconds` in `config.go` have
  `UnmarshalText`. A rule over several variables («the stub's address only in test») is checked in `Load` after the
  parsing, and its error names the variables as well.
- **`Load` prints names only.** The library's own error repeats the value, and the value may be a password.
- **`Database` is a part of `Service`**: `cmd/migrate` reads it alone, so the `migrate` container needs neither
  `APP_ENV` nor the service's secrets.
- `LOG_LEVEL` takes debug, info, warn, error — `slog`'s set.
- A conditional «required» («да, при AUTH_MODE=external») is the `Note` of the row.
- `DATABASE_URL` carries `options=-csearch_path%3D<schema>` everywhere; without it neither binary starts.

## The generator

`cmd/envdoc` renders the three files; `go run ./cmd/envdoc` writes, `go run ./cmd/envdoc -check` compares and exits 1
naming each stale file. The Makefile has both as `env-doc` and `env-check`. It finds the project's root by
`documentation/`, so it works from the root and from `backend/` alike. `deploy_check.py` finds it by `go.mod` and
`cmd/envdoc`; the machine needs Go for that — without it, run `make env-check` in the `golang` image and say so.

## The tests

`cmd/envdoc/main_test.go` is there from the skeleton: drift of the three files, a hand edit, the layout, a secret
without a value in the kit. With the stands (Step 7) copy `assets/go/stands_test.go` of this skill beside it and put
the project's module in its import. It holds compose and the Makefile to the contract: nothing fixed in
`environment:` is repeated for a `.local` file, two stands and no prod, `.env.test.local` is made empty and private and
an existing one is kept, `up-dev` without its file stops.

Copy `assets/go/build_images_test.go` there in the same step, unchanged: the build script comes with the stands. In a temporary folder it runs
`scripts/build-images.sh` in both modes with a `go` that fails as a stale env:check does and a `docker` that writes
down its calls: the script stops before the first one.

## `scripts/build-images.sh` — the first line

```sh
(cd backend && go run ./cmd/envdoc -check)     # or without cd, when the module is the root
```

It stands before any `docker` call. The next line reads the version: `image-go.md` → The version.
