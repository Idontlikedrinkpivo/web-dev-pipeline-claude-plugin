# Diagnosing a defect

Read before writing a fix for something that worked and stopped, or never worked as its document says: by the executor
of a chat fix (`chat-change.md`, step 2), and by the executor of a fix unit whose cause the plan does not name
(`plan/references/modes.md` → fix: its `Подход` starts with «Причина не установлена»). A wrong text or a missing label needs none of this: its cause is the line itself.

A fix written where the symptom shows usually hides it there and leaves the cause working for the next symptom. The order
below costs one test and a few minutes of reading, and saves that second defect.

## 1. Reproduce it with a test that fails

Write the test first: the user's steps or the report's row, at the lowest level where the defect still shows — the
function, then the operation, the browser last. Run it and read why it fails: it has to fail with the symptom that was
reported, not with a missing fixture or a wrong selector.

It does not fail → the conditions differ from the user's: the data, the order of actions, the time zone, two requests at
once, the version that runs on the stand. Vary one at a time. Still green after that — report `BLOCKED` with what was tried
and the one fact that is missing («на каком браузере», «какая запись»). A fix for a defect nobody reproduced cannot be
told from no fix.

## 2. Find the cause, not the place where it shows

Follow the wrong value back from where it is seen to where it first becomes wrong: the screen got it from the response, the
response from the query, the query from a column written in another operation. The cause is the first step whose input is
right and whose output is wrong.

- It worked before → find the commit that broke it and read what it was for. `git log -S'<a piece of the wrong line>' --
  <file>` usually names it at once. When it does not, `git bisect` does, but only in a worktree of its own: it moves `HEAD`,
  and in the shared folder other units and sessions are working on that `HEAD`.
  `git worktree add --detach "$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/bisect-<name>" HEAD`,
  copy the new test there (it is not committed yet), link the installed dependencies, run
  `git -C <that folder> bisect …` with the test, then `git worktree remove --force <that folder>`.
  `<name>` is this job's own — the unit (`U7`), `chat-<n>`, or the `fix/` branch's short name — so two executors at once do
  not take the same folder.
- State the cause in one sentence that explains the whole symptom, the odd parts too: «отмена не освобождает место, потому
  что статус меняется после подсчёта». A cause that leaves part of it unexplained is a guess — check it with something
  that would come out differently if it were false (`pipeline` → `references/convergence.md` → Attack the premise).
- Search for the same cause elsewhere: the other callers of that function, the twin of that query. The same fix covers
  them when they are in this unit's files; the rest go into the report by path.

Fix the cause. A guard at the place where it shows (`if (!value) return`, a retry, a longer timeout) is a fix only when the
cause lies outside this code, and then the report says so.

## 3. Check the fix against what was decided

Behaviour that looks like a defect may have been decided on purpose. Before the fix goes to review, find the cause's place
in the documents: the rule in the SRS, the operation in OpenAPI, the architecture's «Решения».

- The documents say what the fix makes → go on.
- A document says what the code does now → this is not a defect but a disagreement with a decision, and the user owns it.
  Change nothing: report `BLOCKED` with the decision quoted, its id and what the user asked for. The session asks, and the
  answer is a changed decision (`pipeline` → `references/decision-changes.md`).
- The documents are silent → the smallest fix the user's words settle; a choice between behaviours is a question too.

## 4. Three failed attempts — question the decision

An attempt is a cause stated, a fix made for it, and the test still red (or another one now red because of it). Undo each
failed attempt before the next: leftovers of a wrong idea are the next defect. Undo it by editing back the lines this
attempt changed, and keep the failing test. No `git checkout`, `reset`, `stash` or `clean`: none of it is committed, so they
would also take the uncommitted work of others in the same files. After the second one, check the premise both
shared (convergence.md, as above).

After the third, stop. Three different causes that all looked right mean the trouble is not in a line but in what the code
is built on: two parts own the same state, a step has no place in the flow, a limit the design never allowed for. A fourth
patch would make it harder to see. Report `BLOCKED` with the failing test, the three causes and what disproved each, and
the decision they all rest on, named by its document and section. The session takes that decision to the user; what the
user changes lands in its document first, and then the code.

## In the report

One line, beside the test: «Причина: <one sentence> · воспроизводит: <test> · так же устроено: <paths or «нет»>».
