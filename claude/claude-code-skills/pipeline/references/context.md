# The session's context — what it keeps, and where it is compacted

Read at the start of every stage that dispatches agents or runs for long — `work`, `ui-design`, `screen-spec`,
`ui-test-cases`, `security-audit`, the design stages — and after a compaction. A session keeps everything it reads
until it ends, and every later call pays for all of it again. Measured on a real project: one session of document
stages kept 2.1 million characters of agents' reports (314 of them, 6,400 characters in the middle, up to 33,000)
and 0.8 million of shell output; a `work` session grew by ~100,000 tokens a unit. At its auto-compact window the session is
compacted, and a compaction is where rules get lost. Right after one, the session-start hook prints the rules
of the stage the session ran last (`references/keep-after-compaction.md`, by `scripts/keep_rules.py`); a changed
key rule of a stage changes its section there too.

## What the session lets in

- **Agents report short.** A writer's or an executor's report is about 2,000 characters; what is long — lists,
  evidence, reasoning, a file-by-file account — goes to a details file it names. A reviewer's or an auditor's is as
  long as its findings, each whole in the report, and `code-explorer`'s as long as the answer asked for
  (`executor-catalog` → Dispatch contract → Short reports). The session reads that file only when the report asks for a decision, a
  status is not `DONE`, or the stage's own rule says so.
- **Checks run through `work/scripts/run_check.py <name> -- <command>`**: the full output to a log, a summary in
  the context (`work` → `references/run-hygiene.md` → What reaches the orchestrator).
- **Other long output goes to a file** — a search, a diff, a listing, a scanner's result: `> <file>`, then read the
  part needed. A document is read in the parts the step needs, not whole «to have it».

## Compaction

The host compacts the session when the context reaches its auto-compact window; the session never stops, pauses,
asks or hands over for the context. Three ways to free a session's context were tried live and two failed: a
session cannot compact itself, a parent's «/compact» arrives as plain text, and a parent's `clear_session` of a
nested session was refused by the auto-mode classifier — so the run stopped at
«готово к /compact» and waited for the user. The host's own compaction kept the same session going eight times in
that run; the plugin's owner chose compacting over clearing, and no pauses.

- **The window.** Every call pays for the whole context, so the pipeline wants the session compacted at
  `context_limit` — the cost limit in the project's `documentation/.dev-pipeline.json` (an integer, tokens, optional;
  300,000 when absent). With no window set, a 1M-token model compacts later: at about 367,000 tokens, before Claude
  Code 2.1.334 at about 967,000. Before the first nested session of an iteration — or, without a parent, before a long
  stage's first item — run `scripts/compact_window.py`. Exit 0: a window is set or the user already said no — go on
  without a question. Exit 2: ask, once, the question below with the numbers of the script's line. On a yes run it with
  `--set`, on a no with `--no`: the script writes `.claude/settings.local.json` of this project alone and leaves its
  other keys as they were, and keeps the no in this clone's `.git`, so neither answer is asked for again. Do not edit
  the file by hand, and never `~/.claude`: that is the user's own, for all their projects. When the script refuses,
  show its line — the file or the other value there is the user's to settle. After a no the run goes on the same way,
  dearer, and a compaction lands in the middle of a unit more often: from 367,000 the hold below has 83,000 tokens
  left to its cap, not 183,000. Sessions opened after the yes start with the window; for one already open, look at
  its `contextWindow` (`mcp__ccd_session_mgmt__get_usage`, often deferred: load it with ToolSearch) before saying it
  took it. Do not send the user to `/autocompact`: it saves the size for all their projects.

```text
**Вопрос 1 из 1. Когда сжимать длинную переписку**

Когда переписка этапа становится длинной, программа сама сжимает её: вместо полной истории остаётся
пересказ, и работа идёт дальше. Чем длиннее переписка, тем дороже каждый следующий ответ. Можно сжимать
раньше — на 300 тыс. токенов (токен — кусочек слова, ими измеряют длину переписки).

С порогом программа сначала даёт закончить и сохранить текущую задачу, но ждёт не дольше чем до 450 тыс. Без него
история сожмётся позже — около 370 тыс., а в старых версиях программы около 967 тыс., — и чаще посреди задачи.
Сделанное в обоих случаях сохранено в файлах проекта и в git.

  A. Да, сжимать на 300 тыс. — запишу порог в настройки этого проекта на этом компьютере
     (`.claude/settings.local.json`), остальные настройки не изменятся. (рекомендую)
  B. Нет, оставить как в программе — каждый ответ в длинной переписке будет дороже; больше не спрошу.

Рекомендую A: этапы дешевле, а сжатие чаще попадает между задачами.

Ответьте сообщением: буква или свой текст.
```

- **Compaction waits for a boundary in `work`.** The plugin's `PreCompact` hook (`hooks/compact-hold.py`) holds an
  automatic compaction of the session that runs `work` while a unit is in flight — a row of
  `plans/<version>/progress.md` neither «⏳ ждёт» nor «✅» — and the host skips it and tries again at the next call, so
  it lands after the unit's commit. The hold stops at `context_limit` + 150,000 and on a model without the 1M window;
  past it the compaction goes through mid-unit, and the step lines in `resume.md` carry the unit on (`work` →
  `references/run-hygiene.md` → Context). An executor's own compaction is never held: its unit is in flight until it
  ends, and executors held by the main session's size grew to 822,000 tokens. Each decision, with its reason, is a line in
  `plans/<version>/.progress-compact.log`. Other stages compact where the host decides; their items are short and
  each ends written to disk.
- **Any moment must be safe to compact**, since the hold has a cap and other stages have none: what the chat settled
  goes to its file at once — the progress file, `resume.md` (`references/pause-and-resume.md`), the stage's report,
  a decision into its document (`references/decision-changes.md`) — never «at the end». The hook also tells every
  compaction what its summary keeps (the stage, the item and its step, decisions not yet on disk, rules the user or
  the parent gave this session, file paths whole).
- **After a compaction** the session-start hook prints the stage's rules (`references/keep-after-compaction.md`); the
  session takes its place from git, the progress file and `resume.md` (`references/where-am-i.md`), not from the
  summary — a unit listed in flight is still running: wait for it, never send it to a second executor.
- **The user may compact or clear at any time** (`/compact`, or `/clear` and «продолжи»); the session picks up from
  the same files. A `/compact` the user types is never held.

`reflect/scripts/context_size.py` reads a session's size from its transcript where the app's tool is absent (a
terminal); it decides nothing.
