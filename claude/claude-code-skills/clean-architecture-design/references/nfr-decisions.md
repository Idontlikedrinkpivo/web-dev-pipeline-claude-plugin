# NFR decisions in foundation §1

Read this when writing foundation §1 «Решения по безопасности» or
«Решения по NFR».
Both tables turn an SRS §4 requirement into a design decision. Neither
decides that a requirement exists — that is the SRS's job.

## Security decisions — mandatory, always

Turn each applicable sub-item of the input's Security NFR checklist (an
SRS's `NFR-*` Security sub-items, or an equivalent stated by the user)
into one concrete decision, not a restatement of the requirement.

The **Требование** cell (`NFR-<n>`) is copied from the SRS that `srs-writer` produced:
`documentation/requirements/srs/srs.md`, section 4, id `NFR-<n>`.
That file is listed in `sources`. Do not write `(to-be)`, `(as-is)`,
`—`, or an id this document made up. A `Not applicable` row keeps the
SRS id. Security rows are not a new sequence starting at 1: `NFR-<n>`
is continuous across the whole SRS section 4.

| Требование | Подпункт | Решение |
|---|---|---|
| e.g. NFR-3 | Authentication & session policy | e.g. "Bearer JWT in memory, 15 min; refresh token 7 days, in an `HttpOnly` cookie, writes guarded by the `Origin` check; a session number in the user's row ends every session at once" |
| e.g. NFR-4 | Authorization model | e.g. "ownership check per resource — step 1 of each scenario, «Доступ» row" |
| e.g. NFR-6 | Secrets & credential handling | e.g. "issued tokens stored hashed; no raw secret ever persisted" |
| e.g. NFR-7 | Rate limiting | e.g. "100 req/min per user on write endpoints" |
| e.g. NFR-5 | Third-party / webhook trust | e.g. "HMAC-SHA256 signature + timestamp, verified before Steps run" |
| e.g. NFR-8 | Encryption in transit / at rest | e.g. "TLS terminates at the ingress proxy; no column or bucket encryption — no payment data" |
| e.g. NFR-9 | Retention & deletion | e.g. "no retention window; delete = object store first, then the row" |
| e.g. NFR-10 | Audit trail | e.g. "append-only `audit_log` written by an `AuditLog` port on every admin mutation" |

A «Решение» cell is the decision in one or two sentences; the mechanism (hooks, files, libraries, the order of
checks) goes to a `#### <Подпункт> (NFR-n)` subsection under the table, one fact per line —
`references/writing.md` has this very row as its example.

**Authentication & session policy** decides more than the kind of token; the code and its tests are built from what
stands here:

- **Requests sent from another site.** When a cookie signs the user in — a session id, a token or a refresh token in
  it — the decision names the guard. The default is one check of `Origin` against the exact allowed origins: the
  client does nothing for it. A CSRF token — when a requirement or the customer's security rules name it. `SameSite`
  alone is not a guard: a sibling subdomain counts as the same site. A token kept in the page's memory needs none, and
  the decision says so.
- **What ends a session.** With the app's own login, a changed password, a block and «выйти на всех устройствах» end
  every session at once, by the session number in the user's row. Plain «выйти» with a token ends only the refresh
  token; an access token already issued works until its lifetime runs out, so the decision names that delay («до 15
  минут»). A requirement that allows no delay calls for sessions kept on the server.

The last three rows are decisions with a shape: encryption says where TLS
terminates and what is *not* encrypted; retention says how long data lives
and what "delete" means across stores in which order; audit says whether a
journal exists, which port writes it, and what never reaches a log. Each
forces structure — a port, a table, or an ordering inside a use case — so
none of them belongs in prose under another row.

Schema columns and the OpenAPI security scheme already exist. This table
records the code-side decision (which port, which order) and must not
contradict them. `code-review-full`'s security lens verifies the shipped
code against this table row by row. A missing row is a requirement
nothing downstream will check.

That is why the table has no "omit it" case. When the input carries **no**
Security NFR checklist, still write the table and walk the eleven
sub-items explicitly — authentication & session, authorization /
object-level access, data classification & PII, encryption in transit and
at rest, data retention & deletion, input trust boundaries, third-party /
integration trust, rate limiting & abuse resistance, secrets & credential
handling, audit trail of significant actions, LLM-specific threats. Each
gets either a decision or `Not applicable — <reason>`, where the reason
names why this system has no such surface ("no human actor: internal job
triggered by cron only"). `Not applicable` with no reason is a blank row
wearing a label.

A sub-item that clearly *does* apply but that no upstream document decided
is a row in `open-questions.md` **and** an upstream gap: name the missing NFR row so
`srs-writer` can be invoked on the existing SRS, rather than inventing a
security policy here. Deciding a mechanism is this document's job;
deciding that a requirement exists is not. This architecture file does not
bump the SRS.

## Other NFRs

Every SRS §4 row outside Security (performance, reliability /
availability, scalability, observability, and any other category the SRS
names) gets one row in foundation §1 «Решения по NFR». Without the row, a measure
like «p95 < 300 мс» or «RPO 1 ч» reaches no one: the plan and the reviews
read the architecture, not the SRS table.

| Требование | Решение | Где в дизайне |
|---|---|---|
| e.g. NFR-1 | e.g. «список площадок — один запрос с индексом по `venue_id`, без N+1» | e.g. сценарии `venues`: `VenueQueries.list`; индекс в схеме |
| e.g. NFR-2 | e.g. «вне архитектуры — `deploy-topology`: две реплики, ежедневный бэкап» | — |
| e.g. NFR-12 | e.g. «цель сборки — Chrome и Edge 125, Firefox 127, Safari 17.5 (компьютер и iPhone): Baseline «широко доступно» на <дата из SRS>; новее — только с проверкой поддержки и запасным вариантом. Тесты: Chrome и Edge — движок chromium, Firefox — firefox, Safari — webkit; Safari на iPhone — проверить вручную» | e.g. настройка сборки фронтенда (`frontend` → Browser support), настройка Playwright |

- **Требование** follows the same rule as the security table: copied from
  the SRS, continuous numbering, never invented.
- **Где в дизайне** points at a section, a file, or a port. A decision
  with no place in the design is prose, not a decision.
- When the answer is not structural, write `Вне архитектуры — <stage>`
  and name the stage that owns it (`deploy-topology` for replicas and
  backups, `ci-pipeline` for a load test). This names an owner, not the
  next pipeline transition — that stays in `pipeline`.
- No quality tree and no scenarios table: the SRS already states the
  measure.
- **Browsers.** The SRS «Поддерживаемые браузеры» row becomes the frontend's build target, named as versions, and
  points at the frontend build config. A word in place of versions means another set each year, and old devices drop
  out with nobody deciding it. Browsers the row names are written as it says. For «Baseline «широко доступно» на
  <дата>» the versions are those of that date, not of today — the lowest `chrome`, `edge`, `firefox`, `safari` and
  `ios_saf` (Safari on an iPhone) in the output of
  `npx --yes browserslist@4.29.6 "baseline widely available on 2026-12-22"`. With no network the decision keeps the
  date and says the versions are still to be written. It also names the engine the tests run each promised browser on
  (`playwright-cli` → `references/test-config.md` → Browsers); a promised browser no engine can stand for is marked
  «проверить вручную». An SRS with no such row, or with the default and no date, has never put
  the choice to the user: the session asks it first (The question about browsers, below), and the answer is a changed
  decision for the SRS. Nobody to ask → the decision takes the default on today's date and says which it is, «в SRS
  строки нет» or «в SRS нет даты», and the row «(спросить пользователя, …)» goes into the SRS's `open-questions.md`.
- **Replicas decide where state lives.** A service is expected to run in several replicas, so sessions, rate-limit
  counters, locks, caches and queues go to an external store, and a store this adds is in «Хранилища» (which store —
  the next item). A service that
  cannot get a row saying «одна реплика» with the reason; a scheduler is named as a one-instance component with
  its lock. `deploy-topology` copies this into DEPLOY.md's «Масштабирование».
- **Redis is added by a requirement, not by habit**: it is one more server to run, watch and back up. Nobody is asked
  about it in the stack question; this table decides and gives the reason.

  | What the requirements call for | Store |
  |---|---|
  | several replicas, and a limit on requests counted by the application, or sessions kept on the server | Redis |
  | a measure of response time that a query does not meet with an index or a ready table, read often and changed rarely | Redis as a cache |
  | updates that reach the screen at once, and several replicas | Redis — messages between the replicas; the data itself stays in PostgreSQL |
  | a queue of background tasks | PostgreSQL — a table of tasks; Redis only when the measured load is more than the database holds, and the task still stays a row in PostgreSQL |
  | one run of a scheduled job among replicas, the job works with PostgreSQL | PostgreSQL — `pg_advisory_lock` |
  | no duplicate payment, booking or request | PostgreSQL — a unique constraint, an idempotency key |
  | a limit on requests that the proxy in front can count, or one replica for a stated reason | nothing new |

  Redis keeps only what may be lost or built again. Redis added — «Хранилища» gets its row, and the «Решение» cell says:

  - what is kept there, the requirement and the reason PostgreSQL is not enough;
  - a lifetime for each use; for a cache also **the delay allowed for each group of data** — «описание книги — до часа,
    цена и остаток — без задержки». The lifetime is not longer than the delay, and data with no allowed delay is read
    from PostgreSQL;
  - what the user gets when Redis does not answer, **a decision for each use apart**, because one word for «limits»
    decides login by accident: login — attempts are counted in each replica's memory, with an alarm; ordinary
    requests — let through; a cache — the slow answer; a lock — the work does not run; sessions — 503; updates on the
    screen — seen at the next reading. These are the defaults of the code's rules; what is written here wins over them;
  - whether losing it on a restart is acceptable.

  For example: «поиск по каталогу отвечает за 1 с (NFR-2), запрос с индексом занимает 3 с, каталог меняется раз в день →
  кэш в Redis, срок час, задержка до часа допустима; Redis не отвечает — поиск идёт в базу, медленнее». How the code
  does it is `redis/SKILL.md`, a file beside this skill.
- **Several replicas — the arithmetic is written down**, or the overrun shows itself only under load, on the server.
  The row that speaks of the replicas holds three sums:
  - database connections: replicas × processes in a replica × the pool's largest size, plus `migrate` and other
    clients ≤ the database's limit less its reserve. Count the replicas as they are during an update, when the old and
    the new ones work side by side;
  - memory: processes in a replica × memory of one ≤ the replica's limit — an estimate here, `deploy-topology`
    measures it;
  - Redis, when there is one: keys alive at once × (the size of a value + about 150 bytes for the name and the
    server's own needs), with a margin — this becomes its `maxmemory`.

  For example: «3 копии × 2 процесса × пул 10 = 60, при обновлении до 4 копий — 80, migrate — 1; предел базы 100, из
  них 3 служебных → хватает». The limit of somebody else's server is not known — a row in `open-questions.md` to its
  DBA, marked «(спросить пользователя, YYYY-MM-DD)», and the row says what the system asks for. `deploy-topology` takes the numbers into DEPLOY.md, and each replica
  checks its share of the connections at startup.

## The question about browsers

For the session, before the writer's dispatch: the SRS default was nobody's choice, so its row stands in
`open-questions.md` as «(спросить пользователя, …)» (`open_questions.py --for "архитектура"`). The same
question is due with no such row there, when the product has a web interface and the SRS has no browsers row or its default
has no date; then the example's first sentence says that: «В требованиях не записано, какие браузеры поддерживаются» or
«…не записано, на какую дату». Find the versions
first, as «Browsers» above says: the user decides about browsers and phones, not about the word Baseline.

```text
**Вопрос N из M. Какие браузеры поддерживает приложение?**

В исходных материалах браузеры не названы, поэтому в требования записано обычное правило: возможности, которые к 22.12.2026
работают во всех основных браузерах не меньше 2,5 лет (Baseline «широко доступно», NFR-12). Это Chrome и Edge 125, Firefox 127,
Safari 17.5 и новее, то есть всё, что обновлялось после середины 2024 года. У человека с более старым браузером страница
может не открыться или часть кнопок не сработает: например, iPhone 8 остался на iOS 16.

  A. Оставить так. (рекомендую)
  B. Поддержать и более старые. Напишите какие: «iPhone 8», «Chrome 109 на Windows 7». Страницы станут немного тяжелее, а
     часть новых возможностей придётся заменить более простыми.
  C. Только определённые браузеры, например корпоративный Яндекс Браузер. Напишите какие: в остальных работа не обещана и
     не проверяется.

Рекомендую A: браузеры на компьютерах и телефонах обновляются сами, и старые остаются у немногих. Если вашим сотрудникам
обновления запрещены, выбирайте B или C.

Ответьте сообщением: буква или свой текст.
```

The date, the versions and «после середины 2024 года» (the date less 2,5 years) are this project's; the example
device is one that the versions really leave out. A closes the row, `Решено: architecture.md §1`; B and C change the
requirement: the SRS row gets the user's browsers (`pipeline` → `references/decision-changes.md`), and the decision
follows it.
