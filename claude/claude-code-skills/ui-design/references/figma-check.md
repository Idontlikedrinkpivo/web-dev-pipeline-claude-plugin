# The Figma check — how it is run

Read in `ui-design` before a run reads how the file is built (`frontend-design` →
`references/figma-system.md`): after drawing, on a restyle, and in System (`references/system-mode.md`).

## The run's folder

Made once, before the run's first reading or screenshot:

```bash
d="$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/figma-<fileKey>"; mkdir -p "$d" && mktemp -d "$d/$(date +%Y-%m-%d-%H%M)-XXXXXX"
```

The printed path is the run's folder until it closes: every reading and screenshot goes into it. Put it in a
line under the table of `progress-design.md`, so a resumed run takes the same folder instead of making another.
Why: `pipeline-work/<version>/` is one for all worktrees of the project, and with one name for every reading a second
product, a second session or a repeat wiped the earlier result.

## Reading and judging

1. `python3 "${CLAUDE_SKILL_DIR}/scripts/figma_audit.py" js --file-key <the file's fileKey>` prints a read-only
   script. Pages with other names than `✅ Экраны` and `🧩 Компоненты` go by id: `--screens <id,id>`
   `--components <id>`.
2. Pass it as `code` to `use_figma` and save what it returns (Write) to
   `<the run's folder>/<pages>-<до|после>.json`:
   - `<pages>` — the ids of the screen pages the answer names in `checked.screens`, `:` written as `-`, joined
     by `_` (`12-34_56-78`); `без-экранов` when it names none;
   - `до` — read before the run changes the file (System), `после` — after a builder's round;
   - a name is written once: the next reading that would take it gets `-2`, `-3` (`после-2.json`), so «до»
     stays what it was.
3. `python3 "${CLAUDE_SKILL_DIR}/scripts/figma_audit.py" check <that file> --register <the frames register>`,
   with `--library` when DESIGN SYSTEM is a linked library.

## Exit codes and where the lines go

| Exit | Means | Then |
|---|---|---|
| 0 | no errors | the «Замечания» are named in Closing |
| 1 | errors in the file | the «Ошибки» lines go back as below |
| 2 | «результат не прочитан»: the reading failed or was of another file | read again; nothing goes to the builder — there is no fault to fix yet |

- Every «Ошибки» line goes back to the builder of the run in its mode, with the printed lines as `AUDIT`, round
  after round while each round fixes one (`pipeline` → `references/convergence.md`). A line no round can fix is a
  row in `open-questions.md`.
- An error only in what this run did not draw is not sent back: offer System once
  (`references/system-mode.md`). A weak colour pair the run did not create is asked there too — The contrast
  question.
- Then the header line **Система в Figma** (`references/frames-register.md`), with `Tokens <nodeId>` from the
  report's «Tokens:» line.

System adds its own steps to this: `references/system-mode.md` → Steps.
