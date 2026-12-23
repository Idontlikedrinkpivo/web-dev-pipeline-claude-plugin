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
| `$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/` — the logs, diffs and checks of its runs | removed by the script below, without the question; a `.patch` git does not have, or one a row of `open-questions.md` names, stays, and so does `candidate/` until the version's kit is packed |
| contract documents — SRS, schema, API, architecture, screen specs, test cases — and everything else in git | never touched here |

Earlier closed folders that still hold more than `summary.md` get the
same treatment in the same question.

**First, what the version ran and wrote outside `documentation/`** — one call, after the site is rebuilt and committed:

```bash
python3 <pipeline skill folder>/scripts/leftovers.py . --close --version=<version> --remove
```

It removes the test stand with its data, the plugin's servers, the containers, volumes, worktrees, temporary databases and old
images proven to be the plugin's, and the version's working files; then it looks again and shows what it leaves
(`references/handover-check.md` → The stage's leftovers). Tell the user in one line: «Тестовый стенд выключен и удалён вместе с
данными, следующая версия поднимет новый; ваш стенд не тронут. Убрано за версией: <копии стенда, рабочие копии, образы, рабочие
файлы — числа>», and what did not go, with its reason. The user's own stand (`dev`, `live`) stays, another open version's things
too, the test stand itself among them: it goes with the last open version. A version's build (`<version>-<date>-<time>`) goes only after its
kit is packed, and never the one in the kit: earlier candidates alone. It runs while the version's notes are still in the folder: they
prove whose a worktree is. No step here waits for the question's answer.

**«контейнеров стенда уже нет»** — the stand was taken down before the close, and nothing on its volume says which folder it is from: it may
be another copy's of the project. Tell the user its name and say: «Том <имя> похож на данные тестового стенда, но чей он, не видно:
такое же имя может быть у другой копии проекта. Удалить его?» On a yes — `docker volume rm <имя>`, that one volume; else it stays.
A network with the same reason holds no data: do not ask about it.

**«рабочие файлы без версии»** — nobody knows whether they are needed. Show the user the list with the sizes and say: «Эти рабочие
файлы не относятся ни к одной версии, поэтому я их не трогаю. Скажите, какие не нужны, — уберу те, что назовёте».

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

## Old images

Images built before the plugin signed them prove nothing, so `leftovers.py --close` only lists them, by «старых образов без подписи
плагина: <N>». One question, after the working files' (per `references/question-format.md`):

```text
**Вопрос 1 из 1. Удалить старые сборки приложения?**

На диске лежат старые сборки этого проекта: <12> штук, около <8,4> ГБ. Это образы Docker — готовые заготовки, из которых
запускается приложение. Работающим стендам и готовому комплекту они не нужны, но собраны раньше, чем плагин стал подписывать
свои образы, поэтому без вашего ответа я их не трогаю:

<the list the script printed, a line each>

  A. Удалить — место освободится; старую версию при нужде можно собрать заново из кода. (рекомендую)
  B. Оставить — больше об этом не спрошу.

Рекомендую A: ими никто не пользуется, а место они занимают.

Ответьте сообщением: буква или свой текст.
```

A → the same command with `--old-images=remove`: it takes exactly the images shown, by id. B → `--old-images=keep`: the answer is
kept on this machine, and the list is not printed again. Another answer («удали все, кроме…») — remove those by name, `docker rmi <name>`,
never with `-f`, then `--old-images=keep`.

**Volumes without a name** — «безымянных томов, появившихся с начала итерации: <N>». Nothing tells whose they are, so nothing here
removes them. One line to the user under the closing report: «На диске <N> томов Docker без имени, они появились за время итерации. Чьи
они, не видно, поэтому я их не трогаю. Скажите, если они ваши и не нужны: уберу те, что назовёте». Only the ones the user names go,
each by `docker volume rm <name>`.

## The question

What is removed in `plans/` stays in git's history — the folder is in git — but the folder is what the next
person reads, and the removal is committed with the close and sent by `scripts/push_branch.py`. Ask
once, per `references/question-format.md`: the list with each
file's size and the total, what moved into owner documents, and the
options «A. Удалить рабочие файлы (рекомендую)», «B. Оставить». The stray
documents follow as their own questions. Report what was removed in one
line («Убрано: 14 файлов, 2,3 МБ; оставлены summary.md итераций 2.0.0 и
2.1.0»).
