# The texts of gate and transition questions

Read before asking any gate or transition (`SKILL.md` → Asking before a
transition). Every such question is taken from here, so the person walks
the whole chain through one voice and never meets a stage number, a skill
name they were not told, or a paragraph to read before the choice. The
person may be a junior analyst who sees the process for the first time:
the question and its options alone must say what happens next.

These texts were settled with the plugin's owner line by line (2026-12-10).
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

A question this file has no text for (a project-specific fork, a fix plan
after a check) is written in the same shape.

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

```text
**Включить автоматические проверки кода?**

  A. Да.
     Плюсы: сломанный код не попадёт в приложение незаметно.
  B. Нет, не нужно.
  C. Остановиться.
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
