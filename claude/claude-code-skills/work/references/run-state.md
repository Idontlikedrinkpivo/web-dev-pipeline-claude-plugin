# Run state besides the commits — the run report, the resume note, the task list, the progress line

Read by `work` at Step 1, and again after every compaction: what the run keeps besides its unit commits, where
each lives, and when each is written. Where the run stands is still read from git (`plan_state.py`); these hold
what the unit commits cannot — who is dispatched now, what was decided, and what the user sees.

**The run report** (`references/run-report.md`) is `documentation/plans/<version>/run-report.md`, in git with
the rest of `plans/`: a run handed to another machine lost it while it sat outside the tree, and with it the
executors' `DECISIONS` (the `FROM DEPENDENCIES` of later units), «В работе», «Low-партии», BASE and the
cross-unit watch. It is written with Edit — it is not a progress file, so the guard's progress-file rule does not
touch it — and committed only in the reports commit («chore: отчёты итерации <version>», the command
`pipeline/scripts/push_branch.py` prints) with the rest of `plans/<version>/` at every stop and at the close, and the resume note alone when a request from the chat is written into it (`pipeline` → `references/service-version.md` → The iteration's files in
git), and by a chat change with its line (`references/chat-change.md`, step 6), never by a unit's commit: a unit stages only its own files, so the plan stays byte-identical and no
unit's `Файлы` grows. So does the history of a unit's review rounds, `U<n>-returned.md` beside it (`references/fix-rounds.md`). The agents' details files (`U<n>-r<k>-details.md`, reviews, logs, diffs) stay in
`$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/`, outside git. A second run
in the iteration adds its own section under its own BASE. Append to it after every commit and read it back
after a compaction. A run started before this rule has its report in `pipeline-work/<version>-run.md`: at the
first stop after the update the session moves it into `plans/` — copy it, then delete the old file (`git mv`
cannot reach outside the tree). Its «В работе» line
lists each unit in flight — `U7 → impl-medium (задача <id>)` — from its
dispatch to its commit, with «вернулся, ревью» once the executor has answered
(`references/run-report.md`). After a compaction a unit without that mark is
still running: wait for its result, or confirm its task ended. One with the mark goes on from its review, by what is
written about the round (`U<n>-returned.md`, the note's «Сейчас»):

- the round's verdict is recorded — carry it out, once: first see whether the commit or the dispatch of the fix it asks for is already
  there (`git log`, «круг <k>» in «В работе»);
- no verdict — a reviewer of this chat still at work is waited for; otherwise that round's review is run again, whole and under the
  same number: half a review heard by a lost session is not one, and nothing was sent back by it.

Neither goes to a second executor as if new; in another chat than the one that led the run, `pipeline` →
`references/pause-and-resume.md` → Picking up says how to tell what the executor left. Its «Low-партии» line — which
Low units a batch review already covered — is read with «В работе» after a
compaction: the next batch takes exactly the committed Low
units not listed there — `plan_state.py` names them, `low-unreviewed` — none skipped, none reviewed twice. A report started by plugin
1.2.318 may hold an «Очередь из чата» line: move its requests to the resume note.

**The resume note.** On start read `documentation/plans/<version>/resume.md`
when a run left one (`pipeline` → `references/pause-and-resume.md` → Picking
up). Then, with a note or without, before anything is raised: `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/leftovers.py" . --stage=work --remove`
removes what a broken-off run left (`pipeline` → `references/handover-check.md` → The stage's leftovers). Refresh it at each step of a unit (`references/run-hygiene.md` → Context) and at every stop, keeping its «Просьбы из чата, ещё не в плане» until the plan has them
(`references/chat-change.md` → While a run is in progress), and delete it when the run
closes (Step 7): a note left behind sends the next session after a run that
is over.

**The task list** has one task per unit in scope, named from the unit's goal
with the U-id appended (`Add order aggregate (U3)`). Do not edit the plan
document — progress lives in commits, the task list, and the progress file.

**The progress file and its line.** Create — on a resumed run, rebuild from
git — `documentation/plans/<version>/progress.md` per
`references/progress-file.md`; no unit's commit carries it — the reports commit before `push_branch.py` does, at the run's stops and close (`pipeline` →
`references/service-version.md` → The iteration's files in git). The chat gets it only as **the progress line**: with the file's
count set from `plan_state.py`, run

```bash
python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/progress_link.py" documentation/plans/<version>/progress.md
```

(add `--desktop` when this session has the built-in browser) and paste the
one line it prints, as printed — never a link written by hand. Post it before
the first dispatch, and again after a resume or a compaction before the next
one: a run started without it is invisible until its first commit. Post it
after every Step 5 commit, every stop and every fix of the final review, and
as the run's last message, so a user who closed the page or stepped away
reopens it from the last message.
