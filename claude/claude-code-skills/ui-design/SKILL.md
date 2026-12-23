---
name: ui-design
description: >-
  Figma design stage: visual direction, mockups from the SRS, restyles, design system, frames edited by hand. Use
  for «нарисуй макеты», «подбери стиль», «перерисуй стильнее», «приведи макеты к системе», «макеты поменялись». A
  screen not in the SRS: brainstorm first.
  Not screen-spec or frontend.
---

# UI Design

Turns settled use cases into **frames**: which screens the product has,
what each one lets each role do, and how every flow, state and error looks.
The design starts right after the SRS and does not wait for the API — a
screen is drawn from what the actor must do and see, not from the endpoints
that will serve it. `screen-spec` later reads these frames together with
the OpenAPI contract and writes the per-screen spec.

Before the first frame the look is chosen: the **visual direction** —
palette, type, shape, density and the one characteristic thing — offered as
two or three style tiles in Figma and picked by the user. A new look for
frames already drawn is a **restyle**: the look changes; structure, texts
and ids stay.

The only file this skill writes in the repo is the **frames register** — a
map from screen ids to Figma nodes, not a contract. Every widget,
presentation, layout and wording choice lives on the frames, picked by the
Figma builder by `ux-patterns`. Nothing here is fed back into the SRS —
except what the user changes while looking at the frames that is not the
look but the behaviour: a field, a step, a right, a rule («убери поле»,
«пусть отмена будет без подтверждения»). That is a changed decision for the
SRS, landed and committed before the frame is redrawn (`pipeline` →
`references/decision-changes.md`).

Write the register and every user-facing message in Russian. Do not
translate ids (`S-`, `M-`, `UC-`, `Alt-`, `Exc-`, `AC-`, `A-`, `BR-`).

## Scope

**USE when:**
- An SRS exists and a human faces a screen
- The user has a Figma file to fill (an empty one is enough), wants one
  created, or a designer already drew frames that need ids and a
  completeness check
- The SRS grew (an increment) and the frames must follow

**NOT for:**
- What each element does, which operation it calls, its error outcomes —
  `screen-spec`, after the frames and the OpenAPI contract exist
- Deciding what to build — the SRS (`srs-writer`)
- Production screen code — `frontend` through `plan` → `work`

If there is no human-facing surface (an API, a worker, a CLI), say so in
one line and stop. Do not invent a console. The whole design branch is
skipped; `pipeline` names what follows.

**Handed to another person?** In the session of a person who picks this
stage up from the branch (`pipeline` → `references/team.md`): the version comes from the
branch `iteration/<version>`, inputs arrive by `git pull --rebase`, only this
stage's documents are written — each committed the moment it is finished
and pushed by the plugin once final, at the stage's close (`pipeline` →
Commit each document) — and the stage closes as usual, its stamp included.

## Inputs

| Input | When |
|---|---|
| SRS `documentation/requirements/srs/srs.md` | always: actors and roles (§ actors), use cases with Main / Alt / Exc flows and their AC, business rules, NFR (widths, accessibility, languages). No SRS: ask once for it; do not invent `UC-` ids |
| `ui-wishes.md` beside the SRS (`documentation/requirements/srs/`) | when it exists. An input, never a contract: the builder weighs each wish against `ux-patterns` and the use case and may decide otherwise. A frame that departs from a wish is not a gap and not a finding anywhere |
| `ux-patterns` | always: the product-type variants and the completeness checklist (Полнота макета) |
| `ui-ux-pro-max`, `frontend-design` | the visual-direction step and a restyle: the design data, and the way to turn it into options that fit this product |
| A brand book or brand colours | when the SRS or the user names them: they pin the direction |
| Figma file | always; asked once (Entry question) unless the register already holds it |
| The frames register | on every run after the first: it holds the file, the mode, the header lines and every S-id |

Not inputs: `documentation/api/openapi.yaml` and the DB schema. A frame
never cites an `operationId` or a column; errors are drawn per SRS exception
flow (`UC-3 Exc-1`), and `screen-spec` maps them to status codes later.
Questions addressed here: `open_questions.py "$PWD" --for "макеты"` (`doc-versioning/scripts/`) — before
the builder's dispatch the session asks the group «спросить пользователя» and settles or asks the rest (`pipeline` → `references/decision-changes.md` → Questions
addressed to a stage, that section only).

## Order of a run

1. Entry question — only when there is no register yet.
2. Header lines — product type, widths, accessibility.
3. Design system, then visual direction — the file's library or
   variables are read first; the direction runs when the look is not
   chosen yet, or the user asks for a new one.
4. Mode **draw**: screen set and coverage plan → drawing → verification.
   Mode **index**: indexing → completeness questions to the designer.
   **Restyle**: the existing frames take the chosen direction →
   verification. **Redraw**: every screen drawn anew on a new page, the old
   frames untouched → verification. **System**: a file drawn before the
   two-layer design system is brought to it, the look unchanged →
   verification. **Frames changed by hand**: the register, the screens
   check, then the specs and cases, follow the edited frames.
5. Quality gate, then Closing and the next stage.

A later run (an SRS increment, a redesign request, «дорисуй состояние»,
«перекрась макеты») starts at step 2 with the register it finds, and
touches only what changed.

**Progress file.** Before the first Figma dispatch of a run (tiles,
drawing, restyle, redraw, renaming) create
`documentation/plans/<version>/progress-design.md` per `pipeline` →
`references/progress-files.md`, every tile and screen `⏳ ждёт`, and pass
it to the builder as `PROGRESS FILE`. The builder marks each screen
`🔄 в работе` → `✅ готово: <nodeId>`; the session checks each one (a failed one →
`🔁 возвращено: <что>`). For the chat, run `python3
"${CLAUDE_SKILL_DIR}/../pipeline/scripts/progress_link.py"
documentation/plans/<version>/progress-design.md` (add `--desktop` when
the session has the built-in browser) and paste the line it prints as is — before the first dispatch and after each returned one. The
file is how the user tells progress from a hang. The context never stops the stage: the host compacts it, and the progress file and `resume.md` hold each frame's state (`pipeline` → `references/context.md` → Compaction).

## Entry question

Only when there is no register yet: read `references/entry-question.md`
before asking — which options the design owner leaves, the question text,
creating the file for option C, and recording the answer as **Кадры
рисует** and **Дизайн ведёт** in the register header. A later run reads the
header and asks neither question again.

## Figma MCP

The Figma MCP is required in both modes. If its tools are missing or
unauthorized, stop: do not invent node ids, and tell the user to connect and
authorize the Figma MCP once with `/mcp`. Use the `figma-*` skills when
installed; otherwise the MCP tools directly (`mcp__figma__*`, or
`mcp__plugin_dev-pipeline_figma__*` when the server comes from this plugin).

**Figma limits.** Figma counts the MCP's reads (`get_metadata`,
`get_screenshot`, `get_design_context`, …) against the user's seat: a View
or Collab seat, or the Starter plan, cannot draw one screen set; a Full or
Dev seat on a paid plan can. Before the first Figma dispatch of a
sitting, say it in one line when `whoami` or the user shows a View or
Collab seat or the Starter plan, and recommend a Full or Dev seat before
drawing; a run cut off by the limit reports the screens left `черновик`.
Keep reads to what a step needs — one `get_screenshot` per screen, not per
element. The current figures, which change: developers.figma.com → Figma
MCP server → Rate limits.

## Artifact — the frames register

Write `<repo-root>/documentation/ui/frames-register.md`. Resolve
`<repo-root>` via `git rev-parse --show-toplevel` (cwd if not a git repo).
`documentation/ui/` is shared with the screen specs `screen-spec` writes
(`screen-specs/`) and the test cases; create it when missing. Several UI
products (a client app and an admin) get one subfolder each,
`documentation/ui/<product>/`, holding the same files; one product keeps
everything straight in `documentation/ui/`. Read
`references/frames-register.md` before writing the register the first time —
it has the template and a filled example.

The register is an unversioned row of the `doc-versioning` Registry: no
`version`, no changelog, edited in place by every run, `updated:` moves on
every write; `screen-spec` cites it by path with no `@<version>`. Its
frontmatter `sources:` pins the SRS version the frames were drawn from
(`srs.md@<version>`), so a stale sweep sees frames that lag the SRS. The
`doc-versioning` → `references/writing-rules.md` → «What, not how it looks» rule does not apply to it: it
names frames.

Its shape — frontmatter, header lines, the Экраны and Общие состояния
tables, the cell rules — is `references/frames-register.md` → Template and
nowhere else, so a new header line or column goes there. Общие состояния
holds the app-wide states with their frames, not as `S-` ids;
`screen-spec` points its общий обработчик there.

Ids are append-only. `S-1…` is assigned here, by design; a screen dropped by
a redesign keeps its id with Статус `черновик` and a note, and its number is
never reused. `M-n` is numbered per screen (`S-2 · M1`). With several UI
products the `S-n` numbering is one over all of them: test cases, the plan and the
scripts name a screen without its product. A set that already repeats a number keeps it; new screens go on
from the highest number of all.

Questions go in `documentation/ui/open-questions.md`, in the
`doc-versioning` → Открытые вопросы format — never into the register.

## Header lines

Fill them from the SRS before any drawing; the builder and `frontend`
otherwise guess them per screen.

| Line | From | When the SRS cannot tell |
|---|---|---|
| **Тип продукта** | the SRS actors: `B2B` (internal or business tool), `B2C` (public consumer web), or per area (`публичный сайт — B2C, админка — B2B`). It picks the variant of every `ux-patterns` rule that has one | row classed `Блокирует старт`, asked in the chat |
| **Размеры** | the NFR on devices, screens and aspect ratios, as width × height (`1920×1080, 1680×1050, 2560×1080`); the main one first, drawn with every state and built first; a narrow width (a tablet, a phone) is drawn where the layout changes; the other desktop sizes are not drawn — the build adapts to them and checks each (UX-74). An older register's «Ширины» (widths only) still holds | row classed `Блокирует старт`, asked in the chat with a proposal: B2B and dashboards `1920×1080 (16:9), 1680×1050 (16:10), 2560×1080 (21:9)`, a phone `375×812` only when asked; B2C `1440×900, 768×1024, 375×812` |
| **Доступность** | the accessibility NFR | default `WCAG 2.2 AA`; say so in one line, no question |

Ask each missing line as its own question, per `grill-me` → "How a question
is shown", with a recommended option. Drawing waits for the answers; once
answered, write the line and remove the row. A deferred answer leaves the
row and nothing is drawn. **Визуальное направление** comes from the next
step, not from the SRS.

## Visual direction

The look every frame shares: palette, type, radius and shadow, density, and
the one characteristic thing. It is chosen once, before the first frame,
written into the register header as **Визуальное направление**, and reused
by every later run.

**The design system is read first.** Before the table below, read what the
file already carries: the libraries enabled in it (`get_libraries`), else
its local variables (`get_variable_defs` on a frame), else `none` — the
packet's `DESIGN SYSTEM`. A linked library already is a look, and style
tiles drawn before this check could contradict it.

| Situation | What happens |
|---|---|
| Mode draw on a file with no product frames and no linked library | the step runs before the screen set is drawn |
| Product frames exist, the register has no direction (they were drawn before this step existed), and nobody asks for a new look | no step: new screens follow the existing frames; the line says `по кадрам файла` |
| The user asks for a new look of existing frames («перекрась», «новый стиль», «переработать интерфейс», «нарисуй заново», «сделай стильнее», «менее шаблонно», «нужен характер») — a designer's frames too | the step runs, then Restyle or Redraw. When the request does not say which, ask once: **перекрасить** — the same frames, only the look changes; or **нарисовать заново на отдельной странице** — every screen drawn anew in the new direction, the old frames left untouched on their page. On a restyle of a designer's file, say once that their look changes and the old one is kept in `🗄 Архив` |
| A linked library, or a designer's frames (mode index), with no request for a new look | no step: the look is theirs; the line says `по библиотеке <имя>` or `по макетам дизайнера` |
| A linked library, and the user asks for a new look | the library is the team's code-facing design system and wins over any direction (`executor-catalog` → `references/figma-packet.md`): a direction reaches only what the file owns — local variables, the layout, the one bold thing outside library components. Say so in the same message as the options; a new look for the components themselves is a change to the library, made by its designer. A restyle of library-bound frames stops |
| The user declines the step (option «без направления» of its question, or «не надо» before it) | no more tiles; the line says `отказ — нейтральная палитра, YYYY-MM-DD`, the packet's `VISUAL DIRECTION` is `declined`, and later runs do not offer the step again unless the user asks |
| The SRS or the user pins the look (a brand book, brand colours) | the options stay inside that; with everything pinned, one option and no question |

Read `references/visual-direction.md` and follow it: a three-line brief
from the SRS; two or three options from `ui-ux-pro-max`, planned by
`frontend-design`, filtered for template tells (UX-60), Cyrillic and
contrast; style tiles drawn by `figma-opus` (`MODE direction`); one
question with the options; the answer written into the register. Drawing
and a restyle wait for the answer.

When the SRS has a public page, the same step offers its landing pattern
(the section order and the place of the main action). The effects the data
suggests are offered as proposals; each one the user picks becomes a line
in `ui-wishes.md`.

## Screen set — information architecture

In mode **draw**, and for new use cases on any later run, the session
decides which screens exist. This is a design decision; it lives only in the
register and the frames, never in the SRS.

1. List every use case with a human actor. A system-only actor (cron,
   webhook, another service) gets no screen.
2. Group by actor area first (a public face and an admin are separate areas
   and may differ in product type), then by the object the actor works on.
3. **One job per screen.** A screen serves the use cases that act on the
   same object in the same context (`Мои брони`: view, cancel, extend). Two
   unrelated jobs in one `S-` id are a question, not a merge.
4. A short task that belongs to a screen (confirm a destructive action, fill
   a small form) is a **nested step** `M-n` of that screen, not a new
   `S-` id. How it is shown — dialog, side panel, own page — is the
   builder's choice (UX-33); the `M` says nothing about presentation.
5. Every human use case lands on at least one screen; every screen serves at
   least one use case. Name each screen by its object or job (`Расписание
   переговорных`), never by its widget.
6. Name the entry for each screen (from where the actor arrives) and its
   neighbours — this is what the builder draws as navigation.

Then build the **coverage plan**: run `ux-patterns` → Полнота макета against
the screen set and write, per screen, what the frames must show — the flows
by id (`UC-3`, `UC-3 Alt-1`, `UC-3 Exc-2`), which actions each role sees or
does not see, the states the screen needs, the destructive actions and the
fields. That plan is the packet's `SCREENS`; the builder decides how. The types of elements the plan calls for
(buttons, fields, checkboxes, lists, tabs, tables, dialogs, notices) go, as component names, into the register line
**Компоненты:** (`references/frames-register.md`) — the packet's `COMPONENTS`, and what the check asks for.

Write the screen set into the register now — rows with empty frame cells
and Статус `черновик` — so a failed dispatch does not lose the ids. Show it
in the chat as a short table (`S-n | Экран | Сценарии | Акторы`) before the
dispatch. It is information, not a question: the
dispatch does not wait, and the user may redirect it at any time.

## Drawing (mode draw)

Read `executor-catalog` and `executor-catalog/references/figma-packet.md`.

**Read the file first, always** — also on the first run and when the
pipeline reached this step on its own. `get_metadata` on every page lists
the product frames already there; they go into the packet's `EXISTING
FRAMES`, and each in-scope screen gets its mark against them:

| Mark | When |
|---|---|
| `новый экран` | an `S-` id with no frame in the file |
| `правка` | the frame exists; this run adds or changes a flow, an action, a state, a field or a role on it |
| `редизайн` | the screen's structure changes, or the user called it a redesign. A new action on the old structure is `правка` |
| `без изменений` | the frame exists and nothing in this run touches it |
| `перекраска` | Restyle: the frame takes the chosen direction; nothing else on it changes |

A screen whose frame exists is never `новый экран`, whatever an earlier
plan said. An increment never redraws existing screens (a redraw of the
whole interface is the user's own request — Redraw on a new page): it touches only
the screens its new or changed use cases reach (the SRS changelog since the
register's `sources:` pin names them), and every other screen is `без изменений`,
keeps its ids, and stays out of `SCREENS`. A frame the register cites but
the file no longer has is a row in `open-questions.md`, not a silent
redraw.

**Design system.** The packet's `DESIGN SYSTEM` is what the
visual-direction step read (a linked library, local variables, or `none`);
read it now when that step did not run. With `none` the builder
creates the token set from the chosen direction (the packet's `VISUAL
DIRECTION`) and draws the components itself in the shadcn/ui style; say so
in one line and that a shadcn/ui kit linked as a library (for example the
free Obra one) would bring the frames closer to the code. This is
information; the dispatch does not wait.

**Routing:**

| Situation | Executor |
|---|---|
| The file has no product frames, or any screen is `новый экран` or `редизайн`, or an app-wide state frame is missing | `figma-opus`, `MODE draw` |
| Every touched screen is `правка` | `figma-sonnet`, `MODE edit` |
| Style tiles of the visual direction | `figma-opus`, `MODE direction` |
| The existing frames take a new direction; nothing else changes | `figma-sonnet`, `MODE restyle` |
| A file drawn before the design system is brought to it, the look unchanged (System) | `figma-sonnet`, `MODE system` |
| Every in-scope screen is `без изменений` and the completeness check passes | nobody |

One subagent for the whole set; do not parallelize edits to one file.
Dispatch the row's agent (`dev-pipeline:figma-opus` or
`dev-pipeline:figma-sonnet`) per `executor-catalog` → Dispatch contract.

**Verification.** The report is the builder's claim. Before writing any id,
call `get_metadata` on each returned `nodeId`. An id that does not resolve,
or whose frame name does not start with its `S-` id (or `Общее ·` for an
app-wide state), is not written; that screen is not done. Then rerun the
completeness check on what is really in the file — the layer names
(`действие: …`, `ввод: …`, `шаг: M…`) and the state frames make it
checkable from metadata; one `get_screenshot` of a screen's `S-n · Аннотация`
frame shows its «Элементы» and «Тексты» tables. A miss goes back to
`figma-sonnet` with only the missing items, round after round while each
round places at least one (`pipeline` → `references/convergence.md`); an item no round can
place is a row in `open-questions.md` and the screen stays `черновик`.

Then check how the file is built inside (`frontend-design` → `references/figma-system.md`): read
`references/figma-check.md` and run it — `scripts/figma_audit.py`, every reading saved under its own name. «Ошибки»
go back to the builder as `AUDIT`; exit code 2 — read again, nothing goes to the builder; an error only in what
this run did not draw is not sent back: offer System once. Then the header line **Система в Figma**. Why: a file
that only looks right — hex fills, no focus variant, detached copies — was the designer's complaint, and the
frames' ids alone do not show it.

Write the verified ids into the register and set a screen to `готово к
разработке` when its frames resolve, its completeness items pass, and its
Figma section is named `… · готово к разработке`. Move the `sources:` pin to
the SRS version the run drew from and `updated:` to today.

On failure (`BLOCKED`, unresolved ids), leave the ids empty and the screens
`черновик`, report what blocked, and do not offer the next stage.

## Restyle and redraw

A new look for frames that already exist, after the user chose a direction.
Read `references/restyle-redraw.md` and follow it.

- **Restyle** — the same frames take the direction (`figma-sonnet`, `MODE
  restyle`); structure, layer names, texts, annotations and every `nodeId`
  stay, so the register and the screen specs stay valid.
- **Redraw on a new page** — every screen drawn anew in the direction on a
  page `✅ Экраны · «<имя>»` (`figma-opus`, `MODE draw`), the old frames
  untouched on theirs; S-ids, M-ids and element № stay.

The library-bound stop and the next stage after each are in that reference.

## System — a file brought to the design system

A file drawn before 1.2.308 (one collection of hex roles, no styles, controls without focus or disabled) is
brought to `frontend-design` → `references/figma-system.md` without changing its look — on the user's request
(«приведи макеты к системе», «сделай системность компонентов»), the `upgrade-docs` change `figma-system`, or the
offer after a failed check. Read `references/system-mode.md` and follow it: the check and a picture of every frame
before, `figma-sonnet` with `MODE system`, every nodeId kept, the pictures compared after, the register line.

## Frames changed by hand

The user or a designer edited the frames after this stage («макеты поменялись», «я поправил кадры»,
«дизайнер изменил макеты», «обнови реестр под макеты») and the project has a register. Read
`references/frames-changed.md` and follow it: every register frame read and compared (a table of changes in
the chat), the register updated in place with ids kept, changes of behaviour taken into the SRS, the screens
checked against it, then the specs and cases of exactly the changed screens. Why: a hand-edited frame drifts
from the specs silently, and the mismatch surfaces only in the acceptance run, weeks later. Not a restyle
(a new look) and not a redesign of a screen's structure — those go through Restyle or the SRS.

## Indexing (mode index)

A designer drew the frames; this skill describes them and finds what is
missing. It does not draw over a designer's work.

1. Read the file: `get_metadata` on every page (frame names, layer names,
   ids), one `get_screenshot` per screen frame. Use `get_design_context`
   only when metadata and the screenshot cannot tell what an element is,
   and load `figma-design-to-code` before that call — it is a code read and
   pulls assets this step does not need.
2. Recognise screens, their state frames and nested-step frames. Assign
   `S-n` in the order of the user's path; map each frame to the use cases
   and actors it serves. A frame whose role is unclear (is this a state of
   S-2 or its own screen?) is a question to the user, one per message.
3. Fill the register with the designer's frames as they are. Do not rename
   frames to `S-n · …`: the register is the map, and a designer's file
   keeps its names.
4. Run `ux-patterns` → Полнота макета against what is drawn. Every miss is a
   question to the designer: a row in `open-questions.md` («Дизайнеру: нет
   кадра для UC-3 Exc-2 — бронь уже отменена (спросить пользователя, YYYY-MM-DD)»), classed `Блокирует старт`
   when a use-case flow or a role has no frame, otherwise `Отложено`. List
   them in the chat too, grouped by screen.
5. Layers named by action (`действие: отмена брони`) and an `S-n · Аннотация`
   frame with numbered «Элементы» and the «Тексты» table let `screen-spec`
   map the frames reliably. When the file lacks them, ask once, in one
   message, whether to add them: renaming layers and adding annotation
   frames beside the screens, without changing anything the actor sees. A
   yes dispatches `figma-sonnet` with `MODE rename` (see the packet); a no
   is recorded in the register header (**Слои по действиям:** нет) and
   `screen-spec` reads the frames as they are — elements numbered in
   reading order, every text copied from its text layer and marked «текст
   слоя». Recommend yes: the annotation gives each element a number that
   stays across iterations and each text its flow, which the screen specs,
   the test cases and the code all cite.

A screen in index mode becomes `готово к разработке` when its frames are
in the register and no `Блокирует старт` row names it. When the user asks to
fill a gap rather than wait for the designer, that screen is drawn as in
mode draw — `figma-opus` matches the designer's look from `EXISTING FRAMES`.

## Quality gate

Check before closing; a failure is fixed or becomes an `open-questions.md`
row named in Closing.

1. Every human use case is on at least one screen, and every screen serves
   at least one use case — Screen set.
2. Every `ux-patterns` → Полнота макета item holds for every in-scope
   screen, or has its row in `open-questions.md` — Verification / Indexing.
3. Every id in the register resolves in the file (`get_metadata`); none was
   copied from a report unchecked.
4. No `без изменений` screen was redrawn, moved, or renamed; no frame in
   `EXISTING FRAMES` changed outside the run's `SCREENS`; after a redraw on
   a new page, no old frame changed at all.
5. The header has **Тип продукта**, **Размеры** (or an older **Ширины**) and **Доступность**, or the
   run stopped on their `Блокирует старт` rows.
6. The register cites no `operationId`, column, or HTTP status — those
   belong to `screen-spec`.
7. Ids were only appended: no `S-` or `M-` id was renumbered or reused.
8. The header has **Визуальное направление**, or says whose look the
   frames follow (a library, the file's frames, a designer) or that the
   user declined the step.
9. The screenshots show realistic content in Russian — no «Lorem ipsum»,
   «Название 1» or empty tables standing in for data.
10. After every run that drew or changed frames, `figma_audit.py check`
    printed no «Ошибки» line, or each left one is an `open-questions.md`
    row; the header's **Система в Figma** line says so.

## Gate and next stage

The frames are not a document, so this stage has no `grill-me` or
`doc-review`. Its two gates are the user's look and the screens check —
`references/after-frames.md`, read when the frames of a draw, an index or a
redraw are done (not after a restyle or System: nothing the user decides
moved); «макеты поменялись» runs the check inside its own mode. The completeness check above stays this
skill's own; `ui-wishes.md` is never grounds for a finding in any of them.

## Closing

Report, in Russian: the register path, the mode, `S-1–S-n` with each
screen's mark for this run (`новый экран`, `правка`, `редизайн`, `без
изменений`), which executor drew (or that none did), the open rows by
class, and the list «Решено без вас» (`decision-changes.md`; each settled row marked `Решено: <где>`).

When frames were drawn, list the Figma sections whose name now ends in
`готово к разработке` and ask the user to mark them **Ready for dev** in Dev
Mode — the pipeline cannot set that status itself. One line, not a
question; the stage does not wait for it.

After a restyle, name the direction and the screens restyled; after a
redraw, the new page and the screens drawn on it; after System, what was
built (collections, styles, component sets) and the contrast questions.
After any drawing run, the Figma check in one line: errors left (none, or
their rows) and the count of notes.

Then, when the frames are done, this one line, as is: «Макеты готовы, реестр кадров записан. Если позже
поправите кадры в Figma сами, напишите «макеты поменялись» — я обновлю реестр, ТЗ на экраны и тест-кейсы
под ваши правки.» Name only the documents that exist: before any screen spec, «я обновлю реестр под ваши
правки»; with specs and no cases, «реестр и ТЗ на экраны». Why: the look itself is asked next (`references/after-frames.md`), but
without this line a later edit made in Figma never reaches the documents (Frames changed by hand).

Then the two gates (`references/after-frames.md`). After them read
`pipeline` and ask about the next stage per "What to offer at a
close" (in the screens-first order the backend's first stage; else normally `screen-spec`, which needs these frames and the OpenAPI
contract; the contract not closed yet — the backend's first stage not
closed, or, while the other session runs it, nothing: say what the specs
wait for and where it is being done, and end the sitting; after a
restyle or a redraw, the stage `references/restyle-redraw.md` names), per "Asking before a transition". «Остановиться» stops the sitting. While frames are still
missing (a failed dispatch, a blocking header row), the last message is the
blocker, not the next stage.
