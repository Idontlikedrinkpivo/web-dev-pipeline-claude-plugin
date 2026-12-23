# Plan modes

The writer reads the section of its MODE before its Step 1. The session reads
the table in `SKILL.md` → Modes to pick one. Steps 1–7 of `writer.md` hold
in every mode; this file says what each mode changes.

## Contents

- greenfield
- increment — what is in scope, the inventory, an open plan takes new units, gaps the operations stage left, what earlier versions left, a path this version retired, brownfield without documents
- fix — after `DEFECTS` or `FIX`
- revise — after `plan-review`

## greenfield

The first plan of a product: the repository holds only what `repo-scaffold`
made. Every use case, operation, screen, NFR decision and configuration
variable of the documents is in scope, because the first version added all
of them. No inventory: the design documents and the scaffold say
everything the digest needs. The scaffold already wrote VERSION into the
manifest, so there is no bump unit.

## increment

A version over code that already runs. In scope is only what this version
added or changed: the ids named in the documents' changelog rows whose
«Версия» is this version (OpenAPI: `info.x-changelog`), plus the changes
not stamped yet, typed from the diff since the last tag `v<version>`. An
id an earlier version built is not planned again — `plan-review` checks
coverage against the same list.

**The inventory is in the packet.** `code-explorer` mapped the code these
changes reach: the files that implement each changed id, the patterns a
new unit mirrors, storage access, the test conventions, and every use of
each symbol a change removes or renames. Take `Образец` paths and
`Файлы` from it. For each unit that removes or changes a field, a
constant, an environment variable, a response shape or a public symbol,
search the repository for the symbol (`grep` — code, tests, e2e, CI,
documents) and put every hit in `Файлы` or in «Не затрагивается» with the
reason. That search, and no wider reading: a plan written by reading the
repository unit by unit costs more than the inventory saved. An executor
that meets an unlisted caller mid-run sends the unit round again — the
most common rework in real runs.

The last unit bumps the manifest's `version` to VERSION when MANIFEST in
the packet differs from it.

### An open plan takes new units

A decision made while the plan runs may need work no unit does: the user wants a cancel button, the document has it now, and
nothing in the plan builds it. The version is the same, so the plan is the same file. The packet's CHANGED DECISION
says what changed and which commit put it into the documents.

Small requests from the chat come the same way («поправь подпись на кнопке»), all of them in one packet, in the user's
words. Each is a unit; those on one screen with one check may share one. Their `Документы` cite the place that already says
it, or `code:<path>` when no document mentions such a detail. Read «decision» below as «request» for them.

- **In scope: that decision and nothing else.** The rest of the version was sliced and reviewed already; slicing it again
  would change units under a run in progress.
- **Append.** New units take the next unused U-ids, cite the changed document, and may depend on committed ones. §2 gets
  their rows, §4 their wave, §1 one line — «Добавлено по решению: <было> → <стало> — U12, U13», or
  «Добавлено по просьбе: «<слова>» — U12».
- **A unit with a commit is history.** Never edit it: what the decision changes in built code is a new unit, or a
  follow-up the run makes itself (`work/references/fixes-and-decisions.md`).
- **A unit not started yet** may be edited when the decision changes it; one the decision makes pointless is removed and
  named in that line of §1 with its number, which is not used again.
- **The bump unit** stays last while it has no commit; already committed, no second one is added. A decision that raises
  the version's level changes the number itself: the session asks first (`plan/SKILL.md`, step 2).

The session's side: `code-explorer` looks only at the code this decision reaches; the question about plugin changes
(step 3) and the gaps §1 already answers are not raised again; the grade is the decision's, not the plan's (requests:
`executor-catalog/references/plan-complexity.md` → Grading small requests). `plan-review`
reviews the units in NEW UNITS against that decision — the whole plan when its review had not passed on the text they
joined (`plan/SKILL.md`, step 5) — and its `checked:` line takes the hash of the whole file, so the run's
gate opens again.

### Gaps the operations stage left

The operations stage runs near an iteration's end and repairs nothing. What it found missing waits in
`documentation/operations/open-questions.md`, each row addressed to the stage that can close it. A row that needs a
table, an operation or a screen waits for that stage: when this version ran it, the row reaches the plan as a change of
its document; when it did not, the row stays open there and is not the plan's to take. What arrives here in QUESTIONS TO SETTLE is addressed to the plan: the documents already say how it
should be and the code departs from them. These rows are in scope although no changelog row names them — nobody else
reads them, so one passed over in silence is lost for another version. Each ends one of two ways:

- **Taken** — a unit, or part of one this plan already has: its `Документы` cite `operations/open-questions.md` with the
  row's first words, and the design id the row names; its first scenario shows the gap as a test that fails now.
- **Deferred, with the reason** — the row came here by mistake or too early: closing it needs something no document
  decides, and a unit would invent it. The reason names what is missing and the stage that writes it.

§1 gets one line — «Пробелы эксплуатации: взято — срок хранения писем (U7); отложено — снять блокировку с экрана:
операции нет в API» — where `plan-review` reads it, and the writer's report repeats it in QUESTIONS.

After `PASS` the session edits the rows by that line of §1. A row carries **one note** at the end of its «Вопрос» cell, replaced each time, so a
row put off twice does not grow:

- taken — «— взято в план <version>, U<n>»; the class stays. A plan is a promise, not the code: the row becomes `Решено`
  when the code is there — marked by the operations stage, which looks at the system, or, when that stage was skipped,
  by the next plan's session (`plan/SKILL.md`, step 1);
- deferred — «— отложено планом <version>: <what is missing>», and the class names the stage that writes it
  (`Решить при: API`), which reads it at its own input in the next iteration, before the next plan;
- deferred because no requirement asks for it — the same note, the class stays `Решить при: план` (the SRS is no
  addressee), and the report asks the user whether to add the requirement through `srs-writer`.

### What earlier versions left

LESSONS in the packet holds three kinds of lines (`pipeline` → `references/project-memory.md`). They are read before slicing, since most
of them change a unit rather than add one:

- **A lesson (У-n), an escaped defect, a manual fix** — what went wrong before in this project. Where it touches this version's
  scope, it shapes a unit: its approach, a scenario that would have caught the defect, an earlier place in the order. It never
  adds work outside the scope and never overrides a document.
- **«В этой версии» (Н-n)** — something the user found after the release and took into this version. The documents already say it → a unit, or
  part of one, whose `Документы` cite the design id and `plans/after-release.md Н-n`; a defect's first scenario fails now. A stage of this
  version already wrote it into a document → it arrives as that change, with no unit of its own. No document decides it → a row in
  `open-questions.md`, named in the report.
- **«Обещано»** — a promise nobody took into this version is not scope: name it in the report's QUESTIONS, so the session raises it.

§1 gets one line, «Уроки прошлых версий: учтены — У-2 (U3), Н-1 (U5); не про эту версию — У-1», with no line when LESSONS is none.

In an open plan, a `fix` appended to a plan and `revise`, a LESSONS line is what a unit being changed or added was made for: that unit keeps
it — its approach, scenario or `Документы` id — and §1's line names the unit. No unit comes from the line alone, and
§1's earlier entries stay.

### A path this version retired

List every id this iteration marked `[deprecated in <version>]` or
removed (a «ломает» row of this version, `удалён:`). Marks from older
versions are not this plan's job. For each id whose code is still in the
repository, add one unit. `Документы` cites the retired id and what
replaced it. `Файлы` names the old path. The goal says that path is gone
and the replacement covers it. A test says the old call is absent and the
replacement scenario passes. The unit does not delete the specification
row.

Three exceptions, each one sentence in that unit:

- A client still calls the HTTP operation. Remove this product's callers
  and the screen. Leave the operation `deprecated: true`.
- The code still serves a live requirement. Name that requirement.
- The code cannot be found. Put «где живёт <id>» in `open-questions.md`,
  class `Блокирует старт`. The plan is not done while that row is open.

A repository with no such code skips this.

### Brownfield without documents

The code *is* the design: the user wants work planned against it and
there are no design documents. Every `Документы` cell reads
`code:<path>` — the file whose current behaviour the unit keeps or
changes — so execution and `plan-review` know the citation is inferred,
not specified. Scope is the user's request, item by item; each item
needs a unit. The architecture level is read from the code (one layer or
several) and named in §1 as inferred.

## fix

After a UI acceptance run with the verdict `DEFECTS`
(`documentation/plans/<version>/test-run.md`) or a security audit with
`FIX` (`security-audit.md`), for the rows the user chose to fix — REPORT
ROWS in the packet, `TC-n` or `F<n>`, often of both reports at once: the two checks share one fix plan. The plan of this version already
ran; fix units join it. An acceptance row the user sent as a hotfix is not in REPORT ROWS and gets no unit: it is
done before the run opens (`work/references/chat-change.md` → Rows of an acceptance report). Rows of an audit are always units, and so is an acceptance row
with the same cause as one of them.

From a code audit (`documentation/plans/code-audit-<date>.md`, rows
`A<n>` the user chose to fix or to rewrite — `upgrade-code` →
`references/audit.md`) the iteration was opened for these fixes and has no
plan yet: the fix units are the plan — `plan.md` is born with them from U1,
and, as in any new plan, the last unit bumps the manifest when it differs
from VERSION (the «no bump unit» below is for fixes appended to a plan that
already ran). The documents the
rows change were revised first; each unit cites the revised document and
the row. A row that does not change behaviour starts with a
characterization test that pins what the code does now and stays green; a
rewrite of a module starts with those tests over the whole module, builds
it anew by the documents, and removes the old code in its last unit.

- **Append, touch nothing.** New units take the next unused U-ids after
  the plan's highest. No existing unit is edited, renumbered or
  re-graded, and no bump unit is added — the version is set (a fix plan
  born in its own iteration, from a code audit, is the exception above). A fix unit
  may name a done unit in `Зависит от`; it is already committed.
- **One unit per row, or per shared cause.** Rows with one root cause
  (one missing check behind three cases) are one unit naming all of
  them, also across the reports: a case where a person sees another's record and the finding about the missing owner check
  are one unit citing both. Look for such pairs before slicing: two units would edit the same lines. Name each pair in §1 («TC-12 и F2 — одна
  причина»), so that the user sees why two rows have one unit.
- **`Документы` cite the row.** `test-run.md TC-12`, `security-audit.md
  F2` — plus the design id the row says was broken (the AC, BR,
  operation, screen) when the report names one; that id is what the fix
  must satisfy. A row with no design id takes its expected behaviour from
  the row itself («ожидалось»; the finding's «Что»).
- **The first scenario reproduces the row.** The case's steps, or the
  finding's exploit request, as a test that fails now for the reason the
  row gives — then passes after the fix. A unit for a shared cause has such
  a test for every row it names, one for `TC-12` and one for `F2`: one of
  them green says nothing of the other. A unit that only patches code
  without that test has not proven the defect gone.
- **A row that is not a defect is not a unit.** A spec gap, a case the
  user rules «так и должно быть», a finding whose fix reverses a settled
  decision: those go to `open-questions.md` and to the user
  (`pipeline` → `references/decision-changes.md`).
- **A LESSONS line** keeps its place in the fix unit it concerns (What earlier versions left, last paragraph).
- **§1 gets one line** — «Исправления по test-run.md: TC-3, TC-12», «по
  security-audit.md: F2, F5» or «по code-audit-<date>.md: A1, A4»; for both
  reports «Исправления по test-run.md: TC-3, TC-12 и security-audit.md: F2». §2 gets the new rows, §4 their wave.
- Grade each unit by the unit cascade as usual, with one floor: a unit that
  fixes a row of `security-audit.md`, alone or with an acceptance row, is **at least Mid**, whatever its size —
  `plan_lint.py` refuses less. An address leaking into the log and a blind
  secrets scan once came graded Low, for an executor that mirrors a pattern and
  a batch review; the plan's review sent them back.

A row whose cause the report does not show is planned by its symptom, and the unit's `Подход` starts with
«Причина не установлена: сначала найти её» — `work` gives such a unit the diagnosis order
(`work/references/stack-skills.md`); a cause guessed here would send the executor to the wrong file. Its `Файлы` are the
likely ones, named as such; the executor asks for another through its report.

`plan-review` then reviews the appended units only, and its coverage
ledger is the report rows — of both reports when the plan answers both. It reviews the whole plan instead when its
review had not passed on the text the units joined (`plan/SKILL.md`, step 5).

## revise

After `plan-review` returned `FIX_THEN_PROCEED` or `RETURN_TO_PLAN`.
FINDINGS in the packet names the blocking rows of `plan-review.md`.
Change only what those rows name — a row may ask to split a unit or add
one; nothing beyond the rows is re-sliced, added, re-graded or moved.
Keep U-ids. A row that cannot be settled without more is
`HARDER_THAN_EXPECTED`. A unit you rework keeps what a LESSONS line gave it (What earlier versions left, last
paragraph).
