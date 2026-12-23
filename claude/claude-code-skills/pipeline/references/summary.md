# The iteration summary

Read at the end of the pipeline, or when the user asks «итог», «сводка».

`documentation/plans/<version>/summary.md`, beside the plan — one
iteration, one page, so the user judges the pipeline by numbers rather
than by impression, and sees which stage to fix when something slipped.
The session writes it from the reports already on disk; it reads no code
and dispatches nothing. A report that is missing gives a `—` cell with the
reason (stage skipped, gate skipped), never a guess. Why a check stage was refused is in `"declined"` of
`documentation/.dev-pipeline.json`, written at the refusal (`SKILL.md` → Asking before a transition): its reason goes
into the stage's row («Стенды», «CI», «UI-тесты», «Безопасность», «Релиз»), or into «Гейты» for the rest. «Без перепроверки — <причина>» is for a check whose code
changed after it and that the user did not want repeated (`references/two-checks.md` → One fix plan): `close_iteration.py` reads
these words in that check's own row, «UI-тесты» or «Безопасность», and without them does not count it. Both exceptions need the
reason: it is all that is left of the decision once the reports are removed.

The «UI-тесты» row is not optional where the product has screens (test cases or a frames register in `documentation/ui/`): the
close wants a finished acceptance or the refusal in this row, since a version once closed with neither and nothing said so.
«Нет экранов» is for a product without them, never for a version that changed none: that one is a refusal with its reason, or
in a small iteration «UI-тесты: не затронуты» in its own row.

```markdown
# Итог итерации — <version>

| Этап | Показатель | Значение | Источник |
|---|---|---|---|
| Документы | противоречий найдено до плана | 4 (P0 2, P1 2) → исправлено | docs-consistency.md |
| План | грейд · вердикт plan-review с первого раза · доработок | Mid · FIX_THEN_PROCEED · 1 (plan-lite) | plan-review.md |
| Код | юнитов · вернулось на переделку · эскалаций · исправлений грейда | 12 · 2 · 1 · 1 | run-report.md |
| Ревью | находок P0/P1 по юнитам · вердикт финального ревью | 3 · PASS | run-report.md, Full-plan review |
| UI-тесты | кейсов · прошли с первого прогона · дефектов пережило ревью; или «пропущены — <причина>», когда пользователь отказался от прогона; «нет экранов», когда проверять нечего; код изменился, а тесты не повторяли — в конце «· без перепроверки — <причина>» | 22 · 19 · 2 | test-run.md |
| Стенды | готовность · чем проверено (doctor); или «без изменений, подтверждено в <версия>»; или «не собирались — <причина>» | тестовый и разработки подняты · doctor READY | deploy-topology |
| CI | проверки · пробный прогон здесь · запуск на сервере; или «не подключался — <причина>» | backend, frontend, security · зелёный · ещё не было | ci-pipeline |
| Безопасность | вердикт · P0/P1 найдено → исправлено · риск принят; или «пропущен — <причина>», когда пользователь отказался от аудита; код изменился, а аудит не повторяли — в конце «· без перепроверки — <причина>» | FIX → PASS · 0/2 → 2 · 0 | security-audit.md |
| Релиз | папка · теги образов · размер архива; или «не собирался — <причина>», когда пользователь отказался; комплект с CRITICAL, который пользователь решил отдать, — ещё и «принятый риск — …» со сроком и сборкой (вид — под таблицей); проверки шли не на этих образах, а пользователь решил отдать — «проверки шли на другой сборке — <причина>» | release/2.3.3/ · 2.3.3-20261123-1210 · 412 МБ | deploy-topology |
| Эксплуатация | пробелов записано следующей версии, главный первым; или «новых нет», «пропущена — <причина>» | 2: журнал просмотров ПДн не ведётся; кто закрыл переговорную — только SQL | operations/open-questions.md |
| Малая итерация | что пропущено и почему | план, ревью плана, финальное ревью, мутации — одна правка из чата: <что изменили>; UI-тесты: <кейсы затронутых экранов или «не затронуты»>; полный набор не запускался | chat-change |
| Прошлый итог | обещано и взято из «Найдено после выпуска» → сделано; каждое обещание — по номеру: сделано, нет и почему, больше не нужно | 4 → 2 · О-1 сделано · О-2 нет: ждём образец файла, обещано снова · О-3 больше не нужно · Н-1 сделано | plans/2.3.2/summary.md, after-release.md |
| Гейты | пропущены: проверки этапов, сверка документов, инструкция для поддержки — каждая с причиной | grill-me (S-13, маленькая правка); инструкция для поддержки — пользователь отказался | отчёты этапов |
| Цена | чатов · кругов исправлений после проверок · расход по ценам API | чатов 12 · кругов исправлений 2 · ~84 $ · 2026-12-02 — 2026-12-09 · оценка: журналы только этого компьютера, закрытие версии не вошло, счёт по подписке другой | measure.py |

## Обещано следующей версии
| № | Что обещали | Где записано |
|---|---|---|
| О-1 | выгрузка остатков в файл — перенесено, О-2 из 2.3.2 | чат, 2026-11-12 |
| О-2 | печать накладной в двух экземплярах | чат, 2026-11-20 |

## Проскочившие дефекты
Заполняет пользователь, когда находит дефект после «готово».
| Дефект | Где нашли | Какой этап должен был поймать |
|---|---|---|

## Ручные вмешательства
| Что поправили руками | Документ / план / код | Почему пайплайн не справился |
|---|---|---|
```

The «Малая итерация» row is written only for a small iteration (`SKILL.md` → A small iteration); the rows whose
report it has no («План», «Код») get `—` with «малая итерация» as the reason, and «Ревью» takes the verdicts from its lines in
`run-report.md` (`work` → `references/chat-change.md`, step 6). With no `plan.md`, on disk or ever in git,
`scripts/close_iteration.py` refuses step 3 until the row names what was skipped, so a version with no plan
never reads as a forgotten one.

An older version released while this one was open and brought in some other way than by merging its tag gets a line of its own
below the table, «Патч 2.3.1 перенесён: <коммит>»: `scripts/close_iteration.py`, step «0 патч», reads it.

The «Стенды» and «CI» rows are written when the stands or the workflow were made or changed in this iteration, or refused;
otherwise `—` with «без изменений, подтверждено в <версия>», so the reader sees how old the proof is. The version comes from the
last summary: the one it was written in, or, where that row itself says «без изменений», the one it points to; neither names a
proof → «без изменений, подтверждения нет». A CI file is no proof that it ran: write what was run and what has not been yet.

**The run on the server.** The trial run was on this machine; the server's can still be red, and the user would find out
at the merge. With a workflow in the project and the branch sent, look at the run of the last sent commit:
`gh run list --branch iteration/<version> --commit "$(git rev-parse origin/iteration/<version>)" --json databaseId,name,status,conclusion,url`
(GitLab, CircleCI — their own tools; read only, nothing is started or re-run). One look, no waiting:

- **green** → «запуск на сервере: зелёный», with the commit;
- **red** → `gh run view <id> --log-failed`, then tell the user which job fell and what that means for them — «не прошли
  тесты входа», not a log — and offer to fix it (`work` → `references/chat-change.md`). A red `e2e` in a project with no browser test
  yet is no fault: say that. The user leaves it → the row says «красный: <что>, оставлено», and the close goes on;
- **still running, no run for that commit, no `gh`, no access** → write that in the row and go on: a run is no reason to
  hold the close. `gh` missing — `missing-tool.md`.

The «Релиз» row is written in every version, the first included: the kit is optional, the answer to its
question is not (in an iteration of the old order — once the project has `scripts/build-images.sh`). `release/` is out of git, so on
another machine this row is the only trace of the kit: `scripts/close_iteration.py` step 0 wants
`release/<version>/` with its tar, or this row filled (several versions in a row closed with no kit and nothing said). With
no kit folder on the machine the row counts only as «не собирался — <причина>», or as `release/<version>/` with the image
tag `<version>-YYYYMMDD-HHMM`. A kit the
scanner stopped is not a kit yet, however the row is filled: rebuild, or «не собирался — …». Only a CRITICAL has a third way, the
user's permission below; a secret never does. Nor does a kit count whose check stopped or belongs to another build
(`deploy-topology` → `references/images.md` → What stops the hand-over).

**«Принятый риск» в строке «Релиз».** The permission stands at the end of the cell, after « · ». The user gave it when the kit was built,
before this summary: the ready text waits in `progress-deploy.md`, row 8 — carry it over as it is:

```text
release/2.3.3/ · 2.3.3-20261123-1210 · 412 МБ · принятый риск — CVE-2026-1234, до 2027-01-15, сборка 2.3.3-20261123-1210: исправления ещё нет, приложение этот пакет не вызывает
```

- **The numbers** — of every CRITICAL in the reports, as the scanner writes them (CVE-…, GHSA-…); one without a number goes by its package.
  Several with one term and reason go by commas; another term or reason — one more « · принятый риск — …».
- **The date** — the last day it holds, `ГГГГ-ММ-ДД` (`ДД.ММ.ГГГГ` is read too): today or later at the close; a version already closed is
  compared with the day of its tag, so a term that ran out afterwards reopens nothing.
- **The build** — the kit's image tag, named here although the row has it already: a rebuilt kit changes the row's tag, and the
  permission must not follow it by itself. After a rebuild the user is asked again.
- **The reason** — the user's, after a colon behind the date and the build, without «·». Date and reason come from the user's answer, never from you.

The «Эксплуатация» row counts the rows this version's operations stage added to
`documentation/operations/open-questions.md` («эксплуатация <version>» in the row's brackets): the stage ran after the plan,
so this line is where the user sees what the release went out without.

**The «Цена» row is printed, not written.** Before the summary is committed run
`python3 "${CLAUDE_SKILL_DIR}/../reflect/scripts/measure.py" "$PWD" --price <version>` and paste its line whole: how many chats, how many
rounds of fixes the checks sent back, the total at API prices with its period and what it leaves out or holds besides (another version open at the time) — or «не рассчитана — <причина>».
Tell the user the total in one line too. Three numbers and no judgement: comparing versions is the plugin author's work (`reflect` →
`references/comparing.md`), and one version dearer than another says nothing by itself. The breakdown by agents stays out of the project.

**The «Прошлый итог» row answers for the last version.** `scripts/project_memory.py` prints what it promised and which rows of
`after-release.md` this version took; go through them one by one and look in the documents, the plan and the commits, not in memory. Done →
counted, and a taken row moves to «Сделано» in `after-release.md` (`references/project-memory.md` → Found after the release), the
file committed with the summary. Not done → named with the reason, and either promised again in this summary or dropped on the
user's word — «больше не нужно» — never left out in silence. Each promise is named here by its number, one by one: a bare «О-n»
in this row is the last version's, so this summary's new numbers do not go into it. A summary written before the numbers is
answered in words. Nothing was promised or taken, or no version came before → `—` with «обещаний не было». `close_iteration.py`
does not pass step 3 without the row when there is something to answer for.

**«Обещано следующей версии»** holds what somebody in this version put off to the next: a request answered «в следующей», a
defect or a finding the user left, a refused stage they said they would return to. What already stands as an open row of an `open-questions.md` — an operations gap, a
question put off — is not copied here: `plan` gets those rows by `doc-versioning/scripts/open_questions.py`, and a copy would be
answered for twice. One row each, in words the user
recognises, with the place that holds the details — after the cleanup this table is the only trace of what stood in a report. A wish nobody
agreed to do is not a promise. None → the table stays empty.
Each summary numbers its rows anew, О-1, О-2. A promise carried over from the last version keeps its old number in words with
that version, «О-2 из 2.3.2»: a bare number would be read as this summary's own, and the old promise would count as lost.

Below the table, one line naming the weakest stage of this iteration (the
most returns, defects, or interventions), or «слабых мест не видно». The
two lower tables start empty; the user fills them later, and the next version's `brainstorm` and `plan` read them
(`references/project-memory.md`). Escaped defects
are the main measure of the pipeline: each one names the stage whose skill
needs a fix. A defect noticed after the release is also work to do: it goes into `after-release.md` (the same reference → Found
after the release).
