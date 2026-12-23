# Bringing a file to the design system (MODE system)

Read in `ui-design` when a Figma file drawn before the two-layer design system (`frontend-design` →
`references/figma-system.md`) is to be brought to it: one collection of hex roles, no text or effect styles,
controls without their focus or disabled variants, hex fills on screens. The look does not change; the file
changes inside, so a developer reads roles, styles and component properties instead of hex values and
detached copies. Since 1.2.308 a new file is drawn this way from the start; this mode is for the files drawn
earlier.

## When

- The user asks: «приведи макеты к системе», «наведи порядок в Figma», «сделай системность компонентов», «токены
  через переменные», «проработай состояния компонентов», «гигиена файла».
- `upgrade-docs` offers the change `figma-system` (an older project's register has no **Система в Figma** line)
  and the user takes it.
- The Figma check of a drawing run (`SKILL.md` → Verification) fails on what the run did not draw — the file's
  older screens or components: say so in one line and offer this mode once, as a question; a no is recorded
  (below) and not offered again.

Not here:

- A linked library: its variables, styles and components belong to its designer. Say so and stop; only the
  frames' hygiene (`figma-system.md` §6) can be fixed, with `figma-sonnet` in `MODE edit` and `AUDIT`.
- A designer's own file (**Кадры рисует:** дизайнер) without the user's explicit request: the file is theirs. On
  a request, say once that their variables, styles and components change and the look does not, and that the old
  ones are kept in `🗄 Архив`.
- A new look: that is Restyle (`references/restyle-redraw.md`), which now also builds the two layers.

## Steps

1. Read the file: `get_metadata` on every page, `get_variable_defs` on a screen frame. Run the check as
   `references/figma-check.md` says — this reading is «до» — and show the user the count of errors and notes and
   the three largest lines, in plain Russian.

   Then, before anything is dispatched, the pictures «до»: `get_screenshot` of every screen, state, nested-step
   and app-wide frame the register cites, all at the default `maxDimension`. Download each by the link the call
   returns, right away — the link is short-lived — to `<the run's folder>/до/<nodeId with a hyphen>.png`. A call
   that breaks off gets one retry with a smaller `maxDimension`; that file is saved as
   `<nodeId>@<maxDimension>.png`, and its «после» is asked at the same size. These and the «после» reads count
   against the Figma limit (`SKILL.md` → Figma MCP). Why: the look is what this mode promises to keep, and once
   the builder has changed the file there is nothing left to compare with — so a resumed run takes its folder
   again (`figma-check.md` → The run's folder) and no new «до» pictures; with the folder gone, say that the look
   before cannot be compared.
2. Progress file as for any Figma dispatch (`SKILL.md` → Progress file): one row per screen of the register, plus
   rows `Переменные`, `Стили`, `Компоненты`, `Tokens`.
3. Dispatch `figma-sonnet` with `MODE system` per `executor-catalog` → Dispatch contract: `SCREENS` — every screen
   of the register with the mark `без изменений` and its frames (they keep every nodeId), `COMPONENTS` — the register's
   **Компоненты:** (no line yet: write it from the frames, as `SKILL.md` → Screen set says), `APP-WIDE STATES` — the
   app-wide frames, `EXISTING FRAMES` — every product frame, `VISUAL DIRECTION` — the register's line or `file`,
   `AUDIT` — the «Ошибки» and «Замечания» lines `check` printed. A file with more than ~40 screens
   goes in rounds of sections, one round per dispatch, variables and styles in the first.
4. Verify:
   - every register `nodeId` still resolves under its name (`get_metadata`);
   - the pictures «после»: the same nodeIds at the same sizes, into `<the run's folder>/после/`. A pair that
     `cmp -s` finds identical is skipped; look at both files of every other pair. A visible difference the
     builder's report does not name goes back with that screen only, and its next picture goes into `после-2/`
     (then `после-3/`);
   - the check again, saved as «после»: no «Ошибки» line is left but the contrast ones. A line no round can fix (convergence:
     `pipeline` → `references/convergence.md`) is a row in `documentation/ui/open-questions.md`;
   - contrast: this mode keeps the look, so a failing pair is the user's to settle — The contrast question, below, by
     the lines this check printed, not by the builder's own count.
5. Record the register header line **Система в Figma** (`references/frames-register.md`) and commit the register.
   «Ошибок нет» only when the last check exits 0, that is, when every failing pair is fixed or has its row in
   «Решения по контрасту»; until then the line says how many are left. The run's folder lies outside git and may
   be removed from then on; the iteration's cleanup takes it anyway (`pipeline` → `references/closing-cleanup.md`).

## The contrast question

One question per role that has to change (the check names it after «ближайший подходящий шаг»), with all its failing
pairs; a role and its `-hover` and `-active` are one question, because they move together and cannot be answered
apart. Several questions go in one message, numbered. Find where the pair is seen in the frames. Say the look first, the
role name last — the user picks a colour, not a variable:

```
Проверка макетов нашла сочетания цветов, которые плохо читаются: <N>. Макеты я не менял — решать вам.

**<1>. <Что это на экране>** — например, «Серые подписи на сером фоне», тема <светлая | тёмная>

- Где встречается:
  - S-2 «Расписание переговорных» — время под названием брони
  - S-3 «Мои брони» — подсказка под полем
- Сейчас: <серый #737373> на <светло-сером #F5F5F5>, контраст 4,34:1
- Нужно: не меньше 4,5:1 для текста <или: не меньше 3:1 для границ полей и рамки фокуса>
- Предлагаю: <более тёмный серый #525252> — станет 7,16:1. Поменяется на всех экранах сразу
- Вместе с ним сдвинутся: <цвета той же кнопки в покое, при наведении или при нажатии — чтобы состояния отличались>
- Название для разработчика: `muted-foreground`

Что сделать?

- **A — заменить на предложенный** (рекомендую): текст станет читаться, остальной вид не изменится
- **B — оставить как есть**: напишите причину. Запишу её в реестр кадров, и проверка не будет спрашивать об этом
  сочетании снова, пока не изменится один из цветов
- **C — другой цвет**: напишите какой, я посчитаю контраст и покажу, подходит ли он
```

The line «Вместе с ним сдвинутся» is there only when the check printed «вместе с ним». When it printed «разница
с … потеряется», say instead which two looks become the same (for example, a button at rest and under the pointer).

With «подходящего шага нет» replace the proposal: «Подходящего оттенка в этой палитре нет: нужен другой цвет, это
решение о стиле», and drop option A.

- **A** — one more round of `figma-sonnet`, `MODE system`, with `AUDIT` holding only the agreed lines, each ending in
  «— заменить», then the check again. Settled roles go together in one round.
- **B** — paste the row `check` printed for each of the pairs into «Решения по контрасту» of the register, the user's
  reason in place of `<причина>`. Pasted, not typed: the row counts only while the file, the mode, the roles, both
  colours and the threshold are the same, and without a reason it does not count at all.
- **C** — a step of the same ramp is A with that step; a colour outside the ramps is a restyle
  (`references/restyle-redraw.md`).

## Next stage

The screen specs stay valid: no element, text or nodeId changed. When the frontend is already built, the next
stage is `plan` with its theme unit (`plan` → `references/writer.md`, row Theme): the theme file takes the new
roles (`primary-hover`, statuses, `border-strong`) and the type scale from the text styles, and a screen that
hardcodes such a value moves it into the theme. With no frontend yet, the pipeline goes on as before.
