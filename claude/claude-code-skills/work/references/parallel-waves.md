# Parallel waves

Read by `work` at Step 3 when a ready unit is `Параллельно: yes`. Serial is the default — one unit, one dispatch,
one commit — and most plans never need this file.

- **Parallel** only when all four hold (cap a wave at three or four):
  - the plan marks the peers `Параллельно: yes`;
  - their `Файлы` are genuinely disjoint in the current tree;
  - the harness gives each worker an isolated workspace — in Claude Code,
    pass `isolation: "worktree"` on each parallel `Agent` call, its packet's
    `WORKTREE yes` and every path in it, and in files it reads, relative, and its `START COMMIT` — the main tree's
    `git rev-parse HEAD` at the dispatch: the harness may cut the worktree from `main`, not from the iteration's
    branch (one came 231 commits behind);
  - their focused tests share no runtime resource — or each gets its own. Files isolated in worktrees are not
    a database isolated: two streams on one compose database corrupt each other. A plan's `yes (своя БД)` /
    `yes (свой стенд)` means that is the only contention, so give it away — Streams below.
- **Never parallel** in a shared working directory: concurrent writes and
  concurrent test runs corrupt each other regardless of what the plan claims.
- **UI units after the foundation.** The first UI unit in plan order is the foundation: the generated API client,
  the app-wide error handler, shared components, styles and the dictionary of labels. It runs alone. After its
  commit, screen units the plan marks `yes (свой стенд)` run in parallel when their `Файлы`, e2e specs included,
  are disjoint — each on its own stand (ports, database). A screen executor never edits a shared component, a
  style or the dictionary: a lack of one goes into its NEEDS FROM ORCHESTRATOR, and the change is a separate unit
  in the main tree before the screen goes on.
- **Streams.** A plan's §4 may group independent chains of units into streams: a stream runs its units in order
  in one worktree, beside the others. Each stream gets, without a question to the user:
  - its own postgres container, started from the project's postgres image with the data in memory —
    `docker run -d --name <stand>-s<k>-pg --label dev-pipeline.project="<the project's folder, full path>" --label dev-pipeline.stage=<version>/work --tmpfs <data> -e POSTGRES_HOST_AUTH_METHOD=trust
    -e POSTGRES_DB=<project>_test -p <free port>:5432 <image> -c fsync=off -c synchronous_commit=off -c full_page_writes=off`, the migrations
    applied, its `TEST_DATABASE_URL` in the packet. `<data>` goes by the image's version: `/var/lib/postgresql` for postgres 18 and
    newer, `/var/lib/postgresql/data` for 17 and older. The other one leaves the database on the disk, in a volume with no name;
  - its own bucket and env when the tests need object storage, its own ports when they need a stand;
  - a line in `resume.md` → «Запущено» (container; port; bucket; `worktree: <full path>`).

  The stream's containers are the session's: an executor leaves them running for the stream's next unit. After its last unit is
  committed — `docker rm -f -v <name>`, and their items leave «Запущено». Not `docker stop`: the data is in memory and goes with the
  stop, so a stopped container keeps nothing and only waits in the user's list for a close hours away.

  Inside a stream the executor runs only the unit's own tests, with `--maxWorkers=2` (pytest `-n 2`); the full
  suite runs once the unit's patch lands in the main tree (Step 5). Streams at once: about one per four cores,
  at most three — a full run takes every core, and two more beside it turn into timeouts. After a unit of a stream
  is committed, the stream's worktree moves onto that commit (`git -C <worktree> reset -q --hard <sha>`, after the check below): its
  changes are in it, and the next unit starts from the main line with every stream's work so far.
- **Every worktree stands in «Запущено»** — a wave's too, as `worktree: <the path git worktree list shows>`, from its executor's dispatch on:
  `.claude/worktrees/` also holds the user's own chats, and by that line alone the clean-up tells them apart (`pipeline` →
  `references/handover-check.md` → The stage's leftovers).
- **Before a worktree is reset** — each time, whoever gives the command:
  `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/worktree_saved.py" <worktree>`. Exit 0 — every edit in it is in a commit of another branch or in a
  saved patch. Exit 1 names the files that are nowhere else: a reset wipes them without a word, so take them home or save the
  patch first, then ask again.
- **A worktree that started elsewhere.** The executor compares its HEAD with `START COMMIT` before anything else and
  returns `BLOCKED · worktree at <sha>` when they differ. Nothing is written there yet: move it —
  `git -C <worktree> reset -q --hard <START COMMIT>` — and resume the same executor; not a new dispatch, not an escalation.
  When your own session runs in a worktree, the hook lets you clean only that one: give this command, or the one that
  moves a stream on after its unit's commit, to the resumed executor as its first step — in its copy it passes. The check
  before it is yours: run it, then resume the executor.
- **Bring the wave home, one unit at a time.** A worker never commits or stages (`executor-catalog` →
  `references/worker-prompt.md` → RULES), so its worktree branch carries nothing: what comes home is the
  worktree's changes, as a patch. When the wave's workers have returned, for each unit in plan order:
  1. compare the changes with the unit's «Файлы» (Step 5.1) by `plan_state.py … --files U<n> --tree <worktree>`: here every
     `outside` file is the executor's. Then save the changes in its worktree, new files included — the folder is this
     unit's alone, so all of it:

     ```bash
     w="$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>"
     cp .pipeline-work/U<n>-r<k>-details.md "$w/"     # this round's, a tests-only phase's too; the worker's details: it cannot write outside its worktree; none — run-hygiene.md → A details file that is not there
     [ -d .pipeline-work/U<n>-shots ] && cp -R .pipeline-work/U<n>-shots "$w/"   # a screen unit's screenshots
     git ls-files --others --exclude-standard -z -- . ':!.pipeline-work' | xargs -0 git add --intent-to-add --
     git diff HEAD --binary > "$w/U<n>.patch"   # without HEAD a file somebody staged is left out
     git reset -q                       # undo the intent-to-add; the files stay
     ```

  2. in the main tree, `git apply` that patch (with `--3way` it stages what it applied: `git restore --staged .` of
     those files follows, or another session's commit takes them) and run Step 5 — 5.1 to 5.6 — for this unit alone, to its commit;
  3. only then apply the next unit's patch.

  The wave's `Файлы` are disjoint by its conditions, so each patch applies cleanly on the commits before it; one
  unit at a time keeps «one unit, one commit» — two patches in the tree at once let one unit's checks and staging
  pick up the other's half. A stream does not wait for the others: its unit comes home as soon as it returns, in
  the queue of returned units. The wave's worktrees and containers go at the stage's close, by one call (`references/close.md` →
  The stage's leftovers) — or right after the wave, when nothing else the stage raised is needed. A worktree is removed only after its unit — a stream's last unit — is committed: until then its executor may be
  resumed for a review fix, which comes home the same way — the unit's files in the main tree back to HEAD (by
  name; a new file deleted), then the worktree's new patch applied. A patch that does not apply means the files
  were not disjoint: run the rest of the wave serially.
- **A compaction waits for the wave.** While any unit of the wave is «🔄» or «🔍» in the progress file, the plugin's
  hook holds the host's compaction (`references/run-hygiene.md` → Context), so it lands after the wave's last
  commit and never leaves the wave half-integrated; past the hook's cap it goes through, and the units' lines in
  `resume.md` and their patches carry the wave on.

Re-verify the plan's parallel claim against the tree before dispatching, then
decline parallelism under any remaining doubt. Speed is optional; a clean
history is not.

## A unit of the parent session

`Исполнитель` `родительская сессия` — the unit's files are under `.claude/`, where the host lets neither a nested session
nor its agents write (`plan` → `references/writer.md` → Step 6). It is never dispatched and never parallel:

1. **In a nested session**: send the parent «ЗАДАЧА U<n> · пишет родительская сессия · план: <path> · файлы: <Файлы> ·
   жду», mark the row `⏳ ждёт` in the progress file, and go on with the other ready units. The parent writes the files,
   leaves them uncommitted and answers «ЗАДАЧА U<n> НАПИСАНА · файлы: …».
   **With no parent** (a terminal): this session writes them itself; the host asks the user for the write.
2. It is then a returned unit like any other — Step 5: the checks, the review of its grade, the commit with its trailer,
   made here. A review fix goes back the same way.
3. A write the host refuses in the parent too is the user's to settle: say which file and why, and wait. Never look for
   another way to write it — a shell redirect, a copied file, a changed setting.
