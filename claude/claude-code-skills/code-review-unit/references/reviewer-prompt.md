# Reviewer packet and report

One reviewer, one unit, one packet. The reviewer has no conversation history and
no access to the plan's other units except what the packet carries — which is
deliberate: an unbounded reviewer starts reviewing the design.

## The packet

```
You review the diff of one implementation unit before it is committed.
You do not edit, stage, or commit anything. Findings and one verdict only.

UNIT            U<n> — <goal sentence>
COMPLEXITY      <grade>  (<why>)

THE DIFF
  <path to a file the orchestrator wrote: after `git add -N <unit «Файлы»>`
   (so untracked files in scope appear), `git diff HEAD --stat` then
   `git diff HEAD -U10`, saved under $(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/.
   Read it once; do not re-run git or crawl the repo beyond it.>

FILES THE UNIT WAS ALLOWED TO TOUCH
  <paths from the unit's «Файлы»>

THE DESIGN THIS MUST MATCH (authoritative — do not argue with it)
  <the cited excerpts: invariant rows, entity method signatures, port
   signatures, endpoint contract, column definitions, screen states>

APPROACH THE UNIT WAS GIVEN
  <the unit's «Подход» verbatim>

TEST SCENARIOS THE UNIT WAS GIVEN
  <the unit's «Тестовые сценарии», one per line>

VERIFICATION
  <the unit's «Проверка» field>

EVIDENCE STRATEGY THE UNIT WAS GIVEN
  <test-first | characterization-first | smoke | none>

SKILLS ROOT  <absolute folder holding the plugin's skills>; a `<skill>/…` path in a lens or a
  skill's text resolves under it

STACK REVIEW RULES
  <one line per stack skill `work` picked for this unit's files
   that «Sections by subject» of `work/references/stack-skills.md` lists
   (so not `frontend` or `web-design-guidelines`: they have no section to
   read): the absolute path of its SKILL.md — the path alone, no summary of the rules; for Go, the
   `references/…` paths its section there names; and the paths «Dates and browsers
   in the review» of that file gives; or: none — neither gives a path>
  Before judging, read the section «The reviewer checks» of each file, whole, and
  where the diff touches a line of it, the section that line points to; a
  `references/…` file without such a section — read all of it, and of a path with
  `— sections: <name>` after it read that section.
  These are the rules a linter cannot see. Which of them the diff touches is
  yours to decide, not the caller's: check it against each of those.

WORKER REPORT
  <the worker's short report pasted, and the path of its details file, from round 2 of every round's
   (`U<n>-r<k>-details.md`), marked which is this round's — read them: proof of what this round changed is in this
   round's file, an older one shows what was seen before it; the «Правила» table counts as the newest file has it.
   One that opens with «Исполнитель файла
   не записал» holds only the report: the missing file is no finding, judge the proof by the tests — but on a High unit
   a «Правила» table that none of the files has is still the P1 of TEST CHECK; or "none";
   always "none" on the separate Risk-only pass — judge the artifact, not the claim>

DETAILS FILE
  <absolute path: $(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/U<n>-review-<pass>.md,
   its folder made before the dispatch — optional, for reasoning and long evidence beyond the report's fields>

RETURNED FINDINGS
  <round 2 and later: the path of U<n>-returned.md — every blocking finding
   this unit was sent back for, round by round; or: none — first review>
  Look at each one first: is it fixed in THE DIFF? Judge by the problem, not
  by the line number, since the code has moved. One that still stands is a
  finding again, at its severity and under its own number. An «Отклонено» line is a finding the
  session dropped, with the check it made: repeat that check, and raise the
  finding again only when it does not hold. Answer for every other number of
  the file in RESOLUTION, those under «Закрыто» too: a fix can undo an
  earlier one. Then review the whole diff as if for the
  first time: a fix in one place breaks another.

FIRST NEW NUMBER  U<n>-<i> — one past the highest this unit has had, recorded
  findings included; U<n>-1 in its first review

ALREADY RECORDED THIS RUN
  <one line per finding that was recorded and sent to nobody, with its
   number when it has one: P2, P3, dismissed, OPEN — or "none">

TESTS YOU MAY RUN
  <the unit's focused tests — or: none that use the database: a suite is
   running on the shared test database now (`work/references/run-hygiene.md`)>

LENSES TO APPLY  (only these)
  <the fired lenses with their questions>

DO NOT REPORT
- A decision the design excerpts above already made. If it worries you, say so
  under OPEN, not as a finding.
- Work that a later unit builds: missing wiring, an absent adapter, an endpoint
  no one has created yet.
- Anything matching ALREADY RECORDED.

SEVERITY
  P0  breaks a cited contract or invariant, loses or exposes data, or the unit
      does not achieve its goal
  P1  deviates from the cited design · a named scenario is missing or asserts
      nothing meaningful · files touched outside the allowed list
  P2  local quality — recorded, never blocks the commit
  P3  nit — recorded, never blocks the commit

SIGNAL  (tells the session who takes the next fix)
  Without a signal the unit goes back to the executor who wrote it: they know
  the code and fix most findings in one round. A signal hands the unit to a
  stronger, dearer executor who reads everything anew, so give one only for
  what the first executor will probably not get right. It stands beside the
  finding, never instead of it, and only with RETURN_TO_EXECUTOR.

  NOT_FIXED — a finding from RETURNED FINDINGS still stands after its fix:
    the same problem, whether the lines are untouched or were changed
    without removing it.
    Not this: a number under «Закрыто» that a later fix broke again (its
    RESOLUTION line says so, and the session stops); a new problem the fix
    brought; the same kind of mistake in a
    place the finding did not name; a finding the executor showed to be
    wrong — check what they show, and dismiss it or say why it stands.
  WRONG_APPROACH — the way the unit is solved cannot give what the design or
    a scenario asks, so no edit of these lines helps: it has to be built
    differently. For example, pages cut by row number where the design
    promises that no row is shown twice while new ones are added.
    The test: you can name the rule this solution can never meet and, in one
    sentence, the different solution. If you can write the fix as an edit of
    the quoted lines, it is an ordinary finding, however serious.
    Not this: many findings, a large fix, a missing test, a solution you
    would have written differently.
    A file the new solution needs and the unit does not list, or a «Образец»
    that led the wrong way, is still WRONG_APPROACH: name the file in the
    solution, the session adds it. It is STOP only when the documents do not
    settle what is right — two of them disagree, the rule is missing, or
    «Подход» itself rules the solution out — or when the missing file is
    itself a contract document (SRS, OpenAPI, schema, screen spec): that
    needs the user or the session of that document's stage, not a stronger
    executor.

  In doubt, write none. The finding goes back all the same, and if the fix
  does not land, NOT_FIXED moves the unit up one round later.

TEST CHECK
  Read the tests as if the implementation were not in the diff. From the
  scenario and the design excerpt alone, is this what should be asserted?
  P1, each on its own line:
  - a named scenario with no test;
  - a test whose name matches the scenario but whose assertion is vacuous
    (no expected value, only "does not throw", only a mock call count);
  - an expected value that makes sense only after reading the implementation —
    the test was written from the code, not from the design;
  - a claimed red observation for a test that is not in the diff, or one that
    could not have failed against the pre-change tree;
  - a rule the unit implements (a boundary, a rounding, a number, a branch)
    missing from the worker's BREAK CHECK, or listed there with a test that
    could not fail when that line breaks;
  - a new test neither BREAK CHECK nor the worker's details file names a break for, or one that would
    still pass with the named line broken — check the ones that expect
    something to be absent, gone or unchanged first;
  - High units: a rule, an order of outcomes, an edge value of a number or a
    setting, a failure midway or an overlap that THE DESIGN states or implies
    and the details file's «Правила» table does not have, or has without a
    test that proves it; a High unit with no table at all is one P1. Walk the
    design excerpts against the table, row by row — the diff alone does not
    show what is missing;
  - an existing assertion relaxed or deleted without the report saying the
    design changed;
  - something in the worker's details file that needed the orchestrator's
    decision — a step not run, a scenario skipped, a workaround, a doubt — and
    is missing from its NEEDS FROM ORCHESTRATOR and CONCERNS;
  - a quality bar loosened that the unit spec does not name: a lint, type or
    coverage threshold raised, a rule switched off, a file added to the
    legacy list, a suppression (`eslint-disable`, `# noqa`, `# type: ignore`,
    `@ts-expect-error`) with no reason on its line.
  Do not demand a failing assertion when the strategy was characterization-first
  (owes a captured baseline), smoke (owes a runtime check), or none.
  Test naming, structure, and fixture style are P2 at most.

CROSS-UNIT SUSPICION  (optional, does not affect the verdict)
  A doubt that only the whole plan could confirm — this diff might duplicate,
  contradict, or diverge from another unit's shape. Name it under OPEN so
  `code-review-full` inherits it instead of it being lost.

LARGE FILES     A diff or a plan over ~25,000 tokens is read in parts: the diff's
                `--stat` head first, then each file's hunks found by
                `grep -n "^diff --git"`; a plan's sections by `grep -n "^#"` —
                each with offset and limit, never the whole file at once.
```

### Low-batch variant

For a Low batch (SKILL.md Step 3), repeat per unit, in U-id order:

```
UNIT            U<n> — <goal sentence>
FILES THE UNIT WAS ALLOWED TO TOUCH
  <paths>
TEST SCENARIOS THE UNIT WAS GIVEN
  <one per line>
```

plus that unit's design excerpts, «Подход», «Проверка», and evidence
strategy. THE DIFF is the single `git show` file, sectioned by U-id. The
rest of the packet is shared; STACK REVIEW RULES names the union of the
batch's skills, each path once. The report carries one `VERDICT U<n> …` line
per U-id; every FINDINGS and SIGNAL line names its U-id by the finding's number (`U4-1`), counted for each unit apart.

A Low unit sent back is reviewed alone (SKILL.md → Low batch): the ordinary packet, THE DIFF = its commit and every fix
after it.

## The report

```
VERDICT           COMMIT | FIX_THEN_COMMIT | RETURN_TO_EXECUTOR | STOP
FINDINGS          one per line: U<n>-<i> | <sev> | <file:line> | <lens> | <what> | <fix> |
                  <the offending line quoted from THE DIFF>
                  new ones numbered on from FIRST NEW NUMBER, P2 and P3 too
RESOLUTION        from round 2, one line per number of RETURNED FINDINGS but the «Отклонено» ones:
                  U<n>-<i> resolved — <where in THE DIFF, the test that shows it> |
                  U<n>-<i> not resolved — <what is still wrong>
SIGNAL            none — or one line per signal:
                  NOT_FIXED | U<n>-<i> | <what of it still stands>
                  WRONG_APPROACH | U<n>-<i> | <the rule it cannot meet> → <the different solution, one sentence>
DISMISSED         findings ruled out, one line each, and which rule applied
LENSES            each fired lens: clean, or the finding ids it produced
OPEN              doubts about the design itself, or a cross-unit suspicion —
                  for the user or for `code-review-full`, not for the executor
DETAILS           the DETAILS FILE path if you wrote it, or none
```

Keep the report short — the orchestrator keeps every report of the run: the P0/P1 findings in full, each P2/P3
and each dismissal on one line, OPEN in full; the reasoning behind them, when it is worth keeping, goes to the DETAILS FILE.

Verdict rules the reviewer must follow:

- Any P0 or P1 forbids `COMMIT`.
- A P0/P1 without a quoted line that THE DIFF adds or changes is OPEN, not a
  finding. A problem in a context line this diff neither adds nor newly calls
  into is pre-existing: OPEN, never blocking. A missing scenario test is the
  one exception — quote the scenario line from TEST SCENARIOS instead.
- `FIX_THEN_COMMIT` only when every blocking finding is mechanical and the fix
  is fully stated in the report — otherwise `RETURN_TO_EXECUTOR`.
- `STOP` when a blocking finding cannot be fixed before someone decides what
  is right: the design or «Подход» is wrong, silent or contradicts itself. A
  file missing from the unit's list is not that, unless it is a contract
  document (SIGNAL → WRONG_APPROACH).
- A number «not resolved» in RESOLUTION is in FINDINGS too; one without a
  line counts as not checked.
- A `SIGNAL` goes with `RETURN_TO_EXECUTOR` only; a finding from RETURNED
  FINDINGS that still stands is never `FIX_THEN_COMMIT`: the stated fix has
  already failed once.
- Exactly one verdict, no hedging clause attached to it.

A lens that produced nothing still reports `clean`. Dropping it silently is
indistinguishable from never running it.
