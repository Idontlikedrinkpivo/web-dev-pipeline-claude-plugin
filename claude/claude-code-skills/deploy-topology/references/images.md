# Images: what each container's image holds and how they are handed over

Read this at Step 2 and Step 8. The images are an SPA frontend on unprivileged nginx and a backend in
its runtime, handed over as one tar. Match the shapes below; do not add labels or ports they do not have —
each extra one is a fact the operators must check and nobody asked for. What every image holds, and why:

- **An unprivileged process with a numeric `USER`** — a Kubernetes platform's preflight (`runAsNonRoot`)
  can verify only a number. The app runs under any other UID the platform sets as well: the files are readable
  by everyone and it writes nothing but `/tmp` (`image_preflight.py` proves it under UID 5000).
- **Only what runs** — a final stage copies named paths, never the whole context, so no compose file, `.env*`,
  `Dockerfile`, test, document, client source or key reaches the image (`.dockerignore` below).
- **The version inside** — `APP_VERSION` and `CI_COMMIT_SHORT_SHA` in the environment; the backend also has the
  `app_build_info` metric.
- **A root filesystem the process never writes** — the test stand runs it `read_only`, as the restricted
  namespace of the prod pod does.
- **Pinned bases, checked against the registry** — a remembered or floating tag builds a different image
  tomorrow.
- **Healthchecks through the image's own runtime** — no `wget`/`curl` to install, and a shell-less image
  has none.
- **Everything the client loads inside the image** — fonts and libraries too: a closed network reaches no CDN.
- **The SQL migrations at their repository path** — the backend image carries
  `documentation/db/migrations/`, the one place migrations live, not a copy in the code tree.
- **A tag with the app version and the build date**, nginx's upload size and timeouts from the SRS NFRs,
  and a backend without a shell when the project chose one.
- **Nothing about the network built in** — the frontend's nginx takes the backend's address from `BACKEND_SERVICE`
  and its DNS servers from the pod's `/etc/resolv.conf` at every start; one image runs in Compose and in Kubernetes
  alike, and an «adapted image for the cluster» is never built.

Contents:

- Which images
- Shell or no shell — asked once per project
- Checking a tag
- The scanner's version
- What stops the hand-over (Step 8, item 5)
- Backend image — with a shell (TypeScript)
- Backend image — with a shell (Python)
- Backend image — without a shell
- A worker container
- `.dockerignore`
- Healthchecks through the runtime
- Frontend image — the reference (SPA)
- Frontend image — without a shell (only on the owner's decision)
- The images' smoke
- Version, date, tag
- Architecture
- The candidate: one build, checked and handed over
- Hand-over: one tar and the release folder

## Which images

One image per container of the architecture (foundation §1 «Состав
системы», the containers view). The project's answer to the shell question
(below) picks the column; both run as a numeric non-root UID:

| Container | Image | With a shell | Without a shell | UID |
|---|---|---|---|---|
| Backend API (and its `migrate` one-shot — same image, other command), TypeScript | `<project>-backend` | `node:<pinned>-alpine` | `gcr.io/distroless/nodejs<major>-debian<N>:nonroot`, built on `node:<pinned>-<codename>-slim` of the same Debian branch | 1000 / 65532 |
| Backend API, Python | `<project>-backend` | `python:<pinned>-slim` | `gcr.io/distroless/cc-debian<N>:nonroot` with a uv-managed CPython from a build stage on the same branch | 10001 / 65532 |
| Backend API, Go — `image-go.md` | `<project>-backend` | `alpine:<pinned>` with the built binaries | `gcr.io/distroless/static-debian<N>:nonroot` | 10001 / 65532 |
| SPA client (React + Vite) | `<project>-frontend` | `nginxinc/nginx-unprivileged:<version>-alpine-slim` by digest — whatever the answer | only on the owner's direct decision about the frontend (below): an nginx image with no shell, by digest (e.g. `cgr.dev/chainguard/nginx`) | 101 / 65532 |
| SSR client (Next.js) | `<project>-frontend` | `node:<pinned>-alpine` with `output: "standalone"`, shaped like the backend; no nginx | the backend's distroless Node shape | 1000 / 65532 |

No client in the architecture → only the backend image. `<project>` is the
kebab-case project name. Base references are exact — a version tag, or a
digest where the vendor publishes only moving tags — never `latest` alone
or a bare major (Step 2).

The UID is a number in the Dockerfile's last `USER` line: Kubernetes'
`runAsNonRoot` can verify only a numeric user, so `USER node` or
`USER nonroot` fails the platform's check even though it is not root.

## Shell or no shell — asked once per project

An image without a shell holds the runtime and the app only: no `sh`, no
package manager, no `wget`/`curl`. Scanners find less in it, and some
platforms accept nothing else; the cost is that nobody can `docker exec …
sh` into it. The app behaves the same either way.

Before asking, look for the answer: the «Образ» row of «Карточка сервиса»
in `documentation/deploy/deploy.md`, else the base of existing Dockerfiles,
else the progress file's Step 2 row of an interrupted run. Found — reuse it
without asking. Not found — ask once, the first time this stage writes
Dockerfiles, per `pipeline` → `references/question-format.md`:

```text
**Вопрос 1 из M. Образы с оболочкой или без**

Речь об образе backend. В образе без оболочки нет `sh`, утилит и пакетного
менеджера: зайти в контейнер командой `docker exec … sh` нельзя, зато сканер
находит в нём меньше уязвимостей, а платформы с правилом «образ без оболочки»
его принимают. Приложение работает одинаково (`distroless` — образ только с
рантаймом: Node или Python, без утилит ОС). Образ фронта остаётся с оболочкой
в обоих случаях: только так nginx берёт адрес бэкенда и DNS из переменных и
из настроек пода.

  A. Без оболочки — distroless; проверки делает сам рантайм или кластер.
  B. С оболочкой — alpine / slim; тоже без root и с защитой контейнера. (рекомендую)

Рекомендую B: проверка образа перед размещением часто заходит в него через
`sh`, а фронт настраивается обычными переменными окружения.

Ответьте сообщением: буква или свой текст.
```

B is the default recommendation: a platform's preflight often lists an image through `--entrypoint sh`, and a
`preStop` that runs `sleep` inside the container needs that binary. «(рекомендую)» moves to A, with the reason
«<платформа, куда уходит сервис, требует образ без оболочки>», only when the user or their platform's requirements
say so. Write the answer into the progress
file's Step 2 row at once («Образ: с оболочкой»), and into the card in
Step 8 («Образ: с оболочкой» | «Образ: backend без оболочки, frontend с оболочкой»).

**The frontend keeps its shell, whatever the answer** — the executor never picks the shell-less frontend itself.
Its entrypoint renders the nginx templates at the container's start: the backend's address from `BACKEND_SERVICE`,
the DNS servers from the pod's `/etc/resolv.conf`. A shell-less nginx renders nothing at start, so the network is
either built in (Docker's DNS `127.0.0.11` and `backend:<port>` — exactly what broke a cluster: pods Ready, static
files served, `/api/*` 502, and the probes, each asking its own container, saw nothing) or mounted
by the operators. Only when the owner's own words ask for it about the frontend («фронт тоже без оболочки», a
platform rule naming every image) — one more question, with the warning:

```text
**Вопрос 1 из M. Образ фронта без оболочки**

Образ nginx без оболочки не читает переменные окружения: в кластере адрес
бэкенда, DNS-сервер, сеть прокси и лимиты не задаются переменными — эксплуатация
монтирует файл `/etc/nginx/conf.d/upstream.conf` (DEPLOY.md даст его образец), и
без этого файла фронт не стартует. Один и тот же образ останется для Compose и
Kubernetes, но настройка станет файлом, а не переменными.

  A. Фронт с оболочкой — настройка переменными, как у backend. (рекомендую)
  B. Фронт без оболочки — эксплуатация монтирует `upstream.conf`.

Рекомендую A: <почему — правило платформы, если оно есть, и цена файла для эксплуатации>.

Ответьте сообщением: буква или свой текст.
```

B goes into the card's «Образ» row («frontend без оболочки — настройка файлом `upstream.conf`») and the progress row.
In no variant does an image carry `127.0.0.11` or a backend's address: `deploy_check.py` finds the literal in
`frontend/nginx/`, the Dockerfiles and the kit's `build/`, and a `proxy_pass` with an address in place of
`$backend_upstream`; `image_preflight.py contents` finds it inside the built image.

## Checking a tag

Every base reference is checked against its registry before it goes into a
Dockerfile — never written from memory or from another project:

```bash
docker buildx imagetools inspect node:<version>-alpine
docker buildx imagetools inspect gcr.io/distroless/nodejs<major>-debian<N>:nonroot
```

- The tag exists, and its manifest list holds the card's architecture
  (`linux/amd64`, or `linux/arm64`).
- A moving tag — distroless publishes no patch tags; some vendors give only
  `latest` for free — is pinned by the `Digest:` line it prints:
  `FROM gcr.io/distroless/nodejs22-debian13:nonroot@sha256:<digest>`. A
  digest is immutable, so two builds of one commit still match.
- **Distroless: the newest Debian branch.** `debian<N>` is the highest `N`
  the registry has for this runtime and the card's architecture (2026-10:
  `debian13`). An older branch keeps fixes later or never: on 2026-10-23
  `nodejs22-debian12` carried a CRITICAL in `libssl3` that Debian had
  fixed, which stops every hand-over at Step 8, item 5, while `nodejs22-debian13`
  had no HIGH or CRITICAL. The build stage sits on the same branch
  (`node:<pinned>-trixie-slim` for `debian13`, `bookworm` for `debian12`)
  so native modules link against the glibc the runtime has.
- The Node major of a distroless runtime equals the build stage's: native
  modules are compiled for that ABI.
- After the first build: `docker image inspect --format '{{.Config.User}}
  {{json .Config.Entrypoint}} {{json .Config.Cmd}}' <image>:<tag>` — the
  user is the number the card names, and the entrypoint is what `CMD`, the
  healthcheck and the `migrate` command assume.

- **At every version, again, before the candidate.** A pinned tag or digest stops getting fixes, so `work` resolves each base
  once more at its close (`work` → `references/close.md` → The build that is checked): a newer patch tag of the same line or a new
  digest of the same moving tag replaces the old one in its own commit. Never at the kit: a base changed there makes a build
  nobody has checked. The scan then runs on the new one.

No access to the registry here: say so and leave the placeholder for the
user rather than a remembered tag.

## The scanner's version

The scanner runs with access to the machine's Docker, so it is pinned as a base image is: version and digest, in
`scripts/trivy_images.py` (`VERSION`, `DIGEST`) and nowhere else; the security audit's three scanners — in
`security-audit` → `references/scanners.md`.

- **Who and when.** The plugin's author, when releasing the plugin: its release check names a newer version. A project
  gets it with the plugin's update — copy `trivy_images.py` and `scan_summary.py` into `scripts/` again;
  `deploy_check.py` finds a copy with another scanner version.
- **Which.** At least seven days old, with no open security advisory of the vendor (the repository's Security →
  Advisories page); the digest is the `Digest:` line of `docker buildx imagetools inspect <image>:<version>` — the
  whole image index, not one architecture's.
- **An advisory on the pinned version** — the author moves to the fixed version at once, without the seven days.
- **Never at scan time.** In March 2026 a malicious trivy image was served for days: «a newer one is out, take it»
  is `latest` again. `scan/summary.txt` names the version and, when a newer one is out, says it comes with the
  plugin's update; the scan stays on the pinned one. The vulnerability database is separate and refreshes by itself.
- **The npm and Python tools the plugin runs** (`npx`, a global install, `npm init`, `uvx`) follow the same rule, except
  that `npx` and `uvx` take no digest: only the exact version is pinned, never `@latest` and never a bare name. The versions' home is `pipeline` →
  `scripts/tool_versions.py`; a command in a reference repeats the version, and the release check compares them. A tool the
  project has as its own dependency (`npx playwright test`, `uv run pytest`) keeps the version of the project's lockfile.
  The release check names a newer version of such a tool only when the pinned one is over 30 days old: some come out
  daily, and their lines would bury the scanners'.

## What stops the hand-over (Step 8, item 5)

**A secret in an image** always stops it: `trivy_images.py` exits 2. Remove it from the image, rotate it (a key
that reached an image counts as compromised) and rebuild. There is no «pass as is» here. The report says where to
look — the rule, the file and the lines, never the value or the lines' text: the reports go to the operators. The image's own name in
place of a file means the image's environment or build history: `docker image inspect <image>`,
`docker history --no-trunc <image>`.

**A check that did not run** stops it as well: a scan that failed or ran out of its 15 minutes, a report that is gone, changed or
another run's, a tar built after its scan. `close_iteration.py` compares the kit the same way as `deploy_check.py` and
does not count it. The images are not rebuilt for that — the same tar is scanned again, from the tar itself when docker no longer
has them:

```bash
python3 scripts/trivy_images.py release/<version>/<project>-<version>.tar release/<version>/scan; python3 scripts/scan_summary.py release/<version>/scan <version>
```

A kit without `scan/images.json` was scanned by an earlier copy of the two scripts: copy both from
`deploy-topology/scripts/` first, then the same command.

**Any CRITICAL** stops it until it is fixed or the user permits it by number, until a date and for this one build: in the base
image, in a dependency, with a fix or without one.

- In a dependency: update it to the fixed version, rebuild, rescan. No fix exists — the question below, its A
  being «Заменить `<пакет>` на `<другой пакет>` и пересобрать».
- In the base image: first try what changes nothing in the app — a fresh digest of the same tag, then the newest
  Debian branch (distroless) or a newer patch tag; rebuild and rescan. Still there — the question below.

The hand-over stops with one question per `pipeline` → `references/question-format.md`; several CRITICALs of one package
go into one question, all their numbers named. Its text is the same whether Step 8 runs in this stage or inside
`upgrade-code`, which has no audit question of its own to share:

```text
**Вопрос 1 из M. Критическая уязвимость в базовом образе**

Сканер нашёл в образе `<project>-backend` критическую уязвимость
`<CVE>` в пакете `<пакет> <версия>`: <исправление вышло (`<версия>`), а в
базовом образе `<база>` его ещё нет | исправления пока нет>. Платформа может
не принять такой образ на проверке перед установкой.

  A. Перейти на базу `<чистая база>` и пересобрать — сканер её проверил.
     Приложение и безопасность после этого проверим ещё раз.
  B. Подождать исправленную базу — комплект не передаём, пока сканер не чист.
  C. Передать как есть — на срок и только эту сборку (`<тег образов>`).
     Напишите рядом с буквой, до какой даты и почему, например: «C, до
     2027-01-15, приложение этот пакет не вызывает». Если образы соберём
     заново или срок пройдёт до закрытия версии, решать придётся снова.

Рекомендую A: <почему>.

Ответьте сообщением: буква или свой текст.
```

A appears only when the tries above found a clean base. On C without a date or a reason ask for what is missing: both are the
user's, never filled in for them — a permission with neither once covered any vulnerability of any later build.

C counts in one place, the «Релиз» row of `documentation/plans/<version>/summary.md`, in the form of `pipeline` →
`references/summary.md` → «Принятый риск» в строке «Релиз». The kit is usually built before that summary exists: write the finished
«принятый риск — …» text into row 8 of `documentation/plans/<version>/progress-deploy.md` (inside `upgrade-code`, which has no such file, into
the closing report), and the summary's «Релиз» row takes it from there at the close. Never create `summary.md` for this: its presence tells every
script that the version is closed. «Образы» in `security-audit.md`, when there is an audit, points to the permission. The kit's
`scan/summary.txt` still names the CRITICAL, and `close_iteration.py` counts the kit only when the row permits every one of them.
**After a rebuild** the question is asked again, though the vulnerability is the same: the permission names the
build it was given for, and never gets the new tag without the user's word.

The scan's files are readable by their owner alone. An archive or a copy belongs to whoever unpacked it; from a shared folder other
accounts cannot read them until the owner opens access.

## Backend image — with a shell (TypeScript)

```dockerfile
FROM node:<pinned>-alpine AS build
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci
COPY . .
# → /app/dist
RUN npm run build

FROM node:<pinned>-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY package.json package-lock.json* ./
RUN npm ci --omit=dev \
  && rm -rf /usr/local/lib/node_modules /opt/yarn-* /root/.npm \
     /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack /usr/local/bin/yarn /usr/local/bin/yarnpkg
COPY --from=build /app/dist ./dist
# same repo-relative path the runner reads
COPY documentation/db/migrations ./documentation/db/migrations
# last, so a new version does not rebuild the layers above
ARG APP_VERSION=dev CI_COMMIT_SHORT_SHA=unknown
ENV APP_VERSION=$APP_VERSION CI_COMMIT_SHORT_SHA=$CI_COMMIT_SHORT_SHA
# the image's `node` user, by number
USER 1000
EXPOSE 3000
CMD ["node", "dist/<entry>.js"]
```

- `dist/<entry>.js` is the build output of the one file that calls
  `listen` — `src/index.ts` → `dist/src/index.js` or `dist/index.js`,
  by the tsconfig's `rootDir`/`outDir`; the manifest's `start` script
  names it. The `migrate` command is the build output of the migrate
  script the same way (`src/migrate.ts`). A runner kept outside what `build` compiles, such as `scripts/migrate.ts`, never
  reaches the image: move it into `src/`. Read both from the project, never from this page.
- Two stages: the build stage has the TypeScript toolchain; the runtime
  stage installs production dependencies only (`npm ci --omit=dev`, the
  manifest copied before the code so the dependency layer is cached) and
  copies the compiled `dist`. `npm run build` compiles the application only: tests stay out of `dist` through
  the build's own tsconfig, or they ship in the image.
- **No package manager in the runtime image.** The base carries npm, corepack and Yarn with dozens of packages of their own; nothing
  runs them after the build, but the scanner counts them: in a project of 98 findings 52 were npm's, the only CRITICAL among them,
  and it stopped the kit. The official image's guide says the same («Smaller images without npm/yarn»). So `CMD`, the `migrate`
  command and the healthcheck call `node dist/…` directly, never `npm run` or `npx`. An SSR client's runtime stage drops them too.
- **Memory.** `NODE_OPTIONS=--max-old-space-size=<75% of the memory limit, in MB>` is set in compose and in
  DEPLOY.md's «Ресурсы», never in the image: the limit is the operators'. Without it V8 can outgrow the limit
  and the container is killed under load.
- Files stay root-owned and the process runs as 1000: it can read its code
  and cannot change it. It writes nothing but `/tmp`, which compose and
  the cluster mount as a tmpfs / `emptyDir` over a read-only root.
- The SQL migrations travel inside the image: `documentation/db/migrations/`
  is copied to the same relative path under `WORKDIR`, because the
  project's migrate command reads it by that path (`repo-scaffold` §4). The
  build context therefore includes that folder — the repo root, not a
  backend subfolder — and `.dockerignore` does not exclude it. The
  `migrate` service runs this same image with the migrate command; the app
  process never migrates on start (Step 4).
- `EXPOSE` the app port, `CMD` in exec form, so the process is PID 1 and
  gets SIGTERM itself (the entry point handles it — graceful shutdown in
  `SHUTDOWN_TIMEOUT_SEC`). The entrypoint is the base image's.

## Backend image — with a shell (Python)

```dockerfile
FROM python:<pinned>-slim AS build
COPY --from=ghcr.io/astral-sh/uv:<pinned> /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev

FROM python:<pinned>-slim
WORKDIR /app
ENV PATH=/app/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin app
COPY --from=build /app/.venv ./.venv
# and the migrate tool's config, e.g. alembic.ini
COPY --from=build /app/<source-dir> ./<source-dir>
COPY documentation/db/migrations ./documentation/db/migrations
ARG APP_VERSION=dev CI_COMMIT_SHORT_SHA=unknown
ENV APP_VERSION=$APP_VERSION CI_COMMIT_SHORT_SHA=$CI_COMMIT_SHORT_SHA
USER 10001
EXPOSE 8000
CMD ["python", "-m", "<package>.bootstrap.serve"]
```

- The system user is created in the runtime stage, so its UID is fixed
  at 10001 rather than whatever `useradd` picks next.
- `PYTHONDONTWRITEBYTECODE=1`: the root filesystem is read-only, so the
  interpreter must not try to write `__pycache__`; `UV_COMPILE_BYTECODE=1`
  compiles it at build time instead, which also shortens the start.
- `CMD` is the stack's production entry (`fastapi` →
  `references/service-endpoints.md`: JSON logging configured first, then
  uvicorn with `SHUTDOWN_TIMEOUT_SEC` as its graceful timeout) — not
  `fastapi run`, never `--reload`.
- **Workers.** One worker process per container; scale by replicas, not
  workers. An app the architecture runs with several workers needs
  `prometheus_client`'s multiprocess mode, its directory
  (`PROMETHEUS_MULTIPROC_DIR`) on a tmpfs such as `/tmp` — `fastapi` says how.

## Backend image — without a shell

TypeScript:

```dockerfile
# the runtime's Debian branch (trixie = 13): same glibc for native modules
FROM node:<pinned>-<codename>-slim AS build
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci
COPY . .
# → /app/dist and production-only node_modules
RUN npm run build && npm prune --omit=dev

FROM gcr.io/distroless/nodejs<major>-debian<N>:nonroot@sha256:<digest>
WORKDIR /app
ENV NODE_ENV=production
COPY --from=build /app/package.json ./
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
COPY documentation/db/migrations ./documentation/db/migrations
ARG APP_VERSION=dev CI_COMMIT_SHORT_SHA=unknown
ENV APP_VERSION=$APP_VERSION CI_COMMIT_SHORT_SHA=$CI_COMMIT_SHORT_SHA
USER 65532
EXPOSE 3000
# the entrypoint is node itself
CMD ["dist/<entry>.js"]
```

The entrypoint is the node binary (`/nodejs/bin/node` — confirm with
`docker image inspect`), so `CMD` and the `migrate` service's `command:`
are node's arguments (`["dist/<migrate-entry>.js"]`), and the compose
healthcheck calls node by that full path: `node` is not on the image's
`PATH`.

Python:

```dockerfile
# the runtime's Debian branch (trixie = 13)
FROM debian:<codename>-<pinned>-slim AS build
COPY --from=ghcr.io/astral-sh/uv:<pinned> /uv /bin/uv
ENV UV_PYTHON_INSTALL_DIR=/python UV_PYTHON_PREFERENCE=only-managed \
    UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
# the project's .python-version / requires-python
RUN uv python install <python-version>
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev --no-editable

FROM gcr.io/distroless/cc-debian<N>:nonroot@sha256:<digest>
# same path: the venv's interpreter link points here
COPY --from=build /python /python
WORKDIR /app
COPY --from=build /app/.venv ./.venv
COPY --from=build /app/<source-dir> ./<source-dir>
COPY documentation/db/migrations ./documentation/db/migrations
ENV PATH=/app/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1
ARG APP_VERSION=dev CI_COMMIT_SHORT_SHA=unknown
ENV APP_VERSION=$APP_VERSION CI_COMMIT_SHORT_SHA=$CI_COMMIT_SHORT_SHA
USER 65532
EXPOSE 8000
CMD ["/app/.venv/bin/python", "-m", "<package>.bootstrap.serve"]
```

`cc` carries glibc and libgcc, which the uv-managed standalone CPython
needs; the interpreter is copied to the same path it was installed at, so
the venv's links resolve. When the stack skill documents another minimal
Python image, use that instead.

Go: both variants, with a shell and without, are in `image-go.md`.

## A worker container

A background worker (a queue consumer, a scheduler) is the backend image with another `command`: no image of its
own, one process per container, the same SIGTERM rule. With no HTTP server, its liveness is one of:

- a minimal HTTP endpoint on its own port, when the stack makes that cheap;
- a heartbeat file in `/tmp`, touched by the work loop and checked through the runtime
  (`node -e` / `python -c`: the file is younger than N seconds).

Its row in DEPLOY.md's «Сеть и проверки» names which, and a scheduler is named under «Масштабирование» as a
one-instance component with its lock.

## `.dockerignore`

One beside each build context, written whole, the same for the repository root and for a subfolder. A final stage
copies named paths, and this file keeps the rest out of the build context as well, so a `COPY . .` in a build stage
never sees a key:

```text
documentation/**
!documentation/db/migrations/**
!documentation/api/**
release/
tests/
test/
coverage/
*.md
**/.git
**/node_modules
**/.venv
**/__pycache__
**/*.dockerignore
**/Dockerfile*
**/*.Dockerfile
**/docker-compose*.y*ml
**/compose*.y*ml
**/.env
**/.env.*
**/*.pem
**/*.key
**/*.crt
**/*.p12
**/*.pfx
```

Docker reads the list by two rules, and either can let a secret into the build:

- **The last line that matches wins.** The documents a build needs are let in at the top and the secrets are closed at
  the bottom; the other way round `!documentation/db/migrations/**` brings back a `.env` or a key lying beside the
  migrations. A project's own `!` line (`!README.md`) goes above the secrets too.
- **A line without `**/` works in the root only.** `.env` alone passes `backend/.env`, so what is never wanted in any
  folder has `**/`. `release/`, `tests/`, `test/`, `coverage/` and `*.md` stay without it: with it they hide code
  such as `src/release/` or `src/templates/mail.md`, and the build misses a module. Tests of a part that lies in a
  subfolder of the context are closed by their path: `backend/tests/`.

`documentation/api/` is there only when the build generates a client from the contract; a final stage does not
copy it; without such a build drop the line. Name no folder above the migrations (`!documentation/db/`): Docker would
take the whole of it, and every edit of `schema.md` would rebuild the image. `documentation/db/migrations/` is the one
folder of `documentation/` an image holds: migrations are runtime. A `<Dockerfile>.dockerignore` beside a Dockerfile
replaces this file for that Dockerfile, so it is written whole too. `deploy_check.py` tries the list on example paths,
the way Docker reads it; `image_preflight.py contents` looks at the built image.

## Healthchecks through the runtime

The compose healthcheck of `backend` asks `/health/ready` with the
image's own runtime — never `wget` or `curl`, which a minimal image does
not have (and an image without them would stay unhealthy forever):

| Image | `healthcheck.test` |
|---|---|
| Node (alpine) | `["CMD", "node", "-e", "fetch('http://127.0.0.1:<port>/health/ready').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"]` |
| Node (distroless) | the same with `/nodejs/bin/node` in place of `node` |
| Python (slim or distroless, venv on `PATH`) | `["CMD", "python", "-c", "import sys,urllib.request as u; sys.exit(0 if u.urlopen('http://127.0.0.1:<port>/health/ready', timeout=2).status==200 else 1)"]` |
| Go (alpine or distroless) | `["CMD", "/app/server", "healthcheck"]` — the binary's own subcommand (`image-go.md`) |
| Frontend nginx (alpine) | `["CMD", "wget", "-qO-", "http://127.0.0.1:8081/_healthz"]` — nginx has no HTTP client of its own; busybox's `wget` is part of this image |
| Frontend nginx (no shell) | none — the kubelet probes over HTTP and needs no binary; compose treats the running container as up |

`/health/ready` touches the database, so `up --wait` means "the app can
serve", not "the process started".

## Frontend image — the reference (SPA)

```dockerfile
FROM node:<pinned>-alpine AS build
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci
COPY . .
# → /app/dist
RUN npm run build

FROM nginxinc/nginx-unprivileged:<version>-alpine-slim@sha256:<digest>
# The entrypoint renders templates/*.template into /tmp at every start, from the environment; the DNS servers come
# from the container's /etc/resolv.conf (Docker's in Compose, the cluster's in Kubernetes). Below are only defaults.
ENV NGINX_ENVSUBST_OUTPUT_DIR=/tmp NGINX_ENTRYPOINT_LOCAL_RESOLVERS=1 NGINX_ENTRYPOINT_QUIET_LOGS=1 \
    BACKEND_SERVICE=backend:<app-port> BACKEND_PROTOCOL=http SECURE_MODE=plain \
    LOG_LEVEL=notice TRUSTED_PROXY_CIDR=127.0.0.1/32 \
    MAX_BODY_SIZE=<from the NFR> CLIENT_TIMEOUT=<from the NFR> BACKEND_TIMEOUT=<from the NFR>
COPY nginx/ /etc/nginx/
COPY --from=build /app/dist /usr/share/nginx/html
ARG APP_VERSION=dev CI_COMMIT_SHORT_SHA=unknown
ENV APP_VERSION=$APP_VERSION CI_COMMIT_SHORT_SHA=$CI_COMMIT_SHORT_SHA
# the base image's user, written out for the contract test
USER 101
EXPOSE 8080
# nginx finishes the requests in progress on SIGQUIT and cuts them on SIGTERM
STOPSIGNAL SIGQUIT
CMD ["nginx", "-g", "daemon off;"]
```

The base image already runs as UID 101 and listens on 8080. `nginx/` in
the client folder is copied from this skill's `assets/nginx/` —
`nginx.conf` and `templates/*.template` — as they are, with only these
write-time values filled:

| Placeholder | File | Value |
|---|---|---|
| `<<SERVICE>>` | `nginx.conf`, three log formats | `<project>-frontend` |
| `<<CONF_DIR>>` | `nginx.conf`, `default`, `plain`, `secure`, `runtime` templates | `/tmp` (rendered at start); `/etc/nginx/conf.d` only in the shell-less variant the owner chose (rendered at build) |

The Dockerfile's `ENV` holds the defaults of the three limits, from foundation §1 «Решения по NFR»: `MAX_BODY_SIZE`
from the NFR for the largest upload (`4G`), `CLIENT_TIMEOUT` from the longest client request or upload (`600s`),
`BACKEND_TIMEOUT` from the longest backend response (`600s`). When the SRS names no such NFR, write nginx's defaults
(`1m`, `60s`, `60s`) and say so in the report — never another project's values. The
body limit covers the request as sent: a file sent as base64 inside JSON
is a third larger than the file, so size the limit to the encoded body and
say so. A Content-Security-Policy is added only when foundation §1
security decisions set one; otherwise the commented note stays.

At container start the base image renders every template into `/tmp`
(`NGINX_ENVSUBST_OUTPUT_DIR`) from the environment, so one image serves every
environment and `/tmp` is the only path it writes:

| Variable | Meaning | test / dev | prod |
|---|---|---|---|
| `BACKEND_SERVICE` | `host:port` of the backend | `backend:<app-port>` | `backend:<app-port>` in compose; the **full DNS name** in a cluster (`backend.<namespace>.svc.cluster.local:<app-port>`): nginx's resolver does not use the search domains |
| `BACKEND_PROTOCOL` | `http` or `https` to the backend; `https` verifies the certificate against a mounted `/etc/nginx/ssl/backend-ca.pem` and does not start without it | `http` | `http` (same network) |
| `LOG_LEVEL` | nginx's error log: `debug`, `info`, `notice`, `warn`, `error`, `crit` | `notice` | `notice` |
| `TRUSTED_PROXY_CIDR` | the network of the proxy in front: `X-Forwarded-For` and `X-Forwarded-Proto` are believed only from it | `127.0.0.1/32` | the operators' ingress network; with TLS on that proxy and this left at the default the backend sees `http` |
| `MAX_BODY_SIZE` | the largest request body, nginx's size format (`1m`, `4G`); a larger one gets 413 | the image's default | the image's default, or the operators' value agreed with their ingress |
| `CLIENT_TIMEOUT` | how long nginx waits between reads and writes to the client (`600s`) | the image's default | the same |
| `BACKEND_TIMEOUT` | how long nginx waits to connect to, write to and read from the backend (`600s`) | the image's default | the same |
| `SECURE_MODE` | `plain` — HTTP on 8080; `secure` — TLS 1.2/1.3 and HTTP/2 on 8080 with `/etc/nginx/ssl/fullchain.pem` and `privkey.pem` mounted read-only | `plain` | `plain` behind the operator's TLS terminator; `secure` when this nginx terminates TLS itself |

- `/api/` is proxied to the backend on the same origin, with the
  forwarding, `X-Request-ID` and `X-Correlation-ID` headers. The SPA calls
  relative `/api/...` URLs; no CORS, no build-time API host. The location is `^~ /api/`: a plain prefix gives way to
  the rules by a file's ending, and a picture the backend serves (`/api/files/1/a.png`) is looked for among the
  site's own files and gets 404.
- **The backend is looked up per request.** `upstream.conf` holds the address in a variable
  (`map … $backend_upstream` from `BACKEND_SERVICE`, every `proxy_pass $backend_upstream`) and
  `resolver ${NGINX_LOCAL_RESOLVERS} valid=10s ipv6=off;` — the servers of the container's own `resolv.conf`
  (`NGINX_ENTRYPOINT_LOCAL_RESOLVERS=1`): Docker's DNS in Compose, the Cluster DNS in Kubernetes. Never an `upstream`
  block, which resolves once at the start: nginx would die when the backend is not up yet and would keep a dead
  address after the backend is recreated. A backend that is down gives 502 on `/api/`; the container and the static
  files keep working. `dnsPolicy`, `dnsConfig` or a manifest edit cannot fix a DNS server built into the image —
  that is why none is.
- **In Kubernetes `BACKEND_SERVICE` is the full name** `<service>.<namespace>.svc.cluster.local:<port>`: nginx's own
  DNS client does not apply the search domains of `resolv.conf`, so a short name does not resolve even when both
  Services sit in one namespace. The schema's description of the variable, DEPLOY.md and the kit file say so.
- `X-Forwarded-Proto` passes on what the proxy in front said — `http` or `https`, and only from `TRUSTED_PROXY_CIDR`
  — so the backend knows the client came over TLS. From anybody else, or with another value, it is the scheme of the
  connection itself: the backend trusts nginx, and a forged header would reach the application.
- **Only `/api/` and `= /health/ready` reach the backend.** `/health/ready` through the frontend on 8080 is the
  check of the whole path after a deployment — 200 means nginx found the backend by its name and the backend its
  database; the frontend's probes stay on `/_healthz` (8081), which never asks the backend, so a probe on this path
  would restart a frontend that is not at fault. The other service addresses — `/metrics`, `/health`, `/health/…`,
  `/actuator`, `/actuator/…` — have a `location` with `return 404`: without it the SPA's page answers 200, and a check
  or a scanner takes that for a live service. The cluster reaches them on the backend's own port. A screen of the client
  gets no such address: it would answer 404.
- `X-Request-ID` carries nginx's own `$request_id`, which its access log
  records too; the backend logs it as `request_id`, so one id follows a
  request through both logs.
- SPA routing (`try_files … /index.html`), HTML never cached, hashed assets
  cached for a year, dotfiles denied except `.well-known`, the security
  headers, gzip — all in the template.
- Health: `/_healthz` on port 8081; the frontend's own check, not the
  backend's.
- Read-only root: nginx writes its pid, temp files and rendered config under `/tmp` only. A file uploaded through
  it is buffered there first, so the `/tmp` volume is at least `MAX_BODY_SIZE`; DEPLOY.md says so.
- Access log: one JSON line per request on stdout (`json_combined`) with `logger` and `msg`, the path without its
  query string and no credential header. A 2xx on `/_healthz` and `/health/ready` is left out (`if=$log_request`); a
  check that failed is logged, or nobody would see why a pod was restarted. The site's own files (`access_log off`) are
  left out too. `json_detailed` and `json_debug` stay defined for switching. The error log
  is nginx's own plain text on stderr, which nginx cannot change; DEPLOY.md's «Логи» says so.
- Stop: `STOPSIGNAL SIGQUIT` is written in the Dockerfile. On it nginx takes no new connections and finishes the
  requests in progress, for up to `worker_shutdown_timeout 25s`; on SIGTERM it cuts them, with the same exit code 0, so
  the code alone proves nothing. `image_preflight.py stand` stops the frontend in the middle of a request and wants an
  answer.

## Frontend image — without a shell (only on the owner's decision)

Built only after the owner's B to «Образ фронта без оболочки» (Shell or no shell). A shell-less nginx has no
entrypoint script to render templates at start, so the templates that do not depend on the network are rendered at
build time, in a stage that only lends its `envsubst`. `upstream.conf` — the backend's address, the DNS server, the
proxy's network with its `geo $trusted_forwarder` (nginx.conf reads that variable and does not start without it), the
limits — is **not in the image at all**: it is always a mounted file, so nothing about a network
is built in and the image fails to start without it rather than calling a wrong address.

```dockerfile
FROM node:<pinned>-alpine AS build
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci
COPY . .
# → /app/dist
RUN npm run build

# only for envsubst; nothing of it ships
FROM nginxinc/nginx-unprivileged:<version>-alpine-slim@sha256:<digest> AS config
ARG BACKEND_PROTOCOL=http
ARG SECURE_MODE=plain
ARG LOG_LEVEL=notice
COPY nginx/templates/ /tmp/templates/
RUN rm /tmp/templates/upstream.conf.template && mkdir -p /tmp/conf.d && for t in /tmp/templates/*.template; do \
      envsubst '${BACKEND_PROTOCOL} ${SECURE_MODE} ${LOG_LEVEL}' \
        < "$t" > "/tmp/conf.d/$(basename "$t" .template)"; \
    done

# no shell; its free tier publishes `latest` only — the digest pins it
FROM cgr.dev/chainguard/nginx@sha256:<digest>
COPY nginx/nginx.conf /etc/nginx/nginx.conf
COPY --from=config /tmp/conf.d/ /etc/nginx/conf.d/
COPY --from=build /app/dist /usr/share/nginx/html
ARG APP_VERSION=dev CI_COMMIT_SHORT_SHA=unknown
ENV APP_VERSION=$APP_VERSION CI_COMMIT_SHORT_SHA=$CI_COMMIT_SHORT_SHA
USER 65532
EXPOSE 8080
# nginx finishes the requests in progress on SIGQUIT and cuts them on SIGTERM
STOPSIGNAL SIGQUIT
```

- `envsubst` gets the list of these variables, so nginx's own `$uri`,
  `$host` and the rest stay as they are.
- The base's `ENTRYPOINT`/`CMD` stay when `docker image inspect` shows
  nginx in the foreground reading `/etc/nginx/nginx.conf`; otherwise set
  `CMD` to that. Prove the built image once with a mounted `upstream.conf`:
  `docker run --rm --read-only --tmpfs /tmp -v "$PWD/docker/nginx/upstream.conf:/etc/nginx/conf.d/upstream.conf:ro" <project>-frontend:<tag> -t`
  (nginx's config test, through its entrypoint) — it fails on a missing `mime.types` or include.
- **Everything that depends on the network is the mounted `/etc/nginx/conf.d/upstream.conf`.** The test and dev stands
  mount `docker/nginx/upstream.conf` (the stand's file: Docker's DNS and `backend:<app-port>`; it never enters the
  image or the kit); in a cluster the operators mount their own — the Cluster DNS, the backend's full name, the
  proxy's network, the limits (DEPLOY.md gives the file, `deploy-doc.md`). TLS inside the container
  (`SECURE_MODE=secure`) needs a rebuild with that build argument.
- Only `/tmp` needs to be writable (the config is already in the image).
  No compose healthcheck (table above); `frontend`'s compose
  `environment:` holds no `BACKEND_*` / `SECURE_MODE`.

## The images' smoke

`scripts/image-smoke.sh [TAG]` — the project's own script, run by CI's image job and once on the candidate at the close of `work`.
The probes cannot catch a frontend that does not reach its backend — each asks its own container — so the smoke asks
through the frontend, as a user does. It starts PostgreSQL, the one-shot `migrate`, `backend` and `frontend` hardened
(`--read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges:true`) on a network of their own, sends its
requests from a container of the backend image (its runtime is the HTTP client), removes everything on exit, and
checks at least:

1. **frontend before backend** — `frontend` starts alone: `/_healthz` on 8081 answers, `/` serves the SPA, `/api/…`
   answers 502 at once, `/metrics`, `/health/live` and `/actuator/health` answer 404; then `backend` starts and
   `/health/ready` through the frontend on 8080 turns 200 without restarting nginx (the per-request lookup).
2. **another DNS server and the full name** — on Docker's default bridge network, where `resolv.conf` has no Docker
   DNS, a frontend started with `--dns <a small DNS server>` and `BACKEND_SERVICE=<name>.test:<another port>` (a full
   name, a port other than the app's) reaches an echo server only that DNS server knows: the rendered `resolver` is
   that server, `resolv.conf` does not name Docker's DNS, and the DNS server's log shows the query. The path asked is
   `/api/files/1/a.png`: a picture comes from the backend, not from the site's folder. With
   `X-Forwarded-Proto: https` from an address outside `TRUSTED_PROXY_CIDR` the echo sees `http`; from inside, `https`.
3. **after the backend stops** — `/api/…` answers 502 or 504 within 10 s, the SPA is still served; both containers
   stop on `docker stop` with exit code 0 within the grace period; every line of the backend's log and of nginx's
   access log (stdout) is JSON — nginx's error log (stderr) is plain text and is not held to it.

The core of part 2, in a POSIX shell (a project's full `scripts/image-smoke.sh` adds the client-address
checks). The script removes every container it started by a `trap … EXIT`, a failed run's too, and each `docker run -d`
carries the labels `dev-pipeline.project` and `dev-pipeline.stage` (`pipeline` → `references/handover-check.md`):

```sh
# $1 — the container's name; $ROOT — the project's folder: a run killed before its trap is found by the labels
start() { name=$1; shift; docker run -d --name "$name" --label dev-pipeline.project="$ROOT" --label dev-pipeline.stage="$APP_VERSION/smoke" "$@"; }
# A DNS server that knows one name: <name> -> the echo server (A, TTL 5 s); any other — NXDOMAIN. Runs in the backend
# image's Python, so the script needs nothing but the docker CLI.
start "$ECHO" $HARDENED --entrypoint python "$BACKEND" -c '<HTTPServer on 0.0.0.0:9000 echoing the path>'
ECHO_IP=$(docker inspect "$ECHO" --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}')
start "$DNS" --user 0 --read-only --cap-drop ALL --cap-add NET_BIND_SERVICE --entrypoint python \
  "$BACKEND" -c '<UDP :53 — A record for argv[1] → argv[2]>' echo.smoke.test "$ECHO_IP"
DNS_IP=$(docker inspect "$DNS" --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}')

start "$WEB2" $HARDENED --dns "$DNS_IP" -e BACKEND_SERVICE=echo.smoke.test:9000 "$FRONTEND"
docker exec "$WEB2" grep -q '^nameserver 127\.0\.0\.11' /etc/resolv.conf && fail "resolv.conf names Docker's DNS"
docker exec "$WEB2" grep -q "^resolver $DNS_IP " /tmp/upstream.conf || fail "the rendered resolver is not $DNS_IP"
# a request through the frontend reaches the echo server: 200 and the path it sent
docker run --rm $HARDENED --entrypoint python "$BACKEND" -c '<GET http://<WEB2 address>:8080/api/files/1/a.png → 200, that path>'
# WEB2 trusts nobody (TRUSTED_PROXY_CIDR=127.0.0.1/32); the same request to a frontend with this network there → https
docker run --rm $HARDENED --entrypoint python "$BACKEND" -c '<the same with X-Forwarded-Proto: https → the echo saw http>'
docker logs "$DNS" 2>&1 | grep -q '^echo.smoke.test 1 True' || fail "the DNS server was never asked"
```

A shell-less frontend (the owner's B) runs parts 1–3 with an `upstream.conf` mounted for each case instead of `-e` and
`--dns`. No Docker here — the script is written and CI runs it; the report says the smoke did not run locally.

## Version, date, tag

- `APP_VERSION` — the `version` of the project manifest (`package.json`,
  `pyproject.toml`; Go — `image-go.md` → The version); both images carry the same one. It is the plan
  folder's version (`documentation/plans/<version>/`) that the last plan
  unit set in the manifest, so the tag starts with that folder's name.
- Build date in UTC, `YYYYMMDD-HHMM`, taken once per build so both images
  share it.
- Tag: `<APP_VERSION>-<YYYYMMDD-HHMM>`, e.g. `1.4.0-20261004-0936`.
  Never `latest`.
- **A kit that is out is never replaced.** A version marked as handed over (`release/<version>/ПЕРЕДАН`, written on
  the user's word) or tagged `v<version>` is not built again, not for the base packages' security updates either: the
  build script refuses (Hand-over, item 1). A change of the program, its settings or nginx takes a new number, at least
  PATCH up; a document alone is added to the same version with its date, without a build (`pipeline` →
  `references/service-version.md` → A rebuilt kit). A version was once rebuilt with a new nginx under the same number,
  the tag's date the only difference; the operators took the new kit for the old one and debugged the earlier image.

## Architecture

`linux/amd64` unless the user says the cluster is ARM — then
`linux/arm64`. One platform per build: both at once needs a registry that
stores a manifest list, which is the operators' side, so it is not offered.
The value is the card's «Архитектура» row and the `PLATFORM=` line at the
top of `scripts/build-images.sh`; the sync test holds the two together.
The flag is explicit because a build on Apple silicon otherwise produces
`arm64` images that do not start on `amd64` servers, and the reverse.

## The candidate: one build, checked and handed over

A version's images are built once for the server's architecture, **before** the acceptance and the audit; the checks look at
them and the kit packs them. Built again after the checks, the images are other ones: a base package or a file may have
changed in between, and the customer gets what nobody has opened. During the code the stand stays on the quick `make up-test`,
the machine's own architecture and the tag `test`.

`scripts/build-images.sh` has two modes, the first one builds and the second packs:

| Call | Who | What it does |
|---|---|---|
| `build-images.sh candidate` (`make build-candidate`) | `work` at its close and after a fix plan; a check that finds no fresh candidate | builds the images, writes the record, scans them |
| `build-images.sh kit` (`make build-images`; no word means `kit`) | `MODE kit` | packs the recorded images; builds first only when there are none that fit, and says so |

`scripts/candidate.py` (copied from this skill's `scripts/` as it is, with `image_source.py`) keeps the record beside the
repository's git data, outside the project's files: the tag, the version, the platform, the commit, the stamp of the source files and the number
(`.Id`) of each image. Its commands, one plain line each; exit 0 yes, 1 no with what to do, 2 could not look:

| Command | Answers |
|---|---|
| `fresh` | are the recorded images built from the files that are here, and still in Docker |
| `tag [--version V --platform P]`, `commit`, `folder` | the image tag; the commit for DEPLOY.md; the folder of the record and its `scan/` |
| `line` | the line «Сборка: …» of the two reports |
| `running [<compose project>…]` | do the test stand and the named copies run exactly these images |
| `clean`, `record`, `pack <tar>` | called by the build script: nothing uncommitted goes in; the record; the archive holds these very images |
| `checked` | do the reports of the acceptance and the audit speak of this build |

- **Fresh is decided by the files, not by the commit.** The stamp covers what changes the program — the code, Dockerfiles, nginx's
  config, migrations, the contract, lock files, the build arguments of the script. Reports, documents, e2e tests and the kit's own scripts are written after the build
  and leave it alone; a rebase changes commits and not files. A file of theirs that a Dockerfile names in `COPY` is the program's.
- **The same files built for two versions or platforms** are two candidates, and no command guesses: it lists them and exits 1 until
  `CANDIDATE=<tag>` stands before it (`make up-candidate CANDIDATE=<tag>`). The build script sets it itself.
- **The images are compared by `.Id`.** It is the same number in Docker, in the stand's containers and in the archive
  (`blobs/sha256/<number>`). `Config` in the archive's `manifest.json` is another one.
- **The scan of the candidate comes before the checks**, so a base is replaced before anybody has tested on it. A secret is fixed at
  once. A CRITICAL: first the tries of What stops the hand-over that change nothing in the application, then a new candidate; none
  helps → go on, name it in the run report, and the question is asked at the kit. The database moves on: the kit is scanned again.
- **At the kit the images turn out to be others** — the checked ones are gone from this machine, there was no candidate at the checks, or a fix for a CRITICAL
  replaced a base. The script builds a new candidate and one of its closing lines says «ПРОВЕРКИ ШЛИ НЕ НА ЭТОЙ СБОРКЕ». Files of the program changed as well →
  `after_work.py` names the open check, and that one is finished. Files the same → «Проверки шли на другой сборке…» (`pipeline` →
  `references/transition-texts.md` → Checks). A: `make up-candidate`, the doctor, the smoke, every case marked «Сквозной: да» (none marked → the
  whole set), then «Сборка:» rewritten in both reports with «· проверены сквозные кейсы». B: the words the text gives go into row 8 of
  `progress-deploy.md`, and the summary's «Релиз» row takes them from there.
- Old candidates stay in Docker until the iteration's close: once the kit is packed, `leftovers.py --close` removes the version's earlier
  ones by their records (`pipeline` → `references/closing-cleanup.md`); nothing is pruned.

## Hand-over: one tar and the release folder

Images are handed over as one file, never pushed to a registry. The steps of `scripts/build-images.sh`: 0–2 in both modes, the
rest in `kit` alone.

0. runs the project's env:check first, before any `docker` call — the kit file
   and DEPLOY.md's variables tables are rendered from the schema, and a stale
   render stops the build before Docker and before anything is copied
   (`env-and-config-contract.md` → The generator):

   ```bash
   npm --prefix backend run --silent env:check                    # TypeScript
   (cd backend && uv run python scripts/env_doc.py --check)        # Python
   (cd backend && go run ./cmd/envdoc -check)                      # Go
   ```
1. reads the version from the manifest and, before it writes or builds anything, refuses a version whose kit is out —
   marked as handed over, or tagged `v<version>` here or on `origin`: a kit that was given out is never replaced
   (Version, date, tag). `PLATFORM` is set from the card; before it exists, from Step 2's answer (`linux/amd64` by default):

   ```bash
   given=
   [ -e "release/$APP_VERSION/ПЕРЕДАН" ] && given="отметка о передаче release/$APP_VERSION/ПЕРЕДАН"
   [ -z "$given" ] && git rev-parse -q --verify "refs/tags/v$APP_VERSION" >/dev/null 2>&1 && given="метка v$APP_VERSION"
   if [ -z "$given" ] && git remote get-url origin >/dev/null 2>&1; then   # a tag made on another machine
     asked=0
     GIT_TERMINAL_PROMPT=0 GIT_HTTP_LOW_SPEED_LIMIT=1 GIT_HTTP_LOW_SPEED_TIME=10 GIT_SSH_COMMAND="${GIT_SSH_COMMAND:-$(git config core.sshCommand || echo ssh)} -o BatchMode=yes -o ConnectTimeout=5" \
       git ls-remote --exit-code origin "refs/tags/v$APP_VERSION" >/dev/null 2>&1 || asked=$?
     case $asked in
       0) given="метка v$APP_VERSION в origin" ;;
       2) ;;   # no such tag there
       *) echo "warn: origin не ответил — есть ли там метка v$APP_VERSION, не проверено" >&2 ;;
     esac
   fi
   if [ -n "$given" ]; then
     echo "комплект $APP_VERSION не собирается: есть $given. Версию с меткой или отметкой о передаче не пересобирают: изменение программы, настроек или nginx выпускают новым номером, а документ добавляют в ту же версию без сборки" >&2
     exit 1
   fi
   ```
2. takes the candidate, or builds it. This is the only place with `buildx build`; the date and the commit are taken once for both images:

   ```bash
   mode="${1:-kit}"
   if ! python3 scripts/candidate.py fresh --version "$APP_VERSION" --platform "$PLATFORM"; then
     python3 scripts/candidate.py clean || exit 1
     TAG="$APP_VERSION-$(date -u +%Y%m%d-%H%M)" COMMIT="$(git rev-parse --short HEAD)" SOURCE="$(python3 scripts/image_source.py stamp)"
     build() {   # <backend|frontend> <Dockerfile> <context>
       docker buildx build --platform "$PLATFORM" --load --label "stand.source=$SOURCE" --label dev-pipeline.image=<number> \
         --build-arg APP_VERSION="$APP_VERSION" --build-arg CI_COMMIT_SHORT_SHA="$COMMIT" -t "<project>-$1:$TAG" -f "$2" "$3"
     }
     build backend backend/Dockerfile . && build frontend frontend/Dockerfile . || exit 1
     python3 scripts/candidate.py record "$TAG" --version "$APP_VERSION" --platform "$PLATFORM" --commit "$COMMIT" \
       "<project>-backend:$TAG" "<project>-frontend:$TAG" || exit 1
   fi
   TAG="$(python3 scripts/candidate.py tag --version "$APP_VERSION" --platform "$PLATFORM")" || exit 1
   export CANDIDATE="$TAG"   # the same files may be built for another version or platform too: from here on it is this one
   COMMIT="$(python3 scripts/candidate.py commit)" || exit 1
   if [ "$mode" = candidate ]; then
     out="$(python3 scripts/candidate.py folder)/scan" scan=0
     python3 scripts/trivy_images.py "$out" --severity UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL \
       --images "<project>-backend:$TAG" "<project>-frontend:$TAG" || scan=$?
     python3 scripts/scan_summary.py "$out" "$APP_VERSION" || true
     exit "$scan"
   fi
   ```
   The build contexts and Dockerfile paths are the project's own. `<number>` is the project's own, as in
   the compose files (`compose-shape.md` → «Invariants for this file»). `stand.source` is what the doctor compares, so a
   stand on the candidate answers READY;
3. saves the same images into one archive named after the project and the service
   version, in that version's release folder, and proves it holds them:
   `docker save <project>-frontend:$TAG <project>-backend:$TAG -o release/<APP_VERSION>/<project>-<APP_VERSION>.tar`
   (e.g. `release/1.4.0/room-booking-1.4.0.tar`), then `python3 scripts/candidate.py pack <the tar>`;
4. puts every other file the operators get beside it:
   - `documentation/deploy/deploy.md` → `DEPLOY.md`, replacing `<версия>`
     with the version, `<тег>` with the image tag and `<коммит>` with `$COMMIT` — the receiver rebuilds by the
     commands in it, and `deploy_check.py` finds a placeholder left;
   - `deploy/prod.env.example` → `<project>.env.example` — env:doc's render,
     copied as it is (`deploy-doc.md` → The variables file). `deploy_check.py` compares the copy with it line by line —
     with the tag `v<version>`'s file once the version is tagged — and lets only the administrators' line and the note
     under it differ: a value typed into the kit's copy would reach the operators with no trace in the project;
   - `documentation/api/openapi.yaml` → `openapi.yaml`, one file: a split
     contract (a `$ref` that points at another file) is bundled, a single
     file is copied —

     ```bash
     api=documentation/api/openapi.yaml
     if grep -Eq '\$ref:[[:space:]]*["'\'']?[^#"'\''[:space:]]' "$api"; then
       npx --yes @redocly/cli@2.91.0 bundle "$api" -o "release/$APP_VERSION/openapi.yaml"
     else
       cp "$api" "release/$APP_VERSION/openapi.yaml"
     fi
     ```
   - `documentation/operations/operations.md`, when it exists →
     `OPERATIONS.md` (`operations-doc`);
   - the pictures `DEPLOY.md` shows → `diagrams/`, under the names it embeds them by; without them the operator opens
     a document with a hole in it, and `deploy_check.py` says so —

     ```bash
     if ls documentation/deploy/diagrams/*.svg >/dev/null 2>&1; then
       mkdir -p "release/$APP_VERSION/diagrams"
       cp documentation/deploy/diagrams/*.svg "release/$APP_VERSION/diagrams/"
     fi
     ```
   - each Dockerfile and its `.dockerignore` → `build/<backend|frontend>.Dockerfile`,
     `build/<backend|frontend>.dockerignore`, and the client's `nginx/` → `build/frontend/nginx/`: what the images
     were built from, and DEPLOY.md's «Сборка образа» says how. The copies keep these names: Docker reads an ignore
     file beside a Dockerfile only as `<Dockerfile>.dockerignore`, so that section has the receiver make such a copy
     before building (`deploy-doc.md` → What it holds);
   - the first administrators into the kit's variables file — `scripts/fill-kit-env.sh`, copied from this skill's
     `assets/` with its `VAR=` line set to the schema's name for them (`ADMIN_EMAILS`); only when the schema has such
     a variable. `deploy_check.py` knows it by the description over its line in `deploy/prod.env.example`, not by its
     name: «первых администраторов» or a list of them «через запятую», with an email or address, and no `[secret]` («Email
     первых администраторов через запятую»); with several such, the one that says «первых». One address for alerts or a
     variable of logins is not it. It holds `VAR=`, the call and the variable's name in DEPLOY.md's
     «Первый запуск» to that:

     ```bash
     cp deploy/prod.env.example "release/$APP_VERSION/<project>.env.example"
     sh scripts/fill-kit-env.sh "release/$APP_VERSION/<project>.env.example" .
     ```

     The value comes from the environment variable, else from its line in `.env.dev.local` (`export` or not); quotes and
     the spaces around commas go. No value — the placeholder stays and a `warn:` line is printed. An item that is empty
     or no address, `|`, `&` or `\`, or the variable set twice in `.env.dev.local` or in the kit's file stops the build
     with the file untouched: a wrong or half-read list locks the first administrator out after installation. Under the
     filled line the script writes a comment saying where the list is from — the dev stand's («проверьте») or given to
     the build — so the operators see it in the file itself. `deploy/prod.env.example` in git never changes. The
     addresses are personal data: the script prints only `admins: N from <source>`, never an address. The closing report
     and the script's last lines say where they came from; from `.env.dev.local` it adds «это список стенда dev; для
     прода задайте `ADMIN_EMAILS=… make build-images`» — a user once did not recognise the list as the dev stand's;
5. checks the folder against `DEPLOY.md`, so an operator never gets an
   instruction for a file they do not have. A file name is a backtick span
   with no space or `/` that ends in a known extension — a logger name
   (`<project>.migrate`), a field (`res.statusCode`) or `schema.table` is
   not one; a line with «создайте» names a file the operator makes, so it is skipped:

   ```bash
   missing=0
   for f in $(grep -vE '[Сс]оздайте' "release/$APP_VERSION/DEPLOY.md" \
       | grep -oE '`[^` /]+\.(tar|md|yaml|yml|example|pem|crt|key|sql|json|txt|env|local)`' | tr -d '`' | sort -u); do
     [ -e "release/$APP_VERSION/$f" ] || { echo "DEPLOY.md называет $f, а в release/$APP_VERSION/ его нет" >&2; missing=1; }
   done
   [ "$missing" -eq 0 ] || exit 1
   ```
6. scans the images it saved at every level — `scripts/trivy_images.py` and `scripts/scan_summary.py`, both copied
   into the project from `deploy-topology/scripts/` as they are (they are not the project's own code); a kit is not
   finished before its scan, and a separate step got forgotten:

   ```bash
   if [ "${SKIP_SCAN:-0}" = 1 ]; then
     echo "СКАН ПРОПУЩЕН (SKIP_SCAN=1): в release/$APP_VERSION/scan нет отчётов — комплект не готов к передаче" >&2
   else
     scan=0
     python3 scripts/trivy_images.py "release/$APP_VERSION/<project>-$APP_VERSION.tar" "release/$APP_VERSION/scan" \
       --severity UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL || scan=$?
     python3 scripts/scan_summary.py "release/$APP_VERSION/scan" "$APP_VERSION" || true   # written when the scan stopped too
     [ "$scan" -eq 0 ] || { echo "скан не пройден — комплект не передаётся (images.md → What stops the hand-over)" >&2; exit 2; }
   fi
   ```
   The reports are `scan/trivy-backend.json` and `scan/trivy-frontend.json` — named by the container, without the
   project or the tag — and full, every level, as the registry's kit; `scan/summary.txt` (below) counts them. A failed
   scan (exit 1) and a CRITICAL or a secret (exit 2) both fail the script; HIGH and lower are listed and pass.

   `scan/images.json` is what the run checked: every image of the tar with its config digest, its report and the
   report's checksum, or why the scan of it failed. The scan first removes its own earlier files there, so neither an
   old report nor old zeros stand in for a scan that did not happen. `deploy_check.py` builds the summary again from
   these files and compares it, and the list with the tar and `build/`;
7. asks `python3 scripts/candidate.py checked || true` and prints its line, then the folder, the tar size, both image names with tags,
   the platform, and where the administrators came from
   (`fill-kit-env.sh`'s line, with the dev-stand note).

**`scan/summary.txt`** — `scan_summary.py`'s, in the registry's form; the operators read it before the JSON:

```text
Проверка образов комплекта 2.3.3 — 2026-11-23
Сканер: Trivy 0.76.2, база уязвимостей от 2026-11-23 07:04 UTC; проверки: уязвимости (пакеты ОС и Node.js) и секреты.

room-booking-backend:2.3.3-20261123-1234  (alpine 3.24.2, 18 пакетов ОС, 232 пакета Node.js)
  уязвимостей: 0 (CRITICAL 0, HIGH 0, MEDIUM 0, LOW 0); секретов: 0
room-booking-frontend:2.3.3-20261123-1234 (alpine 3.23.4, 21 пакет ОС)
  уязвимостей: 0 (CRITICAL 0, HIGH 0, MEDIUM 0, LOW 0); секретов: 0

Полные отчёты: trivy-backend.json, trivy-frontend.json.
```

- The text is built from `scan/images.json` and the reports alone — no Docker, no network, not today's date — so it
  comes out the same on any day and machine, and a hand edit shows. The date, the database's date and the package
  counts are taken at scan time (`trivy_images.py`); the OS is the report's `Metadata.OS`.
- An image that was not checked — the scan failed, or its report is absent, broken or from another run — has
  «проверка остановлена: <причина>» in place of the counts, and «КОМПЛЕКТ НЕ ПРОВЕРЕН» stands under the first
  line. Such a kit is not handed over: fix the cause and build again.
- The language follows the packages' type: `python-pkg` → Python, `node-pkg` → Node.js; Russian plural forms (пакет,
  пакета, пакетов); the image names padded to the longest.
- «без уровня N» is added after LOW only when N > 0.
- «Вышла новая версия сканера — <новая>; комплект проверен версией <версия>. Новая придёт с обновлением плагина
  dev-pipeline.» is added under the scanner's line, as one line, only when there is a newer one (The scanner's
  version); nobody has to do anything about it.

The file name carries the version so the releases sit side by side and an
older one is still there for a rollback; a new build of a version that is not out yet replaces its folder's contents
(the build date is in the image tags inside). The scan's reports land in the same folder, under `scan/` (item 6), so
the operators get them too.
`release/` is in `.gitignore` and `.dockerignore`.

The receiver runs `docker load -i <project>-<APP_VERSION>.tar`; both images
appear with their tags, and they load them into their own registry
themselves. Put that line, the tag format, the platform, the release folder
and the variable table above in the README's «Сборка образов» section.
