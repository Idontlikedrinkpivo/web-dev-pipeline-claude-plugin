---
name: code-review-unit
description: >-
  Internal step of work: reviews one plan unit's diff before its commit. Whole run: code-review-full; a PR:
  /code-review.
---

# Unit Review

One unit, one diff, one verdict, before the commit. The reviewed question is
narrow on purpose: **does this diff do what its unit spec said, and nothing
else?**

Per-unit review has an economics problem a PR review does not: it runs dozens
of times per plan. So the roster is sized by the unit's complexity grade, the
lenses are sections of one reviewer prompt rather than a fanned-out roster, and
a grade-0 unit gets no dispatch at all. A review that costs more than the unit
it reviews will get switched off, and then nothing is reviewed.

This is the first of two review layers. This skill cannot see the plan as a
whole — no memory of sibling units, no cross-unit view — by design, so it
cannot catch two units drifting apart or an aggregate invariant that needed
several units together. That is `code-review-full`'s job, once, at the end of
the run: a cross-unit suspicion goes into the report's `OPEN` line, not into a
judgment made from inside one unit's packet.

## Not this skill's job

| Not here | Owner |
|---|---|
| Whole-plan review after the run — cross-unit drift, aggregate coverage, критерии готовности | `code-review-full` |
| Whole-branch or PR review outside this pipeline | Claude Code's built-in `/code-review` |
| Security beyond this unit's diff — enforcement that spans units, or a hole in code this unit never touched | `code-review-full`'s security lens, which holds the whole run's diff at once |
| Whether the design decision was right | the design documents — and the user |
| Applying the fix | the unit's executor, per `work` |
| Grading the unit, choosing its executor | `plan` · `executor-catalog` |

## Inputs

| Input | Required | Notes |
|---|---|---|
| Unit spec | **yes** | the `### U<n>.` block: Цель, Документы, Файлы, Подход, Тестовые сценарии, Проверка, Сложность |
| Stack review rules | **yes** | the absolute path of each stack skill `work/references/stack-skills.md` picks for the unit's files and lists in its «Sections by subject» (a screen's `frontend` and `web-design-guidelines` are not there: they have no such section), and the dates and browsers paths `stack-skills.md` → Dates and browsers in the review gives, into the packet's `STACK REVIEW RULES`; the reviewer reads those files itself (of a skill and of `stack-go.md`, «The reviewer checks»). Not retold and not narrowed to what seems to matter here: a reviewer sees only the rules it was given, so one left out of a summary is never checked, and nobody learns of it. `none` only when neither gives a path. Go has no skill: its lines are named in `stack-skills.md` → Go |
| The diff | **yes** | a file path under `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/`, built as Step 1 says (a Low batch from commits, Step 3) — not pasted: pasted text stays in the orchestrator's context for the whole run |
| Cited design excerpts | **yes** | the sections named in `Документы`, pasted, not linked — resolved under `documentation/` (`scenarios/orders` is the group's document under `architecture/scenarios/orders/`, `api` is `api/openapi.yaml`) |
| Worker report | when there was one | `TESTS`, `RED OBSERVED`, `BREAK CHECK`, `CONCERNS`, `OUT OF SCOPE`; the path of its details file, from round 2 of every round's; on a High unit the «Правила» table there |
| Returned findings | from round 2 | the path of the unit's `U<n>-returned.md` (`work/references/fix-rounds.md`) into the packet's `RETURNED FINDINGS`, the Risk pass too: only with it can the reviewer see that a finding was not fixed |
| Prior findings this run | when any | recorded and sent to nobody (P2, P3, dismissed, `OPEN`), with its number when it has one, so a known issue is not raised twice |

Without the unit spec this is not a unit review — it is a generic diff read,
and it will invent expectations the plan never set. Say so and stop.

## Workflow

### Step 1. Bound the diff

`git add -N <unit «Файлы»>` first — `git diff HEAD` omits untracked files
otherwise; the orchestrator commits per unit, so uncommitted work *is* this
unit's work. The diff itself goes into one file under `pipeline-work/<version>/`
(`git diff HEAD --stat`, then `git diff HEAD -U10`; `work` Step 5.4 has
usually written it already; a `fix/` branch's is written by `plan_state.py --review`, the whole
branch in it — `work/references/chat-change.md`, step 4), and the reviewer is the one who reads it. Bound
it here from the paths alone, without reading the diff into this session: a second read
only fills the orchestrator's context for the rest of the run (a grade-0
unit is the exception — this session's own check is its review). The paths are compared with the unit's `Файлы` by

```bash
python3 "${CLAUDE_SKILL_DIR}/../work/scripts/plan_state.py" documentation/plans/<version>/plan.md --files U<n>
```

(`--also <path>` for each file the run report's «Поправка «Файлов»» added). Take the output `work` Step 5.1 has just
got when nothing changed since. New files are in it, marked by `add -N` or not. A change with no unit in a plan (a hotfix)
is compared by eye, `git status --porcelain` against the files agreed for it; on a `fix/` branch `--review` names the rest
as `left`.

- **inside `Файлы`** — reviewed normally.
- **`outside`** — first whose file it is (`work` Step 5.1). Somebody else's — a neighbour unit's, another session's, the
  user's — is no finding and stays untouched, out of the diff too (`git diff HEAD … -- . ':(exclude)<path>'`). The executor's own is a scope breach: report it as its own
  finding, at P1 minimum, and review the change on its merits too, since it may be necessary work the plan mis-scoped.
- **`untouched`** — the unit may be incomplete. Check against the
  goal before assuming it.

### Step 2. Select lenses

Always: **spec fidelity**. Then add only what the diff actually touched:

| Lens | Fires when | Asks |
|---|---|---|
| **Spec fidelity** | always | does the diff implement the cited design, all of it, and only it? |
| **Test adequacy** | the unit is behavior-bearing | does each named scenario exist, assert the outcome rather than which method was called, and would it fail if the behavior broke — no earlier test deleted or loosened, no shared helper copied into the file, no test reading a stylesheet or source file — and did the report's evidence strategy actually happen? |
| **Invariant placement** | the unit enforces a quoted invariant row | is the rule in the owner the design named, refusing the illegal case — not re-derived in a use case, controller, or validator? |
| **Rule repeated** | the diff writes a condition, a status list, a pattern or a message that a domain invariant row, a shared module or another layer already holds — or a mechanism the foundation gives one helper (cleanup after a failure, a journal snapshot, a shared step) | is the rule taken from its one home (a domain constant, a shared value object, what the server sends) — or copied, so the two will drift? A copy across layers (SQL, the frontend) without a stated source is a P1 |
| **Silent failure** | the diff touches error handling: `catch`, a fallback value, an adapter call to storage, a queue or an external service | is every failure named, its cause kept, and one log line written where the user sees a generic answer? An empty `catch`, a cause dropped, a failure turned into success is a P1 |
| **Boundary** | the diff adds an import across a ring, or touches a port | do dependencies still point inward; does the adapter's shape stay out of the domain? |
| **Contract** | the diff touches HTTP, schema, or a published type | status and error mapping, nullability, migration reversibility, backward compatibility for existing callers — a new enum value in a response: does every client that reads the field handle a value it does not know (`zod-skill` → Schema evolution and tests)?; a released migration file in `documentation/db/migrations/` (main or a `v*` tag has it) is never edited — a schema change is the next numbered file; one not released yet is corrected in place, so its edit is no finding |
| **UI** | an `impl-ui` unit: its `Документы` cite a screen spec, or the `🎨 Tokens` page (a theme unit) | do elements, states and response outcomes match the screen spec rows, and texts the frame's «Тексты» table; does the screen follow the frame; does it keep the `ux-patterns` rules for the spec's **Тип продукта**, Section 8 for code and Section 9 for texts; does the diff pass `web-design-guidelines` (its `scripts/flag_antipatterns.py` run on the diff's files first, each line confirmed in the code); does the worker report's SCREEN CHECK go through «Проверка экрана перед сдачей», with a line and a screenshot for each size and action (open the ones the diff or the line makes doubtful); for a theme unit — every Figma variable has its theme variable, contrast holds in each theme (UX-7, UX-62), fonts load with the `cyrillic` subset (UX-59), no screen keeps a hardcoded colour, radius or shadow (UX-1). Each finding starts with the `UX-<n>` it breaks (`UX-61 — transition: all`). The reviewer reads both skills by path, `ux-patterns/SKILL.md` and `web-design-guidelines/SKILL.md` under the packet's `SKILLS ROOT`; the orchestrator pastes only the product type into the design block |
| **Dates** | the diff stores, computes, sends or shows a date or a time that means something to the user (not a log line's stamp) | does every layer the diff touches keep the kind, the clock and the day boundaries the design names, and the rules for the code (`srs-writer` → `references/dates-and-times.md` → Rules for the code)? A day turned into midnight UTC, a format with no zone, «сегодня» counted on the server's own clock is a P1. The orchestrator pastes the SRS Glossary row or BR that decides it into the design block; a date the design gives no clock is `OPEN` |
| **Risk** | grade High, or the unit hit the risk floor (auth, money, migration over live rows, secrets), or the diff has an insert-or-update or a conflict branch | does a conflict branch apply every rule of the main path or refuse? what does a hostile or unlucky caller get: missing authorization, non-idempotent retry, partial write, leaked field, race — and is each guard against a double action (lock, conditional update, unique or idempotency key) proven by a test of two overlapping calls on separate connections? A guard without one is a finding. Is a use case that pays, books or sends outside rerun after a conflict only with a key made before the rerun helper (`work/references/data-rules.md` → rule 2)? |
| **Stack rules** | the packet's `STACK REVIEW RULES` is not `none` | does the diff keep each rule its stack skills hand the reviewer — what the linter cannot see (a cursor taken unchecked, a commit before the response, `MagicMock` for an `AsyncSession`, a generated migration)? A broken rule that changes behavior, data or security is a P1; one about form only is a P2 |

A lens that does not fire is not mentioned in the report. Silence is the
correct output for an absent surface.

### Step 3. Dispatch by grade

Resolve reviewers through `executor-catalog` and dispatch each under that
file's Dispatch contract (read the section with the row): the grade's row,
no question to the user. The lenses go into
**one** reviewer packet, built from
`references/reviewer-prompt.md`. The grade decides the roster — never review a
Low unit at High cost, or skip a Mid unit because the diff "looks fine":

| Grade | Review |
|---|---|
| **0** | no dispatch — the orchestrator's own diff-vs-`Файлы` check is the review. A mechanical diff has no judgment to second-guess. |
| **Low** | no per-unit dispatch. Accumulate the units and run one `review-medium` pass over the batch at the next wave boundary — `work` Step 3 calls it there (see Low batch below). |
| **Mid** | one `review-medium` carrying the fired lenses. |
| **High** | one `review-hard` carrying the fired lenses, plus a second `review-hard` dispatch with LENSES TO APPLY = Risk only — a single reviewer that just designed an opinion about the diff is a poor adversary to it. The risk pass gets the diff, the contract and the tests, with WORKER REPORT `none`: the executor's account of its work would steer the one reviewer meant to doubt it. |

Keep the catalog's split: a High unit reviewed on the implementer's
alias tends to ratify its blind spots. Work written by `impl-critical` cannot
keep it — that row runs on the reviewers' model — so whatever the unit's grade
it gets the High roster: the second pass, which never sees the executor's
account, is what stays independent.

**An `impl-ui` unit gets its own pass at any grade** — `review-medium` at
grade 0, Low and Mid, `review-hard` at High — never a batch and never none.
Its UI lens needs the screen spec rows, the frame and the product type in the
packet, which a batch packet does not carry, and a screen's grade says how
hard its code is, not how far it may drift from the frame.

**Two `review-hard` reports for a High unit** become one verdict: the
findings of both, the same `file:line` and problem kept once, the second report's new numbers moved on past the first's
(in its `SIGNAL` and `LENSES` lines too), so no number names two findings; a number either pass calls «not resolved» is
not resolved; the verdict is
the stricter of the two — `STOP` over `RETURN_TO_EXECUTOR` over
`FIX_THEN_COMMIT` over `COMMIT` — and `FIX_THEN_COMMIT` only when every
blocking finding of both is mechanical. A finding one pass dismissed and the
other raised stays raised, with the dismissing pass's reason quoted under
**Dismissed** for the next round to settle. A signal of either pass stands, except `NOT_FIXED` on
a finding the other pass dismissed: that one is settled first, before any fix
(`work/references/fix-rounds.md` → Two passes disagree).

Give any other grade-0 or Low unit its own `review-medium` pass when the worker
returned `DONE_WITH_CONCERNS`, or when Step 1 found a scope breach. Cheap grades earn
the batch; an anomaly forfeits it.

**Low batch.** By the wave boundary each Low unit is already committed, so
`git diff HEAD` is empty. The units are every committed Low unit not yet in
the run report's «Low-партии» line (`work` → `references/run-report.md`),
which the caller writes once the verdicts land. Build the batch diff from the
commits instead: for each, the commit whose `Plan-Unit: <version>/U<n>` trailer
matches, `git show <sha>` per unit into one file under `pipeline-work/<version>/`, each
section headed by its U-id. The packet is the Low-batch variant in
`references/reviewer-prompt.md`: one UNIT/FILES/SCENARIOS block per unit,
THE DIFF = that file, one VERDICT line per U-id. The
verdict applies to a follow-up commit, never a rewrite of history:
`FIX_THEN_COMMIT` sends the fix to `mechanical-worker` as a new commit with the
same `Plan-Unit:` trailer; `RETURN_TO_EXECUTOR` sends that unit to its
implementer, or with `WRONG_APPROACH` a tier up, on top of its commit; `COMMIT` means nothing to add.
A unit sent back is then reviewed alone, by one `review-medium`, over all of it: its commit and every fix since — one
file of `git show` per commit with its trailer, then `git diff HEAD -U10` of the fix not committed yet — with its
`U<n>-returned.md`, like any round after the first. The fix read by itself would hide a mistake between it and the code it
went into. A neighbour of the batch joins only when the fix changed something it depends on (a signature, a shared helper).

### Step 4. Judge the findings

Severity, and what it does to the commit:

| Level | Meaning | Effect |
|---|---|---|
| **P0** | breaks a cited contract or invariant, loses or exposes data, or the unit does not do its goal | blocks the commit |
| **P1** | deviates from the cited design, a named scenario is missing or vacuous, scope breach | blocks the commit |
| **P2** | local quality: duplication, unclear naming, a missed edge the design never named | recorded, does **not** block |
| **P3** | nit | recorded, does **not** block |

The test-evidence findings sit at P1 by definition, because the whole point of
a per-unit gate is that a green suite is not proof. Their list — a missing or
vacuous scenario test, an expected value written from the code, a red the diff
contradicts, a relaxed assertion, a doubt missing from the worker's report, a
loosened quality bar — lives only in `references/reviewer-prompt.md` → TEST
CHECK, the reviewer's copy, so the two cannot drift; judge a reviewer's test
finding against that list.

Check the evidence strategy the packet named first: a `characterization-first`
or `smoke` unit owes a baseline or a runtime check, not a failing assertion,
so demanding a red there is a false finding.

The reviewer reads the test as if the implementation did not exist: given the
scenario and the design excerpt, is this what should be asserted? A test that
can only be understood by reading the implementation is a P1 no matter how
green it is. Judge tests by whether they would catch the scenario failing, not
by style — naming, structure, and fixtures are P2 at most.

**P2 and P3 never block a unit commit.** The cadence — one unit, one green
commit — is worth more than a perfect diff, and code health has its own
place at the run's close (`work/references/health.md`, judged by
`code-review-full`). A reviewer that blocks on naming stops the pipeline.

**Every P0/P1 quotes its line.** A blocking finding carries the line the diff
adds or changes that it is about (for a missing scenario test, the scenario
line instead). A problem in a context line the diff neither adds nor newly
calls into is pre-existing — `OPEN`, never blocking. A false P1 sends the unit
back to its implementer for a round it did not need, and a round that
closes nothing real stops the cycle (`pipeline` → `references/convergence.md`).

Three dismissal rules, because they are where per-unit review generates its
false positives:

1. **The design already decided it.** A finding arguing against a decision the
   `Документы` cite is out of order here. Dismiss it, and if it is genuinely
   worrying, route it to the run report as an open question for the user — not
   as a fix for the executor.
2. **A later unit owns it.** Missing wiring, a missing adapter, an absent
   endpoint that another U-id creates is not a defect. Check `Зависит от` and
   the unit map before reporting an absence.
3. **Already known.** A finding recorded earlier in this run and sent to
   nobody is not raised again. One that was sent back and still stands is the
   opposite case: a finding, and `NOT_FIXED`.

### Step 5. Verdict

Exactly one, with no hedge attached ("COMMIT, but reconsider the whole
approach" is not a verdict — put the doubt in the run report):

| Verdict | When | Orchestrator's move |
|---|---|---|
| `COMMIT` | no P0/P1 | commit the unit; P2/P3 to the run report |
| `FIX_THEN_COMMIT` | P0/P1 that is mechanical and fully specified | `mechanical-worker` with the finding, re-verify, commit; a fix that is not stated in full after all is handled as `RETURN_TO_EXECUTOR` (`work/references/fix-rounds.md`) |
| `RETURN_TO_EXECUTOR` | P0/P1 needing the unit's judgment back, or a returned finding that still stands | no signal — the unit's own implementer, continued; a signal — a fresh one a tier up (`work/references/fix-rounds.md`) |
| `STOP` | the finding is a design gap, or the rounds stopped making progress (`work` Step 6, `pipeline` → `references/convergence.md`) | do not commit; take it to the user. A finding whose fix would reverse a decision a document made on purpose is `STOP` too, with the decision quoted, whatever its severity (`pipeline` → `references/decision-changes.md` → A finding against a settled decision) |

**The signal.** Beside the verdict the reviewer may give `NOT_FIXED` (a
finding sent back once still stands) or `WRONG_APPROACH` (the solution has to
be built differently, not edited). What each means, and when it is not given,
is in the packet (`references/reviewer-prompt.md` → SIGNAL). It is a line of
its own so that `work` does not guess from the prose who takes the fix.

**Every round reviews the whole unit**, with the same lenses and roster as the
first: the diff is small, and a fix in one place breaks what a narrower look
would call checked. A returned Low unit too: its commit with every fix (Step 3 → Low batch). From round 2 the report
answers for each returned finding by its number — `RESOLUTION` — and the caller's record of the round is copied from there.

Follow-up `Agent` calls (`mechanical-worker`, the unit's implementer) resolve their
own catalog row under the same Dispatch contract as Step 3.

The reviewer proposes fixes in words; it never edits, stages, or commits. A
reviewer that patches the tree destroys the one signal the next step needs —
whether the executor could do the unit as specified.

## Report

Compact and inline — this runs dozens of times, and the review itself is not
written to a file. The reviewer may add a details file at the packet's
`DETAILS FILE`; nothing here depends on it.
Write findings in Russian. Keep the heading, column names, and verdict tokens
exactly as below (`doc-versioning` → `references/writing-rules.md` → Document language).

```markdown
### Ревью U<n> — <verdict>

| # | Важность | Файл:строка | Аспект | Находка | Исправление | Цитата строки |
|---|---|---|---|---|---|---|

**Dismissed** — findings ruled out, one line each with its rule (design citation,
later-unit ownership, prior record), from the report's `DISMISSED`.
**Resolution** — from round 2, the reviewer's `RESOLUTION` lines as given.
**Signal** — the reviewer's `SIGNAL` lines as given; omit the line when `none`.
**Not blocking** — P2/P3 for the run report.
**OPEN** — cross-unit suspicions this unit cannot close (`work` copies
them into Cross-unit watch; `code-review-full` resolves them). Omit the
line when there are none.
**Lenses** — which fired, and the one-line reason for each conditional one.
```

When nothing fired: `### Ревью U<n> — COMMIT. No findings.` and nothing else.
An empty review needs no ceremony.

A filled review, for calibration — match its density, not its domain:

```markdown
### Ревью U6 — RETURN_TO_EXECUTOR

| # | Важность | Файл:строка | Аспект | Находка | Исправление | Цитата строки |
|---|---|---|---|---|---|---|
| U6-1 | P1 | `src/app/pay-order.ts:31` | Invariant placement | запрет повторной оплаты проверяется в use case, а domain §4 отдаёт его `Order.pay()` | убрать проверку статуса, пробрасывать `IllegalTransition` из `Order.pay()` | `if (order.status === 'Paid') throw new ConflictError()` |
| U6-2 | P1 | `src/app/pay-order.test.ts` | Test adequacy | сценарий повторной оплаты без теста | написать тест по сценарию | `заказ Paid → PayOrder → IllegalTransition, 409 ORDER_ALREADY_PAID (covers BR-3)` |

**Dismissed** — нет таймаута у `PaymentGateway.charge`: адаптером владеет U9 (план §2).
**Not blocking** — U6-3 P2 `src/app/pay-order.ts:12`: `ord` → `order`.
**OPEN** — `PaymentGateway.charge` принимает `amountCents: number`, а U2 моделирует деньги как `Money`; сверить в `code-review-full`.
**Lenses** — Spec fidelity: clean. Test adequacy: U6-2 (use case несёт поведение). Invariant placement: U6-1 (unit исполняет BR-3). Contract: clean (маппинг ошибки в 409).
```

Finding U6-1 quotes the line the diff adds; U6-2, a missing test, quotes the
scenario instead. `RETURN_TO_EXECUTOR`, not `FIX_THEN_COMMIT`, because writing
the missing test means choosing what it asserts — the implementer's judgment.

## Before you finish

- Every changed path was classified inside or outside `Файлы` by `--files`, and the diff was
  read once, by the reviewer — Step 1.
- Every fired lens produced a finding or an explicit clean line — Step 2.
- Every named scenario was checked for existence *and* for asserting its
  outcome, judged against the design excerpt, not the implementation — Step 4.
- The evidence strategy was reconciled with the diff; a missing or
  contradicted red on a `test-first` unit is a P1 — Step 4.
- Every P0/P1 quotes a line this diff adds or changes, or the untested
  scenario; anything else moved to `OPEN` — Step 4.
- Every dismissal cites which of the three rules applied — Step 4.
- An `impl-ui` unit had its own pass; a High unit's two passes were merged
  into one verdict — Step 3.
- Exactly one verdict, no P0/P1 left unclassified under it — Step 5.
- Nothing in the tree was changed by this review — Step 5.

## References

- `references/reviewer-prompt.md` — the packet the reviewer subagent receives
  and the report it returns.
- `executor-catalog` (skill) — the review tier per grade and its agent.
- `plan/references/complexity.md` — what each grade claims about the unit,
  which is what the review is calibrated against.
- `code-review-full` (skill) — the second layer, run once after the whole plan
  lands, that this skill's narrow scope hands off to.
