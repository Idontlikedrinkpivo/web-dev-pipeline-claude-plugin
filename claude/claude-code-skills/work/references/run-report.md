# Run report

Read at Step 1, when the file is started, and at Step 7, before the report is finished: its shape, filled for
one run. The file is `documentation/plans/<version>/run-report.md`, committed with the rest of `plans/<version>/`
before `push_branch.py` («chore: отчёты итерации <version>»), never by a unit (`references/run-state.md`); a chat change adds its line «chat-<n> · база … · файлы: … · ревью: … · тесты: …» in its own commit, and in a small iteration the file holds these lines and the build's (`references/close.md` → The build that is checked), nothing else; the review files it links stay in `pipeline-work/`. A
second run in the same iteration (units appended to the plan) adds its own section, «прогон 2», under its own
BASE; the first run's section stays above it.

```markdown
## Отчёт о прогоне — <plan path> · прогон <n>

**Base** — `BASE` recorded at Step 1: the start of this run's diff (`BASE...HEAD`) for Step 7. Which units are
done is never read from it — the trailers on the whole iteration branch decide (`plan_state.py`).
**Прогресс** — `<сделано> из <всего>`, the same numbers as the progress line.
**В работе** — each dispatch still out, `U7 → impl-medium (задача <id>)`, written before the `Agent` call, the id
added as soon as the call gives it. The executor returned — add «вернулся, ревью»; the line is cleared at the unit's
commit, because a fix continues the same agent by this id (`references/fix-rounds.md`). «нет» when no unit is in
flight. After a compaction a unit without «вернулся» is waited for, one with it goes on from its review — a recorded
verdict is carried out once, an unrecorded one means that round's review again (`references/run-state.md`); neither is
dispatched from the start.
**Сборка** — the candidate built after `PASS`, the line of `python3 scripts/candidate.py line`, or «Кандидат не собран: <причина>»
(`references/close.md` → The build that is checked).
**Low-партии** — each Low batch reviewed: its units and the review's file, `U3, U4 → <the review's details
file, or its verdict when it wrote none>`,
written right after the batch's verdicts land; «нет» until the first batch. A Low unit reviewed on its own is listed the
same way. `plan_state.py` reads this line, so keep the form: a unit counts as reviewed only right before an arrow, and a line in
another form is rewritten into this one. The next batch
takes every committed Low unit not listed here (Step 3).

| U | Статус | Исполнитель | Эскалация | Коммит |
|---|---|---|---|---|

**Decisions** — per unit, the worker's `DECISIONS` lines; the source for
`FROM DEPENDENCIES` in every dependent unit's packet.
**Изменённые решения** — each decision that changed during the run
(`pipeline` → `references/decision-changes.md`): было → стало, who decided,
the documents fixed, the docs commit, the units re-done after it; or «нет».
**Проверка** — what was run plan-wide and what it returned.
**Evidence** — per unit: the strategy used, and whether the red was witnessed
by the orchestrator (two-phase) or taken from the worker's report. A unit
committed on a reported red is a weaker claim than one committed on a witnessed
one, and the report should not blur them.
**Правила стека** — only when the review of a stack of this run had no «The reviewer checks» to read (the packet's
`STACK REVIEW RULES` was `none` for it): which stack, and what the review went by instead.
**Grade corrections** — units whose real difficulty did not match the plan's
grade, with the signal the cascade missed. This is the feedback that keeps
`complexity.md` calibrated for this project.
**Out of scope** — problems workers reported and nobody fixed.
**Cross-unit watch** — `OPEN` suspicions carried up from per-unit reviews, for
`code-review-full` to resolve at Step 7.
**Не блокирует** — per unit, every finding recorded and sent to nobody (P2, P3, dropped after a check), with its number:
the next review packet takes its `ALREADY RECORDED` from here, and its `FIRST NEW NUMBER` from here and
`U<n>-returned.md` together (the returned ones are numbered there); a compaction does not lose them.
**Здоровье кода** — the table of `references/health.md`: each measure at BASE and HEAD, and the simplifier's
commit with its `Plan-Unit: <version>/health-<n>` trailer, or «упрощение не понадобилось».
**Open** — units not attempted, and why.
**Решено без вас** — the documents' questions this run settled itself, each marked `Решено: <где>` (`pipeline` →
`references/decision-changes.md` → Questions addressed to a stage), or «нет».
**Lib docs** — which libraries Step 2b fetched (id + pinned version), or why
it wrote `none`.
**Ревью всего прогона** — `code-review-full`'s verdict and findings from Step 7.
```

A filled excerpt, for calibration — match its density, not its domain:

```markdown
**Base** — `a41c9e2`
**Прогресс** — `3 из 12`
**В работе** — U7 → impl-medium (задача a3f9)
**Low-партии** — U4 → `pipeline-work/2.1.4/low-batch-1-review.md`

| U | Статус | Исполнитель | Эскалация | Коммит |
|---|---|---|---|---|
| U3 | committed | mechanical-worker | — | `5b0d7f1` |
| U4 | committed | impl-lite | — | `c81e3a9` |
| U6 | committed | impl-critical | from impl-hard: `HARDER_THAN_EXPECTED` — два вебхука на одну оплату гоняются, нужна блокировка строки | `9e22c40` |

**Decisions** — U6: ключ идемпотентности `payment_intent_id`, unique в `payments.idempotency_key`; повтор возвращает сохранённый результат.
**Изменённые решения** — повторная оплата: было «409 PAYMENT_DUPLICATE» → стало «200 с прежним результатом» · решил пользователь на `BLOCKED` U6 · OpenAPI `payOrder`, сценарии `payments` · `d03b2e1` · U4 переделан коммитом `7a1f9c0`.
**Evidence** — U4: test-first, red из отчёта worker (2 падения в `order.test.ts`). U6: test-first, red witnessed в `PHASE tests-only` (4 падения в `pay-webhook.test.ts`).
**Grade corrections** — U6: каскад не учёл конкурентный внешний ретрай провайдера (signal 6); High верно, но без `impl-critical` не хватило.
**Cross-unit watch** — U4: `OrderStatus` в U4 — строковый union, в U2 — enum; сверить в Step 7.
```
