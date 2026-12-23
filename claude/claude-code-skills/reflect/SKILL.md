---
name: reflect
description: >-
  At an iteration's end, writes the project's lessons for the next version and counts what it cost; for the plugin's
  author, at every stop too, finds where the dev-pipeline plugin itself failed. Use for «разбери сессии для плагина»,
  «уроки проекта», при остановке («стоп», «на сегодня всё»), «сколько стоила итерация». One session's tokens: explain-usage.
---

# Reflect

A version shows two kinds of trouble, and each has its own reader. What the **project** taught — its data, its
services, its tests — is for the next version of the project: it goes into the project's file of lessons, which `brainstorm`
and `plan` read. Where the **plugin** failed is for the person who maintains it: it goes, with evidence, into a report outside
the project. The lessons come from the version's own reports, before the tag; only the review of the plugin reads the sessions.

Write both in Russian. Do not translate skill names, rule names,
file paths or ids.

## Who gets what

| | The plugin's author | Everyone else |
|---|---|---|
| The project's lessons — `documentation/plans/lessons.md` | at the close, before the tag; what the review of the sessions adds — also at a stop and after the tag | at the close, before the tag |
| What the iteration cost | the row «Цена» of the summary, and in detail in the report, under «### Расход» | the row «Цена» of the summary |
| The review of the plugin — `~/.claude/dev-pipeline-feedback/` | at the close, after the tag, and at every stop | only when asked: «разбери сессии для плагина» |

Most people who use the plugin do not maintain it, and an unasked review spent their limit on a report they had no use for.
The author is whoever agreed to the standing review (below): `sessions.py window` says it in the line «разбор плагина: да | нет».
A report in that folder is no consent: it may be the only one its reader ever asked for.

## The standing review

After a review the user asked for, once its report is given, ask one question, in a message of its own
(`pipeline` → `references/question-format.md`) — unless `~/.claude/dev-pipeline-feedback/.asked` lies there: it was answered before.

```text
**Вопрос 1 из 1. Разбирать ли работу плагина дальше без просьбы**

Отчёт готов: 4 находки о том, где ошибся сам плагин. Такой разбор можно делать всегда: в конце каждой версии и
при каждой остановке работы, во всех ваших проектах. Он нужен тому, кто дорабатывает плагин. На проект он не
влияет: уроки проекта записываются и без него.

  A. Да, всегда. Каждый разбор перечитывает переписку и тратит лимит. Отчёты цитируют ваши слова и лежат
     только на этом компьютере, в папке ~/.claude/dev-pipeline-feedback.
  B. Нет, только когда попрошу. Больше об этом не спрошу. (рекомендую)

Рекомендую B: разбор полезен, только если вы читаете отчёты или отправляете их автору плагина.

Ответьте сообщением: буква или свой текст.
```

Write the answer with `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/project_memory.py" "$PWD" --standing on` (A) or `off` (B), and
say its line. «Не разбирай больше» at any time is `off`: it takes away the consent alone, the reports stay. Never write the mark
without the user's own yes.

**`window` or `close_iteration.py` says there are earlier reports and the question was never put** — the reviews used to run
because a report lay there. Ask the same question at once, with this in place of its first sentence: «Раньше разбор шёл сам,
потому что в папке лежат прежние отчёты. Теперь на это нужно ваше согласие.» — and recommend A: that is how it worked for them. On a
yes go on with the review this run came for.

## What counts

A **lesson** is trouble the project itself will meet again and the next version can do something about: what it is, what it is
not, and how it is worded — `pipeline` → `references/project-memory.md` → Lessons: the file.

A **finding** is a moment where the plugin, not the project, was the
cause — and it cost the user something:

- the user corrected a stage or reminded it of a rule (the strongest
  signal: their words are the evidence — this is why a nested session's
  waiting prompt asks the user to write remarks on the plugin in the chat,
  at the moment of the fault: `pipeline` → `references/parent-session.md`);
- a stage did what its skill forbids, or skipped what it requires;
- the context stopped a stage (a pause, «готово к /compact», a question, a
  «ПЕРЕДАН» — the host compacts and the session goes on, `pipeline` →
  `references/context.md` → Compaction);
- a rule was followed until a `=== CONTEXT COMPACTED ===` line and lost
  after it;
- the session spent many turns working out what a skill should have said
  (how to start the stand, which branch, where a file goes);
- a skill's instruction was wrong for the case (it led the stage astray).

Not a finding: a product decision, a one-off with no cost to the user, anything already answered by the plugin's current
rules (check them — the session may have run an older version), and the project's own trouble: its data, a stand, somebody
else's system. That is a lesson when it can come back. How the plugin dealt with the trouble is still a finding, when a rule was
broken or when a rule that would have cut the loss is missing: the lesson spares this project, the rule spares every other.
Such a finding names the rule and what the stage did, not the trouble itself.

## The project's lessons

At the iteration's close, beside the summary and before the tag (`pipeline` → End of the pipeline, step 3), for everyone; and on
«уроки проекта». Before the tag, because the release is what the next version starts from. No session is read for them: what went wrong
in a version stands in its reports, and a second reading of the chats cost more than all it added.

1. **Read the version's reports** in `documentation/plans/<version>/`, what the summary has already taken you through not twice:
   - `run-report.md` — units returned and escalated, grade corrections, «Изменённые решения»; `U<n>-returned.md` — why one came back;
   - `plan-review.md`, `docs-consistency.md` — what was found before the code;
   - `test-run.md`, `security-audit.md` — the failed cases and the findings, not the passed rows.

   One that is missing — a stage skipped, a small iteration — is passed over; none at all → step 3 with no lesson.
2. **Pick the lessons** (What counts): the same cause behind several returns, a defect that came from the project's data or from
   somebody else's service, a decision changed late because nobody had asked. One trouble in several reports is one lesson; what the
   documents or the project's rules already say is none.
   Each names where it is seen — a document, a test or a decision. One you cannot point at is an impression: leave it out.
3. **Write the file** by `pipeline` → `references/project-memory.md` → Lessons:
   the file, which holds its template. Missing → create it. An old row whose trouble came again gets the version added; one that now
   stands in a document or the project's rules moves to «Ушло в правила». Set «Последний разбор: версия <version> ·
   <date>», with no new lesson too — `close_iteration.py`, step «3 уроки», reads it. Then run `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/project_memory.py" "$PWD"`: its line «!! уроков действует …» means
   the list has outgrown its reader — check every live row against the documents and `CLAUDE.md`, move what they say already, merge
   rows about one trouble.
4. **Commit the file alone**, `docs: уроки проекта — <version>`, on the iteration's branch; `tag_iteration.py` sends it with the branch.
   Say in one line: «Уроки проекта: 2 новых, в documentation/plans/lessons.md» — the file as a clickable link — or «Новых уроков нет».

## When the plugin is reviewed

On «разбери сессии для плагина», for anyone; and, where the plugin's author works, at the iteration's close, after the tag
(`pipeline` → End of the pipeline, step 5), and **at every stop**
of the work by the user («стоп», «на сегодня всё», the day closed): in a parent session after a nested
one reported «ОСТАНОВЛЕНА» or the user said stop there (the parent runs it — it alone sees every nested session's
end); without a parent, in the stage's session after `pipeline` → `references/pause-and-resume.md` → Pausing. A stop
writes a part section (The section → Its heading); the close's run then reads only what came after. A
live test that stops mid-way otherwise leaves its evidence only in transcripts nobody reads later; a part costs one
reviewer per session read, so a short hold is not a stop: «подожди», «секунду» or a question mid-way, after which
the user goes on in the same session, runs no review — the next part or the close reads that time anyway.

## The review's steps

1. **Scope.** `python3 "${CLAUDE_SKILL_DIR}/scripts/sessions.py" window "$PWD"` (add `--version <v>` when the
   iteration being closed is not the current branch's) prints the window's start as `--since <…>`: when the
   iteration was opened, or later — up to where the parts already in the feedback file have read it without a gap. A
   part missing in the middle is named, and the window starts there: what lies between two parts nobody has read. Then the line
   `часть: <n>`, the number this section takes (The
   section → Its heading), and «разбор плагина: да | нет» (Who gets what). Exit 1 means nothing in the project says when the
   iteration was opened: ask the user from which date (`YYYY-MM-DD`, or
   `YYYY-MM-DDTHH:MM` for a time). That `--since` goes into every command
   below. List this project's sessions in it:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/sessions.py" list "$PWD" --since <the window's start>`.
   Only this project's sessions — never another project's. The script finds
   them under every name the app gives this project's folder: the plain one,
   a long path shortened with a hash, and the repository's worktrees
   (`git worktree list`, and folders nested in the project), each confirmed by
   the `cwd` its sessions recorded. When the
   project's folder was renamed or moved during the iteration, add its old
   path with `--also <old path>`; when the first session found starts after
   the iteration opened, say so in the report — sessions may sit under a
   path not passed. The script lists a session copied under both paths once,
   and skips one that a later session continued (its messages are the start
   of the longer one) as «повтор»; one marked «# продолжение «<title>» после
   передачи · продолжает <id>» is the second half of that stage — digest both.
2. **Digest.** For each session:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/sessions.py" digest <session.jsonl> <tmp>/<n>.md --since <the same start>`
   — the user's typed messages, Claude's replies, the skills and agents
   run, the nested-session flow, and the compaction marks, in order; tool output is
   left out. Then
   the failed calls of the whole window, the agents' own logs included:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/sessions.py" errors "$PWD" <tmp>/errors.md --since <the same start>`
   (and the same `--also`) — an agent that fixed its own failed command
   never told the session, and a wrong flag or path a skill gave shows up
   only there. Last, the live checks — what the plugin's author wants to see in real work:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/session_checks.py" "$PWD" <tmp> --since <the same start>` (and the same `--also`). It
   writes `<tmp>/checks-<session>.md` with the checks that session could have answered, and prints «подходило к этим сессиям:
   <n>». «списка на этом компьютере нет» is the usual answer everywhere but at the author's: then no reviewer gets a
   list and the report has no section about them.
3. **Review.** Read `executor-catalog` and resolve `session-reviewer`.
   Dispatch one per digest, and one for `errors.md` (its lines in
   `references/reviewer-prompt.md` → The errors digest), in parallel, in the
   foreground, with the packet in `references/reviewer-prompt.md`: the digest path, that session's
   file of live checks or «нет», the plugin's skills
   folder (`${CLAUDE_SKILL_DIR}/..`), the plugin version installed now — the
   `version` field of the plugin's manifest in that same folder,
   `.claude-plugin/plugin.json`; the same number goes into the section's «версия плагина».
   A digest over ~400 KB goes to one reviewer that reads it in parts.
4. **Merge.** Collect the reviewers' findings; merge the same failure seen
   in several sessions into one finding with each occurrence; drop what
   «What counts» excludes; for each, check the current skill text — a rule
   that already says the right thing is marked «уже в правилах с <version>,
   нарушено» rather than proposed again. The lessons they saw: one trouble in several sessions is one lesson, and it goes on to
   step 6 only with a document, a test or a decision that shows it.
   The reviewers' CHECKS become one row a check: «не прошло» in any session outweighs «прошло», and either outweighs «не
   видно». Look at the place each «прошло» names before you write it: the row closes the check for good, and a wrong one hides
   a fault from everybody. A «не прошло» is also a finding, numbered in this report. A check no session met is only counted.
5. **Measure.**
   `python3 "${CLAUDE_SKILL_DIR}/scripts/measure.py" "$PWD" --since <the same start>` (and the same `--also`)
   plus `--progress documentation/plans/<version>/progress.md` for each iteration of the window — at the close
   the file is still there, and the script keeps its numbers outside the project for a later run after the
   cleanup — and `--units <previous tag>..HEAD` — what the iteration's sessions and agents spent, from Claude
   Code's own logs: by group and by agent, the models, the context each agent reached, «Принятие задач» (units
   accepted at the first review, units sent back, the cost of one accepted unit, and the same split by grade —
   which grade loses the most), and the flags it raises. Its output goes into the section from «Окно» on, without its own
   first heading and otherwise unchanged, under «### Расход»: the maintainer tunes unit size, reviews and packets from these numbers, and a paraphrase
   loses them; its line «Прочитано: …» is what the next `window` and the close go by. A flag becomes a finding only when a skill caused it (a stage pasting whole documents, a
   session kept for days on a huge context).
   Then `python3 "${CLAUDE_SKILL_DIR}/scripts/guard_report.py" "$PWD" --since <the same start>` — what the
   plugin's command guard (`hooks/guard.py`) refused, per rule with sample commands; its block goes under «###
   Отказы хука» unchanged. Read the samples: a refused command that was right is a finding on the hook (the rule
   is too wide); one rule firing again and again is a finding on the skill that keeps asking for that command.
6. **Add the new lessons**, if any, as in The project's lessons, step 3. The line «Последний разбор» stays as it is: the close's own
   reading of the reports sets it. Commit the file alone, on the iteration's branch, and run
   `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/push_branch.py" . --own documentation/plans/lessons.md`; after the tag too — it holds
   the rest already. On any other branch leave it uncommitted and say where it lies.
7. **Write the report.** Append one section to the file `window` names after «отчёт:» (its name carries the project's number, so
   never compose it yourself; create the folder and the file when missing; never rewrite earlier sections). «отчёт сюда не писать: …» in its output → ask the
   user for a place outside the project and write it there. Shape
   below. Nothing of it goes into the project: it quotes the user. No key, password, token or personal data goes into it either, a
   sample command of the measure's or the guard's included: put «<секрет>» in its place and name the date and the session. A finding that turns up after the
   section is written (a check after the cleanup, a script run later in the same stop) goes at the end of the
   file as «### Дополнение к <the section's heading without «## »>» with the same seven lines — never into the
   section above, and with no «Окно» or «Прочитано» line of its own, so the next window is not moved.
8. **Say it** in one line: the report's link, its number of findings, how many sessions were read, the window's total from the
   measure, the new lessons if any — «Разбор плагина: 4 находки, <ссылка>; прочитано сессий: 9; расход ~84 $, больше всего —
   исполнители и ревью кода.» With no finding, write the section anyway, saying so —
   the maintainer sees the iteration was reviewed. Asked for and not standing → The standing review.

## The section

The report's shape.

```markdown
## <project> · итерация <version> · <YYYY-MM-DD>[ · часть <n>, до <what ended it> | закрытие]

Сессий прочитано: <n> (<first date> — <last date>) · версия плагина: <x.y.z> · находок: <k>

### 1. <short title>
- **Что случилось:** <one or two sentences>
- **Слова пользователя:** «<quote>» — <session id short>, <date time>
- **Скилл и правило:** `<skill>` → <section or rule>
- **Почему:** правила нет | правило есть, нарушено | правило неверно | потеряно после сжатия
- **Предложение:** <the change in one or two sentences>
- **Закрепить:** текстом правила | скриптом / проверкой: <which>
- **Повторялось:** <n> раз (<sessions>)

### Живые проверки

Подходило к этим сессиям: <n> · прошло: <n> · не прошло: <n> · не видно: <n> · момента не было: <n>

| Проверка | Итог | Что видно | Где |
|---|---|---|---|
| `<id>` | прошло | <what was seen> | <session id short>, <date time>, <the plugin's version there> |
| `<id>` | не прошло | <what happened instead> → находка <n> | <the same> |
| `<id>` | не видно | <what the transcript lacks>; проверить: <where to look> | <the same> |

### Расход
<measure.py's output from «Окно» on, unchanged>

<guard_report.py's output, unchanged — it prints its own «### Отказы хука» heading; add no second one>
```

Order by cost to the user: repeated corrections first.

**«### Живые проверки»** stands only when step 2 gave a list. No row — the counts line alone. The four columns and the three words
of «Итог» are read by a script in the plugin's repository: keep them as they are, and write a `|` inside a cell as `\|`.

**Its heading.** `<n>` is the `часть:` line `sessions.py window` printed: this iteration's sections already in
the file plus one, a section without «часть» counting as one. A stop writes «· часть <n>, до <what ended it>»
(«до остановки на ночь», «до перезапуска сессии»). The close writes no «часть» when `<n>` is 1, else «· часть <n>,
закрытие». A run after the close (the tag, a release asked for later) is a part like a stop: «· часть <n>, до
<what ended it>».

**Comparing two versions of the plugin** («стало ли дешевле после правки»): `references/comparing.md` — several
runs per version, `measure.py --json` and `scripts/compare.py`.

**Asked only what the iteration cost** («сколько стоила итерация», «куда ушли токены за итерацию»): for a closed
version read the row «Цена» of its `summary.md`; for an open one run `measure.py "$PWD" --price <version>` for the total and its period, then step 5's measure alone from that period's start or the date the
user names, and answer with its tables and flags in plain
words; nothing is written. What this one session spent is `explain-usage`, not this skill.

**`scripts/context_size.py`** is not a step of this skill: it lives beside the other session readers and measures the
context of the session it runs in, from its transcript, where the app's `get_usage` is absent; another session is
measured only when named with `--session <id>`, never taken in place of one that cannot be read. It decides nothing
(`pipeline` → `references/context.md` → Compaction).
