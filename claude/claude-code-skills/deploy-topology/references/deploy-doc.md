# The deploy document and its sync test

Contents:

- Where it lives — the source in `documentation/deploy/`, the hand-over copy.
- What it holds — the template of `deploy.md`, section by section: Карточка сервиса, Контейнеры, Порядок
  запуска, Сеть и проверки, Ресурсы, Масштабирование, Переменные, Внешние зависимости, Для DBA, Логи, Метрики,
  Остановка, Безопасность пода, Трассировка, Состояние и тома, Первый запуск, Сборка образа (with «Состав комплекта и
  проверки образов»), Что изменилось для развёртывания, Обновление на новую версию (with «С <прошлая> на <эта>»); then probe
  timings, secrets and the files it may name.
- The stand's proof (Step 7b) — the service check in the container, measuring resources.
- The variables file — `deploy/prod.env.example`, rendered from the schema; `<project>.env.example` in the kit.
- The sync test — what keeps `deploy.md` true to the test stand's kit containers, the images and the schema.

Read this in Step 8 while writing `documentation/deploy/deploy.md`, in
Step 7 while writing its sync test, and in Step 7b for the stand's proof
(the service check and the resource measurement for «Ресурсы»).

The operators receive one folder per release: the image archive,
`DEPLOY.md`, the variables file `<project>.env.example`, the API contract
`openapi.yaml`, `build/` (the Dockerfiles, `.dockerignore` and the frontend's nginx config), `diagrams/` (the picture of
the deployment), `scan/` (the
scanner's two reports, `summary.txt` and `images.json`, the list of the images checked), and `OPERATIONS.md` when the
operations document exists.
The repository has no prod compose file and no prod `.local` file: the
operators run the images their own way (their orchestrator, their secrets
store), so they need the facts written down. So `DEPLOY.md` names no file
the folder does not hold and never mentions compose. The facts come from
the test stand's kit containers — the services of `docker-compose.test.yml`
built from the kit's Dockerfile targets, which run the kit's images with
prod's hardening — the Dockerfiles and the config schema; the variables
tables are rendered from the schema by the project's env:doc
(`env-and-config-contract.md` → The generator), and the sync test keeps the
rest from drifting.

The sections answer a platform team's preflight for a service entering
their cluster — non-root, probes, resources, dependencies, DBA facts, logs,
metrics, shutdown — so they can write their manifests from this file alone,
without asking.

## Where it lives

- Source: `documentation/deploy/deploy.md`, in Russian, in git. **Unversioned**
  (`doc-versioning` → Registry): it is derived from the test stand's kit
  containers, the Dockerfiles and the config schema, and env:check with the
  sync test — not a version number — is what keeps it true. No `version`, no changelog, no `sources:`.
- Hand-over copy: `scripts/build-images.sh` copies it to
  `release/<version>/DEPLOY.md` beside the archive, replacing the
  placeholders `<версия>`, `<тег>` and `<коммит>` with this build's version, image tag and short commit,
  so the folder carries the instructions as they were for that build. The
  source keeps the placeholders — a version written into it by hand goes
  stale with the next release.

## What it holds

Every section is filled from what the project actually has; a section that
does not apply says so in one line («Томов нет: всё состояние в базе и S3»)
rather than disappearing — an operator reading a missing section cannot tell
"none" from "forgotten".

Write it to be scanned (`doc-versioning` → `references/readable.md`): a cell is one fact, a run of cases is a table, a procedure is a numbered list, a paragraph at most four sentences.

Placeholders in the template: `<project>` is the project's name as the images carry it
(`<project>-backend`), `<schema>` is `db-schema-design` §0's schema; fill both from the project, never
copy a sample's names. For the room-booking example: `<project>` = `room-booking`, `<schema>` = `room_booking`.
The values in the cells (PostgreSQL 17, the pool of 10, the TypeScript commands) are a sample too — each
comes from this project's files.

````markdown
# Развёртывание <project> <версия>

Комплект: `<project>-<версия>.tar` (образы `<project>-backend:<тег>`,
`<project>-frontend:<тег>`), этот файл, `<project>.env.example` —
переменные прода с пометками, `openapi.yaml` — контракт API, папка `build/` — Dockerfile и
.dockerignore каждого образа и настройка nginx (`build/frontend/nginx/`), папка `diagrams/` — схема развёртывания из
раздела «Сеть и проверки», папка `scan/` — отчёты сканера
уязвимостей и секретов `scan/trivy-backend.json`, `scan/trivy-frontend.json`, их итог `scan/summary.txt` и перечень проверенных
образов `scan/images.json` (раздел «Сборка образа»).

Загрузка образов: `docker load -i <project>-<версия>.tar`

Куда проксировать `/api/`, nginx во `frontend` берёт из `BACKEND_SERVICE`: при старте контейнера значение
подставляется в настройку nginx, DNS-серверы — из `/etc/resolv.conf` пода. В Kubernetes — полное имя, например
`BACKEND_SERVICE=backend.<namespace>.svc.cluster.local:3000`: короткое имя nginx не найдёт. Пересобирать образ не
нужно (раздел «Сеть и проверки»).

## Карточка сервиса

| Что | Значение |
|---|---|
| Образы | `<project>-backend:<тег>`, `<project>-frontend:<тег>` |
| Архитектура | linux/amd64 |
| Образ | с оболочкой (alpine) |
| Версия | `APP_VERSION`, `CI_COMMIT_SHORT_SHA` в окружении образа; метрика `app_build_info` у backend |
| Пользователь | backend и migrate — UID 1000, frontend — UID 101; root не нужен; работают и под другим UID (проверено под 5000) |
| Порты | backend 3000 — API, проверки, метрики; frontend 8080 — вход, 8081 — его проверка |
| Проверки | backend: живость `GET /health/live`, готовность `GET /health/ready`; frontend: `GET /_healthz` на 8081; весь путь — `GET /health/ready` через frontend на 8080 |
| Метрики | `GET /metrics` на backend:3000, формат Prometheus |
| Переменные | раздел «Переменные»; образец — `<project>.env.example`; у frontend `BACKEND_SERVICE`, `BACKEND_PROTOCOL`, `SECURE_MODE` задайте явно, в Kubernetes `BACKEND_SERVICE` — полным DNS-именем |
| Ресурсы | backend: 100m и 128Mi, лимит памяти 256Mi; frontend: 50m и 64Mi, лимит 64Mi (замерено 2026-10-23) |
| Зависимости | PostgreSQL 17, S3-совместимое хранилище, почтовый сервис — раздел «Внешние зависимости» |
| Масштабирование | backend и frontend — можно несколько реплик; компонентов в одном экземпляре нет — раздел «Масштабирование» |
| Заметки | миграции — контейнер `migrate`, один раз перед `backend`; остановка по SIGTERM за 25 с; томов нет — состояние в PostgreSQL и S3 |

## Контейнеры

| Контейнер | Образ | Команда | Запуск |
|---|---|---|---|
| migrate | <project>-backend:<тег> | `node dist/src/migrate.js` | разово, до успешного завершения |
| backend | <project>-backend:<тег> | по умолчанию (`node dist/src/index.js`) | постоянно |
| frontend | <project>-frontend:<тег> | по умолчанию (nginx) | постоянно |

## Порядок запуска

1. `migrate` — применяет миграции базы и завершается с кодом 0. Ненулевой код — остановиться:
   `backend` на непримененной схеме не запускать. Повторный запуск безопасен, в том числе одновременный:
   второй запуск ждёт первого, применённые миграции пропускаются.
2. `backend` — после успешного `migrate`.
3. `frontend` — в любой момент: без бэкенда он стартует, а `/api/` отвечает 502, пока тот не появится.

### Если migrate остановился на недостроенном индексе

Индекс, который строится без остановки работы, при сбое остаётся в базе недостроенным. `migrate` сам его не удаляет:
завершается с ошибкой и пишет в лог имя индекса и готовую команду. Миграции до этого индекса применены, после него — нет.

| В логе | Что делать |
|---|---|
| `index … is unfinished` | шаги ниже |
| `… another session is building an index on its table now` | ничего не удалять: дождаться, пока индекс достроится, и запустить `migrate` снова |

1. Найти причину в логе того запуска, который упал первым: `could not create unique index` — в таблице есть
   повторяющиеся строки; `lock timeout` или `statement timeout` — базу надолго заняла другая работа.
2. Устранить её. Какие из повторяющихся строк оставить, решает владелец данных.
3. Выполнить команду из лога учёткой migrate: `DROP INDEX CONCURRENTLY <schema>.<индекс>;`. Данные таблицы она не
   меняет. Выполнять отдельно, не внутри транзакции.
4. Запустить `migrate` снова и дождаться кода 0.

## Сеть и проверки

![Инфраструктура](diagrams/infrastructure.svg)

| Контейнер | Тип | Путь | Порт | Ответ | Таймаут | Период | Порог отказов |
|---|---|---|---|---|---|---|---|
| backend | liveness | `GET /health/live` | 3000 | 200 | 2 с | 10 с | 3 |
| backend | readiness | `GET /health/ready` | 3000 | 200; 503 — не готов | 3 с | 10 с | 3 |
| frontend | liveness | `GET /_healthz` | 8081 | 200 | 1 с | 10 с | 3 |
| frontend | readiness | `GET /_healthz` | 8081 | 200 | 1 с | 10 с | 3 |
| migrate | — | — | — | код выхода 0 | — | — | — |

Живость не обращается к базе: её недоступность не перезапускает поды. Готовность проверяет базу
с таймаутом 2 с, поэтому таймаут пробы — 3 с. Проверка запуска (startup) не нужна: backend готов
через 3 с (раздел «Ресурсы»).

Пробы `frontend` (`/_healthz` на 8081) проверяют только nginx, бэкенд они не проверяют: поды могут быть Ready,
а `/api/` — отвечать 502. После развёртывания проверьте весь путь: `GET /health/ready` через `frontend` на 8080
отвечает 200. Ответ 502 — nginx не нашёл `backend`: проверьте `BACKEND_SERVICE`. Пробы `frontend` на этот путь не
ставьте: при недоступном `backend` они перезапустят `frontend`, который не виноват.

Куда проксировать `/api/`, nginx берёт из `BACKEND_SERVICE`: при старте контейнера значение подставляется в
настройку nginx, DNS-серверы — из `/etc/resolv.conf` пода. В Kubernetes — полное имя
`BACKEND_SERVICE=backend.<namespace>.svc.cluster.local:3000`: DNS-клиент nginx не применяет домены поиска, и
короткое имя не разрешится, даже если оба Service в одном namespace. Пересобирать образ не нужно. Имя ищется
при каждом запросе (кеш 10 с), поэтому `frontend` можно запускать раньше `backend`.

Наружу публикуется только `frontend:8080`. Через него проходят `/api/` и `/health/ready`; остальные служебные пути
(`/metrics`, `/health/live`, `/actuator`) отвечают снаружи 404 и доступны только внутри кластера на порту 3000. TLS и
внешний прокси перед `frontend` — на стороне эксплуатации; `frontend` работает по HTTP. Сеть этого прокси задайте в
`TRUSTED_PROXY_CIDR`: протоколу и адресу клиента из его заголовков `frontend` верит только тогда, а без этого бэкенд
получит `X-Forwarded-Proto: http` и сочтёт соединение незащищённым.

Отдельного служебного порта у backend нет: проверки и метрики на порту приложения. Поэтому порт 3000
в ingress не публикуется; наружу выходит только `frontend:8080`.

## Ресурсы

| Контейнер | CPU: покой / обычно / пик | Память: покой / обычно / пик | Готов через | requests: CPU, память | limits: память |
|---|---|---|---|---|---|
| backend | 1m / 60m / 210m | 72Mi / 95Mi / 140Mi | 3 с | 100m, 128Mi | 256Mi |
| frontend | 0m / 2m / 15m | 6Mi / 8Mi / 12Mi | < 1 с | 50m, 64Mi | 64Mi |
| migrate | не замерялся (разовый) | — | — | как у backend | как у backend |

Память Node согласована с лимитом: `NODE_OPTIONS=--max-old-space-size=<75% лимита в МБ>`, для лимита
256Mi — `--max-old-space-size=192`. Меняете лимит — меняйте и эту переменную.

Замерено 2026-10-23 на тестовом стенде: Docker 28, 8 ядер, образы собраны под linux/arm64 этой
машины (без эмуляции); `docker stats` каждые 2 с. Покой — 30 с без запросов. Обычно — постоянные
5 запросов/с 2 мин: профиль из требований, NFR-4 — до 50 пользователей, запрос раз в 10 с. Пик —
e2e-тесты (42 теста, 6 мин). Это нагрузка стенда, а не прода.

requests — обычное значение, округлённое вверх; лимит памяти — пик × 1,5, округлённый до 64Mi.
Лимит CPU не рекомендуем: с ним процесс притормаживается квотой (throttling) даже на свободном
узле; если политика кластера его требует — не ниже пика.

## Масштабирование

| Контейнер | Реплик | Процессов в контейнере | Память на процесс | Почему так |
|---|---|---|---|---|
| backend | можно несколько | 1 (`<переменная>`) | 95Mi | состояние — в PostgreSQL и S3, в памяти процесса нет ни сессий, ни счётчиков, ни блокировок |
| frontend | можно несколько | по числу ядер | 8Mi | только статика и прокси |

Компонентов, которые работают строго в одном экземпляре, нет.

## Переменные

Полный перечень с готовыми значениями — `<project>.env.example` из комплекта. Таблицы ниже и этот файл собраны из
одного описания переменных.

### backend и migrate

У `backend` и `migrate` свои значения `DATABASE_URL`: каждому контейнеру — свой секрет.

<!-- env-doc:backend — сгенерировано из backend/src/shared/providers/env-schema.ts (npm run env:doc в backend/), руками не править -->
| Переменная | Обязательна | Секрет | Пример / формат | Что задаёт |
|---|---|---|---|---|
| APP_ENV | да | нет | `prod` | окружение; без него приложение не стартует |
| DATABASE_URL | да | да | `postgres://user:***@host:5432/db?options=-c%20search_path%3D<schema>` | подключение к PostgreSQL, схема `<schema>`. У `backend` — учётка backend (только данные), у `migrate` — учётка migrate (владелец схемы): значения разные |
| LOG_LEVEL | нет | нет | `info`; допустимо `trace`, `debug`, `info`, `warn`, `error`, `fatal` | подробность логов |
| SHUTDOWN_TIMEOUT_SEC | нет | нет | `25` (секунды) | сколько `backend` после SIGTERM дожидается текущих запросов |
| TRUSTED_PROXIES | нет | нет | `10.0.0.0/8`; пусто — не доверять никому | сети прокси, чьим `X-Forwarded-*` верит `backend`: сеть подов `frontend` и внешнего прокси |
| … | | | | |
<!-- /env-doc:backend -->

### frontend

<!-- env-doc:frontend — сгенерировано из backend/src/shared/providers/env-schema.ts (npm run env:doc в backend/), руками не править -->
| Переменная | Обязательна | Секрет | Пример / формат | Что задаёт |
|---|---|---|---|---|
| BACKEND_SERVICE | да | нет | `backend:3000`; в Kubernetes — полное имя `backend.<namespace>.svc.cluster.local:3000` | узел и порт бэкенда; имя ищется DNS-сервером из `/etc/resolv.conf` пода при каждом запросе, домены поиска не применяются: в кластере короткое имя не найдётся. По умолчанию `backend:3000` |
| BACKEND_PROTOCOL | да | нет | `http` или `https` | протокол до бэкенда; `https` проверяет сертификат по файлу `/etc/nginx/ssl/backend-ca.pem`, без файла контейнер не стартует |
| LOG_LEVEL | нет | нет | `notice`; допустимо `debug`, `info`, `notice`, `warn`, `error`, `crit` | подробность журнала ошибок |
| TRUSTED_PROXY_CIDR | нет | нет | `10.0.0.0/8`; по умолчанию `127.0.0.1/32` — не доверять никому | сеть внешнего прокси: только от неё принимаются `X-Forwarded-For` (адрес клиента) и `X-Forwarded-Proto` (протокол). TLS снимает ваш прокси — задайте, иначе бэкенд сочтёт соединение незащищённым |
| MAX_BODY_SIZE | нет | нет | `4G`; по умолчанию из требований | самый большой запрос. Больше — ответ 413. Лимит вашего ingress не ниже этого значения, иначе действует меньший |
| CLIENT_TIMEOUT | нет | нет | `600s`; по умолчанию из требований | сколько nginx ждёт клиента между чтением и записью |
| BACKEND_TIMEOUT | нет | нет | `600s`; по умолчанию из требований | сколько nginx ждёт бэкенд. Таймауты вашего ingress — не меньше |
| SECURE_MODE | да | нет | `plain` или `secure` | `plain` — HTTP, TLS на прокси эксплуатации; `secure` — TLS в самом контейнере, сертификаты в `/etc/nginx/ssl/`. Другое значение — nginx не стартует |
<!-- /env-doc:frontend -->

## Внешние зависимости

| Что | Адрес в переменной | Порт, протокол | Направление | Зачем и какие данные пользователей | Требования |
|---|---|---|---|---|---|
| PostgreSQL 17 | `DATABASE_URL` | 5432, TCP | backend, migrate → база | все данные приложения | раздел «Для DBA» |
| S3-совместимое хранилище | `S3_ENDPOINT` | 443, HTTPS | backend → хранилище | файлы, загруженные пользователями | бакет `<project>-files`, чтение и запись |
| Redis 7.2 или новее *(если есть в архитектуре)* | `REDIS_URL` | 6379, TCP (TLS — `rediss://`) | backend → Redis | счётчики лимитов и кеш | пароль; `maxmemory-policy noeviction`; что в нём хранится и что будет, если он недоступен |
| Почтовый сервис (внешняя система) | `MAIL_API_URL` | 443, HTTPS | backend → интернет | отправка кода входа: адрес почты и имя | ключ — `MAIL_API_KEY` |
| Прокси эксплуатации | — | 8080, HTTP | прокси → frontend | принимает все запросы пользователей | TLS завершается на прокси |

DNS-имена и адреса — ваши: приложение берёт их только из переменных. Других исходящих
соединений нет. Проверка TLS-сертификатов не отключается. Корпоративный CA подключается файлом: смонтируйте
его и укажите путь в `NODE_EXTRA_CA_CERTS` (Node) или `SSL_CERT_FILE` (Python).

## Для DBA

| Что | Значение |
|---|---|
| СУБД | PostgreSQL 17 |
| Схема | `<schema>` (не `public`); создаёт DBA, владелец — учётка migrate |
| Расширения | `citext` — доверенное: учётка migrate создаёт его сама по праву CREATE на базу. Недоверенные (`postgis`) DBA создаёт заранее |
| Учётка migrate | владелец схемы и право CREATE на базу: создаёт и меняет таблицы; её адрес — в `DATABASE_URL` контейнера `migrate` |
| Учётка backend | только данные: SELECT, INSERT, UPDATE, DELETE, использование последовательностей; её адрес — в `DATABASE_URL` контейнера `backend` |
| Подключений | backend — до 10 на реплику (размер пула, по умолчанию 10) × число реплик; migrate — 1 на время запуска |
| Кодировка, часовой пояс | UTF8; время хранится в `timestamptz`, сессии — в UTC |

Подготовка базы (имена учёток можно поменять, пароли — ваши; `<база>` — имя базы из `DATABASE_URL`).
Право CREATE на базу нужно учётке migrate и при уже созданной схеме: первая миграция начинается с
`CREATE SCHEMA IF NOT EXISTS`, а PostgreSQL проверяет это право раньше, чем наличие схемы.

```sql
CREATE ROLE <schema>_migrate LOGIN PASSWORD '<секрет>';
CREATE ROLE <schema>_backend LOGIN PASSWORD '<секрет>';
GRANT CREATE ON DATABASE <база> TO <schema>_migrate;
CREATE SCHEMA <schema> AUTHORIZATION <schema>_migrate;
GRANT USAGE ON SCHEMA <schema> TO <schema>_backend;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA <schema> TO <schema>_backend;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA <schema> TO <schema>_backend;
ALTER DEFAULT PRIVILEGES FOR ROLE <schema>_migrate IN SCHEMA <schema>
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO <schema>_backend;
ALTER DEFAULT PRIVILEGES FOR ROLE <schema>_migrate IN SCHEMA <schema>
  GRANT USAGE ON SEQUENCES TO <schema>_backend;
```

Те же права у учёток тестового стенда, ни одна из них не суперпользователь: миграции прошли под
учёткой migrate, `backend` работал только с данными.

## Логи

- backend и migrate пишут в stdout по одной JSON-записи на строку: `time` (ISO-8601, UTC), `level`,
  `msg`, `logger`, `request_id`; у ошибки — `err` с типом, сообщением и стеком, у ошибки базы —
  только с типом, кодом SQLSTATE и именем ограничения (`migrate` пишет и сообщение базы). Уровень — `LOG_LEVEL`.
- Секретов, токенов и персональных данных в логах нет.
- `request_id` сквозной: берётся из заголовка `X-Request-Id` (его ставит `frontend`) или создаётся,
  и возвращается в ответе.
- frontend (nginx) пишет журнал запросов JSON-строками в stdout (`@timestamp`, `level`, `logger`, `msg`,
  `status`, `request_time`, `request_id`, …), без query-строки и заголовков с учётными данными.
- Журнал ошибок nginx идёт в stderr обычным текстом: формат задан самим nginx и не настраивается.
- Успешные обращения к проверкам и метрикам в журнал не пишутся, неуспешные — пишутся. Обращения к файлам сайта
  (скрипты, стили, картинки) nginx не записывает.

## Метрики

| Что | Значение |
|---|---|
| Где | `GET /metrics` на backend:3000, без авторизации; через `frontend` наружу не доступен |
| Формат | Prometheus, текстовый |
| Основные | `http_request_duration_seconds` — гистограмма длительности запросов с метками `method`, `route` (шаблон пути), `status_code`: из неё и количество, и ошибки; `db_pool_connections` — соединения пула с меткой `state`; `app_build_info` — версия и коммит; стандартные метрики процесса (`process_cpu_seconds_total`, `process_resident_memory_bytes`, …) |
| frontend | метрик нет |

## Остановка

- backend по SIGTERM перестаёт принимать запросы, дожидается текущих не дольше
  `SHUTDOWN_TIMEOUT_SEC` (по умолчанию 25 с), закрывает пул соединений с базой и завершается с кодом 0.
- Рекомендуем `terminationGracePeriodSeconds` не меньше 30 (25 + 5).
- migrate — разовый, останавливать не нужно.
- frontend (nginx) останавливается сигналом SIGQUIT: дожидается текущих запросов не дольше 25 с. Сигнал записан в образе,
  не подменяйте его: по SIGTERM nginx обрывает начатые запросы. `terminationGracePeriodSeconds` — тоже не меньше 30.

## Безопасность пода

| Контейнер | runAsUser | Пишет на диск | Объём |
|---|---|---|---|
| backend, migrate | 1000 | только `/tmp` | до 16Mi |
| frontend | 101 | только `/tmp` | до 16Mi плюс `MAX_BODY_SIZE`: nginx сначала складывает загружаемый файл сюда |

Для всех: `runAsNonRoot: true`; `readOnlyRootFilesystem: true` с `emptyDir` на каждый путь из
таблицы; `allowPrivilegeEscalation: false`; capabilities — drop ALL; `seccompProfile: RuntimeDefault`.
Все порты выше 1024. Образы работают и под другим `runAsUser`, например 5000: файлы образа им только читаются.
Тестовый стенд работает с теми же ограничениями и проверен под UID 5000.

## Трассировка

Нет.

## Состояние и тома

Томов нет: всё состояние в базе и S3. Контейнеры можно пересоздавать в любой момент.

## Первый запуск

Как появляется первый администратор (или начальные данные) — по шагам. Его учётные данные задаются
переменными из Secret, значений по умолчанию нет.

Проверьте `ADMIN_EMAILS` в `<project>.env.example`: если адреса были известны при сборке, они уже вписаны; иначе
там заглушка — впишите.

## Сборка образа

Образы собраны из файлов папки `build/`. Пересборка — из исходников того же коммита, команды выполняются из папки
комплекта. Список исключений Docker читает только из файла `<имя Dockerfile>.dockerignore` рядом с Dockerfile,
поэтому сначала создайте такие копии:

```
cp build/backend.dockerignore build/backend.Dockerfile.dockerignore
cp build/frontend.dockerignore build/frontend.Dockerfile.dockerignore
```

| Образ | Dockerfile | Коммит | Команда сборки |
|---|---|---|---|
| `<project>-backend:<тег>` | `build/backend.Dockerfile` | `<коммит>` | `docker buildx build --platform linux/amd64 --load --build-arg APP_VERSION=<версия> --build-arg CI_COMMIT_SHORT_SHA=<коммит> -t <project>-backend:<тег> -f build/backend.Dockerfile <корень исходников>` |
| `<project>-frontend:<тег>` | `build/frontend.Dockerfile` | `<коммит>` | `docker buildx build --platform linux/amd64 --load --build-arg APP_VERSION=<версия> --build-arg CI_COMMIT_SHORT_SHA=<коммит> -t <project>-frontend:<тег> -f build/frontend.Dockerfile <корень исходников>` |

Базовые образы закреплены версией или digest и обновляются при каждом выпуске.

### Состав комплекта и проверки образов

В `build/` лежат Dockerfile и `.dockerignore` каждого образа и настройка nginx (`build/frontend/nginx/`). Последним
шагом сборки оба образа проверены сканером Trivy — уязвимости пакетов ОС и Node.js всех уровней и секреты в файлах, переменных окружения и истории сборки образа:

```
trivy image --scanners vuln --severity UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL --format json <project>-backend:<тег>
trivy image --scanners secret --image-config-scanners secret --format json <project>-backend:<тег>
```

(и так же `<project>-frontend:<тег>`). Отчёты — `scan/trivy-backend.json` и `scan/trivy-frontend.json`, итог —
`scan/summary.txt`: версия сканера, дата базы уязвимостей, у каждого образа — ОС, число пакетов ОС и Node.js, число
уязвимостей по уровням (CRITICAL, HIGH, MEDIUM, LOW) и секретов. Какие образы проверены и из какой сборки —
`scan/images.json`. Комплект с секретом или с образом, проверка которого сорвалась, не передаётся; с уязвимостью CRITICAL — только
по решению владельца на эту сборку. Значений секретов в отчётах нет: указаны правило, файл и строки. Находки HIGH и ниже сборку не останавливают — они перечислены в отчётах.

## Что изменилось для развёртывания

- `frontend` берёт адрес `backend` из `BACKEND_SERVICE`, а DNS-серверы — из `/etc/resolv.conf` пода; в Kubernetes
  задайте полное имя. Источник: 1.4.0.
- Базовые образы пересобраны с обновлениями безопасности, поведение не менялось. Источник: 1.4.0.

## Обновление на новую версию

1. `docker load -i <project>-<новая версия>.tar`.
2. Запустить `migrate` нового образа, дождаться кода 0. Ошибка — `backend` и `frontend` остаются на прежнем теге;
   недостроенный индекс — раздел «Порядок запуска».
3. Перезапустить `backend` и `frontend` на новом теге.

### С 1.3.0 на 1.4.0

- Заменить образы `backend` и `frontend` на тег `<тег>`; новые переменные — раздел «Что изменилось для
  развёртывания».
- Миграции: <нет | ревизии … — `migrate` перед `backend`>.
- Откат: образы с тегом выпуска 1.3.0 из его комплекта<; миграции этого выпуска данные не удаляют>.

Откат: предыдущий комплект лежит в своей папке выпуска; откат версии с миграцией,
которая меняет или удаляет данные, согласовывается отдельно.

Когда откатывать — решено до обновления, а не во время сбоя:
- `/health/ready` нового выпуска не отвечает 200 через <N> мин после запуска;
- доля ответов 5xx выше <порог> за 10 мин (метрика `http_request_duration_seconds`, статус 5xx);
- не проходит проверка после обновления: <ключевой сценарий выпуска, одной строкой>.
````

Where each section comes from. «The test stand's kit containers» are the services of `docker-compose.test.yml`
built from a target of the kit's Dockerfiles (`backend`, `migrate`, `frontend`, a worker) — not its local stores or
stubs:

| Section | Source |
|---|---|
| Комплект | what `scripts/build-images.sh` puts in the release folder: the tar, `DEPLOY.md`, `<project>.env.example`, `openapi.yaml`, `build/` (the Dockerfiles, `.dockerignore`, the frontend's nginx), `diagrams/` (what `documentation/deploy/diagrams/` holds), `scan/` (the two reports, `summary.txt`, `images.json`), and `OPERATIONS.md` only when `documentation/operations/operations.md` exists — the first time the operations stage adds that name itself, because its file appears after this document (`operations-doc` → step 6); then the `BACKEND_SERVICE` paragraph, when there is a frontend |
| Карточка сервиса | the sections below, one line each; «Архитектура» — `PLATFORM` in the build script; «Образ» — the project's answer (`images.md` → Shell or no shell); «Пользователь» — each image's numeric `USER` |
| Контейнеры | the test stand's kit containers, the Dockerfiles' `CMD`, the migrate command |
| Порядок запуска | the `depends_on` conditions among the test stand's kit containers; «Если migrate остановился…» — the messages of the project's runner (`repo-scaffold/references/migrate-runner.md`), word for word; no PostgreSQL — the part goes |
| Сеть и проверки | the picture on top is drawn by `diagram-artist` once the document is written (`SKILL.md` → Step 8, item 2), never by this document's writer; the container ports, the published port, the service endpoints; timings by the rules below; a startup row from «Ресурсы»' time to ready; with a frontend, the three paragraphs above — its probes do not check the backend, the whole path is `GET /health/ready` on 8080 answering 200, `BACKEND_SERVICE` is the full name in Kubernetes. No client: the backend is the entry, so the section says to publish only the `/api/` prefix in the ingress, never `/health/*` and `/metrics` |
| Ресурсы | the measurement in Step 7b (below); the load profile from the SRS NFRs, or «в требованиях не задан»; a Node backend's `NODE_OPTIONS` from the memory limit |
| Масштабирование | the process count variable and the peak memory ÷ processes from «Ресурсы»; state kept in the process and one-instance components from the architecture's «Решения по NFR». Anything held in the process (a limit counter, a lock, a cache) means «одна реплика» with the reason; the spare login counter that works only while Redis is down does not. A one-instance component is named with its lock (`pg_advisory_lock`, or a Redis lock when the job does not work with PostgreSQL) |
| Переменные | the config schema, rendered between the `env-doc` markers by the project's env:doc (`env-and-config-contract.md` → One description per variable); compose-only variables of the stands (`DEV_BIND`, the stands' own store passwords) never appear |
| Внешние зависимости | what the backend's schema addresses outside the pod — the database, the object store, each third-party API — each with the variable that holds its address; the external systems of architecture foundation §1 as outgoing rows, every outgoing connection named; why, and which users' data — from the SRS and the architecture, never from the writer's guess; versions from the architecture |
| Для DBA | `schema.md` «Решения по базе» (DBMS and major, schema, collation); `CREATE EXTENSION` in `documentation/db/migrations/`; the grants of `docker/db-init/roles.sql`, the database grant written with `<база>`; the pool size the config layer sets and the sum of connections from the architecture's «Решения по NFR» |
| Логи | the fields the app's JSON formatter writes; nginx's `json_combined` |
| Метрики | `/metrics`, the request histogram, the stack's default process metrics |
| Остановка | `SHUTDOWN_TIMEOUT_SEC`'s default in the config layer; the frontend image's stop signal (`docker image inspect --format '{{.Config.StopSignal}}'`) |
| Безопасность пода | each Dockerfile's `USER`; the `tmpfs:` paths of the test stand's kit containers |
| Трассировка | «Нет.», or the `OTEL_` variables when the project chose tracing |
| Состояние и тома | the writable `volumes:` of the test stand's kit containers (a read-only fixture mount is the stand's, not the pod's) |
| Первый запуск | the architecture or SRS (how the first admin or seed data appears), through variables from a Secret, never a default in code or config; ask the user when neither says. With a first-administrators variable, the «Проверьте `<переменная>`» line with the schema's name (`fill-kit-env.sh` fills it at build) |
| Сборка образа | `PLATFORM`, the Dockerfiles and each image's build context from the build script; the table has one row per image of the tar, so the receiver can rebuild any of them, and one `cp` line per `build/*.dockerignore` — Docker reads an ignore file only as `<Dockerfile>.dockerignore` or at the context's root, and the kit keeps the files' names. A context in a subfolder is written `<корень исходников>/<подпапка>`. «Состав комплекта и проверки образов»: what `build/` holds, the trivy commands with every level, what `scan/` and `summary.txt` hold — the languages from the backend's stack — and what stops the build |
| Что изменилось для развёртывания | what this release changes for the operators — a variable, nginx's config, a port, a command, the kit's files, a migration that needs their step — each item ending «Источник: <версия>»; the older items stay below the new ones. |
| Обновление | fixed text above, with the project's names; «### С <прошлая> на <эта>» per supported path: what to replace, whether migrations run, the rollback to the previous release's tags; «Когда откатывать»: the readiness wait from «Сеть и проверки», the 5xx share and the key scenario from the SRS NFRs and this release's main change — when the NFRs give no threshold, ask the user once; never left as a placeholder |

**The variables tables are rendered, never typed.** Each sits between
`<!-- env-doc:<table> — сгенерировано из <schema path> (<command>), руками не править -->` and
`<!-- /env-doc:<table> -->`, one pair per table (`backend` for the backend and migrate blocks, `frontend` for the
frontend image's); the project's env:doc writes the rows from the schema — the TypeScript and Python commands and
the marker text are in `env-and-config-contract.md` → The generator — and env:check fails on a hand edit. In this
template the rows show the shape only. Write the headings, the pairs and any line outside them (the two
`DATABASE_URL` values, the pointer to the kit file) by hand; then run env:doc. A new variable is a new schema entry,
never a new row here.

A backend without a shell changes the card: «Образ» says «backend без оболочки (distroless)» and its UID is 65532.
A frontend without a shell — only on the owner's decision (`images.md` → Shell or no shell) — also reads no
variables — the schema has no frontend entries and the generator's `DOC_TABLES` no `frontend` table, so there is
no `frontend` marker pair: its heading holds the line
«Переменных нет: что зависит от среды, задаётся смонтированным файлом» and the network
section gives that file, to mount at `/etc/nginx/conf.d/upstream.conf` (`images.md` → Frontend image — without a
shell):

```nginx
resolver <адрес DNS кластера> valid=10s;

map $host $backend_upstream {
    default "http://backend.<namespace>.svc.cluster.local:<port>";
}

geo $realip_remote_addr $trusted_forwarder {
    default 0;
    <сеть внешнего прокси> 1;
}
set_real_ip_from <сеть внешнего прокси>;
real_ip_header X-Forwarded-For;
real_ip_recursive on;

client_max_body_size <размер>;
client_body_timeout <время>;
send_timeout <время>;
proxy_connect_timeout <время>;
proxy_send_timeout <время>;
proxy_read_timeout <время>;
```

The proxy's network stands there twice: `set_real_ip_from` believes its `X-Forwarded-For`, `$trusted_forwarder` its
`X-Forwarded-Proto`. The image's `nginx.conf` reads that variable, so without the `geo` block nginx does not start.

**Probe timings.** Liveness: timeout 2 s, period 10 s, failure threshold 3.
Readiness: timeout 3 s — above the 2 s database ping it waits for — period
10 s, threshold 3. The frontend's `/_healthz`: timeout 1 s. A startup probe
row (`GET /health/live`, period 5 s) only when the measured time to ready
exceeds 10 s; its failure threshold × period is at least twice that time,
so a slow start on a busy node is not killed by liveness.

Secrets never appear with values — a format with `***` in place of the secret
part, or `<секрет>`. A variable with a fixed set of values lists exactly
that set in «Пример / формат»; `SECURE_MODE` is `plain` or `secure`, because
the image's nginx includes `${SECURE_MODE}.conf` and has only those two
(`references/images.md`).

**Files it names.** Only the bundle's: `<project>-<версия>.tar`, `DEPLOY.md`,
`<project>.env.example`, `openapi.yaml`, `OPERATIONS.md`, or a file a
numbered step of the document itself tells the operator to create
(«создайте файл с переменными по образцу `<project>.env.example`»).
Never a file of the repository — a compose file, the root `.env.example`,
a stand's `.local` file, `roles.sql`, a script — and never the word compose. A file the operator creates is named
on a line with «создайте», which the build script's check skips; a path
inside a container (`/etc/nginx/ssl/`) holds a `/` and is not checked; and
only names with a known extension count as files (sync test, item 7).

## The stand's proof (Step 7b)

It needs only the test stand up (`up-test`), not the verify skill: after
Step 7a it runs on the stand that proof brought up, before the cleanup;
alone, it brings the stand up and down itself. Below, `p=<project>-test`
and `f=docker-compose.test.yml`.

### The service check in the container

`repo-scaffold`'s gate, run against the `backend` container instead of a
local process — the same probes, metrics, request id, JSON lines and
SIGTERM exit, now under the read-only root, the dropped capabilities and
the image's `USER`:

```bash
docker compose -p "$p" -f "$f" stop backend
python3 "${CLAUDE_SKILL_DIR}/../repo-scaffold/scripts/service_check.py" \
  --port "${APP_PORT:-<app-port>}" --expect-ready --shutdown-timeout <SHUTDOWN_TIMEOUT_SEC> \
  -- docker start -a "$(docker compose -p "$p" -f "$f" ps -aq backend)"
docker compose -p "$p" -f "$f" start backend
```

- `docker start -a` attaches the container's stdout and stderr, passes the
  check's SIGTERM on to the container, and exits with the container's own
  code — so the exit check is the app's.
- Not `docker compose run` or `up`: compose writes its own lines to stderr
  («Container … Creating», a platform warning), and the «every line is
  JSON» check fails on them.
- The variables the script sets reach the `docker` client, not the
  container: `--shutdown-timeout` is the compose file's
  `SHUTDOWN_TIMEOUT_SEC`.
- A failure is a defect of the image or the app — fixed before the
  hand-over, never written around in DEPLOY.md.

### Measuring resources

1. **This machine's architecture.** Compose builds the stand's images for
   the machine it runs on (`docker image inspect --format
   '{{.Architecture}}' <project>-backend:test`). An image of another
   architecture runs emulated — `amd64` on Apple silicon — and its CPU
   comes out several times too high. So a stand left on the candidate (the
   server's architecture) goes back to `make up-test` for the measurement: the
   same Dockerfiles, built for this machine. Where that is impossible, write «под эмуляцией, CPU завышен» beside the
   numbers.
2. **Sample** the app containers back to back for every phase below —
   each `docker stats --no-stream` call takes about 2 s (it waits for a
   second CPU reading), so no `sleep`:

   ```bash
   apps=$(docker compose -p "$p" -f "$f" config --services | grep -xE 'backend|frontend' | tr '\n' ' ')
   ids=$(docker compose -p "$p" -f "$f" ps -q $apps)
   [ -n "$ids" ] || { echo "no app container is running" >&2; exit 1; }   # an empty list would sample every container
   while :; do
     docker stats --no-stream --format '{{.Name}};{{.CPUPerc}};{{.MemUsage}}' $ids | sed "s/^/$(date +%T);/"
   done > documentation/plans/<version>/resources.txt   # stopped after the last phase
   ```

3. **Idle** — 30 s without requests.
4. **Typical** — a fixed request rate for 2 min: the SRS NFRs' load profile
   turned into requests per second (users ÷ seconds between their
   requests), else a modest stated rate (5 requests/s). A saturating load
   would make «typical» the peak and the requests as large as the limits.
5. **Peak** — the fullest load that drives the stand over HTTP: the e2e
   suite, else API tests aimed at the stand's port, else the script below
   at a fixed concurrency (16 clients, 2 min). Tests that call the app
   in-process (`inject`, `TestClient`) put no load on the container.
6. **Time to ready.** Restart each app container and poll its readiness
   every 0.5 s from the host — `backend`'s `/health/ready` on its published
   port, `frontend`'s page on its own:

   ```bash
   docker compose -p "$p" -f "$f" restart backend
   n=0; until curl -fsS -o /dev/null "http://127.0.0.1:${APP_PORT:-<app-port>}/health/ready"; do n=$((n+1)); sleep 0.5; done
   [ "$n" -lt 2 ] && echo "ready after < 1 s" || echo "ready after ~$((n / 2)) s"
   ```

7. **Write «Ресурсы».** Per container: idle; typical — the median of the
   typical phase; peak — the maximum of the peak phase; CPU from
   `CPUPerc` (100% = one core = 1000m), memory from `MemUsage`. Requests =
   typical rounded up (CPU to 50m, memory to 64Mi); memory limit = peak ×
   1.5 rounded up to 64Mi; a CPU limit is a note, not a default. Then the
   date and how: the machine, the images' architecture (and «эмуляция» if
   so), the typical rate and its source, what drove the peak and for how
   long. `migrate` runs too briefly to sample; it gets `backend`'s requests.

The load script — written to `documentation/plans/<version>/load.py` when
nothing else drives the stand, aimed at the read operations a signed-in
user calls most, with a test role's token (the verify skill's `token.sh`,
or the test fixtures' sign-in). It sends GETs only: the how-line says
«нагрузка — только чтение». It counts the app's error answers apart from
connection failures on this machine (Docker Desktop's port forwarding drops
connections under load) — only the first are the app's:

```python
"""load.py (--rate R | --clients C) [--seconds S] URL... — R requests/s, or C clients as fast as they go.
TOKEN in the environment adds `Authorization: Bearer <TOKEN>`. Prints requests, the app's error answers, the
connection failures on this side, and p95 latency."""
import argparse, os, threading, time, urllib.error, urllib.request

ap = argparse.ArgumentParser()
mode = ap.add_mutually_exclusive_group(required=True)
mode.add_argument("--rate", type=float)
mode.add_argument("--clients", type=int)
ap.add_argument("--seconds", type=float, default=120)
ap.add_argument("urls", nargs="+")
args = ap.parse_args()
headers = {"Authorization": f"Bearer {os.environ['TOKEN']}"} if os.environ.get("TOKEN") else {}
lock, took, errors, threads = threading.Lock(), [], [0, 0], []  # [app error answers, connection failures]
end = time.monotonic() + args.seconds


def hit(url: str) -> None:
    started, kind = time.monotonic(), -1
    try:
        urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=10).read()
    except urllib.error.HTTPError:  # the app answered with an error status
        kind = 0
    except Exception:  # no answer: a refused, reset or timed-out connection on this side
        kind = 1
    with lock:
        took.append(time.monotonic() - started)
        if kind >= 0:
            errors[kind] += 1


def client(first: int) -> None:
    n = first
    while time.monotonic() < end:
        hit(args.urls[n % len(args.urls)])
        n += 1


if args.rate:
    start, n = time.monotonic(), 0
    while time.monotonic() < end:
        threads.append(threading.Thread(target=hit, args=(args.urls[n % len(args.urls)],)))
        threads[-1].start()
        n += 1
        time.sleep(max(0.0, start + n / args.rate - time.monotonic()))
else:
    threads = [threading.Thread(target=client, args=(i,)) for i in range(args.clients)]
    for t in threads:
        t.start()
for t in threads:
    t.join()
took.sort()
p95 = took[max(0, int(len(took) * 0.95) - 1)] * 1000 if took else 0
print(f"{len(took)} requests in {args.seconds:.0f} s, {errors[0]} app errors, {errors[1]} connection failures, "
      f"p95 {p95:.0f} ms")
```

`python3 load.py --rate 5 --seconds 120 <urls>` for the typical phase,
`--clients 16` for the peak. When it drove a phase, «Ресурсы» says so:
«пик — скрипт нагрузки, 16 клиентов, 2 мин, операции …».

The numbers are the stand's, on the developer's machine — the section
says so, and gives the SRS NFRs' load profile beside them. No Docker here:
say so in the report, and the section reads «Не замерено: <причина>, <дата>»
with the card's «Ресурсы» row the same.

## The variables file

`deploy/prod.env.example`, in git, unversioned like `deploy.md`: every variable prod reads, for the operator to fill
— or copy into their secrets store. The project's env:doc renders it from the config schema
(`env-and-config-contract.md` → The generator), never by hand; `scripts/build-images.sh` runs env:check first and
then copies it into the release folder as `<project>.env.example`. The layout is
`env-and-config-contract.md` → The layout of both files — a block per schema block, the marker line right above each
`NAME=value`, pairs split by a blank line:

```bash
# ===== backend и migrate =====

# [required] Среда приложения: test, dev или prod
APP_ENV=prod

# [required] [secret] Подключение к PostgreSQL; у migrate и backend свои учётки
DATABASE_URL=postgresql://<пользователь>:<пароль>@<хост>:5432/<база>?options=-csearch_path%3D<схема>

# [secret] Ключ API почтового сервиса; пусто — письма не отправляются
MAIL_API_KEY=

# Подробность логов: trace, debug, info, warn, error, fatal
LOG_LEVEL=info

# [required] Email первых администраторов через запятую
ADMIN_EMAILS=<адреса через запятую>

# ===== frontend =====

# [required] Узел и порт backend; в Kubernetes — полное имя backend.<namespace>.svc.cluster.local:3000
BACKEND_SERVICE=backend:3000

# [required] Протокол до backend: http или https
BACKEND_PROTOCOL=http

# [required] plain — HTTP на 8080; secure — TLS на самом поде
SECURE_MODE=plain

# Сеть внешнего прокси: X-Forwarded-For и X-Forwarded-Proto принимаются только от неё
TRUSTED_PROXY_CIDR=127.0.0.1/32
```

The value is the schema entry's `prod`. A required secret is `<секрет>` or a placeholder of its shape
(`postgresql://<пользователь>:<пароль>@<хост>…`); an optional one is empty; never a real value. The frontend's
`BACKEND_SERVICE`, `BACKEND_PROTOCOL` and `SECURE_MODE` are `[required]` although the image has defaults — the
operators set them explicitly, and DEPLOY.md's table says «да»; the value of `BACKEND_SERVICE` is the image's default
(`backend:<port>`), its description recalls the full name in a cluster. The frontend's other variables
(`TRUSTED_PROXY_CIDR`, the limits, the timeouts) carry no marker. Each description starts with a capital letter —
the generator makes it so; one that starts with a value or a name (`plain — HTTP…`) stays as it is, and a Latin
word in front is written `Email …`, `ID …`. `fill-kit-env.sh` fills `ADMIN_EMAILS` in the kit's copy only. It is not the root
`.env.example`, which lists only what the stands' `.local` files may hold, in the same layout.

## The sync test

Part of the compose-contract tests (Step 7), in the project's own test runner. What the schema already renders — the
variables per container, «Обязательна» and «Секрет», the names of the kit file — is not compared here: env:check and
the drift test (`env-doc.test.ts`, `test_env_doc.py`; `env-and-config-contract.md` → The tests) hold those. This test
parses the test stand's kit containers (the services of `docker-compose.test.yml` built from a target of the kit's
Dockerfiles), both compose files, the kit file `deploy/prod.env.example`, the schema, the Dockerfiles and
`scripts/build-images.sh`, parses the tables of `documentation/deploy/deploy.md` (plain Markdown tables with fixed
headers — split rows on `|`), and asserts:

1. **Sections.** Every `##` section of the template above is present, and «Карточка сервиса» is the first, with
   «### Состав комплекта и проверки образов» inside «Сборка образа», «Что изменилось для развёртывания» before
   «Обновление на новую версию» (each item ending «Источник: <версия>») and a «### С <прошлая> на <эта>» inside it;
   the document never mentions compose and names no repository path (`documentation/…`, `scripts/…`, `backend/…`
   outside the env-doc markers); with a frontend it says `svc.cluster.local` near `BACKEND_SERVICE` and gives
   `GET /health/ready` on 8080 as the check of the whole path. `deploy_check.py` holds the same on the kit's copy.
2. **Containers.** The test stand's kit containers equal the rows of «Контейнеры».
3. **Variables tables.** Each «Переменные» table sits between its `env-doc` marker pair, and a container with no
   variables has the «Переменных нет» line under its heading.
4. **Probes.** Each long-running service with an HTTP port has a liveness and a readiness row on its container port,
   and a worker without one a liveness row naming its check; `backend`'s paths are `/health/live` and
   `/health/ready`, and its readiness timeout is above 2 s; the path the test stand's `healthcheck` asks is the
   readiness row's. A startup row exists exactly when «Ресурсы»' time to ready exceeds 10 s, and then its threshold ×
   period is at least twice that time.
5. **Volumes.** No writable `volumes:` on the test stand's kit containers ⇔ the «Состояние и тома» section says
   there are none.
6. **Allowed values.** For a variable with a fixed set — `SECURE_MODE` (`plain`, `secure`), `APP_ENV`, `LOG_LEVEL`,
   a protocol — the value in both compose files and in the kit file, and each value in its «Пример / формат» cell,
   belongs to the set the schema or the image accepts.
7. **Named files.** A file name is a backtick span with no space or `/` ending in a known extension — `.tar .md
   .yaml .yml .example .pem .crt .key .sql .json .txt .env .local`; a logger name (`<project>.migrate`), a field
   (`res.statusCode`) or `schema.table` is not one. Every file name in `deploy.md` is one of the bundle's — the tar,
   `DEPLOY.md`, `<project>.env.example`, `openapi.yaml`, `OPERATIONS.md` — or is created by a numbered step of the
   document; a repository file (a compose file, the root `.env.example`, a stand's `.local` file) fails. And the
   «Комплект» line names every file the build script puts in the folder — `DEPLOY.md` as «этот файл», `openapi.yaml`
   included, `OPERATIONS.md` when `documentation/operations/operations.md` exists.
8. **Card.** «Архитектура» equals `PLATFORM` in `scripts/build-images.sh`; «Образ» says «без оболочки» exactly when
   the final `FROM` of the Dockerfiles is a shell-less base; every UID in «Пользователь» and every `runAsUser` in
   «Безопасность пода» equals that container's Dockerfile `USER`.
9. **Pod security.** Every `tmpfs:` path of a test stand's kit container is a write path of that container in
   «Безопасность пода».
10. **Resources.** «Ресурсы» has a row per long-running app container with the requests and the memory limit filled
    and a date line — or it reads «Не замерено», and so does the card's row.
11. **Dependencies.** Each variable in «Адрес в переменной» is a schema entry, in the «Переменные» table of a
    container its «Направление» names.
12. **DBA.** The PostgreSQL major equals the major of the database image in `docker-compose.test.yml`; the schema
    equals the `search_path` of the `migrate` service's `DATABASE_URL` in `docker-compose.test.yml` and of the kit
    file's `DATABASE_URL` (asyncpg: the one the code gives the engine); every `CREATE EXTENSION` in
    `documentation/db/migrations/*.sql` is named in «Расширения» (or the row says «нет» and there is none);
    every `GRANT` and `ALTER DEFAULT PRIVILEGES` statement of `docker/db-init/roles.sql` is in the section's SQL, whitespace aside — the database grant, which `roles.sql`
    builds with `format('%I', current_database())`, as `GRANT CREATE ON DATABASE <база> TO <migrate account>`; and
    `roles.sql` creates the migrate account itself, so neither app container connects as the database image's
    superuser (`POSTGRES_USER` in `docker-compose.test.yml` is in no app service's `DATABASE_URL`).
13. **Stop.** «Остановка» names `SHUTDOWN_TIMEOUT_SEC` with the schema's default and recommends a
    `terminationGracePeriodSeconds` at least 5 s above it; `backend`'s `stop_grace_period` on the test stand is at
    least as long.
14. **Tracing.** «Трассировка» says «Нет.» exactly when the schema has no `OTEL_` entry.
15. **Scaling.** «Масштабирование» has a row per long-running app container with a filled «Реплик» and «Почему
    так», and the card's row agrees with it.
16. **Node memory.** For a Node backend, `NODE_OPTIONS` of the test stand's `backend` holds a `--max-old-space-size`
    at most 80% of «Ресурсы»' memory limit.

The failure message names the file to fix: «deploy.md: контейнер worker есть в docker-compose.test.yml, но нет в
таблице "Контейнеры"», «deploy.md: SECURE_MODE = false, допустимо plain или secure», «deploy.md: файл
docker-compose.prod.yml в комплект не входит», «deploy.md: runAsUser backend 0, в Dockerfile USER 1000».

The test reads the document; whether the built folder really holds the
files is checked at build time — `scripts/build-images.sh` ends by looking
up each file `DEPLOY.md` names in `release/<version>/` and fails naming the
one that is missing. Someone who adds a variable and forgets env:doc, or
changes a port or a `USER`, or adds an extension and forgets the document,
then finds out in CI, not from the operators.
