#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check the container files and the release folder against deploy-topology → Before you finish — what code can
decide, so the stage closes on facts.

    python3 deploy_check.py [<project dir>] [--version <v>] [--stands]

--stands: the stage's first run, right after the skeleton — no release folder or deploy document exists yet, so
`release` and `deploy-doc` are left out and everything else is checked; the build script has its mode `candidate` alone.

  compose     two stands: docker-compose.test.yml and docker-compose.dev.yml exist, docker-compose.prod.yml does not.
              In test, every service built from the project (`build:`) runs read_only, with /tmp as tmpfs, cap_drop
              ALL and no-new-privileges, and `backend` has a healthcheck on /health/ready. Every published port in
              both files binds loopback; only dev may bind `${DEV_BIND:-127.0.0.1}`. A Redis (or Valkey) service has a
              password in its `command`, a healthcheck that also sees the refusal without it (NOAUTH), and never takes
              the dev site's bind address.
  images      every Dockerfile the compose files build: the stage they build ends with a numeric USER other than 0
              and sets APP_VERSION and CI_COMMIT_SHORT_SHA; the build's .dockerignore (<Dockerfile>.dockerignore where
              there is one), tried on example paths as Docker reads it, hides .env*, keys, compose files and Dockerfiles
              in any folder, .git, the root's tests/ and release/, and hides neither the migrations nor the code.
  nginx       a client's nginx/: no <<…>> left, no `upstream` block, `location ^~ /api/` (a plain prefix loses the
              backend's pictures to the rule for the site's own files), /etc/nginx/conf.d in no tmpfs of an image with a
              shell (rendered into /tmp).
  network     nothing about a network built into an image: no literal 127.0.0.11 (Docker's DNS) in a client's nginx/,
              a Dockerfile or the kit's build/; every proxy_pass goes to $backend_upstream, never a written address;
              the resolver is ${NGINX_LOCAL_RESOLVERS}; no Dockerfile renders BACKEND_SERVICE at build time.
  nginx-log   in the same nginx files, no log_format in force writes $http_authorization, $http_cookie, $request,
              $request_uri, $args, $query_string or $http_referer, and no access_log is left to the built-in combined.
  code        no switched-off TLS check in the project's source; no public CDN in a client's index.html.
  source      every `build:` of the test stand carries the stamp of what it is built from (IMAGE_SOURCE), up-test fills it
              and scripts/image_source.py is there: without it the doctor never says READY. When two services build one
              image, up-test and up-dev each build one of them before `up`: at the same time the second export fails on a
              clean machine.
  candidate   one build for the checks and the kit: scripts/candidate.py and an image_source.py with is_code;
              scripts/build-images.sh tells the mode `candidate` apart, builds only after `candidate.py fresh`, labels
              each build stand.source and dev-pipeline.image, calls `record` and, without --stands, `pack`; the target build-candidate calls it,
              up-candidate takes IMAGE_TAG from `candidate.py tag` and raises with --no-build --pull never, no --build.
  local       every key of the root .env.example, TEST_* apart, reaches a service of its stand: made-up values go into
              .env.<stand>.local of a copy of the project and each is looked up in `docker compose config` — the real
              .local files are not opened. No Docker here: said in one line, not a problem.
  env         the project's own env:check passes — deploy/prod.env.example, deploy.md's variables tables and
              .env.example equal the render of the config schema (npm run env:check, scripts/env_doc.py
              --check, or go run ./cmd/envdoc -check); no scripts/env_files.py, no up-prod / env / env-* make target; scripts/build-images.sh
              runs env:check before its first docker call.
  release     release/<version>/ (the given version, else the newest) holds a .tar, DEPLOY.md, an .env.example,
              one openapi.yaml, build/ and scan/; every file name DEPLOY.md cites in backticks and every picture it
              shows is in that folder;
              scripts/build-images.sh ends with the scan (scripts/trivy_images.py beside it) — a kit is never built
              without one — at every level, and writes the summary (scripts/scan_summary.py); scan/ holds
              trivy-<container>.json (no project, no tag) and summary.txt in the registry's form; the project's
              trivy_images.py pins the same scanner, VERSION and DIGEST, as the plugin's. With scan/images.json (a kit
              built before it is not compared): no image's check stopped; summary.txt is byte for byte what
              scan_summary.py builds from the list and the reports; no report beside them outside the list; the list's
              images are the tar's, by name and config digest; each build/<container>.Dockerfile has its image scanned.
              build/ holds the client's nginx/. A call in scripts/build-images.sh is a command that runs the script: a
              comment, an echo, a file test or a copy is not one. The one <project>.env.example is deploy/prod.env.example
              line by line — from the tag v<version> where there is one — apart from the administrators' value and
              fill-kit-env.sh's note under it; values are never printed. The first-administrators variable is known by
              its description («администратор» and a mail address, no [secret]), not by its name, and an unclear one is
              named; with one, the build calls scripts/fill-kit-env.sh, its VAR= is that name and the kit's DEPLOY.md
              names it in «Первый запуск».
  deploy-doc  DEPLOY.md (the kit's copy, else documentation/deploy/deploy.md): no word compose and no repository
              path; the sections «Состав комплекта и проверки образов», «Что изменилось для развёртывания», «С <прошлая>
              на <эта>»; with a frontend — BACKEND_SERVICE's full name (svc.cluster.local) and /health/ready through 8080.
              In the kit's copy no <версия>, <тег> or <коммит> is left, every image of the tar is named with its tag,
              and no image of this version is named that the tar does not hold.
  env-file    deploy/prod.env.example and .env.example look as the registry's: `# ===== <block> =====`, one comment
              line over each variable, pairs apart by an empty line, a description starting with a capital letter;
              the frontend's BACKEND_SERVICE, BACKEND_PROTOCOL, SECURE_MODE marked [required].

Exit 0 — clean; 1 — a line per problem. Run at deploy-topology's close (Before you finish). A parser of the compose
shape this skill writes, not of all YAML: an unusual layout it cannot read is reported, never passed silently.
Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import image_source  # noqa: E402
import scan_summary  # noqa: E402
import trivy_images  # noqa: E402

STATEFUL = re.compile(r"\b(postgres|postgis|mysql|mariadb|mongo|redis|valkey|minio|rabbitmq|kafka|elasticsearch|"
                      r"opensearch|clickhouse|cassandra)\b", re.I)

REDIS = re.compile(r"(?:^|/)(?:redis|valkey)(?:[:@]|$)", re.I)


# what no build may see, in any folder: the line of images.md → .dockerignore that hides it, example names
NOT_IN_BUILD = {"**/.env": (".env",), "**/.env.*": (".env.example", ".env.dev.local"), "**/*.pem": ("server.pem",),
                "**/*.key": ("server.key",), "**/*.crt": ("server.crt",), "**/*.p12": ("server.p12",),
                "**/*.pfx": ("server.pfx",), "**/docker-compose*.y*ml": ("docker-compose.test.yml", "docker-compose.yaml"),
                "**/compose*.y*ml": ("compose.yaml", "compose.dev.yml"), "**/Dockerfile*": ("Dockerfile", "Dockerfile.dev")}
# the application's own files that a line meant for the kit, the tests or the documents may hide by their folder's name
APP_CODE = re.compile(r"((?:[^/]+/)*?(?:src|app|internal|pkg|cmd|lib)/)((?:.*/)?(?:release|coverage|test)/.*\.(?:[jt]sx?|mjs|py|go)|"
                      r"(?:.*/)?(?:templates?|prompts?|e?mails?|content)/.*\.md)$")
TEST_FILE = re.compile(r"(?:^|[._-])(?:tests?|spec|setup|conftest|fixtures?|mocks?|helpers?)(?:[._-]|$)", re.I)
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
    if "NOAUTH" not in re.sub(r"(?m)(?:^|\s)#.*$", "", key_block(block, "healthcheck")):
        out.append("healthcheck Redis не проверяет, что без пароля он не пускает: нет env -u REDISCLI_AUTH redis-cli ping 2>&1 | "
                   "grep -q NOAUTH (compose-shape.md → Redis)")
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
            if build and "dev-pipeline.image" not in build:
                out.append(f"{f.name}: сервис {name} — у build нет подписи dev-pipeline.image, старый образ при уборке не узнать "
                           "(compose-shape.md → Invariants for this file)")
            if build and "dev-pipeline.project" in build:
                out.append(f"{f.name}: сервис {name} — подпись dev-pipeline.project на образе унаследует каждый его контейнер, и у заказчика "
                           "тоже; уберите (compose-shape.md → Invariants for this file)")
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


def instructions(dockerfile: str) -> str:
    """A Dockerfile with each instruction on one line: `\\` at the end joins the next, comment lines drop out."""
    out, joining = [], False
    for line in dockerfile.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        part = line[:-1] if line.endswith("\\") else line
        if joining:
            out[-1] += " " + part
        else:
            out.append(part)
        joining = line.endswith("\\")
    return "\n".join(out)


def check_images(root: Path, builds: list, out: list) -> None:
    seen, seen_lists = set(), set()
    for context, dockerfile, target in builds:
        ctx = (root / context).resolve()
        df = (ctx / dockerfile).resolve()
        if df.exists():
            check_dockerignore(root.resolve(), ctx, df, seen_lists, out)
        if (df, target) in seen:
            continue
        seen.add((df, target))
        rel = df.relative_to(root.resolve()) if df.is_relative_to(root.resolve()) else df
        if not df.exists():
            out.append(f"{rel}: Dockerfile, который собирает compose, не найден")
            continue
        stages = re.split(r"(?im)^FROM\s+", instructions(df.read_text(encoding="utf-8", errors="replace")))[1:]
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


def brought_back(ctx: Path, text: str) -> tuple[list[str], list[str]]:
    """(folders, files) the list's «!» lines let in again: a «!» below the line about secrets lets a secret in too."""
    folders, files = [], []
    for line in text.splitlines():
        if line.strip().startswith("!"):
            name = line.strip()[1:].strip().strip("/")
            named = re.split(r"[*?\[]", name)[0]
            if named != name:
                folders.append(named[:named.rfind("/") + 1])
            elif (ctx / name).is_dir():
                folders.append(name + "/")
            files.append(name.replace("**/", "").replace("*", "x"))
    return folders, files


def hidden_code(ctx: Path, rules: list) -> list[str]:
    """Real source files a line hides only for the name of their folder: src/release/ is code, release/ is the kit."""
    listed = image_source.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], ctx)
    files, out = listed.stdout.split("\0") if listed.returncode == 0 else [], []
    for path in files:
        m = APP_CODE.match(path)
        if not m:
            continue
        renamed = m.group(1) + re.sub(r"\.md$", ".x", re.sub(r"(^|/)(?:release|coverage|test)(?=/)", r"\1x", m.group(2)))
        if not image_source.hidden(path, rules) or image_source.hidden(renamed, rules):
            continue
        tests = re.match(r"(?:.*?/)??test/", m.group(2))
        folder = m.group(1) + tests.group(0) if tests else ""
        if not folder or not any(f.startswith(folder) and TEST_FILE.search(f.rsplit("/", 1)[1]) for f in files):
            out.append(path)
    return out


def check_dockerignore(root: Path, ctx: Path, df: Path, seen: set, out: list) -> None:
    own = df.with_name(df.name + ".dockerignore")   # Docker takes it in place of the context's list
    f = own if own.is_file() else ctx / ".dockerignore"
    if (ctx, f) in seen:
        return
    seen.add((ctx, f))
    if not f.is_file():
        out.append(f"{os.path.relpath(ctx, root)}: нет .dockerignore в контексте сборки")
        return
    label, home = os.path.relpath(f, root), "(references/images.md → .dockerignore)"
    text = f.read_text(encoding="utf-8", errors="replace")
    rules = image_source.ignore_rules(ctx, df)
    let_in, named = brought_back(ctx, text)
    own_folders = sorted(d.name + "/" for d in ctx.iterdir() if d.is_dir() and d.name not in SKIP_DIRS and d.name[0] != ".")
    samples = {line: [folder + name for folder in ["", *own_folders, *let_in, "config/local/"] for name in names]
               for line, names in NOT_IN_BUILD.items()}
    for line in samples:
        samples[line] += [n for n in named if image_source.pattern(line).fullmatch(n)]
    samples["**/.git"] = [".git/config"]
    samples["tests/"] = ["tests/a.test.ts"]
    if (ctx / "test").is_dir():
        samples["test/"] = ["test/a.test.ts"]
    if ctx == root:
        samples["release/"] = ["release/1.0.0/images.tar"]
    passed = {line: next((p for p in paths if not image_source.hidden(p, rules)), "") for line, paths in samples.items()}
    passed = {line: path for line, path in passed.items() if path}
    if passed:
        paths = list(dict.fromkeys(passed.values()))
        out.append(f"{label}: пропускает в сборку, например, {', '.join(paths[:4])}"
                   + (f" и ещё {len(paths) - 4} — запишите список целиком {home}" if len(paths) > 4 else
                      f"; нужны строки (ниже всех строк с «!»): {', '.join(passed)} {home}"))
    sql = "documentation/db/migrations/"
    needs = f != own or sql.rstrip("/") in df.read_text(encoding="utf-8", errors="replace")
    if needs and (ctx / sql).is_dir() and image_source.hidden(sql + "0001_init.sql", rules):
        out.append(f"{label}: прячет {sql} — миграции не попадут в образ; нужна строка !{sql}** ниже documentation/** {home}")
    code = hidden_code(ctx, rules)
    if code:
        out.append(f"{label}: прячет код: {', '.join(code[:3])}{f' и ещё {len(code) - 3}' if len(code) > 3 else ''}; release/, "
                   f"test/, coverage/ и *.md пишут от корня, без **/ {home}")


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
            for plain in re.findall(r"(?m)^[^#\n]*?\blocation\s+(/api(?:/[^\s{]*)?)\s*\{", text):
                out.append(f"{f.relative_to(root)}: location {plain} без ^~ — картинки и файлы, которые отдаёт бэкенд "
                           f"({plain.rstrip('/')}/…/a.png), nginx ищет в папке сайта и отвечает 404; напишите "
                           f"location ^~ {plain}")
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


# what of a request carries a password or a token; $request_method, $request_time, $uri and the like stay
LOG_LEAKS = re.compile(r"\$\{?(?:http_authorization|http_cookie|request_uri|request|query_string|args|http_referer)"
                       r"(?![A-Za-z0-9_])\}?", re.I)
NGINX_TOKEN = re.compile(r"""(?P<comment>(?<![^\s;{}])\#[^\n]*)|"(?P<double>(?:\\.|[^"\\])*)"|'(?P<single>(?:\\.|[^'\\])*)'|
                             (?P<end>[;{}])|(?P<word>(?:\$\{\w+\}|\\.|[^\s;{}"'])+)""", re.X | re.S)


def nginx_log_problems(label: str, text: str) -> list[str]:
    """What the log formats in force write of a request's secrets; `access_log <path>;` alone means combined."""
    found, words, blocks, logs = [], [], set(), False
    for token in NGINX_TOKEN.finditer(text):
        if token.lastgroup in ("double", "single", "word"):
            words.append(token.group(token.lastgroup))
        if token.lastgroup != "end":
            continue
        logs = logs or words[:1] == ["access_log"]
        if token.group() == "{" and words:
            blocks.add(words[0])
        if words[:1] == ["log_format"] and len(words) > 2:
            leaks = dict.fromkeys(LOG_LEAKS.findall("".join(words[2:])))
            if leaks:
                found.append(f"{label}: log_format {words[1]} пишет {', '.join(leaks)} — токены и пароли из запроса "
                             "останутся в журнале; пишите $request_method $uri $status (assets/nginx → nginx.conf)")
        elif words[:1] == ["access_log"] and words[1:2] not in ([], ["off"], ["/dev/null"]) \
                and words[2:3] in ([], ["combined"]):
            found.append(f"{label}: access_log {words[1]} без своего формата — это combined: строка запроса с параметрами "
                         "и Referer целиком; назовите формат (assets/nginx → json_combined)")
        words = []
    if "http" in blocks and not logs:
        found.append(f"{label}: нет access_log — nginx пишет журнал в своём виде combined: строка запроса с параметрами и Referer целиком; "
                     "задайте формат (assets/nginx → json_combined)")
    return found


def check_network(root: Path, builds: list, out: list) -> None:
    for folder in nginx_folders(root):
        for f in sorted(p for p in folder.rglob("*") if p.is_file()):
            text = f.read_text(encoding="utf-8", errors="replace")
            out += network_problems(str(f.relative_to(root)), text, True)
            out += nginx_log_problems(str(f.relative_to(root)), text)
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


SHELL_TOKEN = re.compile(r"""(?P<join>\\\r?\n)|(?P<escaped>\\.)|'(?P<single>[^']*)'|"(?P<double>(?:\\.|[^"\\])*)"|
    (?P<comment>(?<![^\s;&|()<>])\#[^\n]*)|(?P<heredoc><<-?[ \t]*\\?(?P<q>["']?)(?P<stop>[A-Za-z_]\w*)(?P=q))|
    (?P<redirect><<<|[<>])|(?P<separator>[\n;&|()])|(?P<space>[ \t\r]+)|(?P<char>.)""", re.X | re.S)
SHELL_PREFIX = {"if", "then", "else", "elif", "while", "until", "do", "!", "{", "time", "exec", "command", "env",
                "nohup", "nice"}
SHELLS = {"sh", "bash", "dash", "ash", "zsh", ".", "source"}


def shell_script(text: str) -> tuple[str, list[list[str]]]:
    """A sh script as (its code, its commands as lists of words): comments and here-documents' bodies are not code.
    As much of sh as tells a call from a mention: quotes, `\\` continuations, `#` a comment only where a word starts."""
    code, commands, words, word, stops, pos = [], [], [], None, [], 0
    while pos < len(text):
        token = SHELL_TOKEN.match(text, pos)
        kind, pos = token.lastgroup, token.end()
        if kind == "comment":
            continue
        code.append(token.group())
        if kind in ("single", "double", "char", "escaped"):
            word = (word or "") + (token.group(kind)[1:] if kind == "escaped" else token.group(kind))
        if kind in ("join", "single", "double", "char", "escaped"):
            continue
        if word is not None:
            words, word = words + [word], None
        if kind == "heredoc":
            stops.append(token.group("stop"))
        if kind != "separator":
            continue
        if words:
            commands, words = commands + [words], []
        if token.group() == "\n":
            for stop in stops:
                end = re.compile(rf"(?m)^\t*{stop}\r?$").search(text, pos)
                pos = end.end() if end else pos
            stops = []
    words += [] if word is None else [word]
    return "".join(code), commands + ([words] if words else [])


def command_words(words: list[str]) -> list[str]:
    """A command from its program on: without `if`, `!`, NAME=value and `timeout <n>` before it."""
    start = next((i for i, w in enumerate(words) if w not in SHELL_PREFIX and not re.match(r"\w+=", w)), len(words))
    words = words[start:]
    if words[:1] == ["timeout"]:
        words = words[next((i for i, w in enumerate(words) if i and not re.match(r"-|\d", w)), len(words)):]
    return words


def runs(commands: list[list[str]], script: str) -> bool:
    """Some command runs the script — itself or through its interpreter; `echo`, `[ -f … ]` and `cp` only name it."""
    for words in commands:
        words = command_words(words)
        names = [w.rsplit("/", 1)[-1] for w in words]
        if names[:1] == [script]:
            return True
        if script not in names[1:]:
            continue
        if script.endswith(".sh"):
            interpreter, not_running = names[0] in SHELLS, {"-n", "-c"}
        else:
            interpreter = re.search(r"(?i)python|^\$\{?py\w*\}?$", words[0]) or names[0] in ("uv", "poetry", "pipenv", "pdm")
            not_running = {"-m", "-c"}
        if interpreter and not not_running & set(words[1:names.index(script, 1)]):
            return True
    return False


SHELL_FUNCTION = re.compile(r"(^|;)[ \t]*(?:function[ \t]+)?([A-Za-z_][\w-]*)[ \t]*\([ \t]*\)[ \t\r\n]*\{(?=\s)", re.M)


def group_end(code: str, pos: int) -> int:
    """Where the `}` of the group opened before pos stands, -1 — nowhere: the groups inside are passed over, `${x}` is a word."""
    depth, word, start = 1, "", pos
    while pos <= len(code):
        token = SHELL_TOKEN.match(code, pos) if pos < len(code) else None
        if token and token.lastgroup in ("single", "double", "char", "escaped"):
            start, word = start if word else pos, word + (token.group() if token.lastgroup == "char" else "x")
        else:
            depth += {"{": 1, "}": -1}.get(word, 0)
            if not depth:
                return start
            word = ""
        pos = token.end() if token else pos + 1
    return -1


def called_commands(text: str) -> list[list[str]]:
    """A sh script's commands in the order they run: a function's body where it is called, not where it is written."""
    bodies: dict[str, str] = {}
    code, rest, pos = shell_script(text)[0], "", 0
    while found := SHELL_FUNCTION.search(code, pos):
        end = group_end(code, found.end())
        if end < 0:
            break
        bodies[found[2]] = code[found.end():end]
        rest, pos = rest + code[pos:found.start()] + found[1], end + 1

    def expand(code: str, depth: int) -> list:
        out = []
        for words in shell_script(code)[1]:
            head = command_words(words)[:1]
            if head and head[0] in bodies and depth < 3:
                out += expand(bodies[head[0]], depth + 1)
            else:
                out.append(words)
        return out

    return expand(rest + code[pos:], 0)


def subcommand(words: list[str], script: str) -> str:
    """The word after the script's name in a command that runs it, else ""."""
    if not runs([words], script):
        return ""
    at = next(i for i, w in enumerate(words) if w.rsplit("/", 1)[-1] == script)
    return words[at + 1] if at + 1 < len(words) else ""


KIT_SAMPLE = "deploy/prod.env.example"
# the line scripts/fill-kit-env.sh writes under the administrators: from the dev stand, or given to the build
ADMIN_NOTES = ("# Администраторы строкой выше: список стенда dev — проверьте",
               "# Администраторы строкой выше: список задан при сборке")


def admin_variables(sample: str) -> tuple[list[str], list[str]]:
    """(the first-administrators variables of a variables file, names that look like one whose description does not
    say): the line over the variable decides, not its name — ADMIN_PORT is no list, BOOTSTRAP_USERS may be one. Sure only
    when it speaks of the first administrators or of a list, with mail addresses: one address for alerts is neither."""
    listed, unclear, above = {}, [], ""
    for line in sample.splitlines():
        m = re.match(r"([A-Z][A-Z0-9_]*)=", line)
        if m and "[secret]" not in above and not re.search(r"PASS|TOKEN|SECRET|KEY|(^|_)PORT(_|$)", m[1]):
            desc = above.lower()
            mail = re.search(r"e-?mail|\bmail\b|почт(а|ы|у|е|ой)\b", desc) or (
                "адрес" in desc and not re.search(r"\bip\b|cidr|\burl\b|панел|сервер|узел|узл|хост", desc))
            if "администратор" in desc and mail and re.search(r"перв|через запятую", desc):
                listed[m[1]] = desc
            elif re.search(r"логин|учётн|уведомл|оповещ|письм|писем|поддержк", desc):
                pass   # it says what else it is: logins, or who gets the letters
            elif re.search(r"ADMIN\w*(MAIL|USERS|LOGINS)|MAIL\w*ADMIN|(^|_)ADMINS(_|$)", m[1]) \
                    or re.search(r"перв(ые|ых)\s+администратор", desc):
                unclear.append(m[1])
        above = line if line.startswith("#") else ""
    first = [name for name, desc in listed.items() if "перв" in desc]   # other letters' recipients are not the first
    return (first if len(first) == 1 else list(listed)), unclear


def version_sample(root: Path, v: str) -> tuple[str | None, str]:
    """(deploy/prod.env.example as version v shipped it, what that is): the tag's file once v<v> is set — the next
    version's sample already differs — else today's; None when there is no such file."""
    def git(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "--no-literal-pathspecs", *args], cwd=root, capture_output=True,
                              encoding="utf-8", errors="replace")
    try:
        if git("rev-parse", "-q", "--verify", f"refs/tags/v{v}").returncode == 0:
            shown = git("show", f"v{v}:./{KIT_SAMPLE}")
            return (shown.stdout if shown.returncode == 0 else None), f"{KIT_SAMPLE} из метки v{v}"
    except OSError:
        pass  # no git here: today's file
    f = root / KIT_SAMPLE
    return (f.read_text(encoding="utf-8", errors="replace") if f.is_file() else None), KIT_SAMPLE


def variables(lines: list[str]) -> dict[str, list[tuple[str, str]]]:
    """NAME -> [(value, the comment over it)] of a variables file's lines."""
    found: dict[str, list] = {}
    for i, line in enumerate(lines):
        m = re.match(r"\s*(?:export\s+)?([A-Z_][A-Z0-9_]*)\s*=(.*)", line)
        if m:
            above = lines[i - 1] if i and lines[i - 1].startswith("#") else ""
            found.setdefault(m[1], []).append((m[2], above))
    return found


def kit_env_differences(sample: str, kit: str, admins: list[str]) -> list[str]:
    """How the kit's variables file differs from the project's sample, by names and line numbers only — a value may be
    a secret or an address. The administrators' value and the note under it are the agreed substitution."""
    want, have = sample.splitlines(), list(enumerate(kit.splitlines(), 1))
    for name in admins:
        at = next((i for i, (_n, line) in enumerate(have) if line.startswith(name + "=")), None)
        ours = next((line for line in want if line.startswith(name + "=")), None)
        if at is not None and ours is not None:
            have[at] = (have[at][0], ours)
            if at + 1 < len(have) and have[at + 1][1] in ADMIN_NOTES:
                del have[at + 1]
    lines = [line for _n, line in have]
    if lines == want:
        return []
    old, new = variables(want), variables(lines)
    found = [f"нет переменной {n}" for n in old if n not in new] + [f"лишняя переменная {n}" for n in new if n not in old]
    for n in (n for n in old if n in new):
        if len(new[n]) > len(old[n]):
            found.append(f"повтор {n}")
        if new[n][0][0] != old[n][0][0]:
            found.append(f"другое значение {n}")
        if new[n][0][1] != old[n][0][1]:
            found.append(f"другое описание {n}")
    if not found:
        i = next((i for i, (a, b) in enumerate(zip(want, lines)) if a != b), min(len(want), len(lines)))
        number = have[i][0] if i < len(have) else len(kit.splitlines()) + 1
        found.append(f"отличаются комментарии, пустые строки или порядок строк — начиная со строки {number}")
    return found


def scanner_pin(script: Path) -> tuple:
    """(VERSION, DIGEST) a trivy_images.py pins, None for a missing one; any other difference of a copy is not ours."""
    text = script.read_text(encoding="utf-8", errors="replace")
    found = (re.search(rf'(?m)^{key} = "([^"]+)"', text) for key in ("VERSION", "DIGEST"))
    return tuple(m.group(1) if m else None for m in found)


def kit_scan_problems(folder: Path, v: str) -> list[str]:
    """The kit's summary, reports and tar against the scan's list, scan/images.json."""
    scan, label = folder / "scan", f"release/{v}/scan"
    listing = scan_summary.read_listing(scan)
    text, stopped = scan_summary.build_summary(scan, v)
    found = []
    if stopped:
        found.append(f"{label}: {scan_summary.STOPPED} — {'; '.join(stopped)}; комплект не проверен и не передаётся")
    summary = scan / "summary.txt"
    if summary.exists() and summary.read_bytes() != text.encode("utf-8"):
        found.append(f"{label}/summary.txt: не совпадает со сводкой по images.json и отчётам — правка руками или прежняя "
                     "копия scan_summary.py: скопируйте его из deploy-topology/scripts/ и выполните заново")
    named = {image["report"] for image in listing["images"]}
    for extra in sorted(p.name for p in scan.glob("trivy-*.json") if p.name not in named):
        found.append(f"{label}/{extra}: этого отчёта нет в images.json — он от другого прогона")
    if listing["failed"]:
        return found
    scanned = {image["name"]: image["id"] for image in listing["images"]}
    shipped = {}
    for tar in sorted(folder.glob("*.tar")):
        try:
            shipped.update({name: config for name, config, _listed in trivy_images.archive_images(tar)})
        except trivy_images.UNREADABLE:
            found.append(f"release/{v}/{tar.name}: архив не читается — отчёты не с чем сверить")
            return found
    if shipped:
        for name in sorted(set(shipped) - set(scanned)):
            found.append(f"{label}: образ {name} из архива не сканировался")
        for name in sorted(set(scanned) - set(shipped)):
            found.append(f"{label}: проверен образ {name}, а в архиве его нет")
        for name in sorted(n for n in set(scanned) & set(shipped) if scanned[n] != shipped[n]):
            found.append(f"{label}: {name} проверен из другой сборки, чем лежит в архиве, — соберите комплект заново")
    containers = {trivy_images.container_of(name) for name in scanned}
    for dockerfile in sorted((folder / "build").glob("*.Dockerfile")):
        container = dockerfile.name[:-len(".Dockerfile")]
        if container not in containers:
            found.append(f"release/{v}/build/{dockerfile.name}: образ контейнера {container} не сканировался")
    return found


KIT_PLACEHOLDERS = ("<версия>", "<тег>", "<коммит>")   # scripts/build-images.sh fills them; <namespace> is the operators'
IMAGE_TAG = re.compile(r"[a-z0-9][a-z0-9._-]*:(\d+(?:\.\d+)*)-\d{8}-\d{4}\b")


def kit_doc_problems(label: str, text: str, folder: Path, version: str) -> list[str]:
    """What only the kit's copy of DEPLOY.md owes: the build's values filled in, the tar's images named by their tags."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    found = [f"{label}: не заполнено {mark} — подставляет scripts/build-images.sh (images.md → Hand-over, пункт 4)"
             for mark in KIT_PLACEHOLDERS if mark in text]
    shipped = set()
    for tar in folder.glob("*.tar"):
        try:
            shipped |= {name.rsplit("/", 1)[-1] for name, _config, _listed in trivy_images.archive_images(tar)}
        except trivy_images.UNREADABLE:
            return found
    if shipped:
        named = {m.group(0) for m in IMAGE_TAG.finditer(text) if m.group(1) == version}   # an older tag is a rollback's
        for ref in sorted(named - shipped):
            found.append(f"{label}: называет образ {ref}, а в архиве комплекта такого нет")
        for ref in sorted(shipped):
            if ref not in text:
                found.append(f"{label}: не называет образ {ref} из архива — теги в DEPLOY.md должны совпадать с архивом")
    return found


def check_admins(root: Path, commands: list, out: list) -> None:
    """The first administrators reach the kit: the sample says which variable, the build calls the script with it."""
    f = root / KIT_SAMPLE
    listed, unclear = admin_variables(f.read_text(encoding="utf-8", errors="replace") if f.is_file() else "")
    for name in unclear:
        out.append(f"{KIT_SAMPLE}: {name} похожа на список первых администраторов, а описание этого не говорит — если это "
                   "он, напишите «Email первых администраторов через запятую», если нет — переименуйте переменную")
    if len(listed) > 1:
        out.append(f"{KIT_SAMPLE}: на список первых администраторов похожи {', '.join(listed)} — решите, какая из них: в "
                   "её описании напишите «первых администраторов», из остальных уберите «администратор»")
    if not listed:
        return
    names = ", ".join(listed)
    if not runs(commands, "fill-kit-env.sh"):
        out.append(f"scripts/build-images.sh: {names} не вписывается в файл комплекта — нет вызова sh "
                   "scripts/fill-kit-env.sh (deploy-topology/assets/, images.md → Hand-over, пункт 4)")
    fill = root / "scripts" / "fill-kit-env.sh"
    if not fill.is_file():
        out.append(f"scripts/fill-kit-env.sh: нет — скопируйте из deploy-topology/assets/ и задайте VAR={listed[0]}")
        return
    var = re.search(r"""(?m)^VAR=["']?(\w+)""", fill.read_text(encoding="utf-8", errors="replace"))
    if not var or var[1] not in listed:
        out.append(f"scripts/fill-kit-env.sh: VAR={var[1] if var else '<не задана>'}, а первые администраторы по описанию "
                   f"в {KIT_SAMPLE} — {names}")


def check_kit_env(root: Path, folder: Path, v: str, samples: list, out: list) -> None:
    """The kit's variables file and DEPLOY.md against the sample this version was built from."""
    if len(samples) > 1:
        out.append(f"release/{v}: несколько файлов .env.example — {', '.join(samples)}; оставьте один "
                   "<project>.env.example, сверить их не с чем по отдельности")
        return
    sample, what = version_sample(root, v)
    listed, unclear = admin_variables(sample or "")
    if samples and sample is None:
        out.append(f"release/{v}/{samples[0]}: нет {what} — файл комплекта сверить не с чем")
    elif samples:
        kit = (folder / samples[0]).read_text(encoding="utf-8", errors="replace")
        found = kit_env_differences(sample, kit, listed + unclear)
        if found:
            out.append(f"release/{v}/{samples[0]}: не как {what} — {'; '.join(found)}; отличаться могут только адреса "
                       "администраторов и пометка о них (images.md → Hand-over, пункт 4)")
    deploy = folder / "DEPLOY.md"
    if listed and deploy.exists():
        part = re.search(r"(?ms)^## Первый запуск[ \t]*$(.*?)(?=^## |\Z)", deploy.read_text(encoding="utf-8", errors="replace"))
        if not part or not any(re.search(rf"\b{n}\b", part[1]) for n in listed):
            out.append(f"release/{v}/DEPLOY.md: в «Первом запуске» не названа переменная первых администраторов "
                       f"{', '.join(listed)} (deploy-doc.md → What it holds)")


def check_release(root: Path, version: str | None, out: list) -> None:
    build = root / "scripts" / "build-images.sh"
    if build.exists():
        script, commands = shell_script(build.read_text(encoding="utf-8", errors="replace"))
        if not runs(commands, "trivy_images.py"):
            out.append("scripts/build-images.sh не вызывает scripts/trivy_images.py — скан последним шагом сборки "
                       "(images.md → Hand-over, пункт 6)")
        elif "UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL" not in script:
            out.append("scripts/build-images.sh: скан не всех уровней — --severity UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL")
        if not (root / "scripts" / "trivy_images.py").exists():
            out.append("scripts/trivy_images.py: нет — скопируйте из deploy-topology/scripts/")
        if not runs(commands, "scan_summary.py"):
            out.append("scripts/build-images.sh не пишет scan/summary.txt — scripts/scan_summary.py после скана, и "
                       "когда скан остановил сборку тоже (images.md → Hand-over, пункт 6)")
        elif not (root / "scripts" / "scan_summary.py").exists():
            out.append("scripts/scan_summary.py: нет — скопируйте из deploy-topology/scripts/")
        copy = root / "scripts" / "trivy_images.py"
        if copy.exists() and scanner_pin(copy) != scanner_pin(Path(__file__).resolve().parent / "trivy_images.py"):
            out.append(f"scripts/trivy_images.py: сканер {scanner_pin(copy)[0] or 'без точной версии'}, а в плагине "
                       f"{scanner_pin(Path(__file__).resolve().parent / 'trivy_images.py')[0]} — скопируйте заново "
                       "trivy_images.py и scan_summary.py из deploy-topology/scripts/ и пересоберите комплект")
        check_admins(root, commands, out)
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
    listed = (folder / "scan" / scan_summary.LISTING).is_file()   # a kit built before the list has nothing to compare
    if (reports or listed) and not summary.exists():
        out.append(f"release/{v}/scan: нет summary.txt — scripts/scan_summary.py")
    elif summary.exists() and not summary.read_text(encoding="utf-8").startswith(f"Проверка образов комплекта {v} — "):
        out.append(f"release/{v}/scan/summary.txt: не в виде эталона — первая строка «Проверка образов комплекта {v} — <дата>»")
    if listed:
        out += kit_scan_problems(folder, v)
    if nginx_folders(root) and not list((folder / "build").rglob("nginx.conf")):
        out.append(f"release/{v}/build: нет настройки nginx фронта — build/frontend/nginx/")
    for f in sorted(p for p in (folder / "build").rglob("*") if p.is_file()):
        text = f.read_text(encoding="utf-8", errors="replace")
        out += network_problems(str(f.relative_to(root)), text, "nginx" in f.parts)
        if "nginx" in f.relative_to(folder).parts:
            out += nginx_log_problems(str(f.relative_to(root)), text)
    samples = sorted(n for n in names if n.endswith(".env.example"))
    if not samples:
        out.append(f"release/{v}: нет <project>.env.example")
    check_kit_env(root, folder, v, samples, out)
    deploy = folder / "DEPLOY.md"
    if deploy.exists():
        said = deploy.read_text(encoding="utf-8")
        shown = re.findall(r"!\[[^\]\n]*\]\(<?([^)>\s]+)>?[^)\n]*\)", said)
        out += [f"release/{v}/DEPLOY.md: показывает картинку `{n}`, а в папке релиза её нет — build-images.sh кладёт "
                "documentation/deploy/diagrams/ в diagrams/ (images.md → Hand-over)"
                for n in sorted(set(shown)) if "://" not in n and not (folder / n).is_file()]
        cited = set(re.findall(r"`([\w.-]+\.(?:yml|yaml|tar|sh|example|json))`", said))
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
    if kit and doc == kit:
        out += kit_doc_problems(str(kit.relative_to(root)), kit.read_text(encoding="utf-8", errors="replace"),
                                kit.parent, v)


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


RUNNERS = ("Makefile", "justfile", "Taskfile.yml", "package.json")


def targets(root: Path, file: str) -> dict[str, tuple[list[str], str]]:
    """name -> (prerequisites, recipe) of a runner: a header line and the lines indented under it (Makefile, justfile,
    Taskfile), or package.json's scripts. The file's own variables are filled in."""
    path = root / file
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8", errors="replace")
    if file == "package.json":
        try:
            return {name: ([], str(line)) for name, line in (json.loads(text).get("scripts") or {}).items()}
        except (ValueError, AttributeError):
            return {}
    values = dict(re.findall(r"(?m)^(\w+)[ \t]*[:?]?=[ \t]*(.*)$", text))
    for _ in range(3):
        text = re.sub(r"\$[({](\w+)[)}]", lambda m: values.get(m[1], m[0]), text)
    if file != "Makefile":   # {{name}} of just, {{.NAME}} of Task
        values = {k: v.strip("\"'") for k, v in (*values.items(), *re.findall(r"(?m)^[ \t]+(\w+):[ \t]+(\S.*)$", text))}
        text = re.sub(r"\{\{[ \t]*\.?(\w+)[ \t]*\}\}", lambda m: values.get(m[1], m[0]), text)
    if file == "Taskfile.yml":   # cmds: [a, b] as the lines it stands for
        text = re.sub(r"(?m)^([ \t]*)cmds:[ \t]*\[(.*)\][ \t]*$", lambda m: m[1] + "cmds:" + "".join(
            f"\n{m[1]}  - {one.strip()}" for one in re.split(r"""[ \t]*,[ \t]*(?=["'])|^["']|["']$""", m[2]) if one.strip(" \"',")), text)
    found: dict[str, tuple[list, str]] = {}
    lines = text.splitlines()
    for i, line in enumerate(lines):
        head = re.match(r"()@?([A-Za-z_][\w-]*)(?:[ \t]+[*+$]*\w+(?:=(?:'[^']*'|\"[^\"]*\"|[^\s:'\"]+))?)*[ \t]*:(?!=)(.*)$" if file == "justfile" else
                        r"( {0,2})([^\s#=:][^#=:]*?)[ \t]*:(?![=])(.*)$", line)
        if not head:
            continue
        indent, rest = len(head[1]), head[3]
        needs, _, inline = rest.partition(";")
        body = [inline]
        for below in lines[i + 1:]:
            if below.strip() and not below.startswith("#") and len(below) - len(below.lstrip()) <= indent:
                break
            body.append(below)
        for name in head[2].split():
            old = found.get(name, ([], ""))
            found[name] = (old[0] + needs.split("#")[0].split(), old[1] + "\n" + "\n".join(body))
    return found


def commands_of(found: dict, name: str, depth: int = 0) -> list[list[str]]:
    """The commands the target `name` runs, as lists of words: its prerequisites first, `make x` and `npm run x` in place."""
    needs, recipe = found[name]
    out = [c for need in needs if need in found and depth < 3 for c in commands_of(found, need, depth + 1)]
    recipe = re.sub(r"\\\r?\n[ \t]*", " ", recipe)
    for command in re.split(r"\n|&&|\|\||;", recipe):
        words = re.sub(r"^\s*(?:-[ \t]+)?(?:cmd:[ \t]*)?[@-]*", "", command).split()
        if not words or words[0].startswith("#") or words[0] in ("echo", "printf"):
            continue
        called = words[-1] if words[0] in ("make", "$(MAKE)") and len(words) == 2 or words[:2] == ["npm", "run"] and len(words) == 3 else ""
        if called in found and called != name and depth < 3:
            out += commands_of(found, called, depth + 1)
        else:
            out.append(words)
    return out


def target(root: Path, name: str) -> list[list[str]] | None:
    """The commands of the first runner's target `name`, None when no runner has it."""
    for file in RUNNERS:
        found = targets(root, file)
        if name in found:
            return commands_of(found, name)
    return None


def compose_step(words: list[str], step: str) -> bool:
    return step in words and any("compose" in w.lower() for w in words[:words.index(step)])


def builds_first(commands: list[list[str]], shared: list[str]) -> bool:
    """Before the first `up`, `compose build` of exactly one of the services that share the image: with none named, or
    both, they are built at the same time again."""
    for words in commands:
        if compose_step(words, "up"):
            return False
        if compose_step(words, "build") and len(set(words[words.index("build") + 1:]) & set(shared)) == 1:
            return any(compose_step(later, "up") for later in commands[commands.index(words) + 1:])
    return False


def check_source(root: Path, builds: list, out: list) -> None:
    """The stamp's other two ends, the script and the target that calls it; and one image of two services built before `up`."""
    if not builds:
        return
    if (root / "docker-compose.test.yml").exists():
        if not (root / "scripts" / "image_source.py").exists():
            out.append("scripts/image_source.py: нет — скопируйте из deploy-topology/scripts/ как есть, его вызывают up-test и doctor")
        runners = [(root / f).read_text(encoding="utf-8", errors="replace") for f in RUNNERS if (root / f).exists()]
        if not any("image_source.py stamp" in text for text in runners):
            out.append("up-test не передаёт IMAGE_SOURCE из scripts/image_source.py stamp — образы останутся без отметки "
                       "(compose-shape.md → Make/task-runner targets)")
    for stand in ("test", "dev"):
        file = root / f"docker-compose.{stand}.yml"
        if not file.exists():
            continue
        shared: dict[str, list] = {}
        for name, block in services(file.read_text(encoding="utf-8", errors="replace")).items():
            image = re.search(r"^ {4}image:\s*([^\s#]+)", block, re.M)
            if image and re.search(r"^ {4}build:", block, re.M):
                shared.setdefault(image.group(1), []).append(name)
        twice = next((names for names in shared.values() if len(names) > 1), None)
        if not twice:
            continue
        commands = target(root, f"up-{stand}")
        if commands is None or not builds_first(commands, twice):
            what = "цели нет, а " if commands is None else ""
            out.append(f"up-{stand}: {what}{' и '.join(twice)} собирают один образ одновременно — на чистой машине сборка падает "
                       f"«already exists»; перед up нужна docker compose … build {twice[0]} (compose-shape.md → Make/task-runner targets)")


# the script tells the mode `candidate` apart: a comparison or an arm of `case`
CANDIDATE_MODE = re.compile(r"""(?:==?|!=)[ \t]*["']?candidate["']?(?![\w.-])|(?<![\w./-])["']?candidate["']?[ \t]+(?:==?|!=)[ \t]|
    (?:^|[|;(]|\bin\b)[ \t]*["']?candidate["']?[ \t]*(?:\|[^)\n]*)?\)""", re.M | re.X)


def image_build(words: list[str]) -> bool:
    names = [w.rsplit("/", 1)[-1] for w in command_words(words)[:3]]
    return names[:1] == ["docker"] and (names[1:2] == ["build"] or names[1:3] == ["buildx", "build"])


def build_script_problems(text: str, stands: bool) -> list[str]:
    """What keeps scripts/build-images.sh from building once: the checks and the kit take the recorded images."""
    found = []
    commands = called_commands(text)
    calls = [subcommand(words, "candidate.py") for words in commands]
    builds = [i for i, words in enumerate(commands) if image_build(words)]
    item2 = "(images.md → Hand-over, пункт 2)"
    if not CANDIDATE_MODE.search(shell_script(text)[0]):
        found.append("нет режима candidate — им work собирает образы для приёмки и аудита (images.md → The candidate)")
    if "fresh" not in calls:
        found.append(f"нет вызова candidate.py fresh — комплект соберёт новые образы вместо проверенных {item2}")
    elif builds and builds[0] < calls.index("fresh"):
        found.append(f"docker buildx build раньше candidate.py fresh — комплект собирает образы заново {item2}")
    if "fresh" in calls:
        fresh = commands[calls.index("fresh")]
        missing = [option for option in ("--version", "--platform") if not any(w.split("=")[0] == option for w in fresh)]
        if missing:
            found.append(f"candidate.py fresh без {' и '.join(missing)} — сборку другой версии или архитектуры скрипт примет за эту {item2}")
        if re.search(r"candidate\.py[\"']?[ \t]+fresh\b[^\n;&|]*\|\|[ \t]*(?:true|:)(?![\w-])", shell_script(text)[0]):
            found.append(f"ответ candidate.py fresh отброшен (|| true) — собирать ли заново, решает он {item2}")
    if "clean" not in calls:
        found.append(f"нет вызова candidate.py clean перед сборкой — в образ попадёт то, чего нет в git {item2}")
    if "record" not in calls:
        found.append(f"нет вызова candidate.py record — сборка нигде не записана {item2}")
    if not builds:
        found.append(f"нет вызова docker buildx build — образы собирает этот скрипт {item2}")
    elif any(not any(w.startswith(("stand.source=", "--label=stand.source=")) for w in commands[i]) for i in builds):
        found.append(f"у docker buildx build нет --label stand.source=… — кандидата не узнать по образу {item2}")
    marks = [{w.partition("=")[2] if w.startswith("--label=") else w for w in commands[i]} for i in builds]
    if any(not any(w.startswith("dev-pipeline.image=") for w in words) for words in marks):
        found.append(f"у docker buildx build нет --label dev-pipeline.image=<номер проекта> — старый образ при уборке не узнать {item2}")
    if any(w.startswith("dev-pipeline.project=") for words in marks for w in words):
        found.append(f"подпись dev-pipeline.project на образе — её унаследует каждый контейнер, и у заказчика тоже; уберите {item2}")
    if not stands and "pack" not in calls:
        found.append("нет вызова candidate.py pack — не проверено, что в архиве те же образы (images.md → Hand-over, пункт 3)")
    return found


def check_candidate(root: Path, builds: list, stands: bool, out: list) -> None:
    """One build for the checks and the kit: the scripts, the build script and the two targets (images.md → The candidate)."""
    if not builds:
        return
    scripts = root / "scripts"
    if not (scripts / "candidate.py").is_file():
        out.append("scripts/candidate.py: нет — скопируйте из deploy-topology/scripts/ как есть (images.md → The candidate)")
    stamp = scripts / "image_source.py"
    if stamp.is_file() and not re.search(r"(?m)^def is_code\b", stamp.read_text(encoding="utf-8", errors="replace")):
        out.append("scripts/image_source.py: прежняя копия, без is_code — скопируйте заново из deploy-topology/scripts/ "
                   "(images.md → The candidate)")
    script = scripts / "build-images.sh"
    if script.is_file():
        out += [f"scripts/build-images.sh: {p}" for p in build_script_problems(script.read_text(encoding="utf-8", errors="replace"), stands)]
    else:
        out.append("scripts/build-images.sh: нет — образы для проверок собирает его режим candidate (images.md → Hand-over, пункт 2)")
    sample = "(compose-shape.md → Make/task-runner targets)"
    build = target(root, "build-candidate")
    if build is None:
        out.append(f"build-candidate: нет цели — она вызывает scripts/build-images.sh candidate {sample}")
    elif not any(subcommand(words, "build-images.sh").strip("\"'") == "candidate" for words in build):
        out.append(f"build-candidate: не вызывает scripts/build-images.sh candidate {sample}")
    up = target(root, "up-candidate")
    if up is None:
        out.append(f"up-candidate: нет цели — без неё проверки идут не на тех образах, что получит заказчик {sample}")
        return
    line = " ".join(w for words in up for w in words)
    ups = [words for words in up if compose_step(words, "up")]
    wrong = []
    if "IMAGE_TAG" not in line or not re.search(r"candidate\.py[\"']? tag\b", line):
        wrong.append("нет IMAGE_TAG из candidate.py tag")
    if not ups or any("--no-build" not in words for words in ups):
        wrong.append("нет --no-build")
    if not ups or any("--pull=never" not in words and "--pull never" not in " ".join(words) for words in ups):
        wrong.append("нет --pull never")
    if any("--build" in words for words in up):
        wrong.append("есть --build")
    if wrong:
        out.append(f"up-candidate: {', '.join(wrong)} — стенд поднимется не на проверяемой сборке {sample}")


LOCAL_BLOCK = re.compile(r"# ===== \.env\.(test|dev)\.local =====\s*$")


# compose reads these as a size, a duration, a number, yes or no, a folder: a made-up word there and it refuses the file
OF_KIND = re.compile(r"(?i)true|false|yes|no|\d+\.\d+|\d+[ \t]*(?:[kmgt]i?b?|b)|(?:\d+(?:h|ms|us|m|s))+|\.{0,2}/\S*")


def local_values(sample: str) -> dict[str, dict[str, str]]:
    """stand -> {key: a made-up value of the sample's kind} of the root .env.example: an address from 127.0.0.2 on, a port a
    number of its own, a value OF_KIND as it is, anything else a word no file holds. TEST_* are read by the tests on the machine,
    COMPOSE_* by compose itself, not by the stand."""
    out: dict[str, dict] = {}
    stand, number = "", 0
    for line in sample.splitlines():
        if line.startswith("# ====="):
            head = LOCAL_BLOCK.match(line)
            stand = head[1] if head else ""
        m = re.match(r"([A-Z][A-Z0-9_]*)=(.*)$", line)
        if not stand or not m or m[1].startswith(("TEST_", "COMPOSE_")):
            continue
        number += 1
        name, value = m[1], m[2].strip()
        if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", value) or name.endswith("_BIND"):
            made = f"127.0.0.{number + 1}"
        elif value.isdigit() or name.endswith("_PORT"):
            made = str(40000 + number)
        elif OF_KIND.fullmatch(value):
            made = value
        else:
            made = f"zz{number}zz"
        out.setdefault(stand, {})[name] = made
    return out


def not_reached(config: str, values: dict[str, str]) -> list[str]:
    """The keys whose made-up value is in no service of `docker compose config --format json`; one OF_KIND is written there in another
    way, so it is not asked about."""
    def strings(value):
        if isinstance(value, (dict, list)):
            for item in value.values() if isinstance(value, dict) else value:
                yield from strings(item)
        else:
            yield str(value)

    text = "\n".join(strings(json.loads(config).get("services") or {}))
    return [name for name, made in values.items() if not OF_KIND.fullmatch(made) and not re.search(rf"(?<!\d){re.escape(made)}(?!\d)", text)]


def check_local_values(root: Path, out: list) -> str:
    """Whether what a person writes into .env.<stand>.local reaches a service: compose reads a copy of the project with
    made-up files, the real ones are not opened. Returns the line to print when it could not look."""
    sample = root / ".env.example"
    values = local_values(sample.read_text(encoding="utf-8", errors="replace")) if sample.is_file() else {}
    stands = [s for s in ("test", "dev") if s in values and (root / f"docker-compose.{s}.yml").is_file()]
    if not stands:
        return ""
    skipped = "значения из .env.<стенд>.local не проверены: "
    if not shutil.which("docker"):
        return skipped + "Docker на этой машине нет — повторите там, где он есть"
    with tempfile.TemporaryDirectory(prefix="deploy-check-") as tmp:
        copy = Path(tmp)
        for item in root.iterdir():
            if item.is_dir():
                (copy / item.name).symlink_to(item)
            elif item.is_file() and not re.fullmatch(r"\.env(\..*)?\.local|\.env", item.name):
                shutil.copy(item, copy / item.name)
        for stand in stands:
            local = f".env.{stand}.local"
            (copy / local).write_text("".join(f"{k}={v}\n" for k, v in values[stand].items()), encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if k not in values[stand]}   # the shell would win over the file
            cmd = ["docker", "compose", "--env-file", local, "-f", f"docker-compose.{stand}.yml", "--profile", "*",
                   "config", "--format", "json"]
            try:
                run = subprocess.run(cmd, cwd=copy, env=env, capture_output=True, text=True, timeout=120)
            except (OSError, subprocess.TimeoutExpired) as err:
                return skipped + f"docker compose не запустился ({type(err).__name__})"
            if run.returncode and re.search(r"is not a docker command|unknown command|unknown (shorthand )?flag", run.stderr):
                return skipped + "здесь нет Docker Compose или он старый — повторите там, где он есть"
            if run.returncode:
                said = (run.stderr.strip().splitlines() or ["без сообщения"])[-1].replace(str(copy.resolve()), ".").replace(tmp, ".")
                out.append(f"docker-compose.{stand}.yml: docker compose config не читает файл с пробными значениями: {said[-300:]}")
                continue
            lost = not_reached(run.stdout, values[stand])
            if lost:
                out.append(f"docker-compose.{stand}.yml: значения {', '.join(lost)} из {local} не доходят ни до одной службы — нужен "
                           "env_file или ${…}; заданное в compose жёстко из .env.example уберите (compose-shape.md → What compose "
                           "sets and what `.local` holds)")
    return ""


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
        code, _commands = shell_script(build.read_text(encoding="utf-8", errors="replace"))
        lines = [l for l in code.splitlines() if l.strip()]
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
    check_candidate(root, builds, "--stands" in args, out)
    check_env_files(root, out)
    check_env(root, out)
    note = check_local_values(root, out)
    for line in out:
        print("✗", line)
    if note:
        print("—", note)
    print(f"deploy_check: сборок {len(set(builds))}, проблем {len(out)}")
    sys.exit(1 if out else 0)


if __name__ == "__main__":
    main()
