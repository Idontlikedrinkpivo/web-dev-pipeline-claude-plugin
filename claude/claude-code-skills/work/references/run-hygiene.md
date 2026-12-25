# Run hygiene — the shared tree, the database, commits

Read at Step 1 of every run. Each rule here comes from a run that lost hours or
data without it: the tree, the test database and the stand are shared by the
orchestrator, the executors and the reviewers, and nothing else keeps them apart.

## The database

- **Tests never touch the stand's database.** A test that creates, migrates,
  truncates or cleans a schema runs on a database of its own — the test service
  of `docker-compose.test.yml`, or a temporary database the helper creates — never
  on the one the running stand (`dev`, `demo`, the e2e stand) serves. The test
  helper reads `TEST_DATABASE_URL` and **fails when it is unset, when the
  database name has no «test», or, outside CI, when it is the database of `DATABASE_URL`** — the same server, port
  and name, not the same text: `localhost` is `127.0.0.1`, and another login opens the same data;
  it never falls back to a default address. Locally the host's tests get a
  database of their own on the test server (`<project>_test_host`, created once
  — the verify skill's doctor names both and says they differ), not the one the
  e2e stand serves
  (`pytest-patterns` → conftest template, `vitest` → the database helper; in Go `internal/testdb` makes a database for
  every test, so `TEST_DATABASE_URL` is only the server and an account that may create them). A
  helper in the project that falls back is fixed before the run goes on — a unit
  of its own, or the first fix of the run, asked once.
- **With Redis in the architecture, the tests also need `TEST_REDIS_URL`** — the Redis of `docker-compose.test.yml`,
  required in the same way; the packet of a unit with such tests names it. Unlike the database it may be the stand's
  server: every test has its own key prefix (`redis/SKILL.md` → Tests).
- **`run_check.py` holds both rules below the model:** it refuses a test run whose `TEST_DATABASE_URL`
  is the database of `DATABASE_URL` or has no «test» in its name, a test command with `DATABASE_URL` alone, and a second run on a test database another
  `run_check` is still using (exit 3, the line says who holds it). Run every suite through it.
- **One test-suite run at a time on a shared database.** Before starting a suite
  on the shared test database, make sure the previous one has ended (its task is
  done, no process holds the port). Never `&` a suite in Bash, and never start one
  in the background while another runs in the foreground. While a suite runs, a
  reviewer's packet says not to run tests that use the database. Two runs at once
  give deadlocks and foreign-key failures that look like defects and cost a full
  rerun.

## Commits

The plugin's hook (`hooks/guard.py`) refuses the commit mistakes below before they land — a commit chained
to a check, a `Plan-Unit:` line git cannot read, a commit on `main` while an iteration is open, a commit without paths
while files this command did not add are staged — and says why.
A refusal is not an error to work around: fix the command as it says.

- **Commit only after reading the checks.** `git commit` is its own call, after
  the output of Step 5.3 has been read and is green — never chained in one
  command with a test run (`npm test && git commit`, `…; git commit`): a red line
  in an output nobody read lands in history.
- **The trailer is git's trailer.** `Plan-Unit: <version>/<id>` stands in the
  message's **last paragraph**, together with `Co-Authored-By:` and with no blank
  line between them:

  ```text
  U7: отмена брони владельцем

  Plan-Unit: 2.1.4/U7
  Co-Authored-By: <the attribution line this session's harness gives, copied as given>
  ```

  The `Co-Authored-By:` value is never typed from this example: a model name copied from here lands in the
  project's history as a wrong author.

  A blank line between them makes git drop `Plan-Unit` from the trailers, and
  every tool that asks git for trailers — `where_am_i.py` on a fresh clone,
  `code-review-full` mapping commits to units — sees the run as unmapped. After
  the run's first commit check it once:
  `git log -1 --format='%(trailers:key=Plan-Unit,valueonly)'` prints the id.

## Files the plan did not list

When an earlier unit split, moved or renamed a file that a later unit's `Файлы`
names, or left sites for it («отложено до U<N>», a Cross-unit watch line naming
U<N>), correct U<N>'s file list **in its packet** before the dispatch — no
`BLOCKED` round for it — and write one line in the run report: «Поправка
«Файлов» U<N>: <old> → <new> (по U<K>)». The plan stays byte-identical; the review
reads the run report. Only a file whose need nothing in the run explains still
goes the Step 6 way (re-dispatch with the corrected list, or a scope question).

A unit that proved to need a file its list lacks (Step 5.1) gets it by the same line, written before the
re-dispatch: «Поправка «Файлов» U<n>: + <path> — <why the unit cannot do without it>». `--files` is then run with
`--also <path>`, and the review's packet lists the file. No line — the file is still a scope breach.

## What reaches the orchestrator

The orchestrator keeps everything it reads for the rest of the session, and every later call pays for it again:
in a measured run its context grew by ~100,000 tokens per unit, a third of it agents' reports. So:

- **Agents' reports are short; their details are files.** An executor's report comes back in about 2,000
  characters; a reviewer's holds every finding and dismissal whole, and the rest of it is short. The long part sits in `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/`
  (`U<n>-r<k>-details.md`, `U<n>-review-<pass>.md`), outside git — the packet names each path; a worker in a worktree writes
  its file there, in `.pipeline-work/`, and the orchestrator copies it with the patch (`references/parallel-waves.md`); the run report is
  not there but in `plans/<version>/run-report.md`, in git (`references/run-state.md`), so what the next unit
  needs from a report (its `DECISIONS`) goes into the run report. `<k>` is the attempt: 1 for the
  first dispatch, one more each time the unit goes back to an executor, the same or a new one, and from 2 on the «В работе»
  line names it (`U7 → impl-medium (задача <id>), круг 1, r2`); the `tests-only` phase writes `U<n>-r<k>-tests-details.md`.
  Each has a file of its own, because in a common one an old record passes for the new attempt's. Paste the short report into the reviewer's
  packet with the path; the reviewer reads the file, from round 2 the files of every round.
- **When the orchestrator opens the details file itself:** a High or risk-floor unit; any status but `DONE`;
  NEEDS FROM ORCHESTRATOR other than «нет»; files changed outside the unit's `Файлы`; and when
  `python3 "${CLAUDE_SKILL_DIR}/scripts/report_alarm.py" <details file> --concerns "<CONCERNS and NEEDS>"`
  exits 1 — an alarm word (skipped, not run, a workaround, TODO) with nothing in CONCERNS. Exit 2 — there is nothing to judge: the next rule. A report
  without NEEDS goes back to the executor unread.
- **A details file that is not there**, or is empty, is asked for once a round (a two-phase unit: once a phase); then
  the unit goes on without it. Returned each time, a unit whose executor never writes the file would never end. Until
  the answer comes the unit is not accepted: no review, no commit.
  1. Look at the path in the report's `DETAILS` too: a file written elsewhere is copied to the packet's path.
  2. Note `git status --short` and the diff's hash (`git diff | git hash-object --stdin`) of the tree the executor
     works in, and write the request into the run report's «В работе» as a dispatch: `U7 → <executor> (задача <id>),
     файл подробностей r<k> запрошен`. That line, and later the file of step 4, is how a session after a compaction knows
     it has asked.
  3. At once, while its conversation is still cached — the size limit of a fix (`references/fix-rounds.md`) is about
     a later call and does not apply here — resume the same executor (`SendMessage` to its agent id): «Файла подробностей нет или он пуст: <the packet's DETAILS FILE
     path — in a worktree its own `.pipeline-work/`>. Запиши его, код не меняй. Запись отклонена — пришли его
     содержание ответом». Not a new dispatch: only the one who did the work saw the red and the breaks, and a fresh
     one could only make them up. The tree differs afterwards by more
     than that file — Step 5 again from 5.1: the checks ran on other code.
  4. Still no file, or the executor cannot be resumed: write it yourself in the main `pipeline-work/<version>/` —
     first line «Исполнитель файла не записал, ниже — его отчёт», then the report and the answer word for word — and
     say so in the run report. The reviewer's packet names this file as usual; `report_alarm.py` is not run on it,
     you have just read that text.

  What the report itself owes is not waived: an empty `RED OBSERVED` or `BREAK CHECK` is still a return (Step 5.3).
  What only the file held is judged by the review the unit gets anyway, in one round with its other findings: on a
  High unit a «Правила» table that no round's file has is its P1, and the round counts like any other (`pipeline` →
  `references/convergence.md`), so it ends with the user, not in a circle; on a UI unit the reviewer has the report's
  SCREEN CHECK line, the screen spec and the frame.
- **Checks run through `scripts/run_check.py <name> -- <command>`** — the unit's tests, `lint`, `typecheck`, the
  критерии готовности: the log goes to a file, the summary (exit code, counts, failures, «⚠» when tests got fewer
  or skipped grew) into the context. A failure is read in full from the log, the passing rest is not.
- **Other long output goes to a file too** — a search, a diff, a listing: `> <file>`, then read the part needed.

## Context — compacted between units

The rule is `pipeline` → `references/context.md` → Compaction: the host compacts this session, the context is never
a reason to stop, wait, hand over or ask, and there is no «ПЕРЕДАН». What is particular to `work`:

- **The hook holds the compaction while a unit is in flight.** A unit's progress row is «🔄 в работе» or «🔍 ревью»
  from its dispatch to its commit (fix rounds included) and «✅ готово» after it (`references/progress-file.md`);
  the plugin's `PreCompact` hook reads those rows and lets the host compact only when none is in flight, so the
  compaction lands right after a commit. Set the row before the `Agent` call and close it with the commit — a row
  left «🔄» or «🔍» after its commit keeps the session from compacting until the cap.
- **Every step on disk as it happens**, since past the cap (`context_limit` + 150,000) the compaction goes through
  mid-unit, and a session without the hook (a 200K window) compacts anywhere. The «Сейчас» and «Следующий шаг» lines
  of `resume.md` follow the unit through its steps: executor dispatched (who, phase, task id) → returned (status,
  files, checks) → review round <n> (verdict, open findings by id) → fixes dispatched → committed (sha). A decision
  the parent sent goes into the run report or its document the turn it arrives.
- **After a compaction** (Step 1): `plan_state.py`, then the «Сейчас» line against `git status`, `git diff` and
  `git log`; finish the unit from the step it names — never redo finished work, never drop uncommitted work — and
  believe the tree where the note and the tree differ. A unit in «В работе» without «вернулся» is still out: wait for its result.
- **Never «готово к /compact».** A session that stopped at 236 thousand with «U33 перешёл бы порог посреди юнита»,
  and one that stopped twice with «Готово к /compact» and «Пауза на границе юнитов»,
  left an autonomous run waiting for the user. A question the next unit needs is asked as the
  unit's own question, never tied to the context.

## The orchestrator's own commits

A commit no unit made — a stand made copyable (`stand`), the verify skill
(`verify-skill`), a changed decision (`decision-<n>`), a review fix
(`review-fix-<n>`), a contract edit — passes the same checks a unit does before it
is committed: the tests it can break, `lint`, `typecheck`. An OpenAPI edit
regenerates what is generated from it on **both** sides — the backend's schema or
types and the frontend's client — in the same commit (`contract:generate` or the
project's equivalent in each part), and runs the contract test.

The критерии готовности of Step 7 are taken on HEAD **after the last commit**. A
commit that lands after a criterion ran — a fix, a stand change — reruns every
criterion it can affect before the review reads them.

## The review range of a second run

`BASE` of a run is the HEAD that the **last whole review** (`code-review-full`)
covered, not the HEAD at the run's start: commits made between two runs — a stand,
the e2e suite, decision documents — belong to the next review. The run report
names where BASE came from («BASE = HEAD финального ревью прогона 1, a1b2c3d»).
An iteration closed after several runs gets one review of the whole iteration,
from the previous iteration's tag, before the close — offered, as Step 7's
question, when any commit of the iteration lies outside every review range.

## The environment as a reason to stop

Before deferring a unit or stopping a run for the environment — a proxy, a network,
a port, a missing image — check the cause with a live command now (`docker pull` of
a small image, `curl` to the source, `lsof -i :<port>`). A trap written in the
verify skill (`.claude/skills/verify/`, «Ловушки») is a hypothesis until its check
fails: each trap carries the command that shows it (`deploy-topology` →
`references/verify-skill.md`), and a trap whose check passes is removed from the
skill in the same run, its own commit with `Plan-Unit: <version>/verify-skill`.

## Executors in the shared tree

A parallel unit's executor works in its own worktree (`WORKTREE yes` in its
packet): every path the packet or a file it reads gives is relative to the
repository root, never the main tree's absolute path — an absolute one sends
its edits into the main tree, and the harness refuses them. One path is absolute, a file it only reads: its unit's
`U<n>-returned.md` (`references/fix-rounds.md`). The executor never commits, so its worktree branch
holds nothing to merge: the wave comes home as one patch per worktree, applied and committed one unit at a time
(`references/parallel-waves.md` → Bring the wave home).

The packet says it (`executor-catalog/references/worker-prompt.md` → RULES); the
orchestrator checks it when the unit returns:

- in the main tree an executor never runs `git stash`, `git reset`, `git checkout --`
  or `git clean` (the hook refuses `git stash` of everything, `reset --hard`, `clean -f`, `restore .`,
  `checkout [<commit>] -- .`, `checkout -f`, and an edit from a worktree into the main tree;
  `git checkout -- <file>` by name passes);
- a whole folder is cleaned only by the one it belongs to: what it holds uncommitted is somebody's unfinished unit, and
  nothing brings it back. The hook looks at the folder the command really reaches — by `cd`, `git -C` or a relative path:
  - from a worktree — this worktree only; not the main tree and not a neighbour's worktree. A neighbour that has to move
    is moved by the agent that works in it: resume that agent;
  - from the main tree — a stream's worktree of this project: one that `git worktree list` shows under
    `.claude/worktrees/` or `.git/pipeline-work/`, or named `wt-*`. Never the main tree, and no other folder, whatever
    its name;
- a write to `.git/pipeline-work/` from the main tree (the DETAILS FILE, review packets) passes; from a worktree the
  harness refuses it;
- a link to installed dependencies (`ln -s …/node_modules`) is made only inside the
  executor's own worktree, and only where no folder of that name exists;
- a worktree is removed only after its unit is committed — before that the executor
  may still be resumed for a review fix — and reset only after `worktree_saved.py` says that everything in it is kept
  (`references/parallel-waves.md` → Before a worktree is reset);
- a shared registry that parallel units would all edit — the lint ratchet list, a
  shared config, a barrel file — is not edited by the units: each reports its lines,
  and the orchestrator writes them once when it brings the wave home;
- an executor stops every background task it started (a watch, a `run_in_background`
  command) before its report — the plugin's hook (`hooks/watchers.py`) holds an agent that ends with one
  still running once and names it; the second try passes. When the agent still shows as running after its report,
  stop it (`TaskStop`) — a finished executor left «running» holds the panel for hours.

## Finishing an older iteration while a newer one is open

When an iteration still has units to finish and the user has started the next one
in the same folder, the older one is finished in a worktree of its own, never by
switching the main tree back and forth:

1. `git worktree add ../<repo>-<old version> iteration/<old version>`;
2. its plans folder comes with the branch (`plans/` is in git) and is read and written there; the main tree's copy of
   it is not edited meanwhile. A branch from before that rule has none: copy the version's folder in from the main tree
   (`cp -R`), run `pipeline/scripts/open_iteration.py <old version>` there — it stops `.gitignore` from hiding the folder —
   and commit the reports by the command it prints. Never a link: the plan and its review would belong to one branch,
   the commits to another, and `plan_state.py` refuses it;
3. install dependencies there (`npm ci` / `uv sync`), copy the local test settings
   (`.env.test.local`) and regenerate the generated files the build needs
   (a bundled OpenAPI, the client);
4. run `work` from that folder: `plan_state.py` takes its plans folder;
5. one stand per machine: before raising the older iteration's stand, remove the newer one's test stand with its data
   (`docker compose -p <the test stand's project> down -v`, never the user's own stand), and say so. Its database has the newer
   version's migrations, which the older code does not know; the newer iteration raises a new one;
6. after its tag, from the main folder: `pipeline/scripts/worktree_saved.py --removal <the worktree>`. It names what would go with
   the folder, the files git ignores too: the kit, `sessions.md`, screenshots, settings.
   - Commits no other branch holds — send the branch (`push_branch.py`).
   - A file — copy it to the same path in the main folder (`mkdir -p` its folder first). Another one lies there already, or nobody
     seems to need it — ask the user, by name, which stays, and remove nothing before the answer.
   - Then the same call again. Exit 0, or only what the user gave up is left → `git worktree remove --force <the worktree>`.
   The clean-up takes such a folder for somebody's chat and leaves it for good.

The `where` line of Step 1 stops only on a worktree with **no** plan; a worktree of
the older iteration's branch, its folder committed there, is this case.
