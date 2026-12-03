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

1. Read the file: `get_metadata` on every page, `get_variable_defs` on a screen frame. Run the check:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/figma_audit.py" js` prints a read-only script — pass it as `code` to
   `use_figma`, save what it returns (Write) to
   `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/figma-audit.json`, then
   `figma_audit.py check <that file>`. Show the
   user the count of errors and notes and the three largest lines, in plain Russian.
2. Progress file as for any Figma dispatch (`SKILL.md` → Progress file): one row per screen of the register, plus
   rows `Переменные`, `Стили`, `Компоненты`, `Tokens`.
3. Dispatch `figma-sonnet` with `MODE system` per `executor-catalog` → Dispatch contract: `SCREENS` — every screen
   of the register with the mark `без изменений` and its frames (they keep every nodeId), `APP-WIDE STATES` — the
   app-wide frames, `EXISTING FRAMES` — every product frame, `VISUAL DIRECTION` — the register's line or `file`,
   `AUDIT` — the lines `check` printed. A file with more than ~40 screens goes in rounds of sections, one round per
   dispatch, variables and styles in the first.
4. Verify:
   - every register `nodeId` still resolves under its name (`get_metadata`);
   - one `get_screenshot` per screen, compared with the look before — a visible change goes back with that screen
     only;
   - the check again (step 1): no «Ошибки» line is left. A line no round can fix (convergence: `pipeline` →
     `references/convergence.md`) is a row in `documentation/ui/open-questions.md`;
   - the report's `CONTRAST`: each failing pair is one question to the user after the run — fix it (a darker step
     of the same ramp, a small restyle of that role) or leave it with the reason on the Tokens page.
5. Record the register header line **Система в Figma** (`references/frames-register.md`) and commit the register.

## Next stage

The screen specs stay valid: no element, text or nodeId changed. When the frontend is already built, the next
stage is `plan` with its theme unit (`plan` → `references/writer.md`, row Theme): the theme file takes the new
roles (`primary-hover`, statuses, `border-strong`) and the type scale from the text styles, and a screen that
hardcodes such a value moves it into the theme. With no frontend yet, the pipeline goes on as before.
