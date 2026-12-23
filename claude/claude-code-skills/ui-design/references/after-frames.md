# After the frames: the user's look, then the screens check

Read in `ui-design` when the frames of a run are done — mode draw, the
index of a designer's file, a redraw on a new page — before the question
about the next stage. «Макеты поменялись» runs Step 2 from inside its mode
(`references/frames-changed.md` → Step 4) and not again at its close. Not
after a restyle or System: they change the look, not what the screens do.

**Why here.** A person who sees the screens live often wants something
changed, and such a change is rarely only a picture: a new field, a split
list, another step reach the SRS and, through it, the database and the
API. Asked now, it costs an edit of the SRS and a redraw. Asked after the
schema and the API are written, it reopens them — in one iteration
the customer's edits to the mockups changed the SRS, the schema and the
API after those stages had closed. So the look is a question, not the
closing line it used to be, and it comes before anything is built on the
frames.

Both steps are gates of this stage (`pipeline` → the chain table, row 9)
and run in this stage's session, in any order of the branches. Their texts
are in `pipeline` → `references/transition-texts.md` → Screens, used as
they stand.

## Step 1 — the look

Ask «Посмотрите экраны: <ссылка на Figma>. Всё устраивает?» with the link
to the page that holds the frames. In «макеты поменялись» there is no
look: the user has just edited the frames themself.

- **A — всё устраивает** → Step 2.
- **B — есть правки** → the user writes them in their own words. Sort each
  one:
  - **only how a screen looks or reads** (an order of blocks, a label, a
    spacing) — redraw that screen (mode draw, mark `правка`), nothing else
    changes;
  - **what the product does** (a field, a rule, a step, a role, a screen
    added or dropped) — a changed decision: it goes into the SRS first
    (`pipeline` → `references/decision-changes.md`; under a parent session
    through the parent), then the screens it touches are redrawn from the
    changed SRS. When the backend branch already wrote a document that
    states the old decision (the order «всё одновременно»), the same
    changed decision reaches it — say in one line which documents were
    reopened.

  Then ask the look again, once, with what changed in one line above the
  question. A second round of changes is the user's right; do not offer a
  third round yourself — after two, a new change is taken and Step 2
  follows without another look question, so the stage does not circle.
- **C — остановиться** → the sitting ends; the frames are committed as they
  are, the gates are `не запускался`, and «где я» offers them again.

## Step 2 — the screens check

Ask «Сверить экраны со спецификацией?» — in an iteration with questions only
at forks and stops there is nothing to choose here, so one line instead
(`pipeline` → Asking before a transition). Then read `docs-consistency` →
Early mode and follow it: one read-only checker compares the business
requirements, the SRS and the frames register, and this session writes its
findings to `documentation/plans/<version>/screens-check.md`.

- **PASS** → the stage closes; ask the next stage (`pipeline` → What to
  offer at a close).
- **Discrepancies** → the question «Экраны и спецификация расходятся в <N>
  местах. Исправить?», each discrepancy a plain line; then by the answer:
  - «Да, исправь всё и проверь ещё раз» — a finding owned by the SRS goes to
    it as a changed decision, one owned by the frames is redrawn here; then
    the check runs again over the same documents and pins them anew. One fix
    round and one re-check; findings still open after it are shown to the
    user one by one — never a third run on its own (`pipeline` →
    `references/convergence.md`: a round that closes nothing stops the
    cycle).
  - «Давай разберём по одному» — each discrepancy as its own question
    «Замечание <n> из <N>: <расхождение>. Исправить?» with «Да», «Нет, оставь
    как есть», «Остановиться». The chosen ones are then fixed together, within
    the same one round and one re-check; the others count as left. «Нет» to
    every one is «Нет, оставь как есть»; «Остановиться» on the way drops the
    answers given so far — nothing is fixed.
  - «Нет, оставь как есть» → the stage closes with the open findings listed in
    the closing report and in `screens-check.md`, whose first line becomes
    `Verdict: PASS — расхождения оставлены по решению пользователя` (the
    backend branch is not held back by a decision the user made); the
    whole-set check before the plan will meet them again. The same first line
    when a re-check finds only what the user chose to leave.
  - «Остановиться» → nothing more is fixed and the stage does not close. The
    report is already committed (Early mode), and `where_am_i.py` lists
    «сверка экранов со спецификацией: RETURN_TO_STAGE» among the open points,
    so «где я» goes on from there.

In «макеты поменялись» «the stage closes» means the mode goes on to its
Step 5 (`references/frames-changed.md`) — also when the check is taken up in a
later sitting: the subject of that mode's register commit names the screens.

## What makes the check stale

`screens-check.md` pins the SRS files, the business requirements and the
frames register by hash (`docs-consistency/scripts/checked.py --early`),
and `pipeline/scripts/where_am_i.py` says «сверка экранов устарела» when
one moved. Frames edited in Figma by hand do not change a file: the user
says «макеты поменялись», that mode rewrites the register and runs Step 2
itself (`references/frames-changed.md`).
