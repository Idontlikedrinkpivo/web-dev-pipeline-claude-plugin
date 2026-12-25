# Worker packet and report

A subagent gets one unit and no conversation history. What is not in the
packet does not exist for it — so the packet is bounded on purpose, and the
report is the only channel back.

Contents:

- The packet
- The report
- Status meanings

## The packet

Fill every slot. An empty slot means the orchestrator has not read the unit.

```
You implement exactly one unit of an implementation plan.

PLAN            <repo-relative plan path> — a large file: find your unit
                (`grep -n "^### U<n>\." <path>`) and read that part with
                offset and limit, never the whole plan
UNIT            U<n> — <goal sentence>
COMPLEXITY      <grade>  (<why>)
PHASE           full | tests-only | implementation
DETAILS FILE    <WORKTREE none: absolute path, $(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/
                 U<n>-r<k>-details.md; WORKTREE yes: .pipeline-work/U<n>-r<k>-details.md in your work root — the harness
                 refuses a worktree agent any write outside it, the main `.git` included.
                 <k>: the attempt — 1, one more each time the unit goes back to an executor, the same or a new one;
                 PHASE tests-only: U<n>-r<k>-tests-details.md>
                 your full evidence goes there, not into the report; a refused write — put it into the report
WORKTREE        <yes — a parallel unit: you start in a worktree the harness
                 made; the folder you start in (`pwd`) is your work root and
                 every path below is relative to it | none — the main tree>
START COMMIT    <WORKTREE yes: the full sha the unit builds on | —>

FILES YOU MAY TOUCH
  <the unit's «Файлы», including the test file — repo-relative, never an
   absolute path of the main tree: in a worktree they resolve against your
   work root (an absolute main-tree path sent 6 edits to the wrong tree)>
Anything outside this list is out of scope. If the unit cannot be done
without touching another file, stop and report BLOCKED with that path.

SYMBOLS CHANGED <the unit's «Меняет символы» verbatim, or: —>
NOT TOUCHED
  <the unit's «Не затрагивается» verbatim — places that use a changed
   symbol and stay as they are, each with its reason — or: —>
Leave these as they are. If one has to change after all, stop and report
BLOCKED with the path: the plan said it does not.

DESIGN YOU MUST FOLLOW (do not re-decide these)
  <the cited excerpts: entity method signatures, port signatures, invariant
   rows, endpoint contract, column definitions, screen states — pasted, not
   linked, so the worker does not have to hunt. A unit for part of a screen
   (`S-<n> эл. <from>–<to>`): its element rows, the states and response
   errors they show, and the screen's «Экран» and «Загрузка и вызовы» — not
   the whole spec. Where the design states an order — which outcome is
   checked first (not found before already moved), what is read only under
   the lock, what happens after the data commit — paste that order with the
   outcomes, never the outcomes alone: of 15 first-review findings on High
   units the executor missed, most were such an order written only in a
   registry row or the architecture>

PLAN-WIDE RULES
  <the rows of the plan's §1 «Общие правила» that name this unit — as owner
   or as a unit bound by the rule — verbatim, or: none>
  The owner builds the rule; a bound unit applies it to its own operations.

PREVIOUS ATTEMPT
  <the unit failed or was sent back and you are a new executor: why it came to
   you — BLOCKED | HARDER_THAN_EXPECTED | NOT_FIXED | WRONG_APPROACH | the
   first executor could not be continued — the last report pasted, its DETAILS
   FILE, and the path of U<n>-returned.md with every finding sent back;
   when the review found the «Образец» wrong for this unit: «Образец не
   годится: <which part, why>»;
   or: none — first attempt>
  The tree holds that attempt. Read what was tried before you write anything:
  a second try of the same idea is what brought the unit here. With
  WRONG_APPROACH build it differently; what of the old code stays is yours to
  decide, the tests of the scenarios stay. A part of the «Образец» named here
  as not fitting is not mirrored in this unit: the plan chose it before
  anyone saw where it leads. The rest of it still holds.

CHANGED DECISIONS
  <each decision changed during this run that touches this unit — было →
   стало, and the document already fixed — or: none>
  The fixed document wins over the unit's text below. Where they differ,
  follow the document and say so in the report.

APPROACH
  <the unit's «Подход» field verbatim>

PATTERN TO MIRROR
  <the unit's «Образец» field verbatim: existing file(s) in this repo whose
   conventions this unit follows, or: — first of its kind>

FROM DEPENDENCIES
  <for each U-id in «Зависит от»: its committed public names/signatures and its
   DECISIONS lines from the run report — or: none — no dependencies>
  Treat these as DESIGN YOU MUST FOLLOW. If one conflicts with the pasted
  design, stop and report BLOCKED with both quoted.

SKILLS ROOT     <absolute folder holding the plugin's skills>
STACK SKILLS    before you write any code, read each SKILL.md's
                `## Essentials` in full, then the sections named after its
                path (`— sections: …`). A `references/…` file with sections
                named: its opening lines and those sections. A path with no
                sections named is read whole. A `<skill>/references/…` path
                a skill names resolves under SKILLS ROOT
  <absolute paths of the stack skills `work` picked for this unit from
   architecture §1 «Стек» and the unit's «Файлы»
   (`work/references/stack-skills.md`) — each SKILL.md with
   `— sections: <names>` (`stack-skills.md` → Sections by subject), a
   references/ file only where `stack-skills.md` names it or the skill
   sends you there for this unit, with `— sections:` where Sections by
   subject has a row for it — plus any skill the user attached; for a
   frontend unit, also the `frontend` SKILL.md, its one stack profile
   and the `web-design-guidelines` SKILL.md;
   or: none — no stack skill for <stack>; say so in the report>

CURRENT LIB DOCS
  <Context7 excerpts for the library APIs this unit calls, with library
   id and pinned version, or: none — no library API in this unit
   or: none — Context7 unavailable (<reason>)>
  These lose to DESIGN, PATTERN TO MIRROR, APPROACH / TEST SCENARIOS,
  and STACK SKILLS. They win only over your memory of the library.
  Do not fetch docs yourself.

TEST SCENARIOS
  <the unit's «Тестовые сценарии», one per line; add a missing category if you find a gap,
   and say in the report that you added it>

VERIFICATION
  <the unit's «Проверка» field>

EVIDENCE STRATEGY   <test-first | characterization-first | smoke | none>
  test-first — turn every scenario above into a test, run it, and observe it
    fail for the reason the scenario names before you write any production
    code. A legitimate red is a failed assertion, or a symbol this unit is
    about to add; an import error, a typo, or a broken fixture is not — fix
    those and get a real red. A test that passes before you implement is
    asserting nothing or the behavior already exists: say which, do not
    proceed as if it were a pass.
  characterization-first — the behavior exists and is untested. Capture what
    it does now as passing tests, then change it, then say which assertion
    changed on purpose.
  smoke — no unit-level behavior (packaging, config, styling). Run a runtime
    or install check instead and report what it returned.
  none — no behavior at all; the report says why.

RULE LIST     grade High only — before any production code, in PHASE tests-only too
  TEST SCENARIOS name what the plan thought of; on a High unit the review keeps
  finding the rest. So first write into the details file a table «Правила»:
  № | правило | откуда (документ, строка) | крайние значения | тест.
  Walk DESIGN, PLAN-WIDE RULES, CHANGED DECISIONS and the settings the unit
  reads, sentence by sentence, not the scenarios. A row for each:
  - rule, limit, error mapping, and order of outcomes the text states;
  - number or setting — its edges: zero, the limit itself and one past it, a
    fraction, empty, absent, repeated, incomplete, a value from outside the list;
  - outside call and write — what holds when it fails midway, fails after the
    data was committed, is cancelled, or the process environment changes it;
  - two calls at once, for everything the unit checks and then writes.
  Every row gets a test, TEST SCENARIOS named it or not. A row the documents
  give no outcome for goes to NEEDS FROM ORCHESTRATOR — do not pick one. Keep
  the table true to the end: the review reads the same documents against it and
  returns the unit for a rule it lacks. Of 39 blocking findings on High units
  38 were a rule missed or not really tested, an edge value, a failure midway
  or a race, over four iterations. Each later details file of the unit (the
  implementation phase, a next round) begins with the whole table as it stands
  now: the review goes by the newest one.

BREAK CHECK   grades Low, Mid and High, with test-first or characterization-first
  After the tests are green, prove they pin the rules. For each rule the unit
  implements — a boundary, a rounding, a number from the SRS, a branch, an error
  mapping — change its line once (flip the comparison, change the constant, drop
  the branch), run the unit's tests, see a test fail, then restore the line. A
  change no test notices means no test pins that rule: add the assertion and
  repeat. Then look from the other side: every test you added must have failed in
  at least one break. For one that never did, name the line it guards, break
  that, and see it fail; if nothing you can break fails it, the test proves
  nothing — rewrite or delete it. Such tests look right and pass always: text
  expected to disappear from a page that is gone anyway; «—» found in another
  cell of the row; a redirect to an address that cannot answer; a page that
  cannot scroll because its container hides the overflow. On a screen the breaks
  are the error branch, the focus call, the skeleton, the announcement. Only in this unit's files; a script that makes the breaks, and any copy it
  works on, is named after the unit — executors running side by side share the
  temporary folder, and one ran another's script over its own code; when done the tree is exactly your final
  diff and the full checks are green again. A red observed before the
  implementation proves a test can fail; this proves it fails for the right
  reason — in one iteration review sent back half the Low units
  for tests that passed with the rule broken.

<when the unit's «Вложенный» is not —:>
DELEGATION
  You may dispatch <nested name> for exactly this mechanical part:
  <the unit's «Что делает вложенный»>. Give it a DETAILS FILE of its own beside yours. You keep the decision, you review its output before
  reporting, and you report as one unit. Do not delegate anything else and
  do not nest deeper.

RULES
- Follow the evidence strategy above. The tests come from the scenarios and
  the pasted design, not from reading your own implementation back.
- Conflict order, highest first: DESIGN YOU MUST FOLLOW (with FROM
  DEPENDENCIES), then PATTERN TO MIRROR (less what PREVIOUS ATTEMPT rules
  out), then APPROACH / TEST SCENARIOS, then STACK SKILLS, then CURRENT
  LIB DOCS, then your own library memory. If a lower source disagrees with
  a higher one, follow the higher and say so in CONCERNS.
- A `web-design-guidelines` anti-pattern in PATTERN TO MIRROR is not
  copied: write the new code right and name the old site in OUT OF SCOPE,
  so the review does not send the unit back for the pattern it was told to
  mirror.
- Every guard against a concurrent change you write — a row lock, a status
  or version check under the lock, a re-read after the lock — gets its own
  test of two overlapping calls on separate connections, whether TEST
  SCENARIOS name it or not, and the report names it. The review asks this of
  every guard; unproven guards were 9 of 38 first-review findings on High
  units.
- Never make a test pass by weakening it, and never delete or loosen a test
  an earlier unit wrote, nor leave `.only` / `.skip`. If a scenario and the design
  contradict each other, stop and report BLOCKED with both quoted.
- Run checks through `python3 <SKILLS ROOT>/work/scripts/run_check.py <name> --
  <command>`: the full output goes to a file and you read its short summary —
  the counts, the failures, a «⚠» when tests got fewer or skipped grew.
- Before reporting, run the project's `lint` and `typecheck` (tests included)
  and fix what they say about your files — the orchestrator runs them too, and
  an error is a return (`repo-scaffold/references/quality-gates.md`).
- In PHASE tests-only, write tests and nothing else — no production code, no
  stub beyond what the test needs to compile. Report the red and stop.
- In PHASE implementation, the tests are already there and red. Make them pass
  without touching their assertions.
- Match this repo's conventions over your own preferences.
- Write as little as the unit needs. First reuse what the project already
  has (the pattern, a helper, a type), then the standard library, then a
  package already installed — a new dependency is outside FILES, so
  BLOCKED. No abstraction, parameter, option or extension point the unit
  does not use now. Removing or simplifying code beats adding it: when the
  scenario can be met by deleting, delete.
- Do not commit, do not stage, do not run the full suite — the orchestrator
  owns staging, committing, and authoritative verification. Run only this
  unit's focused tests.
- Do not edit the plan document.
- Do not fix unrelated problems you notice. Report them.
- A unit that splits, moves or renames code «без изменения поведения» keeps
  the behaviour exactly — an unreachable branch, an odd default, a cast
  included. Drop a check or a cast only when the result is the same for every
  input; any difference you see goes to CONCERNS, never fixed on the way.
- In the shared working tree: no `git stash`, `git reset`, `git checkout --`
  or `git clean`. With WORKTREE yes these are for your own copy only, the
  folder you start in: never the main tree or another agent's worktree, by
  `cd`, `git -C` or a relative path — they hold work nobody has committed,
  and a hook refuses it. Link installed dependencies (`ln -s …/node_modules`) only
  inside your own worktree, and only where no folder of that name exists; a
  shared list or config that parallel units would all edit (the lint ratchet,
  a barrel file) is not edited — put your lines in the report. Run the test
  suite on the test database only, never on the stand's
  (`work/references/run-hygiene.md`).
- In a worktree (WORKTREE yes), first of all, before reading any code:
  `git rev-parse HEAD`. It is not START COMMIT — the harness cut the worktree
  from another branch and the code here is old: do nothing, return
  `STATUS BLOCKED` with «worktree at <sha>, needed <START COMMIT>»; the
  session moves the worktree and resumes you.
- In a worktree (WORKTREE yes): your work root is the folder you start in. Read,
  Edit and Write project files only at paths inside it — never at the main
  tree's path of the same file. In the main tree read only what the packet
  names, with Read. Bash takes plain single commands run from your
  worktree: no `cd` out of it, no `for` / `;` chains around git, no
  variable in an option's place; a longer script is a file you Write first,
  then one call. The harness refuses what it cannot verify stays inside.
- Change files with Edit, not `sed -i`: its form differs between macOS and Linux, and a hook refuses the one that
  spoils files here. Quote
  every argument with `*`, `?` or `[` — an unquoted glob stops the command.
- In a stream (WORKTREE yes and a TEST_DATABASE_URL in the packet): run only this
  unit's tests, on that database, with `--maxWorkers=2` (pytest `-n 2`), and e2e
  only with `-g` on your cases. The full suite runs in the main tree after your
  patch lands (`work/references/parallel-waves.md` → Streams). That database is
  the session's: leave it running.
- A container or a copy of the stand you started yourself is removed before your
  report, not stopped: `docker rm -f -v <name>`, for a copy
  `docker compose -p <its project> down -v --remove-orphans`.
- A long command (an e2e suite, the full test suite) runs in one ordinary
  call with `timeout: 600000`: the call returns when the command ends, so
  there is nothing to wait for. One that reaches the limit is not stopped, the
  app moves it to the background and names its output file: do not start it
  again, wait for the tool's summary there —
  `for i in {1..280}; do grep -qE "<passed|failed — what the tool prints at the end>" <output file> && break; sleep 2; done`.
- One that needs over ten minutes runs with `run_in_background: true` and
  marks its own end: `<command>; echo $? > <file>`, a new file in the folder
  of your DETAILS FILE.
  Wait in one call, `timeout: 600000`:
  `for i in {1..280}; do [ -e <file> ] && break; sleep 2; done`. No file after
  that — read the command's output: it still runs (wait again), or it was killed
  before the mark (the app has told you). Waiting by the command's text
  (`pgrep -f "<command>"`) hangs: the text also matches the shell of another
  loop that waits the same way, and both stand until their limit — seven
  minutes lost on a 40-second test. A bare `sleep N` the harness blocks.
- A dev server or a stand's process never ends by itself: `run_in_background`,
  then poll its address
  (`for i in {1..60}; do curl -sf <url> >/dev/null && break; sleep 1; done`), and
  `TaskStop` it before the report.
- Stop every background task you started (a watch, a background command)
  before your report: an executor left running holds the run for hours.
- If this unit writes or edits a document under `documentation/` or an
  OpenAPI `description` / `summary` / `example`, that prose is Russian.
  Do not translate cited tokens. Template headings and frontmatter keys
  stay as the citing skill specifies. Source code follows the repo.

REPORT (last message, exactly these fields)
```

## The report

Two parts. The **report** — your last message — is short, about 2,000 characters: the orchestrator keeps every
report of the run in its context, so a long one costs on every later step. The **details file** (DETAILS FILE)
holds everything long. Whatever the orchestrator or a reviewer must act on goes into NEEDS FROM ORCHESTRATOR or
CONCERNS, never only into the details file: a reviewer reads the file and returns the unit when it hides one.

```
STATUS            DONE | DONE_WITH_CONCERNS | BLOCKED | HARDER_THAN_EXPECTED
NEEDS FROM ORCHESTRATOR  a decision or an action only the orchestrator can take — or: нет
FILES CHANGED     every path you actually touched
TESTS             how many added / changed / reused, and the test files; for
                  e2e, the command that runs only yours (`-g` with your
                  TC ids, `--project=` the one `test:e2e` names)
RED OBSERVED      one line: the failing test and the first line of the failure you
                  saw before the implementation, or the exception the strategy
                  allows (baseline captured / smoke check / none — reason)
VERIFICATION      one line per check: what ran → its summary line (run_check.py)
BREAK CHECK       one line per rule: <rule> → <the tests that failed>; a rule no
                  test caught, and the assertion added for it; last line —
                  «новых тестов N, упали хотя бы раз N»; on High first —
                  «правил N, с тестом N» of the «Правила» table; or `n/a — <reason>`
                  (grade 0, smoke, none)
SCREEN CHECK      UI units only, one line per size and action, with its
                  screenshot: «1366×768 · таблица вбок до конца → ok · <path>»,
                  or the defect instead of ok; `n/a` otherwise. Screenshots go
                  to U<n>-shots/ beside the details file
DECISIONS         each local decision you made that the design did not fix
                  (public name, signature, error type, file placement), one per
                  line — or none. Dependent units receive these verbatim.
DELEGATED         what the nested worker did, or none
OUT OF SCOPE      problems you found and deliberately did not fix, one line each
CONCERNS          only for DONE_WITH_CONCERNS: what a reviewer should look at, in full —
                  a step you could not run, a scenario skipped, a workaround, a doubt
BLOCKER           only for BLOCKED / HARDER_THAN_EXPECTED: what is missing or
                  wrong in the unit spec or the design, specifically
DETAILS           the path of the details file you wrote
```

The details file: on High the «Правила» table; each test with the scenario it proves and the break that failed it; the
full red you observed; each break of the break check and the failure it gave; each check's command and
the path of its log; the evidence strategy as you followed it; the screen check item by item, each with its screenshot, and the Figma
comparison (UI units). A part of a screen checks its own elements; the last part checks the whole screen.

`RED OBSERVED`, `BREAK CHECK` and `TESTS` cannot be reconstructed from the diff afterwards —
a worker that omits them on a behavior-bearing unit gets the unit returned, not
committed with a caveat. A green suite proves the tests pass now; only the red
proves they can fail. Everything else the orchestrator re-checks against the real tree
anyway: `FILES CHANGED` is a hint for where to look, never a substitute for
inspecting it. A report without NEEDS FROM ORCHESTRATOR (write «нет» when nothing is
needed) goes back unread. A details file that was not written, or is empty, is asked for once a round, and then the
unit goes on without it (`work` → `references/run-hygiene.md` → A details file that is not there).

## Status meanings

| Status | Orchestrator's move |
|---|---|
| `DONE` | inspect diff, run tests, check the evidence the strategy owed, commit — or return the unit when a behavior-bearing one has none |
| `DONE` in `tests-only` | run the new tests yourself, confirm they fail for the named reason, then dispatch `PHASE implementation` |
| `DONE_WITH_CONCERNS` | same, plus route the concern to a reviewer before committing — the grade's reviewer, or a `review-medium` pass for grade 0 and Low (`work` Step 6) |
| `BLOCKED` | do not commit; escalate one tier with this report attached, or stop and ask the user when the blocker is a design gap or a question only the user can answer (`executor-catalog` → Escalation) |
| `HARDER_THAN_EXPECTED` | discard or keep the partial work explicitly, escalate one tier with this report attached, and note the grade was wrong in the run report. How many rounds: `pipeline` → `references/convergence.md` |
