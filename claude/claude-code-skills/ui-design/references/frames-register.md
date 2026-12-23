# Frames register — template and example

Read before writing `documentation/ui/frames-register.md` (or
`documentation/ui/<product>/frames-register.md` when there are several UI
products) the first time. Later runs edit the existing file in place and
keep its shape.

## Template

```markdown
---
title: <Продукт> — реестр кадров
updated: YYYY-MM-DD
sources:
  - documentation/requirements/srs/srs.md@<версия SRS>
---

# <Продукт> — реестр кадров

Не контракт: карта макета. Номера экранов S-n назначает дизайн; ТЗ на экран
(`screen-spec`) ссылается сюда. Как выглядит экран — только в Figma.

- **Figma:** <figma.com URL> (fileKey `<key>`)
- **Дизайн ведёт:** мы | дизайнер с плагином | дизайнер без плагина
- **Кадры рисует:** ui-design | дизайнер
- **Тип продукта:** B2B | B2C | по областям: <область — тип>, …
- **Размеры:** <основной Ш×В>, <другие Ш×В> — `1920×1080 (16:9), 1680×1050 (16:10), 2560×1080 (21:9)`; в
  старом реестре строка «Ширины» — одни ширины, высота любая
- **Доступность:** WCAG 2.2 AA
- **Визуальное направление:** «<имя>» — primary <hex>, <шрифты>, плотность <компактная | обычная>, тема <светлая | светлая и тёмная>; токены — страница `🎨 Tokens`; выбрано YYYY-MM-DD; отклонены: «<имя>», … | по библиотеке <имя> | по кадрам файла | по макетам дизайнера | отказ — нейтральная палитра, YYYY-MM-DD
- **Компоненты:** Button, Input, Field, Dialog, Icon, <ещё те, что есть на экранах: Select, Checkbox, Table, …>        ← только при «Кадры рисует: ui-design» и без библиотеки
- **Система в Figma:** проверена YYYY-MM-DD — ошибок нет, замечаний N · Tokens <nodeId> | ошибок N — вопросы в open-questions.md · Tokens <nodeId> | по библиотеке <имя> | не приводилась — отказ YYYY-MM-DD        ← только при «Кадры рисует: ui-design»
- **Слои по действиям:** да | нет        ← только при «Кадры рисует: дизайнер»
- **Прежние кадры:** страница «<имя>» — <кто рисовал>; не используются        ← только после «нарисовать заново»

## Экраны

| S-n | Экран | Сценарии | Акторы | Кадр | Состояния | Вложенные шаги | Статус |
|---|---|---|---|---|---|---|---|
| S-1 | <объект или задача> | UC-…, UC-… | A-… | <nodeId> | <состояние> → <nodeId><br><состояние> → <nodeId> | M1 <назначение> → <nodeId><br>… | черновик \| готово к разработке |

## Общие состояния

| Состояние | Когда | Кадр |
|---|---|---|
| Сессия истекла | <смысл, из SRS или NFR> | <nodeId> |
| Слишком много запросов | … | <nodeId> |
| Ошибка сервера | … | <nodeId> |
| Нет сети | … | <nodeId> |

## Решения по контрасту        ← только когда владелец решил оставить пару цветов

| Файл | Режим | Роль | Цвет | Фон | Цвет фона | Порог | Причина | Дата |
|---|---|---|---|---|---|---|---|---|
| <ключ файла> | Light | <роль текста или границы> | #RRGGBB | <роль фона> | #RRGGBB | 4,5:1 | <причина словами владельца> | YYYY-MM-DD |
```

Cell rules:

- **Визуальное направление** — written by the visual-direction step
  (`references/visual-direction.md`); a restyle adds `прежнее: «<имя>»`.
  Without a chosen direction it says whose look the frames follow — `по
  библиотеке <имя>`, `по кадрам файла` (frames drawn before the step
  existed), `по макетам дизайнера` — or `отказ — …` when the user declined
  the step, so a later run neither asks again nor mistakes it for «not
  chosen yet».

- **Figma** — the `fileKey` is what the Figma check compares with the file it
  read; without it a reading of another file goes unnoticed.

- **Компоненты** — the types of elements the screens hold, by the component
  names of `frontend-design` → `references/figma-system.md` §4, always with
  the core (`Button`, `Input`, `Field`, `Dialog`, `Icon`); written with the
  screen set (`SKILL.md` → Screen set), extended when a run adds a type. The
  packet's `COMPONENTS` is this line, and the check asks for each name in it.
  In an older register without the line it asks for the core only.

- **Решения по контрасту** — the pairs below the contrast threshold the
  owner chose to keep. `figma_audit.py check --register` prints the row
  ready, with the exact colours (`#RRGGBBAA` when a colour has alpha); only
  the reason is written in. The row holds while the file, the mode, the
  roles, both colours and the threshold stay the same; after any of them
  changes the pair is an error again. How it is asked —
  `references/system-mode.md` → The contrast question.

- **Система в Figma** — written by the Figma check after every drawing run
  (`references/figma-check.md`) and by System
  (`references/system-mode.md`): the date and what `figma_audit.py check`
  left; «ошибок нет» only when it exited 0, so with every weak colour pair
  fixed or in «Решения по контрасту». `Tokens <nodeId>` is the page id on the
  report's «Tokens:» line — `plan`'s theme unit cites it. An older register without the line is a file drawn before the
  two-layer design system; `upgrade-docs` offers System for it.

- **Экран** — the object or job, never a widget (`Мои брони`, not
  `Таблица броней`).
- **Сценарии** — UC ids only; the flows inside a use case are covered by the
  frames, checked by Полнота макета, not listed here.
- **Состояния** — every non-Default state frame: `Loading`, `Empty`,
  `Error`, `Forbidden`, and named ones for flows (`Отменена (UC-3 Alt-1)`).
  A state the screen cannot have is absent, not `—`. A narrow size of
  **Размеры** drawn for the screen is a frame here too, as `<Ш×В> → nodeId`
  (`375×812 → 12:48`; in an older register `375 → 12:48`): the table has no
  size column, and the number tells it from a state. A desktop size of
  another aspect ratio has no frame — the build fills it by the responsive
  rules and checks it.
- **Вложенные шаги** — `M<n> <назначение> → nodeId`, numbered per screen,
  append-only.
- **Статус** — `черновик` until the frames resolve and the screen's
  completeness items pass; then `готово к разработке`. A screen dropped by a
  redesign keeps its row: `черновик`, «снят в редизайне YYYY-MM-DD», frames
  in `🗄 Архив`.
- No `operationId`, column, HTTP status, or description of looks in any
  cell.

States and nested steps sit one per line in their cell (`<br>` between them), never a run joined by «;» — a screen with fifteen states is otherwise unreadable (`doc-versioning` → `references/readable.md`).

## Example

```markdown
---
title: Бронирование переговорных — реестр кадров
updated: 2026-10-04
sources:
  - documentation/requirements/srs/srs.md@0.1.0
---

# Бронирование переговорных — реестр кадров

Не контракт: карта макета. Номера экранов S-n назначает дизайн; ТЗ на экран
(`screen-spec`) ссылается сюда. Как выглядит экран — только в Figma.

- **Figma:** https://www.figma.com/design/AbC123/Rooms (fileKey `AbC123`)
- **Дизайн ведёт:** мы
- **Кадры рисует:** ui-design
- **Тип продукта:** B2B
- **Размеры:** 1440×900, 375×812
- **Доступность:** WCAG 2.2 AA
- **Визуальное направление:** «Хвойный тихий» — primary #1F6F5C, Onest, плотность компактная, тема светлая; токены — страница `🎨 Tokens`; выбрано 2026-10-04; отклонены: «Тёплый графит»
- **Компоненты:** Button, Input, Field, Dialog, Icon, Select, Table, Skeleton, Banner, Empty state
- **Система в Figma:** проверена 2026-10-05 — ошибок нет, замечаний 2 · Tokens 8:2

## Экраны

| S-n | Экран | Сценарии | Акторы | Кадр | Состояния | Вложенные шаги | Статус |
|---|---|---|---|---|---|---|---|
| S-1 | Вход | UC-1 | A-1, A-2 | 10:2 | Error → 10:9<br>375×812 → 10:14 | — | готово к разработке |
| S-2 | Расписание переговорных | UC-2, UC-4 | A-1 | 12:34 | Loading → 12:40<br>Empty → 12:41<br>Error → 12:42<br>Занято (UC-4 Exc-1) → 12:44<br>375×812 → 12:48 | M1 Новая бронь → 12:50 | готово к разработке |
| S-3 | Мои брони | UC-3, UC-5 | A-1 | 14:1 | Loading → 14:6<br>Empty → 14:7<br>Error → 14:8<br>375×812 → 14:12 | M1 Отмена брони → 14:20<br>M2 Продление → 14:24 | готово к разработке |
| S-4 | Переговорные | UC-6, UC-7 | A-2 | 16:1 | Loading → 16:5<br>Empty → 16:6<br>Error → 16:7<br>Forbidden → 16:8 | M1 Новая переговорная → 16:11 | черновик |

## Общие состояния

| Состояние | Когда | Кадр |
|---|---|---|
| Сессия истекла | сессия закончилась, введённое сохраняется до повторного входа (NFR-4) | 20:1 |
| Слишком много запросов | система временно ограничила запросы | 20:5 |
| Ошибка сервера | запрос не выполнен по вине системы | 20:9 |
| Нет сети | соединение потеряно | 20:13 |

## Решения по контрасту

| Файл | Режим | Роль | Цвет | Фон | Цвет фона | Порог | Причина | Дата |
|---|---|---|---|---|---|---|---|---|
| AbC123 | Light | muted-foreground | #737373 | muted | #F5F5F5 | 4,5:1 | серый из брендбука, подписи второстепенные | 2026-10-05 |
```

`open-questions.md` beside it, for the S-4 draft:

```markdown
# Открытые вопросы

Не источник поведения. Контракт — соседний файл.

| Вопрос | Класс |
|---|---|
| S-4: нет кадра для UC-7 Exc-1 (переговорную с будущими бронями нельзя удалить) — дорисовать состояние или вложенный шаг? | Блокирует старт |
```
