# Service version and the iteration

Read when a stage opens an iteration (it is the first to commit or to write
into `documentation/plans/`), when `plan` re-checks the level, and when a
question about versions, the iteration branch or `plans/` comes up.

## The number

The service has one number, `MAJOR.MINOR.PATCH`: the manifest's `version`
(Go's `go.mod` has none: the root file `VERSION` stands for it wherever the manifest's version is named),
the name of `documentation/plans/<version>/` (the iteration's plan, reports,
summary), the git tag `v<version>` that closes the iteration — the
**baseline**, the documents and code of that release — and the prefix of
the image tag `deploy-topology` writes. A document's `version` is the
release it last changed in (`doc-versioning` → What a version is).

| Level | When | Who decides |
|---|---|---|
| MAJOR | a big new capability that really extends the service: a new functional area, a new kind of user, a new way of working with it | the owner. Propose it when the iteration adds a new capability group (a new area) to the SRS, or the owner called the change big; the owner confirms |
| MINOR | new functionality inside existing areas: scenarios, screens, operations, fields | computed: at least one change typed «добавляет» or «ломает» in a versioned document |
| PATCH | fixes only: behaviour brought to what the documents already say | computed: only «уточняет» changes and code fixes |

A «ломает» alone makes a MINOR, not a MAJOR. Before the first release
versions are `0.x.y` (a new project: the number is asked, `0.1.0` recommended); the owner says
when the first release, `1.0.0`, is.

### A rebuilt kit

A number names what the operators received. Once a version's kit was handed over (`release/<version>/ПЕРЕДАН`) or
the version tagged `v<version>`, it is never built again, not for the base packages' security updates either: the
build script refuses. A change of the program, its settings, nginx's config or anything else the operators run takes
a new number, at least a PATCH up, through a new iteration (a small one when that is all it changes). A document
alone is added to the same version, with its date in the kit's list and nothing rebuilt (`operations-doc`, step 6).
A version was once rebuilt with a new nginx under the same number, only the tag's date differing; the operators
took the new kit for the old one and debugged the earlier image (`deploy-topology` → `references/images.md` →
Version, date, tag).

**The mark of the handover is written on the user's word alone** — «отдал комплект», «передал версию», or their
answer to the question that ends `MODE kit`:
`python3 "<pipeline skill folder>/scripts/kit_handed.py" . [<version>]` puts the date (UTC) and the image tag into
`release/<version>/ПЕРЕДАН`. `release/` is out of git, so on another machine the tag `v<version>` is what says the
kit is out.

## Opening the iteration

**The iteration opens at its first stage that commits anything or writes
into `plans/`** — `brainstorm` writing the business requirements, else
usually `srs-writer`, else `docs-consistency` or `plan`. An open
`plans/<version>/` (no `summary.md`) is the current iteration, and every
later stage reuses it — it opens nothing. **No folder here but an iteration
branch** — the current branch `iteration/<version>`, or one on `origin` not
merged into `main`, whose version has no tag `v<version>` — is open as well:
a fresh clone, or work another person pushed (`references/team.md`).
`scripts/where_am_i.py` names it; `open_iteration.py <version>` only
switches to it and creates the folder. No number is proposed, and steps 1
and 3 below are skipped when the branch already has documents.

1. **The number.** Greenfield (no manifest version, no tag, no documents):
   ask, as one question (`references/question-format.md`) — «Номер первой
   версии?» `A. 0.1.0 (рекомендую)`, `B. 1.0.0 — сразу первый выпуск`, or
   the user's own number; the line above the options names the route
   (`references/transition-texts.md` → A small change, a new product, no work under way). Otherwise the documents and the manifest decide:
   propose the number after the manifest's, with its level and a one-line
   reason («MINOR: новые UC-5, UC-6 в бронированиях»), as one question:
   `A. <версия> (рекомендую)`, `B. Остановиться`, or the user's own number —
   unless the answer about the route already named it (`references/entry.md`).
   A parent session asks it before anything else — its title, «iteration
   <version>», and its sessions' titles carry the number
   (`references/parent-session.md`). Several projects in one repository
   share its numbers — the branch and the tag are one for all — so a number
   another of them has used is refused, and the script names a free one.
2. **Open it:**
   `python3 "<pipeline skill folder>/scripts/open_iteration.py" <version>`
   from the project's root. It updates `main` from `origin` when there is a
   remote, creates or switches to `iteration/<version>`, creates
   `documentation/plans/<version>/`, keeps this machine's own files of that folder in
   `.gitignore` (the rest is in git — The iteration's files in git below), and prints what to say
   next. Exit 2 is a question for the user, never something to work
   around: the message names the options — an earlier iteration branch
   not merged into `main` (merge it first, start from `main` anyway with
   `--allow-unmerged`, or, when the script offers it, start on top of it with
   `--base`; when git cannot tell, the question is whether that version is
   merged: `references/transition-texts.md` → A small change), or another
   iteration already open (`--allow-open`). Exit 3: not a git repository —
   ask, then `--init`. A working tree whose changes conflict with the new
   branch: ask how to handle them, never stash on your own.
3. **Who runs the design.** A product with screens is asked once, right
   after the number (`references/design-owner.md`); the script's `Design:`
   line says whether to ask. The stages that follow build on the answer.
4. **Code changes the plugin still wants** — when the script names them,
   say so in one line: `upgrade-code` makes them now, or `plan` makes them
   the iteration's first unit. The ones it says were already chosen for a
   plan are only named, not offered again.
5. **What was found after the last release** — when the script names waiting rows: ask which of them this version takes
   (`references/project-memory.md` → Found after the release). The script committed the file; the states and the line «Спрошено в
   <version>: …» are yours to write, «ничего» included — by that line `brainstorm` and `plan` know not to ask again.

Every stamp of the iteration writes that number.

## One branch per iteration

Every stage of the iteration, by everyone who works on it
(`references/team.md`), commits on `iteration/<version>`; nothing is
committed to `main` during the iteration. Only that branch is pushed — whole, `work`'s code included, by
the plugin itself at every stage's close and every stop (`SKILL.md` → Commit each document). The push of the tag
`v<version>` and the merge are the user's: `main` receives the
iteration once, at the end, when the user merges it on GitHub. A stage
that finds itself on another branch with an open iteration runs
`open_iteration.py` with that version: it only switches — and asks first when changes not committed here would travel along (exit 2).

## The level, re-checked

`plan` re-checks the level once every change is known, from the
iteration's typed changes: its changelog rows, plus any change not stamped
yet, typed the same way from the diff since the last tag. A changed level
is asked again; on a yes the session renames the open folder and replaces
the old number in that iteration's `version` fields, rows and pins, and in
the values of `documentation/.dev-pipeline.json` that begin with it (`chain`,
`order`, `transitions`, `declined`, `opened` — its stage order, answers, refusals and start) or are it (`planned`), in one
commit (`docs: итерация <old> → <new>`), and renames the branch to
`iteration/<new>` (`git branch -m`; the push command removes the old remote
name too; `open_iteration.py <new>` then finishes the answers file if a number was missed; where the plugin's
author works, the parts of this iteration in the report outside the project take the new number in their headings) — it was never released, so nothing outside the iteration names
it. The plan's last unit bumps the manifest's `version` to the folder's
name — only when the manifest says otherwise: a new repository's scaffold
already wrote it, and a fix appended to a plan that already ran (`plan`
`MODE fix`) never adds one
(`plan` → `references/modes.md`); `summary.md` and the tag close the
iteration (`pipeline` → End of the pipeline).

## The iteration's files in git

`documentation/plans/` is in git: the plan, its review, the progress files, `resume.md`, `work`'s run report
(`run-report.md`: executors' decisions, dispatches out, Low batches, BASE — `work` → `references/run-state.md`), the
findings each unit was sent back with (`U<n>-returned.md` — `work` → `references/fix-rounds.md`),
the stage reports (`docs-consistency.md`, `test-run.md`, `security-audit.md`) and `summary.md` reach whoever
pulls the iteration's branch, so another person — or another machine — goes on with any stage, the plan and its run included, from the
same files. Earlier the folder was out of git, and a colleague's session did not know the documents' check had
already run.

- **Out of git — this machine's files only,** by the lines `scripts/open_iteration.py` keeps in `.gitignore`:
  `sessions.md` (session ids of this machine), the progress pages' markers and HTML (rebuilt from the `.md`),
  screenshots. Logs, diffs and agents' details files (`U<n>-r<k>-details.md`, reviews) are in the git folder
  (`pipeline-work/`), never in the tree — a parallel unit's waits in its worktree's `.pipeline-work/` until the
  orchestrator takes it.
- **Committed by the session** before each push — «chore: отчёты итерации <version>», by their paths, the `.md`
  files of `documentation/plans/<version>/` and the `.patch` files of its unfinished work (`scripts/save_patch.py`) only — at every stage's close and every stop
  (`references/pause-and-resume.md`); `resume.md` alone also when a request made during the run is written into it, with no
  push (`work` → `references/chat-change.md` → While a run is in progress). `scripts/push_branch.py` commits nothing: it sends what is committed,
  then lists what under `documentation/` stayed out and prints that command for this iteration's reports — another
  session's unfinished file never holds the push back; a file of your own in that list is committed and pushed again.
  It once committed and pushed 336 files of `plans/` on its own (older versions, archive, docx). A stage names the reports
  it wrote itself with `--own`: one missing or not committed holds the push (exit 4), since without it the next person's
  session takes the stage for not done. No other
  commit stages them, but for a chat change's own line in `run-report.md` (`work` → `references/chat-change.md`, step 6): a unit's commit stays that unit's, and `plan_state.py` skips these commits when it maps a run.
- **In a linked worktree** — one unit's, on a branch of its own — the folder is read and written in the main tree
  (`hooks/guard.py` lets that edit through); the worktree's copy is the branch's last commit. A worktree on the
  iteration's own branch works with its own folder and commits it there (`work` → `references/run-hygiene.md` →
  Finishing an older iteration while a newer one is open); never by a link to another copy.
- **A project from before this rule** (the folder ignored whole) moves on at its next stage: `open_iteration.py`
  replaces the old line, commits `.gitignore` alone and names the files the line kept out, with the commands. Which of them go
  into git is the user's to say: older versions, archives and other people's papers lie there too. Ask once, with the open
  iteration's reports recommended — nobody can go on with it elsewhere without them. What stays out gets its own line in
  `.gitignore`, or every push names it. Then remove the line «прежние файлы … не разобраны» there: while it stands, every
  opening names the files again and `upgrade-docs` counts the change as not made.
- **A public repository:** `security-audit.md` names live weaknesses — `security-audit` asks before its push.

## The API's own version

Called only by the project's own client, the API has no separate number:
`info.version` is the service version. With external consumers (Full
trigger "versioned partner API") it has its own SemVer and its major in the
path — `openapi-spec-generator` → Contract version.
