# Pause and resume

Read by `work`, `ui-test-cases` mode run and `security-audit` — the long
runs — and by any session that picks one up. Adapted from pstack's
`pause-safely` / `session-pickup`.

Git and the progress file already say what is done: a unit with its
`Plan-Unit:` commit, a case with its row. What they do not hold is what was
in the head of the session that stopped: the fixes already tried for an open
finding and why they failed, an executor's diff that never reached a
commit, the stands and watchers still running, a decision taken mid-run that
has not reached its document yet. Without it the next session repeats the
failed fixes, loses the diff or trips over a stand it did not start. The
resume note holds exactly that.

## The note

`documentation/plans/<version>/resume.md`, for the security audit `resume-audit.md` — it runs beside the UI test run
(`two-checks.md`), and each run removes its own note. In git with the rest of `plans/`, pushed at a stop (Pausing, step 5) together with `work`'s run report (`run-report.md` beside it) and the
patch of the unfinished item, so another machine picks up from them. Created when the run starts, written with the Edit tool, kept
short, and refreshed at every step and every stop, so an abrupt end — the app quit, a compaction, a lost connection —
still leaves it current: in `work` each step of a unit (`work` → `references/run-hygiene.md` → Context), in the UI run
each case, in the audit each scanner, area and the verify pass. «Обновлено» is this machine's time from `date '+%Y-%m-%d %H:%M'`, never a guess:
`scripts/where_am_i.py` compares it with the last commit of the code and says when the note is behind. **Removed when the run ends** — finished, or
closed with its report: a note left behind tells the next session that a
run stopped mid-way when none did (`scripts/where_am_i.py` reports any note
it finds as a stopped run). The clean-up goes first (`references/handover-check.md` → The stage's leftovers): `leftovers.py` reads
«Запущено» to tell the run's own from the neighbour's and from the user's, so a thing goes into that line the moment it is
raised, by the very name `docker ps` or `git worktree list` shows. An executor's worktree is an item of its own, `worktree: <full path>`:
those words let the script remove it, and a path mentioned in any other way does not. Items are parted by «;», a remark goes in
brackets, not after a comma. The user's chats and stands are not listed there; «не трогать» in an item keeps the thing. For example:
«shop-test-e2e-1; shop-s1-pg (поток 1); worktree: /full/path/wt-a; worktree: /full/path/wt-b».

```markdown
# Продолжение — <stage> · <version>

Обновлено: <YYYY-MM-DD HH:MM> · прогресс: [<progress file>](<path>) · база: <BASE sha>

- **Сейчас:** <the item in flight and who has it — «U14 у impl-medium, круг 2»>
- **Следующий шаг:** <the exact next action>
- **Открытые замечания и что пробовали:** <F-id — attempt 1 → result; attempt 2 → result; premise checked: …>
- **Незакоммиченное:** <the path save_patch.py printed, the last one when there are several — what it holds; «только на этом компьютере» when it said so> | нет
- **Запущено:** <each stand copy by its compose project, container by its name, `worktree: <full path>` for each executor's, bucket, temporary database, watcher by task id — parted by «;»> | ничего
- **Решения по ходу, ещё не в документах:** <decision → its owner document> | нет
- **Просьбы из чата, ещё не в плане:** <`work` only — each in the user's words: `work` → `references/chat-change.md`> | нет
- **Подвохи:** <what the next session must know that no file says>
```

## Pausing

On a stop («стоп», «подожди», «остановись»), a planned restart, or the user
saying they are leaving with the run unfinished:

1. Stop at a safe boundary: let the item in flight finish if it is close,
   otherwise stop its executor (TaskStop) and confirm it stopped — an agent
   reported «completed» may still have children running.
2. Save what is not committed — the files of the item in flight, new and deleted ones included, by name:

   ```bash
   python3 "<skills folder>/pipeline/scripts/save_patch.py" save <version> <item> -- <the item's files>
   ```

   A unit in a worktree of its own (`work` → `references/parallel-waves.md`): run it there, once per worktree, and copy (`cp -R`: a folder of
   screenshots may be among them) the executor's `.pipeline-work/U<n>-*` into `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/`:
   two worktrees of one unit (`work` → `references/two-approaches.md`) — each into a folder of its own there, `U<n>-A/` and `U<n>-B/`, named in
   the note, or the second copy lands on the first. Step 3 removes the worktree with its reports, and without them finished work would be given out again. The patch lands
   in `documentation/plans/<version>/` of the folder that has the iteration's branch and goes with the reports (step 5);
   commit, send and lay it back from that folder, by the path it printed. Read the output to its end:
   a file of this item among the changed ones it lists as left out — run it again with that file named too; «только на
   этом компьютере» (it holds something like a secret) — tell the user this item goes on only here.

   The folder stays as it is: whoever goes on here has the edits in place, and a return of the whole folder to the last
   commit wipes other sessions' and the user's drafts. No `wip:` commit on the iteration branch either — one unit is one commit.
3. Stop the watchers; stands, stream containers, worktrees and temporary databases go by the stage's one call
   (`references/handover-check.md` → The stage's leftovers), or stay up and are named in the note's «Запущено»
   when the user said they resume soon — the session that picks up removes them at its start.
4. Bring the note up to date and post its link with the progress line.
5. Commit the note, the progress, `work`'s run report (`run-report.md`), the patch and the other reports of
   `plans/<version>/` by their paths, «chore: отчёты итерации <version>», then send the branch, your own of them named —
   `pipeline/scripts/save_patch.py send <patch> --own <note> <progress file>`, with no patch `pipeline/scripts/push_branch.py .
   --own <note> <progress file>` — so whoever continues, on this machine or another, starts from them. Only the agents'
   details files stay in `pipeline-work/`, on this machine.
   `send` is the same push with the same exit codes; when `origin` has others' commits, which uncommitted files keep out,
   it takes the patch's files out of the folder for the time of the push. Two answers are its own, both exit 1:
   - **«ветка не ушла, правка сохранена здесь»** — something uncommitted outside the patch is in the way. Your own report:
     commit it and send again. Someone else's file: leave it, and write in the note and tell the user that the branch, the
     patch with it, stays on this computer until its owner commits that file.
   - **«наложить вручную»** — the others' commits changed the same files, so the edits are in the patch alone. Run the
     command it printed, settle the conflicts, unstage these files by name (`git restore --staged -- <files>`), then
     `save_patch.py drop <version> <item>` and steps 2 and 5 again: the old patch fits the branch no more.
6. Where the plugin's author works — `python3 "<skills folder>/reflect/scripts/sessions.py" window "$PWD"` says «разбор плагина:
   да» (`reflect` → Who gets what) — run `reflect` over the window since its last section — a part, «… · часть <n>, до <что остановило>», `<n>` from
   `sessions.py window` (`reflect` → The section → Its heading); the close's `reflect` then reads only what came
   after. Not on a short hold — «подожди» or a question, after which the user goes on in this session: the next
   part reads that time anyway. In a nested session the parent runs it instead
   (`references/parent-session.md` → What comes back). A test stopped mid-way otherwise leaves its evidence only in
   transcripts nobody reads later.

## Picking up

A session that finds a `resume.md` or `resume-audit.md` in the open iteration — at start, after a
compaction, on «продолжай» or «где я» — reads it before anything else, then
checks each of its claims against the live state before relying on it: the
commits in `git log` since its base, `git status`, the patch file, `docker
ps` for the stands, the task list for the watchers. Reality wins over the
note; say in one line what differed. Then continue from «Следующий шаг»:
nothing already committed is redone, no attempt the note lists is repeated
without a new reason, and the patch the note names is laid back before its item is redispatched (below).

**First, whose run it is.** This chat led it — after a compaction, say — go on. Another chat led it: two sessions on one
unit overwrite each other's edits, and the note cannot tell a dead session from one at work in the next window. Find out
before anything is dispatched, edited or committed:

- **A session of `sessions.md` led it** — the run is its own whatever its state: the parent looks at it and writes to it
  (`references/parent-session.md`), and takes no unit over.
- **In the app** — `mcp__ccd_session_mgmt__list_sessions` (often deferred: ToolSearch), with `include_archived`: the session of
  this project that led the run. `live: false` — closed; `state` `working` or `needs_input` — running. Open but idle, or not
  in the list (a terminal session may be missing there) — go by the age, as in a terminal.
- **In a terminal** — the age of the last write that `where_am_i.py` prints beside the note. Half an hour or older, or
  no age at all (every report is committed: the run was stopped, or its branch came from another machine) — closed;
  «возможно, ещё идёт в другом окне» — not clear.

**Closed → go on**, without a question. **Running or not clear → one question**, and until the answer nothing is
dispatched or committed. When the user has already said that the other window is closed, that is the answer.

```text
**Вопрос 1 из 1. Та сессия закрыта?**

<Разработку> версии <1.3.0> вёл другой чат, последняя запись — <12 минут назад>. Если он ещё работает, оба чата
возьмутся за одно и то же — <отмену брони (`U7` — номер задачи в плане)> — и затрут правки друг друга.

  A. Да, закрыта — продолжайте здесь с того места, где она остановилась.
  B. Нет, она работает — здесь ничего не делайте, я вернусь в то окно.

Рекомендации нет: это видно только вам. Если не уверены, посмотрите, не открыт ли тот чат в другом окне.

Ответьте сообщением: буква или свой текст.
```

**Then, where the unit stands** (`work`). The executor's task id in «В работе» means nothing in another chat, so its
file says it: `U<n>-r<k>-details.md` in `pipeline-work/<version>/` (in a wave, in the worktree's `.pipeline-work/`, unless a pause took it home; of two approaches — in `U<n>-A/` and
`U<n>-B/` there), `<k>` the
attempt «В работе» names, 1 when it names none. It is there —
the executor returned, go on from your checks and the review (a run begun under an older plugin has one `U<n>-details.md`:
look for the round inside it). Only `U<n>-r<k>-tests-details.md` of a two-phase unit — the tests phase returned: see the
red, then dispatch the implementation phase. No file, or an empty one —
it was cut off: go on from what lies in the folder, a new dispatch with that as its `PREVIOUS ATTEMPT`.

The patch:

```bash
python3 "<skills folder>/pipeline/scripts/save_patch.py" restore <patch>
```

Run it on any machine: where the run stopped the edits are still in the folder, and it only says so. A refusal names the
files: commits changed them since — as «наложить вручную» in Pausing, step 5; they hold uncommitted edits — an executor
of this item may have gone on after the patch, then go on from them, and anyone else's are the user's to settle. A patch
that stayed on another computer: say so, the item starts over from its last commit. Refresh the note right after.

**Then what the broken-off run left** — stand copies, stream containers, its worktrees: the one call of
`references/handover-check.md` → The stage's leftovers, before anything is raised. After the executor's details file and the patch
have been read: a worktree goes with its `.pipeline-work/`.

**Once the item is committed its patches go**, or the next session is offered work already done: `save_patch.py drop
<version> <item>` deletes this chat's, and the restored one of another chat when it is named after them. The deletion is
committed with the reports.
