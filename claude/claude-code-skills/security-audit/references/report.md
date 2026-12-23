# The report — `security-audit.md`

Read before creating the report (Progress and report). It lives in
`documentation/plans/<version>/`, in git with the folder; it is the stage's progress
file and its result. The first line is the verdict, so `pipeline` and
`deploy-topology` read it like the other check reports.

````markdown
Verdict: идёт аудит
# Аудит безопасности — итерация 1.2.0

```text
██████████████████████████████████████████████████████████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 62%
```

Сделано: 5 из 8 · P0 0 · P1 2 · P2 3 · P3 1

| Шаг | Статус | Итог |
|---|---|---|
| Зависимости (osv-scanner) | ✅ готово | 2 уязвимости, 1 в коде прода |
| Секреты (gitleaks) | ✅ готово | 0 |
| Шаблоны (semgrep) | ✅ готово | 7 срабатываний → разбор |
| Область «Бронирования» | ✅ готово | P1 1 |
| Область «Обслуживание» | 🔍 аудит | |
| Приложение целиком | ⏳ ждёт | |
| Проверка находок | ⏳ ждёт | |
| Живая проверка (Shannon) | ⏳ ждёт | |

## Матрица доступа

| Операция | Метод и путь | Кто может | Чьи данные | Проверка в коде |
|---|---|---|---|---|
| `cancelBooking` | POST /bookings/{booking_id}/cancel | автор брони (BR-4) | владелец брони | ❌ F2 — владелец не проверяется |
| `viewMyBookings` | GET /me/bookings | резидент | свои | ✅ `my-bookings/adapters/http/routes.ts:21` |

## Находки

| F | Важность | Где | Что | Решение |
|---|---|---|---|---|
| F2 | P1 | `bookings/application/cancel-booking.ts:34` | любой резидент отменяет чужую бронь: `POST /bookings/<чужой id>/cancel` — подтверждено вживую (Shannon) | исправить |
| F4 | P2 | `bootstrap/error-handler.ts:12` | в ответе 500 — текст SQL-ошибки | в отчёт |

Под таблицей — каждая P0/P1 подробно: как воспользоваться, что нарушает,
как исправить, и чем подтверждена: ответ стенда на запрос — или «запросом
не проверено: стенда нет» («…: стенд не освободился», когда приёмку не дождались). Находка, которую нашёл или подтвердил Shannon,
помечена «Shannon» или «подтверждено вживую (Shannon)», с его запросом.

Строка «Живая проверка (Shannon)»: `⏳ ждёт` до вопроса; `🔄 в работе` во
время прогона; `✅ готово` — «подтверждено N · новых M · отклонено K»;
`⏭ пропущено: отказ` | `⏭ пропущено: не настроен` | `⏭ пропущено: без
пользователя` (`references/live-pentest.md`).

## Образы

| Образ | CRITICAL | HIGH | Что закроет обновление базового образа |
|---|---|---|---|

## Принятый риск

| F | Почему принят | Кто решил |
|---|---|---|

## Отклонено при проверке

| F | Почему не подтвердилось |
|---|---|

Состояние: аудитор области «Обслуживание» · обновлено 2026-10-08 14:20 +03:00
````

The first line moves `идёт аудит` → `PASS · коммит <sha>` or `FIX · коммит <sha>` (open P0/P1): the commit whose code was
read. Under it, once the user has answered, «Исправить: F2, F5» (numbers, also when the answer was «всё») or «Исправить: нет — <причина>»; an audit stopped for
fixes the user did not want to delay says `остановлен до исправлений`, keeps no `resume-audit.md` and later starts over; `after_work.py` reads both
(`pipeline` → `references/two-checks.md`). Next comes «Сборка: …», the candidate this audit speaks of, as `python3 scripts/candidate.py line`
prints it, or «Сборка: кандидата нет — <причина>» — already while the audit is on; a re-audit rewrites it. An open
P0 adds `· релиз заблокирован`; the user's «собирать всё равно» is written
under «Принятый риск» with the date. A scanner that did not run adds
`· не запускался: <сканер>` to the verdict line.

Rows: `⏳ ждёт`, `🔄 в работе` (a scanner), `🔍 аудит` (an auditor
dispatched), `✅ готово`, `⏭ пропущено: не запускался — <причина>`. The page computes the bar
from the rows: `✅` and `⏭ пропущено: не запускался` count whole, `🔍` two thirds, `🔄` a third. «Решение» per finding: `исправить`, `риск принят`,
`отложено`, `в отчёт` (P2/P3).

The section «Образы» holds the scan of the candidate (`scan/summary.txt` in the folder `python3 scripts/candidate.py folder` prints), and
`deploy-topology` rewrites it when the kit is scanned again with a fresh database: image, the CRITICAL and HIGH count (the lower levels are in `scan/summary.txt`), what the base image
update fixes.

A re-audit after a fix plan turns the first line to `идёт повторный аудит · прошлый: FIX, коммит <sha>` and removes
«Исправить: …»; its verdict names the new commit, with «· после исправлений затронутого нет» when nothing needed a look. The section
«Находки» then starts with a line of what was looked at, a new one per round:
«Перепроверено после исправлений 6e96d58..a41c07b: F2, F5; операции `POST /orders`, `GET /orders/{id}`; настройки входа; сканеры
зависимостей и секретов.» Nothing touched → the same line says what the commits changed: «…: менялись только подписи
экрана заявки — операций, запросов, настроек и зависимостей не задето». It
rewrites the rows it re-ran, marks fixed findings `✅ готово: <commit>`, and keeps the rest. This
file is the one exception to `pipeline` → `references/progress-files.md`'s
«a new run of the same stage rewrites the file»: it is the audit's result as
well as its progress, and the accepted risks, the user's answers and the
fixed findings are the record `deploy-topology` reads before the release.
Finding numbers continue the sequence; a fixed or rejected number is never
reused.
