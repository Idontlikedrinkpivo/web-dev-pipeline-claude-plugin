#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check the container files and the release folder against deploy-topology → Before you finish — what code can
decide, so the stage closes on facts.

    python3 deploy_check.py [<project dir>] [--version <v>] [--stands]

--stands: the stage's first run, right after the skeleton — no release folder, build script or deploy document exists
yet, so `release` and `deploy-doc` are left out and everything else is checked.

  compose     two stands: docker-compose.test.yml and docker-compose.dev.yml exist, docker-compose.prod.yml does not.
              In test, every service built from the project (`build:`) runs read_only, with /tmp as tmpfs, cap_drop
              ALL and no-new-privileges, and `backend` has a healthcheck on /health/ready. Every published port in
              both files binds loopback; only dev may bind `${DEV_BIND:-127.0.0.1}`. A Redis (or Valkey) service has a
              password in its `command` and never takes the dev site's bind address.
  images      every Dockerfile the compose files build: the stage they build ends with a numeric USER other than 0
              and sets APP_VERSION and CI_COMMIT_SHORT_SHA; a .dockerignore in the build context hides .env*,
              compose files, Dockerfiles, .git, tests and keys, and leaves no exception for .env.example.
  nginx       a client's nginx/: no <<…>> left, no `upstream` block, /etc/nginx/conf.d in no tmpfs of an image with a
              shell (rendered into /tmp).
  network     nothing about a network built into an image: no literal 127.0.0.11 (Docker's DNS) in a client's nginx/,
              a Dockerfile or the kit's build/; every proxy_pass goes to $backend_upstream, never a written address;
              the resolver is ${NGINX_LOCAL_RESOLVERS}; no Dockerfile renders BACKEND_SERVICE at build time.
  code        no switched-off TLS check in the project's source; no public CDN in a client's index.html.
  source      every `build:` of the test stand carries the stamp of what it is built from (IMAGE_SOURCE), up-test fills it
              and scripts/image_source.py is there: without it the doctor never says READY. When two services build one
              image, up-test builds it once before `up`: at the same time the second export fails on a clean machine.
  env         the project's own env:check passes — deploy/prod.env.example, deploy.md's variables tables and
              .env.example equal the render of the config schema (npm run env:check, scripts/env_doc.py
              --check, or go run ./cmd/envdoc -check); no scripts/env_files.py, no up-prod / env / env-* make target; scripts/build-images.sh
              runs env:check before its first docker call.
  release     release/<version>/ (the given version, else the newest) holds a .tar, DEPLOY.md, an .env.example,
              one openapi.yaml, build/ and scan/; every file name DEPLOY.md cites in backticks is in that folder;
              scripts/build-images.sh ends with the scan (scripts/trivy_images.py beside it) — a kit is never built
              without one — at every level, and writes the summary (scripts/scan_summary.py); scan/ holds
              trivy-<container>.json (no project, no tag) and summary.txt in the registry's form; the project's
              trivy_images.py pins the same scanner, VERSION and DIGEST, as the plugin's;
              build/ holds the client's nginx/; a project with a first-administrators variable fills it by
              scripts/fill-kit-env.sh.
  deploy-doc  DEPLOY.md (the kit's copy, else documentation/deploy/deploy.md): no word compose and no repository
              path; the sections «Состав комплекта и проверки образов», «Что изменилось для развёртывания», «С <прошлая>
              на <эта>»; with a frontend — BACKEND_SERVICE's full name (svc.cluster.local) and /health/ready through 8080.
  env-file    deploy/prod.env.example and .env.example look as the registry's: `# ===== <block> =====`, one comment
              line over each variable, pairs apart by an empty line, a description starting with a capital letter;
              the frontend's BACKEND_SERVICE, BACKEND_PROTOCOL, SECURE_MODE marked [required].

Exit 0 — clean; 1 — a line per problem. Run at deploy-topology's close (Before you finish). A parser of the compose
shape this skill writes, not of all YAML: an unusual layout it cannot read is reported, never passed silently.
Standard library only.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

STATEFUL = re.compile(r"\b(postgres|postgis|mysql|mariadb|mongo|redis|valkey|minio|rabbitmq|kafka|elasticsearch|"
                      r"opensearch|clickhouse|cassandra)\b", re.I)

REDIS = re.compile(r"(?:^|/)(?:redis|valkey)(?:[:@]|$)", re.I)


DOCKERIGNORE = {".env": r"^\.env\s*$", ".env.*": r"^\.env\.\*", "docker-compose*": r"^docker-compose\*",
                "Dockerfile*": r"^(\*\*/)?Dockerfile\*", ".git": r"^\.git/?\s*$", "tests/": r"^(\*\*/)?tests?/?\s*$",
                "*.pem": r"^(\*\*/)?\*\.pem\s*$", "*.key": r"^(\*\*/)?\*\.key\s*$"}
TLS_OFF = re.compile(r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED|ssl\s*=\s*False|"
                     r"InsecureRequestWarning|CERT_NONE|InsecureSkipVerify\s*:\s*true")
CDN = re.compile(r"https?://(fonts\.googleapis\.com|fonts\.gstatic\.com|cdnjs\.cloudflare\.com|cdn\.jsdelivr\.net|"
                 r"unpkg\.com|ajax\.googleapis\.com|code\.jquery\.com|cdn\.tailwindcss\.com)")
SKIP_DIRS = {"node_modules", ".venv", "venv", "dist", "build", ".next", ".git", "release", "documentation", "tests",
             "test", "__pycache__", ".claude", "coverage"}


def services(text: str) -> dict[str, str]:
    """service name -> its block, from the top-level `services:` map (two-space indent, as this skill writes)."""
    m = re.search(r"^services:\s*\n(.*?)(?=^\S|\Z)", text, re.M | re.S)
    if not m:
        return {}
    out, name, buf = {}, None, []
    for line in m.group(1).splitlines():
        head = re.match(r"^  ([A-Za-z0-9_.-]+):\s*$", line)
        if head:
            if name:
                out[name] = "\n".join(buf)
            name, buf = head.group(1), []
        elif name:
            buf.append(line)
    if name:
        out[name] = "\n".join(buf)
    return out


def key_block(block: str, key: str) -> str:
    """The value of `key:` in a service block — inline, or the lines indented under it."""
    m = re.search(rf"^    {key}:(.*)$", block, re.M)
    if not m:
        return ""
    lines = [m.group(1)]
    for line in block[m.end():].splitlines()[1:]:
        if line.startswith("      ") or not line.strip() or line.strip().startswith("#"):
            lines.append(line)
        else:
            break
    return "\n".join(lines)


def published_ports(block: str) -> list[str]:
    """Each entry of a service's `ports:` — the short form as written, the long form as `host_ip:published:target`."""
    text = key_block(block, "ports")
    out, long_form = [], {}
    for line in text.splitlines():
        item = line.strip()
        short = re.match(r"^-\s*[\"']?([^\"'#]+?)[\"']?\s*(#.*)?$", item)
        field = re.match(r"^-?\s*(target|published|host_ip|protocol|mode):\s*[\"']?([^\"'#\s]*)", item)
        if field:
            if item.startswith("-") and long_form:
                out.append(f"{long_form.get('host_ip', '')}:{long_form.get('published', '')}:{long_form.get('target', '')}")
                long_form = {}
            long_form[field.group(1)] = field.group(2)
        elif short:
            out.append(short.group(1).strip())
    if long_form:
        out.append(f"{long_form.get('host_ip', '')}:{long_form.get('published', '')}:{long_form.get('target', '')}")
    return out


def loopback(port: str, stand: str) -> bool:
    if port.startswith(("127.0.0.1:", "[::1]:", "::1:")):
        return True
    return stand == "dev" and port.startswith("${DEV_BIND:-127.0.0.1}:")


def redis_problems(block: str) -> list[str]:
    """What is wrong with a Redis service's own shape (compose-shape.md → Redis); [] for any other service."""
    image = re.sub(r"\s+#.*", "", key_block(block, "image")).strip().strip("\"'")
    if not REDIS.search(image):
        return []
    out = []
    command = re.sub(r"(?m)(?:^|\s)#.*$", "", key_block(block, "command"))
    words = [w.strip("\"'") for w in re.findall(r'"[^"]*"|\'[^\']*\'|[^\s,\[\]]+', command) if w != "-"]
    after = words[words.index("--requirepass") + 1:][:1] if "--requirepass" in words else []
    if not after or not after[0] or after[0].startswith("--"):
        out.append("Redis без пароля: в command нет --requirepass <пароль> (compose-shape.md → Redis)")
    elif re.fullmatch(r"\$\w+|\$\{\w+(:?-)?\}", after[0]):
        out.append(f"Redis без пароля, если переменная {after[0]} пуста: дайте значение по умолчанию (compose-shape.md → Redis)")
    if any(p.startswith("${DEV_BIND") for p in published_ports(block)):
        out.append("порт Redis открывается в сеть через DEV_BIND — он только на 127.0.0.1 (compose-shape.md → Redis)")
    return out


def check_compose(root: Path, out: list) -> list[tuple[str, str, str]]:
    builds = []
    prod = root / "docker-compose.prod.yml"
    if prod.exists():
        out.append("docker-compose.prod.yml: прод в репозитории не запускается — стендов два (test, dev), прод "
                   "передаётся комплектом; удалите файл (env-and-config-contract.md → Where each value lives)")
    for env in ("dev", "test"):
        f = root / f"docker-compose.{env}.yml"
        if not f.exists():
            out.append(f"{f.name}: нет файла — у проекта два стенда: test и dev")
            continue
        svc = services(f.read_text(encoding="utf-8", errors="replace"))
        if not svc:
            out.append(f"{f.name}: не нашёл блок services — проверьте вручную")
            continue
        for name, block in svc.items():
            build = key_block(block, "build")
            if build:
                ctx = re.search(r"context:\s*([^\s#]+)", build)
                dockerfile = re.search(r"dockerfile:\s*([^\s#]+)", build)
                target = re.search(r"target:\s*([^\s#]+)", build)
                inline = build.split("\n")[0].strip()
                context = ctx.group(1) if ctx else (inline or ".")
                builds.append((context, dockerfile.group(1) if dockerfile else "Dockerfile",
                               target.group(1) if target else ""))
            if env == "test" and build and "IMAGE_SOURCE" not in build:
                out.append(f"{f.name}: сервис {name} — у build нет отметки stand.source: ${{IMAGE_SOURCE:-}}, doctor не узнает, из "
                           "какого кода образ (compose-shape.md)")
            for port in published_ports(block):
                if not loopback(port, env):
                    out.append(f"{f.name}: сервис {name} — порт {port} открыт не на 127.0.0.1"
                               + (" (в сеть сайт dev открывает только ${DEV_BIND:-127.0.0.1})" if env == "dev" else ""))
            out += [f"{f.name}: сервис {name} — {p}" for p in redis_problems(block)]
            if env == "test" and build:
                if not re.search(r"^\s*true\s*$", key_block(block, "read_only"), re.M) and "true" not in key_block(block, "read_only"):
                    out.append(f"{f.name}: сервис {name} — нет read_only: true")
                if "/tmp" not in key_block(block, "tmpfs"):
                    out.append(f"{f.name}: сервис {name} — /tmp не смонтирован как tmpfs")
                if "/etc/nginx/conf.d" in key_block(block, "tmpfs"):
                    out.append(f"{f.name}: сервис {name} — запись в /etc/nginx/conf.d не нужна, настройки пишутся в /tmp")
                if "ALL" not in key_block(block, "cap_drop"):
                    out.append(f"{f.name}: сервис {name} — нет cap_drop: [ALL]")
                if "no-new-privileges" not in key_block(block, "security_opt"):
                    out.append(f"{f.name}: сервис {name} — нет security_opt no-new-privileges")
            # a Go image has no runtime to ask with: its binary has a subcommand that asks /health/ready itself
            if env == "test" and name == "backend" and not re.search(r'/health/ready|,\s*"healthcheck"', key_block(block, "healthcheck")):
                out.append(f"{f.name}: у backend нет healthcheck на /health/ready")
            if re.search(r"(?:path:\s*|env_file:\s*-?\s*)\.env\.example", key_block(block, "env_file")):
                out.append(f"{f.name}: сервис {name} читает .env.example — это перечень для людей, не источник значений")
    return builds


def check_images(root: Path, builds: list, out: list) -> None:
    seen, seen_ctx = set(), set()
    for context, dockerfile, target in builds:
        ctx = (root / context).resolve()
        df = (ctx / dockerfile).resolve()
        if (df, target) in seen:
            continue
        seen.add((df, target))
        rel = df.relative_to(root.resolve()) if df.is_relative_to(root.resolve()) else df
        if not df.exists():
            out.append(f"{rel}: Dockerfile, который собирает compose, не найден")
            continue
        if ctx not in seen_ctx:
            seen_ctx.add(ctx)
            check_dockerignore(root, ctx, out)
        stages = re.split(r"(?im)^FROM\s+", df.read_text(encoding="utf-8", errors="replace"))[1:]
        chosen = None
        for st in stages:
            name = re.match(r"(?:--\S+\s+)*\S+(?:\s+AS\s+(\S+))?", st, re.I)
            if target and name and name.group(1) and name.group(1).lower() == target.lower():
                chosen = st
        chosen = chosen or (stages[-1] if stages else "")
        users = re.findall(r"(?im)^USER\s+(\S+)", chosen)
        user = users[-1].split(":")[0] if users else ""
        label = f"{rel}{' → ' + target if target else ''}"
        if not user:
            out.append(f"{label}: в стадии нет USER — контейнер запустится от root")
        elif not user.isdigit():
            out.append(f"{label}: USER {user} — нужен числовой uid, чтобы рантайм проверил «не root»")
        elif user == "0":
            out.append(f"{label}: USER 0 — это root")
        if not re.search(r"(?im)^ENV\b.*\bAPP_VERSION=", chosen) or not re.search(r"(?im)^ENV\b.*\bCI_COMMIT_SHORT_SHA=", chosen):
            out.append(f"{label}: в образе не задана версия — ENV APP_VERSION и CI_COMMIT_SHORT_SHA из аргументов сборки")


def check_dockerignore(root: Path, ctx: Path, out: list) -> None:
    label = ctx.relative_to(root.resolve()) if ctx != root.resolve() else "."
    f = ctx / ".dockerignore"
    if not f.exists():
        out.append(f"{label}: нет .dockerignore в контексте сборки")
        return
    text = f.read_text(encoding="utf-8", errors="replace")
    for name, pattern in DOCKERIGNORE.items():
        if not re.search(pattern, text, re.M):
            out.append(f"{label}/.dockerignore: не закрывает {name} (references/images.md → .dockerignore)")
    if re.search(r"^!.*\.env", text, re.M):
        out.append(f"{label}/.dockerignore: исключение для .env* — в образ не попадает ни один такой файл")


def check_nginx(root: Path, out: list) -> None:
    for conf in [*root.glob("nginx/nginx.conf"), *root.glob("*/nginx/nginx.conf")]:
        folder = conf.parent
        rel = folder.relative_to(root)
        for f in [conf, *sorted(folder.glob("templates/*"))]:
            text = f.read_text(encoding="utf-8", errors="replace")
            if "<<" in text and re.search(r"<<[A-Z_]+>>", text):
                out.append(f"{f.relative_to(root)}: остался шаблонный параметр <<…>>")
            if re.search(r"(?m)^\s*upstream\s+\w+\s*\{", text):
                out.append(f"{f.relative_to(root)}: блок upstream ищет адрес один раз при старте — фронт упадёт без "
                           "бэкенда (assets/nginx → upstream.conf.template)")
        if not list(folder.glob("templates/*")):
            out.append(f"{rel}: нет templates/")


DOCKER_DNS = "127.0.0.11"


def nginx_folders(root: Path) -> list[Path]:
    return [conf.parent for conf in [*root.glob("nginx/nginx.conf"), *root.glob("*/nginx/nginx.conf")]]


def network_problems(label: str, text: str, nginx: bool) -> list[str]:
    """What builds a network into an image: Docker's DNS, a written backend address, a build-time BACKEND_SERVICE."""
    found = []
    code = "\n".join(line.split("#", 1)[0] for line in text.splitlines())
    if DOCKER_DNS in text:
        found.append(f"{label}: литерал {DOCKER_DNS} (DNS Docker) — в кластере его нет, /api/ ответит 502; DNS берётся "
                     "из /etc/resolv.conf пода (images.md → Frontend image)")
    if nginx:
        for addr in re.findall(r"(?m)^\s*proxy_pass\s+([^;\s]+)", code):
            if not addr.startswith("$"):
                found.append(f"{label}: proxy_pass {addr} — адрес бэкенда зашит; только $backend_upstream из "
                             "BACKEND_SERVICE (assets/nginx → upstream.conf.template)")
        for value in re.findall(r"(?m)^\s*resolver\s+([^;]+);", code):
            if "${NGINX_LOCAL_RESOLVERS}" not in value:
                found.append(f"{label}: resolver {value.split()[0]} — DNS-сервер зашит; только ${{NGINX_LOCAL_RESOLVERS}}")
    elif re.search(r"envsubst[^\n]*\$\{?BACKEND_SERVICE", code):
        found.append(f"{label}: BACKEND_SERVICE подставляется при сборке — адрес бэкенда зашит в образ "
                     "(images.md → Frontend image — without a shell)")
    return found


def check_network(root: Path, builds: list, out: list) -> None:
    for folder in nginx_folders(root):
        for f in sorted(p for p in folder.rglob("*") if p.is_file()):
            out += network_problems(str(f.relative_to(root)), f.read_text(encoding="utf-8", errors="replace"), True)
    dockerfiles = {(root / c / d).resolve() for c, d, _t in builds}
    dockerfiles |= {p.resolve() for p in [*root.glob("*Dockerfile*"), *root.glob("*/*Dockerfile*")]
                    if p.is_file() and not p.name.endswith(".dockerignore")}
    for df in sorted(dockerfiles):
        if df.exists() and df.is_relative_to(root):
            out += network_problems(str(df.relative_to(root)), df.read_text(encoding="utf-8", errors="replace"), False)


REPO_PATH = re.compile(r"(?<![\w/.-])(?:documentation|scripts|deploy|docker|backend|frontend|src|tests?|e2e)/[\w.<>/-]+")
KIT_SECTIONS = ("### Состав комплекта и проверки образов", "## Что изменилось для развёртывания",
                "## Обновление на новую версию")


def deploy_doc_problems(label: str, text: str, frontend: bool) -> list[str]:
    found = []
    for i, line in enumerate(text.splitlines(), 1):
        line = re.sub(r"<!--.*?-->", "", line)  # env:doc's markers name the schema's path; the reader never sees them
        if re.search(r"compose", line, re.I):
            found.append(f"{label}:{i}: упоминает Compose — получатель видит только комплект (deploy-doc.md → Files it names)")
        for path in REPO_PATH.findall(re.sub(r"build/\S*", "", line)):
            found.append(f"{label}:{i}: путь репозитория {path} — в комплекте его нет")
    for heading in KIT_SECTIONS:
        if not re.search(rf"(?m)^{re.escape(heading)}\s*$", text):
            found.append(f"{label}: нет раздела «{heading.lstrip('# ')}» (deploy-doc.md → What it holds)")
    if "## Обновление на новую версию" in text and not re.search(r"(?m)^### С \S+ на \S+", text):
        found.append(f"{label}: в «Обновлении на новую версию» нет подраздела «### С <прошлая> на <эта>»")
    if frontend:
        if "svc.cluster.local" not in text:
            found.append(f"{label}: не сказано, что в Kubernetes BACKEND_SERVICE — полное имя "
                         "<сервис>.<namespace>.svc.cluster.local:<порт> (deploy-doc.md → Сеть и проверки)")
        if not re.search(r"/health/ready[^\n]*8080|8080[^\n]*/health/ready", text):
            found.append(f"{label}: нет проверки всего пути — GET /health/ready через frontend на 8080 отвечает 200")
    return found


ENV_FILES = ("deploy/prod.env.example", ".env.example")
FRONTEND_REQUIRED = ("BACKEND_SERVICE", "BACKEND_PROTOCOL", "SECURE_MODE")


def env_file_problems(label: str, text: str) -> list[str]:
    """The registry's layout: blocks, one comment line over a variable, pairs apart, a capital letter."""
    found = []
    lines = text.splitlines()
    if lines and not lines[0].startswith("# ===== "):
        found.append(f"{label}: файл начинается не с блока «# ===== <имя> =====»")
    for i, line in enumerate(lines):
        if not re.match(r"[A-Z][A-Z0-9_]*=", line):
            continue
        name = line.split("=", 1)[0]
        above = lines[i - 1] if i else ""
        if not above.startswith("# ") or above.startswith("# ====="):
            found.append(f"{label}: над {name} нет строки описания")
            continue
        if i >= 2 and lines[i - 2].strip():
            found.append(f"{label}: перед описанием {name} нет пустой строки — пары разделены пустой строкой")
        desc = re.sub(r"^# (\[required\] )?(\[secret\] )?", "", above)
        if desc[:1].islower() and re.match(r"[а-яё]", desc[:1]):
            found.append(f"{label}: описание {name} начинается со строчной — «{desc[:40]}…» (env-and-config-contract.md "
                         "→ The layout of both files)")
        if name in FRONTEND_REQUIRED and label.startswith("deploy/") and "[required]" not in above:
            found.append(f"{label}: {name} без [required] — у frontend её задают явно, хотя у образа есть умолчание")
    return found


def check_env_files(root: Path, out: list) -> None:
    for rel in ENV_FILES:
        f = root / rel
        if f.exists():
            out += env_file_problems(rel, f.read_text(encoding="utf-8", errors="replace"))


def check_code(root: Path, out: list) -> None:
    def walk(folder: Path):
        for item in folder.iterdir():
            if item.is_dir():
                if item.name not in SKIP_DIRS:
                    yield from walk(item)
            else:
                yield item
    for f in walk(root):
        if f.suffix in (".py", ".ts", ".tsx", ".js", ".mjs", ".cjs", ".go"):
            match = TLS_OFF.search(f.read_text(encoding="utf-8", errors="replace"))
            if match:
                out.append(f"{f.relative_to(root)}: {match.group(0)} — проверка TLS отключена; корпоративный CA "
                           "подключается файлом (env-and-config-contract.md)")
        elif f.name == "index.html":
            match = CDN.search(f.read_text(encoding="utf-8", errors="replace"))
            if match:
                out.append(f"{f.relative_to(root)}: {match.group(1)} — в закрытом контуре CDN недоступен, файл должен "
                           "лежать в образе")


def scanner_pin(script: Path) -> tuple:
    """(VERSION, DIGEST) a trivy_images.py pins, None for a missing one; any other difference of a copy is not ours."""
    text = script.read_text(encoding="utf-8", errors="replace")
    found = (re.search(rf'(?m)^{key} = "([^"]+)"', text) for key in ("VERSION", "DIGEST"))
    return tuple(m.group(1) if m else None for m in found)


def check_release(root: Path, version: str | None, out: list) -> None:
    build = root / "scripts" / "build-images.sh"
    if build.exists() and "trivy_images.py" not in build.read_text(encoding="utf-8", errors="replace"):
        out.append("scripts/build-images.sh не вызывает scripts/trivy_images.py — скан последним шагом сборки "
                   "(images.md → Hand-over, пункт 6)")
    if build.exists() and not (root / "scripts" / "trivy_images.py").exists():
        out.append("scripts/trivy_images.py: нет — скопируйте из deploy-topology/scripts/")
    if build.exists():
        script = build.read_text(encoding="utf-8", errors="replace")
        if "trivy_images.py" in script and "UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL" not in script:
            out.append("scripts/build-images.sh: скан не всех уровней — --severity UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL")
        if "scan_summary.py" not in script:
            out.append("scripts/build-images.sh не пишет scan/summary.txt — scripts/scan_summary.py после скана, и "
                       "когда скан остановил сборку тоже (images.md → Hand-over, пункт 6)")
        elif not (root / "scripts" / "scan_summary.py").exists():
            out.append("scripts/scan_summary.py: нет — скопируйте из deploy-topology/scripts/")
        copy = root / "scripts" / "trivy_images.py"
        if copy.exists() and scanner_pin(copy) != scanner_pin(Path(__file__).resolve().parent / "trivy_images.py"):
            out.append(f"scripts/trivy_images.py: сканер {scanner_pin(copy)[0] or 'без точной версии'}, а в плагине "
                       f"{scanner_pin(Path(__file__).resolve().parent / 'trivy_images.py')[0]} — скопируйте заново "
                       "trivy_images.py и scan_summary.py из deploy-topology/scripts/ и пересоберите комплект")
        kit_env = root / "deploy" / "prod.env.example"
        admin = re.search(r"(?m)^(\w*ADMIN\w*)=", kit_env.read_text(encoding="utf-8")) if kit_env.exists() else None
        if admin and "fill-kit-env.sh" not in script:
            out.append(f"scripts/build-images.sh: {admin.group(1)} не вписывается в файл комплекта — "
                       "scripts/fill-kit-env.sh (deploy-topology/assets/, images.md → Hand-over, пункт 4)")
    rel = root / "release"
    if not rel.is_dir():
        out.append("release/: нет папки релиза — её собирает scripts/build-images.sh")
        return
    vs = sorted((p.name for p in rel.iterdir() if p.is_dir() and re.fullmatch(r"\d+(\.\d+)*", p.name)),
                key=lambda v: [int(x) for x in v.split(".")])
    v = version or (vs[-1] if vs else None)
    folder = rel / v if v else None
    if not folder or not folder.is_dir():
        out.append(f"release/{v or '<версия>'}: нет папки")
        return
    names = {p.name for p in folder.iterdir()}
    if not any(n.endswith(".tar") for n in names):
        out.append(f"release/{v}: нет архива образов .tar")
    for need in ("DEPLOY.md", "openapi.yaml"):
        if need not in names:
            out.append(f"release/{v}: нет {need}")
    if not list((folder / "build").glob("*Dockerfile")):
        out.append(f"release/{v}/build: нет Dockerfile образов — их копирует scripts/build-images.sh")
    reports = list((folder / "scan").glob("trivy-*.json"))
    if not reports:
        out.append(f"release/{v}/scan: нет отчётов сканера — trivy_images.py <tar> release/{v}/scan")
    for r in reports:
        if not re.fullmatch(r"trivy-[a-z0-9]+\.json", r.name):
            out.append(f"release/{v}/scan/{r.name}: отчёт называется по контейнеру — trivy-backend.json, "
                       "trivy-frontend.json, без имени проекта и тега")
    summary = folder / "scan" / "summary.txt"
    if reports and not summary.exists():
        out.append(f"release/{v}/scan: нет summary.txt — scripts/scan_summary.py")
    elif summary.exists() and not summary.read_text(encoding="utf-8").startswith(f"Проверка образов комплекта {v} — "):
        out.append(f"release/{v}/scan/summary.txt: не в виде эталона — первая строка «Проверка образов комплекта {v} — <дата>»")
    if nginx_folders(root) and not list((folder / "build").rglob("nginx.conf")):
        out.append(f"release/{v}/build: нет настройки nginx фронта — build/frontend/nginx/")
    for f in sorted(p for p in (folder / "build").rglob("*") if p.is_file()):
        out += network_problems(str(f.relative_to(root)), f.read_text(encoding="utf-8", errors="replace"),
                                "nginx" in f.parts)
    if not any(n.endswith(".env.example") for n in names):
        out.append(f"release/{v}: нет <project>.env.example")
    deploy = folder / "DEPLOY.md"
    if deploy.exists():
        cited = set(re.findall(r"`([\w.-]+\.(?:yml|yaml|tar|sh|example|json))`", deploy.read_text(encoding="utf-8")))
        for n in sorted(cited - names):
            if not (root / n).exists() or n.startswith(("docker-compose.", ".env")):
                out.append(f"release/{v}/DEPLOY.md: называет `{n}`, а в папке релиза его нет")


def check_deploy_doc(root: Path, version: str | None, out: list) -> None:
    rel = root / "release"
    vs = sorted((p.name for p in rel.iterdir() if p.is_dir() and re.fullmatch(r"\d+(\.\d+)*", p.name)),
                key=lambda v: [int(x) for x in v.split(".")]) if rel.is_dir() else []
    v = version or (vs[-1] if vs else None)
    kit = rel / v / "DEPLOY.md" if v else None
    source = root / "documentation" / "deploy" / "deploy.md"
    if not source.exists():  # env:check renders without it since the stands come first, so only this line tells
        out.append("documentation/deploy/deploy.md: нет документа развёртывания (deploy-doc.md)")
    doc = kit if kit and kit.exists() else source
    if doc.exists():
        out += deploy_doc_problems(str(doc.relative_to(root)), doc.read_text(encoding="utf-8", errors="replace"),
                                   bool(nginx_folders(root)))


def env_check_command(root: Path) -> tuple[list[str], Path] | None:
    """The project's env:check: the package script, the Python generator with --check, or the Go one with -check."""
    for folder, cmd in ((root / "backend", ["npm", "--prefix", "backend", "run", "--silent", "env:check"]),
                        (root, ["npm", "run", "--silent", "env:check"])):
        manifest = folder / "package.json"
        if manifest.exists():
            try:
                scripts = json.loads(manifest.read_text(encoding="utf-8")).get("scripts") or {}
            except (ValueError, AttributeError):
                scripts = {}
            if "env:check" in scripts:
                return cmd, root
    for folder in (root / "backend", root):
        if (folder / "scripts" / "env_doc.py").exists():
            runner = ["uv", "run", "python"] if shutil.which("uv") else ["python3"]
            return runner + ["scripts/env_doc.py", "--check"], folder
        if (folder / "go.mod").exists() and (folder / "cmd" / "envdoc").is_dir():
            return ["go", "run", "./cmd/envdoc", "-check"], folder
    return None


def check_source(root: Path, builds: list, out: list) -> None:
    """The stamp's other two ends: the script and the target that calls it."""
    if not builds or not (root / "docker-compose.test.yml").exists():
        return
    if not (root / "scripts" / "image_source.py").exists():
        out.append("scripts/image_source.py: нет — скопируйте из deploy-topology/scripts/ как есть, его вызывают up-test и doctor")
    runners = [p.read_text(encoding="utf-8", errors="replace") for p in (root / "Makefile", root / "package.json", root / "Taskfile.yml",
                                                                          root / "justfile") if p.exists()]
    if not any("image_source.py stamp" in text for text in runners):
        out.append("up-test не передаёт IMAGE_SOURCE из scripts/image_source.py stamp — образы останутся без отметки "
                   "(compose-shape.md → Make/task-runner targets)")
    shared: dict[str, list] = {}
    for name, block in services((root / "docker-compose.test.yml").read_text(encoding="utf-8", errors="replace")).items():
        image = re.search(r"^ {4}image:\s*([^\s#]+)", block, re.M)
        if image and re.search(r"^ {4}build:", block, re.M):
            shared.setdefault(image.group(1), []).append(name)
    twice = next((names for names in shared.values() if len(names) > 1), None)
    if twice and any("docker-compose.test.yml" in t for t in runners) \
            and not any(re.search(r"docker-compose\.test\.yml\s+build\b", t) for t in runners):
        out.append(f"up-test: {' и '.join(twice)} собирают один образ одновременно — на чистой машине сборка падает «already exists»; "
                   f"перед up нужна docker compose … build {twice[0]} (compose-shape.md → Make/task-runner targets)")


def no_deps(cmd: list[str], root: Path, said: str) -> str:
    """What to do when env:check could not start because the project's dependencies are not installed, else ""."""
    if cmd[0] == "npm":
        missing = not any((root / d / "node_modules").is_dir() for d in (".", "backend"))
        if missing and re.search(r"not found|Cannot find (module|package)|ERR_MODULE_NOT_FOUND", said):
            return "npm ci" if "--prefix" not in cmd else "npm --prefix backend ci"
    elif not any((d / ".venv").is_dir() for d in (root, root / "backend")) and "No module named" in said:
        return "uv sync"
    return ""


def check_env(root: Path, out: list) -> None:
    if (root / "scripts" / "env_files.py").exists():
        out.append("scripts/env_files.py: прежняя сборка файлов переменных — удалите; файлы собирает генератор "
                   "проекта из схемы (env-and-config-contract.md → The generator)")
    makefile = root / "Makefile"
    if makefile.exists():
        for target in re.findall(r"(?m)^(up-prod|env|env-test|env-dev|env-prod)\s*:", makefile.read_text(encoding="utf-8")):
            out.append(f"Makefile: цель {target} — стендов два, файлы переменных руками или скриптом не собираются "
                       "(compose-shape.md → Make/task-runner targets)")
    build = root / "scripts" / "build-images.sh"
    if build.exists():
        lines = [l for l in build.read_text(encoding="utf-8", errors="replace").splitlines()
                 if l.strip() and not l.lstrip().startswith("#")]
        check = next((i for i, l in enumerate(lines) if "env:check" in l or "env_doc.py" in l and "--check" in l
                      or re.search(r"cmd/envdoc\s+-check|\bmake\b.*\benv-check\b", l)), None)
        docker = next((i for i, l in enumerate(lines) if re.search(r"\bdocker\s", l)), None)
        if check is None or (docker is not None and docker < check):
            out.append("scripts/build-images.sh: env:check не запускается до первого docker — устаревший файл "
                       "переменных уйдёт в комплект (images.md → Hand-over, пункт 0)")
    command = env_check_command(root)
    if command is None:
        if (root / ".env.example").exists():
            out.append("нет генератора переменных (env:check) — env-and-config-contract.md → The generator")
        return
    cmd, cwd = command
    try:
        run = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as err:
        out.append(f"env:check не запустился ({' '.join(cmd)}): {err}")
        return
    if run.returncode != 0:
        lines = [l.strip() for l in (run.stderr + run.stdout).splitlines() if l.strip()]
        hint = no_deps(cmd, root, run.stderr + run.stdout)
        if hint:
            out.append(f"env:check не запустился: зависимости проекта не установлены — сначала {hint}, затем повторите ({lines[0]})")
            return
        out += lines[:20] or [f"env:check: код {run.returncode} ({' '.join(cmd)})"]


def main() -> None:
    args = sys.argv[1:]
    root = Path(next((a for a in args if not a.startswith("--") and Path(a).is_dir()), ".")).resolve()
    version = args[args.index("--version") + 1] if "--version" in args else None
    out: list[str] = []
    builds = check_compose(root, out)
    check_images(root, builds, out)
    check_nginx(root, out)
    check_network(root, builds, out)
    check_code(root, out)
    if "--stands" not in args:
        check_release(root, version, out)
        check_deploy_doc(root, version, out)
    check_source(root, builds, out)
    check_env_files(root, out)
    check_env(root, out)
    for line in out:
        print("✗", line)
    print(f"deploy_check: сборок {len(set(builds))}, проблем {len(out)}")
    sys.exit(1 if out else 0)


if __name__ == "__main__":
    main()
