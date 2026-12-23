# The progress file

Read this before creating the progress file (Step 1), when a unit lands
(Step 5.5), and at the close (Step 7). The other stages' progress files
share its shape; which stages keep one is in `pipeline` →
`references/progress-files.md`.

The user follows the run in `documentation/plans/<version>/progress.md`, next
to the plan. It is a view of git, never a source of truth: the `Plan-Unit:`
trailers decide what is done, and a row that disagrees with them is corrected
from git. It is written in Russian. It is not a contract document: no version,
no changelog, no `sources:`.

## The run

````markdown
# Прогресс выполнения плана — итерация <version>

```text
████████████████████████████████████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 40%
```

Сделано: 8 из 20

| U | Цель | Исполнитель | Статус | Ревью |
|---|---|---|---|---|
| U1 | <goal from the plan> | impl-lite | ✅ готово | принято с первого ревью (COMMIT) |
| U2 | … | impl-medium | ✅ готово | исправлено после ревью (FIX_THEN_COMMIT: <что>) |
| U3 | … | impl-medium | ⛔ остановлено: <one-line reason> | — |
| U4 | … | impl-hard | ⏳ ждёт | — |

Состояние: <what runs now> · финальное ревью <не запускалось | verdict of code-review-full> · BASE `<sha>` · обновлено …
````

Statuses: `⏳ ждёт`, `🔄 в работе`, `🔍 ревью`, `✅ готово`,
`⛔ остановлено: <причина>`, `⏭ пропущено: вне объёма прогона`. Escalations add `(эскалация → impl-critical)` to the
executor cell. **The Ревью cell says the outcome in words, the verdict code
in brackets after them** — the user reads the words, `reflect`'s
`measure.py` reads the code:

- `принято с первого ревью (COMMIT)`;
- `исправлено после ревью (FIX_THEN_COMMIT: <что>)`;
- `принято после двух кругов (review-hard ×2: COMMIT)`, `переделано
  (RETURN_TO_EXECUTOR ×2 → COMMIT)`;
- a fix after the final review: `исправлено в F1 · <sha>`.

Never the code alone: a column of `COMMIT` and `FIX_THEN_COMMIT (текст
ошибки) → исправлено` told the user nothing.

The state line, as in every progress file (`pipeline` →
`references/progress-files.md` → The form of every file), starts «Состояние:» and names
what runs now (`U4 у impl-hard, U5 на ревью`), the final review's verdict
path, and the base commit. Its time is stamped by `progress_set.py` and
`progress_link.py`, never typed: a new state line is written «обновлено …»
and the first script call puts the time there.

When a decision changes during the run (`pipeline` →
`references/decision-changes.md`), a section «Изменённые решения» appears
under the table, one line per change, written before the documents are
edited and completed with the commit once they land:

```markdown
## Изменённые решения

- Повторная оплата: «409 PAYMENT_DUPLICATE» → «200 с прежним результатом» · решил пользователь (U6 `BLOCKED`) · OpenAPI `payOrder`, сценарии `payments` · `d03b2e1` · U4 переделан
```

Create it before the first dispatch from the unit map and `plan_state.py`
(`work` → Step 1): a unit with its `Plan-Unit:` trailer `✅ готово`, every
other unit in scope `⏳ ждёт` — the same on a resumed run and on a second run
in the same iteration. Then post the progress line before the first dispatch,
and again after every commit and every stop (`references/run-state.md`, the
progress line from `progress_link.py`, never a hand-written link). No unit's
commit carries it — the reports commit before `push_branch.py` carries it, at the run's stops and close —
and git keeps the record through the `Plan-Unit:` trailers too. A
pre-existing progress file from another run of the same plan is overwritten,
not appended to.

A unit marked done from git alone, with no record of its review left, gets
«итог ревью не сохранился» in «Ревью», never a guess or «—»: `reflect`'s
`measure.py` counts it apart and leaves it out of the share accepted at the
first review.

## Writing the file

The user watches the page beside the file, `progress.html`, and the plugin's
`PostToolUse` hook rebuilds that page only after an **Edit** or **Write** of
the file. Change the table rows and the text of the state line with **Edit** —
one call per row or line that changes — and leave the bar, the count and the
time to the scripts (below). Use **Write** only to create it or rebuild it on
a resumed run. Never
write it from the shell (`python`, `sed`, `cat >`, a heredoc, a script): the
hook does not fire, so the file on disk changes but the page keeps showing
the old version.

Change it the moment a status changes, not in a batch at the commit:
`🔄 в работе` when the unit is dispatched (with its executor), `🔍 ревью`
when `code-review-unit` starts, `✅ готово` right after the unit's commit
lands; after a change that moves the count, run `progress_set.py` (below). A committed unit
reworked again (a later review's fix, a changed decision) goes back to
`🔍 ревью: правка после коммита <sha>` while that fix is made and reviewed,
and to `✅ готово` with its new commit; the bar drops by one meanwhile. The
user once asked why unit 41 was under review while the page called it done.
The bar, the «N из M» of the count line and the «обновлено» time are set by
`python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/progress_set.py" documentation/plans/<version>/progress.md <done> <total>`
(the fixes section: add `--section "## Исправления по финальному ревью"`), never by
copying the bar into an Edit. A
resumed run resets any in-between status from git (no `Plan-Unit:` trailer →
`⏳ ждёт`).

## The progress bar

Every progress view in the pipeline has the same shape: the title, then
right under it the bar alone in a ```` ```text ```` block, then the count on
its own line — «Сделано: N из M» for the plan, «Исправлено: N из M» for the
fixes section, «Проверено: N из M · успешно … · не прошли … · заблокировано … · не автоматизированы …» for the
user-test run, whose main bar shows the share of cases that pass — then the table:

````markdown
# Прогресс выполнения плана — итерация 1.1.0

```text
████████████████████████████████████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 40%
```

Сделано: 8 из 20
````

The bar is a hundred cells, one per percent — `█` for done, `░` for the
rest — then the percent. The code block keeps it on one monospace line in
the Markdown instead of wrapping into the prose around it; the page draws it
as a bar. Every unit
weighs the same, whatever its grade or size: percent = ⌊done × 100 /
total⌋, rounded down so the bar never shows 100% before the last unit
lands, and the filled cells equal the percent. Done means `✅ готово`
(units out of the run's scope do not count). After an Edit of a row,
`progress_set.py` brings the bar and the count after it; the line under the
table carries the run's state and the update time. The fixes section has its own bar, in the same
shape, over its blocking findings (`✅ готово` of the rows that block).

## The e2e section

A browser suite in Step 7 (the критерии готовности) runs for an hour or more;
the user follows it in the same file. **Run it through `run_check.py`** (`run_check.py e2e -- npx playwright
test --project=chromium …`): in a project with an open iteration it counts the suite (`--list`), adds the section with nothing
checked yet, and keeps it current every minute from the streamed log through
`pipeline/scripts/progress_e2e.py` — one of the four scripts allowed to write a progress file outside Edit/Write
(`pipeline` → `references/progress-keeping.md` → How), since hundreds of tests cannot be followed one Edit at a
time — with a last pass at the end. Post the progress line when it
starts. The project is always named, in the counting too: the config has one per promised browser, and without it the
suite and its total are that many times bigger (which one — `playwright-cli` → `references/test-config.md` → Browsers).
By hand, outside `run_check`, the same takes three commands:

```bash
npx playwright test --project=chromium --list | tail -1   # «Total: 616 tests in 28 files» → --total
npx playwright test --project=chromium --reporter=list > "$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/e2e.log" 2>&1   # in the background
python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/progress_e2e.py" <that log> documentation/plans/<version>/progress.md \
  --total 616 --stand "<режим входа · образы · стенд>"   # every minute or two; once more with --done
```

````markdown
## e2e

```text
████████████████████████████████████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 40%
```

Проверено: 250 из 616 · успешно 247 · не прошли 2 · пропущено 1

| Файл | Успешно | Не прошли | Пропущено | Статус |
|---|---|---|---|---|
| `e2e/booking.spec.ts` | 31 | 0 | 0 | ✅ прошёл |
| `e2e/admin.spec.ts` | 12 | 2 | 1 | ⛔ есть падения |

Состояние: прогон идёт · стенд: e2e-стенд, вход по паролю, образы из текущего кода · обновлено 2026-10-23 19:20
````

The bar is the share of the suite that passed; a retried test counts once, by
its last result. The progress line after the suite carries its numbers
(`--count "e2e: 610 из 616 успешно"`). Read the script's last line against
Playwright's own summary at the end: a mismatch means the log format changed —
say so and fill the section from the summary.

## Fixes after the final review

When `code-review-full` returns anything but `PASS`, the fixes are planned in
the file **before the first fix is dispatched**, so the user can follow them
the same way as the units, and the progress line goes to the chat again
before the first fix (`work` → Step 7). Add this section under the units table with **Edit**,
without its bar and count line, then let `progress_set.py … <done> <blocking findings> --section
"## Исправления по финальному ревью" --create --label Исправлено` put them in — an Edit that carries a bar is
refused. Set the «финальное ревью» part of the «Состояние:» line to the verdict:

````markdown
## Исправления по финальному ревью

```text
░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 0%
```

Исправлено: 0 из 2

| F | Замечание | Важность | Юнит | Исполнитель | Статус | Ревью |
|---|---|---|---|---|---|---|
| F1 | лимит вместимости проверяется в сценарии, а не в сущности (BR-5) | P1 | U2 | impl-medium | ⏳ ждёт | — |
| F2 | старый валидатор вместимости остался в HTTP-адаптере | P1 | RF1 (U2, U5) | mechanical-worker | ⏳ ждёт | — |
| F3 | имя `roomCap` против `capacity` | P2 | — | — | ⏭ пропущено: в отчёт, не блокирует | — |

Состояние: вердикт RETURN_TO_UNIT · замечаний 3 (P1 — 2, P2 — 1) · повторное ревью: ждёт · обновлено …
````

- **One row per finding**, in the review's order, with its severity. A
  blocking finding (P0/P1) names who fixes it: the unit it re-opens
  (`RETURN_TO_UNIT` — that unit's own implementer, with a `SIGNAL` a fresh one a tier up) or a follow-up `RF<n>` for
  a fix that spans units or a mechanical `FIX_THEN_CLOSE` item
  (`mechanical-worker`), with the units it touches in brackets; its commit
  trailer is `Plan-Unit: <version>/review-fix-<n>`. A P2/P3
  finding is `⏭ пропущено: в отчёт, не блокирует` and goes to the run report.
- **Statuses** as for units: `⏳ ждёт` → `🔄 в работе` → `✅ готово`
  (commit sha in the Ревью cell once the fix passed the checks; the round's
  re-review is its review, on the line under the table), or
  `⛔ остановлено: <причина>`.
- **The units table follows:** a re-opened unit's row reads
  `🔁 возвращено: F1` while it is open and `✅ готово: исправлено в F1` once its fix
  commit lands; a follow-up gets its own `RF<n>` row at the bottom of the
  units table.
- **Each fix updates its rows when its commit lands** (both tables, with
  Edit), then `progress_set.py --section` sets the section's bar, count and
  time, like a unit's.
- **The re-reviews** (`code-review-full` over each round's fix commits, until
  `PASS`): each round's verdict goes to «повторное ревью:» on the line under
  the fixes table («круг 2: закрыто 2, осталось 1»), and the «Состояние:»
  line of the file shows the path («финальное ревью RETURN_TO_UNIT → исправлено → RETURN_TO_UNIT
  → исправлено → PASS»). New findings of a round are added under the same
  table as `F4`, `F5`… When progress stops (`pipeline` →
  `references/convergence.md`): «Повторное ревью: <verdict> → остановлено,
  решает пользователь», the open rows `⛔ остановлено: ждёт решения`.
