# What is asked → which route

Read when a request arrives that names no stage — «поправь…», «добавь…», «хочу приложение…» — before the first step on
it, and when «где я» finds no open iteration. The route decides how much of the pipeline the request passes: too long a
one spends a plan and four reviews on a label, too short a one builds a screen no requirement describes.

| What is asked | Route | Where it is confirmed |
|---|---|---|
| a small change of what is already there, with nothing to choose about how: a text, a field's check, a wrong number | **hotfix** — the lines in the documents, an executor, one review, the tests, a commit | «Как вносим правку»: `work` → `references/chat-change.md` → The question |
| one or two such changes in a version already released, to go out under a number of their own | **a small iteration** — the hotfix steps inside an iteration with the next PATCH (`SKILL.md` → A small iteration) | the same question: the release is one of its options |
| a behaviour the documents already describe, whose way of working the code does not have yet | **a plan unit** — the plan, its review, the code; the documents stay as they are | an iteration is open: one line, no question; none is open: the question about the version's number, the reason above its options — `chat-change.md` → A mechanism the code lacks |
| a new function, screen, operation or role; a change of saved data; anything else with no sign of a hotfix | **an increment** — only the stages the change touches (`SKILL.md` → Increments), the SRS first | the increment's question: `chat-change.md` → Size it first |
| a new product | **the full route** — every stage the product needs, from the business requirements | the question about the first version's number, with the route named above its options: `references/transition-texts.md` → A small change, a new product, no work under way |

**Look, then name the route.** Whether a change is small is seen in the documents and the code, not in the words: the
signs of a hotfix, and what is never one, are in `chat-change.md` → Size it first. Between two routes take the longer one
into the question as the recommendation and say what made you doubt.

**One question, and it is the one the route asks anyway.** The last column is that question. A separate «иду путём
hotfix, верно?» before it would make the user answer twice about one thing. The user's words that name the route or the
stage («hotfix», «сделай как 2.2.1», «составь план», «сделай схему БД») are the answer already: no question, unless the
files say it is something else.

**Work is under way.**

- An iteration is open → the change goes into its branch; an increment's question also asks whether it belongs to this
  version or the next.
- A run of `work` is in progress → no hotfix and no question: a small request becomes a unit of the open plan
  (`chat-change.md` → While a run is in progress).
- The defect is in a version already released, and people meet it there → every time one question, during a run too: fix it in
  the open version, or put out a patch now (`chat-change.md` → A defect in the released version).
- Under a parent session the parent sizes the request and asks; the session that does the work gets the answer
  (`references/parent-session.md` → The parent).

**Not now.** The user names something and does not want it done at once, with no iteration open — or «Что делаем дальше?»
brings several things and one is chosen → the rest goes into `documentation/plans/after-release.md`, with one line to the user
(`references/project-memory.md` → Found after the release). The next version starts from that list.

**«Где я» with no open iteration.** On a branch `fix/<name>` a hotfix may stand half done: `work/scripts/plan_state.py
<project folder>` shows its commits, and a documents' commit that ends «код следующим коммитом» with none after it means
the code is still to be written — go on from there. Otherwise nothing is under way and no stage comes next by itself: say
which version is closed, what waits in `after-release.md` when the script names it, and ask what to do next, with the text from `transition-texts.md`; waiting rows add their own line after
it (`references/project-memory.md` → Found after the release). What the user then names is
sized by the table.

**An empty project.** The script found neither documents nor versions, so «Что делаем дальше?» does not fit: nothing is
closed and there is nothing to fix.

- No code either → a new product, the last row of the table: «Проект пустой: ни документов, ни кода. Расскажите, что
  хотите сделать, — с этого начнём требования.» The answer goes to `brainstorm`.
- There is code → it was built without this pipeline: what the user asks for is sized by the table, and
  `work/references/chat-change.md` → The increment says how a project without documents gets them.
