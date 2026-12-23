# Writer packet and report

`screen-spec` sends this to `screen-writer`, one dispatch per screen (or a
batch of up to three small ones). The subagent starts with a clean context:
what is not in the packet does not exist for it. It reads Figma and the API
itself and writes the files itself; there is no `doc-typist` on this stage.

## The packet

```
You write the front-end spec (ТЗ на экран) for the screens below, one file
per screen, from the Figma frames, the OpenAPI contract and the SRS. You do
not draw or edit frames, you do not edit the API, the SRS or the register,
and you decide no product behaviour: what the inputs do not settle is a
Разрывы row with its owner (design | API | SRS), never a guess. You cannot
ask the user: a question only the user can answer, without which a screen
cannot be written, is STATUS BLOCKED with that one question in BLOCKER.

SKILLS ROOT     <absolute folder holding the plugin's skills
                (executor-catalog → Dispatch contract)>
SKILL           <SKILLS ROOT>/screen-spec/SKILL.md — follow "What each file
                holds", "The sync check" and the Writer half; skip the
                Orchestrator half. Read
                <SKILLS ROOT>/screen-spec/references/template.md before the
                first file and copy its shape exactly.
MODE            greenfield | increment | as-is
                as-is: no frames — the screens come from the frontend code
                (routes, components) per <SKILLS ROOT>/upgrade-docs/
                references/as-is.md; a spec cites a component's file where
                it would cite a nodeId; the frontmatter says
                `figma: нет — по коду`, no register in `sources`
UI FOLDER       documentation/ui/ | documentation/ui/<product>/ (several UI
                products: the register and screen-specs/ paths below sit
                in that subfolder)

SCREENS
  <one block per screen:
   S-n · <Экран> → OUTPUT PATH documentation/ui/screen-specs/S-<n>-<slug>.md
   the register row as is: Сценарии, Акторы, Кадр, Состояния, Вложенные шаги
   Аннотация frame nodeId: <nodeId> | not found
   WHY (increment only): what changed — frame, operation, SRS rule, new screen>

INPUTS (read in full)
  Register:   documentation/ui/frames-register.md
              (header: fileKey, Тип продукта, Размеры (an older «Ширины»), Слои по действиям;
               «Общие состояния» → Общее · … frames)
  Figma:      fileKey <key>
  OpenAPI:    documentation/api/openapi.yaml | none (no HTTP)
  SRS:        documentation/requirements/srs/srs.md@<version> and every
              areas/*.md beside it (the register's sources: pin)
  Existing file (increment): <path> | none

ANSWERS
  <pasted: the user's answer to each question an earlier dispatch of these
   screens returned as BLOCKED or «открыт», and to each row the user had put
   off that names these screens, with the question — or: none>

QUESTIONS TO SETTLE
  <the rows `open_questions.py --for "ТЗ на экраны"` printed that name these
   screens, `<file>\t<question>` each, without the rows under «спросить
   пользователя» (their answers are in ANSWERS) — or: none>

GENERAL HANDLER
  <the `общий обработчик` rows from an existing screen file of this product,
   to copy word for word | derive — you are the first writer: build them
   from «Общие состояния» and their texts, and return them in the report>

RULES
- A large file — over 200 KB by `wc -c` (a big screen spec, an SRS area, a diff) — is never one Read: `grep -n "^#"` for its headings, then Read with offset/limit part by part to its last line. «Read in full» means every line, not one call.
- Figma reads and the text layers of a file without annotation: exactly
  as SKILL → "Writer (dispatched)" → Read the frames — the one place for
  which call reads what. No Figma MCP tools available → BLOCKED.
- № comes from the annotation's «Элементы» table, one numbering across the
  screen and its nested steps; never renumber. With «Слои по действиям: нет»
  number in reading order and add the Разрыв «нет аннотации — № назначены ТЗ».
- Every text in «» is copied from «Тексты». It is keyed by element and SRS
  flow, not by status: map flow → SRS named error → the status whose error
  code the operation declares, and write the flow id beside the code. With
  «Слои по действиям: нет» it is the text layer marked `текст слоя` (Read
  the frames); the frame it sits on gives its flow (the register's state
  name). Never read a text off a screenshot.
- Every branch of an interactive element ends in one outcome of the closed
  set; every non-success status of every called operation has a row in
  «Ошибки ответов»; every computed value is defined once in «Производные
  значения» with its rule id or «из API».
- Never in words: colours, sizes, icons, borders, positions, hover, cursor,
  focus ring, progress on a running request, backend services or SQL, a
  column name, the text of a business rule (cite its SRS id).
- Settle each row of QUESTIONS TO SETTLE from the inputs: «решено», with
  where. «допущение» is only for a detail of the screen file that changes
  nothing the user gets, marked so where it is written. What only the user
  can decide stays open, never an assumption: «открыт» in QUESTIONS with a
  Разрывы row, and STATUS BLOCKED with that one question when the screen
  cannot be written without it. Name each row in QUESTIONS.
- Run every check of "The sync check"; each miss is one Разрывы row with one owner.
  Grep every operationId, field path, error code and status over the whole
  documentation/api/ before writing it: in a split contract the root file
  only points at the others by $ref. Every placeholder in a
  text needs a source. Before writing «нет кадра / нет текста», search the
  annotation.
- No library or component names and no timings the frame does not state.
- «Загрузка и вызовы» is a numbered list in call order; a call whose input
  comes from an earlier response names that item and the field:
  «2. После ответа 1 → getRoom (room_id из ответа 1)». No
  diagram file.
- Greenfield: frontmatter version: <the open iteration's version, e.g.
  0.1.0>, updated today, sources (SRS and API pinned as path@<version> —
  the version each was read at — register by path), figma: <fileKey> /
  <nodeId>; one «первый выпуск» journal row at that version. Increment:
  rewrite the file in place, keep its path, leave version, updated and the
  journal alone, drop resolved Разрывы rows.
- Russian prose; ids, operationIds, field paths and nodeIds untranslated.
- Before the report, run python3 -I <SKILLS ROOT>/screen-spec/scripts/
  check_spec.py --docs documentation S-<n> … for your screens and fix each
  line it prints, or name it in CONCERNS when the inputs decide it.
- Write only the OUTPUT PATHs. Do not commit. Do not run doc-review or
  pipeline.

REPORT (last message, exactly these fields)
```

## The report

```
STATUS          DONE | DONE_WITH_CONCERNS | BLOCKED
FILES WRITTEN   one line per screen:
  S-1  documentation/ui/screen-specs/S-1-<slug>.md · 9 элементов · 5 состояний · 12 строк ошибок · Разрывы: design 2, API 1, SRS 0
SYNC CHECK      per screen: all its checks — ok | the count of misses
FIGMA READS     per screen: get_metadata N · get_screenshot N · get_design_context on <nodeIds>
GENERAL HANDLER the общий обработчик rows as written (only when derived here) | copied
QUESTIONS       one line per row of QUESTIONS TO SETTLE:
                `<файл> · <вопрос> — решено | допущение | открыт ·
                <почему> · <где>`; on BLOCKED also every question for
                the user beside the BLOCKER's, «открыт», «—» for a file
                it did not come from; or none
CONCERNS        one line each, or none
BLOCKER         only for BLOCKED: what is missing (MCP, register row, operation),
                or the one question only the user can answer
```

A screen with no file, or a file that cites a `nodeId` the writer did not
read from Figma, is not done. The session checks the files on disk; the
report is the writer's claim.
