# The order after the SRS: screens first, or everything at once

Read at the fork after the SRS (`pipeline` → Two branches) and whenever the
user changes the order mid-iteration. After the SRS there are two kinds of
work: the **design branch** (mockups in Figma, later the screen specs and
the tests — «экраны» to the user) and the **backend branch** (the database,
the API, the architecture, the repository skeleton, the stands, CI —
«проектирование» to the user). Technically neither needs the other — the mockups read only the
SRS, and so does the schema.

The order matters for another reason. A person who sees the screens live
often wants something changed, and that change reaches the SRS, the schema
and the API. In ai-initiatives 2.3.0 the customer's edits to the mockups
changed two SRS decisions when the schema and the API were already closed,
and every one of those documents was reopened. So the order is the user's
choice, asked once, with that price said in the options.

## When the question is asked

Only when the iteration draws new screens or changes existing ones. No
question, one plain line instead (`transition-texts.md` → When the text
needs one more line), and the backend branch starts from its first
applicable stage:

- **The product has no interface** (an API, a worker, a library) — no
  screens stage at all.
- **Screens exist, no mockups are drawn** — the answer «без макетов» to who
  runs the design (`design-owner.md`); the screen specs are later written
  from the running frontend.
- **Screens exist and this iteration does not touch them** — the SRS
  change names no use case that appears on a screen.

## The question

The text is `transition-texts.md` → «Что делаем сначала: экраны или всё
одновременно?», as it stands. What each answer starts:

- **A. Сначала экраны.** `ui-design` runs; the backend branch does not start. When
  the frames are done the user looks at them and names changes, the
  screens are checked against the SRS (both in `ui-design` → Gate and next
  stage), and only then the backend branch's first stage is offered:
  `db-schema-design` when something must survive a restart, else
  `openapi-spec-generator` when there is HTTP, else
  `clean-architecture-design`.
- **B. Всё одновременно.** Both run in this session (below). The look at
  the screens and their check against the SRS still happen when the frames
  are done; a change the user names then goes into the SRS and into every
  backend document already written (`decision-changes.md`).
- **C. Часть работы делает другой человек.** The user writes which part
  runs here; the other runs on another machine from the same git branch
  (`team.md`). When the screens are the other person's, their session asks
  the look and runs the check, and the backend branch here does not wait
  for them.
- **D. Остановиться.**

Record the answer for the iteration in `documentation/.dev-pipeline.json`
as `"order": "<version> · сначала экраны"` (or `· одновременно`, `· часть:
экраны`, `· часть: проектирование`), Edit, the file's other keys kept,
committed with the stage's next document commit: each stage may run in a
session of its own, and `scripts/where_am_i.py` reads the line to hold the
backend branch back until the screens are checked. An iteration with no such line
was opened before this rule or has no screens to draw: nothing is held
back and nothing is asked of it afterwards.

The answer sets the order for the iteration. Each stage still runs its
gates and goes on as the user chose to be asked (`SKILL.md` → Asking before a transition; this question is asked either way);
the user may change the order at any message, and the line in the file changes with it.

## Both branches in one session

- **Start both.** Dispatch `ui-design` and the backend branch's first stage; the
  long work (writers, Figma builders) runs in the background, so neither
  waits on the other.
- **Every question names its branch** — the chat line starts with
  `[Проектирование]` or `[Экраны]`, and its letters carry the branch too
  («П-A», «Э-A») so a bare letter cannot answer the wrong one — and
  questions still come one at a time: a question of the other branch waits
  until this one is answered, while that branch's background work goes on.
- **Separate files, separate commits.** Each branch writes only its own
  folders, so its stage commits never touch the other's; commit each stage
  when it closes, not both together.
- **Progress** — each stage keeps its own progress file and link
  (`progress-files.md`); the report after each step names the branch.
- **`screen-spec` waits for the API and for the checked screens**: when the
  mockups close first, the design branch pauses with that said — the
  backend's running stage is named, not offered (`SKILL.md` → What to offer
  at a close) — and resumes when `openapi-spec-generator` closes; then the
  architecture and the screen specs are both ready and run in parallel.
- **The meeting point** is unchanged: the check of the whole set starts
  when both branches are done.

## Only one branch here

The other branch is not run in this session. When it is someone else's, it
runs on another machine from the same git branch, and the meeting point
waits until its documents are on the branch (`team.md`). When it is later,
the meeting point offers it as the next stage.
