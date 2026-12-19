# A change asked in chat

Read when the user asks in the chat for a change to code the pipeline built — «сделай поле необязательным»,
«убери предупреждение», «поправь текст на кнопке». With no run of `work` in progress, or after it closed: Size it
first, then Steps. In the middle of a run: Size it first, then While a run is in progress.

Such a change is still code on the iteration's branch, and the user will ship it with the rest. Without this
procedure it went from the executor straight into a commit and a push, with no review and no tests, four times in
one evening (ai-initiatives, 2026-10-06), until the user dictated the order themselves: review, then the tests on
the branch, then the merge. A unit of a plan gets that order from `work`; a change asked in chat gets the same
order, sized down.

## Size it first

| The change | Route |
|---|---|
| Small and settled: one screen element, a text, a validation rule, a field made optional, a log line — the documents already say it, or the user's words settle it and no document says otherwise | this procedure |
| It contradicts a document (SRS, OpenAPI, schema, architecture, screen spec) | `pipeline` → `references/decision-changes.md` first — the document fixed and committed — then this procedure |
| A whole screen whose ТЗ is ready («сверстай экран S-3») | a plan unit, not a chat change: the open plan has it → `work` with the scope narrowed to that unit and the undone units it waits for; no plan or no such unit → `plan` (`increment`), then `work` |
| Larger: a new screen or operation, a change across areas, a migration over live rows, a new dependency | an increment: the documents first — below |

**The increment.** A screen or an operation no document describes has nothing for `plan` to cut and nothing for a
review to check against, so it starts where the chain does: the SRS (`srs-writer`; `brainstorm` when the wish itself is
still unclear) → the documents its downstream verdict names (`pipeline` → SKILL.md → Increments) → `plan` → `work`. Say it
in one line and ask one question, the version in it — there is nothing to decide about the screen itself yet: who sees it,
its limits and its look are the questions of the stages that write them, and asked here they stop the user before they
have agreed to the route at all. The form of every question here — title line, options, recommendation — is
`pipeline/references/question-format.md`. The wording:

- no iteration is open — «Экрана настроек в требованиях нет: сначала опишем его в SRS, затем макет, API и план. Это будет
  новая версия 1.3.0. Начинаем?»
- an iteration is open — «Экрана настроек в требованиях нет: сначала опишем его в SRS, затем макет, API и план. Когда его
  делать?» with the answers: **а)** в этой версии, 1.2.0 — она выйдет позже; **б)** в следующей — 1.2.0 закончим как
  есть; **в)** пока не делать; recommend «б» once the code of this version is being written, «а» before that.

In this version, after its plan exists, its units join that plan (`plan/references/modes.md` → An open plan takes new units). A project with
no documents at all: `upgrade-docs` writes them from the code, or `plan` works from the code alone
(`plan/references/modes.md` → Brownfield without documents) — the user's choice.

A small screen change needs no screen spec: in a project whose screens predate screen specs, the current screen
and the user's words are the spec for a change this size. A new screen still needs one.

## Steps

1. **Branch.** `git fetch --tags` first when there is a remote; no network — go on, and say the state is as of the last
   fetch.
   - **An iteration is open** → its `iteration/<version>`.
   - **None is open** → `python3 <SKILLS ROOT>/work/scripts/plan_state.py <project folder>` prints `start`, what the branch
     is cut from; then `git switch --no-track -c fix/<short-name> <start>`.
     - `origin/main` (or `main`, `master` — as the project has it): the last version is merged. The user merges the fix, as
       an iteration.
     - the tag `v<version>`: that version is closed and not merged yet. The main branch lacks its code, so a fix from there
       would repair the version before; a commit on the closed `iteration/<version>` would put code after its summary and
       tag, where no document mentions it. Tell the user what the branch holds: merging it brings the version and the fix
       together.
     - `unknown`: git cannot tell a squash merge with later edits from a version that never came in, and a guess either way
       cuts the branch without somebody's code. Ask (`pipeline/references/question-format.md`), with the names the line gives: «По git не видно, слита ли версия 1.1.0
       в main, а от этого зависит, с какого кода начинать правку. Версия 1.1.0 уже слита в main?» Yes → from the main
       branch; no → from the tag.

   **A released version's behaviour** — the tag is there, or the operators have the kit: a fix that changes what it does
   takes a new number (`pipeline` → `references/service-version.md` → A rebuilt kit). Offer it as one question: a small
   iteration with the next PATCH (recommended when it goes to the operators), or the `fix/` branch with no release. The user
   may ask for it at once («сделай сейчас как 2.2.1», «выпусти как патч»). A small iteration: `pipeline` → SKILL.md → A
   small iteration — it opens, these steps run in it, and its close records what was skipped; over a version not merged
   yet, `open_iteration.py <new version> --base iteration/<version>`.
2. **Executor.** Write a unit spec from the user's words — a goal sentence, the files, the scenario that proves
   it («поле «Отчество» пустое → форма сохраняется, в карточке прочерк») — for a defect («работало, а теперь
   нет»), a scenario that reproduces it, so the test fails without the fix and passes with it; when a regression's
   cause is not obvious, the packet's `STACK SKILLS` gets the absolute path of `work/references/diagnose.md` (reproduce,
   the cause, the commit that broke it, the three-attempts stop) — grade it by
   `plan/references/complexity.md`, and dispatch the row `executor-catalog` names for that grade (`impl-ui` for a
   screen) with the worker packet. The session writes no code itself, as in a run.
3. **Review.** `code-review-unit` with that spec. At least one `review-medium` pass, whatever the grade: no plan
   graded this change and no batch is coming to catch it. Its verdict is honored as in a run (`work` → Step 5.4).
4. **Tests on the branch, before the commit.** The unit's own tests, then every test the change can break: the
   module's suite, and the e2e specs or UI test cases that cover the changed screen or operation (search the
   spec files and `documentation/ui/test-cases/` for the screen id, the operation, the old text). A red goes
   back to the executor, never into the commit. A suite that needs the test stand runs on it per the project's
   verify skill.
5. **Commit** the change alone with the trailer `Plan-Unit: <version>/chat-<n>` (`n` counts the iteration's chat
   changes from 1; `plan_state.py` lists the ones already made under `other`), so `code-review-full` maps it
   when it falls inside a run's range. On a `fix/` branch there is no version being built to name: the trailer is the
   branch, `Plan-Unit: fix/<short-name>`, the same on each of its commits, and `plan_state.py <project folder>` prints
   the ones already made — a session that picks the branch up sees there what is done. Stop here: the merge is the
   user's.

## While a run is in progress

A small settled request joins the run's queue, and the run does it after the unit in flight. No new session and no second
executor beside the run: two writers in one tree stage each other's files, and the run's review would not know the
change. Dropping the unit in hand for it costs that unit's round again.

1. **Write it down at once** — a line in the run report's «Очередь из чата»: `chat-<n>` (the next free number), the user's
   words. The same request again — the parent forwarded it and the user repeated it here — is the same line: answer with
   its number, and add only what is new in the words. A compaction or a stop loses what is only in the chat. Answer in one line: «Записал: <что> — сделаю после
   U7, прогон не останавливаю».
2. **Size it** by the table above. One that contradicts a document is first a changed decision
   (`references/fixes-and-decisions.md`); one that needs a new unit goes by → A decision that needs a new unit there. When a unit
   still ahead changes the same element, the words go into that unit's packet instead.
3. **Do it** after the commit of the unit in flight — in a parallel wave, once the wave is home — and before the next
   dispatch: Steps 2–5 above, on this branch. It is not a unit: the progress count does not change.
4. **Take the line off** once the request is safe somewhere else. The run's session does it, whichever way it went:

   | The request | The line goes when |
   |---|---|
   | done as a chat change | its commit with `chat-<n>` is made — the trailer keeps the record |
   | done inside a later unit | that unit is committed; until then the line reads «chat-2 — «…» → в U9», and the words go into U9's packet from this line whenever the packet is built — after a compaction too, when nothing else remembers them |
   | became a changed decision, a new unit or an increment | it is written there: a row of «Изменённые решения», the unit in `plan.md`, or the user's answer to the increment question |
   | dropped by the user | at once; the words go to «Out of scope» with «отменил пользователь» |

   The number is not reused: the next request takes the next one.

The run does not close with a line left in the queue. Under a parent session the request usually comes to the parent: it
sends the words to the run's session — «ПРАВКА ИЗ ЧАТА · «<слова пользователя>»» — and tells the user where it went
(`pipeline` → `references/parent-session.md` → The parent).

## The report

One line in the chat, always with both checks named:

```text
Готово: поле «Отчество» необязательное · коммит `4c2d8e1` · Ревью: COMMIT (review-medium) · тесты: модуль 14 ✓, e2e S-4 3 ✓
```

A check that did not run is named in that line with the reason — «тесты: e2e не запускались — стенд не поднят» —
never left out. The change needs no push of its own: the iteration's branch carries it at the next stage close or
stop (`pipeline` → Commit each document). A `fix/` branch is outside the iteration, so the user pushes it.
