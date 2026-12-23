# A change asked in chat — hotfix, or a longer route

Read when the user asks in the chat for a change to code the pipeline built — «сделай поле необязательным»,
«убери предупреждение», «поправь текст на кнопке» — and when `plan` has the defects of an acceptance run to fix (Rows of
an acceptance report). With no run of `work` in progress, or after it closed: Size it first, The question, then Steps. In
the middle of a run only While a run is in progress holds: nothing goes in as a hotfix there. One case comes before both: the
defect is in a version already released and the next one is open — A defect in the released version.

Such a change is still code the user will ship with the rest. Without this procedure it went from the executor straight
into a commit and a push, with no review and no tests, four times in one evening, until the
user dictated the order themselves: review, then the tests on the branch, then the merge. The hotfix route keeps that
order and drops what one small diff does not need. What it drops is the user's to give up, so they are asked.

Contents: Size it first · The question · A defect in the released version · Steps · Rows of an acceptance report · While a run is
in progress · The report.

## Size it first

Look before sizing: search `documentation/` and the code for what changes — the field, the text, the operation — and read
the hits. Words alone do not show that a second area holds the same rule, or that saved rows would have to change; and the
question names every document the change touches, the lines that only imply the old behaviour included (`pipeline` →
`references/decision-changes.md` → The steps, 2). With no iteration open also run `git fetch --tags` (when there is a
remote; no network — go on, and say the state is as of the last fetch) and `python3 <SKILLS ROOT>/work/scripts/plan_state.py
<project folder>`: whether the last version is released and merged decides which options the question has.

| The change | Route |
|---|---|
| It has every sign of a hotfix (below) | **hotfix** — The question, then Steps |
| A whole screen whose ТЗ is ready («сверстай экран S-3») | a plan unit, not a chat change: the open plan has it → `work` with the scope narrowed to that unit and the undone units it waits for; no plan or no such unit → `plan` (`increment`), then `work` |
| A behaviour the documents already describe, whose way of working the code does not have yet | a plan unit too, said to the user first — A mechanism the code lacks, below |
| Anything else | the full cycle: an increment, the documents first — below |

**The signs of a hotfix**, all of them together:

- a small change of what is already there: an element of a screen, a text, a field's check, a calculation in one place. «A
  defect» says only that the result is wrong, not that the repair is small;
- there is nothing to choose about how it is done. A missing label or check is still small: the code has the place for it
  and one obvious way. A behaviour that needs a way of working the code does not have yet — a retry, a background job, a
  cache — can be built in several ways, and each has its price. On this route the session would pick one alone, with no plan
  review to question it; an assumption written into the question does not mend that, because the user is asked about the
  route there, not about the design;
- one area of the product: one module — a row of «Модули и функциональные области» in `architecture.md`, or with no
  architecture the code one job of the product uses — together with the screen that shows it;
- the documents already say it, or change by lines: a value, a text, «обязательное», an error code.

**Not a hotfix**, however short the request sounds: a new screen, operation or role; a change of tables or of the data in
them; a new dependency; a document to be redesigned rather than corrected — the flow of a scenario, what a screen consists
of; a change across several areas. Each of these can break something the review of one small diff does not see, so it is not
offered as a choice: say why in one line, which is the first sentence of the increment's question.

**A mechanism the code lacks.** The documents need no change, so nothing starts at the SRS; the way is chosen in the plan,
where its review sees it. The user asked for something that sounds small and gets a plan, so they hear why before it starts.
The texts are in `pipeline/references/transition-texts.md` → A small change:

- **An iteration is open** → the line «Hotfix не подойдёт: …», no question. `plan.md` exists → `plan` (`increment`) appends the
  unit to it (`plan/references/modes.md` → An open plan takes new units), then `work`. No plan yet → a row in the
  `open-questions.md` beside the SRS, the user's words, class `Решить при: план`, source `(просьба пользователя, YYYY-MM-DD)`: the
  version's own plan reads it there as a wish already stated and does not ask about it again (`doc-versioning` → Открытые вопросы).
- **No iteration is open** → the same reason above the options of the question about the new version's number, which has to be
  asked anyway; then `plan` (`increment`) and `work`. Its packet carries the user's words: no document of this version
  changed, and nothing else tells the writer what to cut.
- A row of an acceptance report has its own question (Rows of an acceptance report); a run in progress has its own line
  (While a run is in progress).

**The increment.** A screen or an operation no document describes — or a document that needs redesign — gives `plan`
nothing to cut and a review nothing to check against, so it starts where the chain does: the SRS (`srs-writer`; `brainstorm` when the wish itself is
still unclear) → the documents its downstream verdict names (`pipeline` → SKILL.md → Increments) → `plan` → `work`. Say it
in one line and ask one question, the version in it — there is nothing to decide about the screen itself yet: who sees it,
its limits and its look are the questions of the stages that write them, and asked here they stop the user before they
have agreed to the route at all. The form of every question here — title line, options, recommendation — is
`pipeline/references/question-format.md`. The wording:

- no iteration is open — «Экрана настроек в требованиях нет: сначала опишем его в SRS, затем макет, API и план. Это будет
  новая версия 1.3.0. Начинаем?»
- an iteration is open — «Экрана настроек в требованиях нет: сначала опишем его в SRS, затем макет, API и план. Когда его
  делать?» with the answers: **а)** в этой версии, 1.2.0 — она выйдет позже; **б)** в следующей — 1.2.0 закончим как
  есть; **в)** пока не делать; recommend «б» once the code of this version is being written, «а» before that;
- it was asked as something small — the reason comes first, the rest is the same: «Hotfix не подойдёт: меняются данные в
  базе, номера всех сохранённых клиентов. Сначала опишем правку в SRS, затем схема БД, API и план. Это будет новая версия
  1.3.0. Начинаем?»

In this version, after its plan exists, its units join that plan (`plan/references/modes.md` → An open plan takes new units). A project with
no documents at all: `upgrade-docs` writes them from the code, or `plan` works from the code alone
(`plan/references/modes.md` → Brownfield without documents) — the user's choice.

A small screen change needs no screen spec: in a project whose screens predate screen specs, the current screen
and the user's words are the spec for a change this size. A new screen still needs one.

## The question

Hotfix or the full cycle is the user's choice: a hotfix is quicker because nobody but one reviewer looks at it. Ask
«Как вносим правку» and change nothing before the answer. **Open `pipeline/references/transition-texts.md` → A small change
first and take the text from there**, here and at every place below that names one: the title, the options and their number
are agreed with the plugin's owner, only the facts are filled in. An option added on the way offers a route nobody agreed to,
and a title reworded hides from the user that this is the question they have met before. The route is asked once: whatever else the change needs decided is said
inside an agreed option, so the user does not answer twice about one line. One fact can come before it. `plan_state.py` printed
`unknown` → whether the last version is merged is «Вопрос 1 из 2» (Steps, 1) and the route «Вопрос 2 из
2», in the next message: the options say what the branch will bring to the main branch, which nobody knows before that answer.

- **The full cycle names the stages this change will really pass**, so the price is visible. Documents change: each of
  them, its review asked → the check of the documents against each other → plan → its review → the code, each unit
  reviewed → the final review → acceptance of the touched cases → the security audit. No document changes: from the plan
  on. A stage the project does not have is left out.
- **It names its version**: this one, or the next when this version's code is already being written or no iteration is
  open (the number: `pipeline/references/service-version.md`). The answer settles it; neither the increment's question
  nor the number is asked again.
- **The version is released** — the tag is there, or the operators have the kit —, no iteration is open and the change
  alters what it does: the hotfix comes as two options, with a release of its own (a small iteration, the next PATCH) and without one (the `fix/`
  branch). A number names what the operators received (`pipeline` → `references/service-version.md` → A rebuilt kit), so
  recommend the release when the change goes to them.
- **Several small changes in one message** are sized one by one, and one question covers those that fit. There is no
  limit on how many: what counts is each change, not their number.

**Not asked** when the user's words already choose: «hotfix», «срочно поправь», «сделай сейчас как 2.2.1» — and the signs
hold. The first thing the user sees is then the line «Делаю как hotfix: …» from the same texts: one wording names the documents
whose lines change, the other says that none do. It is sent before the first edit or dispatch: nobody asked them anything, so it is their one chance to say
«стой» while nothing is changed. Then do it. The words do not name a release of a released
version → ask only that: the two hotfix options, without the full cycle — «срочно» says how fast, not whether the
operators get a new number, and the files do not say it either. The signs do not hold → the reason and the
increment's question, or the text of A mechanism the code lacks: the user chose a route for the change they imagined, not for the one the files show.

Under a parent session the parent asks, before it opens a session for the change, and gives that session the answer in the
user's words (`pipeline` → `references/parent-session.md` → The parent).

## A defect in the released version

An iteration is open, and what the user names is wrong in the version people already work with. Fixed in the open version, it
reaches them when that one comes out, which may be weeks; a patch reaches them now and stops the open version for its time.
Only the user can weigh that, so they are asked **every time**, and an answer given before decides nothing here. It is this case
when all three hold:

- it is a defect, not a wish, and the released code has it: read the place at the tag, `git show v<released>:<file>`;
- people meet it there — the user says so («у клиентов», «в выпущенной версии»), or calls it urgent. Seen only while
  testing the open version, it is an ordinary request. Not clear → it is this case;
- the open version is not itself the next PATCH. When it is, it is the patch, and the ordinary routes hold.

The text is «Когда пользователи получат исправление» in `transition-texts.md` → A small change. It stands in place of «Как вносим
правку» and of the rule that a run asks nothing. Recommend the patch when the defect stops people's work, spoils data or
opens what must be closed, else the open version. Only words that name the patch itself («выпусти патч 2.3.1») are an answer
already; «срочно» and «hotfix» are not. With the user away it goes into the open version: a release is theirs.

- **A, the open version** → a run in progress: a unit of its plan (While a run is in progress); no run: Steps, as a hotfix, with no
  second question. The signs do not hold → the route Size it first names.
- **B, a patch** → the steps below. The answer is also the yes to a second open iteration; do not ask for it again. The signs
  do not hold → the patch has a plan of its own, and option B names its stages in place of the short list.

1. **Put the open version aside.** Pause its run (`pipeline` → `references/pause-and-resume.md` → Pausing, steps 1–5): executors and
   watchers stopped, the unit's files saved with `save_patch.py save` and sent. The note's next step is «патч <2.3.1>, потом
   перенести его сюда». Then `save_patch.py undo <patch>` puts those files back to the last commit by name. The test stand goes
   off with its data (`docker compose -p <the test stand's project> down -v`, never the user's own stand): its database has the
   open version's migrations, and the released code does not know them.
2. **The patch starts from the tag of the released version**: `open_iteration.py 2.3.1 --base v2.3.0 --allow-open`. The open branch
   and the main one may hold what is not finished, and it would go to the users with the fix. The script refuses while files
   outside `documentation/plans/` are not committed, for the same reason. From there it is a small iteration (`pipeline` → SKILL.md →
   A small iteration), up to its tag.
3. **Bring the patch into the open version**, right after the tag — later it is forgotten, and the next release brings the defect
   back:
   - `git switch iteration/2.4.0`, then `push_branch.py .`: colleagues' commits come in now, because taking them after the
     merge would replay the patch's commits one by one.
   - `git merge --no-ff v2.3.1`, the tag itself: by it the close and the final review know the patch. A conflict is certain, the
     two versions differ in their numbers: `.dev-pipeline.json` and the service's number stay the open version's; `.gitignore` and the
     documents keep both changes; in the code the fix must survive. Code settled by hand is code nobody has read →
     `code-review-unit` over it before the merge is committed. Then `push_branch.py .` at once, before the stand and the test: once
     somebody else has pushed, the next send would replay the patch's commits one by one. It stops with a conflict all the same (exit
     2) → `git merge origin/iteration/2.4.0`, not a rebase, then send again.
   - Raise the test stand anew and run the test that reproduces this defect: the open version may have rewritten that very
     place. Red → a fix here, reviewed as any. A line in `run-report.md`: «<the merge's sha> · патч 2.3.1 перенесён · файлы:
     <settled by hand> · ревью: COMMIT (review-medium) · тесты: <the defect's test> ✓».
   - `save_patch.py restore <patch>` and the run goes on from its note. After the test, so that half a unit does not redden it.

`close_iteration.py` keeps the open version at «0 патч» until the tag is in its branch. A fix brought in some other way is named in
its summary: «Патч 2.3.1 перенесён: <коммит>».

Under a parent session the parent asks. The run's session does steps 1 and 3 in its window, the patch gets a session of its own
between them: they share one folder, so never both at once.

## Steps

1. **Branch.**
   - **An iteration is open** → its `iteration/<version>`.
   - **None is open** → the `start` line `plan_state.py` printed while sizing names what the branch is cut from:
     `git switch --no-track -c fix/<short-name> <start>`.
     - `origin/main` (or `main`, `master` — as the project has it): the last version is merged. The user merges the fix, as
       an iteration.
     - the tag `v<version>`: that version is closed and not merged yet. The main branch lacks its code, so a fix from there
       would repair the version before; a commit on the closed `iteration/<version>` would put code after its summary and
       tag, where no document mentions it. Tell the user what the branch holds: merging it brings the version and the fix
       together.
     - `unknown`: git cannot tell a squash merge with later edits from a version that never came in, or main holds the version's summary
       but does not show the code changed after it (the line names the files and gives the question), and a guess either way
       cuts the branch without somebody's code. Asked before the route (The question above), with the names the line gives; the text is in
       `pipeline/references/transition-texts.md` → A small change: «Версия 1.1.0 уже слита в main?», its wording for a fix. Yes → from the main
       branch; no → from the tag.

   **With a release** («выпуском 1.2.1», «сделай сейчас как 2.2.1», «выпусти как патч») — a small iteration: `pipeline` →
   SKILL.md → A small iteration. It opens, these steps run in it, and its close records what was skipped; over a version
   not merged yet, `open_iteration.py <new version> --base iteration/<version>`.
2. **The documents, before the code**, when any of them states or implies the old behaviour: `pipeline` →
   `references/decision-changes.md` → The steps — every place found, the lines edited through their writers with the owner
   first, the new wording there and the old gone, one commit. On this route:
   - **Nothing follows the edit.** No document review, no check of the documents against each other, no gate question is
     run or offered: the user gave them up in the answer, and an offer now asks the same thing again.
   - **The commit carries the trailer of step 6**, on either branch and whoever makes it. By it «где я» tells these lines
     from a changed decision, which does make the check of the documents stale.
   - **The unfinished half is written down.** Until the code is committed the documents promise what it does not do, and
     a session that picks the work up sees only finished documents. On a `fix/` branch the commit's subject ends «· код
     следующим коммитом», which `plan_state.py` shows. On an iteration's branch
     `documentation/plans/<version>/resume.md` gets «Следующий шаг: код hotfix — <слова пользователя>» before the edit —
     one more line when another run's note is there — and loses it after the code's commit. Do not send the branch between
     the two commits; on a stop it goes with the note (`pipeline` → `references/pause-and-resume.md` → Pausing).
   - **Under a parent session** each document is edited and committed by its own stage's session, and this one waits for all
     of them before step 3: `pipeline` → `references/decision-changes.md` → A hotfix's lines.
   - A document turns out to need more than its lines → Bigger than it looked.
3. **Executor.** Write a unit spec from the user's words — a goal sentence, the files, the scenario that proves
   it («поле «Отчество» пустое → форма сохраняется, в карточке прочерк») — for a defect («работало, а теперь
   нет»), a scenario that reproduces it, so the test fails without the fix and passes with it; when a regression's
   cause is not obvious, the packet's `STACK SKILLS` gets the absolute path of `work/references/diagnose.md` (reproduce,
   the cause, the commit that broke it, the three-attempts stop) — grade it by
   `plan/references/complexity.md`, and dispatch the row `executor-catalog` names for that grade (`impl-ui` for a
   screen) with the worker packet. The spec says where the executor stops: a new dependency, a migration or a change in
   another module is `HARDER_THAN_EXPECTED`, not part of the job — the user agreed to a change without them. The session writes no code itself, as in a run.
4. **Review.** `code-review-unit` with that spec. On a `fix/` branch its diff and the mark of what was read come from one command,
   so that nothing between the review and the commit goes unseen:
   `python3 <SKILLS ROOT>/work/scripts/plan_state.py <project folder> --review review-medium <every file of this change, new and
   deleted ones too>` (`review-hard` when it reviews). The file on its `diff` line is what the reviewer gets: the whole branch, the
   documents of step 2 and earlier fixes included — say in the packet that those are agreed, not a scope breach. A file of this
   change on the `left` line → run it again with that file. Keep the `line` for step 6; it is good for this very code only, so each
   round of the review runs the command anew. At least one `review-medium` pass, whatever the grade: no plan
   graded this change and no batch is coming to catch it. A change that touches sign-in, access rights or money goes to
   `review-hard`: a hole there looks like a working screen, and on this route nobody looks after this reviewer. Its verdict is honored as in a run (`work` → Step 5.4).
5. **Tests on the branch, before the commit.** The unit's own tests, then every test the change can break: the
   module's suite, and the e2e specs or UI test cases that cover the changed screen or operation (search the
   spec files and `documentation/ui/test-cases/` for the screen id, the operation, the old text) — for a row of an acceptance report its own case first, red before the fix. A red goes
   back to the executor, never into the commit, and what comes back is code no reviewer has read: step 4 again, then the tests. A suite that needs the test stand runs on it per the project's
   verify skill.
6. **Commit** the change alone with the trailer `Plan-Unit: <version>/chat-<n>` (`n` counts the iteration's chat
   changes from 1, the documents' commit and the code's share one; `plan_state.py` lists the ones already made under `other`), so `code-review-full` maps it
   when it falls inside a run's range. **In an iteration the same commit holds a line of
   `documentation/plans/<version>/run-report.md`** (no file yet — create it), in one line: «chat-1 · база <sha before the change> ·
   файлы: src/a.ts, src/b.ts · ревью: COMMIT (review-medium) · тесты: модуль 14 ✓». Every file of code the reviewer read is named in
   full: a small iteration has no final review, and its close compares each commit with these lines — a file or a commit outside
   them was seen by nobody. The code changes once more
   after that line, in a file already named too → review it first, then add a new line in the same commit: the old one speaks of the code
   as it was. On a `fix/` branch there is no version being built to name: the trailer is the
   branch, `Plan-Unit: fix/<short-name>`, the same on each of its commits, and under it, on the code's commit, the `Reviewed: …` line of
   step 4 as printed. `plan_state.py <project folder>` prints the commits already made — a session that picks the branch up sees
   there what is done — and compares the branch with that line: run it before the report, and say «Готово» only on `review    ok`.
   `STALE` or `none` → its line says what to run. A report's row is named in the
   subject («fix: … (TC-12)»): the report stays red until its check runs again, and the subject is what says the row is
   fixed. The change settles a row of `documentation/plans/after-release.md` → that row too: `pipeline` →
   `references/project-memory.md` → A hotfix settles a row. Stop here: the merge is the user's.

### The build of a small iteration

A small iteration has no plan whose last unit raises the number and no close of a run that builds, so this route does both,
after the last commit of code: the manifest's `version` is this iteration's (its own commit, `Plan-Unit: <version>/version`),
then the candidate (`references/close.md` → The build that is checked), then the checks on it — the affected cases and the
audit, each by its question —, then the question about the kit. A hotfix inside a larger iteration builds nothing itself: before
`work`'s close that close builds; after it, the check that looks at the fix finds the candidate not fresh and builds a new one
(`pipeline` → `references/two-checks.md` → One build for both).

### Bigger than it looked

The executor answers `HARDER_THAN_EXPECTED`, the fix reaches into a second area, or a document needs redesign. In a run
that moves the unit a tier up; here it disproves what the user agreed to, so stop, commit nothing more and ask again with what was found: the text is
«Как вносим правку: она больше, чем казалось» in `transition-texts.md`, the full cycle recommended. A and B always; C, a hotfix for
a part, only when what was found splits into parts that touch different files and each works without the other: a part that
waits for the other cannot go out first. No other option.
Whether the hotfix gets a release was settled when it began and is not reopened here. When the finding is on the list of what is not a
hotfix for another reason (saved data, a table, a dependency, a new screen), there is no choice to offer: the reason and
the increment's question.

- **Hotfix all the same** → go on, the executor one grade up, the spec and the tests widened to what was found.
- **The full cycle** → the line «код hotfix» leaves `resume.md`: there is no such code to come. The documents' commit stays: the
  decision is the user's and the full cycle starts from it. The unfinished code is put aside, not thrown away: it shows how
  far the change reaches.
  1. It is kept in an open version's folder, so that it goes to another machine too. On a `fix/` branch there is none yet: open the
     full cycle's version first, `open_iteration.py <version> --base fix/<short-name>`; the uncommitted files come along.
  2. `pipeline/scripts/save_patch.py save <version> <chat-n or short-name> -- <the files this change touched>`, then
     `save_patch.py undo <patch>`: these files alone go back to the last commit. Commit the patch with the iteration's reports.
  3. The patch's path and what the executor found go into `resume.md` and the first stage's packet, as a place to start from,
     not as a decision: the plan may go another way. The full cycle waits for the next version → the path stands in the row that
     carries the request there, in the `open-questions.md` beside the SRS.
- **A hotfix for a part** → the same three for the files of the second part alone, then the hotfix goes on with the first: its
  spec, its review and its tests are about these files only. On a `fix/` branch return to it once the patch is committed
  (`git switch fix/<short-name>`; the first part's files come along), finish there, then merge that branch into
  `iteration/<version>`, or the full cycle starts without the part already done. A file both parts change means they are
  not independent: ask again without C.

## Rows of an acceptance report

Read by `plan` (`MODE fix`) before it grades or dispatches a writer, and by `work` when the message that starts it, or
`resume.md`, names hotfix rows (step 4). A wrong label found by the UI run used to cost three
sessions, a plan writer and two plan reviews. Only the rows the user chose to fix in `test-run.md` are sized here. The rows
of a security or a code audit all go through the plan, also when one message brings both reports: what they break is seldom visible in one diff.

1. A row already answered is not asked again: `resume.md` names it (step 4), a unit of `plan.md` that is open or was committed
   after the report's run cites it, or `git log --oneline --grep "TC-12"` since the report's run finds its fix, which waits for
   its check.
2. Size each row by the signs above. A row with the same cause as an audit finding the user chose to fix goes through the plan,
   however small: one unit mends both, with a test for each (`plan/references/modes.md` → fix), and a hotfix beside it would edit the
   same lines. None fits, or a run still has units to do → the plan, with no question.
3. One question for all that fit — «Как исправляем дефекты приёмки», the text in `transition-texts.md`; the
   rest are named in it as going to the plan. The user's list of what to fix is not its answer: it picks the defects and says
   nothing of the way. The question stands alone in its message: what the larger rows leave open is asked afterwards, when it
   is known which rows the plan has at all. With the user away the standing answer
   decides (`pipeline` → `references/unattended.md`), and without one the plan takes every row.
4. **Write the answer down before acting on it**, in `documentation/plans/<version>/resume.md`, committed with the iteration's
   reports: «Следующий шаг: дефекты приёмки — hotfix: TC-3, TC-12; через план: TC-7». A stop loses what is only in the chat, and
   the session that writes the code may be another one.
   - **Hotfix** → Steps 2–6 for each row, before a run opens on the fix units. The row leaves the note with its commit.
     Under a parent session the run's session does them: the rows come in the message that starts it.
   - **Through the plan** → REPORT ROWS of the plan writer. The rows leave the note when `plan.md` has their units.
   - **Hotfixes alone** open no run: no plan, no plan review, no close checks, no final review. The session removes what
     it raised and sends the branch (`pipeline` → Commit each document).
5. The check that found the rows runs their cases again, as after a fix plan.

## While a run is in progress

A small request made now becomes a unit of the open plan, graded and reviewed like the others — the plugin owner's decision,
«hotfix» in the user's words included. There is one route, so there is no question; a defect people meet in a released version is the
one exception (A defect in the released version). A run is in progress from its first
dispatch to its close, a stop in the middle included.

1. **Which of three it is.** Look in the documents and take the first row that fits:

   | The request | Route |
   |---|---|
   | needs something no document describes, or a document redesigned: a screen, an operation, a role, a table or saved data, a dependency | an increment: its question (Size it first → The increment); the run goes on |
   | says the opposite of what a document says («не 10, а 20») | a changed decision: the documents first, before the next dispatch (`references/fixes-and-decisions.md` → A decision changed during the run) |
   | neither: the documents already say it, or say nothing about such a detail — a label, a typo, a defect | a unit of the open plan: the steps below |

2. **Write it down at once**, in the user's words, as a line of `resume.md` → «Просьбы из чата, ещё не в плане»: a compaction or
   a crash loses what is only in the chat. Commit the note by its path straight away, as the reports commit («chore: отчёты
   итерации <version>», `pipeline` → `references/service-version.md` → The iteration's files in git): it touches no unit's files
   and `plan_state.py` skips it. It is sent with the branch at the next stop. The same request again adds only what is new in
   its words. Answer in one line: «Записал: <что>. Допишу в план задачей, когда закончу текущие. Разработка не
   останавливается.»
3. **The plan takes them all in one pass** — `references/fixes-and-decisions.md` → A decision that needs a new unit — when the
   last planned unit is committed, before the close checks. A writer and a plan review for each label would stop the run each
   time. Earlier in two cases, after the unit or the wave in flight: a decision sends the run to the plan anyway, or the user
   says this one cannot wait («срочно», «прямо сейчас»; «hotfix» alone names a route, not a hurry). A request that arrives while
   the plan is already writing is written down like any other and goes in the next pass: the writer's packet is fixed by then.
4. **One that turns out not to be small.** Reading the code may show more than the words did: `plan` grades it High
   (`executor-catalog/references/plan-complexity.md` → Grading small requests) or finds that it changes tables, saved data or
   several areas. The session that grades leaves it out of the packet, so the others do not wait for it, and tells the user itself —
   under a parent session that is the plan's session, in its own window:
   - **it needs an increment** → «Правка «<слова>» больше, чем казалась: <причина>. Одной задачей плана её не сделать. Сначала
     опишем её в SRS, затем <документы>, план и код. Когда её делать?» with the three answers of Size it first → The
     increment. In this version → its documents start, and its units join this plan afterwards. In the next one →
     a row in the `open-questions.md` beside the SRS: the user's words, «следующая версия», class «Отложено», committed by
     its path; `resume.md` is deleted at the close, and that file is the one the next version reads. Not at all → the line
     only goes. With the user away it is the next version: it changes nothing in this one.
   - **it contradicts a document** → «Правка «<слова>» меняет записанное в <документ>: было <было>, станет <стало>. Сначала
     поправлю документ, затем добавлю задачу в план.» No question: the user has decided already. It goes on as a changed decision
     (`references/fixes-and-decisions.md`).

   Nothing left for the packet → no writer and no plan review; the run goes on, under a parent session by the same
   «ИСПРАВЛЕНИЯ · … · продолжай» without «задачи».
5. **The line goes** when the request is safe somewhere else: `plan.md` has its unit, the user answered the increment's question,
   the changed decision is in its document, or the user took the request back. Whoever did that removes it: `plan` for what
   it took or asked about, the run's session for the rest.

The run does not close with a line left there. A request made during the close waits for the fixes of the final review and
goes the same way; `code-review-full` then reads only the new units' commits.

Under a parent session the request usually comes to the parent: it sends the words to the run's session — «ПРАВКА ИЗ ЧАТА ·
«<слова пользователя>»» — and tells the user where it went (`pipeline` → `references/parent-session.md` → The parent).

## The report

One line in the chat, always with both checks named:

```text
Готово: поле «Отчество» необязательное · коммит `4c2d8e1` · Ревью: COMMIT (review-medium) · тесты: модуль 14 ✓, e2e S-4 3 ✓
```

A check that did not run is named in that line with the reason — «тесты: e2e не запускались — стенд не поднят» —
never left out. The change needs no push of its own: the iteration's branch carries it at the next stage close or
stop (`pipeline` → Commit each document). A `fix/` branch is outside the iteration, so the user pushes it.
