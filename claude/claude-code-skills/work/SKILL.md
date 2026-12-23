---
name: work
description: >-
  Executes a finished plan, unit by unit, each reviewed and committed; also a code change or tests asked in chat. Use
  for «выполни план», «поправь…», «hotfix», «сверстай экран S-3», «напиши тесты к модулю». After a break: pipeline; a defects
  report: plan.
---

# Execute an Implementation Plan

The plan already decided the work, the order, and who does it. This skill's
job is to honor that routing and keep the tree green — not to re-plan, and not
to implement the work itself.

**The orchestrator writes no production code.** Every unit goes to the
executor the plan named, and a review fix goes back to that executor or to
`mechanical-worker` — even a one-liner. The grade picks the packet and the
review roster. An orchestrator that types the fix itself skips that loop.

**Tests come from the documentation, before the code.** The design already
fixed the signatures, the states, the error mapping, and the acceptance
criteria, so a test here is not exploration — it is the transcription of a
settled contract. Every behavior-bearing unit turns its `Тестовые сценарии` into
tests, observes them fail for the right reason, and only then gets an
implementation.

TDD is the **order inside a unit**, never a second unit and never a second
commit. A unit is still one green commit: the failing test and the code that
answers it land together. Splitting them into a `test:` commit and a `feat:`
commit doubles the dispatch and breaks the one invariant the plan is built on.
Tests are not nested either: choosing what to assert from an invariant row is
judgment, and it belongs to the unit's own implementer — `mechanical-worker`
may only replicate an assertion that implementer already wrote.

Every line the user sees, between tool calls too, is in their language (`pipeline` → Names).

## Not this skill's job

| Not here | Owner |
|---|---|
| Slicing units, grading, assigning executors | `plan` |
| Fixing the rows of a defects report — a UI test run, a security audit, a code audit («исправь дефекты по отчёту») | `plan` `MODE fix` first; its fix units then run here |
| Deciding entity behavior, ports, contracts, screens | the design documents |
| Branches beyond the iteration's, the merge into `main`, CI | the user's shipping flow |
| Docker/compose topology for test and dev, the release kit | `deploy-topology`: the stands before the plan, the kit after the audit |

**`work` runs on its own from the first dispatch to the run report**:
reviews, fixes and re-reviews go round by round without asking. It stops and
asks the user only when a unit cannot pass — a decision the documents do not
make (`BLOCKED` on a missing design decision, a `STOP` from a review) or fix
rounds that stop making progress (`pipeline` → `references/convergence.md`). That is a
**stop and report**, not an improvisation: the unit's row `⛔ остановлено:
<причина>`, and in the chat what blocks it, what was tried, and what the user
can decide — that question ends the turn. Every other turn ends with the
next dispatch running, called before the chat line; never «продолжать?»
(`pipeline` → `references/unattended.md` → Keeping the run moving).

**A decision that changes during the run goes into its documents at
once**, committed before the next dispatch, without the user asking —
`references/fixes-and-decisions.md` → A decision changed during the run.

## Inputs

| Input | Required | Notes |
|---|---|---|
| Plan path | **yes** | or `plan.md` of the open version folder (`documentation/plans/<version>/` without `summary.md`) when the user gives none — say which file you picked |
| `executor-catalog` skill | **yes** | read before the first dispatch; it is the only source of name → agent routing (each agent's file holds its model) |
| The design documents the plan cites | on demand | read the cited section when building a worker packet, not up front |
| Context7 MCP (`resolve-library-id`, `query-docs`) | no | live library docs for the packet's `CURRENT LIB DOCS` (Step 2b). Missing MCP is a skip, not a stop |
| Stack skills | yes | chosen per unit from §1 «Стек» and the unit's files — `typescript`, `react`, `python`, the library skills — plus any the user attached, forwarded as `STACK SKILLS`, each `SKILL.md` with the sections this unit reads (`references/stack-skills.md` → Sections by subject) |
| `frontend` and `web-design-guidelines` skills | for frontend units | every `impl-ui` unit, and any unit whose `Файлы` are browser UI code, gets them in `STACK SKILLS` without being attached: the `frontend` `SKILL.md` plus the one `references/<profile>.md` that matches architecture §1 «Стек» (or the line `no profile — <stack>`), and the `web-design-guidelines` `SKILL.md`, each by its absolute path. Backend units never get them |

### Readiness gate

Before any dispatch, the `lint` and `review` lines of `plan_state.py` (Step 1) must be clean — the mechanics are
checked by code, not by eye. `lint` runs `plan/scripts/plan_lint.py`: every unit carries `Сложность`,
`Исполнитель`, `Файлы`, `Образец`, `Зависит от`, `Тестовые сценарии` and `Проверка`, and every `Исполнитель` and
`Вложенный` is on `executor-catalog/references/assignable-implementers.md`. A `lint` error is not fixed here: name
the units and hand back to `plan`. Do **not** infer a grade or pick a model, and never override a named
`Исполнитель` because the work "looks easy" — routing decided at execution time turns the plan's economics into
the session model's, and you have less context than the plan had, not more.

`review` must read `PASS · checked … = plan.md`: `plan-review` passed the plan as it is now, and units appended
since (fix units, a forgotten unit) would reach workers unchecked. Any other line — no file, another verdict,
`STALE`, no `checked:` — means the gate did not pass: run `plan-review` and its revise rounds now, the way `plan`
runs them (`plan` → Orchestrator step 7), without asking; a dependency cycle or a dangling citation costs far
more once workers run against it. Only a `STOP` there — the documents have a gap — or revise rounds that stop
making progress end the run before its first unit, with the reason in the chat and the run report.

## Workflow

### Step 1. Set up once

Read the plan's §1 digest, §2 unit map, §4 waves, and §5 критерии готовности.
Read individual `### U<n>.` blocks lazily — one when you dispatch it, not all
at the start.

**Where the run stands comes from git, never from memory.** At the start,
after any context compaction, and whenever you are unsure, run:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/plan_state.py" documentation/plans/<version>/plan.md
```

A unit is done when its `Plan-Unit: <version>/U<n>` trailer is anywhere on the
iteration branch (`git log main..iteration/<version>`), so a second run in the
same iteration — units appended to the plan, a fix plan — sees the first run's
units as done. The run's scope is the `todo` line unless the user narrows it;
`ready` is what may be dispatched; `count` gives both numbers of the progress
line. A unit with a trailer is never dispatched again: re-dispatching finished
units after losing your place is the single most expensive way a run fails.
A follow-up that is not in the plan changes neither number.

A starting message («ИСПРАВЛЕНИЯ · … · hotfix: TC-3 · начинай») or a `resume.md` that names hotfix rows: do those first, before
the readiness gate and the first dispatch — `references/chat-change.md` → Rows of an acceptance report, step 4. They are no
units, so `todo` does not show them.

- **The `where` line.** A linked worktree whose branch has no plan committed
  yet: stop and tell the user to open the session in the main folder the
  line names. One on an older iteration's branch, with its plans folder, is that iteration being
  finished (`references/run-hygiene.md`). On another branch, switch to
  `iteration/<version>` (`pipeline` → Service version); never run on `main`.
- **Hygiene and the run base.** Read `references/run-hygiene.md` now — the test
  database, commits, the orchestrator's own commits, executors in the shared
  tree. `BASE` is the HEAD the last whole review covered (this run's start on a
  first run); record it in the run report before the first dispatch. It bounds
  Step 7's diff and nothing else.
- **Questions addressed to this stage** — `python3 "${CLAUDE_SKILL_DIR}/../doc-versioning/scripts/open_questions.py"
  "$PWD" --for "разработка"`: before the first dispatch the session asks the group «спросить
  пользователя», then settles the rest from the documents or asks them, an answer landing as a changed decision
  (`pipeline` → `references/decision-changes.md` → Questions addressed to a stage, that section only).

**The run's state besides the commits** — the run report (`plans/<version>/run-report.md`) with its «В работе»
line, the resume note, the task list, and the progress file with its line — is `references/run-state.md`: read
it now and after every compaction. In short: write each dispatch into «В работе» before its `Agent` call and
append to the run report after every commit; refresh `resume.md` at each step of a unit and at every stop; one task per
unit; the progress line comes from `progress_link.py` — before the first dispatch, after every commit and stop,
and last — never by hand.

### Step 2. Resolve the routing table

Read `executor-catalog` and build a small in-run table: for each distinct
`Исполнитель` and `Вложенный` name in the plan, `Name | subagent_type` — the
`subagent_type` is `dev-pipeline:<name>`, since every row is its own agent; you
may append the model and effort read from that agent's file. Resolve once,
reuse for the run. Print that table in this turn before the first `Agent`
call. `родительская сессия` is no agent: such a unit is never dispatched
(`references/parallel-waves.md` → A unit of the parent session). Every dispatch in this run — workers, reviewers, follow-ups — goes out
under the catalog's Dispatch contract: no `model` (only a model the user names
for one call, on their own), no permission-mode override, no question about
models. Read that section with the rows.

An agent the `Agent` call does not know is not installed: stop and tell the
user to install or update the `dev-pipeline` plugin and restart the session,
per the Dispatch contract. An alias the harness rejects inside an agent file
is handled by the catalog's Slug hygiene: stop on that tier and report it with
the tier name and the file. Neither is fixed by adding agents or executor
setup to the project.

### Step 2b. Refresh current library docs once

The worker has no chat history and may have no MCP, so you fetch library docs
once, here, and paste slices into each packet — never tell a worker to look
them up itself. When any unit calls a public library API, read
`references/context7.md` now and follow it; a missing MCP is a skip, not a
stop.

### Step 3. Pick the next unit or wave

A unit is ready when every id in `Зависит от` is done — the `ready` line of
`plan_state.py`. Among ready units:

- **Serial** by default — one unit, one dispatch, one commit.
- **Parallel** only when the plan marks the peers `Параллельно: yes` and the four conditions of
  `references/parallel-waves.md` hold — read it when such a unit is ready; under any doubt, serial. A stream of
  the plan's §4 gets its own postgres container and stand; UI units go parallel only after the foundation unit.

**The Low batch at a wave boundary.** When the last unit of a §4 wave is
committed — and before Step 7 in any case — run `code-review-unit`'s Low
batch over the units `plan_state.py` names on its `low-unreviewed` line (no line — nothing is due),
before the next wave's first dispatch, and write the batch into the run report's
«Low-партии» right after its verdicts land, as `U3, U4 → <the review's details file, or its verdict when it wrote none>`: the script
compares the committed Low units with that line, so none is skipped or reviewed
twice after a compaction. A Low unit that had a review of its own (a concern, a
scope breach, an escalation) goes into the line too. The others get no review
but this one, so a run that skips this step commits them unreviewed. Its verdicts land as fix commits on top
(`references/fixes-and-decisions.md` → A fix after a commit).

Do not re-scope the run into sessions ("phase 1 of 3 for today"). Context
pressure is handled by the host's compaction, held by the plugin's hook until the
unit in flight is committed, and resuming from git and `resume.md` (Step 1,
`references/run-hygiene.md` → Context) — not by splitting the run or pausing.

### Step 4. Dispatch

Build the packet from `executor-catalog/references/worker-prompt.md`. Fill
every slot: paste the cited design excerpts rather than telling the worker to
go read the architecture, list the exact files, carry the unit's `Подход`,
`Тестовые сценарии` and `Проверка` verbatim — «Меняет символы» and «Не
затрагивается» too, into `SYMBOLS CHANGED` and `NOT TOUCHED` — list in `STACK SKILLS` the absolute
paths chosen by `references/stack-skills.md`, each with `— sections: …` from
its Sections by subject table (a unit whose cause is not known also gets `references/diagnose.md`; the `frontend` skill, its one
profile and `web-design-guidelines` for a frontend unit too — see Inputs),
paste `CURRENT LIB DOCS` from Step 2b, fill `FROM DEPENDENCIES` from the run
report's `Decisions` of every `Зависит от` unit, and include the `DELEGATION`
block only when the unit has a `Вложенный` row — nesting hands typing to
`mechanical-worker` under the decision-maker, never extra horsepower; more
reasoning is a recorded escalation (Step 6). `PATTERN TO MIRROR` is the unit's
`Образец` field verbatim; do not pick a pattern yourself — a pattern chosen at
execution time is a design decision nobody reviewed. One a review found wrong is
noted in `PREVIOUS ATTEMPT` (`references/fix-rounds.md`), not replaced.

Dispatch with the Step 2 row, after the unit is written into the run report's
«В работе» line (Step 1) and its progress row reads `🔄 в работе`.

Grade-specific expectations to state in the packet:

| Grade | What the worker is told |
|---|---|
| **0** | apply the shape exactly, touch nothing else, no design latitude |
| **Low** | mirror the named pattern; if the pattern does not fit, report rather than invent |
| **Mid** | the remaining local decisions are yours; list each one under `DECISIONS` in the report |
| **High** | design the missing part inside the cited boundaries, and prove the edge cases the scenarios name |

### Step 4b. Name the unit's evidence strategy in the packet

Write one into the packet's `EVIDENCE STRATEGY` slot; what each owes is in
the packet itself (`worker-prompt.md`). The unit's `Тестовые сценарии` and the
state of the code it touches decide it — not the grade alone:

- `test-first` — the unit adds or changes behavior on a new surface; the
  default for any unit with real scenarios.
- `characterization-first` — it changes behavior that exists and is
  untested. Legacy code is the one honest exception to test-first: demanding
  a red first test where none exists rewards guessing at current behavior
  instead of pinning it.
- `smoke` — packaging, config, styling, wiring with no unit-level behavior.
- `none` — the plan's scenarios say `none — <reason>` (grade 0 and similar).

**Two-phase dispatch for High and risk-floor units.** For auth, authorization,
money, migrations over live rows, secrets, or any High unit, witness the red
instead of accepting it as a claim: the same implementer is dispatched
`PHASE tests-only`, you run the tests and see them fail, then
`PHASE implementation`. Read `references/two-phase-dispatch.md` before
dispatching such a unit. Every other grade gets a single `PHASE full`
dispatch.

### Step 5. Integrate — the orchestrator's own work

Per unit, in this order, and never skip to the next unit on a broken tree:

1. **Inspect the real tree.** Read the diff, and compare the changed files with the unit's `Файлы`:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/plan_state.py" documentation/plans/<version>/plan.md --files U<n>`.
   The report's file list is a hint; what the worker actually changed is the truth.
   For each `outside` line first settle whose file it is — the report, the units in «В работе», another session, the
   user; the line names a unit of the plan that lists it.
   - Somebody else's stays as it is, out of this unit's diff and commit: nothing brings back a neighbour's
     uncommitted work.
   - The executor's own is a scope breach: put it back by its path (`git restore -- <path>`, a new file deleted;
     where others changed the same file, only the executor's lines), never the whole tree.
   - The unit truly needed it: the plan mis-listed the footprint. Widening the list is a decision of its own, in the
     run report before the re-dispatch with the corrected `Файлы` (`references/run-hygiene.md` → Files the plan did not
     list); from then on add `--also <path>`, and the review sees the file inside the unit's scope.

   `untouched` paths are held against the goal: the unit may be unfinished. A deleted or loosened earlier test, or a left
   `.only` / `.skip`, is a return; let grep find them rather than the eye —
   `git diff -U0 HEAD | grep -nE '^\+.*(\.(only|skip|fixme)\(|pytest\.mark\.(skip|xfail)|\.Skip(f|Now)?\()|^-\s*((it|test)(\.each)?\(|(async +)?def test_|func Test)'`
   (a new untracked test file is in `git status`: open it).
2. **Check the diff against the unit spec.** Does it implement the cited
   design, or something adjacent? Does it re-decide something the design
   already fixed? Was a document the packet cites committed after the
   packet was written (`git log --since=<the packet file's time> -- <those
   documents>`)? Then the change goes back to the executor as `CHANGED
   DECISIONS` before the review, not left for the review to find: two
   High units were judged against text committed 24 and 60 minutes after
   their packets.
3. **Run the checks** — `lint`, `typecheck` (tests too) and the unit's tests plus the checks the plan's unit
   names in «Проверка» (the gates of `repo-scaffold/references/quality-gates.md`), each through
   `python3 "${CLAUDE_SKILL_DIR}/scripts/run_check.py" <name> -- <command>`. This run is authoritative; the worker's
   self-check is not. An e2e check runs only the unit's cases — `-g` with the TC ids or titles from its TESTS; a
   whole spec file only when the unit changed shared e2e support or a handler its other tests use; the full e2e
   suite once, at the end of a stream or the run. Never through `| tail`: run_check streams it to its log and
   the progress page counts it — 54 tests of two files ran 42 minutes for a unit with 8. Then check the proof, not just the green: every scenario
   the plan listed exists as a test in the diff and asserts what the scenario
   names (a test named after a scenario that asserts nothing reports coverage
   that does not exist), and the details file's evidence matches what the diff
   shows. **A behavior-bearing unit returning `DONE` with
   no observed red and no recorded exception is not done** — send it back for
   the evidence rather than committing on the claim. `RED OBSERVED` cannot be
   reconstructed after the fact, which is exactly why an empty one is a return
   and not a note in the report. The same for an empty `BREAK CHECK` on a Low, Mid or High
   unit, for new tests that failed in no break, and for a High unit whose details file has no «Правила» table
   (`executor-catalog/references/worker-prompt.md` → RULE LIST, BREAK CHECK). No details file, or an empty one, is another
   case: asked for once a round, then the unit goes to its review, a High one too — there the review returns it for the
   table (`references/run-hygiene.md` → A details file that is not there).
4. **Review by grade** — first set the unit's row to `🔍 ревью` (the page shows the user where the run
   is); then `code-review-unit` does the review, and your part is its inputs and its verdict:
   1. Write the diff to a file under `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/`.
      Never paste it: pasted text stays in your context for the rest of the
      run and brings on the compaction Step 1 exists to survive.
   2. Invoke `code-review-unit` with the unit spec, that diff path, the cited
      design excerpts, the paths of the unit's stack skills, the worker report, the findings already recorded
      this run, and from round 2 the unit's `U<n>-returned.md`. It sizes its own roster from the grade (0 needs no dispatch,
      Low waits for the batch of Step 3, an `impl-ui` unit gets its own pass
      at any grade) and returns findings plus one verdict.
   3. Before acting on `RETURN_TO_EXECUTOR`, confirm each blocking finding's
      quoted line exists in the diff (for a missing scenario test, in the
      unit's `Тестовые сценарии`). Drop one that does not to the run report
      instead of sending it back: a false P1 costs a re-dispatch and a round that
      closes nothing real.
   4. Honor the verdict. `COMMIT` continues to 5. Both fix verdicts go by
      `references/fix-rounds.md` — read it at the first one. `FIX_THEN_COMMIT`: `mechanical-worker`; a fix not stated
      in full makes it a `RETURN_TO_EXECUTOR`. `RETURN_TO_EXECUTOR`: with no `SIGNAL` the same executor fixes,
      continued in its own conversation; with `NOT_FIXED` or `WRONG_APPROACH` a fresh one a tier up takes the unit at once. `STOP` (a design gap) stops the run and goes to
      the user — Step 6.
      P2/P3 never hold up the commit; they land in the run report.
   5. Copy every `OPEN` cross-unit suspicion into the run report's
      **Cross-unit watch** for Step 7.
5. **Коммит** — its own call, after 5.3's output was read green; the unit's
   `Коммит` message with `Plan-Unit: <version>/U<n>` in the last paragraph
   beside `Co-Authored-By:` (`references/run-hygiene.md` → Commits), staging only that unit's files —
   never `git add .`, which drags a sibling unit's half-work into this commit —
   then set the unit's row in the progress file to `✅ готово` with its
   review verdict. Never batch several units into one commit because it was
   faster. Do not stage a contract document (SRS, OpenAPI, DB schema,
   architecture, UI spec) with a unit: a document changes only in its own
   commit for a changed decision (`references/fixes-and-decisions.md`).
6. **Update the task list, the run report** (the unit's row, the worker's
   `DECISIONS`, «В работе» cleared) **and the resume note**, post the progress
   line (Step 1), then move on — no context measure and no pause (`references/run-hygiene.md` → Context). When the run stops on
   a unit instead (a design gap, rounds that stopped making progress), set that row to
   `⛔ остановлено: <причина>`.

### Step 6. Handle a bad return

| Return | Move |
|---|---|
| `DONE_WITH_CONCERNS` | route the concern to a reviewer before committing — the grade's reviewer, or a single `review-medium` pass on that unit for grade 0 and Low; commit only after the concern is closed or explicitly accepted |
| `BLOCKED` on a missing file or contract | if the plan simply mis-listed `Файлы`, re-dispatch with the corrected list; if a design decision is missing, **stop and ask the user** — the answer is a changed decision (below) before the re-dispatch |
| `BLOCKED` / `HARDER_THAN_EXPECTED` on difficulty | escalate exactly one tier per `executor-catalog`, carrying the previous report. An `impl-ui` unit is not on that ladder: re-dispatch `impl-ui` with the report, round after round while it makes progress |
| Scope breach | the executor's own part goes back by its paths, somebody else's file is left alone (Step 5.1); re-dispatch the unit narrowed |
| A red test made green by editing its assertion | treat as `BLOCKED`, not a pass — it hides a real conflict between the scenario and the design |

**Repeat until it passes.** How many rounds a unit gets, what each round
carries and when the rounds stop is `pipeline` → `references/convergence.md`,
the one rule for every retry here — there is no separate attempt budget; who takes the next round is
`references/fix-rounds.md`. What
is particular to code: a `FIX_THEN_COMMIT` fix is
confirmed by the orchestrator's own check; at `impl-critical`, when the
premise check finds the approach itself false (or cannot tell), the next round
is two approaches from one base, picked by the tests
(`references/two-approaches.md`); the Ревью cell shows the rounds in words
with the code after them (`переделано (RETURN_TO_EXECUTOR ×2 → COMMIT)`,
`references/progress-file.md`).

**A fix after a commit** (from a Low batch or the final review) — a new commit on top, by the executor the verdict
names, with its trailer: `references/fixes-and-decisions.md` → A fix after a commit, read when one is due.

**A decision changed during the run** (a stop answered, «давай по-другому», a fact overruling a document) — into
its documents and committed before the next dispatch: `references/fixes-and-decisions.md` → A decision changed
during the run, read it then.

Escalations and grade corrections are recorded in the run report only. Never
write them back into the plan: the next run must re-derive the tier from the
unit, and a plan carrying scars stops being a decision artifact.

### Step 7. Close the run

Small requests from the chat still in `resume.md` go into the plan first (`references/chat-change.md` → While a run is in
progress). When every unit in scope is committed and `plan_state.py` prints no `low-unreviewed` line
(with nothing left to do it exits 2 on one: run that batch first), run the close checks yourself
— the plan's §5 критерии готовности
(a browser suite with its verify skill and parallel stands), health and mutants, and the dead-code report — as
`references/close.md` → The checks lists them; read it now. Save each output under
`$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/`.

Then invoke the `code-review-full` skill once over the whole run: the plan, the full diff `BASE...HEAD` (BASE from
Step 1, handed over as a file path, as in Step 5.4), the design documents
it cites, the declared security requirements (the SRS's Security NFR rows and
the architecture's security decisions table), this run's report so far
(including grade corrections and the cross-unit watch list from Step 5.4), the
критерии готовности with its saved output, the «Здоровье кода» table, and the dead-code report. It is the
only place that checks what no single unit's review could — drift between
units, aggregate coverage of invariants and ACs that needed more than one unit,
and the критерии готовности itself, with its own lenses and verdict rather than
an inline checklist here.

Honor its verdict the same way: `PASS` closes the run, `FIX_THEN_CLOSE` routes
mechanical findings to `mechanical-worker` as their own follow-up unit(s) before
closing, `RETURN_TO_UNIT` re-opens the named unit — with no `SIGNAL` through its own executor, with one
through a fresh executor a tier up (`references/fixes-and-decisions.md`),
`STOP` goes to the user with the findings attached — and the user's answer
is a changed decision, landed in the documents before the fix.

Anything but `PASS`: the fix rounds of `references/close.md` → Fixes after the final review — the progress file
lists every fix before the first one, each fix lands like a unit, and `code-review-full` re-reviews only each
round's fix commits until `PASS`, while each round makes progress.

**The build that is checked.** After `PASS`, a run of fixes too, build the candidate — `references/close.md` → The build that is
checked: the UI run and the audit look at these images, and the kit packs them.

**Close.** Write the verdict path into the «Состояние:» line's «финальное ревью»
(`RETURN_TO_UNIT → исправлено → PASS`, or plain `PASS`), write the run
report (`references/run-report.md` — read it now) with the list «Решено без вас», shown in the chat too (each settled row marked
`Решено: <где>`), stop every watcher the run started, remove what the run raised (`references/close.md` → The stage's leftovers), and only then
delete `resume.md`. Then **send the branch**, so the code and
its reports do not live on this machine alone: commit the iteration's reports by their paths («chore: отчёты итерации
<version>») and run `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/push_branch.py" . --own documentation/plans/<version>/run-report.md
documentation/plans/<version>/progress.md`. A stop of the run
sends it too (`pipeline` → `references/pause-and-resume.md` → Pausing). What its exits mean: `pipeline` → "Commit
each document as soon as it is written"; exits 2–4 sent nothing, so they are settled before the question about the next stage. The PR, the merge and the tag's push wait for the user, who looks at the
finished iteration first.

**The run ends with the question about what comes next**, below the progress line: the UI run and the security audit, one
question when both are ahead (`pipeline` → `references/two-checks.md`). A run of fixes ends without it: both checks look at what
the fixes touched. Read `pipeline` → "Asking before a transition" now and copy
the question from `pipeline/references/transition-texts.md`: its lettered options tell the user what each answer
costs and that the stage can be refused, and a question in your own words loses both. A closing line such as «merge,
push and prod are the owner's steps» is no substitute: it ended a run with the audit not offered at all. The reviews inside the run stayed automatic; this handoff is a question.

## A change asked in chat outside a run

**In the middle of a run** a small request is written into `resume.md` and becomes a unit of the open plan, all of them in one
pass when the planned units are done; nothing goes in as a hotfix and nothing is asked —
`references/chat-change.md` → While a run is in progress. One exception, run or no run: a defect people meet in a version already
released is a question every time, the open version or a patch now (there → A defect in the released version).

When no run is in progress and the user asks in the chat for a change to the
built code — «сделай поле необязательным», «убери предупреждение» — the user first chooses how it goes in: a hotfix or the
full cycle. A hotfix drops the plan and the final review, and only the user can give those up; «hotfix» in their own words is
the choice made. It is still not committed on the executor's word. The executor writes it, `code-review-unit`
reviews it, the tests it can break run on the branch, and only then is it
committed; the report line names both checks
(«Ревью: … · тесты: …»). How to size it, the question, the steps and the line:
`references/chat-change.md` — read it before the first dispatch of such a
change.

## Before you finish

- Every unit in scope has its own commit with its `Plan-Unit:` trailer, plus
  only the fix commits Step 6 allows, each with its trailer — Steps 5.5, 6.
- No unit with a trailer was dispatched again; the «В работе» line was
  checked after every compaction — Step 1.
- No production code in the diff was written by the orchestrator; every unit
  ran on the executor the plan named, or on recorded escalations — Steps 2, 5, 6.
- Every unit has an evidence strategy and the evidence it owes, taken from the
  worker's report, never reconstructed from the diff; every High and
  risk-floor unit had its red witnessed — Steps 4b, 5.3.
- Every Low unit went through a batch review — no `low-unreviewed` line — every `impl-ui` unit through
  its own — Steps 3, 5.4.
- The plan changed only through `plan` (new units, a deferred operation), never by this skill's own hand — Step 6.
- The progress line came from `progress_link.py`: before the first dispatch,
  after every commit and stop, and last — Step 1.
- Every changed decision is under «Изменённые решения» and committed in
  its documents before the next dispatch — Step 6, `references/fixes-and-decisions.md`.
- `code-review-full` ran once over the whole diff, then over each round's fix
  commits only, and every verdict is recorded; when it found problems, the
  progress file listed every fix before the first one — Step 7.
- `resume.md` is gone, the watchers are stopped, and the next stage was
  offered as a question — Step 7.

## References

Each is named where it is read: `scripts/plan_state.py` (Step 1, the readiness gate), `references/run-state.md`,
`references/progress-file.md` and `references/run-hygiene.md` (Step 1; it runs `scripts/report_alarm.py` on a
details file), `references/stack-skills.md` (Inputs, Step 4), `scripts/run_check.py` (5.3, and every suite),
`references/parallel-waves.md` (3),
`references/fix-rounds.md` (5.4), `references/fixes-and-decisions.md` (6), `references/close.md` (7),
`references/context7.md` (2b), `references/two-phase-dispatch.md` (4b), `references/two-approaches.md` (6),
`references/health.md` and `references/run-report.md` (7; `health.md` runs `scripts/mutation_config.py`),
`references/chat-change.md`; the skills
`executor-catalog`, `code-review-unit`, `code-review-full`, and `pipeline` → `references/decision-changes.md`,
`references/convergence.md`, `references/pause-and-resume.md`.
