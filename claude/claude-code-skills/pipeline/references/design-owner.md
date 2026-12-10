# Who runs the design

Read when an iteration opens on a product people use through screens, and
at the fork after the SRS. Who draws the mockups decides the rest of the
iteration's shape: whether the design branch runs in this session or in
the designer's. So it is asked once, at
the start, and every later stage builds on the answer instead of guessing.

## When to ask

At the iteration's first stage, right after its version is fixed (`pipeline`
→ Service version), when the product faces a human on a screen: the frames
register exists, or the request, the business requirements or the SRS speak
of screens, pages or an interface. A product with no screens (an API, a
worker, a CLI) gets no question. When the opening stage cannot tell yet,
ask at the fork after the SRS, before the branch-order question — the
answer shapes its recommendation.

A session that **picks up** an iteration another session opened — a fresh
clone, a colleague's pushed branch (`open_iteration.py` says so) — does not
ask it on entering, nor in `continue`: the person at the keyboard may be the
designer, and the options speak to the iteration's owner. When nothing on
the branch records the answer, `ui-design` asks it when it starts.

The frames register already says **Дизайн ведёт** — no question: one line
in the chat («Дизайн ведёт дизайнер в своей сессии плагина, как в реестре
кадров; поменялось — скажите») and go on.

## The question

One question per `references/question-format.md`:

```text
**Вопрос. Кто рисует макеты экранов в этой итерации**

От ответа зависит порядок работ: кто рисует экраны в Figma, кто пишет
по ним описание для вёрстки и тест-кейсы, и ждёт ли бэкенд дизайн.

  A. Всё делаем сами — макеты рисует плагин в Figma, описания экранов и
     тест-кейсы тоже здесь.
  B. Отдельный дизайнер работает с плагином на своём компьютере — макеты (и
     тест-кейсы, если договоритесь) он ведёт сам в той же ветке итерации.
  C. Дизайнер рисует сам, без плагина — пришлёт ссылку на файл Figma;
     здесь я составлю по его макетам реестр кадров, опишу экраны и напишу
     тест-кейсы.
  D. Без макетов — вид экранов остаётся как в работающем приложении: ТЗ на
     экраны пишутся по его фронтенду и архитектуре. Новый или «стильнее»
     вид так не сделать: его рисуют до плана, иначе готовые экраны потом
     перерисовывать.

Ответьте сообщением: буква или свой текст.
```

Recommend what the user's earlier messages point to; with nothing to go on,
recommend none and say that any answer is fine. The answer holds for the
iteration and can change at any message («дизайнер ушёл, рисуем сами»).

## What follows from each answer

| | A. Сами | B. Дизайнер с плагином | C. Дизайнер без плагина | D. Без макетов |
|---|---|---|---|---|
| Fork after the SRS (`references/branch-order.md`) | the order question as it stands | the order question; C («часть работы делает другой человек») is the answer that fits — the design branch is theirs, the backend goes on here | the order question; until the designer's file arrives the backend can go on (B), or wait for the frames (A) — the user's call | no question: the backend branch only |
| `ui-design` | in this session; its entry question offers only B and C (draw) | in the designer's session; it asks its own entry question | in this session, its entry option A only — the designer's frames: screen ids, the register, the completeness check; gaps go to the designer as questions | skipped; the answer is recorded as below, so «где я» stops asking |
| The look at the frames and the screens check (`ui-design` → Gate and next stage) | in this session | in the designer's session | in this session, once the frames are registered | none — there are no frames |
| Screen specs and test cases | in this session | whoever pulls the branch next: the stage is offered to whoever runs `continue` (`references/team.md`) | in this session | in this session; specs from the frontend's routes and the architecture, «Кадров нет» in each |
| Meeting point (`docs-consistency`) | both branches done here | waits until the frames (and the specs, the cases) are on the branch | both branches done here, once the designer's frames are registered | the backend branch and the screen specs |

## Where the answer is kept

In the frames register header, **Дизайн ведёт:** `мы` | `дизайнер с
плагином` | `дизайнер без плагина`, written by the first session that has
both the answer and the register, and committed with it. **Before the
register exists** the answer goes into `documentation/.dev-pipeline.json`
as `"design": "<the answer>"` (Edit, the file's other keys kept), committed
with the stage's next document commit — each stage runs in its own session
with a fresh context, so an answer kept only in the chat was asked again
(live run 2026-10-31). `open_iteration.py` reads both places; `ui-design`
copies the answer into the register's header when it creates the register.
A session that finds neither asks again. D is kept as `"design": "без макетов — <причина>"` in the same file:
`where_am_i.py` reads it, and a product with screen specs and no frames register is an open point before the plan
until it is there — screen specs written without mockups and never decided went unnoticed into an iteration once
(Дашборд руководителя 1.1.0). It is separate from
**Кадры рисует**, which says who draws the frames inside the design stage.
