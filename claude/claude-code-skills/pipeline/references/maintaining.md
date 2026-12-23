# Changing the pipeline

Read only when the stage order, a gate, or a stage itself is being changed
— not during a run.

## One place for the order

Stages name their **successor** in `pipeline`'s chain table and nowhere
else, so no stage skill changes when the order does. The scripts keep the order too: a move, a new stage or a retired one is
the table **plus** every row of «Where the order is kept» below. Gates also:
`grill-me` and `doc-review` are still invoked from the writer skills that
own the artifact, so inserting or retiring a gate is the table **plus**
those calls. Do not claim a single-file gate edit.

This is the discipline `executor-catalog` applies to models: a finished
stage resolves to the next stage and its gates in one table. A stage that
hardcodes "now run X" is a second source of truth, and the two drift the
first time the order changes.

## Rules for an edit

- **Reorder or insert a stage** — the chain table, then «Where the order is kept», row by row. No stage skill
  changes, because none of them names its successor.
- **A new stage needs a row and a reason** — what it consumes, what it
  produces, and which gates close it. A stage nobody offers is unreachable;
  a stage with no gate has to say why none applies.
- **A new gate is a cost decision.** Say what it costs per run in the same
  sentence you add it, the way the `doc-review` note in "Asking before a
  transition" does.
- **A new question at a close** says whether there is something to choose: a text with only «Да» and «Остановиться» is not
  asked of a user who chose questions at forks and stops only, any other gets a row in `gates.md` → What is always asked.
- **Retiring a stage** — the same places: remove its row and re-point the neighbours' `Then
  offer` cells in the same edit, otherwise the chain has a hole that reads
  as a dead end.
- **Do not encode content rules in `pipeline`.** What a document must
  contain belongs to its stage; `pipeline` only says which stage runs when.
- **A state the pipeline reads** (a gate mark, a verdict line, a stamp
  commit's wording) is read by `scripts/where_am_i.py` too: change both. A file it reads outside `documentation/`,
  `.claude/`, the CI files with what CI repeats, and the compose files goes into its `READ_FROM`: without it the reading of another branch
  does not see the file.

## Where the order is kept

| Place | What it holds |
|---|---|
| `SKILL.md` — the chain table, Two branches | the order and the numbers a person sees |
| `scripts/where_am_i.py` | `ORDER` (the order, by stage id), `STAGE_NAMES`, `NEEDS` (inputs), `SESSION_STAGE`, `STAGE_FILES`, `REFUSED` and `OPEN_STAGE` (a stage by its word) |
| `scripts/subsessions.py` | `STAGES` (its order is the chain), `PROGRESS` |
| `scripts/after_work.py` | `CHECKS` — the ids of the two checks after the code |
| `scripts/close_iteration.py` | the steps of the close that ask for a stage: the UI run, the audit, the kit, the stands and CI |
| `scripts/progress_page.py`, `scripts/progress_link.py`, `hooks/session-start.sh` | the progress files by stage |
| `references/next-stage.md`, `team.md`, `gates.md`, `parent-session.md` (the titles' words) | stage numbers, inputs, what is asked |
| `scripts/older_files.py` | what an earlier plugin wrote about the order, and the step that rewrites it |
| `references/transition-texts.md` | the question that starts the stage, its row in the first table |

- **A stage's id never changes.** Ids are the numbers of the first order; the number a person sees is `place()`. A new stage
  takes a free id, a retired one's is not given away: `declined` lines and other computers' files hold it.
- **An iteration under way takes the new order at once.** The rules and the scripts know today's look only; what an earlier plugin
  wrote is a step of `scripts/older_files.py`, which `project_format.py migrate` runs with no question. So a change of the look
  of a service file — the order, `declined`, a resume note, a progress page, the list of sessions — comes with its step there in the
  same release, and never as «before version …» in a skill: `claude/tools/check_plugin.py` refuses that. A step finds what is
  done by the files, changes nothing on a second run and leaves a closed version alone. After a move check a new iteration, one begun
  before it — what is offered next, the titles' numbers, the close — and both on a fresh clone; try the step on copies of real projects.
  `claude/tools/scripts_selftest.py` holds these: `test_chain_order`, `test_older_files`, `test_order_tables` (the tables above agree),
  `test_chain_kept`.

## Asymmetries, on purpose

Each of these looks like an omission and is not. Do not "fix" one without
changing `pipeline`:

| Looks missing | Why it is not |
|---|---|
| No `doc-review` on business requirements | Stage 1's artifact is the least formal in the pipeline and every line of it is re-examined when `srs-writer` reads it. The grill is the stronger instrument there, and it runs. |
| No `grill-me` on mockups | The user judges mockups by looking at them in Figma; a grill interrogates written decisions, and the decisions the frames embody are written down by `screen-spec`, whose `doc-review` checks them. |
| No `grill-me` on architecture, DB, or API | Those decisions are technical, not product, and the user is not the one who settles them. `doc-review` already carries the right instruments: `adversarial-document-reviewer` challenges the premise and `security-lens-reviewer` the security decisions. |
| No `doc-review` on the Figma file | Frames are not a document; the user's look and the screens check are their gates (`gates.md`). `ui-design` checks the returned `nodeId`s and its completeness checklist; `screen-spec`'s sync check (frame ↔ action ↔ API) and `doc-review` cover the rest. |
| No whole-codebase quality audit | Security has one — stage 16, once per iteration, because a hole anywhere in the application is a hole in the release. Quality does not: `code-review-full`'s `Drift` and `Superseded code` lenses cover the debt a plan introduced, and a standing audit of code no plan touched is a different activity on its own cadence that no stage depends on. |
