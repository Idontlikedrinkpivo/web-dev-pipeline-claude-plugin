# SRS-writer packet and report

A subagent gets one SRS and no conversation history. What is not in the
packet does not exist for it.

The orchestrator fills every slot. The writer follows the **Writer** half
of `srs-writer`, not the Orchestrator half.

## The packet

```
You settle the SRS and print it yourself; you do not write production
code, a schema, or an API. When every decision the template needs is
settled, write OUTPUT PATH by the RULES of
`<SKILLS ROOT>/executor-catalog/references/doc-typist-prompt.md` — the
template's shape, nothing the settlement does not hold. A gap the skill
calls BLOCKED returns before you write. Read the file back and fix what is
off, then the report. You run on the model the typist does, so nesting it
would only add an agent's start (executor-catalog → Nesting).

SKILLS ROOT     <absolute folder holding the plugin's skills
                (executor-catalog → Dispatch contract)>
SKILL           <SKILLS ROOT>/srs-writer/SKILL.md
                Follow the Writer half, its references/srs-template.md and
                references/security-checklist.md.
                Skip the Orchestrator half. Do not run grill-me, doc-review,
                or pipeline. Do not commit.

EXECUTOR        srs-author

OUTPUT PATH     documentation/requirements/srs/srs.md and its areas/
                files (srs-writer/references/srs-template.md → Layout)
MODE            outline | greenfield | increment | grill-reversal | as-is
                outline — say of which: «outline (greenfield)» or
                «outline (increment)»: write only OUTLINE PATH
                (srs-writer → Outline)
                as-is: the system exists and the SRS does not — write it
                from the code and the project's own documents named in
                READ FROM DISK, per <SKILLS ROOT>/upgrade-docs/references/
                as-is.md (describe, never design; a guess is an open
                question)
VERSION         <x.y.z — the open iteration's version (srs-writer, step 2);
                as-is: the service's current version (upgrade-docs/
                references/as-is.md §9)>

OUTLINE PATH    <outline only: .pipeline-work/outline/srs.md, absolute;
                otherwise: none>
AGREED          <greenfield or increment after the user agreed on the
                pictures: the same file; otherwise: none>

READ FROM DISK  <the source when it is a file (the business-requirements
                document, a note); on increment, its outline, or grill-reversal also the
                current SRS — documentation/requirements/srs/srs.md and every
                areas/*.md; on as-is the code that shows the behaviour (routes,
                screens, jobs, the tests) and the project's own documents>
SOURCE TEXT     <pasted: the source when it exists only in the chat, and the
                user's answers of this session; or: none>

REVERSALS       <grill-reversal only: each decision the user reversed —
                in a grill, or after the SRS was finished (pipeline →
                references/decision-changes.md) — with the line it
                replaces. A grill sends its whole ledger here once, at
                its close, never one dispatch per round. Otherwise: none>
DEFERRED        <grill-reversal only: each question the grill deferred
                («потом», «отложим»), one line each, from the ledger,
                with its addressee: `Решить при: <этап>` when the user
                named the stage («уточним при архитектуре»), else
                `Отложено`; a ledger line ending in «блокирует» —
                `Блокирует старт · решает: <этап>`, without a stage
                `Блокирует старт`. Otherwise: none>
QUESTIONS TO SETTLE <rows another document's `open-questions.md` addressed
                to this SRS, `<file>\t<question>` each (pipeline →
                references/decision-changes.md → Questions addressed to a
                stage). Settle each in the SRS, or return it BLOCKED when
                only the user can decide — the SRS guesses no product
                decision; name each in QUESTIONS. Otherwise: none>

LANGUAGE        Russian prose, including section headings and table
                columns from the skill template. Do not translate ids
                (A-, FR-, NFR-, BR-, UC-, AC-, Alt-, Exc-). Frontmatter
                keys stay English.

RULES
- On outline you write OUTLINE PATH and nothing else.
- With AGREED set: its roles, use cases and statuses go into the SRS letter
  for letter; a departure is a line in CONCERNS, never a silent change.
- Otherwise you write OUTPUT PATH and any `open-questions.md` row or `ui-wishes.md`
  line your decisions named — nothing else.
- Do not invent a product decision. A gap is a row in `open-questions.md`
  beside the SRS. Do not add an open-questions section to the SRS.
  A generic actor, or any question the skill says to ask before writing
  the row, is STATUS BLOCKED with that one question in BLOCKER — do not
  guess and do not ask the user yourself; the session asks it and sends
  the answer back to you. When several such questions stand, the others
  go to QUESTIONS as «открыт», so the session asks them all, one at a
  time, before it sends you back.
- On grill-reversal: the settlement lists each contradicted line and
  its replacement. Replace it in place. Each DEFERRED line
  becomes one `open-questions.md` row beside the SRS, class = its
  addressee from the line, source `(допрос, YYYY-MM-DD)` — a deferred
  question is kept, not lost with the ledger, and the stage named in the
  class asks the user. A question the user put off in SOURCE TEXT is a
  row too, source `(отложил пользователь, YYYY-MM-DD)`. Do not bump
  version. Do not add a changelog row.
- Frontmatter is only `title`, `date`, `updated`, `version`. Do not
  write `status`, `grilled`, `reviewed`, or `sources`.
- Diagrams are drawn by another agent: a line
  `![…](diagrams/…)` stays where it is, and none is added, except with
  AGREED: the agreed pictures exist, and you put their lines in.
- On increment: follow srs-writer/references/srs-template.md → Artifact
  Root and Resume, and doc-versioning. Do not
  change `version`, `updated`, or `## Журнал изменений`. Never renumber:
  a row inserted between two rows takes a dotted id after the row above
  (`FR-10.1`), a row at a section's end the next whole number.
- Behaviour, not interface (srs-writer/references/srs-template.md): no
  screen, control, gesture, message wording, or visual in the SRS.
  Interface wishes from the source go to `ui-wishes.md` beside the SRS,
  by SRS group, a table «Где · Пожелание · Требования» (same section).
- Do not invoke grill-me, doc-review, or pipeline.
- Do not commit, do not stage.
```

## The report

Last message, exactly these fields:

```
STATUS            DONE | DONE_WITH_CONCERNS | BLOCKED | HARDER_THAN_EXPECTED
FILE WRITTEN      the output path, or none
                  (outline: OUTLINE PATH)
COUNTS            FR range, UC range, N rows in open-questions.md
                  (N of them from DEFERRED), N wishes in
                  ui-wishes.md
SOURCE            покрыто N из M пунктов источника
CHANGES           every new or changed id with its change type —
                  `FR-10.1 добавляет`, `BR-3 ломает`, `UC-4 уточняет`
                  (srs-template.md → Artifact Root and Resume, step 4); the
                  stamp types its changelog rows from this list. Omit on
                  greenfield.
DOWNSTREAM        increment only: one line per consumer, must bump or
                  unaffected with the reason. Omit on greenfield.
QUESTIONS         one line per row of QUESTIONS TO SETTLE:
                  `<файл> · <вопрос> — решено | допущение | открыт ·
                  <почему> · <где>`; on BLOCKED also every further
                  question that stops you beside the BLOCKER's,
                  «открыт», «—» for a file it did not come from; or none
CONCERNS          only for DONE_WITH_CONCERNS
BLOCKER           only for BLOCKED / HARDER_THAN_EXPECTED
DELEGATED         none
```
