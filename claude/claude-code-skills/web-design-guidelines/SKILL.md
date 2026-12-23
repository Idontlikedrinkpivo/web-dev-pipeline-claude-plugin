---
name: web-design-guidelines
description: >-
  Code-level UI rules (Vercel guidelines mapped to UX-n): accessibility, focus, forms, motion, performance. Use for
  «проверь вёрстку», «ревью вёрстки». Not mockups (ux-patterns) or the running app (ui-test-cases).
---

# Web interface guidelines

The code-level form of `ux-patterns`: what each rule looks like in markup,
CSS and React. Every rule names the `ux-patterns` rule it belongs to (the
Next.js hydration rules belong to `frontend`'s profile, the browser support
rules to `frontend` itself), so a finding here
and a finding against the frames cite the same id. An
embedded copy of Vercel's Web Interface Guidelines (MIT,
`vercel-labs/web-interface-guidelines`, commit `434b7f9`); `LICENSE` is
the original licence and `VENDORED.md` lists what changed.

Who uses it:

- `frontend` and `impl-ui` write screen code by these rules and, before
  handing a screen unit over, review their own diff with them together with
  `ux-patterns` → «Проверка экрана перед сдачей».
- `code-review-unit` checks a screen unit's diff against them (its UI lens)
  and reports in the format below.
- Directly: the user names files or a folder to check. With no files named,
  ask which ones. These rules read code: «проверь интерфейс» about mockups
  in Figma goes to `ux-patterns` (its rules and «Полнота макета»), about
  the running app to `ui-test-cases` (mode run).

The rules are here in full; do not fetch them from the network. The
upstream file can hold rules that are not yet mapped to `ux-patterns`, and
one of them could contradict a decision this pipeline made (placeholders,
quotes, focus after a failed submit).

## How to review

1. Run `python3 -I "${CLAUDE_SKILL_DIR}/scripts/flag_antipatterns.py"
   <files or folders in scope>` first. It finds the breaches a text search
   can (Anti-patterns below) and prints them in the report format. Each
   line is a candidate: open it and keep it only when the rule holds there.
   A removed outline is judged by Tab in the running app, with forced colours
   on as well: a ring or shadow in the code does not show that focus is seen.
2. Read the files in scope — for a unit, the files its diff touches.
3. Check every rule below that the code can break. A rule marked
   «только по требованиям» applies only when the SRS asks for that
   feature; a Next.js rule only in a Next.js project.
4. Report each breach once, at the line that causes it, with its `UX-n`.
   Say what to change when the fix is not obvious from the finding.

## Rules

### Accessibility

- Icon-only buttons have an accessible name (`aria-label`) → UX-8
- Form controls have a visible `<label>` → UX-17
- Custom interactive elements handle the keyboard (`onKeyDown` / `onKeyUp`); native `<button>` and `<a>` already do → UX-64
- `<button>` for actions, `<a>` / `<Link>` for navigation, never `<div onClick>` → UX-64
- Images have `alt`; a decorative image has `alt=""` → UX-66
- Decorative icons have `aria-hidden="true"` → UX-66
- Toasts and field messages are announced politely (`aria-live="polite"`); a field error is tied to its field with `aria-describedby`; `role="alert"` only for a failed operation → UX-28
- Semantic HTML (`<button>`, `<a>`, `<label>`, `<table>`) before ARIA → UX-64
- Headings in order `<h1>`–`<h6>` → UX-3; a skip link to the main content on pages with navigation → UX-64
- `scroll-margin-top` on heading anchors → UX-65
- Meaningful media has captions, a transcript or a description → UX-66
- Media controls work from the keyboard; decorative media is hidden from assistive technology → UX-61, UX-66

### Focus

- Every interactive element has a visible focus: `focus-visible:ring-*` or equivalent → UX-63
- Never `outline-none` / `outline: none` without a replacement → UX-63
- Focus stays visible in Windows high contrast (forced colours), which removes shadows: a ring alone is a
  `box-shadow`, so the element keeps a transparent outline that forced colours paint (`outline-hidden` in
  Tailwind v4, not `outline-none`) → UX-63
- `:focus-visible` rather than `:focus` (no ring on click) → UX-63
- `:focus-within` for compound controls → UX-63
- Sticky headers, footers and overlays do not cover the focused element → UX-65
- A dialog traps Tab, closes on Esc and returns focus to its trigger; while its own request runs, Esc, the
  close button and an outside click do not close it, so a refusal is shown where the user is looking → UX-34

### Forms

- Inputs have `autocomplete` and a meaningful `name` → UX-19
- The exact `autocomplete` token: sign-in `username` (or `email`) and `current-password`; sign-up and a password
  change `new-password`, so the password manager offers to save or generate; `email`, `tel`, `name`, the address
  tokens (`postal-code`, `address-line1`) → UX-19
- A code from an SMS or email: one field for the whole code, with `autocomplete="one-time-code"`, so the phone offers
  the code from the message. `inputmode="numeric"` only when the code is digits; one with letters keeps the text
  keyboard, and when its letters are capitals only it takes `autocapitalize="characters"` and is upper-cased before the
  check (a physical keyboard ignores the attribute). The code is a string in code and database, never a number, so
  leading zeros survive → UX-19
- `aria-invalid="true"` appears together with the visible error — after the field is left or the form is submitted,
  never on an untouched field at page load — and goes as soon as the value is fixed → UX-20, UX-28
- The right `type` (`email`, `tel`, `url`) and `inputmode` (`numeric`, `decimal`); never `type="number"` → UX-19
- Paste is never blocked (`onPaste` + `preventDefault`) → UX-19
- A click on the label focuses the field (`htmlFor` or a wrapping label) → UX-69
- `spellCheck={false}` on emails, codes and usernames → UX-19
- A checkbox or radio and its label share one hit target, no dead zone → UX-69
- The submit button stays enabled until the request starts; during the request it shows a busy state and ignores repeat presses, without `disabled` (which drops focus) → UX-14, UX-15
- A field's error sits under that field → UX-21; after a failed submit focus goes to the error summary at the top, and a one-field form keeps focus on its field → UX-22
- No placeholder, except in a search field («Поиск по названию…»); a format example goes in the hint between the label and the field → UX-17, UX-19
- `autocomplete="off"` where browser autofill gets in the way (search, internal codes) → UX-19
- Leaving with unsaved changes asks first (`beforeunload` or a router guard) → UX-35

### Motion

The motion tokens — one set for every product, defined once in the theme (CSS variables) and used everywhere:

| Token | Value | For |
|---|---|---|
| `--dur-press` | 120 ms | a press, a toggle, a checkbox |
| `--dur-tooltip` | 150 ms | a tooltip, a small popover |
| `--dur-menu` | 200 ms | a dropdown, a menu, a select |
| `--dur-dialog` | 250 ms | a dialog, a toast; a side panel up to 350 ms |
| exit | about two thirds of the entry | every closing |
| `--ease-out` | `cubic-bezier(0.23, 1, 0.32, 1)` | entering and leaving |
| `--ease-in-out` | `cubic-bezier(0.77, 0, 0.175, 1)` | moving on screen |
| `linear` | — | loading indicators only |

- A duration or a curve written in place of a token; `ease-in` anywhere; a UI animation over 350 ms → UX-61
- `prefers-reduced-motion` removes movement — translate, scale, parallax, smooth scrolling — and keeps opacity and colour transitions; loading indicators keep moving → UX-61
- Not animated: what the user does many times a minute (list navigation, typing feedback) and every keyboard action (a shortcut, the command palette) → UX-61
- A pressed button may use `scale(0.97)` for `--dur-press`; nothing appears from `scale(0)` — start at `scale(0.95)` with opacity 0 → UX-61
- Animate `transform` and `opacity` only → UX-61
- Never `transition: all`; list the properties → UX-61
- A popover grows from the control that opened it (`transform-origin` at its trigger); a dialog from the centre; in SVG, transforms on a `<g>` with `transform-box: fill-box; transform-origin: center` → UX-61
- Tooltips: a delay before the first; while one is open, the next appears at once → UX-61
- What is triggered often and interrupted (a toast, a switch) uses CSS transitions, not keyframes, so it reverses from where it is → UX-61
- Hover effects only inside `@media (hover: hover) and (pointer: fine)` → UX-63
- Animations stop or reverse when the user acts; they never block input → UX-61
- Anything that moves on its own for more than 5 s has pause, stop or hide → UX-61
- Muted decorative loops stop under `prefers-reduced-motion` → UX-61
- An overlay inside an `overflow: hidden` container escapes it through `<dialog>`, the popover API or a portal → UX-61

### Typography

- An ellipsis is one character, `…`, not `...` → UX-78
- Quotes «ёлочки», inner quotes „лапки“; no straight `"` in interface text → UX-78
- A non-breaking space between a number and its unit (`10&nbsp;МБ`, `5&nbsp;мин`), in `№&nbsp;5`, `т.&nbsp;е.`, in shortcuts (`⌘&nbsp;K`) → UX-78
- Waiting states end with `…`: «Загрузка…», «Сохранение…» → UX-78
- `font-variant-numeric: tabular-nums` for number columns, totals and timers → UX-59
- `text-wrap: balance` (or `pretty`) on short multi-line headings → UX-59
- Every font loads with its `cyrillic` subset (`next/font`: `subsets: ['latin', 'cyrillic']`; `@fontsource`: the cyrillic files) → UX-59

### Long content

- Text containers handle long content: `break-words` (`overflow-wrap: anywhere` for links and ids), or `truncate` / `line-clamp-*` for secondary text only — never for actions, errors, names or titles — with the full text reachable without hover → UX-71
- Flex children that hold text have `min-w-0` → UX-71
- Empty strings and arrays render the screen's empty state, not a broken layout → UX-44
- The screen holds short, average and very long values → UX-71
- Text inside a closed accordion, a collapsed block or «Читать дальше» is found by the browser's find-in-page: it is
  kept as `hidden="until-found"` (the kit's prop for it, where the kit has one — `frontend` →
  `references/version-checks.md`), not removed from the page; never for data the user must not see. The browser opens
  such a block by itself, on a found word or a link to an anchor inside, so the component listens for `beforematch` and turns its
  own state and `aria-expanded` to open: otherwise the next render closes the text again → UX-71

### Images

- `<img>` has explicit `width` and `height` → UX-75
- Images below the first screen: `loading="lazy"` → UX-75
- The critical image of the first screen: `priority` or `fetchpriority="high"` → UX-48

### Performance

- Lists over ~50 items are virtualized (`virtua`, `content-visibility: auto`) or paginated → UX-75, UX-43
- No layout reads in render (`getBoundingClientRect`, `offsetHeight`, `offsetWidth`, `scrollTop`) → UX-75
- DOM reads and writes are batched, not interleaved → UX-75
- Prefer uncontrolled inputs; keep a controlled input cheap per keystroke → UX-75
- `<link rel="preconnect">` only for an asset domain of the project's own; fonts and libraries ship in the build, never from a public CDN → UX-75
- Critical fonts: `<link rel="preload" as="font">` with `font-display: swap` → UX-75
- A muted looping `<video autoplay muted loop playsinline>` instead of an animated GIF, with a still alternative; for short loops, an H.264 MP4 source for Safari and a `prefers-reduced-motion` still → UX-75, UX-61

### Navigation and state

- The URL holds the state: filters, tabs, pagination, expanded panels → UX-32
- Links are `<a>` / `<Link>` (Cmd/Ctrl+click and middle click work) → UX-64
- Every stateful view can be linked to (state in the URL, e.g. with nuqs) → UX-32
- A destructive action has a confirmation or an undo window, never runs at once → UX-36

### Touch and interaction

- `touch-action: manipulation` → UX-76
- `-webkit-tap-highlight-color` set on purpose → UX-76
- `overscroll-behavior: contain` in modals, drawers and sheets → UX-74
- Page rubber-band only with a fine pointer: `overscroll-behavior: none` on `<html>` inside `@media (pointer: fine)`; coarse pointers keep the page default; check hybrid touch devices → UX-74
- While dragging: no text selection, `inert` on the dragged elements → UX-76
- Drag, swipe, pinch and path gestures have a tap or click and a keyboard alternative → UX-67
- `autoFocus` only on desktop and only for the single main field → UX-76
- Zoom is never disabled: no `user-scalable=no`, no `maximum-scale=1` → UX-55

### Responsive layout

Every size in the frames register's «Размеры» is supported; only the main one and the narrow widths have frames,
so the rest is held by these rules, and the screen is checked in a window of each size before it is handed in.

- Breakpoints come from the register's sizes, not invented per screen; one set for the whole app → UX-74
- Content has a maximum width, or the grid adds columns, so nothing stretches into thin lines on an ultrawide
  (21:9) screen; text lines stay readable (50–75 characters) → UX-74, UX-4
- The first screen fits the lowest height in the list: the title, the filters and the main table or chart are
  visible without scrolling; heights in `dvh` or from the content, never a fixed pixel height for the page → UX-74
- Sizes of type and spacing are fluid between the smallest and the largest size (`clamp()`), not a jump per
  breakpoint → UX-74
- A dashboard widget (a chart, a card, a table) adapts to its own container (`@container`), not to the window, so
  it works in any column it lands in → UX-74
- A table that does not fit scrolls inside itself with its header and first column fixed; on a narrow width it
  becomes cards when the frame shows so → UX-40, UX-74

### Layout

- Full-bleed layouts respect `env(safe-area-inset-*)` → UX-74
- No unwanted scrollbars: fix the overflow; the page never scrolls sideways (a table scrolls inside itself) → UX-74
- Layout with flex and grid, not JS measurement → UX-74

### Theming

- `color-scheme: dark` on `<html>` in a dark theme → UX-62
- `<meta name="theme-color">` matches the page background → UX-62
- Native `<select>` has an explicit `background-color` and `color` → UX-62
- In forced colours (`@media (forced-colors: active)`, Windows high contrast) a border, a separator or a state
  (selected, error, current page) is still seen: it is a real border, outline or text, not only a `box-shadow`, a
  background image or a colour; `forced-color-adjust: none` only where colour is the information (a colour swatch,
  a chart legend) → UX-7, UX-63

### Locale

- Dates and times through `Intl.DateTimeFormat`, not hand-made formats → UX-77
- A date or time is shown as its kind (`srs-writer` → `references/dates-and-times.md`): a moment in the zone the SRS named
  (the user's, the organisation's), a time at a place in that place's zone, both with an explicit `timeZone` and with the
  zone named when it can differ from the user's; a calendar date as is, never through `new Date('2026-11-12')` (midnight
  UTC, the day before west of Greenwich) or a string built as `` `${date}T00:00:00Z` `` → UX-77
- A time zone is an IANA name (`Europe/Moscow`), never an offset («UTC+3»), which changes with daylight saving and
  law → UX-77
- Numbers and money through `Intl.NumberFormat` → UX-77
- The interface language from `Accept-Language` / `navigator.languages`, never from the IP → только по требованиям (a multilingual product)
- Brand names, code tokens and identifiers carry `translate="no"` → UX-77

### Browser support

These belong to `frontend` → Browser support (the target from the architecture's browsers row); they have no `UX-n`.

- A platform feature outside the build target is used only behind a check (`@supports`, a property test) with a
  fallback that keeps the task doable → `frontend`
- A UI-kit component is used where the kit has one; a native element only where the kit has none; a hand-written
  focus trap or a dropdown placed by window measurement is a finding → `frontend`

### Next.js hydration

Only in a Next.js project; the details are in `frontend` →
`references/nextjs.md`.

- An input with `value` has `onChange`, or uses `defaultValue`
- Dates and times rendered on the server and the client do not mismatch
- `suppressHydrationWarning` only where it is truly needed

### Hover and states

- Buttons and links have a hover state → UX-63
- Hover, pressed and focus raise contrast over the rest state; non-interactive cards do not react to hover → UX-63

### Copy

- Active voice: «Установите CLI», not «CLI будет установлен» → UX-79
- A capital letter only on the first word of a heading or button → UX-12, UX-78
- Counts in digits: «8 развёртываний» → UX-78
- Specific button labels: «Сохранить ключ», not «Продолжить» → UX-12
- An error message says how to fix it, not only what went wrong → UX-21
- The user is «вы», in lower case; sections are named without pronouns («Проекты», not «Мои проекты»), «мои» only where others' items are shown too → UX-79

### Anti-patterns — the script

`scripts/flag_antipatterns.py` searches for the breaches of the rules above
that show in the text: zoom disabled, paste blocked, `type="number"`,
`transition: all`, `outline` removed, `<div>` or
`<span>` with `onClick`, navigation by `onClick`, `<img>` without size, a
GIF, `autoFocus`, a date built by hand, a calendar date read as midnight
UTC, a time zone written as an offset, a password field without
`autocomplete`. What it cannot see — a long list
without virtualization, an icon button's name, a field's label, a
gesture-only action — is found by reading, under the rules above.

## Report format

Group by file, one line per finding, `file:line — UX-n — суть`, in Russian,
no preamble. A file with nothing to report gets `✓ замечаний нет`.

```text
## src/features/bookings/BookingForm.tsx

src/features/bookings/BookingForm.tsx:42 — UX-8 — у кнопки-иконки «Удалить» нет aria-label
src/features/bookings/BookingForm.tsx:67 — UX-61 — transition: all → перечислить свойства
src/features/bookings/BookingForm.tsx:88 — UX-78 — "..." → «…»

## src/components/RoomCard.tsx

✓ замечаний нет
```

Inside `code-review-unit` the same lines become that skill's findings, with
its own severity and verdict.
