# The stack question (Step 2b)

Read this when the stack is not already a fact, or when the one that is a
fact is outside the plugin's list. The orchestrator asks in the session
chat before any writer is dispatched; a writer never guesses a framework.

## Why the stack is asked, not picked

The file tree, composition-root wiring, and boundary linter are
stack-shaped. Do not invent a default framework.

If the stack is not already a fact, stop after Step 2 and ask in chat.
Domain model onward waits for that pick. If it is already a fact,
write it into §1 Стек and continue. Do not emit a stack-decision heading.

## Gather constraints first

Do not ask in a vacuum:

1. **Brownfield** — a `package.json`, `pyproject.toml`, `go.mod`,
   `*.csproj`, `Gemfile`, or `pom.xml` in the repo is a fact, not a
   suggestion. Read it.
2. **Already stated** — the user named a stack in this session, the
   SRS / business-requirements document already committed to one, or an
   `open-questions.md` row addressed to the architecture carries the user's
   words from another session's chat («Решить при: архитектура»; SKILL.md
   step 1 collects these rows). Write
   that stack in §1 Стек and continue. Do not stop for a chat pick
   when the stack is already a fact. Propose an alternative only if the
   named stack cannot meet a stated NFR.
3. **The database is already decided** — `db-schema-design` wrote the DBMS
   and its major version on the first line of `documentation/db/schema.md`
   «Решения по базе». It is a fact here, named above the options, so the
   user is not asked twice and the schema's SQL (`uuidv7()` needs
   PostgreSQL 18) runs on what the stack installs. No storage, no schema:
   no database.
4. **What the SRS says the system does** — the signs of the tables below,
   each with its id.
5. **Nothing found** — still ask; the question then says so and
   recommends nothing.

## Brownfield

The first option is "stay on what the repo already uses", with a comment
on what that costs. An option to migrate exists only if the user asked to
leave, or the current stack cannot meet a stated NFR. Do not present a
free-choice catalog on a live codebase. The versions of what stays are
those of its lock file: none is raised unless the user asks.

## Greenfield

**Only what the plugin has code rules for is offered.** The executors write
by those rules and the reviewers check against them; on any other stack
both work from general knowledge, and the user would pay for an option we
put there ourselves. For Go those rules are not a stack skill: they are the
tested skeleton with its linters and its reference (`repo-scaffold` →
`references/stack-go.md`), which the executor and the reviewer read.

The server part — one row is one option:

| Option | Signs for it in the requirements | Good for any product | Price | Boundary linter |
|---|---|---|---|---|
| **Python и FastAPI** | files are built or parsed on the server (reports, tables, documents); statistics, forecasts, recognition of text or images, language models; the team writes Python, by a requirement or the user's word | готовые библиотеки почти для любой обработки данных | под большой нагрузкой медленнее Go | import-linter |
| **TypeScript и Fastify** | the same calculation or check must give one result on the screen and on the server; the team writes TypeScript or JavaScript, by a requirement or the user's word | один язык для интерфейса и сервера, общие описания данных; *no interface:* для системы без экранов особых преимуществ нет; его берут, когда команда пишет на TypeScript | для отчётов, разбора файлов и расчётов готовых библиотек меньше | dependency-cruiser |
| **Go** | thousands of clients connected at the same time, or thousands of requests a second; a stated ceiling on the server's memory or start time; the team writes Go, by a requirement or the user's word | быстрый запуск, мало памяти, много одновременных соединений | *no sign for Go:* такой нагрузки в требованиях нет (<id и число людей или запросов, если они названы>), а кода для <виды работы> придётся писать больше; *a sign for Go:* кода для <виды работы> придётся писать больше | go-arch-lint |

Dozens or hundreds of people at their screens are not a sign for Go: every
option here carries them.

In Go's price <виды работы> are those of «отчётов, разбора файлов, расчётов»
that this system's requirements have: a price that does not touch the system
only misleads. With none of them the price is «такой нагрузки в требованиях
нет (<id и число>)» without a sign for Go, and with one «готовых библиотек
меньше, чем в Python: больше кода пишется самим».

The interface — only when the system has one a person looks at:

| Option | Signs for it in the requirements | Price |
|---|---|---|
| **React и Vite** | no page opens without signing in, or the open ones are reached by a link (a sign-in page, a form sent to a client) | если позже появятся страницы без авторизации, которые должны находиться в поиске, интерфейс придётся переносить на Next.js |
| **Next.js** | pages that open without signing in and must be found by search: a catalogue, articles, the product's front page | интерфейсу нужен свой сервер, его тоже разворачивают и поддерживают |

The database is PostgreSQL (constraint 3). Redis is not mentioned in the
question: it is not a choice of stack, and the architecture adds it when a
requirement calls for it.

**A sign is a requirement you can cite by its id, or what the user said in
this session** — not a habit. Who will maintain the system counts only so:
written down or said, never guessed. What holds for every product — «один
язык для интерфейса и сервера» — is a good side of the option, never a
sign: counted as one, it would recommend the same stack to everybody.

## Asking

One question settles the whole stack, and it stands in for «Проектируем
архитектуру?»: an answer to it is also the yes to the stage
(`pipeline` → `references/transition-texts.md` → Design). So it is asked
once, even when transitions are asked «только на развилках и остановках» —
here there is something to choose.

The form, settled with the plugin's owner — fill it from this project's
requirements:

```text
**Вопрос 1 из 1. Стек**

Часть уже определена требованиями:

- **База данных:** PostgreSQL 18. Чем подходит: это единственная база, с которой работает плагин; схема
  данных уже написана под неё.
- **Интерфейс:** React и Vite. Чем подходит: доступных страниц без авторизации нет, поисковикам показывать
  нечего — значит, интерфейс можно сделать самым простым способом: он целиком работает в браузере
  пользователя, отдельный сервер для него не нужен. Цена: если позже появятся страницы без авторизации,
  которые должны находиться в поиске, интерфейс придётся переносить на Next.js.

Выбрать нужно серверную часть.

A. **Python и FastAPI** (рекомендую). Чем подходит: в требованиях есть выгрузка отчётов в Excel (FR-14) и
разбор загруженных файлов (FR-9) — в Python для этого больше готовых библиотек. Цена: под большой нагрузкой
медленнее Go.

B. **TypeScript и Fastify.** Чем подходит: один язык для интерфейса и сервера, общие описания данных. Цена:
для отчётов и разбора файлов готовых библиотек меньше.

C. **Go.** Чем подходит: быстрый запуск, мало памяти, много одновременных соединений. Цена: такой нагрузки в
требованиях нет (NFR-2 — до 200 пользователей), а кода для отчётов придётся писать больше.

D. **Свой вариант** — напишите, что взять. Доступно: серверная часть — Python и FastAPI · TypeScript и
Fastify · Go; интерфейс — React и Vite · Next.js (нужен, когда есть страницы, доступные без авторизации,
которые должны находиться в поиске: каталог, статьи, главная страница продукта); база данных — только
PostgreSQL.

Ответьте буквой или своим вариантом.
```

- **Only the reasons and the prices are written anew.** The rest — the
  headings, «Чем подходит», «Цена», the whole last option, the closing line —
  is copied as it stands: the owner settled these words, and a retelling
  loses a part of the list or turns it into the plugin's inner terms.
- **The order of the options is the table's, and «Свой вариант» is last.**
  The recommended one stays in its place too, third if it is Go: the mark
  shows it, and a letter means the same stack in every question about the
  server part of a new project.
  Each option says what it does for *this* system: the requirement in
  plain words with its id, then the price. The reader is not a developer,
  so a reason is told by how the system is used: «доступных страниц без
  авторизации нет», not «всё приложение за логином, SSR не нужен».
- **«(рекомендую)» only when the requirements point to one option.**
  - Nothing points: no option carries the mark, and after «Выбрать нужно
    серверную часть.» goes «Требования не указывают ни на один из
    вариантов: подойдёт любой.» An advice with nothing behind it reads as
    a fact from the requirements.
  - They point both ways: no mark either, and the same place says what
    speaks for which, naming only the options that have a sign —
    «Требования указывают в обе стороны: <что> (FR-…) — за Python, <что>
    (NFR-…) — за Go.» With signs for all three: «в разные стороны».
- **What is settled stands above the options**, in the same form; a part
  the system does not have (no storage, no interface) is left out, here
  and in the «Доступно» list of the last option. It is
  changed through the last option, so «A, но интерфейс на Next.js» is a
  full answer.
- **No interface, nothing about two languages.** A reason that
  compares the interface's language with the server's is false for a system
  no person looks at: take the cell's *no interface* text instead, as it is
  written, and a cell without one holds for both. Where that text says there
  is nothing to name, say so and add nothing of your own: an invented reason
  reads as a fact about the project, and the reader cannot check it. A
  reason that comes from a requirement stays, with its id. «Его берут,
  когда команда пишет на TypeScript» is a general remark, not a sign: it
  earns no «(рекомендую)».
- **The server part is a fact and the interface is not**: the same text,
  with the server part above and the interface's two options to choose from.
- **An answer outside the list** is the user's own naming of a stack: the
  next section, with no second question.

One question, then stop: no question card, no foundation writer on a guess
(`pipeline` → `references/question-format.md`). The user may answer in
their own words, «стоп» included: it stops the stage as anywhere else.

## A stack outside the list

It is never offered. It comes from the user's own words or from the
requirements, and then it is a fact: no question, no attempt to talk them
out of it, one line of warning so that the price is known before the code —

«Серверная часть — <стек>: так записано в требованиях (<id>). Это стек без
правил плагина: качество кода и ревью ниже.»

When the user said it in the chat, the line opens «Серверная часть —
<стек>, как вы сказали.» It names only the part that is outside: the
server part or the interface. Then the work goes on as with any stack. An
existing project on its own stack gets no warning: nobody is choosing
there.

**Go with other libraries is outside the list too** — «Go и Gin», GORM in
place of sqlc: the plugin's rules for Go are its skeleton, and the skeleton
is one set of libraries. The same line, with the set named («Серверная часть
— Go и Gin, как вы сказали. …»), and the skeleton is not laid for it
(`repo-scaffold` → `references/stack-files.md` → Go). Plain «Go» is the
option of the list. A library the skeleton has no counterpart for, a mail
client say, changes nothing.

**The database is warned about once, by the schema stage**, which meets it
first: `db-schema-design` says the same line opening «База данных — <СУБД>:
…» and writes into the first line of «Решения по базе»: «СУБД: <СУБД>
<версия> — назвал пользователь (или <id>); правил плагина для неё нет».
That record is the sign that the user was told, so the architecture does
not repeat it.

## After the user picks

Majors are not part of the question: for each new part take the current
stable major from its documentation or the registry, not from memory (the
LTS line for Node); what an existing project already has keeps the version
of its lock file. `repo-scaffold` installs exactly the majors §1 Стек
names. The linter is the one in the table, at the major its sketch in
`machine-checkable-boundaries.md` is written against.

**Go is the skeleton's set.** The option says only «Go», so §1 Стек names the
libraries from the top of `repo-scaffold` → `references/stack-go.md`, at the
versions of its last section, and the writer's packet points there: a set of
the writer's own would part the document from the code the scaffold lays.

Write the chosen stack into §1 Стек (technology + major version + why
it fits this app). Record the pick as the «Стек» row of §1 «Ключевые
решения»; its «Вместо» cell names the options the user did not pick, one
sentence, not the chat comparison. Adapter client libraries that are
not the runtime stack go under foundation §4 Сборка. Local run (Compose or
not, which processes it starts) goes under §5 «Локальный запуск», the
boundary linter under §6. Do not paste the chat comparison into the
file. Then dispatch the foundation writer. The file tree (§5) and the
lint table (§6) must match this choice.
