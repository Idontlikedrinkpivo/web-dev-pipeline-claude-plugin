---
name: executor-catalog
description: >-
  Internal: which agent runs each executor and how it is dispatched; read before dispatching a dev-pipeline agent.
---

# Executor Catalog

Plans name **executors**. This file says **who** each executor is and **when**
it runs: its tier, its branch, and the skill that dispatches it. **How** it
runs lives in one agent file per row, `_agents/<name>.md` in this skills
folder: the model, the effort, the tools, and a short system prompt. The
agent's name is the row's Name. A model rename, a price change, or an effort
change edits one agent file and nothing else; no plan is rewritten, no skill
hardcodes a model.

This file is what a stage needs at dispatch time. Why each row has its model
and effort: `references/model-economics.md`. How to add, retire, or re-point a
row: `references/maintaining.md`. Neither is needed to dispatch.

**A name belongs to its branch** (the table's Branch column): a name borrowed
from another branch because its tier looks right is a failed dispatch — it runs
the right model on the wrong packet.

## Names: skills and agents carry the plugin prefix

Everything in this set ships as the `dev-pipeline` plugin. In the text of
any skill, a short name — `work`, `plan`, `screen-spec`, `impl-ui` — means
the one from this plugin. Whenever a skill is **invoked** (the `Skill`
tool) or an agent is **dispatched** (the `Agent` tool), use the full name:
`dev-pipeline:work`, `dev-pipeline:impl-ui`. A short name in prose is for
reading; a full name in a call is for routing, so a same-named skill or
agent from elsewhere never runs instead (Dispatch contract → `subagent_type`).

## The catalog

Every row names its dispatcher; a row nobody dispatches is deleted. Every Name
is also an agent, dispatched as `subagent_type: "dev-pipeline:<name>"`; its file, not this
table, holds the model and effort.

| Tier | Branch | Name | Dispatched by | Runs |
|---|---|---|---|---|
| **0** | code | `mechanical-worker` | `work` (unit or nested) | renames, moves, config values, regeneration, applying a settled shape to N sites; also the fix-it hand for a mechanical review finding |
| **Low** | code | `impl-lite` | `work` | transcribing a fully specified artifact into working code against an existing local pattern — including README / changelog / doc-comment units |
| **Mid** | code | `impl-medium` | `work` | closing the local decisions a Mid unit leaves open, then proving them |
| **High** | code | `impl-hard` | `work` | designing the missing part inside given boundaries: auth, money, transaction and idempotency shape, cross-cutting contracts |
| **Escalation** | code | `impl-critical` | `work` (escalation only) | the tier above High, for a unit that `impl-hard` returned as too hard, or whose review gave a signal (Escalation, below); it repeats while each round makes progress (`pipeline` → `references/convergence.md`). A stronger model than `impl-hard`, with the previous report. Not a retry of `impl-ui` |
| **UI** | code | `impl-ui` | `work` | frontend that implements a screen spec citing a Figma `nodeId`: the screen and its states, or a component whose shape comes from that frame; or the theme unit that carries the `🎨 Tokens` variables into the theme file after a `ui-design` restyle or System. Any grade. A retry stays on this row. UI units run in parallel only after the foundation unit (`work` → `references/parallel-waves.md`). Not a Figma drawing (`figma-sonnet`, `figma-opus`) |
| **Mid** | review | `review-medium` | `code-review-unit` | a Mid unit's diff against its unit spec; also the batched pass over accumulated Low units |
| **High** | review | `review-hard` | `code-review-unit` | adversarial review of a High unit — deliberately not the implementer's alias |
| **Run** | review | `review-full-plan` | `code-review-full` | once per run: cross-unit drift, aggregate invariant/AC coverage, критерии готовности, over the whole branch diff |
| **Handover** | docs | `handover-checker` | a nested session of `pipeline`, at its stage's close or hand-over | the stage's conversation (a digest) against the files it wrote: each decision the user settled in the chat that no file holds, quoted. Read-only, one dispatch per close, continued to check its own findings again (`pipeline` → `references/handover-check.md`) |
| **Feedback** | plugin | `session-reviewer` | `reflect` | for the plugin's author at a stop and after the tag, for others on request: one dispatch per session digest, finding where the plugin itself worked badly, with the user's quotes, and the project's lessons seen on the way. Read-only |
| **Audit** | security | `security-auditor` | `security-audit` | once per iteration, over the whole application: one dispatch per area tracing each operation from route to data, one for the application-wide settings and the scanner findings, one `MODE verify` that tries to disprove the P0/P1. Read-only |
| **Audit** | code | `code-auditor` | `upgrade-code` | on request, over an existing project: one dispatch per module and one for the design documents, judging technical decisions against the plugin's design and stack rules — every deviation with file:line, the rule, how it should be and what fixing it touches. Read-only |
| **Mid** | plan-review | `plan-review-medium` | `plan-review` | the structural half of a plan review: dependency graph, parallel safety, files completeness, citation integrity, coverage ledger, executor validity, existing work, live service, upgrade over the last release, мутации, service version, unit size, plan hygiene |
| **High** | plan-review | `plan-review-hard` | `plan-review` | the judgment half: whether a unit can land green alone, whether its grade survives the cascade, whether a scenario is writable before the code |
| **Low** | docs-review | `doc-review-low` | `doc-review` | coherence and feasibility: the document agrees with itself. Always on |
| **Mid** | docs-review | `doc-review-medium` | `doc-review` | design language and scope, when those signals are present — not whether the premise is right |
| **High** | docs-review | `doc-review-hard` | `doc-review` | premise, security decisions, or falsifying the document |
| **Set** | docs-review | `docs-consistency-checker` | `docs-consistency` | the finished document set read together: traceability both ways and one meaning per name, field, enum, number, status, error, and role. Read-only, one dispatch per check |
| **Write** | requirements | `srs-author` | `srs-writer`; `grill-me` called directly on an SRS (`MODE grill-reversal`, at the close); the session for a decision changed after the SRS was finished (`pipeline` → `references/decision-changes.md`) | settles the SRS, including a grill-reversal pass. No grade cascade. The session asks and grills. Prints the file itself (Nesting → `doc-typist`) |
| **Low** | design | `design-lite` | `clean-architecture-design` (every mode: foundation, domain model, scenarios of an area), `db-schema-design`, `openapi-spec-generator` | judgment for a bounded one-table / few-operation / plain-CRUD document. Prints it itself |
| **Mid** | design | `design-medium` | same three | close local design decisions for a Modest / one-slice document. `doc-typist` prints it |
| **High** | design | `design-hard` | same three | Full-trigger, security-heavy, or cross-section design judgment. `doc-typist` prints it |
| **Low** | plan-writer | `plan-lite` | `plan` | slice a fully bounded increment along seams the design already drew. Prints the plan itself |
| **Mid** | plan-writer | `plan-medium` | `plan` | close the remaining slice and grade decisions. `doc-typist` prints the plan |
| **High** | plan-writer | `plan-hard` | `plan` | Full-trigger, security, or cross-section slicing. `doc-typist` prints the plan |
| **Print** | docs | `doc-typist` | nested by `design-medium`, `design-hard`, `plan-medium`, `plan-hard`; dispatched by the session for a changed decision, a print defect or a check's lines, and by `grill-me` called directly on another contract document or a plan (Nesting) | prints a document those rows already settled, including `open-questions.md` rows the settlement named, or edits a finished document for a decision the user changed or a print defect the session spelled out (`MODE revise`). No new decision |
| **Draw** | docs | `diagram-artist` | the session that owns the document, by `diagrams` → Dispatch: at a stage — before the document in the business requirements and the SRS, after it elsewhere — for a changed decision, for «нарисуй схему» | the diagrams of one document, or of its agreed outline, in one style, and the lines that embed them; changes no text of the document. Never nested by the document's writer |
| **Read-only** | any | `code-explorer` | `plan` (inventory of the code an increment or a brownfield plan reaches), `grill-me` (facts), `brainstorm` (scout and claim verifier) | locating patterns, files, and call sites in a repo whose code *is* the design; never edits |
| **Edit** | figma | `figma-sonnet` | `ui-design` | elements added or changed on frames that already exist, or those frames restyled to a chosen visual direction or brought to the design system with the look unchanged. Not a new screen and not a redesign |
| **Build** | figma | `figma-opus` | `ui-design` | frames from an empty file, a new screen, or a redesign of an existing screen, from the SRS; the style tiles of a visual direction |
| **Write** | screen | `screen-writer` | `screen-spec`; the session for a changed element, text or state of a finished screen (`pipeline` → `references/decision-changes.md`) | one front-end spec per screen from the frames and the OpenAPI contract; writes the file itself; decides no behaviour the frames did not |
| **Write** | ui-test | `ui-test-writer` | `ui-test-cases` (mode write); `docs-consistency` and `screen-spec` (`MODE increment`, cases whose trace broke); the session for a changed expected result (`pipeline` → `references/decision-changes.md`) | user test cases from SRS acceptance criteria and screen specs; decides no behaviour |
| **Run** | ui-test | `ui-test-runner` | `ui-test-cases` (mode run) | Playwright tests from the cases, run against the app started locally, screens compared with frames; never edits app code |

`plan` writes only names from `references/assignable-implementers.md`;
`plan-review` checks that list, not this table.

## Dispatch contract

Every skill in a `Dispatched by` cell calls its row with Claude Code's `Agent`
tool like this. Consumers point here instead of restating it.

- **The row picks itself.** The grade, the cascade, or the routing table below
  names the row; dispatch it. Do not ask the user which row or model to use.
  Instead, the stage's closing report names every row it dispatched, with the
  grade when a cascade picked it (`Mid · plan-medium`), so the user sees who
  did the work.
- **`subagent_type` is `dev-pipeline:<Name>`, and the call passes no
  `model`.** The plugin namespace keeps the row unambiguous when another
  plugin or a personal agent has the same short name (`impl-ui`,
  `review-hard`). The bare name is only the fallback for a setup without
  the plugin (`install.sh`) or a test harness that passes agents directly —
  use it only when the `Agent` tool lists no `dev-pipeline:` form. A `model` on the call overrides the agent file, so the
  tier would silently run whatever was typed instead of what its file says.
  Never `general-purpose`, `Explore`, or another built-in agent: those carry
  none of the row's model, effort, tools, or prompt.
- **Before every `Agent` call, show the resolved row in this turn** — one line
  the user reads, in the user's language around the untranslated names
  (`pipeline` → Names): «Запускаю `Name | subagent_type`», prefixed with the
  grade when a cascade picked the row (`Mid | design-medium |
  dev-pipeline:design-medium`). It is not a working note: the user sees who
  does the work, and writing it makes you check the row before the call. You
  may append the model and effort read from the agent file (`· opus · high`);
  copy them from the file, never from memory.
- **A model the user names.** Only when the user, on their own, names a model
  for this dispatch — a Claude alias (`haiku`, `sonnet`, `opus`, `fable`) or a
  full Claude model id — dispatch the same row and pass that value as `model`
  on this call only; the file's effort, tools, and prompt still apply. The line
  says so: `design-medium | dev-pipeline:design-medium | model override:
  sonnet (user; file: opus)`. Never `inherit` or the session model, and never the
  implementer's alias on a review row — refuse those with the reason. The
  override is this dispatch only; an escalation goes back to the file.
- **A rejected `subagent_type`:** retry once with the bare name. If both are
  rejected, the agent is not installed.
  **Stop** and tell the user to install or update the `dev-pipeline` plugin
  and restart the session. Not `install.sh` on top of an installed plugin:
  it installs every skill a second time. Do not fall back to
  `general-purpose` with a hand-typed model, and do not do the row's work on
  the session model.
- **Paths, not pasted documents.** A packet names what the agent reads from
  disk — the documents, their parts, the plugin's own files — by path, and
  pastes only what is on no disk: the user's answers and the decisions of
  this session, and the session's own short derivations (a ledger, a list
  of findings, the few rows one unit cites). A secret's value is never in a
  packet — its variable name is (`pipeline` → Secrets). A pasted document is paid on
  every dispatch, and a long one arrives cut. A split document is named by all its parts: the SRS is
  `srs.md` and every `areas/*.md`, the API `openapi.yaml` and every file
  under `paths/` and `components/`, the schema `schema.md` and
  `migrations/`.
- **`SKILLS ROOT` is absolute.** The agent works in the project; the plugin
  sits elsewhere (its cache). Every packet that names a plugin file carries
  `SKILLS ROOT`: the absolute folder that holds this plugin's skills — the
  parent of the dispatching skill's base directory, the `Base directory for
  this skill` line printed when the stage loaded. `SKILL` and every
  `<skill>/references/…` path in a packet or in a skill the agent reads
  resolve under it; a repo-relative path to a plugin file is not found.
- **Parallel dispatches** (a `work` wave) each pass `isolation: "worktree"` so
  workers never share a working directory, and carry `START COMMIT`: the worker
  checks its worktree stands on it before it starts. A worker never commits, so its
  worktree branch carries nothing: each worktree's changes come home as a
  patch, applied and committed one unit at a time (`work` →
  `references/parallel-waves.md` → Bring the wave home).

```
Mid | impl-medium | dev-pipeline:impl-medium
Agent(subagent_type: "dev-pipeline:impl-medium", prompt: <worker packet for U4>)
```

Wrong: `Agent(subagent_type: "general-purpose", model: "sonnet")` — the row's
effort, tools, and prompt are gone and the model was typed from memory. Also
wrong: `Agent(subagent_type: "impl-medium", model: "sonnet")` when the user
named no model — the `model` overrides the file.

**Slug hygiene.** A model alias is written in exactly one place: the `model:`
line of the row's agent file. No plan, packet, skill, or dispatch line carries
one — a model in a plan is a `plan-review` finding. If the harness rejects the
alias in an agent file, that is a **stop**: do not edit the file to a
neighbour, do not pass a different `model` on the call, and do not fall back
to the session model or `general-purpose`. Report the file, the rejected
alias, and the tier, and let the user re-point that file.

**Scope.** This catalog routes pipeline dispatch only. Work outside the
dispatching skills — a question, a debugging detour — runs on the session
model, unrouted: grading is a planning-time decision recorded in a plan or a
design grade. A change to the product's code the user asks for in chat
between runs is not such work: it goes through `work` → A change asked in
chat outside a run (an executor, a review, the affected tests), never
straight from the session into a commit. Ad-hoc work heavy enough to want
routing is heavy enough to be a plan.

### Short reports

An agent's last message — its report — comes back into the dispatching
session and stays there, paid on every later call. It is about 2,000
characters: the packet's fields, one line each where they allow; what is long
(lists, evidence, reasoning, a file-by-file account) goes to a details file
under `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/`
whose path the report gives. What needs the session's decision is never only
in that file (`pipeline` → `references/context.md`).

**A read-only row decides nothing in a file.** Its findings, what it ruled
out and what it could not check stay in the report whole, in the packet's
fields: the session merges findings by those fields, and a dismissal it
cannot see is raised again next round. `code-explorer`'s answer is the same:
it comes back whole, and the caller saves what it needs on disk.

A reviewer's or auditor's details file is an optional attachment for
reasoning and long evidence. The caller names it in the packet's `DETAILS
FILE`: an absolute path of this dispatch alone — parallel reviewers given
only a folder would pick one name and overwrite each other — and makes its
folder first (`mkdir -p`), since these rows may create nothing else. A
report with `none` there is complete: two live runs of an executor left the
file unwritten though the packet named it.

**A check the agent could not make reaches the user.** A report whose first
line says «Figma недоступна…» or «Не сверено с документацией…» describes work
that looks finished; only you can tell the user it was not compared. Say it in
your next message, filling in the angle brackets:
- «Экран <название> не сверен с макетом: не было доступа к Figma. Он сделан по
  ТЗ на экран, но внешний вид может отличаться. Подключите Figma командой
  `/mcp` — и я сверю.»
- «В документе <название> один факт не проверен по официальной документации:
  <что>. Она была недоступна. Пока считайте его предположением.»

## Nesting

A dispatched row may hand work to one nested target; nested targets dispatch
nothing further (session → row → nested target). A nested call follows the
Dispatch contract like any other, with no `model`.

- **`mechanical-worker`** — a code unit's implementer may hand out the typing
  named in the plan's `Что делает вложенный` and keep the decision. `plan` may name only
  this nested target. It pays off when the mechanical part is settled and
  repetitive; two files is not worth the dispatch.
- **`doc-typist`** — the writers on Opus (`design-medium`, `design-hard`,
  `plan-medium`, `plan-hard`) hand the printing here after the document's
  decisions are settled: a long document's output tokens are the expensive
  part, and the typist prints them on Sonnet. Packet:
  `references/doc-typist-prompt.md`. The writers already on Sonnet —
  `srs-author`, `design-lite`, `plan-lite` — **print the document
  themselves**, by that packet's RULES, and report `DELEGATED none`: the
  same model printing gains nothing, and a nest costs two minutes a document
  and a fresh agent's start (`references/model-economics.md` → What an
  agent starts with). The
  session does not ask about it, and a plan file never names it. Direct
  dispatches, all `MODE revise` with one `SETTLEMENT` line per change:
  - a decision changed after its document was finished — the user already
    settled it (`pipeline` → `references/decision-changes.md`); the
    reversals of a `grill-me` called directly on a contract document or a
    plan are such decisions, sent once at the grill's close
    (`grill-me` → When the user invoked this directly);
  - a print defect the session found when it inspected a printed document
    and can state as a finished line: a column `note:` with its text from
    the SRS, a `redocly lint` error with its fix at the JSON pointer, a
    broken link. Sending such a defect back to the writer pays an
    Opus round for typing. A defect whose fix needs a decision — a missing
    response, a table, a rule — goes back to the writer;
  - **a check's lines** — `doc_check.py`, `redocly lint`, `table_docs.py
    --check`, `check_spec.py` — three or more in a document's body, each
    sent as one `SETTLEMENT` line with the check's text and the fix it
    names; the session reruns the check on the report. One or two lines the
    session fixes itself (a dispatch costs more than two Edits), and so it
    does lines in what it wrote itself — the stamp's `version`, `updated`,
    journal rows and pins. A line whose fix needs a decision is the
    writer's, as above.

  **The typist cannot be started** — the call is refused, or the tools list no
  `Agent` or no such agent. Whoever was to dispatch it prints the document
  themselves, by that packet's RULES, as on `PRINT self`, and a writer
  reports `DELEGATED none — <why it did not start>`. That report is accepted:
  the document is whole, it only cost more. One try is enough, a refusal does
  not change on the second. A typist that started and printed badly is not
  this case: it gets its one correction dispatch.

| Rule | Why |
|---|---|
| Only those two are nested targets, and the typist only under a writer on Opus | anything else has judgment that does not delegate cleanly |
| Nesting never raises capability | a harder document gets a higher writer, not a smarter typist; a harder unit gets a higher `Исполнитель` |
| The parent owns the output | it reads the file and may re-dispatch the typist once. It does not type the correction, unless the typist cannot be started |
| The parent does not paste the finished document | that spends the output tokens the nest exists to save. The prompt carries a settlement — one line per decision — plus paths to read |
| Deciding what a test asserts never nests | `mechanical-worker` may only replicate an assertion the implementer already wrote across N settled cases |

**A two-phase unit is one executor, twice.** Both phases of a `work` two-phase
dispatch go to the unit's named implementer and count as one round of that
unit (`work/references/two-phase-dispatch.md`); how many rounds a unit gets
is `pipeline` → `references/convergence.md`, nowhere else.

## Escalation

**A question is not a failure.** A writer row — `srs-author`, a `design-*`
or `plan-*` row, `screen-writer`, `ui-test-writer` — that returns `BLOCKED`
with a question only the user can answer (an engine, a status the SRS left
open, a classification) is not escalated: a higher tier would answer it by
guessing, and the user would never see it. Ask it in the chat, one question
per message (`pipeline/references/question-format.md`), do the same
with the further ones its QUESTIONS names «открыт», add the answers to the
packet's answers slot, and dispatch the same row again, once. Only a
`BLOCKED` without such a question, or `HARDER_THAN_EXPECTED`, moves up a
tier.

**What moves a code unit up one tier, at once:** its executor returns
`BLOCKED` on difficulty or `HARDER_THAN_EXPECTED`; or a review, the unit's own or
the final one, gives a
signal — `NOT_FIXED` (a finding still stands after its fix) or
`WRONG_APPROACH` (the solution has to be built differently); or a round closed
none of the findings sent back, signal or not. Any other
finding is fixed by the same executor, continued in its own conversation
(`work/references/fix-rounds.md`): most are closed in one round by the one who
wrote the code, and a tier up for each would pay a new reading of the unit for
nothing.

| The unit is at | One tier up | What changes |
|---|---|---|
| `mechanical-worker` (a grade-0 unit) | `impl-lite` | model and effort |
| `impl-lite` | `impl-medium` | effort |
| `impl-medium` | `impl-hard` | same model and effort: a fresh start, with the report of what failed |
| `impl-hard` | `impl-critical` | model |
| `impl-critical` | none | the premise check, two approaches, then the user (below) |
| `impl-ui` | a fresh `impl-ui` | a fresh start with the report; nothing is above it, so it repeats while there is progress, like `impl-critical` |

A `mechanical-worker` that only applied a review fix to somebody's unit is not
on the ladder: a fix of its that did not land goes to the unit's own executor.
Document writers have their own ladders, in their complexity files.

- Re-dispatch carries the previous attempt's report — what was tried, what
  failed, what it observed. A blind retry buys nothing.
- `impl-critical` is terminal. There the unit repeats, with every previous
  report, while each round makes progress; when progress stops it is a
  **stop** — the unit is under-specified or the design is wrong, and both
  belong to the user (`pipeline` → `references/convergence.md`).
- `impl-critical` runs on a stronger model than the rest of the branch, as a
  trial (`references/model-economics.md` → `impl-critical` on Opus).
- At `impl-critical`, when the premise check finds the unit's approach
  itself false, the next round dispatches two `impl-critical` with two named
  approaches from one base commit; the tests pick the winner
  (`work/references/two-approaches.md`).
- Where an escalation is recorded: `work` Step 6. If the same *kind* of unit
  escalates repeatedly across runs, fix the cascade in
  `plan/references/complexity.md`, not the individual grades.

## Routing

Each dispatching skill owns *what* its executor does; these tables own only
*who* runs it. Do not do a row's work on the session model to "save a
dispatch", and do not replace a failed dispatch with the session.

### Review routing

| Unit grade | Review (`code-review-unit`) |
|---|---|
| 0 | none — the orchestrator's diff inspection is the review |
| Low | none per unit; one `review-medium` pass over the batch |
| Mid | `review-medium` on the unit diff |
| High | `review-hard` on the unit diff, plus a second risk pass |
| an `impl-ui` unit, any grade | its own pass — `review-medium` at 0, Low and Mid, `review-hard` (and the risk pass) at High; never a batch and never none (`code-review-unit` → Step 3. Dispatch by grade) |

The whole-run review is one `review-full-plan` pass over the whole diff per
run (`code-review-full`), never doubled and never re-dispatched with a
`model`. Its re-reviews read only the fix commits and repeat while each
round makes progress (`pipeline` → `references/convergence.md`); a second
pass over the whole diff is not done.

### Plan-review routing

| Half | Executor | Lenses |
|---|---|---|
| Structural | `plan-review-medium` | dependency graph, parallel safety, files completeness, citation integrity, coverage ledger, executor validity, existing work, live service, upgrade over the last release, мутации, service version, unit size, plan hygiene |
| Judgment | `plan-review-hard` | commit atomicity, grade calibration, test-first writability, cross-unit rules |

Never point the judgment half at `plan-review-medium`: arguing with a grade is
the same work that produced it.

### Document-review routing

| Persona | Executor |
|---|---|
| `coherence-reviewer`, `feasibility-reviewer` | `doc-review-low` |
| `design-lens-reviewer`, `scope-guardian-reviewer` | `doc-review-medium` |
| `product-lens-reviewer`, `security-lens-reviewer`, `adversarial-document-reviewer` | `doc-review-hard` |

`doc-review` decides which personas fire. Do not point a hard persona at a
lower row to save a dispatch.

The whole-set check is not a persona: `docs-consistency` dispatches
`docs-consistency-checker` once, and never a `doc-review-*` row in its
place.

### SRS-writer routing

Every SRS goes to `srs-author`; no grade. Grill reversals are a second
dispatch of the same row, which edits the file itself: one
dispatch at the grill's close carrying the whole ledger — every reversal in
`REVERSALS`, every deferred question in `DEFERRED` — never one per round.
Packet: `references/srs-writer-prompt.md`.

### Design-writer routing

| Grade (`references/design-complexity.md`) | Executor |
|---|---|
| Low | `design-lite` |
| Mid | `design-medium` |
| High | `design-hard` |

The writer settles the document and prints it by the
packet's `PRINT`: Mid and High nest `doc-typist`, Low prints itself
(Nesting). Packet: `references/design-writer-prompt.md`.

### Plan-writer routing

| Grade (`references/plan-complexity.md`, not the unit cascade) | Executor |
|---|---|
| Low | `plan-lite` |
| Mid | `plan-medium` |
| High | `plan-hard` |

The writer settles the units and prints the file by the packet's `PRINT`:
Mid and High nest `doc-typist`, Low prints itself (Nesting). Packet:
`references/plan-writer-prompt.md`.

A revise after `plan-review` is graded separately, by its blocking
findings, not by the plan: `references/plan-complexity.md` → Grading a
revise. A plan graded High whose review asks only for spelled-out text
fixes is revised by `plan-lite`.

### Figma routing

| Situation (`ui-design` decides) | Executor |
|---|---|
| Empty file, a new screen, a redesign, or the whole interface redrawn on a new page | `figma-opus` |
| Style tiles for choosing the visual direction (`MODE direction`) | `figma-opus` |
| Elements only, on frames that already exist | `figma-sonnet` |
| The existing frames take a chosen visual direction; structure, texts and ids stay (`MODE restyle`) | `figma-sonnet` |
| A file drawn before the design system is brought to it, the look unchanged (`MODE system`) | `figma-sonnet` |
| Renaming a designer's layers by action and adding annotation frames (`MODE rename`, nothing visible changes) | `figma-sonnet` |

Packet: `references/figma-packet.md`.

### Screen-spec routing

Every screen spec goes to `screen-writer`; no grade. Packet:
`screen-spec/references/writer-prompt.md`.

## References

- `references/assignable-implementers.md` — the only names `plan` may write.
- `references/worker-prompt.md` — the packet a code executor receives and the
  report it returns (used by `work`).
- `references/design-complexity.md`, `references/plan-complexity.md` — the
  cascades that grade a design document and a plan.
- `references/srs-writer-prompt.md`, `references/design-writer-prompt.md`,
  `references/plan-writer-prompt.md`, `references/doc-typist-prompt.md`,
  `references/figma-packet.md` — the writer and Figma packets;
  `diagrams/references/artist-prompt.md` — the `diagram-artist` packet.
- `security-audit/references/auditor-prompt.md` — the `security-auditor`
  packet; `upgrade-code/references/auditor-prompt.md` — the `code-auditor`
  packet.
- `references/model-economics.md` — why each row has its model and effort, and
  what was measured. Read before re-pointing a tier.
- `references/maintaining.md` — adding, retiring, or re-pointing a row.
- `_agents/<name>.md` — one agent per row: model, effort, tools, short prompt.
  `_agents/README.md`, `install.sh`, `.claude-plugin/plugin.json` — the two
  ways to install them.
- `doc-review` (skill) — the personas and their packets.
