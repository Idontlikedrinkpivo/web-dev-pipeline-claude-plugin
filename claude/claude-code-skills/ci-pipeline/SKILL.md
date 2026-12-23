---
name: ci-pipeline
description: >-
  Writes the CI workflow (GitHub Actions; GitLab or CircleCI on request) running lint, typecheck and tests on each
  push and PR. Use for «настрой CI», «проверки на PR», «чтобы сломанный код не попал в main». Not CD.
---

# CI Pipeline

CI is the independent re-check, not a second definition of "passing". Every
step in the workflow this skill writes calls a command the project already
has — `make lint`, `make typecheck`, `make test` (or `npm run lint`,
`npm run typecheck`, `npm test`), the targets `repo-scaffold` created — and
never introduces a parallel rule set that can drift from what a developer
runs on their own machine.

**Why this matters more than usual in this pipeline:** `work` dispatches
subagents to write code, and `code-review-unit`/`code-review-full` are
themselves agents judging that code. Every one of those is a claim about the
tree at one point in time, made by something that can misreport. CI is the
one deterministic, non-agentic re-check: same commands, clean checkout, every
push — the thing that catches "the worker's report said tests passed but the
test file was never committed" class of failures at the repository level
instead of trusting the run report.

## Scope

**NOT for:**
- CD — building/pushing a release image, deploying to the prod topology
  `deploy-topology` defined. That is the user's shipping flow, same
  exclusion `work` and `deploy-topology` already state.
- Branch protection rules, required-reviewers settings, merge queues — repo
  settings the user configures once in the platform's UI; this skill can
  name which check names to require, not set the setting.
- Inventing a check the project doesn't already run locally. If there is no
  `lint` command yet, that is a gap in the project's own tooling, not
  something CI papers over by inlining a linter invocation nobody runs
  outside CI. The `security` job (Step 7) is the one bounded
  exception, and it says how it comes back under this rule.
- Provisioning real secrets, deploy credentials, or anything beyond the
  test-fixture values `docker-compose.test.yml` already uses in the clear.

## Inputs

| Input | Required | Source |
|---|---|---|
| The project's own check commands | **yes** | `Makefile`/`package.json`/task runner — `lint`, `typecheck`, `test`, and any per-language test command |
| `docker-compose.test.yml` | when the checks need a service | `deploy-topology` — the exact fixture credentials, images, and versions this workflow's service containers must match |
| Stack / language | **yes** | architecture §1 Стек — picks the setup action and cache strategy |
| CI provider | ask if not obvious | GitHub Actions is the default below; for another provider see `references/providers-and-stacks.md` |

Without the project's own commands already existing, stop and name the gap
— do not write `ruff check .` directly into the workflow when there is no
local `lint` target calling it. This stage adds no check target of its own
except the audit target (Step 7): a missing `lint`, `typecheck` or `test`
stops the stage and names the skill that owns the tooling —
`/dev-pipeline:upgrade-code` (its quality gates) in a running project,
`repo-scaffold` in a new one — because a target written here to unblock CI
is a check nobody chose for the developer's machine. This holds per part: a repository with
a backend and a frontend needs `lint`, `typecheck` and `test` in each, and
a part missing one is a stop that names it, never a job that quietly
skips it — the quality gates are `repo-scaffold/references/quality-gates.md`.
The dependency audit of every part lives in the `security` job (Step 7).

**Without `docker-compose.test.yml`, find out first whether the checks need a service at all**: the architecture's §1
Стек, `TEST_DATABASE_URL` and `TEST_REDIS_URL` in the tests, a client of a database, a queue or an object store among the
dependencies.

- **None** (a library, a command-line tool, a frontend without its own backend): write the workflow with install, lint,
  typecheck and test, without the infra and the migration steps, and ask nothing about a stand — there is nothing for it
  to hold.
- **Some**: do not invent infra services or emit a workflow — hand back to `deploy-topology` (`MODE stands`, the stage
  before this one), since CI can only mirror a test topology that already exists. Ask «Тестового стенда нет, а
  автоматические проверки кода повторяют его…» (`pipeline` → `references/transition-texts.md` → No stand), also a user who
  asked for CI directly.

The stage runs right after the stands, while the application is still the empty skeleton: every check has a command
and almost nothing to check. That is the point — the first unit of code lands under checks that are known to be green.

## Keep the steps

Create `documentation/plans/<version>/progress-ci.md` before Step 1, per `pipeline` → `references/progress-files.md`: one
row per Step 1–10, `⏳ ждёт`. Post its line in the chat
(`python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/progress_link.py" <the file>`, pasted as printed), and set each row
`🔄 в работе` → `✅ готово` as you go, the line after each. An open row is what tells the next session that the stage is
half way: a workflow file alone looks finished. **The file is there with open rows** → go on from the first of them; the
rows above it stay done unless what they read has changed since (`git status`, `git log` of the workflow, the compose file
and the command files).

## On an increment

Once the workflow exists, it changes only with what it repeats. Come back when the stands got a service, when the
project got a check command (a new toolchain, `test:e2e`, an audit target), or when a fixture value moved. Look at
`git diff` of `docker-compose.test.yml` and of the command files since the workflow's last commit, and edit the lines that
answer to it: the service in both the `up --wait` list and the runner's env (Step 2), the command as a step or a job (Steps
1 and 4). The rest of the file stays, the pinned actions too. Then Steps 8–10; in
`progress-ci.md` the steps the difference does not need are `⏭ пропущено: не менялось`, since an open row says the stage is half
way. A difference that CI does not repeat
(a dev-stand value, a log setting) needs no edit: say so and close.

`pipeline` → `scripts/where_am_i.py` says «изменились … — повторить пробный прогон» when the compose file, the Makefile
or the `scripts` of a `package.json` changed after the stage was closed: the proof is older than what it proves. Do the
above; with nothing to edit, Step 8 alone and Step 9's empty commit.

## Output

Write **`.github/workflows/ci.yml`** (GitHub Actions default). Required
top-level keys: `name`, `on`, `jobs`. Do not leave the workflow as a
snippet in a note. Other providers keep the same shape under their own
path (`.gitlab-ci.yml`, etc.).

The host reads workflows only at the repository's root, so for a project
in a subfolder the file goes there, and names the project's folder in
`defaults.run.working-directory` (a `cd` or paths on other providers),
written without `./`. That setting holds for `run` steps only:
`python-version-file`, `node-version-file` and `cache-dependency-path` of
the setup actions carry the folder themselves, and the secret scan mounts
`$GITHUB_WORKSPACE`, where `.git` is.
With several projects in the repository each has a file of its own
(`ci-booking.yml`): the folder's name in it is how `where_am_i.py` tells
whose CI it is. Each file also has a `name:` of its own (`CI booking`):
`concurrency` groups runs by that name, so two workflows named `CI` would
cancel each other's checks.

Start from `references/ci-skeleton.md` — one complete minimal workflow
with the Step 6 hardening already in place, in a compose variant and a
service-containers variant. Read it before writing the file; the steps
below say why each part is there. The skeleton shows GitHub Actions with
a Python and a Node job. When the provider or a toolchain differs, read
`references/providers-and-stacks.md`: it maps each part of the skeleton
to the key or setting that carries it there, and gives the setup step
and cache per toolchain.

## Workflow

### Step 1. One job per independently-cacheable toolchain

Split by language/toolchain, not by check type — a Python lint failure
should not block a frontend test job from reporting, and each job gets its
own dependency cache keyed on that toolchain's lockfile. Do not merge every
check into one long job "to keep it simple"; the point of separate jobs is
that a frontend-only PR gets its frontend feedback without waiting on the
Python job's install step.

### Step 2. Reuse the test topology's exact fixture shape

Every credential, image tag, and port this workflow's services declare must
match `docker-compose.test.yml` value for value — same Postgres image and
version, same fixture user/password/db name, same S3-compatible store
image (SeaweedFS by default), access keys and bucket name. Two sources of truth for "what does the test
environment look like" drift apart the first time one of them is updated and
the other is not.

Prefer starting the infrastructure straight from the test compose file
when every infra service in it publishes its port on `127.0.0.1`:
`docker compose -f docker-compose.test.yml up -d --wait <db> <store>`,
then `docker compose -f docker-compose.test.yml run --rm <store>-init` —
infra services only, never `backend` or `migrate`. The one-shot init stays out
of `up --wait`: `--wait` treats its normal exit as a failure
(docker/compose#10596). The fixture values then
have one source and cannot drift; the language toolchain still runs on
the runner and reaches the services on `127.0.0.1`, as `make test` expects.

Fall back to `references/service-containers.md` only when a needed port
is not published or the runner has no Docker Compose. It shows each infra
dependency the provider's native way. On GitHub Actions that is a native
service container for every dependency — current GitHub Actions services
accept `command:` and `entrypoint:` — plus one step for the bucket init. A
manually-run container plus a readiness-poll loop is only for a provider
whose service config cannot override the image's command. When you fall
back, the fixture values are a copy — the
`Drifted fixtures` guardrail applies.

Host-side env on the runner is a second copy of the fixture contract, not
a new one. Must match `docker-compose.test.yml` and still be reachable
from the language job:

| Must copy onto the runner | Why |
|---|---|
| Image / user / password / db name | Same fixture the compose file already publishes |
| `APP_ENV=test` | Fail-fast config; mock gate only legal in test |
| Mock-gate variable | `${{ github.workspace }}/<mock-fixtures-dir>` — the runner's checkout of the fixtures, so tests make zero outbound calls |
| `DATABASE_URL` (and object-store URL) | **Host** `127.0.0.1`, not the compose service hostname; same `search_path` / schema as compose |
| `TEST_DATABASE_URL` | the same URL: the tests' database helper requires it and has no default address (`work` → `references/run-hygiene.md`) |
| `TEST_REDIS_URL` | only with Redis in the test compose file: the same service, image and password, host `127.0.0.1`; the tests require it and have no default address (`redis/SKILL.md` → Tests) |

A URL that still says `@postgres:5432` will fail on the runner. Do not
re-decide the schema name here.

### Step 3. Migration before test, same command as `migrate`

Run the schema migration as its own step, using the exact command
`docker-compose.test.yml`'s `migrate` service runs — not a reimplementation.
Skip it and tests fail against an unmigrated schema; reinvent it and a
second invocation quietly drifts from the one the test compose documents
as canonical. If the project's test suite already migrates itself (a fixture in
`conftest.py`/equivalent that runs migrations once per session), this step
is unnecessary; check before adding a redundant one.

### Step 4. The check steps are one line each, calling the existing command

```yaml
- name: Lint
  run: make lint
- name: Typecheck
  run: make typecheck
- name: Test
  run: make test
  env:
    PYTEST_ADDOPTS: --cov=<the source folder>   # pytest-cov; Vitest: npm test -- --coverage
```

Not `ruff check .`, not `mypy app` inlined — `make lint` / `make typecheck`.
The workflow file's job is plumbing (checkout, toolchain setup, service
containers, caching), never a second copy of what the command does. This is
what keeps "green in CI" and "green locally" the same claim.

The Test step is the one place that adds something: it runs the full suite
with coverage on, so the threshold the project keeps once in its test
tool's config (`coverage.thresholds`, `fail_under` —
`repo-scaffold/references/quality-gates.md`, the Coverage gate) fails the job. Turn
measuring on without a second command: `npm test -- --coverage` for
Vitest, `PYTEST_ADDOPTS: --cov=<the source folder>` in the step's `env:`
for pytest. Never a threshold on the command line — that would be a second
number. A project without the coverage tool or its threshold (no
`@vitest/coverage-v8`, no `pytest-cov`, no `thresholds` / `fail_under`)
runs the tests without coverage: `--coverage` would break the job, and
adding the tool is the quality gates' work, not CI's. Say so in the
report and name the fix — `/dev-pipeline:upgrade-code` (its quality-gates
change) or the gate in the next plan.

`make test` (or its equivalent) already includes the compose-contract tests, the deploy document's sync test and
the env-doc tests from `deploy-topology`, because those live in the project's own test suite — do not add a separate
CI step for them and do not scope the test runner's invocation to exclude the file they live in. The env-doc test runs
the project's env:check (the kit file, DEPLOY.md's tables and `.env.example` equal the render of the config schema —
`deploy-topology` → `references/env-and-config-contract.md`); a project with the generator but without that test gets
env:check as a step of the backend job, after the install: `npm run env:check` in `backend/`, or
`uv run python scripts/env_doc.py --check` (a Go project from the skeleton has the test).

**Browser e2e** (a frontend with a `test:e2e` target — `repo-scaffold`,
`frontend`): add it as its own job, `e2e`, that installs the engine
`test:e2e` runs and Chromium for the sign-in (the config names more: `playwright-cli` → `references/test-config.md` →
Browsers), starts the test stand with the project's own command — `make up-test`, or `scripts/e2e-stands.sh up 1` in a
project that has the script — with its address in `E2E_BASE_URL` (and `E2E_API_URL`), and runs `npm run test:e2e`: the
same stand and the same command as on a developer's machine, so a test cannot pass here against another copy of the
application. A
suite of several test files is split into shards by file — a matrix of
`--shard=<i>/<N>` jobs, each with its own stand, and a last job that merges
the reports (`ui-test-cases` → `references/parallel-stands.md` → In CI).
The e2e job runs on `pull_request` and on `push` to the default branch (`main`/`master`), not on every push to a
feature or iteration branch: a push to `iteration/<version>` runs lint, typecheck and the unit suite only. The
reason: the suite is the longest part of CI, and the iteration branch gets a push at every stage's close and
stop; the run on the PR and on `main` still catches a regression before it ships. The `if:` form is in
`references/ci-skeleton.md` → Optional: the `e2e` job.
When the repo has no such target, the workflow has no e2e step, and the
close (Step 10) says that browser tests are not in CI.

### Step 5. Triggers

`push` on the default branch and on `iteration/**`, and `pull_request` on every
branch — a check that only runs after merge catches the break too late to
be a gate. The iteration branches are listed because their pull request is
opened after the close: without them the iteration has no run on the server
to look at before its tag (`pipeline` → End of the pipeline, step 3). Do not add a schedule/cron trigger here; that belongs to whatever
periodic job the project needs (dependency audit, etc.), a different concern
from "does this change break the build" with different failure handling
(nobody is blocked on a nightly job) — a separate workflow file if the
project needs one. The PR-time `security` job of Step 7 is not that job:
it answers "did this change add a vulnerable dependency or a secret" on
the same triggers as the rest.

### Step 6. Harden the workflow skeleton

This workflow runs on every pull request, so its token and its actions
are an attack surface even though it holds no secrets. The items below
are GitHub Actions syntax; on another provider keep each item's intent
through the key or setting `references/providers-and-stacks.md` names.

- Top-level `permissions: contents: read`. Widen per job only when a step
  needs it, and name that step.
- Pin every action to a full-length commit SHA with the tag in a trailing
  comment (`uses: actions/checkout@<sha> # v7`). A tag can be moved; a SHA
  cannot. Do not copy a major from memory or from this file: resolve the
  latest major tag with `git ls-remote --tags` and pin its SHA
  (`references/ci-skeleton.md`).
- `actions/checkout` with `persist-credentials: false` — no later step
  pushes.
- `timeout-minutes` on every job, sized to a few times the normal run,
  so a hung service container does not burn the default six hours.
- `concurrency: { group: ${{ github.workflow }}-${{ github.ref }},
  cancel-in-progress: true }` so a new push to the same PR cancels the
  stale run.
- Dependency cache through the setup action's own cache input
  (`setup-python` `cache: pip`, `setup-node` `cache: npm`; other
  toolchains in the reference) before reaching for `actions/cache`, so
  the key follows the lockfile without a hand-written key.
- Never `pull_request_target` for this workflow: it runs fork code with
  the base repository's token and secrets.

### Step 7. The `security` job — on by default, advisory until opted in

Default: include it; omit it only when the user declines or an equivalent
scanner already runs on the same pull requests. It needs no secrets, and a
change that adds a known-vulnerable dependency or a committed key is
exactly what an agent-written diff can carry past an agent review. It
stays **advisory** until the team opts in: new advisories land against an
unchanged lockfile, so a gate that turns red on untouched code from day
one teaches everyone to ignore red. YAML: `references/ci-skeleton.md`
(GitHub Actions), `references/providers-and-stacks.md` (GitLab CI, audit
command per toolchain).

- **Shape.** One `security` job beside the toolchain jobs, so its result
  never hides theirs: a secret scan, a code-pattern scan (semgrep — SQL
  built from strings, user text rendered as HTML, the packs `security-audit`
  runs, so a pattern is caught on the pull request, not first at release),
  then one dependency audit step per
  part of the repository (a backend and a frontend: two steps). No dependency install, no infra, no cache. Every step after
  the first runs `if: ${{ !cancelled() }}` so one run reports all of them.
- **Threshold.** Dependency audit fails on a high or critical hole in a
  production dependency and prints the rest — development tools included
  — as a warning. A tool with no severity filter fails on any known advisory;
  accepted exceptions go through its ignore-by-ID option, each with the
  advisory ID and a one-line reason next to the command. The secret scan
  fails on any finding; false positives — including the fixture values in
  `docker-compose.test.yml`, test values in the clear by design — go in
  the scanner's committed allowlist by path, never a blanket disable. The
  pattern scan fails on any finding too (`--error`); a false positive is a
  `nosemgrep` comment on its line with the rule and the reason, never a
  dropped pack.
- **Scope of the secret scan.** Full history of the checkout, not the final
  tree: a key added in one commit of a PR and deleted in the next is still
  leaked. Redact findings in the log — the log is public on a public repo.
- **Command source.** If the project has an audit target (`make audit`,
  `npm run audit`), call it — Step 4. If not, this job may call the tool
  directly, because an advisory check defines no "passing"; before it
  becomes required, that command moves into a local target and the step
  calls the target.
- **Version-sensitive flags.** Severity flags and scanner subcommands
  change between releases. Check each against the pinned version's
  `--help` or current docs (context7) before writing it; the flags in the
  references are examples, not facts. The scanner image is pinned by
  digest, a tool installed by pip/npm at an exact version, like any action
  in Step 6. Do not use a wrapper action that asks for a license key or
  any other secret.
- **Posture unchanged.** Top-level `permissions: contents: read`; no
  `security-events: write` or SARIF upload unless the user asks, and then
  on this job only; no `pull_request_target`; no schedule here (Step 5).
- **Advisory, and how it becomes required.** GitHub Actions / CircleCI:
  the job fails honestly on its threshold and is simply not in the
  required checks — no `continue-on-error`, which turns a finding into a
  green check nobody opens. Making it required = adding `security` to
  branch protection. GitLab CI: `allow_failure: true` on its jobs, since
  "pipelines must succeed" would otherwise block the MR; removing it is
  the opt-in.

### Step 8. Try it before anyone depends on it

A workflow file is first executed on the server, after a push that is the user's, so a typo or a command that does not
work from a clean start would wait until then. Two checks here:

1. **The file.** GitHub Actions: `actionlint` over the repository — the installed tool, else its image; the command, what
   to use for GitLab and CircleCI, and what each of them sends out are in `references/providers-and-stacks.md` → Checking the
   file. Every finding is fixed. Neither the tool nor Docker here: `pipeline` → `references/missing-tool.md`.
2. **The commands.** Run what the jobs run, in the jobs' order, from a clean copy of `HEAD` plus this change
   (`git worktree add --detach ../<repo>-ci-trial HEAD`, the workflow and the edited command files copied in): install, the infra of Step 2, the
   migration, lint, typecheck, the tests with coverage. The clean copy matters: in the working folder a file nobody
   committed makes everything green. The main test stand is usually up: start the infra under another compose
   project (`-p <name>-e2e-9`, `<name>` being the test stand's: by that form the clean-up knows a copy) with the compose file's port variables set to free ports, so that neither its data nor its ports
   are touched. A red command is a defect of
   the project or of the workflow — find which, fix it in the main folder, copy the fix in (commit nothing in the trial: it is on no branch), run it again; a threshold is not lowered for it — coverage
   that is red on the skeleton means lines nobody tests. Then remove what you started, and only
   that, in this order: `docker compose -p <name>-e2e-9 down -v --remove-orphans`; `git -C ../<repo>-ci-trial -c core.quotepath=false status --short -uall`
   and a `diff` of each source file it lists with the main folder's: that one is the newer, never copy over it, only carry over by hand an edit
   it lacks (coverage and reports are not copied); `git worktree remove --force ../<repo>-ci-trial`. A trial that broke off left both at these names: the same three before a new one.

Not tried here: the actions themselves, the runner's image, the cache, and the `e2e` job — it starts the application and
browsers of its own. Say that in the close: the first real run is the
one after the push. **The `e2e` job on a skeleton** has no test to run yet, and Playwright ends with an error when it finds
none, so the first pull request is red in that job until the first browser test is in. Do not hide it with
`--pass-with-no-tests`: the flag would stay and keep the job green if the tests vanished. Tell the user instead (Step 10). With no Docker on this machine, run the commands that need none and name the rest.

### Step 9. Commit the workflow

Commit it on the iteration branch before anything is said about it: the
iteration's tag and every push of the branch carry only what is
committed, and a workflow left in the tree never runs. One commit,
`ci: проверки на каждый push и PR`, staged by name — the workflow file and
the audit target when this stage added it to the Makefile or `package.json`
(Step 7), and `progress-ci.md` with Step 10's row closed too — never `git add .`. An architecture fix has its own commit first
(Guardrails).

The message ends with the trailer `Stage-Closed: ci <version>`: `git commit -m "ci: …" -m "Stage-Closed: ci 1.2.0"`. It is what
says the stage is finished, because a workflow file can be half made or belong to something else (publishing a site). So no
commit carries it before Step 8 is done. A repeated trial run that changed no file closes with an empty commit:
`git commit --allow-empty -m "ci: проверки повторены" -m "Stage-Closed: ci <version>"`,
in a repository of several projects with one more `-m "Проект: <its folder>"`: nothing else tells whose the commit is.

### Step 10. Say what was tried and what the user still has to do

An unenforced CI only reports, and a PR can merge past a red run, so the
user has to hear what is still missing. Say first what ran here and with what result (Step 8) and what only the
first run on the server will show; then, in this order:

1. The check job names this workflow produces, and whether browser e2e is
   one of them (Step 4). With an `e2e` job and no browser test in the project: «Задание `e2e` здесь не запускал. Пока в проекте
   нет ни одного теста в браузере, в запросе на слияние оно будет красным — это не поломка. Обязательным отметьте
   его после первого такого теста».
2. To mark them required in the repo's branch-protection settings.
3. That this skill did not enable branch protection and cannot — it is a
   repository setting outside the workflow file.
4. That until they do, a red run blocks no merge.
5. Any other provider setting the workflow depends on (token scope,
   auto-cancel, fork-secret policy — `references/providers-and-stacks.md`).
6. If the `security` job is in: that it is advisory and not in the list
   from item 1, how to make it required (Step 7), and — when it calls a
   tool directly — that the command moves into a local target first.

Example:

> CI добавлен: `.github/workflows/ci.yml`, проверки `backend` и
> `frontend`. Все их команды я прогнал здесь на чистой копии — зелёные; первый запуск на GitHub будет после отправки
> ветки. Отметьте обе как required в Settings → Branches → branch
> protection для `main`. Сам навык branch protection не включал и включить
> не может; пока вы этого не сделаете, красный прогон не блокирует merge.
> Job `security` (аудит зависимостей и поиск секретов) пока
> рекомендательный: падает на high/critical, но в required не входит.
> Чтобы сделать его обязательным, сначала вынесите команду аудита в
> `make audit`, затем добавьте `security` в required.

### Step 11. What comes next

`pipeline` → Asking before a transition. After the stands the next thing is the meeting point of the branches (`pipeline` →
Two branches): the documents check, or what the design branch still has to do.

The iteration's summary has a row «CI» (`pipeline` → `references/summary.md`): the jobs, and whether a run on the server
was seen.

## Guardrails

- **A value that departs from the architecture.** A port, a variable, a
  service name, an image or a command that turns out different from what
  `architecture.md` says (the port is taken, the user picks another name)
  is settled first — by the user, or here when the choice is this stage's
  own — and then the architecture is fixed and committed at once, with no
  version change (`pipeline` → `references/decision-changes.md`). A config
  that silently departs from the document sends the next plan building
  against the old one.
- **Drifted fixtures.** On the fallback path, a Postgres version or an
  object-store bucket name in the workflow that no longer matches `docker-compose.test.yml` because one was
  updated and the other forgotten. Grep both files for the values this
  workflow hardcodes when touching either.
- **Real secrets in the workflow.** Only test's fixture values, the same
  ones already visible in `docker-compose.test.yml`, belong here. Anything
  that would matter if leaked has no business in a CI job that runs on every
  fork's pull request.

## Before you finish

- `.github/workflows/ci.yml` (or the provider's path) with `name`, `on`,
  `jobs` — Output.
- One job per toolchain — Step 1.
- Fixture values match `docker-compose.test.yml` exactly, or the checks need no service and there is no infra step — Inputs, Step 2.
- Migration once, before tests, or confirmed redundant — Step 3.
- Every check step calls an existing local command — Step 4.
- `push` (the default branch and `iteration/**`) + `pull_request`, no schedule — Step 5.
- Every Step 6 hardening item is present; no `<sha>` or `<digest>` placeholder is left; on an increment, only the lines its difference asks for changed.
- `security` job present (or declined), advisory, thresholds and flags checked against the pinned tool versions, no secrets — Step 7.
- The file checker is clean and every job's commands ran green from a clean copy, or the report names what did not run and why; nothing started for it is left — Step 8.
- The workflow is committed on the iteration branch with the trailer `Stage-Closed: ci <version>`, no row of `progress-ci.md` is open — Step 9.
- The user was told the check names, to mark them required, that the skill did not enable branch protection, and that CI blocks nothing until they do — Step 10.
- The next stage was offered — Step 11.

## References

- `references/ci-skeleton.md` — the complete minimal `ci.yml` to start
  from (compose variant and service-containers variant), plus the
  `security` job.
- `references/service-containers.md` — the native-service-container pattern
  per infra dependency, and the manual-container fallback for images the
  provider's service config cannot start correctly.
- `references/providers-and-stacks.md` — what carries each skeleton part on
  GitLab CI / CircleCI, and the setup step and cache per toolchain. Read
  when the provider is not GitHub Actions or a toolchain is not Python / Node.
- `deploy-topology` (skill) — the test topology and fixture values this
  workflow must mirror exactly.
- `pipeline` (skill) — the next stage, and the close when this one is the last (Step 11).
