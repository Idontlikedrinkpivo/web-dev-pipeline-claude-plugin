# Scanners

Read in Step 1. Each scanner runs from the repository root through its
Docker image, so nothing is installed on the machine. The images are pinned
by version and digest, and a project's session runs them as written — a
newer one comes with the plugin's update (`deploy-topology` →
`references/images.md` → The scanner's version). Save the raw output in one
folder, created once before the first scanner:

```bash
OUT="$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/security"
mkdir -p "$OUT"
```

Each container gets that folder mounted as `/out` and writes there — never a
path under `/repo/.git` or `/src/.git`: in a linked worktree `.git` is a file,
and the git folder lies outside the mounted tree. Never paste raw output into
the chat or a packet: the auditor reads the file.

## Network, proxy and caches

Every scanner downloads its rules or vulnerability database on first use,
and behind a corporate proxy that download is where a run stalls.

- **Proxy.** Pass the machine's proxy into each container, both spellings:
  `-e HTTPS_PROXY -e HTTP_PROXY -e NO_PROXY -e https_proxy -e http_proxy
  -e no_proxy`. A proxy on the machine's own `localhost` is
  `host.docker.internal` from inside a container (Docker Desktop); rewrite
  the address for the container, not on the machine.
- **Check before the run.** One quick request from a throwaway container
  through the same proxy to each source the scanners use — `mirror.gcr.io`
  and `ghcr.io` (trivy's database), `api.osv.dev` (osv-scanner),
  `semgrep.dev` (rule packs). A source that does not answer is known before
  a scanner hangs on it.
- **Cache between runs.** trivy's database lives in a named volume, so it
  is downloaded once and refreshed, not fetched whole every scan: `-v
  pipeline-trivy-cache:/root/.cache/trivy`. The volume is the audit's own
  and survives the stands' cleanup. osv-scanner and semgrep keep nothing
  to cache: they ask `api.osv.dev` and fetch the rule packs from
  `semgrep.dev` on every run, so for them the check before the run is what
  matters.
- **A download that stops moving.** Watch the download's size, not the
  clock: when it has not grown for a few checks in a row, switch to the
  fallback source — trivy `--db-repository ghcr.io/aquasecurity/trivy-db`
  (or `mirror.gcr.io/aquasec/trivy-db`, whichever was not tried); osv-scanner
  and semgrep have no mirror — and when the fallback stalls too, the row
  is `⏭ пропущено: не запускался — сеть (<источник>)` and the audit goes on with the
  rest. A scanner never holds the audit hostage.

## Dependencies — `osv-scanner`

Known vulnerabilities in the versions the lockfiles pin
(`package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `uv.lock`,
`poetry.lock`, `requirements*.txt`, `go.mod`).

```bash
docker run --rm -v "$PWD:/src" \
  ghcr.io/google/osv-scanner:v2.7.1@sha256:a70ffffc2bfd33482953e5d6b64c6fcdb30239717a07b0f0d3ab2859ce3e4cde \
  scan source -r /src --format json > "$OUT/osv.json"
```

Without Docker: `npm audit --json` / `pip-audit -f json` (or
`uvx pip-audit@2.10.1 -f json`). Exit code 1 means "found something", not a failure.

Reading it: a vulnerability counts against the app only when the package
ships to production (not a dev dependency) **and** the vulnerable function
is reachable from this code — the auditor checks the second part. A fixed
version, when the advisory has one, is the fix in words.

**Go:** `govulncheck` runs before it, and semgrep takes another pack — `go.md`.

## Secrets — `gitleaks`

Keys, tokens, passwords, private keys in the working tree **and in every
commit**: a secret deleted in a later commit is still in the history and
still has to be rotated.

```bash
docker run --rm -v "$PWD:/repo" -v "$OUT:/out" \
  ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f \
  git /repo --report-format json --report-path /out/gitleaks.json --redact
```

`--redact` keeps the secret's value out of the report. The history scan needs the real git
folder inside the container: in a linked worktree run it from the main
working tree (`git worktree list`, first line), which holds the same history. Fixture values the test compose
file declares on purpose (`deploy-topology` → Step 6) are not findings;
anything else that looks live is P0 until the user says it is a dummy.

## Patterns — `semgrep`

Code patterns of the OWASP Top 10 and the stack's own pitfalls.

```bash
docker run --rm -v "$PWD:/src" -v "$OUT:/out" \
  semgrep/semgrep:1.189.0@sha256:2408c330d17e5454690bb878ecbe48161ca20dca131c763128f0dc4b01e27d40 \
  semgrep scan --config p/owasp-top-ten --config p/<stack> \
  --json --output /out/semgrep.json /src
```

`<stack>`: `p/typescript` and `p/react` for a TypeScript project,
`p/python` for Python; one `--config` per pack. Exclude generated code,
`node_modules/`, test fixtures and `documentation/` with `--exclude`.

Reading it: semgrep matches shapes, not data flow. A raw SQL string built
from constants is not an injection; the auditor follows each hit to see
whether outside input reaches it.

## Docker images — `trivy` (run by the build, not here)

`scripts/build-images.sh` scans what it builds: the candidate right after the build, by the images' names, and the kit once
more from its tar, since the vulnerability database is newer by then. The audit reads the candidate's result and runs nothing.
By hand, the same two commands:

```bash
python3 <plugin>/deploy-topology/scripts/trivy_images.py "$OUT" --severity UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL --images <project>-backend:<tag> <project>-frontend:<tag>   # the candidate
python3 <plugin>/deploy-topology/scripts/trivy_images.py release/<version>/<project>-<version>.tar "$OUT" --severity UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL
python3 <plugin>/deploy-topology/scripts/scan_summary.py "$OUT" <version>
```

It writes one report per image, named by its container — `$OUT/trivy-backend.json`, `$OUT/trivy-frontend.json` —
at every level, as the registry's kit, and `$OUT/images.json` — which images were checked and which scan
failed; `scan_summary.py` builds `$OUT/summary.txt` from them. Only these files of its own are removed before a
scan. The script keeps the `pipeline-trivy-cache` volume and scans by image name through the docker
socket, because `trivy image --input` over a multi-image archive gives
nothing and no error — a false «0 findings». An empty report is a failed scan, and so is one that ran out of 15 minutes.
It looks for secrets as well, at any severity: the files, the environment and the build history. A report names the rule, the file
and the lines; the values are cut before it is written, and only the owner can read it. Exit 2 means a CRITICAL or a secret; `deploy-topology` →
`references/images.md` → What stops the hand-over says what follows.

## When a scanner cannot run

No Docker and no local tool: `pipeline` → `references/missing-tool.md` first — the user may
want the tool installed. Refused, nobody to ask, no network for the rule packs, or an image that
will not pull: write the row `⏭ пропущено: не запускался — <причина>` and name it in
the verdict line. The audit still runs its trace; the gap is the user's to
see, not the audit's to hide.
