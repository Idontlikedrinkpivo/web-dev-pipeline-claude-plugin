# Output template — domain model (`documentation/architecture/domain.md`)

Read this when writing or editing the domain model (mode `domain`). Use
these sections in this order; skip an empty one with a single line
saying why. This is the **only** home of every business rule: the
invariant table lives here and nowhere else. Scenarios cite its rows by
rule id; the foundation maps its named errors to HTTP.

The notes under each heading are writer instructions, not text to copy.
How to design an entity, row shapes of the invariant table, value
objects, when anemic is fine: `rich-entities.md`. `<версия>` is the open
iteration's service version (on greenfield the first iteration's number, usually `0.1.0`); each pin names the
version of the source it was read at.

```markdown
---
version: <версия>
updated: YYYY-MM-DD
sources:
  - documentation/requirements/srs/srs.md@<версия SRS>
  - documentation/db/schema.md@<версия схемы>
  - documentation/architecture/architecture.md@<версия фундамента>
---

# Доменная модель: <система / фича>

## Журнал изменений

| Версия | Дата | Изменение | Тип | Кого затрагивает |
|---|---|---|---|---|
| <версия> | <дата> | первый выпуск | — | — |

## 1. Объекты-значения
Без вступительного абзаца. Таблица или по подзаголовку на тип: Тип ·
Файл (`<root>/<area>/domain/…`, общий — `<root>/shared/domain/…`) · Правило на входе (SRS id) · Эскиз сигнатуры.
Мелкие типы с одним правилом на входе, своего id нет. Правило
`from(raw)` видно в сигнатуре, не пересказывать прозой. Календарная
граница («день», «квартал», «через N дней») — метод объекта-значения,
никогда не `Clock`.

## 2. Сущности
Заголовок — `### <Name> (сущность) — \`<root>/<area>/domain/<file>.<ext>\``,
с настоящим расширением стека. Под заголовком одна фраза «что это» и
эскиз в TS-подобной нотации (поля, состояния, методы, которые
отказывают; `create`, `reconstruct` — «восстанавливает из БД как есть,
без повторной проверки create»). Кто какой код статуса может поставить —
методами, не полным перечнем кодов (коды и подписи — таблица
«Закрытые наборы значений» в `schema.md`). Под эскизом одна строка `Поля также в:` —
пути к модели хранения, мапперу, моделям чтения и wire-схеме, производные
с пометкой `(генерируется)`.

## 3. Именованные ошибки
Таблица: Ошибка · Поднимает (метод сущности / VO, или шаг сценария для
`…NotFound` / `Forbidden`) · Когда · Правило (SRS id). Здесь — каждое имя,
которое могут вернуть сценарии; сценарии их не переопределяют. Статус HTTP
не писать — он в фундаменте, §4. Каждая ошибка — свой тип с полем-меткой
(`kind`), а у сбоя внешнего вызова — и с причиной: пустые классы компилятор не
различает, и пропущенная ветка уходит молча.

## 4. Инварианты
Таблица без вступления и без абзаца под ней: Правило → Владелец → Где
проверяется → Ограничение в схеме (`none` / `CHECK` / `UNIQUE` / `FK`) →
Исход → Кто ещё применяет. Ячейка «Правило» начинается с id из SRS (`BR-3: …`), дальше слова
требования. Колонка «Ограничение в схеме» повторяет готовую схему,
тесты пишутся по «Где проверяется»; это правило писателя, в файл не копировать.

## 5. Проверки границ
Только если есть. Таблица Правило → Форма → Доказательство, без абзаца
«зачем отдельная таблица». Сюда же строка: сценарий не отдаёт сущность в
HTTP (или решение отдавать, со ссылкой на строку «Ключевых решений»
фундамента).

## 6. Что не сущность
Сами факты, строкой на существительное из SRS, которое не стало
сущностью: чем оно стало (объект-значение, модель чтения, колонка, внешний
справочник) и почему. Без фразы «иначе писатель заведёт пустые сущности».

## 7. Глоссарий → типы
Таблица: Термин SRS (дословно) · Тип · Где (`<root>/<area>/domain/…`, модель чтения
области, внешний). Один термин — один тип; синоним из SRS — строка,
указывающая на тот же тип.
```

## Column rules of the invariant table

These stay in the skill; the file never glosses them.

| Правило | Владелец | Где проверяется | Ограничение в схеме | Исход | Кто ещё применяет |
|---|---|---|---|---|---|
| SRS id first, then the requirement's words, capital first letter; column is «Правило», never «Правило (цитата)» | type that holds the data | method or constructor that refuses, same signature as in the sketch | `none` / `CHECK` / `UNIQUE` / `FK`, copied from the schema document | named error (from §3), resulting state, or derived value | every other place that must apply the same rule — a query's filter, a screen's form or its buttons, another module — and how it gets the rule from its owner; `—` when none |

- «Где проверяется» is always an entity or value-object method. Never a
  use case, controller, adapter, `Clock`, or the word `database`.
- «Ограничение в схеме» copies the schema: `CHECK`, `UNIQUE`, or `FK` when
  that document created the constraint, `none` when it left the rule to
  the entity. Do not add a constraint the schema does not have.
- «Кто ещё применяет» makes a copy impossible to miss. A query, a screen or another module never re-types the rule:
  it imports the owner's constant or value object (a status list exported by the domain module, a shared email or
  URL value object in `shared/domain`), or receives the result from the server (the allowed actions in a response —
  a contract field, so the OpenAPI carries it). A rule a screen must apply before the server answers (a form's
  format check) names the one frontend module that mirrors it and the test that compares the two. In the
  room-booking sample, the row for NFR-4 (a resident cancels only their own bookings) reads
  «Расписание: «Отменить» у резидента — по полю `is_mine` ответа», so the screen never re-derives ownership; the
  row for BR-2 (30-minute steps inside working hours) names the booking form's check module and the test that
  compares it with the domain rule.
- Immutability and at-most-once rules are rows too.
- Assumed rows tag `(ДП-n)` and point at
  `documentation/architecture/open-questions.md`.

## Where each BR lands

Every `BR-n` of the SRS lands in exactly one place, its id first in the
cell: a row of §4 (domain rule), a row of §5 (boundary rule), or the
«Доступ» row of the scenario that guards it (access policy — in the
scenarios document of that area). A BR left only in prose, in a
scenario's Ошибки, or in an adapter is lost to the tests.
