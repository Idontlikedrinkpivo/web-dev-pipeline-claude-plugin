# A unit sent back: who fixes it, and how

Read by `work` at Step 5.4 when a review says `RETURN_TO_EXECUTOR` or `FIX_THEN_COMMIT`, and whenever your own check
finds that a fix did not land. It is about code units only. When rounds stop is `pipeline` →
`references/convergence.md`; the ladder is `executor-catalog` → Escalation.

## Write the round down first

Append the round to `documentation/plans/<version>/U<n>-returned.md`:

```
## Круг <k> — <verdict> · <SIGNAL line, or: сигнала нет>
<every blocking finding as the reviewer gave it: U<n>-<i> | severity | file:line | what | the fix asked for | the quoted line>
Закрыто в этом круге: <the numbers the review's RESOLUTION calls resolved, each with its «where», or: —>
Отклонено: U<n>-<i> — проверка сессии: <команда или файл:строка; a line per finding you dropped, none — no line>
Сигнал снят: <which and why, when you dropped one (below); no line otherwise>
```

The number is the finding's name for all rounds: the code moves, so its line does not say whether it is the same one.
They run on through the unit's rounds, and one that still stands keeps its own. RESOLUTION answers for every number
returned before, those under «Отклонено» aside; one it leaves out is not closed — ask the reviewer for it. Findings from before the numbers get theirs, in
order, before the next review.

One file, because three readers need the same list: the executor who fixes, the next review (its `RETURNED FINDINGS` —
without it a finding that was not fixed looks like a new one, and nothing moves the unit up), and the stronger executor
if the unit goes up. It holds findings and what you checked yourself, never the executor's answers: the High risk pass
reads it and is kept from those on purpose. So an «Отклонено» line gives the command you ran or the line you read, which
that reviewer can repeat; a finding dropped on the executor's word alone has no such line — check it first, and only then
drop it. A fix after the unit's commit (a Low batch) goes on in the same file, and its re-review gets the file
too.

The file goes to git with the iteration's reports, never with the unit's commit (`references/run-state.md`), and from
there to GitHub: a finding about a password or a key names the place, and the value in the quoted line is `***`
(`push_branch.py` refuses to send one that is not, exit 3). In a
wave you write it in the main tree and the executor reads it there, by the absolute path you give: its worktree holds
only what was committed when it was made.

**No such file, though the rounds show** — «круг <k>» in «В работе», or the unit's Ревью cell. Look for the history before
the next review, in this order:

1. `git fetch`, then the file on the iteration's branch: `git show origin/iteration/<version>:documentation/plans/<version>/U<n>-returned.md`.
2. The place it had before this rule, on the machine that ran the rounds:
   `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/` — copy it into `plans/<version>/`.
3. The run report's and the note's lines about the unit («Открытые замечания и что пробовали»): write the findings they
   name into a new file, with «восстановлено по отчёту прогона» in its heading.
4. Ask the user to send it from the first computer — not in a run left to go on alone, where nobody answers:

   ```text
   **Вопрос 1 из 1. Пришлёте замечания к задаче с первого компьютера?**

   Задачу <U7 (отмена брони)> уже проверяли на другом компьютере, а список найденного сюда не пришёл. Без него проверка
   начнётся с нуля и может не заметить, что старое замечание так и не исправлено.

     A. Да — напишу там «стоп»: чат сохранит и отправит отчёты, здесь скажу «готово». (рекомендую)
     B. Нет, проверяйте заново.

   Рекомендую A: это одна команда на том компьютере, и найденное не придётся искать второй раз.

   Ответьте сообщением: буква или свой текст.
   ```

Only when none of them gives it does the next review run as a first one, with `RETURNED FINDINGS none`, and you say so to
the user in a line — «История кругов U7 осталась на другой машине, ревью идёт как первое».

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

- **Check the signal before you act on it**, like the quoted line of a finding: `NOT_FIXED` names a number that is in
  the file above; `WRONG_APPROACH` says what different solution is needed. One that does not is dropped, the finding
  itself stays and goes by the rest of the table; note it in «Сигнал снят» and in the run report. A wrong signal costs a
  dearer executor and a new reading of the whole unit.
- **Two passes disagree** (a High unit): one says `NOT_FIXED`, the other dismissed that finding on the executor's
  evidence, which the Risk pass never sees. The finding stays raised for the next round to settle (`code-review-unit` →
  Step 3), and that round comes before any fix: send it to the pass that raised it, the dismissal's reason quoted. It
  still stands — the signal counts; withdrawn — it is dismissed.
- **A finding closed in an earlier round and open again** is not `NOT_FIXED`: two fixes undo each other, and that is a
  stop (`convergence.md` → When to stop, 1): RESOLUTION calls «not resolved» a number that stands in a «Закрыто» line.
- **No tier above.** At `impl-critical` the premise check comes next, then two approaches or the question to the user
  (`convergence.md`, `references/two-approaches.md`). For `impl-ui` a fresh `impl-ui` is the tier up and the top one: a
  finding that survives there too is a stop by the same rules (3).

## The same executor, continued

It already knows the unit, the tests and why each line is there; a new one reads all of that again. Send the fix with
`SendMessage` to its agent id — the run report's «В работе» line keeps it until the unit's commit — after a line to the
user: «Возвращаю U7 тому же исполнителю (impl-medium): замечаний 2». The unit's progress row goes back to
`🔄 в работе`, and «В работе» reads `U7 → impl-medium (задача <id>), круг <k>, r<the number of its new details file>`.

```
Round <k>: the review returned U<n>. Read <path of U<n>-returned.md>, the part «Круг <k>», and fix every finding in it.
Your packet still holds: the same files, rules and evidence — a finding about behaviour gets its test first, seen red,
and its line in BREAK CHECK.
Changed since your report: <files the session or another unit changed, a changed decision — or: nothing>.
A finding you can show to be wrong: leave the code and put what shows it under CONCERNS, by its number.
Report in the packet's fields for the whole unit as it stands now.
DETAILS FILE, a new one: <the packet's folder>/U<n>-r<the next number>-details.md. The earlier ones stay as they are.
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
`U<n>-returned.md`, the last report, the details files of every round, the signal. The line to the user says why: «U7 — на ступень выше:
impl-medium → impl-hard, замечание осталось после правки: <what, in plain words>» or «…, нужно другое решение: <what>».

- A file the named solution needs and the unit does not list: first look for it in the `Файлы` of the units in progress
  right now — dispatched and not committed, as in a wave. Two such units never change one file at once
  (`references/parallel-waves.md` → Parallel only when), so when one of them has it, this unit waits for that one's
  commit, its own changes kept out of the main tree meanwhile (`pipeline/scripts/save_patch.py`: `save --local`
  and `undo`, `restore` after that commit). A unit not yet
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
