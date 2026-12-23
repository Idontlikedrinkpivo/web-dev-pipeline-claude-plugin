# Dates and times

Read when the work settles, stores, sends, shows or tests a date or a time that means something to the user (the stamp of
a log line does not). The SRS decides and every later stage carries its decision on: a stage that picks a clock by itself
moves a value by hours or by a day, and nobody notices until two people compare it.

## The three kinds (everyone)

| Kind | What it is | Stored and sent | Shown |
|---|---|---|---|
| **момент** | one instant for all: «создана», «оплачено» | an instant | on the clock the SRS names |
| **дата без времени** | a calendar day: «дата рождения», «срок договора» | a date, no time, no zone | the same day for everyone |
| **время в месте** | on the clock of a place: «бронь с 10:00 в переговорной офиса в Новосибирске» | a one-off — an instant and the place's zone; a repeating one — a schedule | on the place's clock, whoever looks |

A zone is a name from the IANA list (`Europe/Moscow`), never an offset («UTC+3»), also where clocks are never moved: a
country changes its offset by law, and only the name follows.

## What the SRS settles (SRS writer)

Once per group of events with the same meaning, in the Glossary row of its term or in one BR the others cite. Take the
fewest groups that really differ: all «создано» and «изменено» of a product are usually one.

- **Kind and clock** — whose clock, and where its zone comes from: the user — the profile (the device, when the time is only
  shown and nothing is counted by it); the organisation — its setting; a place — the place's field.
- **Day boundaries**, when a rule says «сегодня», «до конца дня», «в течение 3 дней» — whose day, and whether the last day
  counts. A дата без времени has no zone, but a deadline on it needs this too: somebody's midnight ends it.
- **Repeats**, when the event repeats («каждый понедельник в 9:00») — the local time is what is promised, and the instant of
  each meeting follows from it: the time, the first date, the rule, the zone. A one-off event gets no repeat.
- **Clock changes**, only when a zone of the product moves its clocks (Berlin does, the Russian zones do not) — what happens
  to a local time that is skipped in spring and to one that comes twice in autumn.

For example: «Дата платежа — момент, по часам организации (пояс — её настройка). «Оплатить до 15 марта» включает весь этот
день». What the source does not say is the user's choice: one row per group in `open-questions.md` («По чьим часам
дата платежа — сотрудника, организации или офиса?»), class `Решить при: схема БД` (`API` when the product stores nothing),
source `(спросить пользователя, YYYY-MM-DD)`.

## The question «По чьим часам» (session)

One per group, by `pipeline` → `references/question-format.md`. Put in the product's own event and cities, leave out an
option the product has nothing for, and recommend by use: a date in reports or a common deadline — the organisation; an
event in an office or a warehouse — the place; a personal reminder — the user. The answer goes into the SRS as a changed
decision (`pipeline` → `references/decision-changes.md`). **An SRS without these decisions** is not gone through whole: ask
only about the groups this work touches.

```text
**Вопрос N из M. По чьим часам показывать дату и время платежа**

Платёж прошёл 14 марта в 21:30 по Москве. В Новосибирске в эту минуту уже 01:30 15 марта, и сотрудники двух офисов могут
увидеть у одного платежа разные даты. По тем же часам (часовому поясу) система будет считать «сегодня» и «до конца дня».

  A. По часам того, кто смотрит — у каждого своё местное время, пояс берётся из его профиля. Дата одного платежа у двух
     сотрудников может отличаться.
  B. По часам организации — дата у всех одна, пояс задаётся один раз в настройках организации. (рекомендую)
  C. По часам офиса, который принял платёж — дата у всех одна, пояс берётся из карточки офиса.

Рекомендую B: дата платежа попадает в отчёты и должна быть у всех одинаковой.

Ответьте сообщением: буква или свой текст.
```

A clock change is a separate question, and only where it happens: a skipped 02:30 moves to 03:30 or that meeting is left
out; of a 02:30 that comes twice, the first or the second is taken. Recommend 03:30 and the first, as iCalendar does.

## Rules for the code (developer)

- A дата без времени stays a date from the database to the screen; it never becomes midnight UTC.
- Format with an explicit zone, the one the SRS names; with none given, the server's or the browser's gets in.
- Count day boundaries on the server, in the named zone: from the start of the day up to, not including, the start of the
  next. Not `23:59:59` and not «plus 24 hours»: a day with a clock change has 23 or 25.
- A repeating schedule keeps the local time, the first date, the rule and the zone. The instant of each meeting is computed
  from them, and the future ones again when the schedule or the zone's rules change.
- The current time comes from a clock a test can replace, and the zone is a parameter: a test sets both.

## Boundary examples (tests, plan, review)

Take the rows the work touches and put in the product's own zones; compute the new values, do not guess them.

| Case | Given | Expected |
|---|---|---|
| Two zones around midnight | the instant `2026-03-14T18:30:00Z` | Moscow — 14 марта, 21:30; Novosibirsk — 15 марта, 01:30; «сегодня» differs the same way |
| End of the day | «до 15 марта», that day included | Moscow clock: `2026-03-15T20:59:59Z` is in time, `2026-03-15T21:00:00Z` is late; Novosibirsk clock: late from `2026-03-15T17:00:00Z` |
| Date without a time | `2026-03-15`, a user in New York | 15 марта; 14 марта means it was read as midnight UTC |
| Time at a place | 10:00 on `2026-03-16`, an office in Novosibirsk, a user in Moscow | the instant is `2026-03-16T03:00:00Z`; the user sees 10:00, not 06:00 |
| Repeat over a clock change | Mondays at 09:00, Berlin, from `2026-03-23` | `2026-03-23T08:00:00Z`, then `2026-03-30T07:00:00Z`: 09:00 both times, not 10:00 |
| Skipped time | 02:30 on `2026-03-29`, Berlin | 02:00 becomes 03:00, so 02:30 does not exist; moved to 03:30 it is `2026-03-29T01:30:00Z`, or as the SRS decided |
| Time that comes twice | 02:30 on `2026-10-25`, Berlin | `2026-10-25T00:30:00Z` is the first, `2026-10-25T01:30:00Z` the second; which one — the SRS |
