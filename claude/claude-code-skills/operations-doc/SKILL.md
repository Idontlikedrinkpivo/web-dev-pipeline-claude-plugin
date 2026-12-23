---
name: operations-doc
description: >-
  Writes the operations document for a built system: logs, jobs, alarms, troubleshooting. Use for «эксплуатационная
  документация», «где посмотреть журналы», «инструкция для поддержки». Deployment: deploy-topology.
---

# Operations document

The deploy document says how to start the system. Nobody has said how to
live with it afterwards: where to see who cancelled a booking, whether the
night job ran, why a letter never left, what to do when the queue grows.
Without it the first incident is solved by reading code — by whoever can.
This stage writes that down once, from what the documents and the code
already decide, and proves every query on the test stand.

Write the document in Russian. Do not translate table and column names,
operationIds, event names, paths or ids.

## Inputs

| Source | What it gives |
|---|---|
| SRS | NFRs on audit, retention, reliability, observability, personal data; roles that should see records |
| DB schema (`documentation/db/schema.md`, «Закрытые наборы значений») | the tables that record what happened, their status values |
| Architecture foundation and scenarios | jobs and their schedule, external systems and their failure handling, log events, alarms, config |
| OpenAPI | operations that show records, and who may call them |
| Frames register and screen specs | screens that show records, per role |
| `documentation/deploy/deploy.md` | containers, health checks, how logs leave a container |
| The code | the event names the logger really writes, job schedules, metrics endpoints — the code wins over a document; a difference goes to the report |
| `.claude/skills/verify/` | how to start the test stand for the proof |

Missing SRS or schema: stop and name the stage that writes it. No test
stand — neither a verify skill nor `deploy-topology`'s test compose: stop
and name `deploy-topology` (`MODE stands`), because step 4 proves every query on a stand.
No storage: the journals section says so and the rest still applies.
Questions addressed to this stage — `python3 "${CLAUDE_SKILL_DIR}/../doc-versioning/scripts/open_questions.py"
"$PWD" --for "эксплуатация"` — the session asks the group «спросить пользователя», settles the rest
in the document or asks them, before step 1 (`pipeline` → `references/decision-changes.md` → Questions addressed to a stage, that section only).

## Steps

The stage keeps no progress file; it writes one document. Each step's
result goes into the chat in a line.

1. **Inventory.** List what the system records, each with its source
   (schema table, architecture section, `file:line`):
   - **records** — tables whose rows are a record of what happened: audit
     marks (`cancelled_by`, `created_by`), event and history tables,
     outgoing queues (outbox), received events, idempotency keys;
   - **required records** — every record a law, a regulation or the SRS
     says must be kept: processing of personal data, consents, data-subject
     requests, access to personal data, security audit. For each: the
     basis, the retention the basis sets against the retention the system
     has, and who may read it. A required record the system does not keep
     at all is the worst gap this stage can find (`references/required-records.md`);
   - **jobs** — every scheduled or looping process: schedule, what it
     changes, how a run leaves a trace;
   - **log events** — every named event the code writes
     (`grep` the logger calls), with its fields; which ones are alarms. An
     alarm is a symptom the user feels — requests failing, answers slow, a
     job late, a message not sent — never a bare cause (CPU, memory), and its
     «Что делать» cell points to the operation or troubleshooting row
     (П-n, Т-n) that handles it;
   - **health and metrics** — endpoints, metric names, what a dashboard
     counts;
   - **external systems** — each failure mode and what the system does
     (the architecture's error table);
   - **retention** — how long each record lives and what deletes it.
   An item a document names and the code does not have (or the reverse) is
   a difference: the code wins in the document, and the difference goes to
   the report.
2. **How to see each one** — in this order of preference, all that exist:
   a screen (S-n and the role), an API operation (operationId and the
   role), a read-only SQL query, a log filter. A record that an SRS role is
   meant to see (support, administrator) but only SQL can show is a **gap**:
   write the query, mark the row «только SQL — экрана нет», and list it in
   the report. Never invent a screen or an operation.
3. **Write `documentation/operations/operations.md`** per
   `references/template.md`: its sections and row shapes, and its Rules —
   queries, log filters, «Где в системе», no requirement ids.
4. **Prove it on the test stand** per `references/proof.md`: start the stand
   (the verify skill's doctor first), make one record of each kind through
   the API or the UI, run every query and every command of the document,
   and check each returns what its row says. A query that fails or returns
   the wrong thing is fixed in the document, then rerun. The rows of
   «Тревоги» and «Разбор проблем» claim things too («код 400 виден в
   журнале»): each carries its mark in «Проверка» (`references/proof.md` →
   The claims).
5. **Keep it true with a test** — `references/proof.md` → The query test: a
   test in the project's suite that prepares every SQL block of the
   document against the test database, so a renamed column fails the build,
   not the operator at night. Copy it from `assets/` (pytest or vitest) and
   adapt the lines marked `ADAPT`; do not rebuild it from the prose.
6. **Hand it over.** A document is added to its version's kit without a build, also after the version was closed or
   its kit handed over: no new number for it, and none to wait for (`pipeline` → `references/service-version.md` → A
   rebuilt kit). `<version>` is this iteration's, after the close the released one. When `release/<version>/` exists,
   copy the document there as `OPERATIONS.md`; `scripts/build-images.sh` copies it on every later build
   (`deploy-topology` → Step 8). No folder and the version not closed yet: say that the build carries it. The first
   time, the deploy document was written before this file existed, so the «Комплект» line at its top does not name it
   and the project's sync test fails (`deploy-topology` → `references/deploy-doc.md` → The sync test, 7): add
   `OPERATIONS.md` to that line in `documentation/deploy/deploy.md` and in the kit's `DEPLOY.md`, then run the sync
   test. In the kit's `DEPLOY.md` alone write after the name «(добавлен <ДД.ММ.ГГГГ>)», so the operators see what
   came after the archive; in the source the date would go on into the next version's kit. That one line is this
   stage's to edit, under a parent session too (`pipeline` → `references/decision-changes.md` → Under a parent
   session): it lists this stage's file; `deploy.md` goes into step 7's commit.

   Then name the file to send on, when the folder was there: «В комплект release/<версия>/ добавлен `OPERATIONS.md`,
   образы не пересобирались. Если комплект уже у администраторов, дошлите им `OPERATIONS.md`» — and `DEPLOY.md`, when
   its line changed. A closed version with no folder on this machine: «Папки release/<версия>/ здесь нет. Если
   комплект уже у администраторов, дошлите им documentation/operations/operations.md под именем OPERATIONS.md».
7. **Commit** the document and the test on the iteration's branch
   (`docs: эксплуатация`); when the project has a documentation site, wait
   for its rebuild first (`docs-site` → `rebuild.py . --wait`) and stage
   `documentation/_web-docs` too, and each addressed question settled, its row marked `Решено: <где>`. In the same
   commit go the gaps, written down for the next version (What the stage found missing, below). In a version already
   closed (its tag stands) the test is committed on its own first, and the last line of the documents' commit message
   is `Kit-Document: <version>` (only the session's attribution lines may follow it): by it the close asks for no new
   tag (`close_iteration.py` step 4). A commit that carries anything but documents is not counted so. Then close
   per `pipeline` → "Asking before a transition": the report first —
   the document as a link, a required record the system does not keep or
   keeps shorter than its basis first, how many records, jobs, events and alarms it
   covers, the queries proven, every gap from step 2 and every difference
   from step 1, which of them are now rows for the next version and for which stage, the list «Решено без вас». This is the chain's last
   stage, so the iteration's close follows at once, unasked — `pipeline` → End of the pipeline, with
   `pipeline/scripts/close_iteration.py` showing the step; stopping at «документ готов» leaves the version open. In an
   iteration of the old order (`scripts/where_am_i.py` says «Порядок этапов — прежний») CI is offered first. Report the
   differences in three groups, because each is fixed differently: **the code
   contradicts a document** (a defect — a fix in code; prove it on the stand
   when you can, and it is a row below whether you could or not), **a document is behind the code** (the document's owner
   stage fixes the text), **the documents are silent** (nobody decided — a
   question for the user before any code). An item that looks like a
   difference but a document states it on purpose is not one.

## What the stage found missing

This stage describes the system as it is and repairs nothing, and it runs near the iteration's end — so a gap named only
in the chat reaches nobody: the next version is designed in other sessions, weeks later, from files. Each gap therefore
becomes a row of `documentation/operations/open-questions.md`, addressed to the stage that can close it (the file's form
and classes: `doc-versioning` → Открытые вопросы):

```markdown
# Открытые вопросы

Не источник поведения. Контракт — соседний файл.

| Вопрос | Класс |
|---|---|
| Журнал «кто смотрел персональные данные» не ведётся, а требования его требуют (NFR-12, 152-ФЗ); таблицы для него в схеме нет (эксплуатация 1.2.0) | Решить при: схема БД |
| Письма хранятся 24 месяца, а требование и архитектура говорят 12 (NFR-7; эксплуатация 1.2.0) | Решить при: план |
```

- **What becomes a row:** a required record not kept, or kept shorter or longer than its basis; a record only SQL shows
  to a role that should see it; a routine fix that needs a write by hand; code that contradicts a document and was not
  fixed here. Seen only in the code and not on the stand, it is still a row — the row says «по коду, на стенде не
  проверено». A question the documents are silent on becomes one when the user leaves it for later, and its brackets end
  with «; отложил пользователь, YYYY-MM-DD», so the next stage asks them.
- **Whom it is addressed to** decides whether the next version can close it, because each stage reads its own rows at
  its input and the plan comes after all the design stages:
  - the documents already say how it should be, only the code departs → `план`;
  - a document has to say it first → the stage that writes that document: a table or a column — `схема БД`, an
    operation — `API`, a job, a setting or a log event — `архитектура`, a screen — `макеты`. Several missing → the
    earliest of them in this order: its change names the later ones itself;
  - no requirement asks for it (a button the operator would like) → `план`, with «требования нет» in the row: the SRS
    is no addressee, so the report asks the user whether to add it through `srs-writer`.
- **What the row says:** what is missing, the requirement it comes from, what the system has instead, and in brackets
  the version that found it, as above — the reader has only this line. Ids are welcome here: the rule against them is
  `operations.md`'s, whose readers run the system.
- **One gap, one row.** Read the file first. An open row of the same gap is not added again; one whose gap the code has
  closed gets `Решено: <где>`; a row marked `Решено` while the system still has the gap is followed by a new one.
- **Then check the form:** `python3 "${CLAUDE_SKILL_DIR}/../doc-versioning/scripts/doc_check.py" .` — a misspelled
  class routes to no stage, and nobody would see the row until the next version's document check.
- Nothing found — no row, and no file made for it.

## On an increment

The document exists: edit it in place. Read the iteration's changes
(`git diff v<previous>..HEAD` over the schema, architecture and code), add
or change only the rows they reach, and rerun the proof for those rows; the
query test reruns all of them anyway. A record removed from the system
leaves the document in the same commit. The gaps of the last version are re-read too (What the stage found missing).

Any later edit of the document — the next version's, or one line corrected after the stage closed — ends the same way:
what it touched is checked on the stand and the query test is run. A line corrected after the close, with no test
after it, once stayed wrong for one code of the two it named.

## Guardrails

- **Nothing invented.** A record, job, event or alarm comes from a source
  in the inventory; an operation the system lacks («переотправить письмо
  вручную») is not described as if it existed — the row says how it is done
  today (a SQL update the operator must not run, an admin action, nothing)
  and the gap goes to the report.
- **Read-only.** The document's queries never change data. A routine fix
  that needs a write (requeue a stuck letter) is a numbered procedure with
  its precondition, the exact statement, how to check it worked and how to
  undo it — and the report names it, because a write by hand is a missing
  feature.
- **Personal data.** A query shows a personal field only when the task
  needs it, and the row says so; a log filter never prints one. The
  document holds no secrets — variable names only, as in `deploy.md`.
- **Not the deploy document.** Starting, updating and configuring the
  system stay in `deploy.md`; this document links to it.

## References

- `references/required-records.md` — records a law, a regulation or the
  SRS requires: how to find them, what their section holds, the gaps.
- `references/template.md` — the document's sections and row shapes, with
  the room-booking example.
- `references/proof.md` — the proof run on the test stand and the query
  test.
- `deploy-topology` (skill) — the stand, `deploy.md`, the release folder.
- `pipeline` (skill) — the stage table and the transition question.
