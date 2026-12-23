# The texts of gate and transition questions

Read before asking any gate or transition (`SKILL.md` → Asking before a
transition) — **not the whole file: The shape and the section the question is in**
(`grep -n '^## '` gives the lines, then Read with an offset):

| What the question starts or checks | Section |
|---|---|
| the business requirements' review, the start of the SRS | Requirements |
| the SRS's review, what goes first after it | Specification (SRS) |
| a look at the mockups, their check against the SRS | Screens |
| database, API, architecture, the stack; the repository, the stands, CI | Design: database, API, architecture |
| screen specs, test cases | Screen specs and tests |
| the documents' cross-check, the plan, the code | Before the code |
| UI tests, the security audit, the fixes after them, a missing test stand, checks not finished when the release starts | Checks |
| the release, the operations document | Launch |
| a request outside the stages, a fix, the version's number, whether the last version is merged, «что дальше» with no iteration open | A small change, a new product, no work under way |

Besides it: **How transitions are asked** — while the iteration's choice is not recorded, when the user changes it, for the
line that stands in place of a question and for «стоп» after a close; **When the text needs one more line** — a stage
skipped, waiting, stale or running elsewhere.

Every such question is taken from here, so the person walks
the whole chain through one voice and never meets a stage number, a skill
name they were not told, or a paragraph to read before the choice. The
person may be a junior analyst who sees the process for the first time:
the question and its options alone must say what happens next.

These texts were settled with the plugin's owner line by line.
Use a text as it stands; fill only the facts in `<…>` and the counts.

## The shape

1. **The question in bold, one line, ending with «?»** — no «Вопрос N из
   M», no stage number. A fact the choice needs goes into this line («В
   плане 31 задача», the link to the frames).
2. **No paragraph between the question and the options.** The one
   exception is a list of what a check found (the discrepancies, the
   failed tests): without it the person cannot choose.
3. **Options are the person's own reply**, a letter each: «Да. Проверь и
   задай мне любые вопросы». What the option does is said inside the
   option, never above the list. A plain «Да.» when the question already
   said it all.
4. **`Плюсы:` and `Минусы:` under an option, one short phrase each, only
   when there is one.** A line written for the form's sake is noise; a
   skip that costs something always has its `Минусы:`.
5. **«Остановиться» is always the last letter**, with nothing under it.
6. **Stages are named in words** — «спецификация (SRS)», «экраны», «база
   данных», «ТЗ на экраны», «тесты» — never by number, and a skill's name
   is not shown: «ревью», not `doc-review`.
7. **No «Рекомендую» line and no closing «Ответьте сообщением» line.** The
   pluses and minuses carry the advice. This is the one place
   `question-format.md`'s shape is narrowed; its other rules hold: one
   question per message, no question card, no answer is not an answer, the
   user's own text is an answer.

The stack question has its own form (Design, below). The section «A small change, a new product, no work under way» is the exception to this shape: it starts work rather than
passes from one stage to the next, so its questions keep the title and the closing line of `question-format.md`, and say
in a short paragraph what was found — the person has not seen it yet.

A question this file has no text for (a project-specific fork, a fix plan
after a check) is written in the same shape.

## How transitions are asked

Chosen once per iteration, with the first question that can carry it (`SKILL.md` → Asking before a transition says what each
answer means). Record it at once, so that every later session and another computer read the same answer:
`python3 "<pipeline skill folder>/scripts/subsessions.py" <project> <version> transitions <each | forks>`.

**Under a parent session** it goes with the question about the sessions (`parent-session.md` → The iteration's sessions, An
increment says when):

```text
**Подсессии итерации 1.0.0**

Сейчас: начинаем с бизнес-требований. Уже сделано: ничего.
Осталось:
1. 1.0.0 · 01 бизнес-требования
2. 1.0.0 · 02 SRS
3. 1.0.0 · 03 схема БД — если данные нужно хранить
…

**Какие открыть?** Ответьте «все» или номера нужных этапов. Рекомендую «все»: этап, который вы не выберете, сам не
начнётся — только по вашему сообщению.

**Как спрашивать о переходах между этапами?**

  A. На каждом этапе. Перед следующим этапом всегда спрошу, начинать ли его.
     Плюсы: между этапами есть пауза, чтобы посмотреть результат.
     Минусы: около десяти вопросов, где выбирать не из чего.
  B. Только на развилках и остановках. Где выбирать не из чего, следующий этап начнётся сам, а я назову его одной
     строкой. О порядке этапов, проверках документов, исправлениях, пробелах в документах, комплекте поставки и
     версии спрошу в любом случае.
     Плюсы: меньше вопросов.
     Минусы: чтобы остановиться между этапами, нужно написать «стоп».

Ответьте одним сообщением: например, «все B» или «1, 2, 5 A». Не назовёте букву — буду спрашивать на каждом этапе.
Поменять это можно в любой момент.
```

- The choice is recorded already → the second question and its options are left out, and the last lines are «Ответьте
  сообщением: «все» или номера.»
- No letter in the answer → record `each` and say so under the next line of yours: «О переходах буду спрашивать на каждом
  этапе. Передумаете — напишите «спрашивай только на развилках».»

**An increment under a parent session.** At its start, one line and no question:

«Открываю «1.3.0 · 02 SRS»: начинаем с требований. Остальные этапы назову, когда спецификация покажет, что меняется.»

When its SRS is closed, the same question with what the SRS named in place of the first lines:

```text
**Подсессии итерации 1.3.0**

Спецификация готова. Из-за неё меняются: база данных — новая таблица напоминаний; API — две операции; экран «Бронь».
Не меняется: архитектура — новых частей у системы нет.
Осталось:
1. 1.3.0 · 03 схема БД
2. 1.3.0 · 04 API
…

**Какие открыть?** Ответьте «все», номера нужных этапов или «остановиться». Рекомендую «все»: этап, который вы не
выберете, сам не начнётся — только по вашему сообщению.

**Как спрашивать о переходах между этапами?**

  <варианты A и B — как в вопросе выше>

Ответьте одним сообщением: например, «все B» или «1, 2 A». Не назовёте букву — буду спрашивать на каждом этапе.
Поменять это можно в любой момент.
```

In an increment this is the parent's first question with a place for the choice, so it is here unless it is recorded already;
then the second question goes, and the last lines are those of a recorded choice (above).

**One session, no parent**, or a choice not made before the first question with nothing to choose: that question, with
the choice in its options. «Остановиться» records nothing, and the next such question carries the choice again:

```text
**Переходим к спецификации (SRS)?**

  A. Да. И дальше спрашивай на каждом этапе.
  B. Да. И дальше спрашивай только на развилках и остановках, а где выбирать не из чего — начинай следующий этап сам.
     Плюсы: меньше вопросов. Порядок этапов, проверки документов, исправления, пробелы в документах, комплект
     поставки и версия всё равно остаются за мной.
     Минусы: чтобы остановиться между этапами, нужно написать «стоп».
  C. Остановиться.
```

- A yes with no letter starts the stage, and the choice is settled as under a parent: record `each` and say «О переходах буду
  спрашивать на каждом этапе. Передумаете — напишите «спрашивай только на развилках».»
- The first transition met is a fork (the review of a document, the order of the stages) → it is asked as it stands, without
  the choice: two choices in one question could not be answered by one letter. The choice waits for the first question with
  nothing to choose; until then every transition is a question, so nothing passes unasked.

**The line instead of a question**, in an iteration with «только на развилках и остановках». The stage starts in the same turn,
so the line does not ask for a pause: it names what is ready and what starts, and tells how to stop. «Стоп» works at any
moment, and what is done by then stays (`references/pause-and-resume.md`). `scripts/where_am_i.py` and `subsessions.py …
transitions` print the first form, `whoami` the nested one:

- the next stage starts here — «Архитектура готова, перехожу к заготовке проекта. Остановить можно в любой момент: напишите
  «стоп».»
- the code — «План готов, в нём <N> задач. Пишу код. Остановить можно в любой момент: напишите «стоп».»
- the check of the screens — «Правок по экранам нет, сверяю их со спецификацией. Остановить можно в любой момент: напишите
  «стоп».»
- in a nested session — «ТЗ на экраны готовы. Дальше — тесты, в сессии «1.0.0 · 11 тест-кейсы». Остановить можно в любой
  момент: напишите «стоп» в той сессии.»
- nothing can start yet — «Экраны готовы. ТЗ на экраны ждут API — его делает сессия «1.0.0 · 04 API». Здесь работа
  закончена.»

**«Стоп» written in a nested session whose stage is closed** goes to the parent (`parent-session.md` → The nested session), and
the user gets one line, by what `subsessions.py … show` says is running:

- a stage is running — «Передал: работа остановится в сессии «1.0.0 · 11 тест-кейсы». Сделанное останется.» Two are — both
  are named;
- nothing is — «Сейчас ничего не выполняется, следующий этап не начнётся. Захотите продолжить — напишите «продолжим» в
  сессии «iteration 1.0.0».»

**A change of mind**, in any session and in any words («спрашивай каждый раз», «не спрашивай, если всё понятно»): record it and
confirm in one line — «Дальше спрашиваю только на развилках и остановках.» or «Дальше спрашиваю на каждом этапе.» It holds
from the next close; a question already asked still waits for its answer.

## Requirements

After the business requirements are written:

```text
**Проверить требования на полноту?**

  A. Да. Проверь и задай мне любые вопросы.
     Плюсы: спорные моменты решим сейчас, пока менять их легко.
     Минусы: нужно время на вдумчивые ответы на вопросы.
  B. Нет, переходим к спецификации (SRS).
     Минусы: пробелы всплывут позже, и исправлять будет сложнее и дороже.
  C. Остановиться.
```

```text
**Переходим к спецификации (SRS)?**

  A. Да.
  B. Остановиться.
```

## Specification (SRS)

```text
**Проверить спецификацию на полноту?**

  A. Да. Задай мне вопросы про редкие случаи и ошибки.
     Плюсы: спорные моменты решим сейчас, пока менять их легко.
     Минусы: нужно время на вдумчивые ответы на вопросы.
  B. Нет, идём дальше.
     Минусы: пробелы всплывут позже, и исправлять будет сложнее и дороже.
  C. Остановиться.
```

```text
**Отдать спецификацию на ревью?**

  A. Да. Пусть ИИ-проверяющие найдут противоречия и неясные места.
     Плюсы: ошибки найдутся до того, как по спецификации начнётся работа.
     Минусы: займёт время и потратит часть лимита.
  B. Нет, идём дальше.
     Минусы: ошибки перейдут в экраны и код.
  C. Остановиться.
```

The order question, when the iteration draws or changes screens
(`branch-order.md` says when it is asked and what each answer starts):

```text
**Что делаем сначала: экраны или всё одновременно?**

  A. Сначала экраны. Нарисуй, я посмотрю и скажу, что поменять.
     Плюсы: правки по экранам не придётся переносить в базу данных и API.
     Минусы: проектирование начнётся позже.
  B. Всё одновременно: экраны, базу данных, API и архитектуру.
     Плюсы: быстрее.
     Минусы: после правок на экранах, возможно, придётся переделывать базу
     и API.
  C. Часть работы делает другой человек. Я напишу, что делаем здесь.
  D. Остановиться.
```

## Screens

After the mockups are drawn (`ui-design` → Gate and next stage):

```text
**Посмотрите экраны: <ссылка на Figma>. Всё устраивает?**

  A. Да, всё устраивает.
  B. Нет, есть правки. Сейчас напишу какие.
  C. Остановиться.
```

```text
**Сверить экраны со спецификацией?**

  A. Да.
  B. Остановиться.
```

When that check found discrepancies — each one a line in plain words, no
ids:

```text
**Экраны и спецификация расходятся в <N> местах. Исправить?**
- В спецификации есть ошибка «Заявка уже отозвана», а на экранах её нет.
- Экран «Архив» нарисован, а в спецификации про него ничего нет.

  A. Да, исправь всё и проверь ещё раз.
  B. Давай разберём по одному.
  C. Нет, оставь как есть.
     Минусы: переделывать придётся уже в коде.
  D. Остановиться.
```

## Design: database, API, architecture

```text
**Проектируем базу данных?**

  A. Да.
  B. Остановиться.
```

```text
**Отдать базу данных на ревью?**

  A. Да. Проверь, соблюдаются ли в базе правила из спецификации.
     Плюсы: сейчас базу исправить проще всего.
     Минусы: займёт время и потратит часть лимита.
  B. Нет, идём дальше.
     Минусы: после кода исправлять будет намного дороже.
  C. Остановиться.
```

```text
**Описываем API?**

  A. Да.
  B. Остановиться.
```

```text
**Отдать API на ревью?**

  A. Да. Проверь, все ли ошибки описаны и сходятся ли данные с базой.
     Плюсы: нестыковки найдутся до кода.
     Минусы: займёт время и потратит часть лимита.
  B. Нет, идём дальше.
     Минусы: нестыковки найдутся уже в коде.
  C. Остановиться.
```

After the API, when the screens are drawn and checked, two stages are ready
at once:

```text
**Что делаем дальше: архитектуру или ТЗ на экраны?**

  A. Обе одновременно.
     Плюсы: быстрее.
     Минусы: вопросы по двум темам будут идти вперемешку.
  B. Сначала архитектуру.
  C. Сначала ТЗ на экраны.
  D. Остановиться.
```

When only the architecture can start (no screens, or they are not ready):

```text
**Проектируем архитектуру?**

  A. Да.
  B. Остановиться.
```

**A new project whose stack nobody named yet** gets the stack question instead, whichever way transitions are asked: the
stage begins with it, and its answer is the yes (`clean-architecture-design` → `references/stack-proposal.md` → Asking, the
text too). Asked one after the other, the first of the two would find out nothing. The review of the stage that closes still
comes first; after «Что делаем дальше: архитектуру или ТЗ на экраны?» the stack question is simply the architecture's
first.

Under a parent session the architecture's session asks, because only it knows whether the stack is settled: the user may
have named it in a chat the closing session never saw. So for a new project:

- **the session that closes** asks nothing about the transition and says one line, with either choice, promising no more
  than it knows: «API готов. Дальше — архитектура, в сессии «1.0.0 · 05 архитектура»: если стек ещё не назван, там спрошу,
  на чём писать систему. Остановить можно в любой момент: напишите «стоп» в той сессии.» A stack the user named in its own
  chat it leaves in a file, as any decision before a close: a row «Решить при: архитектура» in its `open-questions.md`
  with their words and the source «(просьба пользователя, YYYY-MM-DD)», so it is not asked again;
- **the architecture's session**, on «начинай»: the stack is open — the stack question; it is a fact — nobody has said yes to
  this stage yet, so with «на каждом этапе» it asks «Проектируем архитектуру?» itself, and with «только на развилках и
  остановках» it starts.

```text
**Отдать архитектуру на ревью?**

  A. Да, проверь все три документа.
     Плюсы: неудачные решения найдутся до кода.
     Минусы: займёт время и потратит заметную часть лимита.
  B. Проверь только главный.
     Плюсы: быстрее и дешевле.
     Минусы: ошибки в двух других останутся.
  C. Нет, идём дальше.
     Минусы: менять архитектуру после кода дороже всего.
  D. Остановиться.
```

An increment that wrote one architecture document asks about that document
only: options A, C and D, with «Да.» for A.

```text
**Создаём заготовку проекта?**

  A. Да.
  B. Остановиться.
```

After the skeleton — always asked, with either choice about transitions, because the project can go on without it:

```text
**Собираем стенды: приложение в Docker, один для проверок и один для разработки?**

  A. Да. Проверь, что на них запускается заготовка.
     Плюсы: каждую задачу можно будет сразу проверить на работающем приложении.
     Минусы: займёт время, нужен Docker.
  B. Нет, идём дальше.
     Минусы: не на чем будет проверять экраны. Автоматических проверок кода тоже не будет. Комплект для сервера
     начнётся со сборки стендов.
  C. Остановиться.
```

When the stands are built, before the branches meet:

```text
**Включить автоматические проверки кода?**

  A. Да.
     Плюсы: сломанный код не попадёт в приложение незаметно.
  B. Нет, не нужно.
  C. Остановиться.
```

In an iteration of the old order (`old-order.md`) the first question is not asked, and the second comes last, after the
instruction for support.

## Screen specs and tests

```text
**Пишем ТЗ на экраны?**

  A. Да.
  B. Остановиться.
```

```text
**Отдать ТЗ на экраны на ревью?**

  A. Да. Проверь, что ничего не забыто.
     Плюсы: программисту не придётся додумывать.
     Минусы: займёт время и потратит часть лимита.
  B. Нет, идём дальше.
     Минусы: забытые случаи всплывут уже в готовом приложении.
  C. Остановиться.
```

```text
**Пишем тесты?**

  A. Да.
  B. Остановиться.
```

```text
**Отдать тесты на ревью?**

  A. Да. Проверь, что каждый тест проверяет именно то, что должен.
     Плюсы: тестам можно будет доверять.
     Минусы: займёт время и потратит часть лимита.
  B. Нет, идём дальше.
     Минусы: тест может проходить, а функция не работать.
  C. Остановиться.
```

## Before the code

```text
**Сверить все документы между собой?**

  A. Да. Найди, где они противоречат друг другу.
     Плюсы: код будет писаться по согласованным документам.
     Минусы: займёт немного времени.
  B. Нет, переходим к плану.
     Минусы: противоречие всплывёт посреди написания кода.
  C. Остановиться.
```

Its discrepancies are asked as the screens check's are («Документы
расходятся в <N> местах. Исправить?», the same four options).

```text
**Составляем план работ?**

  A. Да.
  B. Остановиться.
```

```text
**Пишем код? В плане <N> задач.**

  A. Да.
  B. Остановиться.
```

## Checks

At the end of the code, when both checks are ahead (`two-checks.md` → Starting) — one question for the two:

```text
**Код готов. Проверить приложение и безопасность?**

  A. Да, проверь и то, и другое.
     Плюсы: всё найденное исправим один раз, одним планом.
     Минусы: займёт время и потратит часть лимита.
  B. Только приложение: пройди тесты в браузере.
     Минусы: уязвимость может дойти до пользователей.
  C. Только безопасность.
     Минусы: ошибки на экранах найдут пользователи.
  D. Нет, идём дальше без проверок.
     Минусы: и ошибки, и уязвимости найдут пользователи.
  E. Остановиться.
```

B, C and D are refusals of what they leave out, recorded each by its name. The lines that go with the two checks, none of
them a question:

- one session, the first check is over — «Приложение проверено: не прошли <K> тестов из <N>. Теперь проверяю безопасность, потом
  спрошу, что исправлять.» (nothing failed — «прошли все <N> тестов. Теперь проверяю безопасность.»)
- what to fix is chosen, the other check still runs — «Принято. Исправлять начнём, когда закончится <аудит безопасности |
  проверка приложения>: всё одним планом. Не хотите ждать — напишите «исправляй сейчас»: ту проверку остановлю, и после
  исправлений она начнётся заново.» In one session for both this line is not said: the rows are chosen after the second check.
- nothing to fix here, the other check still runs — «Здесь всё закончено. Ждём <аудит безопасности | проверку приложения>: о
  комплекте для сервера спрошу после неё.» Under a parent session the last clause is «о комплекте для сервера спросит та сессия».
- the audit waits for the stand — «Код прочитан. Осталось проверить находки запросами на тестовом стенде, но сейчас на нём идут
  тесты в браузере. Дождусь их и продолжу сам.»
- the fixes are in — «Исправления внесены. Проверяю ещё раз то, что они затронули: <приложение | безопасность | приложение и безопасность>.»
- a check that was stopped starts over — «Теперь проверяю <приложение | безопасность> заново, с начала: в прошлый раз эту проверку
  остановили.»

The audit waits for the stand, and the browser tests have stopped (`two-checks.md` → Side by side):

```text
**Тесты в браузере стоят уже <N> минут и занимают тестовый стенд, а он нужен проверке безопасности. Ждать их?**

  A. Да. Продолжи тесты, а безопасность закончи после них.
     Минусы: дольше.
  B. Нет, сначала закончи проверку безопасности.
     Минусы: тесты в браузере потом начнутся с начала.
  C. Остановиться.
```

The kit comes next, but a check still runs, its rows wait for a fix, or nobody has looked at the fixes (`deploy-topology` → Step 8).
<Что именно> is the open points of `after_work.py` in plain words, short: «исправления по безопасности никто не проверил ещё раз»,
«тесты в браузере ещё идут».

```text
**Проверки не закончены: <что именно>. Закончить их до сборки?**

  A. Да, сначала закончи проверки.
     Плюсы: на сервер попадёт проверенный код.
     Минусы: займёт время и потратит часть лимита.
  B. Нет, собирай сейчас.
     Минусы: на сервер может попасть ошибка или уязвимость, которую проверка нашла бы.
  C. Остановиться.
```

B is written into the summary, in the check's own row, with the reason: «пропущен — …» for a check that was not finished,
«без перепроверки — …» for one that was not repeated (`references/summary.md`).

The kit's images are not the ones the checks went on (`deploy-topology` → `references/images.md` → The candidate): the checked
ones are gone from this machine, or there was no candidate and the checks went on the stand's own images. A changed Dockerfile is a
change of the program: then the question above.

```text
**Проверки шли на другой сборке: <почему, одной фразой>. Проверить ту, что уйдёт заказчику?**

  A. Да, проверь её.
     Плюсы: заказчик получит то, что проверено.
     Минусы: займёт время и потратит часть лимита.
  B. Нет, отдавай как есть.
     Минусы: сборка могла получиться другой, и ошибку найдут пользователи.
  C. Остановиться.
```

B is written into the summary's «Релиз» row: «проверки шли на другой сборке — <причина>».

One check alone — the other was refused or is done, the product has no screens, an iteration of the old order, a small one:

```text
**Проверить приложение?**

  A. Да. Открой его в браузере, пройди все тесты и покажи, что не работает.
     Минусы: займёт время.
  B. Нет, идём дальше.
     Минусы: ошибки найдут пользователи.
  C. Остановиться.
```

```text
**Не прошли <K> тестов из <N>. Исправить?**

  A. Да, исправь всё и проверь ещё раз.
  B. Давай разберём по одной ошибке.
  C. Нет, оставь как есть.
     Минусы: пользователи столкнутся с этими ошибками.
  D. Остановиться.
```

```text
**Проверить безопасность?**

  A. Да. Найди, где можно получить чужие данные или сделать запрещённое.
     Минусы: займёт время и потратит часть лимита.
  B. Нет, идём дальше.
     Минусы: уязвимость может дойти до пользователей.
  C. Остановиться.
```

What the audit found is asked as the failed tests are («Аудит нашёл <N>
уязвимостей. Исправить?»).

### No stand

The project has no proven test stand — no verify skill, or its first line says «Стенд не проверен» — where a stage needs one. This question takes the place of «Проверить
приложение?», so that one answer settles both; «Проверить безопасность?» follows it, when the audit is ahead too:

```text
**Тестового стенда нет, а приложение проверяется на нём. Собрать стенд?**

  A. Да. Собери стенд и проверь на нём приложение.
     Минусы: займёт время, нужен Docker.
  B. Нет, идём дальше без проверки.
     Минусы: ошибки найдут пользователи.
  C. Остановиться.
```

At the end of the code, when the plan asks for the browser tests:

```text
**Тестового стенда нет, а тесты в браузере запускаются на нём. Собрать стенд?**

  A. Да. Собери стенд и прогони тесты.
     Минусы: займёт время, нужен Docker.
  B. Нет, заканчивай без этих тестов.
     Минусы: ошибки на экранах найдутся позже.
  C. Остановиться.
```

When CI is asked for, its checks need a service, and there is no test stand for it to mirror:

```text
**Тестового стенда нет, а автоматические проверки кода повторяют его. Собрать стенд?**

  A. Да. Собери стенд и включи проверки.
     Минусы: займёт время, нужен Docker.
  B. Нет, обойдёмся без автоматических проверок.
     Минусы: сломанный код может попасть в приложение незаметно.
  C. Остановиться.
```

B is recorded as a refusal of the UI run in the first case, goes into the run report in the second and is a refusal of CI in
the third. After an A in the third, CI follows the stands with no question of its own. Refused at the
skeleton already, the stands are asked about here once more: what is lost is now concrete. On an A the stands stage removes
that refusal, and CI, which fell away with it, is asked about at that stage's close («Включить автоматические проверки
кода?») — before going back to the check the stand was built for.

### A program is missing

A check needs a program this machine does not have, and Docker cannot replace it (`missing-tool.md`):

```text
**Для проверки нужна программа <название>, а её на компьютере нет. Установить?**

<Что она проверяет, одним предложением. Почему не вышло через Docker.>

  A. Да, установи. Выполню команду `<команда>`.
     Минусы: на компьютере появится ещё одна программа.
  B. Нет, обойдёмся. Больше о ней не спрашивай.
     Минусы: <что останется непроверенным и когда ошибка обнаружится>.
```

There is no «Остановиться»: B costs one check, not the stage.

## Launch

```text
**Готовим приложение к установке на сервер?**

  A. Да. Собери всё для установки и напиши инструкцию. На сервер загружу сам.
  B. Нет, пока не устанавливаем.
  C. Остановиться.
```

```text
**Написать инструкцию для поддержки?**

  A. Да.
  B. Нет, идём дальше.
     Минусы: при сбое придётся разбираться с нуля.
  C. Остановиться.
```

## A small change, a new product, no work under way

How a small change goes in (`work` → `references/chat-change.md` → The question says when it is asked and what each answer
starts). The words of the request, the documents with the ids where the old behaviour stands, the stages and the version
are filled from what was found:

```text
**Вопрос 1 из 1. Как вносим правку**

Вы просите: «сделать поле «Отчество» необязательным». Похоже на мелкую правку: один экран, данные в базе не
затрагиваются. Это записано в трёх документах: SRS (FR-12), описание API и ТЗ на экран S-4.

  A. Hotfix (рекомендую). Строки в трёх документах правятся сразу, без ревью документов. Потом исполнитель меняет
     код, ревьюер проверяет эту правку, прогоняются тесты экрана. Плана, ревью плана и итогового ревью кода нет.
  B. Полный цикл, версия 1.3.0. Правка идёт как доработка через все затронутые этапы: три документа, по каждому
     вопрос о ревью → сверка документов между собой → план → ревью плана → разработка с ревью каждой задачи →
     итоговое ревью кода → приёмка затронутых тест-кейсов → аудит безопасности. Дольше, зато правку видят все
     проверки.

Ответьте сообщением: буква или свой текст.
```

- The documents already say it, or say nothing about it: «Документы менять не нужно: в SRS (FR-9) уже записано правильно.»
  Then A starts with «Исполнитель меняет код», B with «План».
- An iteration is open: A ends with «Приёмка и аудит версии 1.2.0 пройдут на своих этапах и проверят и эту правку.»

The version is released and the change alters what it does:

```text
**Вопрос 1 из 1. Как вносим правку**

Вы просите: «дневной отчёт не должен считать отменённые брони». Похоже на мелкую правку: одно место в расчёте, данные
в базе не затрагиваются. Документы менять не нужно: в SRS (FR-9) уже записано правильно. Версия 1.2.0 уже выпущена.

  A. Hotfix с выпуском 1.2.1 (рекомендую). Исполнитель меняет код, ревьюер проверяет эту правку, прогоняются тесты
     отчёта. Плана, ревью плана и итогового ревью кода нет. В конце — вопросы об аудите безопасности и комплекте
     поставки, итог и метка версии: у тех, кто ставит систему, будет новый номер.
  B. Hotfix без выпуска. То же самое в отдельной ветке fix/report-cancelled, номер версии не меняется. Ветку в main
     сливаете вы.
  C. Полный цикл, версия 1.2.1. План → ревью плана → разработка с ревью каждой задачи → итоговое ревью кода →
     приёмка затронутых тест-кейсов → аудит безопасности. Дольше, зато правку видят все проверки.

Ответьте сообщением: буква или свой текст.
```

- The closed version is not in the main branch yet: B adds «Версия 1.2.0 ещё не слита, поэтому вместе с веткой в main
  придёт и она.»
- The user already said «hotfix»: the same question without C, its title «Выпускаем правку отдельной версией?».

A defect in the released version while the next one is open (`work` → `references/chat-change.md` → A defect in the released version):

```text
**Вопрос 1 из 1. Когда пользователи получат исправление**

В выпущенной версии 2.3.0 ошибка: дневной отчёт считает отменённые брони. Версия 2.4.0 в работе: впереди ещё 6 задач
разработки, проверка приложения и аудит безопасности.

  A. Исправить в версии 2.4.0. Исправление станет задачей её плана: код, ревью, тест на эту ошибку. Разработка не
     останавливается. Пользователи получат исправление вместе с 2.4.0, до этого ошибка у них останется.
  B. Выпустить сейчас отдельную версию 2.3.1 только с этим исправлением (рекомендую). Версию 2.4.0 приостановлю, начатое
     сохраню. Исправлю ошибку в коде выпущенной версии, поэтому ничего недоделанного из 2.4.0 к пользователям не попадёт:
     код, ревью, тесты отчёта, вопросы об аудите безопасности и комплекте поставки, итог и метка. Потом перенесу
     исправление в 2.4.0, проверю эту ошибку и там и продолжу разработку. Версия 2.4.0 выйдет позже на это время.

Рекомендую B: по этому отчёту уже считают выручку, и ждать версии 2.4.0 долго.

Ответьте сообщением: буква или свой текст.
```

- No run is under way: A says «Внесу как hotfix: код, ревью, тест на эту ошибку» in place of the sentence about the plan's unit and
  the one after it.
- Documents change: both options name them before the code — «строка в SRS (FR-9), код, ревью…».
- The defect hinders little → «(рекомендую)» stands at A, and the reason is about it: «Рекомендую A: ошибка только в подписи, работе она не
  мешает, а отдельный выпуск задержит версию 2.4.0.»

The defects of an acceptance run that the user chose to fix:

```text
**Вопрос 1 из 1. Как исправляем дефекты приёмки**

Вы выбрали три дефекта. Два похожи на мелкие правки, каждый в одном месте, данные в базе не затрагиваются:
TC-3 — на кнопке «Сохранить» написано «ОК»; TC-12 — поле телефона принимает буквы. Третий, TC-7, идёт через план:
чтобы бронь увидел второй сотрудник, меняются сразу календарь и уведомления.

  A. Hotfix для TC-3 и TC-12 (рекомендую). Исполнитель исправляет каждый, ревьюер проверяет каждую правку,
     прогоняются тесты этих экранов, потом оба тест-кейса проходят ещё раз. Плана, ревью плана и итогового ревью
     кода для них нет.
  B. Всё через план исправлений. План → ревью плана → разработка с ревью каждой задачи → итоговое ревью кода →
     повтор тест-кейсов. Дольше, зато правки видят все проверки.

Ответьте сообщением: буква или свой текст.
```

The sentence after «идёт через план:» is the reason found for that row, one of these: the repair reaches several parts of the
system, as here; the way to do it still has to be chosen («такого механизма в коде ещё нет, и способ нужно выбрать»); tables or
saved data change; a new library is needed; a document has to be redesigned; an audit finding has the same cause («причина та же,
что у находки аудита F2: исправим их одной задачей, с тестом на каждую»).

A hotfix turned out bigger than it looked:

```text
**Вопрос 1 из 1. Как вносим правку: она больше, чем казалось**

Вы просили: «сделать поле «Отчество» необязательным», и мы начали как hotfix. Оказалось, что на отчество опираются
ещё выгрузка отчёта и письма — это две другие части системы. Код не сохранён в git. Строки в документах уже
исправлены и останутся при любом ответе.

  A. Всё равно hotfix. Исполнитель меняет все три места, ревьюер проверяет правку, прогоняются тесты всех трёх
     частей. Плана и итогового ревью кода нет.
  B. Полный цикл, версия 1.3.0 (рекомендую). Начатый код откладываем: он сохранён, с него и с найденного начнём
     работу. Сверка документов между собой → план → ревью плана → разработка с ревью каждой задачи → итоговое ревью
     кода → приёмка затронутых тест-кейсов → аудит безопасности.

Ответьте сообщением: буква или свой текст.
```

- What was found splits into parts that touch different files, and each works without the other → one option more, after B. Not in
  this example: with the field optional and the report untouched, the report breaks. In another, the user asked to correct a name in
  the menu, and it turned up in the letters too: «C. Hotfix для меню, письма — полным циклом. Название в меню исправим
  сейчас: код, ревью, тесты меню. Письма пойдут версией 1.3.0 через этапы из варианта B, начатый для них код сохранён.
  Меню будет готово быстрее, но если части всё-таки окажутся связаны, его придётся править ещё раз.»

The user's words chose the hotfix and the signs hold — one line, no question. Which of the two, the documents decide:

- lines of them change — «Делаю как hotfix: сначала строки в SRS (FR-12) и ТЗ на экран S-4, потом код, ревью и тесты
  экрана.»
- they already say what is asked — «Делаю как hotfix: документы менять не нужно, сразу код, ревью и тесты отчёта.»

Not a hotfix: the documents already describe it, and the code has no mechanism for it yet. An iteration is open — one line, no
question: «Hotfix не подойдёт: в документах это уже описано (SRS, FR-14), но такого механизма в коде ещё нет, и способ нужно
выбрать. Сделаю задачей плана версии 1.2.0.»

No iteration is open — the question about the new version's number, with the same reason above its options:

```text
**Вопрос 1 из 1. Номер новой версии?**

Вы просите: «если письмо не ушло, отправлять ещё раз». Hotfix не подойдёт: в документах это уже описано (SRS, FR-14), но
такого механизма в коде ещё нет, и способ нужно выбрать. Документы менять не нужно, поэтому начнём с плана: план → ревью
плана → разработка с ревью каждой задачи → итоговое ревью кода → приёмка затронутых тест-кейсов → аудит безопасности.

  A. 1.2.1 (рекомендую) — новых функций в документах нет, поэтому меняется последняя цифра.
  B. Остановиться

Ответьте сообщением: буква или свой номер.
```

A new product — the question about the first version's number (`service-version.md` → Opening the iteration), with the
route above its options:

```text
**Вопрос 1 из 1. Номер первой версии?**

Это новый продукт, поэтому пройдём весь путь: требования → спецификация (SRS) → экраны и проектирование → план → код с
проверками → запуск. Этапы, которые ему не нужны, пропустим и скажем какие.

  A. 0.1.0 (рекомендую)
  B. 1.0.0 — сразу первый выпуск

Ответьте сообщением: буква или свой текст.
```

Git cannot tell whether the last closed version is in the main branch (`open_iteration.py` ends with this question,
`plan_state.py` prints `unknown`):

```text
**Вопрос 1 из 1. Версия 1.1.0 уже слита в main?**

По git этого не видно: в main с тех пор меняли те же файлы, а слитая одним коммитом версия выглядит в git так же, как
не слитая. От ответа зависит, с какого кода начинать версию 1.2.0. Посмотреть можно на GitHub: Pull requests → Closed,
есть ли там iteration/1.1.0 с пометкой Merged.

  A. Да, слита. Начинаем с main: там и версия 1.1.0, и всё, что добавили после неё.
  B. Нет, сначала солью. Сливаю iteration/1.1.0 в main на GitHub и пишу сюда, после этого начинаем с main.
  C. Нет, начинаем поверх неё. В версии 1.2.0 будет код 1.1.0, но не будет того, что добавили в main отдельно от неё.

Рекомендации нет: это вопрос о том, что уже сделано.

Ответьте сообщением: буква или свой текст.
```

- C only when the script offers it: a later version is closed — the branch of 1.1.0 is an old base, and the question has A and B.
- The script names files changed after the version's summary → the title is «Версия 1.1.0 слита в main вместе с последними исправлениями?»,
  and the reason: «После итога в версии ещё правили <файлы>. Итог в main есть, а этих правок там не видно: ветку могли слить раньше них.»
  B becomes «Нет, сначала солью ветку ещё раз».
- A fix outside an iteration: «…с какого кода начинать правку», A ends «Правку начинаем с main», and one more option
  stands instead of B and C: «B. Нет. Правку начинаем от метки v1.1.0, и вместе с правкой в main придёт и эта версия.»

«Где я» when no iteration is open:

```text
**Вопрос 1 из 1. Что делаем дальше?**

Версия 1.2.0 закрыта, начатой работы нет.

  A. Исправить или немного поменять то, что уже есть. Напишу, что именно.
  B. Добавить новое: функцию, экран, роль. Расскажу, что нужно.
  C. Пока ничего.

Ответьте сообщением: буква или свой текст.
```

## When the text needs one more line

- **A stage is skipped** (no storage, no HTTP, no screens): one plain line
  before the question, never a question of its own — «Экранов у системы
  нет, поэтому сразу проектируем.»
- **A stage waits or runs elsewhere**: one line before the question — «ТЗ
  на экраны напишу, когда экраны будут нарисованы.», «Базу данных сейчас
  делает сессия «<title>».»
- **«Где я» found a stale or unfinished thing** (`where-am-i.md`): one
  line in plain words — «В новой версии спецификации бронь не длиннее 4
  часов, а база данных построена по прошлой версии.» — then the question
  («Обновляем базу данных?»).
- **A gate the user skipped earlier with findings left**: one line naming
  what is outstanding.
- **Nothing can start here**: say what is waited for and where, then
  «Остановиться» as the only option besides waiting (`next-stage.md`).
