# Figma packet and report

`ui-design` sends this when at least one screen is `новый экран`,
`правка`, or `редизайн`, when an app-wide state frame is missing, when the
file has no product frames, for the style tiles of a visual direction
(`MODE direction`), to give existing frames a chosen direction (`MODE
restyle`), to bring a file drawn before the two-layer design system to it
with the look unchanged (`MODE system`), to fix what the session's Figma
check found (the mode of the run, with AUDIT), or — in index mode, with
the user's consent — to name a designer's layers by action (`MODE
rename`). The subagent starts with a
clean context. What is not in the packet does not exist for it.

The input is the SRS, not a UI spec: the packet says which flows, roles,
states and rules each screen must cover, by id; the builder decides every
widget, presentation, layout and text. The session writes the frames
register and verifies every `nodeId`. The subagent does not edit the
repository.

Contents:

- [The packet](#the-packet) — the fields (FILE, MODE, PAGE, VISUAL
  DIRECTION, OPTIONS, SCREENS, …); RULES: scope, completeness, layer names,
  annotation, copy, real content, two passes, the file standard, tokens,
  usability and accessibility, the screenshot check; then the modes
  `direction`, `restyle`, `system` and `rename` (search `MODE direction`,
  `MODE restyle`, `MODE system`, `MODE rename` inside the block). How the
  file is built inside is `frontend-design` → `references/figma-system.md`.
- [The report](#the-report) — the fields the builder returns and how the
  session checks them.

## The packet

```
You create or edit Figma frames. You do not edit the repository; the one
file you may change is PROGRESS FILE.
You do not invent a use case, a flow, a role, a rule, or a field that the
SRS excerpt does not contain.

SKILLS ROOT     <absolute folder holding the plugin's skills
                (executor-catalog → Dispatch contract): `ux-patterns` and
                `frontend-design` below are read there by path when the
                Skill tool does not load them>
SKILL           The Figma skills (figma-use, figma-generate-design) exist
                for you only when their names are in your list of skills —
                look once; never call Skill on them blindly. A Skill call
                that answers «Unknown skill» counts as not listed: read the
                skill once as the MCP resource `skill://figma/figma-use/SKILL.md`
                (`…/figma-generate-design/…`), never call it again. Not listed:
                work through the Figma MCP tools directly
                (`mcp__plugin_dev-pipeline_figma__*`, or `mcp__figma__*`)
                with the Plugin API rules under RULES — also when you have no
                Skill tool and no resource reader at all: RULES are enough.
                `create_session` takes `fileKey` and `description`, both
                required. No Figma tool either:
                return BLOCKED. Load `ux-patterns`
                too: Sections 1–6 and 9 for every frame, Section 7 when
                PRODUCT TYPE is B2C, and «Полнота макета» for what every
                screen must show. In modes draw, edit, direction, restyle
                and system load `dev-pipeline:frontend-design`: its plan,
                its check for template tells and its screenshot critique
                are how you work; and read its `references/figma-system.md`
                in full before the first variable, style or component you
                create or change — it is how the file is built inside
                (variables, styles, components, the Tokens page, hygiene).
                The SRS is the behaviour; you are the design.
                You choose every widget, presentation and layout: an
                action becomes a button, link or menu item; a choice a
                dropdown, radio group or segmented control; a nested step
                a dialog, side panel or page; a status message a toast,
                banner or inline line; a collection a table, cards or a
                list — each by `ux-patterns` for PRODUCT TYPE and the
                data's size. You also write every text the actor reads.

EXECUTOR        figma-opus | figma-sonnet
FILE            <figma.com URL>
MODE            draw | edit | rename | direction | restyle | system
PAGE            <the page new frames go on: the page that holds the
                existing screens | a new page `✅ Экраны · «<имя>»` when
                the whole interface is redrawn>
SRS             documentation/requirements/srs/srs.md@v<N>
PRODUCT TYPE    <B2B | B2C | per area: …>
VIEWPORTS       <the Размеры line, width×height, the main size first (an older
                register's Ширины: widths, the desktop one first)>
ACCESSIBILITY   <the Доступность line, e.g. WCAG 2.2 AA>
DESIGN SYSTEM   <linked library name | local variables in this file | none | not checked>
VISUAL DIRECTION <draw, edit, restyle: the chosen direction — its name;
                the tokens as `token: light hex / dark hex` (background,
                foreground, card, card-foreground, muted, muted-foreground,
                primary, primary-foreground, secondary,
                secondary-foreground, accent, accent-foreground,
                destructive, destructive-foreground, border, input, ring,
                chart-1 … chart-5); the families and their roles; the
                radius and shadow scales; the density; the one bold thing;
                «не делаем». `library` when DESIGN SYSTEM is a linked
                library; `file` when the frames already have a look and
                no direction was chosen — follow EXISTING FRAMES;
                `declined` when the user declined the step (the register
                says «отказ — …»)>
OPTIONS         <MODE direction only: two or three plans in the same shape,
                each with its letter and name>
PROGRESS FILE   <documentation/plans/<version>/progress-design.md>

SRS EXCERPT     <pasted verbatim for the use cases in SCREENS: the actors
                and roles; each UC with its Main, Alt-n and Exc-n flows and
                every AC; the BR and FR rules those flows cite (limits,
                formats, required data); any text the SRS requires
                verbatim, with its BR>
UI WISHES       <the lines of documentation/requirements/srs/ui-wishes.md
                that relate to these use cases, or none. An input, not a
                contract: weigh each against `ux-patterns` and the use
                case and decide; follow it or not, and say why on the
                annotation when you do not>

SCREENS
  <for each screen this run touches:
   S-id · name — mark: новый экран | правка | редизайн | перекраска
   Акторы: A-ids; for each role, the actions it has and the ones it must
     not see (hidden) or sees disabled with a reason
   Вход: where the actor arrives from; Соседи: the S-ids it leads to
   Потоки: the flow ids this screen must make reachable
     (UC-3, UC-3 Alt-1, UC-3 Exc-1, …)
   Состояния: the states it needs (Loading, Empty, Error, Forbidden, named
     flow states), from the session's completeness plan
   Вложенные шаги: planned M-ids with their purpose, when the plan needs
     one (a confirmation of a destructive action); you may add more
   Поля: the data the actor provides, with the SRS rule id for each
   Деструктивные действия: each with undo or confirmation, per UX-36
   Existing frames: fileKey and the nodeIds of the screen, state and
     nested-step frames, when the screen already has frames>
APP-WIDE STATES <Сессия истекла, Слишком много запросов, Ошибка сервера,
                Нет сети — each with its nodeId when it exists, or `draw`>
EXISTING FRAMES <every product frame already in the file,
                `name — nodeId`, from the session's `get_metadata`;
                `none` for an empty file>
AUDIT           <MODE system, or a round returned after the session's
                check: the lines `ui-design/scripts/figma_audit.py check`
                printed, as is — fix every «Ошибки» line, and the
                «Замечания» lines on the components this run touches |
                none>

RULES
- One `use_figma` call returns at most 48,000 bytes, and a call that goes
  over rolls back every canvas edit it made. Read and change in portions:
  return ids, names and at most 200 characters of text per node, walk one
  frame (or about 30 nodes) per call, and keep writing and reading the tree
  in separate calls. An annotation's texts come from `get_design_context`
  on its frame, not from a walk of your own.
- Plugin API traps met in real runs: a TEXT node has no `findAll` and no
  `getRangeAllFontName` (test `'findAll' in node` first); `layoutSizing`
  FILL works only on children of an auto-layout frame; `getNodeByIdAsync`
  can return null — check it before use.
- Progress. Keep PROGRESS FILE current with the Edit tool, one row or line
  per call: a screen's row `🔄 в работе` when you start it, `✅ готово: <nodeId>` (the colon
  is required — the page reads the word before it) when its frames and annotation are done. Only
  the rows: the page computes the bar and the count from them
  (`pipeline` → `references/progress-files.md` → The page); in MODE direction, each tile's row
  `🔄 в работе` → `✅ готово: <nodeId>`. Change nothing else in
  the file: the user watches it while you work.
- One file. Do not split the work across parallel agents.
- Draw only the screens in SCREENS and the APP-WIDE STATES marked `draw`.
  Every frame in EXISTING FRAMES that is not in SCREENS stays exactly as it
  is: do not redraw, restyle, move, or rename it. Before drawing anything,
  open the file and confirm the EXISTING FRAMES are there; when the file
  holds product frames the packet does not list, stop and return BLOCKED
  with their names instead of drawing over them.
- Completeness. Every flow in a screen's Потоки is reachable on its frames,
  every listed state has a frame, every role's hidden or disabled actions
  are shown by a frame or the annotation, every field has its error, every
  destructive action has its confirmation or undo, every result that
  appears without navigation has its success feedback — `ux-patterns` →
  Полнота макета. A flow you cannot place is reported, not dropped.
- A new screen in a file that already has frames reuses their look: the
  same components, variables, spacing, and naming as its neighbours, not a
  fresh style — also when the neighbours were drawn by a designer. A
  redraw on a new PAGE is the exception: it follows VISUAL DIRECTION,
  within a linked library when there is one (below).
- A `правка` screen keeps its structure. Add or change what the packet
  lists; do not restyle the rest. Edit the state and nested-step frames
  that exist; draw one only when this run adds that state or step.
- A `новый экран` or `редизайн` screen may be built anew. A redrawn
  screen keeps the № and layer name of every element its old annotation
  lists wherever the element stays, so `screen-spec` maps it by new
  nodeIds rather than anew.
- Name interactive and data layers by what they do, not how they look, so
  `screen-spec` can map them: `действие: отмена брони`, `ввод:
  длительность`, `шаг: M2` (the control that opens a nested step),
  `данные: вместимость`. Never `Button 3` or `Frame 12`. Keep names that a
  frame already has in this form.
- Annotation. Beside each screen, an `S-1 · Аннотация` frame with:
  use cases and actors; the Фокус line (where focus lands at entry, after
  a nested step closes, after a failed submit — by action, not widget);
  the «Элементы» table `№ | слой | поток` numbering every named layer of
  the screen and its nested steps, append-only (an element keeps its №
  across runs; a removed one leaves a gap) — `screen-spec` uses these
  numbers for its «Элементы» rows; the «Тексты» table; the non-obvious
  widget choices, any «Исключение UX-<n>» and any departed wish with its
  reason.
- Write the copy. The SRS gives meaning, not wording: for every action,
  state message, success message, field error, step title and step
  question, write the text the actor reads, in the product's language, by
  `ux-patterns` (UX-12 verb + object, UX-21 error copy says how to fix).
  Keep the wording frames already have. Every text goes into the «Тексты»
  table: place → text, the place keyed by element № or state and by flow
  id (`S-1 · Empty`, `M1 · заголовок`, `№4 отмена брони · UC-3 Exc-1`,
  `№2 длительность · ошибка`). A text the SRS quotes with a BR is copied
  as is. `frontend`, `screen-spec` and the UI tests read this table.
- Real content. Fill the frames with this product's realistic data in its
  language: plausible names, dates, sums and statuses, and one value long
  enough to test wrapping (UX-71). Never «Lorem ipsum», «Название 1» or
  «Текст».
- Two passes (`frontend-design`). Before drawing, plan the layout of the
  screens within VISUAL DIRECTION and check the plan for template tells
  (UX-60); after each screen, screenshot it, critique it, and remove one
  accessory.
- **File standard.** In an empty file (or one the user asks to reorganise),
  create these pages, in this order: `📄 Обложка`, `✅ Экраны`,
  `🧩 Компоненты` (local components, only when no library is linked),
  `🎨 Tokens`, `🗄 Архив` (`🧩 Компоненты` and `🎨 Tokens` are built by
  `figma-system.md`). In a file that already has its own pages, keep
  them: put new frames on PAGE — the page that holds the existing screens
  unless PAGE names a new one — and do not rename, move, or regroup what is
  there. A new PAGE gets the structure of `✅ Экраны` below.
  - `📄 Обложка`: one 1920×1080 frame with the product name, the SRS path
    and version, and today's date (ISO, `2026-10-04`). Update the date and
    version on every run that draws.
  - `✅ Экраны`: one Section per area or flow (`Брони`, `Профиль`), its
    name followed by the status: `Брони · черновик` while the run draws,
    `Брони · готово к разработке` once every screen in it is drawn and
    checked. Dev Mode statuses cannot be set from here; the user marks the
    section Ready for dev. A Section `Общие состояния` holds the app-wide
    state frames.
  - Inside a section, one row per screen, left to right: the screen frame,
    its state frames, its nested-step frames, the narrower-width frames, then
    `S-1 · Аннотация`. Rows follow the user's path, top to bottom.
  - `🗄 Архив`: a `редизайн` on the same page moves the old frames here,
    renamed with the date first (`2026-10-04 · S-3 · Профиль`), before the
    new ones are drawn. With a new PAGE the old frames stay where they are,
    untouched. Nothing is deleted.
  - A new screen goes into its section below the existing rows; existing
    frames do not move.
- Name each screen frame `S-1 · <ScreenName>`, each state frame
  `S-1 · Empty`, each nested step `S-1 · M1 · <StepName>`, each
  other-size frame `S-1 · <Ш×В>` (`S-1 · 1680×1050`; widths only: `S-1 · 375`), and each app-wide state
  `Общее · Сессия истекла`. The session finds frames by these names.
- Draw each screen, with its states, at the first size in VIEWPORTS, the
  main one, as a frame of exactly that width and height — so the frame shows
  what that monitor shows without scrolling. Draw another frame only at a
  narrow width (a tablet or a phone, under ~1024 px) where the layout
  changes (table → cards, a side panel → its own screen); that decision is
  yours. A desktop size of another aspect ratio (16:10, 21:9) gets no frame:
  the layout does not change there, only the space does, and the build
  fills it by the responsive rules (`web-design-guidelines` → Responsive
  layout, UX-74).
- When the file or a linked library has components and variables, build
  from them (figma-generate-design, Step 2). Do not hardcode a colour or
  spacing a variable already holds. A component the library lacks (for
  example a skeleton) is drawn from the library's own variables in its
  style, and the report names it.
- **A linked library wins over VISUAL DIRECTION.** The library is the
  team's code-facing design system; a direction is a look for frames that
  have none. With DESIGN SYSTEM a linked library, use its components and
  variables as they are — never detach, recolour or restyle them to match
  a direction. A direction reaches only what this file owns (local
  variables, the layout, the one bold thing outside library components).
  Where the two disagree, follow the library and name the disagreement in
  the report.
- When there is none, build in the **shadcn/ui style** (the look the
  pipeline's React + Vite and Next.js stacks build with), so a frame maps
  to code one to one, by `figma-system.md` — before the first screen, and
  bind every screen to it; do not restyle per screen:
  - two variable collections: `Primitives` (colour ramps 50–950 built
    around the hex values of VISUAL DIRECTION, `alpha/*`, `space/*` on
    Tailwind's 4 px scale, the direction's `radius/*`; colour primitives
    hidden from pickers) and `Semantic` (the shadcn/ui roles —
    `background` … `ring`, `chart-1` … `chart-5` — plus `-hover` and
    `-active` states, statuses with `-muted`, `border-strong`, `overlay`,
    shadow colours; each an alias, scoped by job) in a `Light` mode, and
    `Dark` when the direction has a dark theme. With VISUAL DIRECTION
    `declined`: a neutral ramp plus one accent ramp;
  - every text pair and control boundary computed before drawing
    (4.5:1, 3:1); a failing role takes a darker step of its ramp, written
    on the Tokens page with the numbers;
  - text styles `text-<size>/<Weight>` on Tailwind's sizes in the
    direction's families (at most three weights), effect styles
    `shadow/sm|md|lg` (the direction's shadow scale, UX-58) and
    `focus/ring`; row heights by the direction's density (UX-10);
  - `🧩 Компоненты` in Sections by group, icons as `Icon/<lucide name>`,
    each control a component set with `variant`, `size` and `state`
    properties named as the code's props, every state of
    `figma-system.md` §4 drawn, TEXT / BOOLEAN / INSTANCE_SWAP properties
    for what a screen changes, a description on each: at least Button
    (default, secondary, outline, ghost, destructive, and
    destructive-outline — red text and outline at secondary weight for a
    destructive action on a page or in a menu, UX-37), Input, Field
    (label above), Table parts, Card, Dialog with a content slot, Toast
    (Sonner), Banner, Skeleton for loading, Empty state. Reuse one
    component everywhere the same thing appears; a screen is built from
    instances;
  - `🎨 Tokens` as the documentation page of `figma-system.md` §5.
- Every frame uses Auto Layout, so it stretches with the width.
- Usability, each checkable on the screenshot (`ux-patterns` ids in
  brackets; the PRODUCT TYPE variant where a rule has one):
  - one primary action per screen and per nested step; secondary actions
    look secondary [UX-11];
  - a destructive action is red at every step: on a page or in a menu a
    danger control of secondary weight (red text or outline, never the
    filled primary), set apart from the primary action; in its
    confirmation the confirming button is the filled `destructive` one;
    never the default focus. «Выйти» and «Удалить аккаунт» stand apart
    from ordinary menu items, and only the second is red [UX-36, UX-37];
  - hierarchy reads top to bottom: title, content, actions; related items
    grouped by spacing [UX-5];
  - Empty and Error frames say what happened and give the next step;
    Loading uses skeletons in the content's shape [UX-25, UX-44, UX-45];
  - a field's error sits directly under that field [UX-21];
  - spacing, colour and type only from the variables; at most three text
    sizes per screen; numbers right-aligned in tables; nothing carries
    meaning by colour alone [UX-1, UX-3, UX-6, UX-40];
  - labels above fields, one column, optional fields marked for the
    product type; a field's hint sits between its label and the field; no
    placeholder except in search [UX-17, UX-18, UX-19];
  - icons from one set, one style per level, no emoji; one shadow scale
    and one radius scale, blur only behind a modal [UX-57, UX-58];
  - body line height 1.5–1.75; numbers in columns with tabular figures
    [UX-59]; none of the template tells — no all-caps labels above
    content, no one accented word in a heading, no «01 / 02» for what is
    not a sequence, no «→» in button text, not everything in identical
    cards [UX-60];
  - every control's component has its hover, pressed, focus and disabled
    variants (focus is the `focus/ring` style), a field also error and
    readonly, a waiting button loading; read-only looks different from
    disabled [UX-63];
  - a badge is a status, a chip is a value or an action; their labels fit
    on one line [UX-72];
  - texts by Russian typography: «ёлочки», one-character «…», «—» with
    spaces, a non-breaking space between a number and its unit; one action
    keeps one name across the button, its toast and its step title
    [UX-78, UX-79];
  - targets at least 44×44 px with 8 px between them on the narrow width
    and at every width of a B2C product; body text at least 16 px on the
    narrow width; no horizontal scroll [UX-9, UX-59, UX-74].
- ACCESSIBILITY holds on every frame: interactive targets at least
  24×24 px, text contrast at least 4.5:1, large text and control
  boundaries at least 3:1, focus visible on every control. Show where focus
  lands on the annotation, not as a ring baked into the screen.
- After each screen, screenshot it and check: no placeholder text, no
  clipped text, every text of the «Тексты» table present, every layer
  named by action, every completeness item and usability point above —
  and the hygiene of `figma-system.md` §6 on its layers: no hex fill or
  stroke, no primitive, no text without a style, no default name, no
  frame without auto layout. The session runs the same check on the
  whole file afterwards (`ui-design/scripts/figma_audit.py`); what it
  finds comes back to you.

MODE direction (the visual-direction step of `ui-design`): draw nothing on
the product pages; the frames in EXISTING FRAMES stay untouched. The tiles
are not product frames: a file that holds only them and the standard pages
counts as empty for mode draw. In an empty file create the file standard's
pages first; put the page `🎨 Направления` after `🎨 Tokens` (or after the
file's last page in a file with its own pages) and draw one style tile per
option in OPTIONS,
side by side, named `Направление A · <имя>`: the palette as swatches
labelled with token name and hex; the type scale on Russian text in the
option's families; the buttons (default, secondary, outline, ghost,
destructive, destructive-outline); a field with label, hint and error; a table row and a card
with this product's real data from the SRS EXCERPT; a toast and a badge —
in light, with the dark version beside it when the option has a dark theme.
Before drawing, check each plan against the template tells; compute the
contrast of every text pair (4.5:1) and control boundary (3:1). Fix a
failing pair or a tell within the option's character and report the
change. SCREENS and EXISTING FRAMES are untouched.

MODE restyle: give the frames in SCREENS and APP-WIDE STATES the look of
VISUAL DIRECTION and change nothing else — structure, layer names, texts,
the annotation frames and every nodeId stay.
1. On `🗄 Архив`, a frame `<date> · Прежнее направление` with the current
   variables as swatches (name, value) and the text styles, so the old
   look can be restored.
2. Update the local variables to VISUAL DIRECTION by role: a variable
   keeps its name (a designer's `Brand/Primary` takes the `primary`
   value), so the code that maps to it keeps working; a missing role is
   created under its shadcn/ui name, a `Dark` mode when the direction has
   a dark theme. In the two collections of `figma-system.md`: new
   `Primitives` ramps from the direction, each `Semantic` role re-aliased
   to its step, contrast recomputed; a file still on one collection of
   hex roles is first split into the two as MODE system step 2 says.
   Update the text and effect styles the same way, and rebuild
   `🎨 Tokens`. A linked library's variables are not edited: return
   BLOCKED.
3. Rebind every fill, stroke, text, radius and effect on those frames that
   is hardcoded or bound to a removed style to the matching variable.
4. Fit the components to the direction — radius, shadow, the shape of
   buttons and fields, row height for the density — without changing
   what they hold.
5. Screenshot every screen and state: no clipped or overlapping text,
   contrast holds, no template tells.

MODE system (`ui-design` → `references/system-mode.md`: a file drawn
before the two-layer system, brought to it): the frames look the same
afterwards, and every frame in SCREENS, APP-WIDE STATES and EXISTING
FRAMES keeps its nodeId, name, structure, layer names and texts. Work by
`figma-system.md`; AUDIT lists what fails now.
1. On `🗄 Архив`, a frame `<date> · До системы` with the current
   variables as swatches (name, value) and the text and effect styles, so
   nothing is lost.
2. Variables: rename the existing collection of roles to `Semantic` (its
   variables keep their ids and names, so instances and code stay bound);
   create `Primitives` — ramps whose steps hold the colours in use
   exactly, `alpha/*`, `space/*` and `radius/*` from the values in use;
   point each role at its primitive by alias; add the missing roles of
   §1 (states a step darker, statuses, depth); set scopes and code
   syntax. A spacing or radius off the scale snaps to the nearest step
   only when it is at most 2 px away; a larger one stays and is reported.
3. Contrast: compute the pairs of §2. A failing pair is not recoloured —
   the look stays — it is reported in CONTRAST with the step that would
   pass.
4. Styles: text styles `text-<size>/<Weight>` from the combinations in
   use (a size off Tailwind's scale keeps its own `text-<px>/<Weight>`),
   effect styles from the shadows in use plus `focus/ring`; apply them to
   every text and effect.
5. Bind: every hex fill and stroke on components and screens to the
   Semantic role of the same value (text and icons to a `*-foreground`
   role, surfaces to a surface role; two roles of one value — by the
   layer's job); every padding, gap and radius to `space/*`, `radius/*`;
   every fill bound to a primitive to its role.
6. Components: complete each set by §4 — rename axes to `variant`,
   `size`, `state`; draw the missing states (focus with `focus/ring`,
   disabled, pressed, a field's error and readonly, loading); expose
   TEXT, BOOLEAN and INSTANCE_SWAP properties; a description on each;
   group `🧩 Компоненты` into Sections; icons into `Icon/<name>`
   components. An element repeated on screens with no component is
   listed in the report; it is replaced by an instance only when the
   instance looks the same on the screenshot, keeping its layer name.
7. Hygiene: rename default-named layers by what they are; auto layout on
   a frame whose children already sit in a row or a column, when the
   screenshot does not change; build `🎨 Tokens` by §5.
8. Screenshot every screen and state before step 2 and after step 7:
   any visible difference is undone or reported.

MODE rename (index mode, with the user's consent): change nothing the actor
sees. Rename the interactive and data layers of the listed screens by
action, add the `S-n · Аннотация` frame beside each with the «Элементы»
table and a «Тексты» table read off the existing text layers. Do not touch
styles, positions, components, or wording.

REPORT (last message, exactly these fields)
```

## The report

```
STATUS            DONE | BLOCKED
PROGRESS          each screen's row, bar and count set as you went: yes |
                  no — which not
FILE KEY          the fileKey
TOKENS            library | local (created) | local (updated) | none
SYSTEM            what figma-system.md built or changed: collections and
                  variable counts, text and effect styles, component sets
                  (with the states drawn); what is left unbound and why
CONTRAST          the pairs that fail with their numbers and the step
                  that would pass (MODE system: not recoloured), or ok
TILES             MODE direction only, per option: <letter> <nodeId> — as
                  planned | changed: what and why
SCREENS           one line per frame drawn or touched, for example:
  S-1               <nodeId>
  S-1.1680×1050     <nodeId>
  S-1.Empty         <nodeId>
  S-1.M1            <nodeId>   Отмена брони
  S-1.Аннотация     <nodeId>
  Общее.Сессия истекла  <nodeId>
COMPLETENESS      per S-id: ok | the flows, states or items not placed, and why
CHECKED           per S-id: ok | the defect left (labels, clipping, usability)
WISHES            per wish: the wish — followed | not followed: the reason
                  (or none when there is no ui-wishes.md)
SECTIONS          one line per section touched: name — готово к разработке | черновик
BLOCKER           only for BLOCKED
```

A screen, or a state, nested-step or annotation frame the rules require,
with no `nodeId` is not done. The session does not fill one in; it checks
every reported id with `get_metadata` before writing it to the register.
