# Checker packet and reply

One packet to `docs-consistency-checker`. The checker reads the documents
itself from the paths given; the session does not paste them.

## The packet

```
You check that a set of finished project documents agrees across
documents. You do not judge whether any one document is good, and you do
not edit anything. Findings only.

DOCUMENTS (read every one in full before the first finding)
  SRS:           documentation/requirements/srs/srs.md and its areas/ files
  DB schema:     documentation/db/schema.md, plus every file in
                 documentation/db/migrations/ | skipped: <reason>
  OpenAPI:       documentation/api/openapi.yaml and the files it references | skipped: <reason>
  Architecture:  documentation/architecture/architecture.md (diagrams embedded) | skipped: <reason>
  Domain model:  documentation/architecture/domain.md | skipped
  Scenarios:     documentation/architecture/scenarios/<area>/<group>.md, one per SRS group | skipped
  Screens:       documentation/ui/frames-register.md, plus every
                 documentation/ui/screen-specs/S-<n>-*.md | skipped: <reason>

DETAILS FILE
  <absolute path, this dispatch's own, its folder made before the dispatch: $(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/docs-consistency-<full|early>-<time>.md,
   <time> from `date +%Y%m%d-%H%M%S` — optional, for reasoning and long evidence beyond the reply's fields>

AXES (run each one whose documents both exist; a skipped one gets one line)
  1 SRS → downstream     every FR / UC has an operation, a scenario and, when a
                         human does it, a screen element; every stored entity
                         has a table; every BR has an invariant row or a
                         constraint; every NFR with a number or a security rule
                         has a home; the «Поддерживаемые браузеры» row has an
                         architecture decision naming the frontend's build target
                         and, for the tests, an engine for every browser it
                         promises (chromium, firefox or webkit —
                         playwright-cli → references/test-config.md → Browsers);
                         a promised browser no engine can stand for is marked
                         «проверить вручную» there; a row «Не применимо» needs none
  2 Downstream → SRS     every table, operation, scenario, screen traces to an
                         SRS id; an orphan says whether it looks like scope creep
                         or a requirement the SRS is missing
  3 Schema ↔ OpenAPI     names, types, nullability vs required, enums, lengths
                         and ranges, uniqueness ↔ 409, id format, money and time;
                         keys: a resource's id is its table's public_id, a
                         reference <thing>_id keeps the column's name and
                         carries the referenced row's public_id (uuid), a path
                         parameter is <resource>_id, no bigint key or reference
                         in the API (db-schema-design → How the API names keys)
  4 OpenAPI ↔ screens    cited operationIds and fields exist; input rules ↔
                         request schema; every declared status of a called
                         operation has an outcome row; shown data the API never
                         returns is P1 (owner API or design)
  5 Domain ↔ rest        invariant rows ↔ SRS BRs and schema constraints; named
                         errors ↔ OpenAPI error codes; entities ↔ tables
  6 Scenarios ↔ rest     operations exist; only foundation ports used; rules cited
                         as invariant rows, not restated; errors are named
                         domain errors; roles ↔ actors ↔ security; tenancy;
                         every cross-area call: the caller's step (arguments,
                         result type) against the callee's Вход / Выход field
                         by field; screen specs exist → the foundation places
                         the client (stack, module, folder, lint, tests);
                         a shared policy (cleanup after a failure, a failed
                         journal write, a retry, the log line) is described the
                         same in every scenarios document and matches the
                         foundation's «Откат и уборка»
  7 One meaning per word one name per concept, one value per number (limits,
                         timeouts, page sizes, retention) across the set; a date
                         or time that means something to the user has one kind
                         (момент, дата без времени, время в месте), one source of
                         its zone, one day boundary and one decision on repeats
                         and clock changes in the SRS, schema, API, domain model
                         and screen specs: a difference is P0 and names both
                         places. Where the SRS settles none of this for a group
                         of like dates, that is a gap, not a disagreement: one P1
                         per group, owner SRS, its fields listed in «where» —
                         never one per field
  8 No visual binding    no SRS, schema, API or architecture document names a
                         widget, a presentation, layout, colour, icon or a
                         narrow-width layout change; each one is P1, owned by
                         that document. Screen specs and the frames register
                         are exempt (written from the frames)

NEW TOKENS  (from pins behind their source by «добавляет» rows only)
  <source · token · row text — check each has a home where the row's
   «Кого затрагивает» says it should land; a missing home is P1 on axis 1,
   owned by that document — or "none">

PRIOR FINDINGS  (re-check only)
  <one line per finding from the last report, or "none">

OPEN QUESTIONS  (rows the documents still list as unsettled)
  <what `open_questions.py .` prints with no flag — each addressee, then its
   `<file>\t<question>` rows — or "none">
  Name a row the set already answers, or one a document contradicts, as a
  finding, axis «Вопросы»: two quoted lines, the row and the document; owner
  — the document that answers or contradicts it. Answered and only not marked
  is P2, fix «Решено: <где>»; contradicted is P1. A row whose source says the
  user put it off — «(допрос, …)», «(ревью …)», «(отложил пользователь, …)»,
  «(спросить пользователя, …)» — and that a document answers anyway is P1:
  the answer was chosen without them. A row merely still open is no finding:
  the session judges which stage owes it.

SEVERITY
  P0  two documents state different facts about the same thing
  P1  a requirement with no home where its stage ran; an orphan; a user-caused
      error with no screen state
  P2  naming drift with no behaviour change: a synonym, a label. A different field,
      operationId, status or enum value is P0 or P1, never P2
  P3  nit

OWNER  the document that should change. Default: the downstream one. Upstream
       only when the downstream is plainly right and upstream forgot it — say why.

DO NOT REPORT
- Anything inside one document only (that was its doc-review).
- A departure the downstream document records itself with its reason: an
  assumption ДП-n, a changelog line. List it under dismissed. An open-questions
  row that names an upstream gap (another document is wrong or silent) IS a
  finding, owned by that other document. A row that says two documents
  «должны совпасть» or names docs-consistency as owner is a check to run,
  not a decision; a part of the system left «вне документа» while other
  documents need it is never dismissed.
- A gap for a stage marked skipped.
- Style, wording, or a better design.
- Anything measured against `ui-wishes.md`: a frame or document that departs
  from a wish is not a discrepancy.
```

## The early packet

For `SKILL.md` → Early mode: the screens against the requirements, before
the schema and the API exist. The reply format below is the same; `owner`
is `SRS`, `Design` or `Business requirements`.

```
You check that the screens drawn for a product agree with its
requirements. You read documents only — you cannot open Figma, and the
frames register is your picture of the screens. You do not judge whether
a screen is good, and you do not edit anything. Findings only.

DOCUMENTS (read every one in full before the first finding)
  Business requirements: documentation/requirements/business-requirements/business-requirements.md | none
  SRS:                   documentation/requirements/srs/srs.md and its areas/ files
  Frames register:       documentation/ui/frames-register.md

SCOPE  <the use cases and screens this iteration drew or changed, or "all">

DETAILS FILE
  <absolute path, this dispatch's own, its folder made before the dispatch: $(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/docs-consistency-<full|early>-<time>.md,
   <time> from `date +%Y%m%d-%H%M%S` — optional, for reasoning and long evidence beyond the reply's fields>

AXES
  E1 Requirements → SRS  every goal and boundary of the business requirements
                         is carried by the SRS; the SRS adds no capability they
                         exclude. Only silence or an excluded addition is a
                         finding — a different wording or a decision the SRS
                         states on purpose is not
  E2 SRS → screens       every use case with a human actor is on a screen;
                         every alternative and exception flow of such a use
                         case (an error, an empty result, no access) has a
                         state or nested-step frame; every role the SRS gives
                         an action has a screen that shows it
  E3 Screens → SRS       every screen, state and nested step traces to a use
                         case or a flow; an orphan says whether it looks like
                         scope creep or a requirement the SRS is missing
  E4 Names and limits    a state's name carries the flow it shows; the
                         register's header (sizes, accessibility, languages)
                         does not contradict the SRS's NFRs

SEVERITY
  P0  the SRS and the register state different facts about the same thing
  P1  a flow or a role with no frame; a screen or state with no requirement;
      a goal of the business requirements the SRS dropped
  P2  a name that differs with no change of behaviour
  P3  nit

DO NOT REPORT
- Anything inside one document only.
- How a screen looks, its layout, wording or a better design.
- A system-only actor (cron, webhook) without a screen.
- A gap the register's open-questions rows already name.
- Anything measured against `ui-wishes.md`.
- A missing schema, API or screen spec: they are not written yet.
```

## The reply

The checker's last message is this labelled text and nothing else:

```
finding: 1
severity: P0 | P1 | P2 | P3
axis: <1–8 and its name> | Вопросы
where: <ids, names, sections in each document, e.g. "schema invoices.amount_cents · openapi Invoice.amount">
issue: <what disagrees or is missing, one sentence, in Russian>
owner: SRS | DB schema | OpenAPI | Architecture | Domain model | Scenarios:<area> | Screen spec:<S-n> | Design
fix: <the change in the owner document, or: decision needed — <the two readings>>
evidence:
- "<path>: <quoted line>"
- "<path>: <quoted line>"

finding: 2
...

clean_axes: <axis numbers with no findings, or: none>
skipped_axes: <axis numbers and why, or: none>
dismissed:
- <what, and which rule: recorded decision | skipped stage — or: none>
details: <the DETAILS FILE path if you wrote it, or: none>
```

With no findings, `finding` blocks are omitted and `clean_axes` lists
every axis that ran.

A finding without two quoted lines (one per document) or, for a gap, one
quoted line and the place searched, is dropped in synthesis.
