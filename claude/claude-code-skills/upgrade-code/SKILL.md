---
name: upgrade-code
description: >-
  Brings a project's code, linters and CI up to a newer dev-pipeline plugin and audits code by its rules. Use when the
  hook names code changes, «обнови CI под новую версию плагина», «аудит кода по правилам плагина». Docs: upgrade-docs.
---

# Upgrade a project's code to the installed plugin

The same list and script as `upgrade-docs`: `../upgrade-docs/changes.json`, the rows with `"kind": "code"`, and
`../upgrade-docs/scripts/project_format.py`. These changes touch the project's code and settings, not its
documents, so they are kept apart: the person who brings the documents up need not be the one who changes
linters and CI, and a code change wants the project's checks around it.

## Steps

Skip `upgrade-docs` step 0 (the document set): it is the documents' question, not the code's. Of that skill read
only what each step below names — its step 2 (one change per message, the A/B/C options, `--after`, and «No answer
is «позже»»: a non-answer counts as «позже»), the «The branch» bullet of its step 3, its step 4 and its step 5.

1. **What is pending.** `python3 "${CLAUDE_SKILL_DIR}/../upgrade-docs/scripts/project_format.py" list . --kind
   code`. Document changes it names as also pending belong to `/dev-pipeline:upgrade-docs`: say so in one line, do
   not make them.

2. **The queue.** `project_format.py next . --kind code`, then `--after <id>` of the change just settled, the
   message and the options as `upgrade-docs` step 2 shows them. «Не обновлены: …» or «Где: …» in the output names the parts
   still behind: name them to the user; the change is all of them, not the first. Say also what in the
   code or settings changes, how many files (count them in the project, never guess) and that the app's behaviour
   does not change. A row whose `fix` names its own question asks it — the quality gates ask whether to make them
   now on a separate branch or as the first unit of the next iteration. «Первой задачей итерации» makes nothing
   here, but record it, or a closed chat loses the answer: `project_format.py plan . <id>`, and `plan` then makes
   the change a first unit without asking again. With an iteration open, switch to its branch first, then record
   and commit `documentation/.dev-pipeline.json` by its path: `chore: обновление плагина — в план итерации`. With
   none open, leave the file uncommitted: `open_iteration.py` carries it to the new version's branch and commits it
   there, while a commit on `chore/plugin-…` would not reach a version started from main; it is then no reason to
   ask about a dirty tree and goes into no other commit. A change `next` already marks «в план — выбрано» is
   answered: say so in one line and go on with `--after <id>`, unless the user wants it made now.

3. **Make the chosen change.** The branch as `upgrade-docs` step 3 → «The branch», but outside an open iteration it is
   `chore/plugin-<installed version>`. Before the first change, run the project's own checks — the `lint`,
   `typecheck` and `test` commands its manifests name — and keep the result. Then per change:
   - Do what the `fix` says, with the skill it names, and only that: configuration and tooling, never the app's
     behaviour. A language or library skill it names (`fastapi`, `vitest`, …) is a file: read
     `${CLAUDE_SKILL_DIR}/../<name>/SKILL.md` and the `references/` file beside it the `fix` points to; do not call the
     `Skill` tool for it — these skills are not in its list.
   - Run the same checks again. A check that was red before stays as it was and goes into the report; a check this
     change turned red is the change's defect — fix it within the change, or undo the change and tell the user.
   - `project_format.py check . <id>` must print `done`. While it prints `still behind`, go on with the parts
     «Не обновлены: …» or «Где: …» names and check again, or tell the user what stopped it.
   - Commit it alone: `chore: <title of the change> (плагин <version>)` — the installed plugin's version, as
     `project_format.py` prints it — only that change's files.

4. **Stamp.** As `upgrade-docs` step 4: the stamp needs nothing of either kind pending, so document changes left
   for `upgrade-docs` keep it off — say so.

5. **Containers.** What the checks raised is removed, not stopped: with no iteration open no close is coming to clean up after this
   work. `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/leftovers.py" . --remove` takes the containers with the plugin's labels
   (give yours the stage `stands`) and the copies of the stand. The main test stand stays as it is while an iteration is open or when it was running before you
   came; one you started goes with its data: `docker compose -p <its project> down -v --remove-orphans`. The user's own stand
   (`-dev`, `-live`) is never touched.

6. **Report.** The format-change part of `upgrade-docs` step 5 (made, skipped, left for later, the branch), plus the
   checks before and after; not its document-set part.

## Переход на схему переменных (`env-schema`)

An older project keeps its variables in a `.env.example` template with `{test: …, dev: …, prod: …}` marks, builds
its files with its own `env_files.py` script and has `docker-compose.prod.yml`. The target is
`../deploy-topology/references/env-and-config-contract.md`, with the generator and tests from
`env-doc-typescript.md`, `env-doc-python.md` or `env-doc-go.md` beside it. Hold to these while making the row:

- **Stands already running keep running.** The old `.env.test.local` and `.env.dev.local`, extra keys and all, must
  still parse and start the app: the config ignores unknown names. Never ask the user to edit a `.local` on a server.
- **Read no secret.** Move each variable's name, block, marks, purpose and default into the schema — from the
  template, `prod.env.example` and compose. Never open a `.local` file's values; its key names only.
- **The dev stand's `environment:` does not change silently.** Where the old values differ from what the schema
  gives, show the user the difference and let them choose.
- **Compare what both stands get, before and after**, on a copy, so no secret is touched. A temporary folder takes the
  project's tracked files, which hold no `.local`, and made-up `.env.test.local` and `.env.dev.local`: the key names
  of the real ones (`grep -oE '^[A-Z][A-Z0-9_]*=' <file>` prints them without values) with invented values, plus one
  key nobody knows and one left empty. There, before the first edit and again after it, for `test` and for `dev`:
  `env -i PATH="$PATH" HOME="$HOME" docker compose -p compare --env-file .env.<stand>.local
  -f docker-compose.<stand>.yml config` — the same folder and made-up files, and no variable of your shell gets in.
  Show the user every difference. No Docker: say the comparison was not made.
- **Never run the generator on a server**, nor tell anyone to. A server updates by `git pull --ff-only`, then
  `docker compose --env-file .env.<stand>.local -f docker-compose.<stand>.yml build migrate`, then the same with `up -d --build`.
- **Remove** the project's `env_files.py` script, the `{…}` marks, `docker-compose.prod.yml`, the `up-prod`, `env` and `env-*`
  targets, `.env.prod*.local` mentions; replace `env-files.test.ts` (or its Python twin) with `env-doc.test.ts`
  / `test_env_doc.py`. Run env:doc once and commit its three files.
- **An ordinary commit**, as step 3 says: it does not bump the product's version and is no separate iteration. CI,
  the project's `verify` skill, README and the project map change in it too where they name the old files or commands.

## Code audit

On «проведи аудит кода», «проверь код на соответствие плагину», «нужно ли переписывать», or offered once after
`upgrade-docs` wrote the document set as it is: read `references/audit.md` now and follow it — the dispatches,
the report and the questions live there only. Not the format of documents (`upgrade-docs`), not security in depth
(`security-audit`).

## Rules

`upgrade-docs` → Rules hold here too, with «format change» read as «code change».
