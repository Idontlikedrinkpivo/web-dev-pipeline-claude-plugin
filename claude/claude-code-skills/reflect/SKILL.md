---
name: reflect
description: >-
  At an iteration's end, writes the project's lessons for the next version and counts what it cost; for the plugin's
  author, at every stop too, finds where the dev-pipeline plugin itself failed. Use for «разбери сессии для плагина»,
  «уроки проекта», при остановке («стоп», «на сегодня всё»), «сколько стоила итерация». One session's tokens: explain-usage.
---

# Reflect

An iteration's sessions show two kinds of trouble, and each has its own reader. What the **project** taught — its data, its
services, its tests — is for the next version of the project: it goes into the project's file of lessons, which `brainstorm`
and `plan` read. Where the **plugin** failed is for the person who maintains it: it goes, with evidence, into a report outside
the project. This skill reads the sessions once and sorts what they show into the two.

Write both in Russian. Do not translate skill names, rule names,
file paths or ids.

## Who gets what

| | The plugin's author | Everyone else |
|---|---|---|
| The project's lessons — `documentation/plans/lessons.md` | at the close and at every stop | at the close |
| What the iteration cost | in the report, under «### Расход» | one line in the chat; nothing is written |
| The review of the plugin — `~/.claude/dev-pipeline-feedback/` | at the close and at every stop | only when asked: «разбери сессии для плагина» |

Most people who use the plugin do not maintain it, and an unasked review spent their limit on a report they had no use for.
The author is known by a report (`*.md`) already lying in `~/.claude/dev-pipeline-feedback/`; `sessions.py window` says it in
the line «разбор плагина: да | нет». The folder alone is no sign: the plugin's own journals (`.guard`, `.acceptance`) create it for
everyone. The request works for anyone, and the first report it writes turns the unasked review on from then on — say so in
the closing line: «Дальше буду разбирать работу плагина в конце каждой версии и при остановках. Не нужно — удалите отчёты из
~/.claude/dev-pipeline-feedback/».

With «нет» and no request, the steps below run without the plugin's half: the parts marked **[плагин]** are skipped, and the report
says nothing of them.

## What counts

A **lesson** is trouble the project itself will meet again and the next version can do something about: what it is, what it is
not, and how it is worded — `pipeline` → `references/project-memory.md` → Lessons: the file.

**[плагин]** The rest of this section is about the plugin.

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
  after it, or, in a run before 1.2.293, after a hand-over (`ПЕРЕДАН` → `ОЧИСТКА` → `ПРОДОЛЖЕНИЕ` in
  the digests; `list` marks the cleared session's new transcript
  «# продолжение … после передачи» — read both as one stage);
- the session spent many turns working out what a skill should have said
  (how to start the stand, which branch, where a file goes);
- a skill's instruction was wrong for the case (it led the stage astray).

Not a finding: a product decision, a one-off with no cost to the user, anything already answered by the plugin's current
rules (check them — the session may have run an older version), and the project's own trouble: its data, a stand, somebody
else's system. That is a lesson when it can come back. How the plugin dealt with the trouble is still a finding, when a rule was
broken or when a rule that would have cut the loss is missing: the lesson spares this project, the rule spares every other.
Such a finding names the rule and what the stage did, not the trouble itself.

## When

At the iteration's close (`pipeline` → End of the pipeline) — for everyone; on «разбери сессии для плагина»; and, where the
plugin's author works, **at every stop**
of the work by the user («стоп», «на сегодня всё», the day closed): in a parent session after a nested
one reported «ОСТАНОВЛЕНА» or the user said stop there (the parent runs it — it alone sees every nested session's
end); without a parent, in the stage's session after `pipeline` → `references/pause-and-resume.md` → Pausing. A stop
writes a part section (The section → Its heading); the close's run then reads only what came after. A
live test that stops mid-way otherwise leaves its evidence only in transcripts nobody reads later; a part costs one
reviewer per session read, so a short hold is not a stop: «подожди», «секунду» or a question mid-way, after which
the user goes on in the same session, runs no reflect — the next part or the close reads that time anyway.

## Steps

1. **Scope.** `python3 "${CLAUDE_SKILL_DIR}/scripts/sessions.py" window "$PWD"` (add `--version <v>` when the
   iteration being closed is not the current branch's) prints the window's start as `--since <…>` — the
   iteration's first commit, or the end of the last «Окно» already in the feedback file when that is later (a
   part read before a restart, a stop, a run by hand mid-iteration), so no moment is read twice and a window from
   the last section to a stop is one part — and the line `часть: <n>`, the number this section takes (The
   section → Its heading), and «разбор плагина: да | нет» (Who gets what); exit 1 means neither a
   branch nor a folder names the iteration: ask the user from which date (`YYYY-MM-DD`, or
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
   of the longer one) as «повтор»; a session the parent cleared at a hand-over
   stays listed, its new transcript marked «# продолжение «<title>» после
   передачи · продолжает <id>» — digest both.
2. **Digest.** For each session:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/sessions.py" digest <session.jsonl> <tmp>/<n>.md --since <the same start>`
   — the user's typed messages, Claude's replies, the skills and agents
   run, the nested-session flow with the hand-over chain, and the compaction marks, in order; tool output is
   left out. **[плагин]** Then
   the failed calls of the whole window, the agents' own logs included:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/sessions.py" errors "$PWD" <tmp>/errors.md --since <the same start>`
   (and the same `--also`) — an agent that fixed its own failed command
   never told the session, and a wrong flag or path a skill gave shows up
   only there.
3. **Review.** Read `executor-catalog` and resolve `session-reviewer`.
   Dispatch one per digest, and **[плагин]** one for `errors.md` (its lines in
   `references/reviewer-prompt.md` → The errors digest), in parallel, in the
   foreground, with the packet in `references/reviewer-prompt.md`: the digest path, REVIEW — «плагин и проект», or «только
   проект» when the plugin's half is skipped —, the plugin's skills
   folder (`${CLAUDE_SKILL_DIR}/..`), the plugin version installed now — the
   `version` field of the plugin's manifest in that same folder,
   `.claude-plugin/plugin.json`; the same number goes into the section's «версия плагина».
   A digest over ~400 KB goes to one reviewer that reads it in parts.
4. **Merge.** The lessons first: one trouble seen in several sessions is one lesson; drop what is not one (What counts) and what
   the project's documents or rules already say. **[плагин]** Collect the reviewers' findings; merge the same failure seen
   in several sessions into one finding with each occurrence; drop what
   «What counts» excludes; for each, check the current skill text — a rule
   that already says the right thing is marked «уже в правилах с <version>,
   нарушено» rather than proposed again.
5. **Measure.**
   `python3 "${CLAUDE_SKILL_DIR}/scripts/measure.py" "$PWD" --since <the same start>` (and the same `--also`)
   plus `--progress documentation/plans/<version>/progress.md` for each iteration of the window — at the close
   the file is still there, and the script keeps its numbers outside the project for a later run after the
   cleanup — and `--units <previous tag>..HEAD` — what the iteration's sessions and agents spent, from Claude
   Code's own logs: by group and by agent, the models, the context each agent reached, «Принятие задач» (units
   accepted at the first review, units sent back, the cost of one accepted unit, and the same split by grade —
   which grade loses the most), and the flags it raises. Its output goes into the section unchanged,
   under «### Расход»: the maintainer tunes unit size, reviews and packets from these numbers, and a paraphrase
   loses them. A flag becomes a finding only when a skill caused it (a stage pasting whole documents, a
   session kept for days on a huge context). Without the plugin's half nothing is kept: the total and the two dearest groups go
   into the report's line.
   **[плагин]** Then `python3 "${CLAUDE_SKILL_DIR}/scripts/guard_report.py" "$PWD" --since <the same start>` — what the
   plugin's command guard (`hooks/guard.py`) refused, per rule with sample commands; its block goes under «###
   Отказы хука» unchanged. Read the samples: a refused command that was right is a finding on the hook (the rule
   is too wide); one rule firing again and again is a finding on the skill that keeps asking for that command.
6. **Write the lessons** into the project's `documentation/plans/lessons.md` by `pipeline` → `references/project-memory.md` → Lessons:
   the file, which holds its template. Missing → create it. An old row whose trouble came again gets the version added; one that now
   stands in a document or the project's rules moves to «Ушло в правила». The close also sets «Последний разбор: версия <version> ·
   <date>», with no new lesson too — `close_iteration.py` reads it; a stop leaves that line alone, as its part is not the whole
   version. Then run `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/project_memory.py" "$PWD"`: its line «!! уроков действует …» means
   the list has outgrown its reader — check every live row against the documents and `CLAUDE.md`, move what they say already, merge
   rows about one trouble. Commit the file alone, `docs: уроки проекта — <version>`, on the iteration's branch, and run
   `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/push_branch.py" . --own documentation/plans/lessons.md`. On any other branch leave it uncommitted and say where it lies.
7. **[плагин] Write the report.** Append one section to the file `window` named in «разбор плагина: да — отчёт: …»
   (asked for where it said «нет» → the path the same line gives after «тогда отчёт:»; the name carries the project's
   number, so never compose it yourself; create the folder and the file when missing; never rewrite earlier sections). Shape
   below. Nothing of it goes into the project: it quotes the user. A finding that turns up after the
   section is written (a check after the cleanup, a script run later in the same stop) goes at the end of the
   file as «### Дополнение к <the section's heading without «## »>» with the same seven lines — never into the
   section above, and with no «Окно» line of its own, so the next window is not moved.
8. **Report** in one line: the lessons file as a clickable link and how many lessons are new, how many sessions read, the run's
   total from the measure — «Уроки проекта: 2 новых, в documentation/plans/lessons.md; прочитано сессий: 9; версия стоила $84,
   больше всего — исполнители и ревью кода.» No lesson: «Новых уроков нет» in its place. **[плагин]** Then the report's link and
   its number of findings. With none, write the section anyway, saying so —
   the maintainer sees the iteration was reviewed.

## The section

**[плагин]** The report's shape.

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

### Расход
<measure.py's output from «Окно» on, unchanged>

<guard_report.py's output, unchanged — it prints its own «### Отказы хука» heading; add no second one>
```

Order by cost to the user: repeated corrections first.

**Its heading.** `<n>` is the `часть:` line `sessions.py window` printed: this iteration's sections already in
the file plus one, a section without «часть» counting as one. A stop writes «· часть <n>, до <what ended it>»
(«до остановки на ночь», «до перезапуска сессии»). The close writes no «часть» when `<n>` is 1, else «· часть <n>,
закрытие». A run after the close (the tag, a release asked for later) is a part like a stop: «· часть <n>, до
<what ended it>».

**Comparing two versions of the plugin** («стало ли дешевле после правки»): `references/comparing.md` — several
runs per version, `measure.py --json` and `scripts/compare.py`.

**Asked only what the iteration cost** («сколько стоила итерация», «куда ушли токены за итерацию»): run step 5
alone, from the iteration's first commit or the date the user names, and answer with its tables and flags in plain
words; nothing is written. What this one session spent is `explain-usage`, not this skill.

**`scripts/context_size.py`** is not a step of this skill: it lives beside the other session readers and measures the
context of the session it runs in, from its transcript, where the app's `get_usage` is absent; another session is
measured only when named with `--session <id>`, never taken in place of one that cannot be read. It decides nothing
(`pipeline` → `references/context.md` → Compaction).
