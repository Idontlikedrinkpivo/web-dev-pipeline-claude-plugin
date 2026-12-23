---
name: security-audit
description: >-
  Audits the whole app's security before release: scanners, then each API operation traced route to data. Use for
  «проверь безопасность», «аудит безопасности», «нет ли уязвимостей». A PR or diff: /security-review.
---

# Security Audit

The per-run reviews read what one plan changed. Nothing there asks whether
the application **as a whole** can be broken: an operation written three
iterations ago that never checks the owner, a secret committed and removed
since, a dependency that got a CVE last week. This stage asks that, once per
iteration, before the release leaves the machine.

It is an audit of the **attack surface**, not a line-by-line read. Scanners
cover every file and the whole history cheaply; the model's work goes where
web applications are actually broken — routes, access checks, other users'
data, input and output at the boundary, secrets and configuration. Reading
every file looking for "something suspicious" costs much and finds noise.

Write the report and every user-facing message in Russian. Do not translate
ids (`FR-`, `NFR-`, `BR-`, `UC-`, `operationId`, `UX-`), file paths or tool
names.

## Not this skill's job

| Not here | Owner |
|---|---|
| Reviewing one plan's diff | `code-review-unit`, `code-review-full` |
| Fixing what the audit finds | a fix plan: `plan` → `work` |
| Deciding which security requirements exist | the SRS security checklist, the architecture's security decisions, `doc-review`'s security lens |
| Scanning the built Docker images | the build itself: `scripts/build-images.sh` scans the candidate and, again, the kit (`deploy-topology`) |
| Attacking a running server, load, fuzzing, infrastructure | outside this pipeline |
| Code quality, dead code, debt | `code-review-full` per run; across the whole code: `upgrade-code` → Code audit |

## Inputs

| Input | Required | Use |
|---|---|---|
| The code at `HEAD`, and git history | **yes** | scanners, then the trace |
| OpenAPI (`documentation/api/`) | **yes** when there is HTTP | the operations to trace, security schemes, response fields |
| SRS (`srs.md` and areas) | **yes** | actors and roles, who may do what (UC actors, BR rows), the security NFR rows |
| Architecture foundation | **yes** | the security decisions table, areas, configuration variables, where auth is wired |
| Project map | when present | where each area's code lives |
| DB schema | when present | owner columns, sensitive columns |
| The previous `security-audit.md` of this iteration | on a re-audit | which findings were fixed or accepted |

No OpenAPI (a worker, a CLI): trace the entry points the architecture names
instead — queue consumers, scheduled jobs, CLI commands — with the same
lenses.

**The UI acceptance run goes on beside the audit** in an iteration of the new order: `pipeline` → `references/two-checks.md` says
what the two share. Steps 1–3 only read files, so start them at once; the stand is the acceptance's until it ends (Step 4).
The build under audit is the candidate, the images the customer will get: its scan is already done, and the report names it
(`two-checks.md` → One build for both; the line «Сборка: …» and the section «Образы»: `references/report.md`). Not fresh by `python3 scripts/candidate.py
fresh` → the acceptance builds it; with no acceptance in this iteration run `make build-candidate` yourself, or write
«Сборка: кандидата нет — <причина>».

## Progress and report

The report is `documentation/plans/<version>/security-audit.md`, in git
with the iteration's other files (`pipeline` → `references/service-version.md` → The iteration's files in git): before the
close's push, when the repository is public (`gh repo view --json visibility`, or the user says so), ask once
whether to keep the report out of git — it names live weaknesses — and on yes add its `.gitignore` line. It is
the progress file too (`pipeline` →
`references/progress-files.md`): create it before the first scanner with
every row `⏳ ждёт` — one per scanner, one per area, the verification pass —
then post its progress line, and again after each row: run
`python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/progress_link.py" documentation/plans/<version>/security-audit.md`
(`--desktop` when this session has the built-in browser) and paste the line it
prints, never a link written by hand; the context never stops the audit — the host compacts it (`pipeline` →
`references/context.md` → Compaction). Change the file with Edit only — never
from the shell, also after a compaction: the page redraws on Edit and Write
alone (`pipeline` → `references/progress-keeping.md`). Keeping the run moving applies
(`pipeline` → `references/unattended.md`): every turn ends with the next scanner or auditor running. Its shape:
`references/report.md`.

The audit is a long run, so it keeps the resume note too (`pipeline` →
`references/pause-and-resume.md`): read
`documentation/plans/<version>/resume-audit.md` first when one is there — a name of its own, since the acceptance run
keeps `resume.md` at the same time — and, before anything is started, remove what a broken-off audit left:
`python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/leftovers.py" . --stage=audit --remove` (`pipeline` →
`references/handover-check.md` → The stage's leftovers). Refresh the note
after each row — a scanner, an area, the verify pass — with the auditors still
out and the findings not yet verified, and with what the audit started in «Запущено»; when the verdict line is
written, the same call again, then delete the note. A note left behind sends the next session after an audit that is
over.

## Steps

### 1. Scanners

The scanners read the files and the history: they need no running
application. When the project has a verify skill (`.claude/skills/verify/`),
read its Traps first — a proxy or a cache already met there applies to the
scanners too — and add any network trap the scanners meet. Without one, do
not write it here: the stands are `deploy-topology`'s, and the user refused
them or the iteration goes by the old order. Run each scanner from
`references/scanners.md` over the repository root,
through its Docker image (nothing installed on the machine); without
Docker, the local tool, then say which way it ran. Save each raw output
under `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/security/`, never paste it.

| Scanner | Finds |
|---|---|
| dependencies — `osv-scanner` (or `npm audit` / `pip-audit`) | known vulnerabilities in the locked versions |
| secrets — `gitleaks` | keys, tokens, passwords in files **and in history** |
| patterns — `semgrep`, OWASP and stack rule packs | injection, unsafe deserialization, disabled TLS checks, weak crypto, `eval` |

A scanner that cannot run is a row `⏭ пропущено: не запускался — <причина>` and a line
in the verdict, never a silent skip. Check each tool's flags against the
pulled version (`--help`) before relying on them.

### 2. The access matrix

Build it from the documents before reading code: one row per operation —
`operationId`, method and path, the security scheme, who may call it (the
SRS actors and rules: «только автор брони», «только администратор»), and
whose data it touches (an owner column, a path id). This is the yardstick
the trace measures against; an operation the documents leave unclear is a
finding itself (`documents`), not a guess.

### 3. Trace by area

Read `executor-catalog` and resolve `security-auditor`. Dispatch one per
area (the architecture's areas, or OpenAPI tags), in parallel, in the
background, with the packet in `references/auditor-prompt.md` (its `DETAILS
FILE` lies in Step 2's `security/` folder; make it first if no scanner ran): the area's
matrix rows, the code paths from the project map, the SRS security rows
and rules on rights, the architecture's security decisions. One more
dispatch takes the application-wide lenses — authentication wiring,
sessions and cookies, CORS, CSRF, headers, configuration defaults, rate
limits, logging, password storage and the account rules, the frontend
(raw HTML from user text, secrets in the bundle, where the session token
lives) — and the scanner findings to triage.

Each auditor follows every operation from the route to the data and back,
and returns findings with `file:line`, the concrete request that exploits
it, the rule it breaks, and a fix in words. Every auditor numbers its own
findings from F1, so when the reports are in, renumber them into one
sequence — F1, F2… in area order, the app-wide ones last — and use only that
number from then on: in the verify packet, the report and the questions to
the user.

### 4. Verify

Confirm each P0 and P1 quotes a line that exists. **The proof is what the
finding is made of, not a running stand.** A scanner finding is proven by
its output and the code line it points at. A trace finding carries its
exploit request. Such requests change data the browser tests rely on, so first ask whose the stand is now:
`python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/after_work.py" . stand --wait`, in the background. Meanwhile dispatch
the verify pass below, which only reads; with nothing else left tell the user what you wait for
(`pipeline` → `references/transition-texts.md` → Checks). Exit 0 — the stand is free; 2 — the acceptance is silent or
stopped: look, and ask «Тесты в браузере стоят уже <N> минут… Ждать их?» (`two-checks.md` → Side by side).

**Whose stand it is — before the first request.** An answer on the port is no proof: an audit sent its requests to another
project's application on the same port and wrote the answers down as evidence. Two things must hold: the second line of
`after_work.py . stand` names this project's stand with its address, and the verify skill's doctor says READY (the code there is
the code here). Then send the request to that address yourself — `curl` for an API
operation, the browser only for a step that exists only on a screen — and
write the answer under the finding, with the address. Not this project's, not READY, no stand up, or none yet — send nothing: the
finding stands on the traced code and the verify pass, and the report says
so: «запросом не проверено: стенда нет». The audit never builds or starts a
stand — except Step 4b, when the user chose to run it. Then dispatch
`security-auditor` once in `MODE verify` with only those findings: it tries
to **disprove** each — a middleware that already checks, a query already
scoped to the owner, a path unreachable from outside — and keeps what it
cannot disprove. A disproved finding goes to «Отклонено» with the reason.
P2 and P3 are not verified: they block nothing.

**Against a settled decision.** Before the verdict, check every finding —
P0 to P3 — against the SRS (NFR, BR), architecture §1 «Решения по
безопасности» and «Принятые риски», and the project's decisions log. A finding
that a document already decided on purpose («предела по адресу нет») is
marked `⚖ против решения <id>` and is never fixed, planned or sent to the
report as a fix: it goes to the user as a question with that decision
quoted (`pipeline` → `references/decision-changes.md` → A finding against a
settled decision).

### 4b. Live check — Shannon (optional)

Before the verdict, one question: run Shannon — a separate program that attacks the running application on the
local test stand and reports only what it proved — or skip it. It costs the user's own model budget and an hour or
more, so it is never run unasked. `scripts/shannon_check.py` says whether it is set up; the question offers A skip,
B a full run, C analysis only (cheaper, proves nothing), D help to set it up first. On B or C: the stand up, a
config with a test account, the login validated, the run in the background, then `scripts/shannon_report.py` over
its SARIF — each exploited finding checked by a request to the stand before it becomes an F-row or marks an
existing one «подтверждено вживую». It starts only after the acceptance run has ended (`after_work.py . stand`, as in
Step 4): an attack spoils the data under the browser tests. Only against the local stand, never a server, staging or prod. The whole step —
the question's text, the setup help, the config, the merge: `references/live-pentest.md`.

### 5. Verdict and next step

The verdict line names the commit the audit read, «Verdict: FIX · коммит 6e96d58»: later fixes are told by it.

- `PASS` — no P0 or P1 open. When the acceptance has ended too, with nothing left to fix, offer the kit, `deploy-topology` `MODE kit` (`pipeline` → Asking
  before a transition).
- `FIX` — P0 or P1 open. Show them one per message, per `grill-me` → "How
  a question is shown" — a `⚖ против решения` finding first, with its
  decision quoted — each with the options «A. Исправить»,
  «B. Принять риск» — the user's reason goes into the report, and an
  accepted finding no longer blocks; the risk also goes into architecture
  §1 «Принятые риски» with that reason and the date, through `pipeline` →
  `references/decision-changes.md`, because this report is removed when
  the iteration closes and the next audit reads accepted risks there — and
  «C. Отложить» (stays open). Write the answers right under the verdict:
  «Исправить: F2, F5», or «Исправить: нет — <причина>». A live secret in the code: tell the user to revoke it at once, whatever waits. The findings marked A go into one fix
  plan with the acceptance's rows, when both checks have ended (`pipeline` → `references/two-checks.md` → One fix plan),
  one unit per fix or per shared cause, then `work` — under a parent session by telling the
  parent «ИСПРАВИТЬ · аудит безопасности · отчёт: <path> · строки: <F ids> ·
  жду» and waiting for «ИСПРАВЛЕНИЯ ВНЕСЕНЫ» (`pipeline` →
  `references/parent-session.md` → The nested session): the open plan
  and run sessions make the fixes. After that run, re-audit only what it
  touched: the fixed findings, the scanners, and the operations, queries, settings and dependencies changed in the diff
  since the verdict's commit — after a `PASS` too, since the acceptance's fixes came in after the audit had read the code
  (`pipeline` → `references/convergence.md`). Write what that was into the report's line «Перепроверено после исправлений: …»
  (`references/report.md`): a bare new commit in the verdict would not show whether anyone looked. The recommendation comes from the evidence:
  «Принять риск» when the finding goes against a settled decision and shows
  no way to break the application that the decision missed.

An open P0 blocks the release: `deploy-topology` does not build the image
archive while this report holds one, and the version does not close, unless the user says to build anyway
(that answer goes into the report's «Принятый риск»: «собирать всё равно — <причина>», with the date). «Отложить» alone leaves it blocking.

## Severity

P0 to P3 with examples: `references/auditor-prompt.md` → Severity — one copy, so the
auditors and this session grade on the same scale.

A finding the documents cause — two readings of who may do what, a missing
rule — is owned by the document: it goes to the SRS or the architecture
through `pipeline` → `references/decision-changes.md` once the user
decides.

## Before you finish

- Every scanner ran or has its `⏭ пропущено: не запускался` row — Step 1.
- Every operation of the contract is a matrix row, and every row was traced
  by an auditor — Steps 2–3.
- Every P0 and P1 survived the verify pass or sits in «Отклонено» with a
  reason, and says whether a request to the stand confirmed it — Step 4.
- The live check was asked, and its row says run (with its counts) or
  `⏭ пропущено` with why; every Shannon finding entered was re-checked by a
  request — Step 4b.
- The finding numbers are one sequence across the auditors — Step 3.
- `resume-audit.md` is gone once the verdict line is written — Progress and report.
- The report's first line is the verdict with its commit, the second «Исправить: …» once the user chose, then «Сборка: …»; every open
  P0/P1 has the user's choice — Step 5.
- Every accepted risk is written into architecture §1 «Принятые риски» with
  its reason and date — Step 5.
- The report is committed by its path and the branch sent: `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/push_branch.py"
  . --own documentation/plans/<version>/security-audit.md`; without `--own` when the user keeps the report out of git.

## References

- `references/scanners.md` — the scanner commands, Docker images, output
  locations, and how to read each output.
- `references/auditor-prompt.md` — the `security-auditor` packet, its
  lenses, and the report it returns; `MODE verify`.
- `references/report.md` — the shape of `security-audit.md`.
- `references/live-pentest.md` — Step 4b: the question, setting Shannon up, the run, the merge;
  `scripts/shannon_check.py` (ready or not), `scripts/shannon_report.py` (its SARIF as a table).
- `executor-catalog` (skill) — `security-auditor`.
- `pipeline` (skill) — where this stage sits; read it when the audit closes.
