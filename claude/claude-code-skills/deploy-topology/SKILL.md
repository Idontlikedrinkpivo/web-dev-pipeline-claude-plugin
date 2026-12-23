---
name: deploy-topology
description: >-
  Docker for the app in two runs: test and dev stands right after the skeleton (images, compose, env files), the
  release kit at the end. Use for «докер», «docker-compose», «собери стенд», «собери образ», «переменные окружения»,
  «инструкция по развёртыванию». The server upload is the user's step; not CI.
---

# Deploy Topology

Three environments, two compose files, one image per container: the test and dev stands run in compose, prod leaves
as the kit — the images, the variables file, DEPLOY.md — and the operators run it their own way. The shape that makes
this safe is always the same: **what talks to what changes per environment; what the code does never does.** The
application does not know it is in test, dev, or prod beyond reading `APP_ENV` and refusing to start when an
environment's required config is missing or contradictory. Every variable is described once, in the app's config
schema, and the project's generator renders every file a person reads from it (`references/env-and-config-contract.md`).

## Scope

**USE when:**
- The skeleton stands (`repo-scaffold`) and the stands come next, or the user asks to containerize an app
- The version is ready and the question is its release kit
- A single dev-only compose needs to grow into the two-stand shape

**NOT for:**
- Choosing the stack, the framework, or the database — architecture already
  decided that
- Kubernetes manifests, secrets-manager wiring, pushing to a registry,
  deploying anywhere — images leave as a tar file with `DEPLOY.md` beside
  it (Step 8); what happens to them next is the operator's flow
- The CI workflow that runs these checks on every push/PR — `ci-pipeline`,
  once this skill's test topology and compose-contract tests exist
- Writing business logic, entities, or new endpoints
- A repo with no runnable app yet — run `repo-scaffold` first

## Inputs

| Input | Required | Source |
|---|---|---|
| An app that starts and has `/health/live`, `/health/ready`, `/metrics`, JSON logs on stdout and a graceful SIGTERM — the skeleton is enough for the stands | **yes** | `repo-scaffold`; for the kit, `work` too |
| The target cluster: ARM, or a rule against shells in images | when known | the user or their platform's requirements; Step 2 asks the shell question once |
| External dependencies this app calls | **yes** | architecture's adapters (a database, an object store, third-party APIs) |
| Which dependencies must be mockable | **yes** | ask if not obvious: anything the app calls over the network in a test run needs a mock/fake, or the test suite becomes an integration suite that needs live credentials |
| Containers: backend, client (SPA or SSR), workers | **yes** | architecture foundation §1 (containers view) and §5 (folders) |
| Upload size and request-time NFRs | for the SPA image | the SRS NFRs through foundation §1 «Решения по NFR» — they set nginx's limits (`references/images.md`) |
| Existing compose/Dockerfile/env schema | when present | read and extend in place — do not fork a parallel set of files. An older project's own `env_files.py` script, `{test: …}` template or `docker-compose.prod.yml`: `upgrade-code`'s `env-schema` row first |

If the three service paths are missing, that is a `repo-scaffold` gap
(`upgrade-code` for an older project): say so and stop rather than
inventing them here — the images, probes and DEPLOY.md all point at them.
A `/health` that is an operation of the API contract (an `operationId`, an
FR) stays as it is: the service paths sit beside it, and removing a
contract operation is a plan's decision, never this stage's.

## The three environments

| | **test** | **dev** | **prod** |
|---|---|---|---|
| Database | local, in this compose file | local, in this compose file | **external**, no local service |
| Object storage / queue / cache | local (e.g. SeaweedFS for S3), in this compose file | local, in this compose file | **external**, no local service |
| Third-party APIs (payment, mail, external HR/LLM/etc.) | **mocked** — fixture-backed, no network call | **real** — real credentials, real network calls | **real** |
| Port publishing | loopback | loopback; only the site opens to the network, by `DEV_BIND=0.0.0.0` | the operators' ingress and TLS terminator |
| Concurrency / worker count | one worker process per container, as in prod (a stack that still runs several keeps prod's count here, or its concurrency bugs show up only in prod) | same as test | one per container; the operators scale by replicas |
| Secrets | fixture values inline; an outside secret in `.env.test.local` (optional) | `.env.dev.local` (required), **never committed** | the operators' store, from the kit's variables file |
| Runs from | `docker-compose.test.yml` | `docker-compose.dev.yml` | the kit, by the operators — no compose file in the repository |

The asymmetry is the whole point: **test and dev share infrastructure
shape (local DB/storage) and differ only in whether external APIs are real;
dev and prod share "real APIs" and differ only in whether the
DB/storage is local.** A compose file that collapses the stands into one file with profiles ends up with a flag
nobody remembers to set; two files read top-to-bottom are worth the duplication. Prod has no compose file: the
operators never get one, and a prod compose in the repository drifted from what they were told.

## Workflow

### Two modes

| | `MODE stands` | `MODE kit` |
|---|---|---|
| When | after the skeleton; on an increment with a new variable, service or container | near the end, after the UI run and the audit, asked every version |
| What | images, the two compose files, env files, the verify skill, the proof on the stand | release images, scan, archive, `deploy.md` |
| Steps | 1–7b, 9 | 1 (as a diff), 7–9 |
| Read first | `references/stands-mode.md` | `references/kit-mode.md` |
| Progress file | `progress-stands.md` | `progress-deploy.md` |

The invocation names the mode. Without one, take it from the request: words about a stand, Docker or variables mean the
stands, words about a kit, a hand-over or the deploy instruction mean the kit. An image alone («собери образ») is the
stands while `docker-compose.test.yml` is missing, the kit once it is there. Say which one starts and what it
leaves out in one line before the first step («Собираю стенды; комплект для сервера — отдельно, перед выпуском»), so that
the user can turn it round.

Before the first step, create the mode's progress file in `documentation/plans/<version>/` per `pipeline` →
`references/progress-files.md` — the rows of the mode's file, `⏳ ждёт` — and post its progress line
(`python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/progress_link.py" <the file>`, pasted as printed). Set each row
`🔄 в работе` → `✅ готово` (or `⏭ пропущено: …`) as you go, the progress line after each. An image build runs for
minutes: its row says so. The «Состояние:» line names the running step and the contract tests; its time is the script's.

### A repeat release

A project with `documentation/deploy/deploy.md` from an earlier version: the kit is optional, and every version is asked —
never dropped silently as «containers are already there» (several versions in a row closed with no kit and no question: the stage
list dropped it as done). First the question (`pipeline` → `references/question-format.md`), unless the user's own
words already asked for the kit: «Собрать комплект поставки `release/<version>/`? A. Собрать B. Не нужен — в итоге
запишется «не собирался»». B ends the stage: the summary's «Релиз» row «не собирался — не нужен». A runs the short list
of `references/kit-mode.md` → A repeat release. A version that is out — `release/<version>/ПЕРЕДАН` or the tag
`v<version>` — is never built again (`references/images.md` → Version, date, tag); «отдал комплект», «передал версию»
is no run of this stage, only the mark (`pipeline` → `references/service-version.md` → A rebuilt kit).

### Step 1. Inventory before writing anything

List every external dependency the architecture's adapters name: the
database, any object storage / cache / queue, every third-party API. For
each one, decide:

- **Local-in-compose for test+dev, external for prod** — stateful
  infrastructure the team's own stack manages (Postgres, Redis, an
  S3-compatible store via SeaweedFS or similar — any S3-compatible image
  works; verify it pulls).
- **Mocked for test, real for dev+prod** — anything outside this team's
  infrastructure that costs money, has side effects, or needs credentials
  this repo should not hold in test (payment gateway, third-party HR/LLM
  API, outbound email).

A dependency that is neither — always real, in every environment, no local
substitute possible — is rare and worth asking about explicitly rather than
guessing.

Questions addressed to this stage — `python3 "${CLAUDE_SKILL_DIR}/../doc-versioning/scripts/open_questions.py"
"$PWD" --for "релиз"` — the session asks the group «спросить пользователя» and settles or asks the rest, before Step 2 (`pipeline` →
`references/decision-changes.md` → Questions addressed to a stage, that section only).

### Step 2. Images

One image per container, the same image in all three environments.
Read `references/images.md` first: it holds the backend image, the SPA
image on `nginx-unprivileged` with the config copied from `assets/nginx/`,
and what each takes from the environment. A stack skill it names
(`fastapi`, `typescript-fastify`) is a folder of files,
`${CLAUDE_SKILL_DIR}/../<name>/`: read them there, do not call the `Skill`
tool for it. Match `images.md`; do not add labels or
ports it does not have. No dev-only tooling baked in, no `--reload`/hot-reload flag in `CMD` (that belongs to a local
non-Docker dev loop, not the container). The process reads its worker/
concurrency count from the environment (1 by default) rather than a
hardcoded flag, so changing it later is a compose edit, not an image rebuild.

Four project-level facts shape every Dockerfile (`references/images.md`):

- **A numeric non-root `USER`** ends each final stage (1000 Node, 10001
  Python and Go, 101 nginx-unprivileged, 65532 shell-less): Kubernetes'
  `runAsNonRoot` can verify only a number.
- **Shell or not — asked once per project**, for the backend. Reuse the card's «Образ» row, the existing
  Dockerfiles' base or the progress file's Step 2 row; none — ask (Shell or no shell). The frontend keeps its shell
  either way: nginx's entrypoint takes the backend from `BACKEND_SERVICE` and DNS from the pod's `resolv.conf` at
  start; its shell-less variant only on the owner's direct words, after its own question and warning. No image
  carries `127.0.0.11` or a backend's address; in Kubernetes `BACKEND_SERVICE` is the full name
  `<service>.<namespace>.svc.cluster.local:<port>`.
- **One platform**: `linux/amd64`, or `linux/arm64` when the user says the
  cluster is ARM (Architecture).
- **Base references checked against the registry** (Checking a tag), never
  remembered. The compose healthcheck asks `/health/ready` through the
  runtime (`node -e`, `python -c`, Go's own subcommand), never `wget`/`curl`.

`CMD` / `ENTRYPOINT` in exec form (`["python", "-m", "app"]`), never shell
form — a shell-form process does not receive SIGTERM and is killed after
the stop timeout. The app drains in-flight requests on SIGTERM within
`SHUTDOWN_TIMEOUT_SEC` and exits 0, and it logs JSON lines to
stdout/stderr, never to a file inside the container. Pin the base image to
an exact tag (a digest where the vendor publishes only moving tags, or the
project already pins digests); `latest` or a bare major makes two builds
of the same commit differ. Use a multi-stage build when the toolchain is
not needed at runtime.

Write `.dockerignore` in the same step, the whole list of `references/images.md` → `.dockerignore` in its order:
Docker obeys the last line that matches, so secrets and keys, closed in every folder, come last. Without it a
`COPY . .` bakes a `backend/.env`'s real secrets into a build layer. Each Dockerfile sets `APP_VERSION` and
`CI_COMMIT_SHORT_SHA` from build arguments, and the client loads nothing from a public CDN: a closed network has none.

### Step 3. The mock/live gate lives in the app, not in compose

Whatever selects mock vs. real behavior for a third-party API must be a
config value the application itself validates — typically "this directory
of fixtures is set" or "this flag is on" — **and the application refuses to
honor it unless `APP_ENV=test`.** Compose merely sets the value per file;
the enforcement that a mock cannot leak into dev or prod belongs to the
same fail-fast config layer as Step 5, not to compose alone. Two ways to
leak a mock into prod: someone copies a compose file and forgets to blank
the mock directory, or someone sets it in the operators' variables. Only
an application-level check catches both.

### Step 4. Two compose files

If `repo-scaffold` left a single `docker-compose.yml`, first
`git mv docker-compose.yml docker-compose.dev.yml` and extend it in place
(history follows the file). Whenever this stage changed the stands, update the `compose:` line of
`documentation/project-map/project-map.md` — both files and every container — and run
`python3 "${CLAUDE_SKILL_DIR}/../repo-scaffold/scripts/map_check.py" .` until it exits 0. No bare
`docker-compose.yml` with services remains — `docker compose up` without `-f` should fail rather than guess an
environment. The one exception is a project whose people already start it by that command (moved by `upgrade-code`): a short
file that only includes the dev stand (`references/compose-shape.md` → A project moved to two stands).

Read `references/compose-shape.md` for the concrete shape and the
invariants each file must hold. In outline:

- `docker-compose.test.yml` — local DB + local object storage (+ their
  one-shot init/seed containers) + a one-shot `migrate` service + `backend`
  with the mock gate on (+ `frontend`, the frontend image, when the
  architecture has a client). Everything the test suite needs to run inside
  Docker with zero external network access. Copyable — no
  `container_name`, host ports from variables with defaults, volumes
  without a fixed `name:`, the application images named
  (`references/compose-shape.md` says why each matters) — with
  `scripts/e2e-stands.sh up N` / `down` beside it (`down` removes the
  stands' containers, volumes and networks, never the images), so a long browser run
  takes several identical stands (`ui-test-cases` →
  `references/parallel-stands.md`).
- `docker-compose.dev.yml` — same local infrastructure shape as test, mock
  gate off, real third-party credentials and the machine's values from the required `.env.dev.local`.

Every non-secret value of a stand is in its file's `environment:`; `.env.<stand>.local` holds only secrets and the
machine's values, and a value compose sets is never repeated there (`references/env-and-config-contract.md` → Where
each value lives). Every port publishes on loopback (`"8080:8080"` binds all interfaces); `DEV_BIND` opens only the
dev site. No `docker-compose.prod.yml`: prod is external stores and the operators' ingress, written in DEPLOY.md.

App containers (`backend`, `migrate`, `frontend`) in the test file run the kit's images hardened — `read_only`,
`tmpfs: [/tmp]`, `cap_drop: [ALL]`, `no-new-privileges`, no `user:` — as a restricted Kubernetes namespace will
run them, so the operators' preflight finds nothing new. In test, `migrate`
and `backend` connect as an ordinary schema owner and a rows-only account,
never the image's superuser (`docker/db-init/roles.sql`) — the rights
«Для DBA» asks of their DBA (`references/compose-shape.md`).

`migrate` is a one-shot service in every file: it runs the project's
migrate command over the SQL files in `documentation/db/migrations/`
(carried in the backend image at that same path) to completion, `backend` depends on it with
`condition: service_completed_successfully`, and the application process
itself never runs a migration on startup. This is what keeps "which
migration is live" a deployment-time fact instead of a race between however
many app replicas start first, or a schema change under a live
connection's cached type information.

### Step 5. Fail-fast config validation

The application's own config/settings layer — not compose, not a shell
script — enforces the rules that must never depend on someone remembering
to set a flag correctly. Read "The fail-fast rules" in
`references/env-and-config-contract.md` while writing this validation; it
gives each rule's failure message and why it crashes rather than defaults.

- An unset `APP_ENV` (or equivalent) refuses to start.
- The mock gate (Step 3) refuses to activate outside `APP_ENV=test`.
- A prod-only guarantee that depends on network topology (secure cookies,
  HSTS, TLS-only) refuses to start if the paired flag is not also set — one
  flag alone is not proof the terminator is actually there, but a
  contradiction (secure cookies on, TLS flag off) is proof something is
  wrong.
- Every secret and external credential prod needs has **no default** in
  the schema — a missing one is a startup crash with the variable's name, not a silent fallback.
- With several replicas the architecture's «Решения по NFR» has the sum of
  database connections. Validate at startup that processes × pool fit one
  replica's share of it, instead of discovering the overrun under load; no
  such row — name the gap in the report, do not invent the numbers.

### Step 6. The env schema and its generator

Read `references/env-and-config-contract.md` and the project's own schema: `repo-scaffold` left it with the generator, so a new
setting is an entry there, not a reason to read a template. The stack's template — `references/env-doc-typescript.md` (zod),
`references/env-doc-python.md` (pydantic-settings), `references/env-doc-go.md` — is opened only when the project has no
generator or env:check does not start. The project has in the end:

- **The schema module** beside config, which re-exports it: one entry per variable the app reads — parser, block,
  `required`, `secret`, the one-line purpose, the default, the prod value, the two table cells — plus the frontend's
  variables and the short list of names only compose reads. The required list is derived from it; the start check
  uses that list. An empty value is unset; an unknown name is ignored.
- **The generator** `backend/scripts/env-doc.ts` / `env_doc.py` with env:doc and env:check: it renders
  `deploy/prod.env.example`, `deploy.md`'s tables between the `<!-- env-doc:… -->` markers and the root
  `.env.example` (only what the `.local` files may hold; headers are the file names). Nobody edits the three by hand.
- **The stand targets** (`references/compose-shape.md` → Make/task-runner targets): `.env.test.local` created empty
  with mode 0600, `.env.dev.local` required and named when missing, `up-test` and `up-dev` with
  `--env-file .env.<stand>.local`, removing the exited one-shot containers; `build-candidate` and `up-candidate`. No `env`, `env-*` or `up-prod` target.
- Only test fixture values (a dummy API key, a well-known local password) sit inline in compose. Anything that would
  matter if leaked lives only in a gitignored `.env.<stand>.local` or the operators' store.

### Step 7. Compose-contract tests

Encode the invariants that must never silently regress as tests in the
project's own test suite, not just as prose here. One test per invariant —
`references/compose-shape.md` → The compose-contract tests holds each one's exact keys; read it before
writing them:

- both stands' ports on loopback, only the dev site behind `DEV_BIND`; no prod compose file or prod local file;
- `migrate` unpublished and awaited by `backend`;
- the test file copyable;
- Dockerfiles: no hot reload, exec form, pinned `FROM`, numeric non-root `USER`;
- app services hardened, two database accounts in test;
- the client's nginx: no placeholder left, only `/api/` and `= /health/ready` proxied to `$backend_upstream`, no
  `127.0.0.11`, the healthcheck per the shell answer; `scripts/image-smoke.sh` (`images.md` → The images' smoke);
- the build script and the release folder;
- `deploy.md` agrees with the test stand's kit containers, the Dockerfiles and the schema ("The sync test" in
  `references/deploy-doc.md`);
- `.dockerignore` hides secrets and keys in every folder, the migrations' too, and neither migrations nor code;
- `backend`'s healthcheck and stop grace period;
- the env files: env:check clean, their layout, the schema entries, `.env.example` lists only the `.local` keys and
  none a compose file fixes, the kit's secrets empty or `<заглушка>`, the build stopped by a failing env:check
  (`references/env-and-config-contract.md` → The tests the project gets);
- the mock gate refused outside `APP_ENV=test`.

These are cheap and exist so a future edit that reopens a closed hole (an
all-interfaces port publish, a mock flag with a default) fails CI instead
of shipping — nobody notices infra regressions locally, everybody in prod.

### Step 7a. The project's verify skill

Write `.claude/skills/verify/` — how to launch the test stand, what
«ready» means, a read-only doctor, how to drive it per role, where evidence
goes, how to clean up, and the stand's traps — per
`references/verify-skill.md`, then prove it by running it end to end once.
Every later stage that runs the app reads it instead of rediscovering the
stand. An existing one is refreshed, not rewritten: doctor, one drive per
feature this iteration changed, the map extended, drift fixed
(`references/verify-skill.md` → Keeping it honest).

### Step 7b. The stand's proof: service contract and resources

Needs the test stand (`up-test`), not the verify skill: after Step 7a on
the stand its proof brought up, before the cleanup — or alone
(`references/deploy-doc.md` → The stand's proof). The stands run items 1 and 2, the kit all three.

1. **The service contract in the container.** Stop `backend`, then run
   `repo-scaffold`'s check against that container:
   `python3 "${CLAUDE_SKILL_DIR}/../repo-scaffold/scripts/service_check.py" --port <APP_PORT> --expect-ready --shutdown-timeout <SHUTDOWN_TIMEOUT_SEC> -- docker start -a <backend container>`
   (`docker start -a` passes SIGTERM on and exits with the container's
   code; `docker compose run` adds lines that are not JSON). It proves
   probes, metrics, JSON logs and the SIGTERM exit under the read-only root
   and the image's `USER`; then start `backend` again.
2. **The platform's preflight.** `python3 "${CLAUDE_SKILL_DIR}/scripts/image_preflight.py" stand . --secret-free <project>-backend:test`
   (the candidate's tag when the stand runs on it): its own copy of the stand on free ports; UID 5000, no database, a frontend with no backend, probes out of the log, `docker stop`, a refusal
   that names each required secret left empty. It takes minutes: give the call a time limit of 10 minutes. Keep the stand up: the copy's images are compared with it. Each line is a defect of the image, the
   app or the compose file, fixed before the hand-over; «не смог подобрать значение» is checked by hand.
3. **Resources.** Idle, typical at a fixed request rate, peak under the
   fullest load, each app container's time to ready, on an image of this
   machine's architecture (or marked as emulated) — DEPLOY.md's «Ресурсы»
   with the date and how, and a startup probe when ready takes over 10 s.
   No Docker here: say so; the section reads «Не замерено».

### Step 8. The release for hand-over

The operators get one folder per release and nothing else — every file
the plugin produces for them: the image archive, `DEPLOY.md` with its picture, the
variables file and the API contract `openapi.yaml`. There is no prod compose
file — they run the images their own way, so they need the facts written down. From `upgrade-docs` (`MODE as-is`,
a project with its own containers and no deploy document): only item 2,
from the project's own Dockerfiles and compose files as they are
(`upgrade-docs/references/as-is.md`).

1. **Check the security audit.** First `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/after_work.py" .`: a check still
   running, rows waiting for a fix, or fixes nobody has looked at → «Проверки не закончены: <что именно>. Закончить их до сборки?»
   (`pipeline` → `references/transition-texts.md` → Checks): the kit would carry code nobody checked. Then read the first line of
   `documentation/plans/<version>/security-audit.md`. An open P0
   (`релиз заблокирован`) stops the stage before any release work: name the findings and ask —
   fix first (a fix plan), or build anyway, which goes into the report's
   «Принятый риск» with the date. No report means `security-audit` did not run: refused in `"declined"` — the user has answered, copy the reason into the summary; else
   ask before any release work (`pipeline` → `references/question-format.md`) — «Аудит безопасности в этой
   итерации не проводился. A. Провести сейчас (рекомендую) B. Собирать без него — пропуск запишется в итог» — and
   on B write that into the summary's «Безопасность» row. A line and going on let a release go out without the
   audit, which the owner's question then found a P1 in.
2. **Write `documentation/deploy/deploy.md`** per `references/deploy-doc.md`:
   «Карточка сервиса» first, then every section of its template — probes
   with their timings, the measured resources, dependencies with the
   variable, port and direction of each, «Для DBA», logs, metrics,
   shutdown, pod security, tracing, the first start (ask when the
   architecture and SRS do not say how the first admin or seed data
   appears) — naming only the files the release folder holds. Its variables tables and
   `deploy/prod.env.example`, the variables file the operators fill, are env:doc's render of the schema, never
   typed. Facts come from the test stand's kit containers, the Dockerfiles, the schema, the database schema and the
   measurement; env:check and Step 7's sync test hold them together. Then the picture of «Сеть и проверки»: dispatch
   `diagram-artist` (`diagrams` → Dispatch) — now, before the script of item 4 runs, because the kit takes it from
   `documentation/deploy/diagrams/`; there is no review here to wait for.
3. **Write `scripts/build-images.sh`** and its targets per `references/images.md` → The candidate, Hand-over. The stands
   write the mode `candidate`: the images of one tag `<version>-<YYYYMMDD-HHMM>` for the server's architecture, built before the
   checks. The kit adds the mode `kit`, which **packs those same images and builds nothing**: one `docker save` of all of them into
   `release/<version>/<project>-<version>.tar`, and beside it every other file
   the operators get: `DEPLOY.md`; `<project>.env.example`, a copy of `deploy/prod.env.example` made after the
   script's first step, env:check (`references/deploy-doc.md` → The variables file — left out
   only when the user says the operators keep variables in their own
   store), with the first administrators filled by `scripts/fill-kit-env.sh` (from `assets/`, when the schema has
   such a variable); `openapi.yaml`, one file (a split contract bundled); `diagrams/`, the pictures `DEPLOY.md` shows; and
   `OPERATIONS.md` when the operations document exists (`operations-doc`,
   the next stage). The script ends by checking that every file `DEPLOY.md`
   names is in the folder, and fails naming the one that is not.
   `release/` is in `.gitignore` and `.dockerignore`. Images leave as the
   tar only — no push: the operators load them into their own registry. The bases are resolved again before the
   candidate (`references/images.md` → Checking a tag), not here, and `build/` holds the Dockerfiles, `.dockerignore` and the client's `nginx/`.
4. **Run it once** and report the folder, the tar size, the image tags, the platform and where the administrators
   came from (from `.env.dev.local`: «это список стенда dev; для прода задайте `ADMIN_EMAILS=… make build-images`»);
   if Docker or buildx is not available here, say so instead of claiming the
   build. Add the «Сборка образов» section to the README. Then
   `python3 "${CLAUDE_SKILL_DIR}/scripts/image_preflight.py" contents <each image:tag>`: what is inside each image.
5. **The scan** is the script's own last step: `scripts/trivy_images.py` and `scripts/scan_summary.py` (copy both
   from this skill's `scripts/` as they are, Python and TypeScript alike) over the tar into `release/<version>/scan` —
   `trivy-backend.json`, `trivy-frontend.json` and `summary.txt` in the registry's form, written when the scan stops
   the build too (`security-audit` → `references/scanners.md` → Docker images, with its proxy, cache and
   fallback rules): vulnerabilities at every level, secrets too. Exit 2 — a secret or a CRITICAL — stops
   the hand-over, `references/images.md` → What stops the hand-over, the same inside
   `upgrade-code`; HIGH goes into the closing report and under «Образы»
   in `security-audit.md` when it exists. A separate step was a step to forget: a kit built by hand went out
   unscanned. An operator's rebuild uses `build/`'s Dockerfiles, not this script.

`release/`, not `dist/`: `clean` scripts and bundlers empty `dist/` before a
build, and the hand-over archive would go with it. A folder per version
keeps the previous release for a rollback; a new build replaces its own only while that version is not out.
Then run `python3 "${CLAUDE_SKILL_DIR}/scripts/deploy_check.py" .` and fix every line before Step 9's commit; the stands run
it with `--stands`, which leaves the release and the deploy document out.

### Step 9. Commit

Commit what this mode wrote on the iteration branch before the close: the
version tag and every push of the branch carry only what is
committed, and the next stage builds on these
files. Both modes edit files under `documentation/` — the project map, the stage's open questions, the kit also `deploy.md` —
so first wait for the site rebuild they started —
`python3 "${CLAUDE_SKILL_DIR}/../docs-site/scripts/rebuild.py" . --wait` —
and stage `documentation/_web-docs` with it (`docs-site` → Built at the first
document). One commit — `build(deploy): тестовый стенд и стенд разработки` or `build(deploy): комплект <version>` — with
what exists in this mode: the
Dockerfiles and `.dockerignore`, the two compose files,
`docker/db-init/roles.sql`, the env schema, the generator and its three rendered files, the
scripts and task-runner targets, the compose-contract and env tests, the README
section, `documentation/deploy/` and the project map's `compose:` line —
staged by name, never `git add .`. Nothing under `release/` or
`documentation/plans/`, and no `.env.*.local`. The verify skill already has
its own commit (Step 7a); an architecture fix has its own (Guardrails). Each
addressed question settled is marked `Решено: <где>` in its `open-questions.md`, staged in this commit. Then
close: the report — for the stands by `references/stands-mode.md` → Commit and close; for the kit the release folder, the
tar size, the image tags, the scan, the questions settled, the list «Решено без вас», then `references/kit-mode.md` →
The last message — and the next stage, per `pipeline` → "Asking before a transition".

## Guardrails

- **A value that departs from the architecture.** A port, a variable, a
  service name, an image or a command that turns out different from what
  `architecture.md` says (the port is taken, the user picks another name)
  is settled first — by the user, or here when the choice is this stage's
  own — and then the architecture is fixed and committed at once, with no
  version change (`pipeline` → `references/decision-changes.md`). A config
  that silently departs from the document sends the next plan building
  against the old one.
- **A one-time risky step left out of `deploy.md`.** If a cutover (new
  external DB, new external storage, a secret rotation) has an
  order-sensitive sequence where doing it wrong is destructive or leaks
  data, write that sequence into `deploy.md` as its own section rather than
  trusting it to be improvised correctly once, live.

## Before you finish

Go through the list at the end of your mode's file. `deploy_check.py` — with `--stands` in that mode — has checked what code
can decide; each line it prints is fixed first.

## References

- `references/stands-mode.md`, `references/kit-mode.md` — the steps, the differences and the closing list of each mode.
- `references/images.md` — the images with and without a shell, the shell
  question, tag checks, `.dockerignore`, healthchecks, the smoke, platform, tag and release folder (Steps 2, 8).
- `scripts/image_source.py`, `scripts/candidate.py` — copied into the project's `scripts/`: what the stand's images were built
  from, and the build that is checked and handed over (Steps 4, 6, 7a, 8).
- `scripts/trivy_images.py`, `scripts/scan_summary.py` — copied into the project's `scripts/` with the stands (Step 6), since the
  candidate is scanned; `assets/fill-kit-env.sh` — with the kit (Step 8).
- `references/deploy-doc.md` — what `deploy.md` holds, where each fact comes
  from, the stand's proof, and its sync test (Steps 7, 7b and 8).
- `assets/nginx/` — the SPA image's nginx config and templates, copied as
  they are with the `<<…>>` values filled (Step 2).
- `references/compose-shape.md` — the concrete file-by-file compose
  skeleton, the hardening of app containers, the two database accounts,
  and the exact invariants each service must hold (Step 4), with the
  compose-contract tests key by key (Step 7).
- `references/verify-skill.md` — the project's verify skill: its sections,
  the doctor's checks, the proof run, how stages use and refresh it (Step 7a).
- `references/env-and-config-contract.md` — one description per variable in the schema, where each value lives,
  the generator and the layout of its files, the variables every backend has, the fail-fast rules, the tests
  (Steps 5–7); `references/env-doc-typescript.md`, `references/env-doc-python.md` and `references/env-doc-go.md` — their templates.
- `repo-scaffold` (skill) — the empty-skeleton stage the stands follow;
  read its single dev-only compose (if any) before writing two.
- `ci-pipeline` (skill) — the consumer of `docker-compose.test.yml`: it
  wires that exact fixture shape into a workflow that runs on every push/PR.
- `pipeline` (skill) — where this stage sits. At the close, ask about the
  stage its table names after this one, per "Asking before a transition".
  Read it at the end instead of naming a next step from memory.
