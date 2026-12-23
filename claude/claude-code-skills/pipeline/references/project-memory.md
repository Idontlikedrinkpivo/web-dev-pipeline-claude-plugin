# What one version leaves to the next

Read when a version starts (`brainstorm`, `plan`, the session that opened the iteration), when the user names something
to fix and no version is open, at the summary, and when `reflect` writes lessons.

A version used to end with conclusions nobody read: tables in an old summary, promises in a chat, a bug noticed a week after
the tag. The next version then met the same trouble as if for the first time. Three files carry them over, all outside the
version folders, or in the one file a closed folder keeps, so the cleanup never takes them:

| File | Holds | Written by | Read by |
|---|---|---|---|
| `documentation/plans/lessons.md` | what went wrong in this project and what to do next time | `reflect`, at the close, before the tag, from the version's reports; what a review of the sessions adds — also at a stop and after the tag | `brainstorm`, `plan` |
| `documentation/plans/<version>/summary.md` of the last closed version | «Проскочившие дефекты», «Ручные вмешательства», «Обещано следующей версии» | the close; the first two tables — the user | `brainstorm`, `plan`, the next summary |
| `documentation/plans/after-release.md` | what was noticed while no version was open, and what was done about it | the session the user told | the session that opens the next version, `brainstorm`, `plan`; «где я» counts it |

One command prints all three, and says which of them does not exist:
`python3 "<pipeline skill folder>/scripts/project_memory.py" "$PWD"`. The last closed version is the newest one whose summary
the branch holds: a folder lying uncommitted from other work is not its past. A missing file is normal — a first version, a project
from before 1.2.327 — and needs no question: the stage's report says «прошлых уроков нет» and the work goes on.

## Reading it at a version's start

- **A lesson changes what the stage does, or it does not concern this version.** Take each live row as advice with a reason,
  not as a requirement: it adds no function and overrides no document. In `brainstorm` it becomes a question asked earlier or
  a boundary named; in `plan` — a unit's approach, a scenario, an order.
- **The last summary's tables show where the pipeline let something through.** An escaped defect names the stage that should
  have caught it: look there harder. What was promised is raised with the user as part of the scope, not assumed.
- **The report names what was taken into account**, by number: «Учтены уроки: У-2 (сроки поставки спросил сразу), У-5. Не про эту
  версию: У-1.» Without this line nobody can tell a read lesson from a skipped one.

## Lessons: the file

```markdown
# Уроки проекта

Что прошлые версии показали о самом проекте. Пополняется в конце версии, читается в начале следующей: при сборе
требований и при составлении плана.

Последний разбор: версия <version> · <YYYY-MM-DD>

| № | Что случилось | Что делать в следующий раз | Версия |
|---|---|---|---|
| У-1 | <одно-два предложения: что произошло и чего это стоило> — видно: <требование, тест-кейс или решение> | <действие, которое можно выполнить> | <version> |

## Ушло в правила

Уроки, которые теперь записаны в документах или правилах проекта: читать их здесь больше не нужно.

| № | Урок | Куда ушёл |
|---|---|---|
| У-2 | <несколько слов> | <документ и раздел или CLAUDE.md> |
```

- **What is a lesson.** Something about this project — its data, its outside services, its tests, how its people decide — that
  cost time or a defect, would happen again in the next version, and can be met by doing something differently. One-off bugs
  already fixed, product decisions (they live in the documents) and faults of the plugin (the author's report) are not lessons.
- **It points at its evidence**, at the end of the first cell: a requirement or another document's id, a test case, a decision with its
  date («видно: BR-4, TC-12», «видно: решение от <дата>, SRS §3»). The reports it came from are removed after the close, so a report's name
  alone is no address. With nothing to point at it is an impression, and the next version cannot check it.
- **«Что делать» is an action somebody can carry out**: «проверять загрузку на файле в 200 МБ», not «внимательнее
  относиться к загрузке».
- **Own words, no quotes, names or secrets.** The file is in git and everyone on the project reads it.
- **Few and alive.** The same trouble again → the version is added to the old row («1.1.0, 1.3.0») and its action sharpened;
  no second row. A lesson that now stands in a document or in the project's rules moves to «Ушло в правила» with the place, so
  the list the next version reads stays short. Numbers are never reused. With more than 15 live rows
  `project_memory.py` says so, and `reflect` goes through all of them: 15 fit on one screen, and a longer list is skimmed rather than
  weighed row by row.
- **No lesson this time** → only «Последний разбор» changes: it tells a version with nothing to learn from one nobody looked at.

## Found after the release

The tag is on, no iteration is open, and the user mentions something: a wrong total, a wish, a slow page. Wanted now → it is
sized and done (`references/entry.md`). Not now — they say so, they stop at the question about the route, or they name several
things and choose one — the rest is written down here, because the chat will not be read again.

```markdown
# Найдено после выпуска

Что заметили, пока ни одна версия не открыта. С этого списка начинается следующая версия.

Спрошено в <version>: взято — <Н-n или «ничего»>; оставлено — <Н-n>.

| № | Что нашли | Вид | Найдено | Состояние |
|---|---|---|---|---|
| Н-2 | <словами пользователя, с местом: экран, отчёт> | дефект / пожелание | после <version>, <YYYY-MM-DD> | ждёт |

## Сделано

| № | Что было | Версия | Чем закрыто |
|---|---|---|---|
| Н-1 | <те же слова> | <version или fix/<имя>> | <требование · задача плана · коммит> |
```

- **A new row goes into the upper table**, above «Сделано»: below it the scripts read nothing. Its number is the next after the
  highest in the whole file, «Сделано» included — a number is never given twice, since plans and commits cite it.
- **The line «Спрошено в …»** appears with the first answer about the list (below); a new file has none.
- **Say where it went**, in one line: «Записал в список «Найдено после выпуска»: <что>. С него начнётся следующая версия.»
- **The file is never committed while no version is open** — not by whoever adds a row, nor by a hotfix that settles one. No branch
  is open for it: a commit on `main` is the user's, one on the closed branch lands after its
  tag. The file waits in the working tree, and `open_iteration.py` commits it on the next version's branch. Until then it is
  on this computer only — say that too when others work on the project: «Пока список только на этом компьютере.»
- **«Что делаем дальше?»** — its text in `transition-texts.md` was agreed with the owner and stays as it is. With waiting rows one
  line follows it: «После выпуска записано: 2 — итог накладной не сходится на копейку; печать в двух экземплярах.»
- **When a version opens**, the waiting rows are asked about once, by whichever stage comes to them first: the session that opened
  the version, after its number, since `open_iteration.py` prints them; else `brainstorm`, as its first question about scope;
  else `plan`. `project_memory.py` says whether it was asked: «уже спрошено в <version>» or «ещё не спрошено».

  ```text
  **Вопрос 1 из 1. Что из найденного после выпуска берём в версию 1.3.0?**

  После выпуска 1.2.0 записано:
  1. Итог накладной не сходится на копейку — дефект.
  2. Печатать накладную сразу в двух экземплярах — пожелание.

    A. Всё (рекомендую): обе правки небольшие.
    B. Ничего — пусть остаётся в списке.

  Ответьте сообщением: буква или номера, например «1».
  ```

  **Write the answer into the file at once**, or the next stage asks it again: taken rows get the state «взято в 1.3.0», the rest stay
  «ждёт», and above the table stands «Спрошено в 1.3.0: взято — Н-1; оставлено — Н-2.» — «взято — ничего» when the user takes none. One
  such line, the newest version's. On the iteration's branch commit the file by its path, «chore: найдено после выпуска — выбор
  для 1.3.0». A small iteration asks nothing: the user has named its
  changes already, so only those rows are marked, the line is written the same way, and the user hears how many stay. Recommend by what the rows are: a big wish may
  deserve a version of its own. The user is away → nothing is taken, no line is written, and the next stage asks.
- **A taken row goes where its kind sends it**: the documents do not say it yet → the first stage that writes them
  (`brainstorm`, `srs-writer`); they already say it and the code departs from them → the plan, as a unit. Reached
  `plan` with no document behind it → `plan` edits none and makes no unit of it: a row in its `open-questions.md`, then, in a message
  of its own, an offer of `srs-writer` — the answer about the list is no order to start it — because a requirement written outside its stage is one nobody asked about or checked (`plan/SKILL.md`, step 1).
- **A done row moves to «Сделано», never deleted**: a complaint that comes back then finds what was decided, in which version
  and by what. The session writing the summary moves each row taken into this version once the thing is done, and creates the
  section at the end of the file when there is none: the version, and what closed it — the requirement (`FR-n`), the plan's
  unit (`U<n>`), the commit, whichever exist. Not done → back to «ждёт». `close_iteration.py` does not pass
  step 3 while a row is still «взято» in the version being closed, or has a state other than «ждёт» and «взято в <версия>»: the
  scripts cannot count such a row, so they name it and the session asks the user what it means or corrects the word.
- **It came back** → a new «ждёт» row with a new number, its words ending «— снова, было Н-1»; the row in «Сделано» stays as it is.
- **A hotfix settles a row.** No version is open (a `fix/` branch) → move the row to «Сделано» after the code's commit, with
  `fix/<name>` for the version, and leave the file uncommitted, as above. A version is open → the row becomes «взято в <version>»
  and goes with the hotfix's commit; the summary then counts and moves it like the others. Forgotten, the row is offered to the
  next version as work still to do. Tell the user in the closing line: «В списке «Найдено после выпуска» отметил сделанным:
  <что>.»

Once a version is open, nothing new joins this list, before the answer or after it: the question is not asked twice, so a row added later
would wait unseen. A request put off then has another place, the `open-questions.md` beside the SRS
(`work/references/chat-change.md`): that file is on the version's branch and the next SRS reads it.
