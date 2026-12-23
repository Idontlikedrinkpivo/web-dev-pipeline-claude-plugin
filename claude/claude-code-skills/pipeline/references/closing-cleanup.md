# Cleaning up a closed iteration

Read at the end of the pipeline, after the tag and the closing lines
(`SKILL.md` → End of the pipeline, steps 6–7): the question goes below them
and ends the message. Working files pile up iteration after iteration — plans,
progress files, run and audit reports — and an old plan beside the new one
is noise for every later session that searches `documentation/`. This
step clears what the closed iteration no longer needs, once, with one
question.

## What goes, what stays

| In the closed iteration | Fate |
|---|---|
| `documentation/plans/<version>/summary.md` | **stays** — the iteration's numbers and the mark that it is closed |
| the rest of `documentation/plans/<version>/`: `plan.md`, `plan-review.md`, every `progress*.md` and its `.html` page, `.progress-server`, `test-run.md`, `docs-consistency.md`, `security-audit.md`, every `U<n>-returned.md`, a `resume.md` or `resume-audit.md` left behind, inventories and other working files | removed; a `.patch` that a postponed row of `open-questions.md` names stays until the version that takes the row up: it is that work's only copy |
| `documentation/plans/lessons.md`, `documentation/plans/after-release.md` | **stay** — they belong to the project, not to a version (`references/project-memory.md`) |
| `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/` files of this iteration's runs (diffs, stand logs, the `figma-<fileKey>/` folders of the Figma checks) | removed |
| contract documents — SRS, schema, API, architecture, screen specs, test cases — and everything else in git | never touched here |

Earlier closed folders that still hold more than `summary.md` get the
same treatment in the same question.

**First, stop the progress server** of each folder being cleared, when one
runs (`documentation/plans/<version>/.progress-server` exists):
`python3 <pipeline skill folder>/scripts/progress_server.py documentation/plans/<version> --stop`.
The documentation site's server too, when it runs:
`python3 <docs-site skill folder>/scripts/site_server.py --stop` — after the site is rebuilt and committed.

**Then the main test stand** — its work ends with the iteration: `python3 <pipeline skill folder>/scripts/leftovers.py . --close`
lists it and whatever a stage left. Stop the stand with the command it prints (`docker compose -p <name> down`, never `-v`:
the data stays), remove the rest if it is this iteration's, run it again, and tell the user in one line: «Тестовый стенд
выключен, данные сохранены». The user's own stand (`dev`, `live`) stays. Neither step waits for the question's answer.

**Before removing**, check that nothing the project still relies on lives
only in a file about to go: every accepted risk of `security-audit.md` is in
architecture §1 «Принятые риски», every decision of a run report is in its
document. `security-audit` writes an accepted risk there when the user
accepts it, and step 1 of the end of the pipeline catches one it missed,
before the stamp and the tag. One still missing now goes through
`references/decision-changes.md` and is committed, and the question says it
landed after the tag `v<version>`.

## Stray documents

Separately, list files under `documentation/` that are in no row of
`doc-versioning` → Registry and that no document links to — a draft a
session left behind, a duplicate of a canonical file. These are tracked in
git and may matter to someone: never removed with the rest; each is named
with its last commit, and the user decides per file (remove, keep, or move
into the document it belongs to).

## The question

What is removed in `plans/` stays in git's history — the folder is in git — but the folder is what the next
person reads, and the removal is committed with the close and sent by `scripts/push_branch.py`. Ask
once, per `references/question-format.md`: the list with each
file's size and the total, what moved into owner documents, and the
options «A. Удалить рабочие файлы (рекомендую)», «B. Оставить». The stray
documents follow as their own questions. Report what was removed in one
line («Убрано: 14 файлов, 2,3 МБ; оставлены summary.md итераций 2.0.0 и
2.1.0»).
