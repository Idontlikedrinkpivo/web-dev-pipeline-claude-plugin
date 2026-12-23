# A fix after a commit, a decision changed during the run

Read by `work` when either happens, before the next dispatch: a Low-batch or final-review verdict asks for a fix
on a committed unit, or the user answers a stop, changes their mind, or a fact overrules a document. A small request
that changes no decision («поправь текст на кнопке») is neither: it is written down and becomes a unit of the plan
(`references/chat-change.md` → While a run is in progress), by the last section here.

## A fix after a commit

**A fix after a commit** — from a Low batch review or from the final review —
is a new commit on top, never a rewrite of history. It goes to the executor
the verdict names (`mechanical-worker` for a mechanical finding, the unit's
own implementer for `RETURN_TO_EXECUTOR` / `RETURN_TO_UNIT` — a new dispatch, the
unit is committed and its executor done; a fresh one a tier up, with the last attempt's report, when the review —
the final one too — gave a signal or a re-review finds the finding not resolved; a `mechanical-worker`'s fix that did not land goes to the
unit's own executor first), passes your
Step 5.3 checks, and has one review per round — a Low-batch fix
`code-review-unit` over the whole returned unit, its commit plus every fix, since an error
between the old code and the fix shows in neither alone (a mechanical one your own check); a
final-review fix `code-review-full`'s re-review; never both. A `REOPENED F<n>` there is a stop, not one more fix
(`pipeline` → `references/convergence.md` → When to stop, 1). It carries the trailer of the unit it fixes
(`Plan-Unit: <version>/U<n>`); a fix that spans units carries
`Plan-Unit: <version>/review-fix-<n>`. List every such commit in the
run report, so `code-review-full` counts it as mapped.

## A decision changed during the run

**A decision changed during the run** — the user answers a stop, changes
their mind («давай по-другому»), or a fact overrules a document. Before
the next dispatch, follow `pipeline` → `references/decision-changes.md`:
a line under «Изменённые решения», every document that states the old
decision fixed through its writer, one commit with no version change and the
trailer `Plan-Unit: <version>/decision-<n>`, so `code-review-full` maps it.
Later packets carry it as `CHANGED DECISIONS`; a committed unit built on
the old decision gets a follow-up commit, as in **A fix after a commit**;
a change that needs a new unit goes by the section below. A run
that leaves a changed decision only in code has failed this step.

## A decision that needs a new unit

The decision is made and in its documents, but no unit of the plan builds it. `work` never writes the plan, and a unit
invented here would reach an executor with no grade and no review, so the open plan takes it through `plan`. It is the
user's decision already: nobody asks again whether to do it. Small requests from the chat take the same steps, all that
`resume.md` holds in one pass: with no changed decision, «просьбы: «<слова>»» stands where a message or the stop point
names the decision and the documents.

1. **Finish what is out.** The dispatches in flight return and are committed; no new one goes out — `plan.md` is about to
   change, and the readiness gate would refuse the next unit anyway.
2. **Write the stop point** in `resume.md`: «следующий шаг — план: новая задача по решению «<было> → <стало>», документы
   <commit>», commit it with the reports (`pipeline` → `references/service-version.md` → The iteration's files in
   git) and send the branch (`pipeline/scripts/push_branch.py`; no network — it says so, go on). Until the plan has the
   unit nothing else on disk says it is missing, and a run picked up here, or on another machine, would finish without it.
3. **The plan takes it.**
   - One session runs the iteration: run `plan` `MODE increment` here (`plan/references/modes.md` → An open plan takes new
     units); it runs `plan-review` over the new and changed units, or over the whole plan when its last review had not passed on the
     text they joined.
   - Under a parent session: send it «ИСПРАВИТЬ · разработка · решение: <было> → <стало> · документы: <commit> · жду» and
     end the turn. The parent returns the plan's session to work and answers «ИСПРАВЛЕНИЯ · задачи: <U-ids> · продолжай»
     — the same path a check's findings take (`pipeline` → `references/parent-session.md` → Checks, the close, the state: the parent's side).
4. **Go on.** `plan_state.py` shows the new units in `todo`; add their rows to the progress file and its count, refresh
   `resume.md`, tell the user in one line what joined («План дополнен: U12 — отмена брони, всего 14»), and dispatch.
