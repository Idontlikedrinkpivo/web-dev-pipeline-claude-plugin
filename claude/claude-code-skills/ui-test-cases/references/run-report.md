# Run report — `test-run.md`

Read before the session creates the report of mode run, and by the runner
before its first edit of it. It is the one place for the report's shape:
`SKILL.md` → Mode run and `references/runner-prompt.md` point here instead
of repeating it.

## Where and what

`documentation/plans/<version>/test-run.md`, in the version folder of the
current iteration — the open `plans/<v>/` folder, the one without
`summary.md` (several UI products: one file part per product, each shaped
as below).

**Every run and every repeat is its own section, one under the other, each
with its own table and its own bar** — nothing is rewritten in place. A
reader sees at the top where the whole set stands and, below, what each
run and each repeat did; the page (`test-run.html`) draws every bar at its
top, labelled by its section's heading: «Общий итог», then «Прогон 1 —
затронутые кейсы», «Прогон 1 · повтор 1 — …», «Прогон 2 — после исправлений
…», «Полный набор перед меткой».

1. **The top — «Общий итог».** Under the title, the main bar and its count
   line, no table: the share of automated cases that pass **by their
   latest result** in any section below — ⌊passing × 100 / (the cases the
   report holds − не автоматизированы)⌋; a case outside every scope this
   iteration is not counted until the close's full set runs it. It grows as a run's cases pass and again with every
   repeat that turns a case green, so the user watches the one number that
   matters climb. The unit here and in every table is the case in one browser
   (Browsers in the report): 20 cases in two browsers are 40. Cases that cannot be automated are left out of the
   percent, so a run with no failures shows 100%; blocked cases stay in it —
   they are a gap to close. The count line: «Общий итог: проходят N из M
   автоматизированных · не проходят … · заблокировано … · не
   автоматизированы …». While anything runs, a line under it says what:
   «Сейчас: прогон 2 — 80 из 104». Then «Браузеры:» with its list.
2. **«## Прогон 1 — затронутые кейсы · коммит <sha> · идёт | завершён»**
   («все кейсы» in the project's first iteration). Under the heading the
   scope line, from `affected_cases.py`: «Объём: 14 из 55 — экраны S-1, S-4
   (ТЗ изменено), операции cancelBooking, bookRoom, blockRoom, упал в прошлый
   раз 1» — so a reader sees why the other cases are not here. Under it, when
   the runner wrote tests it did not run: «Написано, ещё не запускалось: 3 —
   TC-44, TC-45, TC-51; запустит полный набор перед меткой». Its bar
   is the share of the run's cases checked; its count «Проверено: N из M ·
   успешно … · не прошли … · заблокировано … · не автоматизированы …»; its
   table holds every case once in each browser (each case × browser, and ×
   mode where there are modes, its own row) with the result **of this run**. When the run ends, the table stays as it is: a
   case that passes in a later repeat keeps its `❌ не прошёл` here and
   shows its new result in that repeat's table.
3. **«## Прогон 1 · разбор упавших»** — pass 2, under the run, its bar the
   share triaged, «Разобрано: N из M» with the results so far, one row per
   failed case.
4. **«## Прогон 1 · повтор <n> — <what kind>»** — every repeat (a pause for
   a shared break, a round of test fixes in pass 2) — the moment it starts:
   - «Что исправлено перед повтором:» in plain words and with how many tests
     («исправлено 18 тестов: кнопки искались по тексту вместо роли»);
   - «Что повторяется:» — which cases and where they came from («54 кейса,
     не прошедших в повторе 1»);
   - its bar over just those cases, and «Повторено: N из M · прошли … ·
     снова не прошли …»;
   - its table: `TC | Кейс | Браузер | Было | Статус | Комментарий`, «Было» the case's
     result before this repeat;
   - at the end «Итог повтора:» — what the numbers mean («30 падений были
     ошибками в тестах, теперь проходят; 17 — дефекты приложения, 7 — в
     повтор 3»), and the heading gets «· завершён»;
   - «· коммит <sha>» in its heading when a commit came in since the run's
     own (a case rewritten by a decision): without it the repeat counts as
     done on the run's code, and the close asks for the case once more.
5. **«## Прогон 2 — после исправлений <what> · коммит <sha>»** — a later run
   in the same iteration (after a fix plan, after changed decisions) is
   appended under everything before it, never written over it: the fix
   plan cites this file's rows. «Что исправлено:», «Что прогоняется:» (the
   cases and why: the failed ones plus the cases of the screens the fix
   plan touched), then its bar, count and table as in run 1, its own
   разбор and повторы under it as «Прогон 2 · …».
6. **«## Полный набор перед меткой · коммит <sha>»** — the iteration's
   close, before the tag (`pipeline` → End of the pipeline): the cases
   that have not passed on the final code in every chosen browser
   (`affected_cases.py --rest`): no run took them, a browser is missing, or
   the code of their screen, or what the program is built from, changed after
   they passed.
   «Объём: 41 из 55 — 38 не входили ни в один прогон, 3 на экранах,
   изменённых после прогона 2», then bar, count and
   table as in run 1, its разбор and повторы as «Полный набор · …». Its
   `❌ дефект приложения` rows go to a fix plan like any run's; the tag waits
   for them, and after the fixes `--rest` names what to run in one more such
   section. A failed case the user left does not come back while «Исправить:»
   under the verdict says so: the line goes when this set starts, so with
   such a case the question is asked again after it.
   The heading gets «· завершён» after its разбор. When the user
   narrows it (no re-run of what passed: only the cases of the fixes after
   the last run), the heading says so — «Полный набор перед меткой —
   заменён прогоном затронутых · …»; when the user declines it, the section
   is one line «Пропущен — <причина> (решил <кто>)» — under the last such
   heading when only the rest is declined. `close_iteration.py` step 4
   refuses the tag while `--rest` is not 0 and nothing of this is written.
   The commit in every run's heading is what tells whether a case passed on
   the code that goes out: a heading without it proves nothing, and all its
   cases come back.
7. **The `Verdict:` line, last**, always tells what is true now: `идёт
   прогон` while the first run is on; `PASS | DEFECTS | BLOCKED` after its
   разбор; the moment anything runs again, `идёт перепрогон · прошлый:
   DEFECTS, коммит 6e96d58`, until that run's разбор gives the new one.
   With the commit — the code that was run — and the update time with the offset from UTC, «11:20 +03:00» (`progress_set.py` writes it): another machine tells by it whether the run is alive. What came into the code after it is checked again.
   A run the user does not want to wait for ends with `остановлен до исправлений` or `остановлен — её не ждём`, without its `resume.md`, and later starts over as a new run.
   Right under it, once the user has answered, «Исправить: TC-3, TC-12» — row numbers, also when the answer was «всё» — or «Исправить: нет — <причина>»; the line goes
   when the next run starts. `after_work.py` reads both (`pipeline` → `references/two-checks.md`).
   Then the build the last run went on, as `python3 scripts/candidate.py line` printed it: «Сборка: 1.4.0-20261004-0936 · linux/amd64 ·
   backend sha256:… · frontend sha256:…», or «Сборка: кандидата нет — <причина>». It stays while a later run is on and is rewritten with
   that run's verdict; the kit is compared with it.

The bars follow `work` → `references/progress-file.md` → The progress bar
(a hundred cells in a code block, filled cells = the percent shown after
them); set them with `progress_set.py <file> <done> <total> [--section
"<heading>"]`, never by hand. The page's status counts come from each
section's own table, one per row, so the lists under the verdict and the
other sections may repeat a case freely.

## Browsers in the report

- **«Браузеры:» — one line in the report's head**, under the count line: the
  browsers the runs of this version go in, the main one first, then « · » and
  who chose: `Браузеры: Chrome, Safari · выбор пользователя 2026-12-22`. The
  session writes it when it creates the report
  (`references/which-browsers.md`). In place of the choice: «в требованиях один
  движок», «без пользователя: как в прошлой версии», «без пользователя: все из
  требований». The names are Chrome, Firefox and Safari, one per engine. The
  line is read by the runs after fixes, by `affected_cases.py` and by the next
  version's question.
- **Under it, a line for every promised browser**: what it was checked with —
  the engine and its version, which the runner fills in from
  `browser.version()` — or «не проверен: выбор пользователя <дата>»; for the
  ones no engine stands for, «проверить вручную» (`playwright-cli` →
  `references/test-config.md` → Browsers). A browser that was not chosen is
  named here and stops nothing: the user knew it when they chose.
- **The column «Браузер»** is in the tables of runs, repeats, разбор and the
  full set, right after «Кейс», also when there is one browser: a pass in one
  must not read as a pass in another, and one shape is easier to read than two.
  Reports of earlier versions have neither the line nor the column; nobody
  rewrites them.
- **A failure in a chosen browser is a defect** like any other, whatever the
  others show. «Исправить:» names the case, not the browser, and the fix is
  checked in every chosen one. In the chat count cases, and say where:
  «не прошли 5 кейсов из 42, из них 2 — только в Safari».

## Example

````markdown
# Прогресс прогона по кейсам — итерация 2.4.0

```text
████████████████████████████████████████████████████████████████████████████████████████████████░░░░ 96%
```

Общий итог: проходят 333 из 346 автоматизированных · не проходят 13 · заблокировано 0 · не автоматизированы 12

Сейчас: прогон 2 — 80 из 104.

Браузеры: Chrome, Safari · выбор пользователя 2026-10-30

- **Chrome** — проверен на Chromium 156.0, это и Edge, и Яндекс Браузер
- **Safari** — проверен на WebKit 26.4
- **Firefox** — не проверен: выбор пользователя 2026-10-30
- **Safari на iPhone** — проверить вручную
- Самые старые из обещанных версий (Chrome 125, Safari 17.5) тестами не проверены: тесты идут на новых

Каждый кейс считается отдельно в каждом браузере.

## Прогон 1 — затронутые кейсы · коммит 6e96d58 · завершён

Объём: 179 из 230 кейсов, в двух браузерах — 358 проверок: экраны S-1, S-3, S-7 (ТЗ изменено), операции bookRoom, cancelBooking, новых кейсов 12, упали в прошлый раз 4

```text
████████████████████████████████████████████████████████████████████████████████████████████████████ 100%
```

Проверено: 358 из 358 · успешно 292 · не прошли 54 · заблокировано 0 · не автоматизированы 12

| TC | Кейс | Браузер | Статус | Файл теста / комментарий |
|---|---|---|---|---|
| TC-1 | Список комнат на сегодня | Chrome | ✅ прошёл | rooms.spec.ts |
| TC-1 | Список комнат на сегодня | Safari | ✅ прошёл | rooms.spec.ts |
| TC-7 | Отмена начавшейся брони | Chrome | ❌ не прошёл | bookings.spec.ts · «Ошибка 409» вместо «Бронь уже началась, отменить нельзя» · e2e/artifacts/TC-7-chrome.png |
| TC-7 | Отмена начавшейся брони | Safari | ❌ не прошёл | bookings.spec.ts · то же · e2e/artifacts/TC-7-safari.png |
| TC-8 | Отмена за час до начала | Chrome | ❌ не прошёл | bookings.spec.ts · кнопка «Отменить» не найдена |
| TC-8 | Отмена за час до начала | Safari | ❌ не прошёл | bookings.spec.ts · кнопка «Отменить» не найдена |
| TC-12 | Выбор даты брони | Chrome | ✅ прошёл | bookings.spec.ts |
| TC-12 | Выбор даты брони | Safari | ❌ не прошёл | bookings.spec.ts · календарь не открылся · e2e/artifacts/TC-12-safari.png |
| TC-19 | Ошибка при недоступном хранилище файлов | Chrome | ⏭ не автоматизирован: остановка хранилища сломает общий стенд | вручную: остановить хранилище на отдельном стенде, загрузить файл, ждать «Не удалось сохранить файл, попробуйте позже» |
| TC-19 | Ошибка при недоступном хранилище файлов | Safari | ⏭ не автоматизирован: остановка хранилища сломает общий стенд | вручную: то же |

## Прогон 1 · разбор упавших

```text
████████████████████████████████████████████████████████████████████████████████████████████████████ 100%
```

Разобрано: 54 из 54 · тест исправлен 14 · дефект приложения 36 · пробел в ТЗ 4

| TC | Кейс | Браузер | Разбор | Статус |
|---|---|---|---|---|
| TC-7 | Отмена начавшейся брони | Chrome | приложение отвечает 409 без текста из ТЗ | ❌ дефект приложения |
| TC-7 | Отмена начавшейся брони | Safari | та же причина, что в Chrome | ❌ дефект приложения |
| TC-8 | Отмена за час до начала | Chrome | локатор кнопки по тексту, а не по роли | ✅ тест исправлен, прошёл |
| TC-8 | Отмена за час до начала | Safari | та же причина, что в Chrome | ✅ тест исправлен, прошёл |
| TC-12 | Выбор даты брони | Safari | календарь открывается вызовом, которого нет в Safari, запасного варианта нет | ❌ дефект приложения |

## Прогон 1 · повтор 1 — исправленные тесты · завершён

Что исправлено перед повтором: 7 тестов — кнопки искались по тексту
вместо роли, тест не ждал загрузки списка броней.

Что повторяется: 7 кейсов, где разбор нашёл ошибку в тесте, в обоих браузерах.

```text
████████████████████████████████████████████████████████████████████████████████████████████████████ 100%
```

Повторено: 14 из 14 · прошли 14 · снова не прошли 0

| TC | Кейс | Браузер | Было | Статус | Комментарий |
|---|---|---|---|---|---|
| TC-8 | Отмена за час до начала | Chrome | ❌ не прошёл | ✅ прошёл | bookings.spec.ts |
| TC-8 | Отмена за час до начала | Safari | ❌ не прошёл | ✅ прошёл | bookings.spec.ts |

Итог повтора: все 14 падений были ошибками в тестах, теперь проходят.

## Прогон 2 — после исправлений U57–U66 и решений 35–38 · коммит a1b2c3d

Что исправлено: 20 дефектов приложения (план исправлений U57–U66), 2
пробела в ТЗ закрыты решениями 35–38.

Что прогоняется: 52 кейса в обоих браузерах — 22 не проходящих и 30 на тех же экранах.

```text
████████████████████████████████████████████████████████████████████████████░░░░░░░░░░░░░░░░░░░░░░░░ 76%
```

Проверено: 80 из 104 · успешно 78 · не прошли 2

| TC | Кейс | Браузер | Было | Статус | Комментарий |
|---|---|---|---|---|---|
| TC-7 | Отмена начавшейся брони | Chrome | ❌ не прошёл | ✅ прошёл | bookings.spec.ts |
| TC-12 | Выбор даты брони | Safari | ❌ не прошёл | ✅ прошёл | bookings.spec.ts |
| TC-31 | Закрытие окна по Esc | Safari | ✅ прошёл | ❌ не прошёл | admin.spec.ts · фокус не вернулся на «Действия с бронью» |
| TC-40 | … | Safari | ❌ не прошёл | ⏳ ждёт | |

Verdict: идёт перепрогон · прошлый: DEFECTS, коммит 6e96d58 · обновлено 2026-10-31 11:20 +03:00
Сборка: 2.4.0-20261030-1512 · linux/amd64 · backend sha256:3f0c9a1b2d4e · frontend sha256:a81b77c0e5d2
````

The comment cell holds the spec file, and for a failure what was seen
against what was expected and the screenshot path.

## Statuses

- **A run, a repeat:** `⏳ ждёт`, `🔄 в работе`, then the outcome
  `✅ прошёл`, `❌ не прошёл`, `⛔ заблокирован: <причина>`,
  `⏭ не автоматизирован: <причина>` — also of every row in a browser whose engine
  did not install; the words «не проверено» are no status, and the close would count
  the case as not passed. A run's count line is «Проверено: N
  из M · успешно … · не прошли … · заблокировано … · не автоматизированы …»,
  a repeat's «Повторено: N из M · прошли … · снова не прошли …».
- **Разбор (pass 2):** `⏳ ждёт`, `🔍 проверка`, then `✅ тест исправлен, прошёл`,
  `⛔ тест не удалось исправить`, `❌ дефект приложения`, `🖼 расхождение с
  макетом`, `❓ пробел в ТЗ`; its count line is «Разобрано: N из M» with the
  results that occurred.

## The verdict and the lists under it

After a run's разбор the runner sets the `Verdict:` line: `PASS` when every
automated case passes in every chosen browser by its latest result (directly or after a test fix), `DEFECTS` when any
app defect, mockup mismatch, spec gap or screen-check breach remains,
`BLOCKED` when blocked cases leave a screen unchecked. Under it:

- «Проверить вручную» names every `⏭ не автоматизирован` case with its
  reason and the manual steps, once for all browsers, and what no engine
  proves: the browsers marked so in the head, the browser's own search over closed sections —
  they are not a defect, but nobody has checked them yet;
- «Проверка экрана» names each breach of the screen check with its screen,
  browser and `UX-n` («S-2 · Safari · 2560×1080 — таблица растянута на всю ширину — UX-74»; «Просмотр
  размеров» goes here too, one line per screen, browser and size that breaks; «все браузеры» when it
  is the same in each). A
  breach is an app defect: it makes the verdict `DEFECTS` without changing
  any case's status;
- «Сверка с макетом» (made in the main browser) — one line per frame compared (`nodeId` · the cases
  that reached it · совпадает | what differs), or «не сверялось: нет
  доступа к Figma».

## How it is kept

With the Edit tool, one Edit per status change — the row in the section
that is running — then the bars it moves (its section's and «Общий итог»)
with `progress_set.py` (it redraws the page itself). Nothing else from the
shell (`python`, `sed`, `cat >`): the plugin's hook rebuilds the report's
`.html` page — the one the user watches — only after an Edit or Write call,
so a shell write leaves that page stale, and the guard hook refuses it (`pipeline` → `references/progress-files.md` → The form of every
file, «The page», and `references/progress-keeping.md` → How).
