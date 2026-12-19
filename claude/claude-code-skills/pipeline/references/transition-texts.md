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

The section «A small change, a new product, no work under way» is the exception to this shape: it starts work rather than
passes from one stage to the next, so its questions keep the title and the closing line of `question-format.md`, and say
in a short paragraph what was found — the person has not seen it yet.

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
saved data change; a new library is needed; a document has to be redesigned.

A hotfix turned out bigger than it looked:

```text
**Вопрос 1 из 1. Как вносим правку: она больше, чем казалось**

Вы просили: «сделать поле «Отчество» необязательным», и мы начали как hotfix. Оказалось, что на отчество опираются
ещё выгрузка отчёта и письма — это две другие части системы. Код не сохранён в git. Строки в документах уже
исправлены и останутся при любом ответе.

  A. Всё равно hotfix. Исполнитель меняет все три места, ревьюер проверяет правку, прогоняются тесты всех трёх
     частей. Плана и итогового ревью кода нет.
  B. Полный цикл, версия 1.3.0 (рекомендую). Начатый код убираем, найденное берём в работу: сверка документов между
     собой → план → ревью плана → разработка с ревью каждой задачи → итоговое ревью кода → приёмка затронутых
     тест-кейсов → аудит безопасности.

Ответьте сообщением: буква или свой текст.
```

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
