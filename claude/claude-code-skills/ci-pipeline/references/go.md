# The backend job: Go

Read with `providers-and-stacks.md` when the backend has a `go.mod`.

```yaml
env:
  TEST_DATABASE_URL: postgres://<POSTGRES_USER>:<password>@127.0.0.1:5432/<project>_test?options=-csearch_path%3D<schema>
steps:
  - uses: actions/checkout@<sha>
  - uses: actions/setup-go@<sha>
    with:
      go-version-file: go.mod                # backend/go.mod when the module is there
      cache-dependency-path: |
        go.sum
        Makefile
  - run: make tools
  - run: make lint
  - run: make typecheck
  - run: make cover
```

- `make tools` installs the linters at the versions the Makefile pins; `setup-go` caches the downloads and the build, so
  the next run only links them. The key needs the Makefile beside `go.sum`, or a new linter version is built every time.
- `make cover` in place of `make test`: the same suite with the coverage threshold, whose one home is the Makefile.
- **No migrate step.** Every test migrates a database of its own, and `TestSeveralCopiesMigrateAtOnce` runs the runner
  itself. For that the account of `TEST_DATABASE_URL` must be able to create databases: the service container's own
  user (`POSTGRES_USER`), not the `migrate` service's.
- `typecheck` holds `go.mod` and `go.sum` to the code (`go mod tidy -diff`: a requirement nothing uses passes
  `go vet`); `go mod tidy` and a commit fix it. It reads more modules than a build does, the tests of the
  dependencies among them, so it needs the module proxy even where the build has all it needs.
- `go vet` in `typecheck` builds the tests as well, and `-race` needs a C compiler: GitHub's Ubuntu runners have one, an
  `alpine` image in GitLab does not — take `golang:<pinned>` without `-alpine` there.
