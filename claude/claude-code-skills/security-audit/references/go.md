# Scanners: Go

Read with `scanners.md` when the project has a `go.mod`; `$OUT` and the order of the report are there.

## Dependencies — `govulncheck`, then `osv-scanner`

`govulncheck` follows the calls from this code, so it answers the question the auditor would otherwise answer by hand —
is the vulnerable function reached:

```bash
docker run --rm -v "$PWD:/src" -w /src golang:<the version of go.mod> \
  go run golang.org/x/vuln/cmd/govulncheck@v1.11.0 -format json ./... > "$OUT/govulncheck.json"
```

- With the module in `backend/` — `-w /src/backend`.
- The JSON run exits 0 whatever it finds: read the file.
- A finding whose `trace` names a function is reachable. One with a module only is not called from here and goes into
  the report as a note.
- `osv-scanner` still runs: it sees the modules govulncheck leaves out and the frontend's lockfile.

## Patterns — `semgrep`

The pack is `p/golang`. `gosec` is not run apart: it is in the project's `golangci-lint` (`make lint`), and the auditor
looks only at the `//nolint:gosec` lines and their reasons.
