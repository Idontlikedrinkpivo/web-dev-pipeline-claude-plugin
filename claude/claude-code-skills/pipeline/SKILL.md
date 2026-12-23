---
name: pipeline
description: >-
  Stage order from idea to release: gates, next step, iteration close, changed decisions into documents. Use for «где
  я», «что дальше», «продолжим», «закрой итерацию», «итог», «сводка», «что осталось до релиза», «поменяли правило —
  обнови документы», «отдал комплект», «передал версию».
---

# Pipeline

Which stage runs when: the chain, its gates and skips, the iteration a
stage works in, and how a transition is asked. Stages name their successor
here and nowhere else. Changing the order, a gate or a stage: read
`references/maintaining.md` first.

## Names

Skills and agents here belong to the `dev-pipeline` plugin; short names
(`work`, `ui-design`) are for reading. A transition invokes a skill by its
full name, `dev-pipeline:<skill>` in the `Skill` tool, so a same-named skill
from another plugin is never picked (`executor-catalog` → Names); named to
the user as a command, it is `/dev-pipeline:screen-spec`.

Everything the user sees is in the user's language — the answers and the short
lines between tool calls too («Коммичу архитектуру», not «Commit the
architecture change»). A working note to yourself is not printed.

## Parent session and nested sessions

In Claude Desktop the session the user opens is the iteration's **parent**, titled «iteration <version>»: it runs
no stage itself; at the iteration's start — or its continuation, on any machine — it opens one waiting **nested
session** per job still left, each titled for it, with a fresh context, and starts each in turn by a message, while
a session whose first message names a parent is a nested one and runs its stage. Before the first step a nested session
reads `references/parent-session.md` → The nested session, that section only, and its stage's skill; of this skill it needs
Commit each document, once its first document is written, and Asking before a transition, at the close. Any other session reads that file whole — which one you are (a new project
counts), the session tool and how to load it, the list kept by `scripts/subsessions.py` and asked once, and the app's
rule on who may open a session; without that tool the session runs the stages itself.

## What is asked → which route

A request that names no stage is sized before its first step: a small fix, a fix to release, a new function and a new
product pass different parts of this chain. The table, and the one question that confirms the route, are in
`references/entry.md`; it also says what «где я» answers when no iteration is open. «Отдал комплект», «передал
версию» is no stage: run `python3 "${CLAUDE_SKILL_DIR}/scripts/kit_handed.py" . [<version>]` and say its line
(`references/service-version.md` → A rebuilt kit).

## Two kinds of transition

The distinction is load-bearing. Outside `work`, both kinds are questions — in an iteration whose user asked for questions
only at forks and stops, one with nothing to choose goes on without it ("Asking before a transition").
Inside `work`, the reviews in the Gates cell stay automatic.

| Kind | Meaning |
|---|---|
| **gate** | the check listed for this stage (`grill-me`, `doc-review`). Ask before starting it; every question inside it — each grill question, each review finding — is the user's to answer. `plan-review` and the code reviews are not asked: they run on their own, because every product decision is already settled in the documents, so what the review finds is the pipeline's own work to fix. A recommendation, not a lock — skipping is below. |
| **offer** | the one next stage in the table. Ask before starting it. «Остановиться» stops the sitting; a refusal, in the words the stage's text has for it, goes on to the next stage ("Asking before a transition"). |

Two exceptions, both reviews of the pipeline's own work: stage 13, where `plan-review` runs on the plan without
asking, its findings fixed round by round; and stage 14, where `work` invokes `code-review-unit` per unit and
`code-review-full` once at the end without asking. Those calls are not transitions; the offer after `plan` and
the offer after `work` are still questions.

A skipped gate is not a passed gate, and it is not a stop either. Say
which gate did not run in the stage's report, leave its field unset (`grilled:`, `reviewed:`,
`docs-consistency.md`), and ask the next transition. The user owns the
trade-off: a small, fully specified change often has nothing for a gate
to find, and making them sit through it anyway is the inflexibility the
gate was never meant to buy. A later sitting can still run it. Where a
record names the gate (the stage's close commit — `doc-versioning` →
`references/version-birth.md`, empty when nothing is stamped), a skip the user chose is
`пропущен`; a gate whose question was never answered — the sitting stopped
first — is `не запускался`, and "Where am I" offers it again.

## The chain

After the SRS the pipeline runs **two branches**: the design branch
(mockups, then the screen specs and the tests) and the backend branch
(schema, API, architecture, skeleton, the stands, CI). Neither needs the other's documents, so they
can run in parallel — but a person who sees the screens live often changes
the requirements, so the user chooses: the screens first, or everything at
once (`references/branch-order.md`). They meet before the plan. «Служебные файлы плагина — прежнего вида» from
`scripts/where_am_i.py`: run the command of that line before the next step (`references/where-am-i.md`, 2).

```
1 → 2 ─┬─ 3 → 4 → 5 → 6 → 7 → 8 ─┐
       └─ 9 → 10 → 11 ───────────┴→ 12 → 13 → 14 ─┬─ 15 ─┬→ 17 → 18
                                                  └─ 16 ─┘
```

| # | Stage | Skill | Gates (ask, in order) | Then offer (ask) |
|---|---|---|---|---|
| 1 | Business requirements | `brainstorm` | `grill-me` | `srs-writer` |
| 2 | SRS | `srs-writer` | `grill-me` → `doc-review` | the order question, then `ui-design`, the backend branch's first applicable stage, or both — see "Two branches" |
| 3 | DB schema | `db-schema-design` | `doc-review` | `openapi-spec-generator` when the surface is HTTP, else `clean-architecture-design` |
| 4 | API contract | `openapi-spec-generator` | `doc-review` | `clean-architecture-design` |
| 5 | Architecture — foundation, domain model, scenarios by area | `clean-architecture-design` | `doc-review` on each document written | `repo-scaffold` |
| 6 | Repository skeleton | `repo-scaffold` | none — also writes `documentation/project-map/project-map.md` | `deploy-topology` (stands) |
| 7 | Test and dev stands — images, compose, env files, the project's verify skill, proven on the skeleton | `deploy-topology` — `MODE stands` | none | `ci-pipeline` |
| 8 | CI workflow, its commands run once here | `ci-pipeline` | none | the meeting point — see "Two branches" |
| 9 | Mockups | `ui-design` | the user's look at the frames, then the screens checked against the SRS (`docs-consistency`, early mode) — the look is always asked, the check as the iteration's transitions are ("Asking before a transition"); neither is `grill-me` or `doc-review` | `screen-spec` once the API is closed, else by readiness ("What to offer at a close": the backend's first stage not closed — in the screens-first order it starts here —, nothing while the other session runs it); after a restyle or System of screens already built, `plan`; after a redraw on a new page, `screen-spec` for every screen; after «макеты поменялись», the screens check, then the changed screens' specs and cases, then back to where the iteration stood |
| 10 | Screen specs (ТЗ на экран) | `screen-spec` | `doc-review` | `ui-test-cases` (write) |
| 11 | UI test cases | `ui-test-cases` — mode write | two scripts at its close (`check_trace.py`, `check_coverage.py`), then `doc-review` | the meeting point — see "Two branches" |
| 12 | Document set check | `docs-consistency` | none — it is the check | `plan` |
| 13 | Implementation plan | `plan` | `plan-review` — **automatic, do not ask**; its findings are fixed round by round until it passes | `work` |
| 14 | Execution | `work` | `code-review-unit` per unit → `code-review-full` once — **automatic, do not ask** | both checks at once, one question: `ui-test-cases` (run) and `security-audit`; no screens — the audit alone (`references/two-checks.md`) |
| 15 | UI acceptance run, on the test stand built from images — the cases the iteration touched (`affected_cases.py`); the whole set once at the close | `ui-test-cases` — mode run | none | what to fix, when the verdict is `DEFECTS`; then, once the audit has ended too, one fix plan for both; nothing to fix in either — `deploy-topology` (kit) |
| 16 | Security audit — the whole application, once per iteration | `security-audit` | none — it is the check | the same, with row 15: what to fix on `FIX`, one fix plan for both, else `deploy-topology` (kit) |
| 17 | Release kit — release images, scan, archive, deploy document; optional, asked every version, never dropped as done (`deploy-topology` → A repeat release) | `deploy-topology` — `MODE kit` | none | `operations-doc` |
| 18 | Operations document — journals, jobs, alarms, how to see each | `operations-doc` | none — its queries are proven on the test stand | nothing — the pipeline ends; see "End of the pipeline" |

### Two branches

- **After the SRS** (stage 2), when the iteration draws or changes screens, ask one question about the order: the
  screens first, everything at once, a part done by another person, or stop — when it is asked, what each answer
  starts, where the answer is kept and how two branches run in one session are in `references/branch-order.md`. The
  backend branch starts at its first applicable stage (`db-schema-design` when something must survive a restart, else
  `openapi-spec-generator` when there is HTTP, else `clean-architecture-design`); the design branch at `ui-design`. In
  the screens-first order the backend branch starts only after the mockups' two gates.
- **The mockups' gates** (stage 9), in any order of the branches: the user looks at the frames and names what to
  change — the change goes into the SRS and the frames before anything is built on them — and then the screens are
  checked against the business requirements and the SRS (`docs-consistency` → Early mode; its report is
  `plans/<version>/screens-check.md`). `ui-design` → Gate and next stage runs both. Another person can take any stage
  from the branch (`references/team.md`): the stage's close commits and pushes everything, the next person pulls and
  runs `continue`.
- **`screen-spec` needs the API.** When stage 9 ends and stage 4 is not closed, say that the screen specs wait for the
  contract and offer by readiness ("What to offer at a close"): the backend's first stage not closed when nothing runs
  it; nothing when the other session runs it — then this session's work is done. The design branch once offered the
  API while the schema was still being written.
- **The meeting point.** Stages 8 and 11 offer stage 12 when the other branch is done (its documents on the branch —
  `git pull --rebase` first when other people work on it), else the other branch's next unfinished stage. A product
  without screens has no design branch: stage 8 offers stage 12 directly.
- Stage 12 is a stage, not a gate, but it is skippable like one: B on its question goes on to `plan` and the skip is
  named in the report.
- **The two checks after the code** (rows 15 and 16) open together and share one fix plan: `plan` `MODE fix` over the rows the
  user chose in both reports, when both have ended. It goes through `plan-review` and `work` like any plan; after it both
  checks look at what the fixes touched, without a question. What each waits for, one session without a parent, a refusal of
  one, the test stand between them: `references/two-checks.md` — read it at the close of `work`. Under a parent session the plan's and
  the run's own sessions, still open, take it, with no transition question in between (`references/parent-session.md`
  → Checks, the close, the state).

`work`, the design writers (`db-schema-design`, `openapi-spec-generator`, `clean-architecture-design`), `ui-design`'s
Figma builders and `screen-spec`'s writer resolve executors through `executor-catalog`. That lookup is inside the
stage, never an offer.

## Skips

A skipped stage is announced with its reason, never silently dropped — the next reader has to be able to tell "not
applicable" from "forgotten". No storage, HTTP or screens is also recorded once (`references/next-stage.md` → What the product does not have):

| Skip | When |
|---|---|
| stage 3 | no storage |
| stage 4 | no HTTP surface. Screen specs then have no operations: their elements cite local behaviour only |
| stages 9, 10, 11, 15 | no human-facing surface (API-only, jobs, library). Say so once, after the SRS |
| stages 1–11 | brownfield: the repo's code *is* the design and the user wants work planned against it. Enter at stage 13; `plan` marks every unit's `Docs` as `code:<path>` and dispatches `code-explorer` for the inventory |

Entering mid-chain is normal — a user who already has an SRS starts at stage 2's offer. What is not normal is entering
mid-chain and *assuming* the earlier artifacts exist: each stage states its own required inputs and stops when one is
missing. This file decides order, not whether an input is present.

## Service version

One number, `MAJOR.MINOR.PATCH`, names the release: the manifest's `version`, the folder
`documentation/plans/<version>/`, the branch `iteration/<version>`, and the tag `v<version>` that closes the
iteration. MAJOR is the owner's call on a big new capability; MINOR and PATCH are computed from the iteration's typed
changes; a kit handed over or tagged is never built again — only documents are added, any other change is a new number
(`references/service-version.md` → A rebuilt kit).

**The iteration opens at its first stage that commits anything or writes
into `plans/`** (`brainstorm` on its document, else usually `srs-writer`);
an open `plans/<version>/` (no `summary.md`), or an iteration branch
`scripts/where_am_i.py` names, is the current iteration, and every later
stage reuses it. Read `references/service-version.md` before opening one:
it owns the steps — the number and its question,
`python3 "${CLAUDE_SKILL_DIR}/scripts/open_iteration.py" <version>` and its
exits, who runs the design — and the levels, the re-check in `plan`,
the iteration's files in git and the API's own version.

### One branch per iteration

Every stage of the iteration, by everyone who
works on it (`references/team.md`), commits on `iteration/<version>`;
nothing is committed to `main` during the iteration. What is pushed, when and
by whom: "Commit each document as soon as it is written".

## End of the pipeline

The pipeline ends after stage 18, or after the last stage that ran when 16–18 were skipped. The
stage that ran last hands over to this section; it does not end the sitting itself. In this order:

1. **The last stamp**, in two moves, after `scripts/close_iteration.py` names no «0 служебные файлы» (its command, first):
   - **1a. Working files into owner documents.** What only a working file still holds moves into its
     owner document through `references/decision-changes.md`: an accepted risk of `security-audit.md`
     missing from architecture §1 «Принятые риски», a decision recorded only in a run report — those
     files are removed in step 7, and the tag must carry what the project relies on.
   - **1b. The stamp.** A decision changed after the plan, a fix after the UI run or the audit, sits in
     the contract documents unstamped; the tag must carry its rows. Run the stamp over every contract
     document that differs from its last stamped state (`doc-versioning` → `references/version-birth.md`,
     the iteration's close) — nothing differs, nothing is committed.
2. **The site.** Rebuild the documentation site (`docs-site`) and commit it when it changed.
3. **The project's lessons and the summary**, so that the tag carries both. The lessons — `reflect` → The project's lessons: from the
   version's reports, no session is read; «новых нет» is written too. Then `references/summary.md`: its shape, where each number comes from, what the
   last version promised, the two tables the user fills; the row «Цена» is the line
   `python3 "${CLAUDE_SKILL_DIR}/../reflect/scripts/measure.py" "$PWD" --price <version>` prints;
   committed like the iteration's other reports. Before its row «CI», look at the server's run for the commit that was sent
   (`references/summary.md` → The run on the server): red → say in plain words what fell and offer to fix it.
4. **The tag** `v<version>` on the current commit. First, when the product has screens and the iteration's runs
   took a scope: **the full set once** on the candidate (`make up-candidate`) — the cases that have not passed on it (`ui-test-cases` →
   Mode run → Scope, `--rest`), the same runner, its own section «Полный набор перед меткой» in `test-run.md`.
   The scoped runs left the untouched screens unchecked; this is where a regression there shows. A failure is a
   defect like any other — a fix plan, its run, a kit already built packed again from the new candidate, then this step again — never a reason to skip the tag silently
   (`close_iteration.py` step 4 wants `--rest` at 0, or the section's «Пропущен — <причина>» line).
   Then, with the reports committed, **send the branch and tag it** in one command:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/tag_iteration.py" .` — it wants steps 0–3 of `scripts/close_iteration.py` ✅
   (0: the stands and CI, the audit, the release kit — done, or the user's refusal with its reason; no check stopped halfway), runs `push_branch.py` and tags
   what was sent: sending may move this branch's commits on top of others', and a tag placed before stays on a commit
   the branch no longer has. Exits 2 and 3 are settled here ("Commit each document as soon as it is written"), and the
   command runs again. Exit 1 — no access, no network: go on with steps 5–7 without the tag. Exit 4 with a question —
   others' code came in under the closed commit: ask it, a tag names code somebody checked. Until the tag stands, every next session hears how to finish.
   Run `python3 "${CLAUDE_SKILL_DIR}/scripts/close_iteration.py" .` again after step 7: exit 0
   is the iteration closed, a ✗ names the step left. The tag is the baseline the next iteration's pins and
   diffs read against. Steps 1–4 also run when the user asks «итог», «как отработал пайплайн» or
   «сводка» after `work`. They close the version: a folder with `summary.md` is done.
5. **The review of the plugin** (`reflect` → When the plugin is reviewed), unasked only for its author: `close_iteration.py`, step
   «5 reflect», says whether it is due, or that a question about it is. For everyone else there is nothing to do here.
6. **The closing lines**, in Russian, after `scripts/push_branch.py` ran once more for what was committed since the
   tag: the work is done and is on
   `iteration/<version>`, with the script's line; the command that pushes the tag (`git push origin v<version>`);
   both the tag's push and the merge into `main` are the user's; once they say it is pushed, run `tag_iteration.py . <version>` again and tell them what `origin` has. Offer no other stage. With no tag run
   `tag_iteration.py` once more instead of the push; still exit 1 — there is no tag to push, so in place of the command:
   «Метка v<version> не поставлена: ветку не удалось отправить — <причина>. Когда отправка заработает, напишите „закрой
   итерацию“ — я отправлю ветку и поставлю метку. Если отправлять её не будете, напишите „поставь метку без отправки“».
   The second phrase is the user's yes to `tag_iteration.py . <version> --local`.
   **A request to merge before the close** («сливаем», «влей в main») while the iteration is open: run
   `scripts/close_iteration.py`, name the steps it marks ✗ (the audit, the summary, the tag…) and ask «Слить как есть
   или сначала закрыть итерацию?». Never delete `iteration/<version>` before its tag. The plugin's guard refuses
   moving `main`/`master` or deleting the iteration branch while the iteration has no tag: a
   merge on «Да, сливаем» once came before the audit and the release.
7. **The working files** — `references/closing-cleanup.md`: one question, below the closing lines; it
   ends the message with its own last line (`references/question-format.md`). Before the question, whatever its answer,
   one call removes the servers, the main test stand with its data and what the runs left (there → First).
   With nothing to remove there is no question, and the closing lines end the message.

## Where am I

When asked «где я», «что дальше» or «на чём остановились» with no stage just
closed in this sitting — a fresh session, after a compaction, `continue` —
read the state before answering; memory of an earlier session is not
evidence. Run `python3 "${CLAUDE_SKILL_DIR}/scripts/where_am_i.py"` from the
project's root and answer from its output by `references/where-am-i.md` →
The answer, which owns the order of the open points. Any script here that ends with code 2 and lists projects found
several in the repository: ask the user which one in the words it prints, never pick, and give the chosen folder to
every script after that. Ask the answer as one
transition ("Asking before a transition"); do not list every remaining stage.

## Increments

A second feature does not restart the pipeline, and it does not run all of it either. `doc-versioning` is what decides
the difference. Writers, `grill-me`, and `doc-review` edit an existing document in place and never touch its `version`
or changelog; the stamp at the stage's close writes both, one typed row per change (ломает / добавляет / уточняет).
`plan` does not call it. The writer names each change with its type and a **downstream verdict per consumer** in its
report — must update, or unaffected with the reason, for a «ломает»; where the new thing lands, for a «добавляет» —
and offers the next stages from it. The stamp copies that line into `Кого затрагивает`. Stage 1 (`brainstorm`) has no
`version`; a rewritten business-requirements draft is not a cascade — offer `srs-writer` when the user wants the
contract updated.

Read that verdict and offer only the stages it named. Under a parent session the sessions follow it too: an increment
opens with its requirements alone, and the rest of the list is asked once the SRS has named what it touches
(`references/parent-session.md` → An increment).

| Changed | Names |
|---|---|
| SRS | the documents whose ids it touched: schema, API, domain model, the scenarios of the touched areas, `ui-design` for screens a changed use case appears on |
| schema | API, domain model |
| API | scenarios that call the changed operations, screen specs that cite them |
| domain model | scenarios that cite the changed rules |
| scenarios of an area | `plan` |
| architecture foundation | `repo-scaffold` when the tree or the stack moved, the scenarios that use a changed port, `plan` |
| mockups (frames) | screen specs of the changed screens; after a restyle or System none — `plan`, for the theme unit, when the screens are built |
| screen spec | `ui-test-cases` (write), `plan` |
| an environment variable, a service or a container | `deploy-topology` (stands); at the end the kit carries it |
| a job, a log event or a signal to watch | `operations-doc` |
| a service in the test stand, a check command | `ci-pipeline` (On an increment) |

The architecture foundation is not named by a feature unless the feature changes a fundamental decision. Any change
re-opens stage 12 before `plan`. Each skip is a line in that report, not a guess from the row numbers.

Two rules keep this honest:

- **The verdict decides, not the chain.** Offering the API stage because it follows the schema, on an increment that
  changed no column, burns a `doc-review` on an unchanged document.
- **A missing verdict is a stop.** If an increment's report does not say what it made stale, ask its stage to say so
  rather than guessing downstream, and do not wait for a changelog row the commit has not written yet.

**A decision changed after its stage closed** (in `work`, a later stage, the chat) goes straight into the documents
that state it, committed at once with no version change, unasked: `references/decision-changes.md`. **A code change
asked in the chat between stages** is not typed by the session: hotfix or the full cycle is asked, and a hotfix goes
through `work` → "A change asked in chat outside a run" (an executor, a review, the affected tests on the branch); in
the middle of a run it becomes a unit of the open plan. A defect in a version already released, with the next one open, is asked
about every time: `chat-change.md` → A defect in the released version. A new screen or operation is an increment: it starts here, at
the SRS.

The plan is the exception `doc-versioning` already names: every iteration gets a **new** `plans/<version>/` folder
with its own plan and U-ids, pinned (`path@<version>`) to the documents it was built from. A closed version's plan is
never edited.

### A small iteration

**Малая итерация** — one or two hotfixes (`work` → `references/chat-change.md`) released as a version of their own:
«сделай сейчас как 2.2.1», «выпусти как патч», or that option of the hotfix question. It opens as any
iteration (`references/service-version.md` → Opening the iteration: `open_iteration.py`, the branch, the folder) and
runs by `chat-change.md` instead of plan + `work`: the unit spec from the user's words, the executor,
`code-review-unit`, the tests it can break, the commit with `Plan-Unit: <version>/chat-<n>` and its line in `run-report.md`: what
the review read, or the close stops at step «0 правки». It skips, each for its reason: the plan and `plan-review` — one change needs
no plan; `code-review-full` — each change had its review and they share nothing; mutation runs and the code-health table — nothing to compare; the full UI run — the same scope rule as any run, with the
unit as the touched surface (`ui-test-cases` → Mode run → Scope, `affected_cases.py --touch <S-n,operationId>`), and
no full set at the close, so the summary says «полный набор не запускался» (no screen touched — no UI run). It never skips: the document
change when the change contradicts a document (`references/decision-changes.md`), the security-audit question (the
user may decline it — the summary's «Безопасность» row), the question about the release kit (`deploy-topology` `MODE kit`,
asked in every version; a no goes into the «Релиз» row), the stamp,
the site, the project's lessons, the summary, the tag, and the review of the plugin where its author works. The summary's «Малая итерация» row says what was skipped and why
(`references/summary.md`): with no plan, a small iteration reads as a forgotten plan.
`scripts/close_iteration.py` refuses step 3 for a version that never had a `plan.md` and has no such row.

## Asking before a transition

This is how a stage outside `work` starts its gate or the next stage. **The user chooses once per iteration how they are
asked**: a full one has about ten questions with nothing to choose. Read it at every close, as it can change:
`python3 "${CLAUDE_SKILL_DIR}/scripts/subsessions.py" . <version> transitions` (`scripts/where_am_i.py` prints it too).

- **На каждом этапе** — every gate and offer is a question.
- **Только на развилках и остановках** — a transition whose text has only «Да» and «Остановиться» is not asked: write the user
  the line that command prints for it, then start the stage. Every other question is asked as ever, a document's review
  among them (`references/gates.md` → What is always asked).
- **Не выбрано** — the first question with nothing to choose carries the choice (`references/transition-texts.md` → How
  transitions are asked; a change of mind is there too).

With either answer, a new project's architecture starts with the stack question in place of the transition
(`references/transition-texts.md` → Design).

One transition per question, its text taken as it stands from its
section of `references/transition-texts.md` (the first table there says which; the file is not read whole): the question in bold,
options that read as the person's own reply, `Плюсы:` / `Минусы:` only
where there is one, «Остановиться» last, stages named in words — no stage
number, no skill name, no lead-in paragraph, no «Рекомендую». The rest of
`references/question-format.md` holds (one question per message, no card,
no answer is not an answer). `references/gates.md` says why each gate sits
where it does. In a nested session the answer goes to the parent, which opens the next stage
(`references/parent-session.md`); otherwise the next stage starts here: the context never stops a session
(`references/context.md` → Compaction). When the user wants the next iterations to run without them, the
questions are asked once, before the first (`references/unattended.md`).

The next stage is the writer named in this table's offer cell, including
a skip (no UI, no storage, no HTTP): one plain line before the question
says what is skipped and why (`references/transition-texts.md` → When the
text needs one more line).

### What to offer at a close

The table's "Then offer" cell is the default order; what is offered comes from readiness: the block «Готовность этапов» of
`scripts/where_am_i.py`, read by `references/next-stage.md` — every stage that can start now, together when several can;
what another session holds or what still waits is named, not offered.

Before the question, show the diagrams the stage drew, in a session with a parent or without one:
`references/parent-session.md` → The stage's diagrams. A stage that raised anything in Docker or a worktree removes it before its close
report, in any session, by one call: `references/handover-check.md` → The stage's leftovers.

### Commit each document

Commit each document as soon as it is written: the moment a writer
returns a document, the session commits it, before its gates and without
asking: `docs: <документ> — написан, этап не закрыт` (an as-is document
from `upgrade-docs` is born complete: `docs: <документ> <version> — как
есть`, its stamp). A document of several
files (the schema with its migration, the API's parts) is one commit; each
architecture document, screen spec and test-case section is its own. Gate
fixes are committed as they land. Under a parent session the sessions
share one tree and one git index, so a commit names its own paths —
`git add -- <path> <path>`, then `git commit -m "…" -- <path> <path>`, each
path its own word (zsh takes a quoted list as one path); an SRS
commit once took 35 backend files staged by another session. When the project has
`documentation/_web-docs/`, every commit that carries documents first waits
for the site's rebuild —
`python3 "${CLAUDE_SKILL_DIR}/../docs-site/scripts/rebuild.py" . --wait` —
and stages `documentation/_web-docs` with them, so each commit holds the site
of its own documents; it exits non-zero — commit the documents without the site and tell the user why
(`docs-site` → Built at the first document). The stamp (`doc-versioning` →
`references/version-birth.md`; the frames register and test cases plainly)
follows at the stage's close — once its gates ran or were skipped, or when
the user stops at a gate's or transition's question (the stop line names
the gates not run). A stop, a compaction, or another person who picks the
work up from git (`references/team.md`) then finds every finished document
on the branch, and `scripts/where_am_i.py` reads from the commits what is
written and which stage is still open. **A stage's close sends
a finished document; a stop may send a draft.** The branch goes whole, so a document whose stage is still open goes with
it; the others tell it by «… этап не закрыт» with no close commit after it («… · review: …»; the business
requirements' says «… · допрос: …»; the frames register and test cases have none — «где я» tells). A document is final when the gates of its stage that apply to
it ran or the user skipped them and their fixes are committed, and
`python3 "${CLAUDE_SKILL_DIR}/../doc-versioning/scripts/doc_check.py" . --only <each document of the stage>`
passes before the stamp commit (its lines are fixed first); only then run
`python3 "${CLAUDE_SKILL_DIR}/scripts/push_branch.py"` — a push goes only through it, and is confirmed only by
git's ref-update line (`<old>..<new> <branch> -> <branch>`) or the script's `ls-remote` check; «Everything
up-to-date» is no confirmation (a session once reported as on origin a commit that was not):
at the stage's close,
after the stamp, all its documents at once (the architecture's three too); a
changed decision is final at its own commit;
`docs-consistency` pushes at its close, after its fixes are committed — on
every verdict, also with nothing to fix. Every later stage — the plan, its run, the UI tests,
the audit, the release — runs it at its close too, and so does every stop (`references/pause-and-resume.md`):
before the push the session commits this iteration's reports by path — the script commits nothing: it sends what is committed and lists what stayed out — and names the reports the stage wrote itself, `push_branch.py . --own <report>…`: a stage whose report is not in git has not reached the others (`references/service-version.md` → The iteration's files in git). Until
the first close or stop, drafts are only on this machine. The whole branch goes, `work`'s code included, so a stage
closed or stopped here goes on from any machine; `main` stays untouched until the user, who reviews
the result first, merges the branch on GitHub and pushes the tag `v<version>`
— no skill opens a PR or merges. The
script pushes `iteration/<version>` to `origin` when the project has one,
after taking the others' commits (`git pull --rebase`); never `main`, never a
tag, never `--force`. Its one line goes into the message. Exit 1 (no access,
no network) is no stop — say it with the command it prints. On the rest nothing was pushed. Exit 2 has two meanings, its line
says which: the others' commits conflict with these — a question to the user before anything else; or a rebase, a merge or a
cherry-pick stands halfway in this folder — finish or abort your own, never another session's: repeat later, then ask the user.
Exit 3 (a document fails `doc_check.py`, or `U<n>-returned.md` quotes a secret) — fix what it names the way it says, run it again; exit 4 (an `--own` report is missing or
not committed) — write it or run the command it prints, and run it again.

For a **gate**, three options, always in this order: run it, skip it and
go on, stop. For an **offer**, two: yes, stop. Where the project can do without the offered stage — the stands, CI, the document
set check, the UI run, the audit, the release kit, the operations document — a no stands between them
(each text has its own words for it): go on to the next stage of the chain and **record the refusal at once**. Until
the close it lives nowhere else, and the next session would offer the stage again: add `"<version> · <stage> ·
<reason>"` to the list `"declined"` of `documentation/.dev-pipeline.json` (Edit, the file's other keys kept; the reason
in the user's words, «пользователь отказался» when they gave none — do not ask for one; stands no check needs: «не нужны — <почему>», which keeps CI on offer) and commit the file by its path.
The stage is its word, never its number, which moves when a stage is added: `стенды`, `CI`, `сверка документов`,
`UI-тесты`, `аудит`, `комплект`, `эксплуатация`.
`scripts/where_am_i.py` prints these lines: such a stage is not offered again in this iteration, and when the user asks
for it themselves, run it and remove its line. The close copies the reasons into the summary (`references/summary.md`).
The words of each option are in
`references/transition-texts.md`; the letters never move.

The first option runs that skill now and follows it. When it returns, go to
the next unrun transition in the row: the next gate, then the offer. A
skip on a gate records it (see "Two kinds of transition") and goes to the
next transition the same way. «Остановиться» stops the sitting. A
message that answers neither is not a choice
(`references/question-format.md` → Answers). Start no skill the user
did not pick, here or by the iteration's choice. Do not ask the following transition in the
turn of the one just answered, except after a skip.

No menu of every remaining stage; "ok" on a summary is not a yes.

When a gate produced findings the user chose not to apply, say which gate
and what is outstanding in the next question's chat block. User-deferred
review items live in `open-questions.md` beside that document, not inside the
contract document.

`grill-me` and `doc-review`, when a stage invoked them as a gate, and
`plan-review`, which `plan` runs on its own, report and return. They do not ask the next transition. The stage
that called them asks. When the user opened one of those gates directly,
that gate asks the next transition itself, using this section.

## Secrets

Binding on every stage. A key, token, password or connection string never
enters the pipeline's files — no document, agent packet, commit, progress
file, command line or reply. Ask *which* provider and *whether* an account
exists, never for the value. Name it by its variable (`FIGMA_TOKEN`,
`DATABASE_URL`): the config schema marks it secret, env:doc lists it empty, and the
user writes the value into the git-ignored `.env.<stand>.local` themselves. When the user
pastes one anyway — `hooks/secret-in-prompt.sh` names its kind, never the
value — say in one line that it was not saved and is worth revoking, since
it has been in the chat; the user's words around it go on as usual. A
secret found committed is the audit's (`security-audit`, its history
scan).

## References

The references named above are read where the text names them. The rest are
read when their case comes up:

- `references/convergence.md` — fix-and-check cycles repeat until they
  pass; what keeps a round cheap and when lack of progress stops it. Read
  whenever a check sends work back.
- `references/progress-files.md` — which stages keep a progress file in
  `plans/<version>/`, its form, statuses and templates; `references/progress-keeping.md` — how the
  stage keeps it true (Edit only, the scripts, the chat line after each item, watchers). Read both
  before a stage that keeps one creates it; `references/unattended.md` → Keeping the run moving — for
  every long run.
- `references/pause-and-resume.md` — the resume note a long run (`work`,
  `ui-test-cases` mode run, `security-audit`) keeps current, and what a
  session that picks up a stopped run reads first.
- `references/two-checks.md` — the UI run and the audit side by side, one fix plan for both: at the close of `work` and in either check.
- `references/project-memory.md` — lessons, the last summary, what was found after the release: at a version's start, and when the user
  names something to do later and no version is open.
- `references/next-stage.md` — the offer at a stage's close by readiness:
  what can start now, what waits, what another session holds.
