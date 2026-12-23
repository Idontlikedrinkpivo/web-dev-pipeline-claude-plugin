# A decision changed after its document

Read whenever a decision changes after the stage that wrote it down has
closed — in `work`, in a later stage, or in the chat between stages. The
document is updated in the same step, without the user asking, and the
change is committed before the work that depends on it goes on. A decision
that lives only in code or in the chat leaves every later stage, reviewer
and plan reading the old one, and nothing says which is true.

Contents:

- What counts
- The owner
- The steps
- Work already built on the old decision
- A finding against a settled decision
- Questions addressed to a stage
- Under a parent session
- Where it applies

## What counts

- **The user answers a stop** — `BLOCKED` on a missing design decision, a
  review's `STOP`, a gap a writer or reviewer named.
- **The user changes a decision mid-stage** — «давай по-другому», «убери
  это поле», «пусть отмена будет без подтверждения».
- **A fact overrules the document** — the library cannot do what the
  design says, the installed major differs, a port or a name is taken —
  and the replacement is settled: by the user, or by the stage when that
  choice is the stage's own (an unverified version assumption checked by
  `repo-scaffold`).
- **A run shows the spec, not the code, is wrong** — the user rules so on a
  test-run defect or a review finding.
- **The user accepts a risk** on a security-audit finding («Принять риск»)
  — a row of architecture §1 «Принятые риски»: the risk, the audit's
  version and finding id, the user's reason, the date.
- **The user keeps a deviation** from the plugin's rules on a code audit
  («Оставить как принятое отклонение», `upgrade-code`) — a row of
  architecture §1 «Принятые отклонения»; or decides to fix one, and the
  document changes to how it should be before any code does.

Not a changed decision: a wish no document covers yet, taken into the version from «Найдено после выпуска» — that is a new
requirement, and `srs-writer` writes it (`references/project-memory.md` → Found after the release); a worker's local choice inside what the documents
fix (the run report's `Decisions` hold it), an implementation detail no
document names, and an edit inside the stage that owns the document — a
grill reversal or an applied review finding on the document the stage is
still writing is that stage's own work.

## The owner

| What changed | Owner document | Writer that edits it |
|---|---|---|
| a goal, a boundary of the product, what is in or out of scope | business requirements, when the project has them — and the SRS, where the change also moves a requirement | the session, in place, as `brainstorm` keeps them: no version, no changelog, `grilled:` removed, `updated:` today |
| product behaviour, a business rule, a limit, an actor's right, an acceptance criterion | SRS — `srs.md` and the area file | `srs-author`, `MODE grill-reversal`, the decision in `REVERSALS` |
| a table, a column, an index | DB schema, plus a new migration file — in the folder `schema.md`'s `migrations:` names when the schema was written as it is; the plan's first unit makes it applicable, so `migrate` is not run on the branch before it | `doc-typist`, `MODE revise` |
| an operation, a field, a status or error code | OpenAPI | `doc-typist`, `MODE revise` |
| a module, a layer, a port, an adapter, a configuration variable, a stack version | architecture foundation | `doc-typist`, `MODE revise` |
| an entity, an invariant, a named error | domain model | `doc-typist`, `MODE revise` |
| a step of a flow, a transaction boundary | the scenarios of the area | `doc-typist`, `MODE revise` |
| an element, a text or a state of a screen | the screen spec, and the frame when the look changes (`ui-design`, `figma-sonnet`) | `screen-writer`, as an increment of that screen (`screen-spec` → its packet) |
| an expected result of a case | the test cases (unversioned) | `ui-test-writer`, as an increment of that section |
| a path, a command, a container of the project | the project map (unversioned) | the session, in place, then `repo-scaffold/scripts/map_check.py` exits 0 |

The session does not edit a contract document by hand (the business
requirements and the map are not contracts): the writer keeps
the template's shape and the ids that other documents cite.

**One exception — a wording of the SRS** (the plugin owner's decision). A
sentence that only reads better — a typo, a clearer word, a label's text —
with no id added or removed and nothing changing that a test or another
document checks (a number, a role, a status, a condition, an error): the
session edits it itself, with Edit, and before its commit:

1. `git diff -- <file>` shows exactly that change and nothing else;
2. `python3 "${CLAUDE_SKILL_DIR}/../doc-versioning/scripts/doc_check.py" . --only <the SRS>` passes;
3. with `documentation/_web-docs/`, the site is rebuilt
   (`docs-site/scripts/rebuild.py . --wait`) and committed with the edit.

Its report line reads «правка формулировки, без писателя». Anything more —
a requirement, a criterion, a limit, a new id — goes to `srs-author`.
Once a session made seven such edits by hand to save the writer's ~100
thousand tokens, unchecked: one did not land and was found after its
commit, once the site was not rebuilt.

## The steps

1. **Write it down first.** One line in the stage's report under
   «Изменённые решения» — `<было> → <стало> · решил <кто> · документы ·
   код по старому решению` — so a compaction or a stop mid-way cannot lose
   the decision. «Решил <кто>» is a source: `пользователь: «<слова>»`,
   `документ <путь>`, `макет <nodeId>` — with none of them the decision is
   not made yet, ask (`references/parent-session.md` → What the parent says,
   decides and asks).
2. **Find every document that states the old decision.** The owner, plus
   the documents downstream of it that repeat it: search `documentation/`
   for the changed token (an id, a column, an `operationId`, a variable)
   and read the hits, using `pipeline` → Increments («Changed → Names») for
   where to look.
   - **Search by the property, not by its old value.** Each document has its
     own word for one thing: the requirement's phrase, the API field, the
     column, the label on the screen. List them with their synonyms, search
     for each in the SRS, the scenarios, the API, the screen specs and the
     test cases, and read the whole place that describes the operation or the
     screen, not only the matched line.
   - **A line can state the old decision without saying it.** One that names
     the property and gives no value is read as the usual case by whoever
     builds from it: «форма: имя, телефон, почта» means three required fields
     until somebody writes «телефон — по желанию». It is edited too, with the
     new value in words. Leave a hit alone only when it is true of the new
     behaviour and cannot be read as the old one.
   - **Why so wide.** On the hotfix route no review and no cross-document
     check comes after this step, so a line missed here stays wrong, and the
     next unit is built from it.
3. **Edit them**, owner first, each through its writer with one
   `SETTLEMENT` line per change and nothing else. The documents `doc-typist`
   edits (schema, OpenAPI, architecture, domain, scenarios) go in **one**
   `doc-typist` dispatch for the decision — owner first in its list, every
   file's lines in the same packet — not one dispatch per document: each
   dispatch costs its start again. A downstream document
   whose change needs design judgment rather than a line edit — a scenario
   whose flow changes shape — is its stage's increment: stop and ask, with
   that stage named.
4. **Check it landed**: the new wording is in each file, the old one is
   gone, the ids that other documents cite still resolve. Then the pictures: run
   `python3 "${CLAUDE_SKILL_DIR}/../diagrams/scripts/check_diagram.py" --ours <the document's diagrams/*.svg> --doc <the document; a split one — its folder>`
   and compare the change with what each picture shows — a new status, a changed link or condition no program sees.
   A decision can also make a picture due or needless — a second area, a new role, a dropped scenario: `diagrams` → Inside a stage, step 2.
   One that no longer fits is redrawn by `diagram-artist` (`diagrams` → Dispatch), goes into the same commit and is shown in this chat.
5. **Commit at once**: one commit per decision, staging only those
   documents (and a new migration file or redrawn diagram that belongs
   to them), message `docs: решение изменено — <кратко>`; inside a `work`
   run add the trailer `Plan-Unit: <version>/decision-<n>` (`<n>` the next
   free number; `work/scripts/plan_state.py` lists the iteration's
   trailers), so `code-review-full` maps the commit to the run instead of
   reading it as stray. Leave `version`,
   `updated`, `info.version`, the changelog and the pins as they are: like a
   move, this commit needs no request from the user, and the next stamp
   (`doc-versioning`) types these changes, because it compares each
   document with its last stamped state, not with `HEAD`. The form, also when the index looks
   clean: `git add -- <paths>`, then `git commit -m "docs: решение изменено — …" -- <the same paths>` — the index is
   shared with the other sessions. Edits of this
   iteration still uncommitted in the same file go into this commit too;
   the stamp types them all the same way. Before `work`, the commit is
   pushed — a changed decision is final at its commit
   (`scripts/push_branch.py`, `SKILL.md` → Commit each document).
6. **Then go on.** What runs next reads the new text.

**On the hotfix route** (`work` → `references/chat-change.md`) these steps are all the documents get: the edit is of lines,
the user chose it knowing that, and no document review, cross-document check or gate question is run or offered after it. The commit of step 5 carries the hotfix's
trailer, `Plan-Unit: <version>/chat-<n>` or `Plan-Unit: fix/<name>`: without it «где я» calls the cross-document check stale.
The branch waits for the code's commit instead of the push in step 5, so nobody pulls documents that are ahead of the
code (under a parent session the owner's session sends as usual, with the note about the unfinished code). With no iteration open there is no report for step 1: the commit's message holds the decision.

## Work already built on the old decision

- **Code.** In `work`, a committed unit that implements the old decision
  gets a follow-up commit through its own executor, like a fix after a
  commit, carrying that unit's `Plan-Unit:` trailer, and listed in the run
  report. Outside `work`, the stage report names it as a fix for the next
  plan; when the user wants it now, it goes through `work` → "A change
  asked in chat outside a run", never typed by the session.
- **The plan.** `work` never edits the plan. A unit whose text contradicts
  the changed decision gets, in its packet, the decision as
  `CHANGED DECISIONS` — the document is already fixed and wins over the
  unit's text. A change that makes a unit pointless or needs a new one goes into
  the open plan through `plan` `MODE increment`, reviewed for those units only; the run waits and goes on
  (`work` → `references/fixes-and-decisions.md` → A decision that needs a new unit). The decision is the user's
  already, so it is not asked again.
- **Frames.** A change that alters what a screen shows goes to `ui-design`
  for the frame and to `screen-spec` for the spec, in that order.

## A finding against a settled decision

A review, an audit or a check may find something that a document already
decided on purpose — a limit the SRS rules out, a risk the architecture
accepted, a behaviour a decisions log fixed («предела по адресу нет»). Such
a finding is not a fix: fixing it silently reverses a decision the user
made. Every check that fixes on its own — `security-audit`, `doc-review`,
`code-review-unit`, `code-review-full`, `plan-review`, `docs-consistency` —
does this, whatever the finding's severity:

1. **Look before routing.** Search the SRS (NFR, BR), the architecture's
   decisions and accepted risks, and the project's decisions log for what
   the finding touches.
2. **When a decision covers it, ask — never fix by default.** One question
   with the decision quoted and its id, what the finding says, and two
   options: keep the decision (the finding becomes an accepted risk with
   that id as the reason) or change it (then this file, before any fix).
   Recommend from evidence — a concrete way to break the application that
   the decision did not consider — not from the finding's own advice.
3. **Nothing is fixed, planned or committed for it before the answer.**

## Questions addressed to a stage

A question deferred in one document's `open-questions.md` names, in its
«Класс», the stage that can settle it — a deferred question nobody reads is a
decision made by nobody, and every stage reads only its own documents.

- **Классы.** `Блокирует старт`, with the stage that settles it when it is
  named — `Блокирует старт · решает: <этап>`; `Решить при: <этап>` (<этап>: схема БД, API,
  архитектура, макеты, ТЗ на экраны, тест-кейсы, план, разработка, релиз,
  эксплуатация); `Отложено`; `Решено: <где>` — the row stays, <где> the
  document and section, or the commit, that settled it. Whoever defers picks
  the addressee: the user's «уточним при архитектуре» names it; with no stage
  named, `Отложено`. The legacy `Можно решить при архитектуре` is still read
  as `Решить при: архитектура`, never written.
- **A ban on starting outlives the deferral.** It holds for every stage until the
  question is answered or the user lets the work go on up to the stage that
  settles it; only then does the class become `Решить при: <этап>`. A stage the user
  named without forbidding the start is that permission already.
- **At the stage's input**, the step that gathers its documents:
  `python3 "${CLAUDE_SKILL_DIR}/../doc-versioning/scripts/open_questions.py" "$PWD" --for "<этап>"`
  prints `<file>\t<question>` per row from every question file of the project,
  in groups, the count last (`--pending`: counts per addressee). Take the groups in the order printed:
  1. **«класс не распознан»** — rows that reach no stage at all until their class is corrected: fix each at its
     `<файл>:<строка>` first and run the command again.
  2. **«спросить пользователя»** — rows the user put off, or theirs alone to decide (the mark: `doc-versioning` → Открытые вопросы).
     «Потом» meant «ask me later», not «decide for me», so the session asks them **before the writer's dispatch** and the
     answers go into the packet's `ANSWERS`; they are not listed under `QUESTIONS TO SETTLE`. For a row that bans the start
     and names a later stage, going on up to that stage is one of the options. «Реши сам» is an answer too: the row
     joins the next group, its source replaced by «(решает плагин: так сказал пользователь, YYYY-MM-DD)». Put off once
     more → the class names the new stage, the source stays.
     **Write each answer into its row before the next question**: «Класс» becomes `Решено: ответ пользователя YYYY-MM-DD —
     <ответ>`. An answer that lives only in the chat is lost at a compaction and asked again, here or in a parallel stage.
     `ANSWERS` is filled from these rows; the close replaces the text after «Решено:» with the place in the document.
  3. **«Блокирует старт» and «Решить при: <этап>»** — rows the plugin wrote itself. They go to the writer's packet under
     `QUESTIONS TO SETTLE` as they are, not asked first: the writer settles what the documents and its
     judgement settle, records each as a decision or an assumption, and returns
     BLOCKED for what the user alone can decide — one question in BLOCKER, the others «открыт» in its QUESTIONS. The
     session asks all of these, then sends the answers back together. One the user puts off is now theirs: add
     «; отложил пользователь, YYYY-MM-DD» to the brackets at the end of its question, or the next stage settles it alone. A ban on the start that nobody could settle is a
     stop: ask the user, as the stage's other stops.
- **Every question to the user is asked one per message**, per `references/question-format.md` — the example,
  the options, a recommendation — never as a numbered list with «принимаю
  всё»: one word answered eight decisions nobody read, and «только номера с
  поправками» cannot be parsed.
- **The tally.** Every row of `QUESTIONS TO SETTLE` ends as one line of the writer's QUESTIONS:
  `<файл> · <вопрос> — решено | допущение | открыт · <почему> · <где>`. «Решено» rests on a document or on the stage's own
  judgement; «допущение» is a guess the document marks as one; «открыт» is the user's to decide and is never turned into an
  assumption, because an assumption reads downstream as settled. <где> is where the outcome is written, or for an open one
  the stage it waits for.
- **A stage with no writer** — макеты, релиз, эксплуатация, разработка — does the same in the session: asks group 2, settles
  what it can of group 3, asks the rest, and keeps the same tally for its close.
- **With the user away** nobody can be asked, so the standing answer on a gap in the documents decides
  (`references/gates.md` → What is always asked): the recommended option, recorded as a changed decision and shown in the
  list below, or that iteration stops with the question. No such answer → it stops.
- **When an increment picks its stages**, an open row is a reason to offer the stage it names, beside those the
  downstream verdict named (`open_questions.py --pending` counts them): a stage the version skips never reads its rows,
  and a row nobody reads waits for one more version.
- **At the stage's close**, the session edits each settled row's «Класс» to
  `Решено: <где>` (Edit; the file stays in its source document's folder). It
  belongs to the other document: stage it in the close commit as a changed-
  decision edit — no version, changelog or pin change (step 5 above). A row
  not settled is readdressed (`Решить при: <следующий этап>`) or stays, with a
  line in the report.
- **Then the user is shown what was settled without them** — each «решено» and «допущение» of the tally, in the chat, before
  the stage's next question (the review, the next stage): they learn of these decisions nowhere else, and an objection is
  cheapest now. What they answered themselves is not in it; nothing left → no list. An objection is a changed decision
  (The steps, above). The text:

  ```text
  **Решено без вас: 2 вопроса**

  Эти вопросы остались открытыми в документах, и на этапе «Схема БД» плагин ответил на них сам. Если с чем-то не согласны,
  напишите номер и как должно быть: документ будет исправлен.

  1. **Сколько хранить отменённые брони?** Решение: 12 месяцев, потом они удаляются. Почему: такой же срок в требованиях
     у журнала действий (NFR-7). Записано: `documentation/db/schema.md`, «Решения по базе».
  2. **Может ли у переговорной быть два адреса?** Допущение: нет, адрес один. Почему: требования везде говорят об одном
     адресе, но прямо этого не обещают. Записано: `documentation/db/schema.md`, таблица `rooms`.
  ```

## Under a parent session

When the iteration runs in nested sessions (`references/parent-session.md`),
a document is edited only in the session of its stage — the owner table
above says whose it is. The session where the decision changed edits its
own document; for any other document it does not dispatch that document's
writer. The API session once ran `srs-author` on the SRS itself: the SRS session holds that document's context (the grill, the
decisions, the wording), two sessions editing one document collide, and
only the parent sees the other branch the change may touch.

One line is not a decision and goes by no message: the operations stage adds its own file, `OPERATIONS.md`, to the
«Комплект» line of `documentation/deploy/deploy.md` (`operations-doc` → step 6). The deploy stage ran earlier and could
not name a file that did not exist yet; left for it, the line keeps the project's sync test red until someone
guesses why.

1. **The session where it changed** writes the line under «Изменённые
   решения» (step 1), edits its own document when the decision touches it,
   and sends the parent «РЕШЕНИЕ · <было> → <стало> · решил <кто> ·
   владелец: <stage> · жду» — then ends the turn with one line to the
   user: «Решение ушло в «<the owner's session title>»; продолжу, когда
   документ обновят».
2. **The parent** runs `scripts/subsessions.py … decision <owner stage>
   "<было> → <стало>" --by="<кто>" --from=<stage>`: it finds the owner's
   session and prints «РЕШЕНИЕ ИЗМЕНЕНО · <было> → <стало> · решил <кто> ·
   от <stage>» for it → `mark` the row «идёт» and send it. No live
   session for that stage (closed and archived, a fresh clone, never in the
   list) → `scripts/subsessions.py … add <stage>` writes a row «<version> ·
   NN <word>: правки» (the stage's own row keeps «закрыт»); the parent opens
   it in a user turn — when the decision came by a message, it asks the user
   one line first: «Решение меняет <документ>, а его этап закрыт. Открыть
   сессию «<title>»? Напишите «да».» — and sends it «РЕШЕНИЕ ИЗМЕНЕНО» as
   above. The parent never dispatches that document's writer itself: once
   the SRS, schema and API were rewritten by a subagent the user never
   saw, while the plan said «открыть подсессии». Never another stage's
   session either.
3. **The owner's session** runs steps 2–5 for its own document (its
   writer, the check, the commit, the push) and reports «РЕШЕНИЕ ЗАПИСАНО ·
   <document> · коммит <sha> · задеты: <documents of other closed stages
   that repeat the old decision, or «нет»>». The parent marks it «закрыт»
   again and routes each document named to its stage's session the same
   way; a stage still ahead reads the new text when it starts.
4. **Then the parent** sends the waiting session «продолжай: <document>
   обновлён, коммит <sha>» — the sessions share one checkout, no pull — and
   it goes on (step 6). What the change makes wrong in the waiting
   session's own document is that session's edit, after the owner's commit.

**A hotfix's lines** (`work` → `references/chat-change.md`, step 2) go the same way, each to its stage's session; the
hotfix's session is the one that waits. What differs:

- **Before the first message** that session takes the change's number, `chat-<n>`, writes the unfinished half into
  `resume.md` — the documents awaited, then the code — and commits it. The stages' sessions send the branch with their
  commits, and whoever pulls it must see that the code is still to come.
- **One «РЕШЕНИЕ · … · владелец: <stage> · hotfix: chat-<n> · жду» per document, all at once**: the lines are settled and the files
  are different, so nobody waits for the owner's edit first. The parent runs `decision` with `--hotfix=chat-<n>` for each.
- **«One commit» means one per document**, made by its stage's session, every one with the line `Plan-Unit:
  <version>/chat-<n>` the message names. One commit for all would need one session in other stages' documents.
- **The code waits for all of them.** The parent sends «продолжай: <documents> обновлены, коммиты <sha>, …» once, after
  the last «РЕШЕНИЕ ЗАПИСАНО». A document named under «задеты» that was not on the list is routed and awaited too. The
  hotfix's session then checks step 4 over every document and only now dispatches the executor: code written against a
  half-edited set is written twice.
- **A stage's session finds that lines are not enough** → it edits nothing and answers «РЕШЕНИЕ НЕ ВНЕСЕНО · <document> · <why>»;
  the parent passes it on, and the hotfix is bigger than it looked (`chat-change.md`).
- **A stop in between** — the note and `git log --grep "Plan-Unit: <version>/chat-<n>"` show which documents are done; only
  the rest are sent again. On another machine their sessions are missing: `add <stage>` in the user's turn, as at the start.

Without a parent (one session runs the iteration) the steps above apply
as written: the session dispatches the owner's writer itself.

## Where it applies

| Stage | The moment |
|---|---|
| `work` | the user's answer to `BLOCKED` or `STOP`, a change of mind mid-run, the final review's `STOP` |
| `code-review-full` | checks that every line of «Изменённые решения» landed in its documents, and that the code does not silently depart from a contract document |
| `ui-test-cases` run | a `❓ пробел в ТЗ`, or a defect the user rules is the spec's, not the app's |
| `screen-spec` | a Разрыв with owner `API` or `SRS` that the user settles |
| `ui-design` | the user changes behaviour while looking at the frames («убери поле», «другой порядок шагов») |
| `plan`, `plan-review` | a `STOP` on a documents gap: the decision goes into the document before the plan is written or revised |
| `repo-scaffold`, `deploy-topology`, `ci-pipeline` | a stack version, a port, a variable, a service name or a command that differs from the architecture |
| `grill-me`, `doc-review`, `docs-consistency` | an upstream contradiction the user rules on: the upstream document follows this file |
| between stages | «давай поменяем …» in the chat |
