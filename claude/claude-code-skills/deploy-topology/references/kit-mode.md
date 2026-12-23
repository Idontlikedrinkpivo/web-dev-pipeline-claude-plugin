# MODE kit — the release kit, near the end

Read when the stage runs as `MODE kit`: after the UI run and the security audit, for every version. The steps are `SKILL.md`'s; this
file says which of them run. The kit is optional and always asked: the user decides whether this version is handed over.

**It needs the stands.** `deploy.md` is written from the test stand's containers and its resources are measured there. Before
anything else check `docker-compose.test.yml` and the verify skill. They are missing — in an iteration of the old order
(`pipeline` → `references/old-order.md`), or because the user refused the stands — → say one line, «Комплект проверяется на
тестовом стенде, его ещё нет: сначала соберу стенд», and run the steps of `references/stands-mode.md` first, as rows of this
mode's progress file.

**A version that is out is not built.** Before any step, for the manifest's version: `release/<version>/ПЕРЕДАН` or the
tag `v<version>` (here or on `origin`) — build nothing, the build script would refuse too, and say so: «Комплект
<версия> не собираю: версия уже передана или помечена меткой. Изменение программы, настроек или nginx выпускается
новой версией; документ добавлю в эту без сборки». `images.md` → Version, date, tag.

## The steps of the first kit

| Row of `progress-deploy.md` | What |
|---|---|
| 1 | Step 1 as a diff: what changed in the schema, the compose files and the migrations since the stands were built; the questions addressed to «релиз» that are still open |
| 7a | the verify skill refreshed: the doctor, one drive per feature the iteration changed, the roles and features the skeleton did not have |
| 7b | Step 7b whole: the contract and the preflight again, now over real code, and the resources |
| 8 | Step 8 — the audit, `deploy.md` and its picture, the build script's mode `kit`, its run, the scan. The generator picks `deploy.md` up from here on: run env:doc after its first draft |
| 7 | the contract tests that waited: the build script's mode `kit`, the release folder, the deploy document's sync test |
| 9 | `deploy_check.py .`, then the commit |

## A repeat release

A project with `documentation/deploy/deploy.md` from an earlier version. The question and what «no» writes are in `SKILL.md` → A
repeat release. On a yes:

1. Step 8.1 — the two checks and the audit's verdict.
2. Step 1 as a diff only: `git diff v<previous>..HEAD` over the env schema, the compose files, `build/`, the migrations. A
   changed schema reaches the kit file and `deploy.md`'s tables by env:doc, a changed fact the rest of `deploy.md` (Step
   8.2, «Что изменилось для развёртывания» and «С <прошлая> на <эта>»); nothing changed leaves them.
   The picture follows the document: a container, a port or a dependency changed, or the last kit had no picture — draw it now
   (Step 8.2), because the script of item 4 packs what lies in `documentation/deploy/diagrams/`. The candidate stays the same
   build: the documents are not in the images.
3. The manifest's `version` is this iteration's already (`pipeline` → Service version): the candidate carries it, and raised only
   here it means a new build.
4. Steps 8.4–8.5 — the script, which packs the candidate and scans it.
5. Step 7a's refresh when a screen or an operation changed; `deploy_check.py`; Step 9.

The progress file has only these rows. A new container or external dependency the stands do not have yet: run the stands'
steps for it first (`references/stands-mode.md` → On an increment).

## Before you finish

- The contract check and `image_preflight.py stand` passed; «Ресурсы» holds the stand's numbers with the date and how, or
  «Не замерено».
- `documentation/deploy/deploy.md` opens with «Карточка сервиса» and covers every section of `references/deploy-doc.md`.
- `scripts/build-images.sh` ran for the card's platform: `release/<version>/` holds the tar with every image under the
  `<version>-<date>` tag, `DEPLOY.md`, `<project>.env.example`, `openapi.yaml` (one file), `diagrams/` when
  `DEPLOY.md` shows a picture, `build/` and `scan/` (the reports, `summary.txt`); `image_preflight.py contents` and the scan are clean.
- The images in the tar are the ones the acceptance and the audit went on — `python3 scripts/candidate.py checked` —, or the user
  has answered «Проверки шли на другой сборке…».
- `DEPLOY.md` names only files the release folder holds.
- A passing contract test for every Step 7 invariant; env:check clean.
- The verify skill agrees with the application as it is now.
- `deploy_check.py .` exits 0; everything is committed after the site rebuild; of what the stage started only
  the main test stand is left.

## The last message

First the picture, when this kit's was drawn or redrawn (`pipeline` → `references/parent-session.md` → The stage's diagrams): after the
question below nothing more is said. Then the report (`SKILL.md` → Step 9) and, when a kit was built and its scan passed, this one question — nothing after it.
Only the user knows whether the operators have the kit, and `release/` alone does not show it:

```text
**Вопрос 1 из 1. Комплект <версия> уже передан администраторам?**

Пока комплект никому не отдан и версия не закрыта, его можно собрать заново под тем же номером: поправили настройку —
архив заменился. Отданный комплект не заменяют: администраторы уже знают под этим номером один архив.

  A. Ещё не передан — ничего не отмечаю; когда отдадите, напишите «отдал комплект». (рекомендую)
  B. Уже передан — отмечу это в release/<версия>/ПЕРЕДАН с датой и тегом образов; собрать эту версию заново будет
     нельзя, документы добавлять можно.

Рекомендую A: комплект только что собран.

Ответьте сообщением: буква или свой текст.
```

On B run `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/kit_handed.py" . <version>` and say its line; on A, or with
no word of it, write nothing. The next stage is asked in the message after the answer (`pipeline` → Asking before a
transition): two questions in one message would each get half an answer. In a run without the user (`pipeline` →
`references/unattended.md`) ask nothing: the report says «Когда отдадите комплект администраторам, напишите „отдал
комплект“».
