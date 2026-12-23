# Which browsers a run takes

Read by the session before the first dispatch of a UI test run in a version. The requirements promise browsers; the
user picks in which of them the run goes, because each one more repeats every case of the run. Which engine stands
for which browser, and what no engine proves: `playwright-cli` → `references/test-config.md` → Browsers.

## Whether to ask

1. **The promised browsers** are in the browsers row of the architecture's §1 «Решения по NFR», which names an
   engine for each; an architecture without the engines — take them from the SRS row «Поддерживаемые браузеры» by
   the table of Browsers. No row in either: `frontend` → Browser support builds for the default, so all three
   engines are promised.
2. **Ask nothing** when the choice is already made or there is none:
   - this version's `test-run.md` has its «Браузеры:» line — a run after fixes, a repeat, the full set before the
     tag, a session after a break all take those browsers;
   - all the promised browsers share one engine — the run takes it;
   - the user named the browsers in this conversation («прогони в Safari») — that is the answer.
3. **Otherwise ask**, before the first dispatch, in a message of its own: with the question about copies of the
   stand (`references/parallel-stands.md`) also due they are two messages, «Вопрос 1 из 2» and «Вопрос 2 из 2», this
   one first, since it sets how much there is to run. The security audit beside the run does not wait for the
   answer. Under a parent session this session asks, as it asks its other questions. With the user away the standing
   answer decides (`pipeline` → `references/gates.md` → What is always asked).

## The question

Only what is promised is offered: a browser that is not goes from the options and from «Все»; with two promised, the
last option is «Оба». The numbers are this run's: the cases — the last line of `affected_cases.py`, the checks — the
cases times the browsers.

```text
**Вопрос 1 из 1. В каких браузерах проверить приложение?**

В прогоне 42 кейса, и в каждом выбранном браузере пройдут все. Один браузер — 42 проверки, два — 84, три — 126: во сколько
раз больше проверок, во столько же дольше прогон. Зачем больше одного: та же форма в Chrome отправляется, а в Safari кнопка
может не сработать, и увидят это уже пользователи.

  A. Chrome. Заодно видно, как приложение работает в Edge и Яндекс Браузере: у них тот же движок — программа, которая рисует
     страницу.
  B. Firefox.
  C. Safari. Проверяется движок WebKit на компьютере; Safari на iPhone останется проверить вручную.
  D. Все: Chrome, Firefox и Safari. (рекомендую)

Можно назвать несколько букв, например «A и C». Браузер, который не выбран, в отчёте будет назван непроверенным. Приёмку это
не остановит.

Рекомендую D: в требованиях обещаны все три, а в этом приложении их ещё не проверяли.

Ответьте сообщением: буква или свой текст.
```

- **Edge and Яндекс Браузер** are named in the Chrome option only when they are promised; the iPhone — only when a
  phone is.
- **The last version's choice goes first** when there is one: «A. Как в прошлой версии: Chrome и Safari.
  (рекомендую)», then each browser, then «Все»; one of these that is the same set is not repeated. «Рекомендую A: в
  прошлой версии вы выбрали их же, и сравнивать результаты будет проще.» A browser no longer promised drops out of
  that choice; one promised since then is marked «новый в требованиях».
- **Where the last choice is**: the «Браузеры:» line of `documentation/plans/<prev>/test-run.md`. The cleanup after
  a close removes that file, and git keeps it: `git show v<prev>:documentation/plans/<prev>/test-run.md`. No report,
  or a report without the line — it is older than this question, and nobody chose — is no last choice: the form
  above.

## Where the answer goes

Into the head of this version's `test-run.md` — «Браузеры:» and the list under it (`references/run-report.md` →
Browsers in the report) — and into the packet's `BROWSERS`. It holds for every run of the version. Until the
version is tagged the user may change it; the script reads the names before the first « · » and nothing after it:

- **one more browser**: `Браузеры: Chrome, Safari · выбор пользователя <дата>, Safari добавлен <дата>`. Run in it
  the cases of the last run; the rest of this version's cases come back for it at the close (`affected_cases.py --rest`),
  since the tag waits for every browser on the line;
- **one browser less**: its name goes from before the « · », `Браузеры: Chrome · выбор пользователя <дата>, Safari убран <дата>`, and in the list it becomes «не проверен: выбор пользователя <дата>». Its rows stay and hold nothing.
