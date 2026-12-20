# A unit sent back: who fixes it, and how

Read by `work` at Step 5.4 when a review says `RETURN_TO_EXECUTOR` or `FIX_THEN_COMMIT`, and whenever your own check
finds that a fix did not land. It is about code units only. When rounds stop is `pipeline` →
`references/convergence.md`; the ladder is `executor-catalog` → Escalation.

## Write the round down first

Append the round to `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/U<n>-returned.md`:

```
## Круг <k> — <verdict> · <SIGNAL line, or: сигнала нет>
<every blocking finding as the reviewer gave it: severity | file:line | what | the fix asked for | the quoted line>
Закрыто в этом круге: <findings of earlier rounds the review found fixed, or: —>
Сигнал снят: <which and why, when you dropped one (below); no line otherwise>
```

One file, because three readers need the same list: the executor who fixes, the next review (its `RETURNED FINDINGS` —
without it a finding that was not fixed looks like a new one, and nothing moves the unit up), and the stronger executor
if the unit goes up. It holds findings, never the executor's answers: the High risk pass reads it and is kept from
those on purpose. A fix after the unit's commit (a Low batch) goes on in the same file, and its re-review gets the file
too.

The file is outside git, so it stays on the machine that wrote it. A unit whose rounds show in the run report («круг <k>»
in «В работе») or in its Ревью cell, with no such file here, was reviewed on another machine: the next review runs as a
first one, with `RETURNED FINDINGS none`, and you say so to the user in a line — «История кругов U7 осталась на другой
машине, ревью идёт как первое».

## Who fixes

| The return | Who takes it |
|---|---|
| `FIX_THEN_COMMIT`, and each fix is an edit the finding states in full, an assertion given word for word too | `mechanical-worker`: the cheapest way to place a stated edit |
| `FIX_THEN_COMMIT`, but a fix needs a test thought up or a choice made | this is a `RETURN_TO_EXECUTOR`, record it as one: the same executor, continued (below), then the review again. Your own check confirms that a stated edit landed; a choice nobody has judged needs the reviewer |
| `RETURN_TO_EXECUTOR`, no signal | the same executor, continued |
| `NOT_FIXED` — a finding sent back once still stands | a fresh executor one tier up |
| no signal, but the round closed none of the findings sent back | the same as `NOT_FIXED`: the file above shows it whether or not the reviewer wrote it |
| `WRONG_APPROACH` — the solution has to be built differently | a fresh executor one tier up |
| your own check (Step 5.3) shows a returned finding is still there | the same as `NOT_FIXED`; after a `mechanical-worker` fix — the unit's own executor, continued: it is the tier above |

- **Check the signal before you act on it**, like the quoted line of a finding: `NOT_FIXED` names a finding that is in
  the file above; `WRONG_APPROACH` says what different solution is needed. One that does not is dropped, the finding
  itself stays and goes by the rest of the table; note it in «Сигнал снят» and in the run report. A wrong signal costs a
  dearer executor and a new reading of the whole unit.
- **Two passes disagree** (a High unit): one says `NOT_FIXED`, the other dismissed that finding on the executor's
  evidence, which the Risk pass never sees. The finding stays raised for the next round to settle (`code-review-unit` →
  Step 3), and that round comes before any fix: send it to the pass that raised it, the dismissal's reason quoted. It
  still stands — the signal counts; withdrawn — it is dismissed.
- **A finding closed in an earlier round and open again** is not `NOT_FIXED`: two fixes undo each other, and that is a
  stop (`convergence.md` → When to stop, 1). The «Закрыто» lines show it.
- **No tier above.** At `impl-critical` the premise check comes next, then two approaches or the question to the user
  (`convergence.md`, `references/two-approaches.md`). For `impl-ui` a fresh `impl-ui` is the tier up and the top one: a
  finding that survives there too is a stop by the same rules (3).

## The same executor, continued

It already knows the unit, the tests and why each line is there; a new one reads all of that again. Send the fix with
`SendMessage` to its agent id — the run report's «В работе» line keeps it until the unit's commit — after a line to the
user: «Возвращаю U7 тому же исполнителю (impl-medium): замечаний 2». The unit's progress row goes back to
`🔄 в работе`, and «В работе» reads `U7 → impl-medium (задача <id>), круг <k>`.

```
Round <k>: the review returned U<n>. Read <path of U<n>-returned.md>, the part «Круг <k>», and fix every finding in it.
Your packet still holds: the same files, rules and evidence — a finding about behaviour gets its test first, seen red,
and its line in BREAK CHECK.
Changed since your report: <files the session or another unit changed, a changed decision — or: nothing>.
A finding you can show to be wrong: leave the code and put what shows it under CONCERNS.
Report in the packet's fields for the whole unit as it stands now, and add the round to the same DETAILS FILE.
```

It is a dispatch like the first: Step 5 from 5.1, then the review of the whole unit again. Asking for a missing details
file (`references/run-hygiene.md`) also continues the agent but is not a round: no code changes, nothing is reviewed.

**In a parallel wave** the executor is still in its worktree, which stays until the unit's commit, so it fixes there and
the new patch comes home by `references/parallel-waves.md` → Bring the wave home.

**A new dispatch of the same executor instead**, when:
- `SendMessage` refuses or finds no such agent — another session or machine picked the run up, or the user stopped it;
- its worktree is gone, or the unit is already committed and the fix comes from a later review;
- its last completion notice shows more than 200,000 `subagent_tokens`: after five idle minutes a continued agent pays
  for its whole conversation again, and half the reviews take longer. Above that size it costs more than a new one
  (`executor-catalog` → `references/model-economics.md` → A fix: continue or start again).

A compaction of this session is not on the list: the agent's conversation is kept apart from yours and can be continued.

## A fresh executor one tier up

A new `Agent` call by the Dispatch contract: the unit's full packet with `PREVIOUS ATTEMPT` filled — the path of
`U<n>-returned.md`, the last report, its details file, the signal. The line to the user says why: «U7 — на ступень выше:
impl-medium → impl-hard, замечание осталось после правки: <what, in plain words>» or «…, нужно другое решение: <what>».

- A file the named solution needs and the unit does not list: first look for it in the `Файлы` of the units in progress
  right now — dispatched and not committed, as in a wave. Two such units never change one file at once
  (`references/parallel-waves.md` → Parallel only when), so when one of them has it, this unit waits for that one's
  commit, its own changes kept as a patch out of the main tree meanwhile (there → Bring the wave home). A unit not yet
  started may list the file too: it comes to it after this one's commit, nothing to wait for. Then the file goes into
  the packet's list and into the run report in a line — the plan mis-listed it, as with a `BLOCKED` on a missing file
  (Step 6).
- The review says the unit's «Образец» led the wrong way: write it into `PREVIOUS ATTEMPT` — which part does not fit and
  why. The executor still gets `PATTERN TO MIRROR` as the plan has it, and without that line it would copy the same
  mistake again; what the line changes is in the packet (`executor-catalog` → `references/worker-prompt.md`).
- The tree keeps the attempt: the stronger executor decides what of it stays. Phase — `implementation`, the tests that
  were seen red are kept; only a finding about the tests themselves starts at `tests-only`.
- **A unit of a wave** goes up in the main tree, where its patch is already applied for the review: `WORKTREE none`.
  The units behind it wait, as they do for any unit being brought home.
- Record it: the executor cell of the progress row («эскалация → impl-hard») and the run report's «Эскалация» —
  `from impl-medium: NOT_FIXED — <the finding>`. `reflect` counts from there whether going up paid.
