# MODE stands — the two stands, right after the skeleton

Read when the stage runs as `MODE stands`: after `repo-scaffold`, or on an increment that brings a variable, a service or
a container. The steps are `SKILL.md`'s; this file says which of them run, what differs while there is no code yet, and
what closes the stage.

**Why this early.** The first unit of code already needs somewhere to run, and CI can only repeat a stand that exists.
Built after the audit, as it once was, the stand first met the application when everything was written, so a fault of the
image or the config came back as rework of finished units, and the UI acceptance ran on a stand put together in a hurry.

## The steps

| Row of `progress-stands.md` | What |
|---|---|
| 1 | Step 1, with the questions addressed to «релиз»: settle only the ones the files of this mode need (a port, a variable, what is mocked); the rest stay open for the kit |
| 2 | Step 2 — images, the shell question, `.dockerignore` |
| 3 | Step 3 — the mock gate in the app's config |
| 4 | Step 4 — the two compose files, `scripts/image_source.py` copied, the project map's `compose:` line |
| 5 | Step 5 — the fail-fast rules |
| 6 | Step 6 — the schema, the generator, the stand targets; Step 8.3's `scripts/build-images.sh` in its mode `candidate`, `scripts/candidate.py`, `scripts/trivy_images.py` and `scripts/scan_summary.py` copied as they are, the targets `build-candidate` and `up-candidate`. `repo-scaffold` has the schema and the generator already: extend them, without opening the stack's template. The generator renders two files until the kit writes `deploy.md` |
| 7 | Step 7 — the contract tests of what exists, of the build script its mode `candidate` and env:check before Docker among them: all but the release folder, the mode `kit` and the deploy document's sync test |
| 7a | Step 7a — the verify skill, proven on the skeleton (below) |
| 7b | Step 7b, items 1 and 2 — the service contract and the platform's preflight. Resources are measured at the kit, on the finished application |
| 9 | `deploy_check.py . --stands`, the commit, and after it the candidate built and started once (Proof) |

Nothing is packed for hand-over here: no `kit` mode in `build-images.sh`, no `deploy.md`, no `release/`. The mode `candidate` is
written now, since `work` builds the images to be checked at its close, long before the kit (`references/images.md` → The candidate).

## A stand with no business code

The skeleton starts, answers `/health/live` and `/health/ready`, logs JSON and stops on SIGTERM, so the stand has
something to prove. What is still empty:

- **External services.** The adapters come with the plan's units. Put into the schema and the compose files what
  architecture §4 «Конфигурация» names, with the gate and an empty fixtures folder; each unit brings its fixtures. Do
  not invent a variable for an adapter nobody has designed.
- **Migrations.** `migrate` runs whatever is in `documentation/db/migrations/`; with no file yet it exits 0 having
  done nothing.
- **The client** is the empty page `repo-scaffold` left; the image, nginx and its healthcheck are real.
- **The verify skill** gets Launch, Ready, Doctor, Evidence, Cleanup and the Traps met, each run here. The feature map and
  the roles stay «пока нет: появятся с первым экраном» — the first run that drives a feature adds it
  (`references/verify-skill.md` → Keeping it honest).

**Proof.** `up-test` from a clean state: images build, the database is healthy, `migrate` exits 0, the application
answers `/health/ready` 200, the doctor says READY, cleanup returns the machine to the recorded state, this stand aside. This is also the last word for the report:
say what was seen, not that files were written.

**The candidate is proven after Step 9's commit**, since the build refuses uncommitted files: once `make build-candidate` and
`make up-candidate` — the images of the server's architecture build and start here too; the report says how long the build took. Then
`make up-test` again, and the candidate's images are removed by name: the next ones come from `work`. A fault found here is one more
commit.

**When the application cannot start yet** — the skeleton has a part that only a unit of code brings to life — prove what can
be: every image builds, the database starts, `migrate` passes. Then say in the report which part waits and for what, and
write it as a question addressed to «план» in `documentation/deploy/open-questions.md` (`doc-versioning` → Открытые
вопросы): «первая задача, после которой приложение запускается, заканчивается проверкой стенда: `up-test` и doctor READY».
A chat line alone would reach nobody by the time the plan is written. A start that fails for another reason is a defect of the
image or the skeleton: fix it here.

**No Docker on this machine.** Ask about it once (`pipeline` → `references/missing-tool.md`). Without it write the files, run the tests that need no Docker, and say plainly that the stand was not
brought up. Step 7a's skill is then a draft: its first line is «Стенд не проверен: нет Docker» (`references/verify-skill.md` →
SKILL.md sections), and by it every later stage counts the stand as missing until somebody runs the proof. CI's trial run cannot
prove the stand either.

## On an increment

Run it when the architecture or a plan row names a new variable, service or container; nothing else of the stands is
rebuilt. Steps 1, 4, 6 and 7 for the difference only, then the doctor and `deploy_check.py . --stands`; the verify
skill's first line gets the new date and commit. A variable that
appears while `work` runs is the unit's own: the unit adds the schema entry and runs env:doc. Name in the report
what changed, because the next stages follow from it: a new service or check command goes to `ci-pipeline`, and the kit
takes the new variable from the schema by itself.

## Commit and close

Step 9 with this mode's files: `build(deploy): тестовый стенд и стенд разработки`. The verify skill has its own commit.
The user had refused the stands earlier in this iteration → remove that line from `"declined"` of
`documentation/.dev-pipeline.json` in the same commit: the close would report the stands as refused, and CI would stay away.
The report, in plain words: the two stands and how to start each, what was proven on the test stand, what waits, which
questions stay for the kit. Then the next stage by the `pipeline` table — CI, also when the stands were built late, for a check that was
waiting for them; after the answer the check goes on. The main test stand stays up for the stages
after this one and goes off once, at the iteration's close (`pipeline` → `references/handover-check.md`); copies and
temporary containers are removed; what a broken-off image check left (`…-preflight-…`) goes by `--stage=deploy`.

## Before you finish

- Two compose files, each readable on its own, no prod compose, no bare `docker-compose.yml` — in a project moved to two
  stands only the short file that includes the dev one.
- One Dockerfile per container by `references/images.md`: numeric non-root `USER`, the shell answer, bases checked
  against the registry, `.dockerignore`.
- App containers of the test stand hardened; `backend`'s healthcheck on `/health/ready`; two database accounts.
- The mock gate is refused by the application outside `APP_ENV=test`; `up-test` makes no outbound call.
- The schema, the generator and what it renders, env:check clean; `up-test`, `up-dev`.
- A passing contract test for each invariant that exists in this mode.
- `.claude/skills/verify/` proven end to end; the service check and the preflight passed.
- `deploy_check.py . --stands` exits 0; everything is committed; of what the stage started only the main test stand is left.
