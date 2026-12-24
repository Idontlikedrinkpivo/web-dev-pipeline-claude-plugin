# Where each gate comes from, and why it is there

Read before asking a gate question: why each gate sits on its stage and what
the question says about its cost. The last section, What is always asked, is read at a close in an iteration whose user
chose questions only at forks and stops, and before work that goes on without the user.

**`grill-me` is an exit gate, and only on stages 1 and 2.** The document is
written first. A written use case with flows and acceptance criteria is far
easier to falsify than a brief that is still prose. Whatever the grill
reverses is applied to that same document in place, before its `doc-review`
is asked about.

The question is asked on both of those stages every time. Mockups are not
grilled: the user reviews them in Figma, and the screen specs written from
them go through `doc-review`. The gate runs only when the user picks yes.
`grill-me` is frontier-driven, so a stage that settled nothing new has an
empty frontier and the session ends immediately, so the gate is cheap when
nothing new was decided.

**`doc-review` is asked on stages 2, 3, 4, 5, 10 and 11** — the SRS, the schema,
the API, each architecture document (foundation, domain model, scenarios of
an area), the screen specs, and the UI test cases. It does not start because the previous gate
finished. Its personas check a written document against itself and against
its premise.

Its cost is real and was accepted deliberately: two always-on personas per
document, plus the conditional ones — a full greenfield run dispatches on
the order of 20–35 document-review subagents, and the `doc-review-hard`
third runs on `opus`. The question says that cost as its «Минусы» line
(`references/transition-texts.md`). Trim it by narrowing
which personas activate (that lives in `doc-review`) — never by not asking.

**The mockups have two gates of their own, and neither is `grill-me` or
`doc-review`.** First the user looks at the frames: a person who sees a
screen live often wants something changed, and the change reaches the SRS,
the schema and the API — so it is asked the moment the frames exist, before
anything is built on them (`ui-design` → Gate and next stage). Then the
screens are checked against the business requirements and the SRS
(`docs-consistency` → Early mode): a use case with no screen, a screen with
no use case, an exception flow with no frame. `ui-design` checks the same
coverage while it draws, but from its own plan; this check is an
independent read, after the user's changes landed. It is one `sonnet`
dispatch over three documents. Both run in any order of the branches; in
the screens-first order the backend branch waits for them
(`references/branch-order.md`).

**`docs-consistency` is stage 12, where the branches meet.** Each
`doc-review` reads one document; nothing else reads the SRS, schema, API,
architecture documents and screen specs together, and a contradiction
between two of them otherwise surfaces in `work` as a unit that cannot
satisfy both. It is one `sonnet` dispatch over the whole set. On an increment it is offered again whenever a document of
the set changed after the last check (`where_am_i.py` says «после
сверки», `references/where-am-i.md`).

**`plan-review`, not `doc-review`, is the gate on stage 13 — and it is not asked.** By the plan every product decision is settled in the documents, so `plan` runs the review itself and fixes what it finds round by round until it passes; only a `STOP` (the documents have a gap) or a cycle that stops making progress comes back to the user. A plan is a work order, not a contract: the questions that matter are
whether a unit lands as one green commit, whether `Зависит от` forms a DAG,
whether a grade is calibrated, whether every invariant and acceptance
criterion is covered by some unit. `doc-review` has no persona for any of
that, and its classifier has no type for a plan.

## What is always asked

The user may choose to be asked about transitions only at forks and stops (`SKILL.md` → Asking before a transition). What
that leaves out is narrow: a transition whose text has only «Да» and «Остановиться». There is one way on, so the question finds
out nothing, and «стоп» works at any moment. **Any other answer makes it a question**, because then a path, a price or a
risk is being chosen, and that is the user's. A question this table does not name is judged by the same test.

**A document's review is refused only by the user's words about the review itself.** Anything else they say of the document or
of the stage is not a refusal, so the question is still due: the review looks for what reading does not show.

The same table serves work that goes on without the user (`references/unattended.md`): its last column is what they are asked
before the start instead of at each moment. It is the one list for both, so what is the user's in one is never passed over in
the other; a row is added or changed here.

| Always asked | Why it is a choice | Without the user: asked before the start |
|---|---|---|
| **The order of the stages**: the screens first or everything at once after the SRS; any close where two or more stages can start | each order has its price in rework | the screens first — the design branch then waits for the user's look / everything at once |
| **The stack of a new project**, when nobody named it (`clean-architecture-design` → `references/stack-proposal.md`) — in place of «Проектируем архитектуру?» | the languages differ in what is ready-made for them and in who can maintain the code | the server part: Python и FastAPI / TypeScript и Fastify / Go / the one the requirements point to — and when they point to none, that iteration stops with the question |
| **The gates of a document**: the interview and the review of each document, one more round of a review | time and part of the limit against mistakes found late | which run without asking (`doc-review`, `docs-consistency` are recommended; `plan-review` always runs), which are skipped |
| **The pictures of the requirements before the SRS**: who does what, the statuses (`diagrams` → `references/picture-first.md`) | a wrong role is a sentence here and a rewrite later | nothing: the SRS is written at once, its pictures are drawn after it and shown at the close |
| **The user's look at the mockups** | only they know what they wanted to see | nothing: the design branch waits for them |
| **A stage that can be refused**: the stands, CI, the check of the documents against each other, the UI run, the audit, the release kit, the operations document | the product can go out without it, with a risk the user takes | each: run / skip, with the reason; the UI run and the audit also «only at the last iteration». With the user here one question covers those two (`two-checks.md`), but each has an answer of its own here, and with both «run» they go side by side. The audit's live check (Shannon, `security-audit` → `references/live-pentest.md`): run when it is set up / skip — skip when not asked, it spends the user's own model budget. The stands and CI are items of that message like the rest, with «собрать» and «подключить» as the recommended answers: without the stands the code's browser suite, the UI run and CI have nothing to run on. Answers collected before these items existed do not hold them, and silence is not a yes: that iteration stops with the question |
| **No stand where one is needed**: the browser suite at the end of the code, the UI run, CI whose checks need a service and have no stand to mirror | building it takes a stage, going on leaves the screens or the code unchecked | build the stands / go on and name it at the close; for CI «go on» is a refusal of CI. Not in the answers → that iteration stops with the question |
| **A program a check needs is not on this machine**, and Docker cannot replace it (`missing-tool.md`) | it is their computer; without the program the check does not run | skip: nothing is installed, the report names the check |
| **A check that is not finished**: the browser tests stand still while the audit waits for the test stand; the release kit is next, and a check still runs or nobody looked at its fixes, or the kit's images are not the checked ones (`two-checks.md`) | waiting costs time, going on costs a run from the start or lets unchecked code out | nothing: «run» was the answer, so the tests go on from their note, and the checks are finished before the kit. The tests stand still once more, or a check cannot be finished → that iteration stops with the question |
| **A defect in the released version while the next one is open** (`work` → `references/chat-change.md` → A defect in the released version) | a patch reaches people now and stops the open version; without it they wait | into the open version, and named in the report to the user / a patch at once. Not in the answers → the open version: a release is the user's |
| **What to fix**: a review's findings, the discrepancies of a check, failed tests, the audit's rows; and how — as hotfixes or through the plan | leaving one as it is accepts the defect | all / only what blocks, the rest listed at the close; the rows of the UI run and the audit go into one fix plan when both have ended (`two-checks.md`). Small defects of the UI run: hotfixes / the fix plan — the plan when not asked (`work` → `references/chat-change.md` → Rows of an acceptance report) |
| **A gap in the documents**: a question no document answers, a finding against a settled decision, a stage sent back to rewrite its document | the answer is what the product does | stop that iteration and go on with the next / take the recommended option and record it as a changed decision / stop the whole chain |
| **A technical detail no document settles**, invisible in the product — until the user hands them over | some users want to know how it is built | take the recommended option and list them at the close (`subsessions.py … technical self "<слова>"`) / ask, the branch waits |
| **Rounds without progress** (`references/convergence.md`) | go on, take it over or stop: money against a result nobody can promise | nothing: it stops the iteration |
| **The release**: the version's number, the tag when the branch cannot be sent, a merge before the close, others' commits that conflict | it names what other people receive | each version's number, and where it starts: on top of the closed one's branch (`open_iteration.py <version> --base iteration/<closed version>`), so the chain goes on / wait until the user merges it into `main`. The merge and the tag's push stay theirs; the rest waits |
| **Which sessions to open** (`references/parent-session.md`) | a stage left out does not start by itself; the app opens sessions only in the user's turn | the list of each iteration's stages. The answer settles the list only: the sessions themselves open in a turn the user began (`references/unattended.md` → Parent and nested sessions) |
| **Coming back**: «где я», «что дальше», «продолжим» after a stop | the work stood still, and what the user wants may have changed | nothing |
| **Only before work without the user** | nobody is there to ask on the way | the e2e scope: the whole suite / the areas touched; which of the promised browsers the UI run takes (`ui-test-cases` → `references/which-browsers.md`) — no answer: the last version's choice, and with none all the promised ones; the runs after fixes and the full set before the tag take the same ones, with no question; dependency updates a stage proposes: patch and minor / ask later; what stops the whole chain: a P0 security finding, data loss on a stand, a red suite after its fix rounds, a limit of cost or time they name |

The other questions are not transitions and no choice about transitions touches them: the stages' own questions, who runs
the design, the route of a request (`references/entry.md`), the files to remove at the close, the app's permissions.
