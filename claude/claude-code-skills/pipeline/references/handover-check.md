# The handover check — what the chat settled is on disk

Read in a nested session (`references/parent-session.md`) before it closes its stage or hands it over. The next
stage starts in a fresh session that knows only the files and git; a decision the user made in this chat and no file
holds is lost with the chat. The rule «write every decision down before the close» (`references/decision-changes.md`)
is the session's own; this check is a second reader that did not write the stage.

## When

- Before «ЭТАП <stage> ЗАКРЫТ» — after the stage's commits, before the message to the parent.
- Not in a session without a parent: a terminal run keeps its chat.
- The digest (step 1) is made at every close: it shows whether the user answered anything. The checker (steps 2–3) is
  left out only when they did not — no answer, no decision to lose.
- A stage closed again — after «ИСПРАВЛЕНИЯ», a changed decision — is checked again, over the new turns only.

## How

1. The conversation, as a digest, by this session's own id:
   `python3 "${CLAUDE_SKILL_DIR}/../reflect/scripts/sessions.py" mine "$PWD" "$CLAUDE_CODE_SESSION_ID" "$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/handover/<key>.md"`, `<key>` the stage's key (`scripts/subsessions.py` → Stage keys).
   The variable is empty — give the session's whole title from its first message instead: part of one finds a neighbour's chat.
   A stage closed again adds `--since <time>`; run step 4 first and its refusal names the time.
   - No line with «USER:» in the digest: skip steps 2–3 and close with `--nothing-asked`.
   - A non-zero exit: the transcript is not found, there is nothing to check — close with `--no-transcript`.
2. Dispatch `handover-checker` (`executor-catalog` → Dispatch contract, `subagent_type:
   "dev-pipeline:handover-checker"`, no `model`) with the packet below, and save its report as it came, beside the
   digest: `<key>-report.md`.
3. `ALL ON DISK` — close. Each finding, MISSING or DIFFERENT:
   - Write the decision where it belongs — its document by `references/decision-changes.md`, or a row of the document's
     `open-questions.md` when it is a question still open — and commit it. A DIFFERENT one may stay as the file has it
     only when the user says the meaning is the same: ask, then make the digest again with the same command, so that the
     checker reads their answer itself and not your retelling.
   - Send the same checker back (`SendMessage` to its agent id): «Check again only your findings: <each, and what
     settled it — file and section, or the user's answer>. The digest is new: <yes | no>. The whole report again.» Its
     answer replaces the report file. A commit alone proves nothing: it may be about something else. The agent cannot be
     continued — a new one, with the packet's ONLY line filled.
   - Again until nothing is left.
4. The close message is printed, not typed: `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/subsessions.py" <project>
   <version> closing <key> <the stages next | «ждёт: …» | «остановиться»>` — it refuses without a check of
   this chat or with a finding left, and says what to do; then it runs the stage's leftovers check (below) and prints the
   line to send the parent as it is. A screen-spec stage once sent «ЭТАП … ЗАКРЫТ» with no check although
   the user had answered three questions in it.

## The stage's leftovers

**What a stage starts says whose it is.** A stand comes up by compose, under the `name:` of its file or a copy's
`-p <name>-e2e-<n>`: compose labels it. Each container started by `docker run` or `docker create` and left behind carries
`--name <stand>-<what>`, `--label dev-pipeline.project="<the project's folder, full path>"` and
`--label dev-pipeline.stage=<version>/<stage>` — `stage=user` for one the user asked for themselves; a one-off
command takes `--rm` and no `-d`, `docker compose run` always `--rm`. The plugin's hook refuses the rest: five nameless
containers on one machine belonged to nobody, and a test database started by hand outlived its stage by six hours. An
image built from the project carries `dev-pipeline.image=<the project's number>`, never `dev-pipeline.project`: every
container inherits its image's labels, the user's own stand too (`deploy-topology` → `references/compose-shape.md`).

Every stage, nested or not, before its close report — «ЭТАП … ЗАКРЫТ», `work`'s run report, a UI run's verdict:

1. Remove what the stage started — the note's «Запущено» (`references/pause-and-resume.md` → The note): stand
   copies (`scripts/e2e-stands.sh down`, or `docker compose -p <copy> down -v`), stream containers (`docker rm -f
   <stand>-s<k>-pg`), worktrees (`git worktree remove`), buckets, temporary databases (`DROP DATABASE` of the
   `tmp_test_` ones on the stand's server). Only its own: the main stand the next stage waits for, another live
   stage's worktree, the user's `dev` stay — and nothing is pruned wholesale.
2. Check: `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/leftovers.py" . --stage=<the stage's key: ui, audit, work …>` lists the
   project's containers and volumes beside
   the main stand, the worktrees beside the main one, and temporary databases on its postgres. What it lists is
   removed if the stage's, or named with whose it is. What belongs to another stage running now — the UI run's stand copies while the
   audit closes — it names apart, «не трогать»: the two checks work side by side (`two-checks.md`). It knows the stand by the `name:` of the compose files, never by the
   folder's name, and says when it could not tell. A container known by its name alone — no label, no compose folder of
   this project — it lists apart as «чьё — не доказано» and does not count: remove it only when «Запущено» names it.
3. Its last line goes into the close report — «стенды удалены: …», or what is left and why. A stage that skips
   this leaves the next one a slower machine: 79 dead test databases held 3.5 GB of the Docker VM, and stream
   containers outlived their streams.

**The main test stand** works between the stages and goes off once, at the iteration's close (the plugin owner's decision;
`SKILL.md` → End of the pipeline, step 7): `docker compose -p <name> down`, **without `-v`** — its data stays,
the next iteration starts it again. Not at a stage's close, not on «на сегодня всё». A stand the user asked to start for
themselves (`dev`, `live`, `stage=user`) is never touched.

## The packet

```
You check that a stage's decisions are on disk. You read; you change nothing.

DIGEST          <absolute path of the digest from step 1>
STAGE           <the stage, e.g. «схема БД»; the version>
FILES           <repo-relative paths the stage wrote or changed: its documents (every part of a split one), their
                open-questions.md, the frames register, the plan, the progress file — and `git log --stat` of the
                stage's commits, so a file it touched is not missed>
ONLY            <a second look by a new checker: the findings to check again, each with what settled it; else — all>
DETAILS FILE    <absolute path beside the digest: <key>-details.md — optional, for long evidence beyond the
                report's fields>
REPORT          exactly the fields below, nothing after them
```

## The report

```
STATUS          ALL ON DISK — only when both lists below are none | MISSING — a finding in either
MISSING         one line per decision not on disk: «<the user's words, quoted> — <what it settles> — где должно
                быть: <file and section>», or the one word none
DIFFERENT       one line per decision on disk in another form than the chat settled: «<the words> — в файле: <what
                the file says>», or the one word none. The same meaning in other words or another order is not different
DETAILS         the DETAILS FILE path if you wrote it, or none
```
