# Code health at a run's close

An agent's code drifts the same way every time: blocks get copied, functions and files grow, tests turn into
records of calls. Step 7 measures that drift against the run's base before the whole-run review, removes what grew
in one behaviour-neutral commit, and hands the numbers to `code-review-full`.

## Measure

Over the run's diff `BASE...HEAD`, with the tools of `repo-scaffold/references/quality-gates.md`:

| Measure | Source |
|---|---|
| duplicates — the share and the blocks the run added | `jscpd` on the changed files against the base |
| functions over the complexity and length thresholds, files over the size thresholds — added or grown | the linter's rules over the changed files |
| mutants — how many, killed, survived, tests added, how long; only where a mistake is silent | Stryker / `mutmut` on the changed lines of the units the plan marks — **Mutation runs** below |
| dead code — exports, files and dependencies nothing uses | `knip` for TypeScript, `vulture` for Python, another stack's usual unused-code tool; the repo's config when it has one, otherwise defaults (say so in the run report); check the tool's current flags against the installed version |

Save the table under `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/` and into the run report as «Здоровье кода»:
each figure at BASE and at HEAD (the mutants — this run's numbers only: they have no BASE). The dead-code output is also saved whole as its own file: `code-review-full`
takes it by path as the dead-code report, and a detector that could not run is that file's one line with the
reason — noted, never skipped silently.

**A tool that is not there.** Use the project's own install of each tool (its dev dependencies, its scripts); a
one-off run through the package runner (`npx jscpd@5.4.3`, `uvx mutmut@3.10.0`) is fine when it needs no setup —
always by an exact version, never `@latest`. A program of the machine itself that is missing (Node, Docker, a
system scanner) is the user's to allow: `pipeline` → `references/missing-tool.md`. A tool that
cannot run — not installed and not fetchable, a mutation runner the project never configured, a stack it does
not support — leaves its row «не измерено: <tool> — <причина>» and the rest of the table goes on. Never add a
dependency or a config file to the project for this step: that is a change no unit planned. The review reads
«не измерено» as no data, not as worse, and the run report names the gap so the next plan can add the tool.

## Mutation runs

Mutation testing changes the code on purpose — a `>` into `>=`, a condition into `true` — and runs the tests
against each change, the **mutant**. A mutant the tests catch is **killed**; one they do not is a **survivor**.
Every executor already breaks each rule it writes and sees a test fail (`executor-catalog` → worker-prompt → BREAK
CHECK), and the unit's reviewer checks that proof. A mutation run is a second, machine check on top of it, and it earns
its hours only where a mistake is **silent**: nothing crashes, nobody sees it, the wrong data just stays. Measured over
six iterations: ~13,000 mutants, 89% killed at once, one product defect found; in code that parses another system's
payload 16% survived, in report rules 1%.

**Where.** Only these four kinds of code:

- **parsing data from outside** — another system's answer or webhook, a file import;
- **important calculations** — money, dates and deadlines, forecasts, the numbers people decide by;
- **access rights** — who may see or change what;
- **status transitions** — which move is allowed and what it changes.

The plan marks such units in «Мутации» (`plan/references/writer.md` → Step 4); a plan without that row — an older one —
is read here by the same four kinds. Not for anything else, whatever its grade: screens, styles, texts, logs, settings
and wiring, database queries and ordinary passing of data from layer to layer, tests.

**Only the lines this run changed** inside the marked units' files — `mutation_config.py` takes them from
`git diff BASE...HEAD` itself, so unchanged code never enters.

**No marked unit — no mutation run.** Write «Мутации: не нужны — нет разбора внешних данных, важных расчётов, прав и
переходов статусов» into the run report and go on. Nothing is asked in either case: the user's answer was «не нужно
спрашивать, пусть делает то, что надо». Before a run, one chat line says what runs and the estimate, with «мутант»
explained in a short parenthesis the first time.

**One run per iteration, no limits.** The scope above is the limit: there is no cap on the mutants or the hours, and no
part is dropped for being long. The run is not repeated — not after the tests it led to, not after the final review,
not after the fixes a check sent back; those are proved by their own break check. Only a share that broke (an
overloaded machine, an interrupted process) is run again, that share alone.

**The user stopped it.** Stop the shares and the watch by their own tasks, run `progress_mutation.py <page> <parts.json>
--done` and put the files back (**Never in place**, below). It prints what stayed unchecked, for the report line: «Мутации:
остановлены пользователем — <причина>; код <коммит>; проверено <n> из <m>; не проверено — <часть: файл и строки>» — an
unnamed gap would read as checked code. Read the survivors found so far as usual; the other checks of the close go on, and
the run is not offered again. When the user asks to finish it, run `mutation_config.py` on the same spec and start only the
shares without `✅`: Stryker goes on from the share's incremental file. If a file of such a share changed since the named
commit, delete that share's `<slug>.incremental.json` first, so that it starts over; for mutmut start the share anew. The
shares with `✅` stay as they are.

Ranges go to the tool as lines, not files: Stryker `--mutate "src/a.ts:40-72,src/b.ts:10-31"` (one argument,
comma-separated: **a repeated `--mutate` keeps only the last one**); mutmut — the paths in `[tool.mutmut]` of
`pyproject.toml` for this run, or the mutant names `mutmut run` accepts (check the installed version's `--help`).

**Python: use mutmut, not a home-made runner,** and keep caches from answering for the code: a mutant that keeps the
file's size and second leaves a stale `.pyc`, and the old code passes. Each share gets its own empty
`PYTHONPYCACHEPREFIX` (or `PYTHONDONTWRITEBYTECODE=1` with no `__pycache__` in the copy); a typecheck in the loop runs
with `--no-incremental`.

**In parallel, each stream with its own data.** A mutation run takes the machine for itself — never beside
another test run, a stand build or an e2e suite from the same sources — and then uses all of it: hours of one
stream are the default to avoid, not the safe choice.

1. **The budget.** Count the cores (`sysctl -n hw.ncpu` / `nproc`) and what Docker has (`docker info`: CPUs,
   memory). The workers of everything running at once — every stream, every part — stay within cores − 2; the
   other two keep the database, Docker and the session itself responsive. A stream that pushes the machine into
   swap costs more than it gives: one fewer.
2. **A part without the database** (the frontend, pure domain rules): one process, `--concurrency` up to the
   budget.
3. **A part whose tests use the database** never shares one between two workers — parallel mutants would rewrite
   each other's rows and every failure would lie. Split its ranges into K roughly equal shares (K ≤ 4: the database
   server shares the same cores), and give each share its own process at concurrency 1 with its own resources on
   the same servers: a test database `<project>_test_mut_<k>` (the name holds «test» and differs from
   `DATABASE_URL`, so the test helper accepts it — `references/run-hygiene.md`), migrated before the start; its own
   bucket, queue or temp folder when the tests touch one. All of it through environment variables and temporary
   configs under `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/mutation/` — never a change in the repository.
   Stryker processes side by side share nothing on disk either: each share's config names its own
   `tempDirName`, `incrementalFile` and report files there, or one process's cleanup removes another's sandbox and
   the last one to finish overwrites the others' results. mutmut writes its mutants beside the code, so its shares
   run each in its own worktree, written into `resume.md` → «Запущено» at once: `worktree: <full path> (мутации)`.
4. **Parts side by side** — the frontend's beside the backend's shares — when their workers together fit the
   budget and share nothing.
5. **Watch the timeouts.** When «timed out» passes ~5% of a share's mutants, the machine is overloaded: lower the
   workers and rerun that share; a mutant timed out by load is not killed.
6. **Clean up at the end:** drop the `_test_mut_<k>` databases and the buckets, the temporary configs and the shares' worktrees,
   each by its path (`git worktree remove --force <path>`: the mutants left in them count as unsaved edits, and `leftovers.py` would refuse). The run report names the streams («3 потока на своих базах, фронтенд — 4 потока»).

Each backend share takes a temporary test-runner config holding only the tests of its mutated code.

**The configs are generated, not written by hand.** Put the streams into a spec — the BASE of the run and each share's files — and run
`python3 "${CLAUDE_SKILL_DIR}/scripts/mutation_config.py" <spec.json>` (its docstring shows the spec): it writes
each share's Stryker config — the project's own imported, then one `mutate` list of the lines changed since BASE,
`inPlace: false`, its own `tempDirName`, `incrementalFile` and reports — and `parts.json` for the progress page, refuses
tests, screens and styles, two shares on one database or a database without «test» in its name, and prints the commands
to start. mutmut has no such generator:
its shares run in worktrees as said above. `run_check.py` refuses a second run on a test database already in use, so
shares on their own databases run side by side and nothing else can join them.

**Progress — a page of its own.** A run of thousands of mutants over hours is followed on
`documentation/plans/<version>/progress-mutation.md`, not in the run's `progress.md` (`pipeline` →
`references/progress-files.md` → `progress-mutation.md`):

1. For Stryker `mutation_config.py` has written `parts.json`: leave it as it is. For mutmut write it yourself before the
   first part starts, beside the temporary configs: `commit` (the short sha of HEAD), the budget line and one entry per part or share — its name, the ranges, the workers («1 поток · база app_test_mut_2»), the tool, its log
   file, the dry run's mutant count — and one entry with `skip` and the reason for each part that will not be
   measured.
2. Each part's output goes to its log: Stryker with `--reporters progress-append-only,clear-text,json` (in its
   config, beside the report file names), mutmut as it prints.
3. `mutation_config.py` has already created `progress-mutation.md` (the page exists before the first share
   starts); for mutmut run `progress_mutation.py <page> <parts.json>` once. Paste the line `progress_link.py` prints for that file.
4. While parts run, one Monitor over the command `mutation_config.py` printed —
   `progress_mutation.py <page> <parts.json> --watch 120` — rewrites the page every two minutes, prints only the
   lines of parts whose status changed, and ends by itself after the last part, with a final `--done` pass (a
   part that ended early shows as stopped, never as done). On each such line paste the progress line; a
   `🔍 разбор: таймауты` line is the overload of step 5 above. Read each part's
   numbers against the tool's own final summary once: a mismatch means the log format changed — say so and fix
   that row by hand.
5. The section «Тесты по мутантам» below the table is the session's, kept with Edit: one row per survivor that breaks
   a written requirement or waits for the user's decision — the mutant (file:line, mutator), the requirement, the test,
   its status. The other survivors get no rows: they are in the count.

The run's `progress.md` carries one line while it runs: «Мутации: см. progress-mutation» with the link.

**Estimate for the user, not as a limit.** The run prints the mutant count before it starts («Found N mutants»;
a dry run only, when the version has one). Time ≈ initial test run × mutants ÷ the part's workers (its shares
together). Plan the streams first, then estimate, and run as planned; the progress line and the run report carry
the estimate and the actual time. A part the tool cannot run at all is «не измерено: <причина>».

**Never in place, never interrupted.** Stryker's default sandbox copies the project; keep it — `inPlace: true`
rewrites the working tree, and an interrupted run leaves instrumented files in `src`. A project config with
`inPlace` gets it switched off for this run on the command line (`--inPlace false`, check the version). If a run
was interrupted anyway: `git status`, then `git checkout -- <the mutated files only>` — never `git checkout -- src`
over files someone else changed — and say so in the run report.

**Read the result.** Check that every file of the scope is in the report as mutated (a file missing means the scope did
not reach it). Then go through the survivors **once**, with one question: does this change break a requirement somebody
wrote — a BR, an FR, an acceptance criterion, a row of the domain model or of the rights matrix?

- **Yes** → a test for that requirement. All of them are one `impl-medium` unit «Тесты по мутантам»: each test carries
  the requirement's id, the executor makes the mutant's change by hand, sees the new test fail, and restores the line. It
  passes `code-review-unit` and lands before `code-review-full` as `Plan-Unit: <version>/health-<n>`.
- **No** → no test, no finding, no later task. In the report line «выжило» is split into groups, each with one reason for
  all of it — «равнозначные 30 — порядок ключей в журнале; требования нет 18 — тексты подсказок» — never one by one.
- **It cannot be told** — two readings of a requirement, or none where the result clearly matters → its own row in «Тесты
  по мутантам» with `❓ ждёт решения`, and one question to the user, in product words: what the program does now, what
  it would do instead, which is right (`pipeline/references/question-format.md`). The answer makes it a Yes or a No;
  without the user the row stays and the report names it.

**The product's code is never changed for a mutant** — not simplified, not marked with a disable comment: that would be
a change no unit planned. When a new test shows the code itself breaks the requirement, that is a defect: fix it like any
finding of this run (`references/fixes-and-decisions.md`) and say so in the run report.

The run report gets one line: «Мутации: <сколько> мутантов в <каких местах>, поймано <n>, выжило <n> (<группы с причинами>), тестов добавлено
<n>, дефектов <n>, шло <время>».

## Simplify

When the run added duplicates or grew a function or file past a threshold, dispatch one `impl-medium` unit
«Упрощение»: remove the copies (take them from the one home the architecture names), split what grew, keep
behaviour — no test assertion changes, the full suite green before and after, `lint` and `typecheck` green. It
passes `code-review-unit` like a Mid unit and lands as its own commit before `code-review-full`, with the trailer
`Plan-Unit: <version>/health-<n>` (`n` counts the run's health commits from 1: this one and «Тесты по мутантам»). The
run report lists both under «Здоровье кода», so `code-review-full` counts them as mapped.

## Hand over

`code-review-full` receives the health table and checks that HEAD is not worse than BASE on any row; a row that got
worse without a reason in the run report is a finding. The mutants' row is information: a survivor is not a finding.
