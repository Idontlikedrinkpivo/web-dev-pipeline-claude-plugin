# MODE kit — the release kit, near the end

Read when the stage runs as `MODE kit`: after the UI run and the security audit, for every version. The steps are `SKILL.md`'s; this
file says which of them run. The kit is optional and always asked: the user decides whether this version is handed over.

**It needs the stands.** `deploy.md` is written from the test stand's containers and its resources are measured there. Before
anything else check `docker-compose.test.yml` and the verify skill. They are missing — in an iteration of the old order
(`pipeline` → `references/old-order.md`), or because the user refused the stands — → say one line, «Комплект проверяется на
тестовом стенде, его ещё нет: сначала соберу стенд», and run the steps of `references/stands-mode.md` first, as rows of this
mode's progress file.

## The steps of the first kit

| Row of `progress-deploy.md` | What |
|---|---|
| 1 | Step 1 as a diff: what changed in the schema, the compose files and the migrations since the stands were built; the questions addressed to «релиз» that are still open |
| 7a | the verify skill refreshed: the doctor, one drive per feature the iteration changed, the roles and features the skeleton did not have |
| 7b | Step 7b whole: the contract and the preflight again, now over real code, and the resources |
| 8 | Step 8 — the audit, `deploy.md`, the build script, its run, the scan. The generator picks `deploy.md` up from here on: run env:doc after its first draft |
| 7 | the contract tests that waited: the build script, the release folder, the deploy document's sync test; with the generator, the tests about `build-images` |
| 9 | `deploy_check.py .`, then the commit |

## A repeat release

A project with `scripts/build-images.sh` from an earlier version. The question and what «no» writes are in `SKILL.md` → A
repeat release. On a yes:

1. Step 8.1 — the two checks and the audit's verdict.
2. Step 1 as a diff only: `git diff v<previous>..HEAD` over the env schema, the compose files, `build/`, the migrations. A
   changed schema reaches the kit file and `deploy.md`'s tables by env:doc, a changed fact the rest of `deploy.md` (Step
   8.2, «Что изменилось для развёртывания» and «С <прошлая> на <эта>»); nothing changed leaves them.
3. The manifest's `version` is this iteration's (`pipeline` → Service version). A kit handed over or tagged `v<version>`
   is never rebuilt with other behaviour under its number (`images.md` → Version, date, tag).
4. Steps 8.4–8.5 — the build, which scans.
5. Step 7a's refresh when a screen or an operation changed; `deploy_check.py`; Step 9.

The progress file has only these rows. A new container or external dependency the stands do not have yet: run the stands'
steps for it first (`references/stands-mode.md` → On an increment).

## Before you finish

- The contract check and `image_preflight.py stand` passed; «Ресурсы» holds the stand's numbers with the date and how, or
  «Не замерено».
- `documentation/deploy/deploy.md` opens with «Карточка сервиса» and covers every section of `references/deploy-doc.md`.
- `scripts/build-images.sh` ran for the card's platform: `release/<version>/` holds the tar with every image under the
  `<version>-<date>` tag, `DEPLOY.md`, `<project>.env.example`, `openapi.yaml` (one file), `build/` and `scan/` (the
  reports, `summary.txt`); `image_preflight.py contents` and the scan are clean.
- `DEPLOY.md` names only files the release folder holds.
- A passing contract test for every Step 7 invariant; env:check clean.
- The verify skill agrees with the application as it is now.
- `deploy_check.py .` exits 0; everything is committed after the site rebuild; of what the stage started only
  the main test stand is left.
