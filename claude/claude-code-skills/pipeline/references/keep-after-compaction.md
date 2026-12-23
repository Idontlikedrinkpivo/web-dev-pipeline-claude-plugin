# What a stage must not lose after a compaction

Printed by the session-start hook after a compaction (`scripts/keep_rules.py`): the section of the stage skill the
session ran last, found in its transcript. A compaction keeps a summary, not the skills read before it, and the
reflect reports keep finding the same rules broken right after one — a progress file written from the shell, the
security audit not offered, a question asked in a card. Each section is the few rules a stage broke after a
compaction, or would cost most to break; the stage's skill stays the whole truth — read it again. One section per
stage skill, its heading the skill's folder name; a stage with no section gets «pipeline».
The «every-stage» section is printed after the stage's own.

## every-stage

- Every line the user reads is in the user's language — answers, questions, and the short lines between tool calls
  («Коммичу.», «Ошибся — правлю через Edit.», never «Committing.»), right after a compaction too (`pipeline` → Names).
- Before the stage's close report and before its resume note goes, `pipeline/scripts/leftovers.py . --stage=<the stage's key> --remove`
  removes what the stage started; what it only shows is not removed by hand; its last line goes into the report (`pipeline` →
  `references/handover-check.md` → The stage's leftovers).
- Each container left behind by `docker run` or `docker create` carries `--name <stand>-<what>` and both labels,
  `dev-pipeline.project` and `dev-pipeline.stage`; a one-off one, `docker compose run` too, — `--rm`. The main test stand goes off only at the iteration's close.
- A decision made or changed in the chat goes into its document before the stage closes (`pipeline` →
  `references/decision-changes.md`).
- At a stage's input take the questions addressed to it (`doc-versioning/scripts/open_questions.py "$PWD" --for "<этап>"`),
  the «спросить пользователя» ones to the user first; at its close mark each settled one «Решено: <где>» and show the user
  «Решено без вас» (`pipeline` → `references/decision-changes.md` → Questions addressed to a stage).
- In a nested session a changed decision that belongs to another stage's document is not edited here: send the parent
  «РЕШЕНИЕ · <было> → <стало> · решил <кто> · владелец: <stage> · жду» (`pipeline` → `references/decision-changes.md` →
  Under a parent session).

## pipeline

- At a close read how this iteration's transitions are asked — the line «Переходы между этапами» of
  `scripts/where_am_i.py`: at every stage, or only at forks and stops; then a transition with nothing but «Да» and
  «Остановиться» is one line and the start of the stage, and everything in `references/gates.md` → What is always asked is
  still a question (`SKILL.md` → Asking before a transition).
- A question's text is taken from `references/transition-texts.md` as it stands; it goes in the chat, never in a choice card
  (`references/question-format.md`).
- A document stage ends with its close commit — `docs: <документ> <version> · review: <состояние>`, empty when
  nothing was stamped (`doc-versioning` → `references/version-birth.md`).
- The iteration closes in `scripts/close_iteration.py`'s order: audit, stamp, site, the project's lessons and the summary with its price, tag, the review of the plugin (its
  author only), servers, the main test stand with its data and the working files (`leftovers.py --close`). `scripts/tag_iteration.py` sends the
  branch and tags it, never `git tag` by hand: sending may rewrite commits, and the tag must stand on one that is on the
  branch. Not sent (exit 1) — no tag, and the closing lines say so instead of giving the command that pushes it.
  Exit 4 with a question (others' code under the closed commit) is the user's; `git tag` by hand only on their yes, with the
  command it prints.
- A refused check stage goes into `"declined"` of `documentation/.dev-pipeline.json` at once and is not offered again
  (`SKILL.md` → Asking before a transition). Never merge into main or delete `iteration/<version>` before the tag.
- At every stop by the user («стоп», «на сегодня всё», «ОСТАНОВЛЕНА» from a nested session) run `reflect` for the
  window since its last section — a part (`references/pause-and-resume.md` → Pausing, step 6) — only where
  `reflect/scripts/sessions.py window "$PWD"` says «разбор плагина: да»: the plugin's author works there; with a parent, the
  parent runs it. The project's lessons are for everyone and come before the tag, from the version's reports. A short «подожди» after which the work goes on is not a stop.
- In a nested session: report to the parent «ЭТАП … ЗАКРЫТ · дальше: …» after the handover check, the line
  `scripts/subsessions.py … closing <key> …` printed (`references/handover-check.md`); unsure of the stage —
  `scripts/subsessions.py … whoami <own id>`.

## brainstorm

- Customer-facing business requirements follow brainstorm/references/business-audience.md: ordinary headings, stable hidden IDs, topic-local questions generated from the canonical register; readability does not prove readiness for SRS.

- Deferring a question to open-questions.md does not pause the stage. Continue with the next independent question
  or the remaining phases; end only on an explicit question, explained blocker, requested pause or stage handoff.

- Commit the business requirements as soon as written; on a new project with `documentation/.dev-pipeline.json`
  and the site the hook built (`docs-site` → `rebuild.py . --wait`, stage `documentation/_web-docs`).
- The grill gate is asked; its state goes into the commit: `docs: бизнес-требования · допрос: прошёл | пропущен |
  не запускался`.
- Who runs the design, when asked: `"design"` in `documentation/.dev-pipeline.json` (`pipeline` →
  `references/design-owner.md`).

## srs-writer

- The session writes no SRS: `srs-author` settles and prints it. The document is «SRS», never «ТЗ».
- Commit it as soon as written; ask the grill, then `doc-review`; close with `docs: SRS <version> · grill: … ·
  review: …` (empty when nothing to stamp).
- Every answer the user gave in the chat is in the SRS or its `open-questions.md` before the close.

## db-schema-design

- The session writes no schema: the design writer does (`design-lite` prints itself, Mid and High through
  `doc-typist`).
- A released migration (main or a `v*` tag) is never edited — a change is a new numbered file; this iteration's own may be corrected. `table_docs.py --check` and
  `doc_check.py --only documentation/db/` are clean before the commit.
- Close: `docs: схема БД <version> · review: <состояние>`.

## openapi-spec-generator

- The session writes no spec: the design writer does. `redocly lint` is clean before the commit; three or more
  lines of a check go to `doc-typist` `MODE revise`, one or two you fix yourself.
- Close: `docs: API <version> · review: <состояние>`.

## clean-architecture-design

- One writer settles every document of the sitting; the session inspects each and writes none. No progress file.
- Each document is committed as it lands; `doc-review` is asked once for all of them.
- Close: `docs: архитектура <version> · review: <состояние>`.

## repo-scaffold

- `progress-scaffold.md` rows change with Edit only; the page computes the bar.
- The skeleton runs green (its lint, typecheck and tests) before its commit; `documentation/project-map/` is
  written with it.

## ui-design

- The Figma builder draws; the session checks each screen against the frames register and the UX checklists
  (`ux-patterns`) and writes its row in `progress-design.md` with Edit.
- The register header holds «Кадры рисует» and «Дизайн ведёт».
- After drawing, the Figma check (`references/figma-check.md`; every reading and screenshot in the run's folder, its
  path under the table of `progress-design.md`): exit code 2 — read again; every «Ошибки» line goes back to the
  builder as `AUDIT`, a weak colour pair the run did not create is the user's question (`references/system-mode.md`);
  then the header line «Система в Figma».
- The close says «Макеты готовы… Если поправите их сами, напишите «макеты поменялись»…» before the transition
  question; those words start Frames changed by hand (`references/frames-changed.md`): the register, changes of
  behaviour into the SRS, the screens check, then the specs and cases.
- After the frames, two gates before the next stage: the user's look («Посмотрите экраны… Всё устраивает?») and the
  screens checked against the SRS (`references/after-frames.md`).

## screen-spec

- `screen-writer` writes each spec; the session checks it and commits each spec as it lands; rows of
  `progress-screen-specs.md` change with Edit.
- `doc-review` is asked; a decision from the chat is in the spec before the close.

## ui-test-cases

- Write: `check_trace.py` and `check_coverage.py` run at the close, then `doc-review` is asked; its fixes go to
  `ui-test-writer` (`TO FIX`), never by hand; a section's row changes with Edit.
- Run: the runner uses only its own browser and closes it; `test-run.md` is the runner's, the browsers are on its
  «Браузеры:» line, and a run after fixes or the full set asks about them no second time; a `DEFECTS` verdict
  asks what to fix, and the answer goes under the verdict, «Исправить: <row numbers>»; in one session with the audit still ahead,
  only after the audit. The fix plan is one with the audit's and starts when both
  have ended (`references/two-checks.md`) — under a parent session «ИСПРАВИТЬ · …» to the parent, then wait: the plan and
  the code are not touched here.

## docs-consistency

- One `docs-consistency-checker` dispatch; its findings are the user's to settle, each into its document.
- At the close: its own edits committed, then `push_branch.py . --own <its report>` — on every verdict — then the plan is offered, not
  started.

## plan

- The session writes no plan: a `plan-*` writer does. `plan_lint.py` is clean, then `plan-review` runs on its own,
  round by round, until `PASS`.
- A product that calls a stubbed external service gets an early «Проверка на настоящем <сервис>» unit; new
  migrations over an existing release get «Обновление поверх v<prev>» (`references/writer.md` → Step 2).

## work

- `progress.md` changes with Edit or `progress_set.py` — never from the shell; the line `progress_link.py` prints
  goes to the chat as printed.
- The context never stops the run: no measure, no hand-over, no «готово к сжатию», no question — the host compacts,
  and the plugin's hook holds it until the unit in flight is committed (`pipeline` → `references/context.md` →
  Compaction). Each step of a unit goes into its line in `resume.md` as it happens (run-hygiene → Context); after
  this compaction compare that line with `git status`, `git diff` and `git log`, finish the unit from its step, and
  believe the tree where they differ.
- «Low-партии» in the run report says which Low units were batch-reviewed — the next batch takes the committed
  rest, which `plan_state.py` names (`low-unreviewed`); none is left before the close.
- «Просьбы из чата, ещё не в плане» in `resume.md`: none is done as a hotfix; the plan takes them in one pass when its units are
  done, and none is left at the close (`work/references/chat-change.md` → While a run is in progress).
- A unit: the executor, `run_check.py`, `code-review-unit`, then its own commit with `Plan-Unit:` and
  `Co-Authored-By:` in the last paragraph — never chained to a check.
- A parallel unit works in its worktree with repo-relative paths.
- No `sleep` — `run_in_background` or Monitor; every watcher stopped when its work ends.
- The close: `code-review-full`, the run report, `resume.md` deleted, the iteration's reports committed by their paths
  and the branch sent (`pipeline/scripts/push_branch.py . --own <run report> <progress file>`; exits 2–4 sent nothing and are
  settled first), then the question about
  what comes next: «Проверить приложение и безопасность?» — the two checks together (`references/two-checks.md`).

## security-audit

- `security-audit.md` starts with its verdict line; rows change with Edit; the scanners first, then one auditor per
  area.
- The note is `resume-audit.md`. While the UI run goes on, no request is sent to the test stand: first `after_work.py . stand --wait`.
- `FIX` asks what to fix, and the answer goes under the verdict, «Исправить: …»; one fix plan with the UI run's rows, when both
  have ended — under a parent session «ИСПРАВИТЬ · …» to the parent, then wait; an accepted risk is written with its date under «Принятый риск».
- Before the verdict, the live check (Shannon) is asked — never run unasked, only against the local stand; each of
  its exploited findings is re-checked by a request before it enters (`references/live-pentest.md`).

## deploy-topology

- The mode is in the progress file's name: `progress-stands.md` — the stands, nothing for hand-over;
  `progress-deploy.md` — the kit.
- Kit, Step 8.1: no `security-audit.md` — ask «провести сейчас / собирать без него» before any release work; a skip goes
  into the summary's «Безопасность» row.
- The progress file's rows change with Edit.

## operations-doc

- Every query and journal command in the document is proven on the test stand before it is written down; each row of
  «Тревоги» and «Разбор проблем» says in «Проверка» whether it was.
- Every gap found is a row of `documentation/operations/open-questions.md`, in the stage's commit, addressed to the
  stage that can close it: `план` when only the code departs, the design stage when its document lacks something.
- The chain's last stage: after its commit the iteration's close follows at once, unasked (`SKILL.md` → End of the
  pipeline). In an iteration of the old order CI comes after it.

## ci-pipeline

- The workflow runs the same checks as the project's own scripts; its commands are tried on a clean copy before the
  commit. Next is the meeting point of the branches; in an iteration of the old order — the close.
