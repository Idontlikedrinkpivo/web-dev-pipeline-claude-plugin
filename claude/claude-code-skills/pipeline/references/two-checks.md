# The two checks after the code

Read at the close of `work`, by the UI acceptance run and the security audit, and by the parent session while either is under
way. It holds for an iteration of the new order that has a plan; one of the old order runs them one after the other
(`references/old-order.md`), and a small iteration or a hotfix by its own rules.

The acceptance looks at the running application, the audit reads the code: neither waits for the other's result. Run one
after the other, each brought its own fix plan, with its review, its run and a check of the fixes. So they open together, and
everything they find goes into **one fix plan**.

Where each stands is in its report and in git, never in a session's memory. `python3
"${CLAUDE_SKILL_DIR}/../pipeline/scripts/after_work.py" .` reads it and names the next step; `where_am_i.py` prints the same.
For that each report carries two lines: `Verdict: … · коммит <sha>` — the code that was checked — and, once the user
has answered what to fix, right under it `Исправить: TC-3, TC-12` (`F2`), or `Исправить: нет — <причина>`. The rows stand there
by their numbers, also when the answer was «всё»: the script looks each number up in the plan and in git. Commit the report with
that answer at once.

## Starting

`work` asks one question for both — «Проверить приложение и безопасность?» (`references/transition-texts.md` → Checks). It
is a stage the user can refuse, so it is asked whichever way transitions are; with the user away the two standing answers decide.
What was not chosen is recorded as refused (`SKILL.md` → Asking before a transition). A check refused after it had started is
stopped first: it removes what it raised and its note, so that no later session takes the note for work to go on with. One check only — its own question: the
product has no screens, the other was refused or is done, or there is no test stand: then «Тестового стенда нет…» settles the acceptance, and «Проверить безопасность?»
follows it.

- **Under a parent session** the report names both stages, and the parent sends «начинай» to both in the same turn. Their
  sessions are open since the iteration's start, so nothing needs a click.
- **In one session** they go one after the other: the acceptance, then the audit, with no question between — the one answer
  covered both. Say the result of the first in a line and go on; what to fix is asked after the second, the acceptance's rows
  first, one question per message. Then the user decides once, knowing everything.

## One build for both

What is checked is what the customer gets: the acceptance's stand runs **the candidate** — the images `work` built at its close
for the server's architecture —, the audit's scan is the scan of the same images, and the kit packs them without building again
(`deploy-topology` → `references/images.md` → The candidate). Each check starts with `python3 scripts/candidate.py fresh`; not
fresh, or the images are not on this machine → `make build-candidate` first. The two may start together, and one build is enough:
the acceptance builds, the audit reads code meanwhile. Each report names the build under the verdict, by the line
`candidate.py line` prints: `Сборка: 1.4.0-20261004-0936 · linux/amd64 · backend sha256:… · frontend sha256:…`. The kit compares
its images with these lines. No script, no Docker → the line is «Сборка: кандидата нет — <причина>».

## Side by side

- **The stand is the acceptance's while it runs.** The scanners and the auditors only read files, so the audit starts at once
  and does not touch the stand. What sends requests to it — proving a finding, Shannon — changes the data the browser tests
  count on, and waits: `after_work.py . stand --wait` in the background. Exit 0 — the acceptance ended or the user refused it: go on.
  Exit 2 — it should be running and is silent, or was stopped. The script judges by the time in the report and its last commit,
  which another machine sees too; a long case can be silent as well, so look at its session and processes first. Really
  standing → «Тесты в браузере стоят уже <N> минут… Ждать их?» (`references/transition-texts.md` → Checks). A — it goes on from its
  `resume.md`. B — it stops for good (below) with `Verdict: остановлен — её не ждём`, which frees the stand. Under a parent session that session is reached through the parent: «ПРИЁМКА СТОИТ · пользователь: «<слова>» · жду».
- **The code does not change until both have ended**: a fix under a running check makes half of its results about other code.
  The user wants a fix now → their word decides. The other check stops for good with `Verdict: остановлен до
  исправлений`, and the plan does not wait for it. Under a parent session only the
  parent can stop it, so the check that heard the words reports «ИСПРАВИТЬ СЕЙЧАС · …» (`references/parent-session.md` → Checks,
  the close, the state). In one session nothing has to be stopped: the second check simply starts after the fixes.
- **Stopped for good** means, in this order: what it raised is removed, the verdict line says so, its resume note is deleted — a note
  would make the next session go on from the middle — and the report is committed. It starts over when the other check and the
  fixes are through: a whole run on the code as it is then, its first act the verdict line «идёт …». It is not a refusal, so the
  version does not close on it: it is finished, or the summary names the refusal. An ordinary «стоп» is a pause and keeps the note.
- **Each keeps its own note**: the acceptance `resume.md`, the audit `resume-audit.md`.
- **Each removes only what it raised**, by the one call (`handover-check.md` → The stage's leftovers). `leftovers.py . --stage=<ui |
  audit> --remove` knows the other's by its label and by «Запущено» of the other's note, leaves them and names them in its last line; what
  nobody wrote down stays too while the other runs («владелец не подтверждён»). So each writes down at once what it raises. The main
  test stand stays up for both and goes off at the iteration's close.

## One fix plan

1. **Each check asks about its own rows**: it holds the evidence, and the audit's answer may be an accepted risk, which is not a
   fix. In its own session it asks as soon as it ends; in one session for both, only after the second (Starting). So two questions at most, and none from a check that found nothing. While the other runs, add the
   line «Принято. Исправлять начнём, когда закончится <аудит безопасности | проверка приложения>…» from the texts.
2. **The plan starts when both have ended** — passed, refused, or with the rows chosen. However grave the finding, it waits: nothing
   ships meanwhile, the kit comes after. A live secret in the code is the exception — tell the user to revoke it at once.
3. `plan` `MODE fix` takes the rows of both reports. One cause behind a case and a finding is one unit citing both, at least Mid.
   Small defects of the acceptance may go as hotfixes as ever; rows of the audit never do, nor a defect that shares its cause with one.
4. **After the run both look again**, a check that found nothing too: it saw the code before the fixes. The run ended with a new
   candidate, and it is what they look at. Each decides for its own
   report what changed since its `коммит`. Any change of the code counts, with a unit's mark or without: `after_work.py` compares the
   files, since a fix nobody marked changes the program as well. Documents alone touch nothing (a changed test case counts for the acceptance: it has not been run); the API contract, the
   migrations and the `*.md` among the code do count, the program is built from them (`after_work.py` tells them apart) — the acceptance by `affected_cases.py`, the audit by the operations, queries,
   settings and dependencies in the diff, with the scanners again. Nothing touched → no run: the verdict line gets the new commit
   and «затронутого нет». The line «Сборка:» is rewritten in both cases. Either way the report says what was looked at again, so that the verdict can be checked: the acceptance by its
   section of the re-run, the audit by its line «Перепроверено после исправлений: …». Tell the user in a line that it goes on
   (`references/transition-texts.md` → Checks). No question: «исправь и проверь ещё раз» was the answer. New findings → step 1 again
   (`references/convergence.md`). A refused check stays refused. The user does not want a check to look again → its own row of the
   summary, «UI-тесты» or «Безопасность», says «без перепроверки — <причина>», and the close accepts it for this version. A small
   iteration is compared at the close the same way: whatever way a version was made, what goes out is what was checked.

Both can end at the same minute, so each writes and commits its own verdict first and only then reads the other's report. The
check that ends last, with nothing left to fix, asks about the kit; the other closes with «ждёт: релиз после <…>» and one
line. Before the kit `after_work.py` names no open point, or the user chose to build anyway — «Проверки не закончены: … Закончить их до сборки?»
(`references/transition-texts.md` → Checks).
