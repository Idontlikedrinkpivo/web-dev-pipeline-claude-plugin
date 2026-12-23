# Where am I

Read when the user asks «где я», «что дальше», «на чём остановились» with no
stage just closed in this sitting, in a fresh session, after a compaction,
and when `continue` runs. Memory of an earlier session is not evidence; the
files on disk and git are.

## Read the state

Run `python3 "<pipeline skill folder>/scripts/where_am_i.py"` from the
project's root and answer from its output. It prints, in this order:

1. **The branch** and whether the tree has uncommitted changes.
2. **The iterations.** The open one (`plans/<version>/` with no
   `summary.md`) and the closed ones. **Two open** — the first thing to do
   is one question: which iteration is current; nothing is stamped or
   committed before the answer. When the older one still has work and the
   newer one is under way in this folder, offer to finish the older one in a
   worktree of its own (`work` → `references/run-hygiene.md` → Finishing an
   older iteration) — never by switching this folder's branch back and forth. **No `plans/`** (a clone still on `main`,
   a project before its first iteration, or one whose files were never pushed): the tags `v<version>` name the
   closed iterations and the `Plan-Unit:` trailers since the last tag the
   units already landed; what stages 12–16 left is in the folder on the iteration branch (below); none there
   either → unknown, say so rather than guessing. **An iteration branch the script names** («Итерация … открыта по
   ветке») is the open iteration — a fresh clone, work another person pushed, or this folder standing on another
   branch — and no version number is asked. The script reads that branch itself, from a temporary copy or from the
   folder where it is checked out, and prints its state under that line: answer from that part. A question about the
   state switches nothing — the user's folder may hold work of its own. The printed `open_iteration.py` command runs
   when the answer is to go on with the iteration; its exit 2 about changes not committed here is a question to ask in
   plain words (`references/question-format.md`), without the flag and the git words. «Состояние ветки не прочитано» — what is printed below belongs to this folder's branch: say that the
   iteration's readiness was not read, and offer no stage from it. **«Закрытие итерации … не доведено»** — its
   close did not come to the tag, so the next iteration has nothing to compare itself with: the close stopped on this
   machine, or the last closed version has a summary and no tag here nor on `origin` — its session ended before the
   command, or a colleague's did. «Не проверено» in the line means the server was silent: the tag may be there. Run the
   command of the line once, before anything else: it works from any branch, leaves this folder as it is, takes the tag
   from `origin` when it is there and places none on a version closed on another machine — it names whom to ask, and
   that is one line to the user. «Рано» names the steps of the close still missing: finish them (`SKILL.md` → End of the pipeline). A conflict
   or a broken document it reports is settled as at the close (`SKILL.md` → Commit each document), a question it prints
   (others' code under the closed commit, the commit gone from the branch, the branch merged and deleted) is asked as printed, one question. Still not sent — say
   so in one line and go on to the next point, offering the two ways out, each on the user's yes: the tag on this
   machine alone (the same command with `--local`), or no tag for this version at all (`--forget` — the refusal is written
   down, and no session on any machine names it again). Two refusals of the command are guesses that can be wrong, and then a hand does it. «Закрывали
   не на этой машине» is read from the branch's reflog, which a new clone or 90 days erase: when the user says they
   closed it themselves and have no tag elsewhere, place it with `git tag v<version> <the commit of the close>`. «Ставит
   другой запуск» is read from a process number, which may by now belong to another program: when no such run exists,
   `git worktree remove --force` the `dev-pipeline-tag-…` folder that `git worktree list` shows. **None open** — the
   script names `references/entry.md`: what comes next depends on what the user wants, not on the chain (below, The answer).
   **«Найдено после выпуска»** — rows of `plans/after-release.md`, written while no version was open
   (`references/project-memory.md`). With none open they are an open point, and the line about them goes after
   «Что делаем дальше?», whose own text stays as it is (the same reference); with one open the line only says how many it
   did not take.
   **«Служебные файлы плагина — прежнего вида»** — an earlier plugin wrote them. The parent or the only session runs the printed
   command before the next step, without a question: only the plugin's own notes change, in a commit apart, and the line it
   gives for the chat is said as it stands. The order of the stages may be another one after it: run the script again and answer
   from that. «Привести их сейчас нельзя: …» — go on with the work and run it in the nearest pause, when what the line names is
   settled. A nested session never runs it: two chats would commit at once.
3. **A resume note** — `resume.md` (`work`, the UI test run) or `resume-audit.md` (the security audit) in the open
   folder means a long run stopped mid-way, or goes on in another session now; both can be there. Read it
   before anything else and check its claims against git, the tree and
   `docker ps` (`references/pause-and-resume.md` → Picking up); the answer
   is to continue that run from its «Следующий шаг». Two lines under it come first. «Возможно, ещё идёт в другом окне» —
   somebody else wrote there less than half an hour ago: settle whose run it is (the same place) before you offer to go on.
   «Записка старше коммита <sha>» — the session ended between a commit and the note: read that commit and those before it
   against «Сейчас» and «Следующий шаг», bring the note up to date, and only then go on.
4. **Progress files with unfinished rows** — a stage that stopped half
   way (`⏳ ждёт`, `🔄 в работе`, `🔍`, `🔁`, `⛔` rows). A half-done
   stage is not a done one, even when its document exists. Give its line
   with `scripts/progress_link.py` when you name it.
5. **The documents in chain order**, each with its version and gates:
   - business requirements: `grilled:`, else the state its commit names
     («docs: бизнес-требования · допрос: пропущен»); a document `updated:`
     after it was grilled has an unrun grill for its current text;
   - the SRS: its last close commit (empty when nothing was stamped —
     `doc-versioning` → `references/version-birth.md`, step 2) names both
     gates — `прошёл`,
     `пропущен` (the user chose to skip: not offered again), or
     `не запускался` (the session stopped before the question was
     answered: offer it). Commits or uncommitted edits after the stamp are
     named; a grill on them has not run;
   - every other document with a `doc-review` gate: `reviewed:`
     (`info.x-reviewed` on OpenAPI), else the state its stage's close
     commit names (`· review: пропущен`); neither — skipped or never run,
     the files cannot tell, so offer it rather than assume either;
   - **pins**: a pin behind its source with a «ломает» row after it is
     **stale** — that stage comes back first (`doc-versioning` →
     Staleness and cascade); behind by «добавляет» only is for the document set check,
     not a stale stage; «уточняет» only — the next stamp refreshes it;
   - **«написан в итерации …, этап не закрыт»** — the document was
     committed on this iteration's branch and its stage has no close
     commit after it (a new document carries the version from its writer,
     so the close commit, not the number, closes it): its stage stopped
     after the writer (`SKILL.md` → Commit each
     document as soon as it is written), here or on another person's
     machine. That stage is open and resumes: the documents of its set not
     written yet (the architecture's scenarios per area, a screen spec per
     frame), then its gates, then its stamp. A document already committed
     is not written again, and its old pins are refreshed by that stamp,
     not by a rewrite.
6. **The open iteration's checks**: the document-set check (its verdict,
   and whether any file of the set changed after it — then that stage has
   not run for the current set; lines a hotfix changed do not count — the script knows them by the commit's trailer and says
   «повтор не нужен»), the plan and `plan-review` (verdict, and
   «план изменён после проверки» when the plan changed since — `plan`
   runs the review again before `work`), the units with `Plan-Unit:` on
   the branch, the UI run's and the audit's verdicts (`DEFECTS` / `FIX` —
   a fix plan, `plan` MODE fix; under a parent session `subsessions.py … fix`,
   `references/parent-session.md`). In an iteration with a plan the two go together, and the script reads both
   reports and the commits after them: which check can start now, whose findings wait for the user's choice or for the
   other check, which one has to look again after the fixes (`references/two-checks.md`). No `plan.md` but a `Plan-Unit: <version>/chat-<n>` commit on the branch (or the
   summary's «Малая итерация» row) is a small iteration (`SKILL.md` → A small iteration): its open point is the
   close, not the document set check or `plan` — the plan was skipped on purpose. «отказ от этапа <n>» is a stage the user refused in
   this iteration (`SKILL.md` → Asking before a transition): pass over it to the next one in the chain. «Больше не действует» — the stage was built after all: remove its line. «Пропущено
   раньше» — the documents check ran before the stands or CI: offer them before the next stage, with the same questions.
7. **«Открытые вопросы по адресатам»** — every document's `open-questions.md` counted by its class, the addressee
   (`doc-versioning` → Открытые вопросы; `open_questions.py --pending`), because no stage reads another
   document's question file by itself. Each addressee stage still ahead of the chain's position, or open now, adds
   the open point «вопросы для этапа «<этап>»: N — решить на нём» right before that stage's own point, and
   «Блокирует старт» one before every staged point: the answer names the stage with the questions it settles, and
   a blocking question is answered before the next stage starts. A question for a stage already closed is not an
   open point here — `docs-consistency` returns it to that stage.
8. **«!! порядок этапов … записан для X, а такой версии в проекте нет»** — settle that first: the iteration was probably renamed
   and its answers kept the former number, so they are not read. **«Переходы между этапами»** — how the user chose to be asked at a close (`SKILL.md` → Asking before a transition), or
   that nobody chose yet. **«Готовность этапов»** — the stages up to the document set check by readiness (`references/next-stage.md`): which can start now (inputs
   committed and closed — `references/next-stage.md` → Read the state), which wait for what, which a nested
   session holds (`sessions.md`; «Подсессии: списка здесь нет» above it — none was opened yet, or
   they were on another machine: `references/parent-session.md` → No list), which are begun but not committed or not closed. The offer at a close is built from it; a stage
   the product does not have is left out by the record `"capabilities"`, with its reason; «!! запись устарела» or «не прочитана» about it is
   settled first. With no record the script tells only of the screens, by the SRS's browsers row or a trace of the design branch, else its
   line sends the reader to the SRS (`references/next-stage.md`).
9. **Open points in order** — the list the answer is built from.

## The answer

The earliest unfinished point wins: a stopped run (resume note, then an
unfinished progress file), else a stage left open after its writer
(«этап не закрыт»), else a stale document's stage, else what «Готовность
этапов» says can start now — several at once are each an option, together
allowed; a stage a nested session holds is named, not offered
(`references/next-stage.md`; the design branch's state is the frames
register, `ui/screen-specs/` and `ui/test-cases/`, read from `origin` when
other people work on the branch — `references/team.md`; both branches as
options when both are open — equal ones, with no «(рекомендую)» between
them unless the user said whose session this is: which branch is theirs is
not in the files, and a guess from a git name or a habit sends the
designer to the API; one line says so. Their shape: one option per
branch's next stage, tagged «[Экраны]» / «[Проектирование]», then the earliest
unrun gate, then «Остановиться»; several letters run both branches in this
session), else the document set check, with the unrun gates as
options. An unrun gate may have been skipped on purpose: list the unrun
gates in one line and offer the earliest as an option, never as the only
way forward.

**No iteration is open and no point is left**, or only the list of what was found after the release — a new one is not offered by its first stage: `references/entry.md` →
«Где я» with no open iteration says what to check on a `fix/` branch and what to ask, and An empty project what to say
where nothing exists yet.

**The order after the SRS and the screens check.** When the iteration's
order was asked (`references/branch-order.md`), the script prints «порядок
после SRS: …» and, beside the mockups, «сверка экранов со спецификацией: …»
— not run, its verdict, or «после неё изменены: …». Mockups done and not
checked, or a check gone stale, is an open point: the look and the check
(`ui-design` → `references/after-frames.md`) come before the stages
«Готовность этапов» shows waiting for them. An iteration with no order
line gets none of this.

Ask it as one transition — in an iteration with questions only at forks and stops too: the work stood still, and what the
user wants may have changed since — per `pipeline` → "Asking before a transition"
(the text from `references/transition-texts.md`; what the files show —
a stale document, a run stopped mid-way — is one plain line before the
question). Do not list every remaining stage.

Example — a fresh session, the user asks «что дальше?»; the script printed
(shortened):

```text
Ветка: iteration/1.3.0 · незакоммичено: ничего
Итерации: открыта 1.3.0; закрыты 1.2.0
Документы:
  1. бизнес-требования: допрос 2026-05-02
  2. SRS: 1.3.0 · допрос: прошёл · ревью: прошёл
  3. схема БД: 1.2.0 · ревью: 2026-05-06 · устарел: srs.md@1.2.0, сейчас 1.3.0 — ломает: BR-3: бронь не дольше 4 часов
  4. API (OpenAPI): нет
Открытые пункты (по порядку):
  - устарел документ «схема БД» — этап 3 обновляет его по журналу источника
```

The answer:

```text
В новой версии спецификации бронь не длиннее 4 часов, а база данных
построена по прошлой версии.

**Обновляем базу данных?**

  A. Да.
  B. Остановиться.
```
