# Design system in Figma

The home of how a file the pipeline draws is built inside: variables, styles, components, the Tokens page and the
file's hygiene. `figma-opus` and `figma-sonnet` follow it in modes draw, edit, restyle and system, and in
direction for the style tiles; `ui-design` checks it after every drawing run with `ui-design/scripts/figma_audit.py`;
`frontend` and `plan`'s theme unit read the result. The model is a designer's own rework of a pipeline file: two variable
collections, Tailwind-named styles, component sets whose properties are the code's props, every state drawn,
every value bound. A linked library replaces sections 1–4: its variables, styles and components are used as they
are (`figma-packet.md` → «A linked library wins»), and only section 6 applies to the frames. Without one, the
system is built before the first screen and every screen is bound to it: a screen is not restyled on its own.

Contents: [1. Variables](#1-variables-two-collections) · [2. Contrast](#2-contrast-is-settled-in-the-tokens) ·
[3. Styles](#3-styles) · [4. Components](#4-components) · [5. The Tokens page](#5-the-tokens-page) ·
[6. Hygiene](#6-file-hygiene) · [7. The check](#7-the-check)

## 1. Variables: two collections

**`Primitives`** — the raw values, one mode `Value`. A frame never takes one directly.

- Colour ramps, one per hue, steps `50 100 200 … 900 950`: `neutral` (with `neutral/0` white and `neutral/950`
  near-black), the direction's accent hue (`violet`, `teal`, …), `red`, `green`, `amber`, `blue`, plus any brand
  hue. The direction's hex values sit on steps exactly (its primary is, say, `violet/600`); the other steps are
  built around them. When `VISUAL DIRECTION` is `declined`, the palette is a neutral ramp plus one accent ramp
  (the status hues stay).
- `alpha/black-8`, `-12`, `-16`, `-48` — for shadows and the scrim.
- `space/0 2 4 8 12 16 20 24 32 40 48 64` on Tailwind's 4 px scale (FLOAT, scopes `GAP`, `WIDTH_HEIGHT`) and
  `radius/none xs sm md lg xl full` (FLOAT, scope `CORNER_RADIUS`; the direction's radius scale, `full` = 999).
- Colour primitives get **empty scopes**, so no picker offers them: a designer and a builder can only reach a role.

**`Semantic`** — the roles, mode `Light`, and `Dark` when the direction has a dark theme. Every value is an
**alias to a primitive**, never a hex. Names are shadcn/ui's theme names, so the theme file maps one to one:

- base: `background`, `foreground`, `card`, `card-foreground`, `popover`, `popover-foreground`, `muted`,
  `muted-foreground`, `primary`, `primary-foreground`, `secondary`, `secondary-foreground`, `accent`,
  `accent-foreground`, `destructive`, `destructive-foreground`, `border`, `input`, `ring`, `chart-1` … `chart-5`;
- interaction states: `primary-hover`, `primary-active`, `secondary-hover`, `secondary-active`, `accent-hover`,
  `destructive-hover`, `destructive-active` — a step darker each, so hover and pressed variants are bound, not
  tinted by hand;
- statuses: `destructive-muted`, `success`, `success-muted`, `warning`, `warning-muted`, `info`, `info-muted` —
  the status colour for text and icons, its `-muted` for the background of a banner or a badge;
- depth: `border-strong`, `overlay` (the scrim), `shadow-sm`, `shadow-md`, `shadow-lg` (shadow colours);
- the product's own surface, when one needs colours no role covers (a diagram canvas, a calendar grid), as a group
  `<area>/<role>` (`editor/selection`, `editor/canvas-grid`) — still aliases.

Scopes by job, so a picker offers only what fits: surfaces and lines (`background`, `card`, `primary`, `border`,
statuses, …) — `ALL_FILLS`, `STROKE_COLOR`, `EFFECT_COLOR`; text and icon colours (every `*-foreground`) —
`SHAPE_FILL`, `TEXT_FILL`, `STROKE_COLOR`. Set each variable's Web code syntax to `var(--<name>)` (`/` becomes `-`),
so Dev Mode shows the name the code uses.

## 2. Contrast is settled in the tokens

Before any frame, compute every pair the components will use (WCAG 2.2, `ux-patterns` UX-7):

| Pair | At least |
|---|---|
| each `X-foreground` on `X`; `foreground` and `muted-foreground` on `background`, `card`, `muted` | 4.5:1 |
| `success`, `warning`, `info`, `destructive` on `card` and on their own `-muted` | 4.5:1 |
| `input` and `border-strong` (control boundaries) and `ring` on `background`, `card`, `muted` | 3:1 |

`X` is also its own `X-hover` and `X-active`: the text stays while the surface under it changes. Every pair holds in
each mode of `Semantic`. Icons need 3:1 and take a `*-foreground` or a status role, so the first two rows cover them.
Text with alpha is laid over the surface first; on a see-through surface (`overlay`) the number depends on what lies
beneath, so compute it on the real frame.

A failing pair takes another step of the same ramp — never a new hex: the nearest one that passes in every pair the
role takes part in, darker in a light theme, often lighter in a dark one. The text or the line moves; under its own
`X-foreground` a filled surface moves instead (white text cannot get lighter). `X`, `X-hover` and `X-active` keep three
different steps in the order they had, so a moved one takes the others along when they would meet; when that would move
a readable one and another step of the text alone is enough, the text moves. `figma_audit.py check` names the step and, after
«вместе с ним», the roles that move along. Each such step away from the direction is written on the Tokens page with its
numbers («muted-foreground — #5E5E5E: у #727272 на фоне #F5F7FB 4,4:1»). A pair the owner keeps as it is stays only as
a row of «Решения по контрасту» in the frames register (`ui-design` → `references/system-mode.md` → The contrast
question).
`border` (dividers, card edges) is decoration and needs no 3:1; a field's edge is `input`.

## 3. Styles

- **Text styles** on Tailwind's scale, named `text-<size>/<Weight>`: `text-xs` 12/16, `text-sm` 14/20,
  `text-base` 16/24, `text-lg` 18/28, `text-xl` 20/28, `text-2xl` 24/32, `text-3xl` 30/36 — line height in px,
  default letter spacing, the direction's families (Cyrillic, UX-59); weights `Regular`, `Medium`, `SemiBold` — at most
  three. Create only the pairs the frames use. Each style's description: «Inter Medium 14/20 — Tailwind text-sm».
  Every text layer uses a style; its colour is a variable.
- **Effect styles**: `shadow/sm`, `shadow/md`, `shadow/lg` — the direction's one shadow scale (UX-58), each
  shadow's colour bound to `shadow-sm|md|lg`; `focus/ring` — two shadows with no blur and no offset:
  2 px of `card` (spread 2), then 2 px of `ring` outside it (spread 4, under the first), so the ring keeps 3:1 on any
  background. Every effect on a layer is one of these styles.
- **No colour styles**: colours are variables. A file's older paint and text styles stay where they are, unused by
  new work (`🗄 Архив` keeps their swatches after a restyle or a system run).

## 4. Components

The page `🧩 Компоненты` holds one **Section** per group, in this order: `Icons`, `Actions`, `Inputs`,
`Feedback`, `Navigation`, `Data display`, `Overlays`, then the product's own groups (one per area: `Editor`,
`Admin`, `Lists`) and `Dialog content`. Variants of a set are laid out as a grid: states across, variant and size
down.

- **Icons** are components `Icon/<name>` — the Lucide name (`Icon/chevron-down`, `Icon/circle-alert`), because
  shadcn/ui code imports from `lucide-react` by that name; 24×24 grid, stroke 2, colour bound to a `*-foreground`
  role; one set for the product (UX-57). Every icon slot elsewhere is an instance of one of them.
- **Properties are the code's props.** A component set's VARIANT properties, lower-case:
  - `variant` — the look (Button: `default | secondary | outline | ghost | destructive | destructive-outline |
    link`); `size` — `sm | md | lg | icon` (heights 32 / 40 / 44; `lg` is the 44 px target of B2C and the
    narrow width, UX-9; `icon` square). Button is drawn in all seven variants × six states at `md`, and in `sm`, `lg`
    and `icon` at least as `variant=default, state=default`: a size changes the height, not the look, so more is
    welcome and never asked for. `destructive-outline` is red text and outline at secondary weight, for a
    destructive action on a page or in a menu; the filled `destructive` confirms it (UX-37);
  - `state` — for clickable controls `default | hover | pressed | focus | disabled`, plus `loading` on a control
    that waits (UX-15); for fields `default | hover | focus | error | disabled | readonly`, for a `Select` or
    `Combobox` `open` in place of `readonly`; a selectable item adds `selected` or `checked` (`false | true`, and
    `indeterminate` for a checkbox), a navigation item `current`;
  - the domain's own axes when the thing really varies (`tone`, `kind`, `layout=desktop|phone`).

  Variant names read `variant=default, size=md, state=hover`.
- **Row height** — table, list and menu rows — follows the direction's density (UX-10).
- **Every part the screen changes is a property**, never a layer an instance must dig into or a detach: TEXT for
  each text (`label`, `value`, `hintText`, `errorText`), BOOLEAN for each optional part (`iconLeft`, `hint`, `error`,
  `required`, `closeButton`), INSTANCE_SWAP for each icon slot and each nested part that varies. A hidden layer
  inside a component is switched by a BOOLEAN or by a variant.
- **Composition**: bigger components nest smaller ones as instances. `Field` holds the label row, hint, `control`
  (INSTANCE_SWAP, an `Input`, `Select` or `Textarea`) and the error row with its icon (UX-17, UX-19, UX-21);
  `Dialog` holds a `content` slot (INSTANCE_SWAP, default `Dialog/Content placeholder`) and its footer; each nested
  step's body is its own component `Dialog content/<шаг>`. Screens are built from instances: a top bar instance, then
  frames of instances. One thing, one component (UX-2): a second look is a variant, not a copy.
- **States are drawn as the code renders them**: hover and pressed — the `-hover` / `-active` roles; focus — the
  `focus/ring` style on the control, never a colour change alone (UX-63); disabled — the same colours at 50 %
  opacity, with the reason beside it on the screen (UX-14); readonly — `muted` fill, `border` edge, full-contrast
  text and a lock icon, so it never reads as disabled; error — `destructive` edge plus the Field's error row;
  loading — the label stays, a spinner icon appears, the width holds.
- **Inside**: auto layout everywhere, padding and gap bound to `space/*`, corner radius to `radius/*`, fills and
  strokes to Semantic, text by styles, effects by styles; width hugs the content, a field's width is fixed or fills
  its parent; no fixed-width text in a button.
- **Every set and standalone component has a description**, which Dev Mode shows the developer: what it is for and
  when not to use it, what each `variant` and state means, its role and ARIA (`role="dialog"`, `aria-current="page"`,
  `aria-pressed`, `aria-sort`), and the `ux-patterns` ids it carries (UX-27: a toast only for success).

**Which components, without a library**: the core — `Button`, `Input`, `Field`, `Dialog`, `Icon/*` — and what the
screens have, no more: the packet's `COMPONENTS`, which is the register's line **Компоненты:**. A fixed longer list
draws what no screen uses and still misses what one needs. One the screens turn out to need is added and named in
the report's `SYSTEM`. They are drawn in the shadcn/ui style (the look the React + Vite and Next.js stacks build
with), so a frame maps to code one to one; a `Toast` is shadcn/ui's `Sonner`.

The names the check knows the states of:

- clickable: `Button`, `Menu item`;
- fields: `Input`, `Textarea`, `Select`, `Combobox`;
- selectable: `Checkbox`, `Radio`, `Switch`, `Tab`;
- navigation: `Nav item`.

Any other name (`Badge`, `Card`, `Toast`, `Skeleton`, the product's own) has to be there as a set or a single
component; its states are whatever it really has. `Table` is drawn as its parts (`Table header cell`, `Table row`).

## 5. The Tokens page

`🎨 Tokens` is documentation a developer reads, built from the variables (fills bound, not painted):

1. A header: the two collections and the rule «компоненты и экраны берут только Semantic»; where the palette came
   from (the direction, a brand book); every contrast step away from it, with numbers (section 2).
2. `Primitives`: a row per ramp, each swatch a frame named as its variable, labelled with the name and hex.
3. `Semantic`: a grid of roles, each labelled «имя → примитив · hex» (`primary-hover → violet/700 · #4230D4`).
4. The type scale: each text style on a line of this product's real Russian text, with «size/line height».
5. Spacing and radius: each step drawn to size with its name.
6. Effects: each shadow and the focus ring on a sample, with what it is for («shadow/md — меню, подсказки»).

Rebuild the page whenever the variables change.

## 6. File hygiene

- Every solid fill and stroke on screens and components is bound to a **Semantic** variable — not a primitive, not
  a hex. Images and a gradient that carries meaning are the exceptions.
- Every text layer has a text style; every effect is an effect style.
- Every frame is auto layout. A frame of shapes only (an icon, a glyph, a chart bar), an empty divider and a free
  canvas (a diagram editor's drawing area — its frame named `холст: <что>`) are the exceptions; the canvas says so
  in the annotation. Texts on a canvas still take a text style.
- No layer keeps a Figma default name (`Frame 12`, `Rectangle 3`, `Group 5`, `Text`) outside an icon or glyph;
  interactive and data layers are named by action (`figma-packet.md` → RULES).
- Screens hold instances, not detached copies; no hidden layer is left on a screen outside an instance.
- In a new file every top-level node of every page is a Section — on the cover, the directions, Tokens and the archive
  as on `✅ Экраны` and `🧩 Компоненты`. A file that came with its own pages keeps its own order.

## 7. The check

`ui-design/scripts/figma_audit.py js` prints a read-only Plugin API script; the session runs it with `use_figma`,
saves the JSON it returns, and `figma_audit.py check <file> --register <frames register>` prints the one report: the
file and its pages, the errors, the notes, a register row for each unsettled colour pair. Exit code 2 is a failed
reading or another file, not a fault of the frames: read again. **Errors** (the run is not done):

- no `Primitives`/`Semantic` pair, a Semantic colour that is a hex, a missing role of section 1, no `space/*` or
  `radius/*` variables;
- a pair of section 2 below its number, unless the register holds the owner's decision for exactly this file, mode,
  roles, colours and threshold; a role whose colour cannot be reached through its aliases;
- no `text-*` text styles, no `focus/ring` effect style or one not built as section 3 says, no `🎨 Tokens` page;
- a core component missing, `Button` without its grid of section 4, `Field` without `control` or `Dialog` without
  `content` as INSTANCE_SWAP; a component of the register's **Компоненты:** missing or without the states of its kind
  (section 4; a register without the line: the core only);
- no screen read: no screens page, or no frame on it. Frames outside a Section are read like the others;
- on screens: a fill or stroke that is a hex or a primitive, a text with no style (a text styled in part
  too), a default layer name, a frame without auto layout that is not shapes only.

**Notes** (named in the report, fixed when the run has the time): a component set without a description; a set
with `hover` but no `focus`; per component set, hex fills, unstyled texts, unbound padding or radius, frames
without auto layout; visible colour primitives; shadow styles missing; hidden layers on screens; top-level nodes
outside a Section, also on the cover, the directions, Tokens and the archive; a pair kept by the owner, with the
reason; a pair on a see-through surface. On the designer's own file the styles and components pass; the check
still finds texts without a style on two screens and three roles below the contrast they need — real misses, not
noise.

Texts on a free canvas (a frame named `холст…` or `canvas…`) count as a note; the canvas and an empty frame (a
divider) need no auto layout.
