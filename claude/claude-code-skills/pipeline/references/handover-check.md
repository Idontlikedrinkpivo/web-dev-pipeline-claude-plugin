# The handover check — what the chat settled is on disk

Read in a nested session (`references/parent-session.md`) before it closes its stage or hands it over; the section «The
stage's leftovers» is for every session. The next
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
   - Messages stand in it whole; one over 20 000 characters is marked «…[обрезано: ещё <n> знаков]», and the checker reads the
     rest in the transcript.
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
   - «не прочитано: …» in MISSING is no decision yet: read that message yourself, then send the checker what it says.
   - Again until nothing is left.
4. The close message is printed, not typed: `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/subsessions.py" <project>
   <version> closing <key> <the stages next | «ждёт: …» | «остановиться»>` — it refuses without a check of
   this chat or with a finding left, and says what to do; then it runs the stage's leftovers check (below) and prints the
   line to send the parent as it is. A screen-spec stage once sent «ЭТАП … ЗАКРЫТ» with no check although
   the user had answered three questions in it.

## The stage's leftovers

**What a stage starts says whose it is**, in its labels and in the note's «Запущено»
(`references/pause-and-resume.md` → The note). A stand comes up by compose, under the `name:` of its file or a copy's
`-p <name>-e2e-<n>`: compose labels it. Each container started by `docker run` or `docker create` and left behind carries
`--name <stand>-<what>`, `--label dev-pipeline.project="<the project's folder, full path>"` and
`--label dev-pipeline.stage=<version>/<stage's key>` — the key `--stage` takes below (`work`, `ui`, `audit`, `deploy` …), `stage=user` for
one the user asked for themselves; a one-off
command takes `--rm` and no `-d`, `docker compose run` always `--rm`. The plugin's hook refuses the rest: five nameless
containers on one machine belonged to nobody, and a test database started by hand outlived its stage by six hours. An
image built from the project carries `dev-pipeline.image=<the project's number>`, never `dev-pipeline.project`: every
container inherits its image's labels, the user's own stand too (`deploy-topology` → `references/compose-shape.md`).

**One call removes it**, and looks again:

```bash
python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/leftovers.py" . --stage=<the stage's key: ui, audit, work …> --remove
```

When:

- **Before the close report** of every stage, nested or not — «ЭТАП … ЗАКРЫТ», `work`'s run report, a UI run's verdict.
- **At the start** of `work`, the UI run and the audit, before anything is raised: a run that broke off left its own behind.
  On picking a run up — after its patches are laid back (`references/pause-and-resume.md` → Picking up).
- Always **while the resume note is still there**, and with none of the stage's executors at work: the note's «Запущено» is what
  proves a worktree to be the plugin's, and the call takes every container of the stage.

It removes what is proven to be the plugin's — by the labels, by a copy's name and folder, by `worktree: <path>` in «Запущено» — and only
shows the rest: the user's stands, a neighbour stage's things, whatever it cannot tell. With several versions open add `--version=<yours>`. Without
`--remove` it only looks.

What it prints:

- **A worktree that «Запущено» marks «(мутации)»**, in whichever list it is printed, holds nothing but mutants: save nothing, bring
  nothing home, `git worktree remove --force <path>`.
- **«не удалилось»** — the reason names the next act. «не сохранено: <files>»: bring these edits home, or save them as a patch,
  then the same call.
- **«показываю, не трогаю»** and «чьё — не доказано» — leave them. Nothing from there is removed by hand, however much it looks like
  this stage's: the script did not find a proof, and nothing brings a volume back. The user asks — name the thing and whose it may be. One exception: this stage's own worktree
  shown for the files in it that git ignores. That line names five of them at most and nothing of the edits, so ask
  `python3 "<pipeline skill folder>/scripts/worktree_saved.py" --removal <path>`. Edits — bring them home or save them as a patch;
  each ignored file — ask the user by name: wanted → copy it to the same path in the main folder, never over another one there. Then
  the same call again; exit 0, or only what the user gave up is left → `git worktree remove --force <path>`.
- It does not know buckets and databases of other names (`_test_mut_<k>`): the stage removes those itself, by «Запущено».
- **The last line** goes into the close report: «стенды удалены: …» — with what stays for a neighbour — or «осталось: …» and why. «не проверено, docker не
  отвечает: …» — what it names was not checked (worktrees were): start Docker and call again, or say so in the report.

**A container whose work is over is removed, never left stopped** — by whoever started it, as soon as nothing needs it, not only
at the close. A stopped one runs nothing and still sits in the user's Docker list; a database with its data in memory loses the data at
the stop anyway, so keeping it saves nothing.

- One container — `docker rm -f -v <name>`; without `-v` its nameless volume stays for good.
- A stand or a copy raised by compose — `docker compose -p <its project> down -v --remove-orphans`, never `stop`.
- `docker stop` is for a check that starts the same container again: what the app does while its database is away.
- The project's `verify` skill may still end with `stop`, from before this rule: remove instead, and correct that line in it.

**The main test stand** works between the stages and goes off once, at the iteration's close (the plugin owner's decision;
`SKILL.md` → End of the pipeline, step 7), by the same script with `--close` (`references/closing-cleanup.md`), together with
its data: the next iteration raises a new one. Not at a stage's close, not on «на сегодня всё»; earlier
only for another version's stand: a patch of a released version (`work` → `references/chat-change.md` → Put the open version aside), an
older iteration run beside this one. Then it is removed with its data too, not stopped. Raised with no iteration open — by
`upgrade-code`, say — it goes at the end of that work: no close is coming to remove it. «тестовый стенд остановлен, а не удалён» from
the script: still needed in this iteration → start it; else remove it by the command the line gives. A stand the user asked to start for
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
                быть: <file and section>», and per message not read whole: «не прочитано: <time> — <whose>»;
                or the one word none
DIFFERENT       one line per decision on disk in another form than the chat settled: «<the words> — в файле: <what
                the file says>», or the one word none. The same meaning in other words or another order is not different
DETAILS         the DETAILS FILE path if you wrote it, or none
```
