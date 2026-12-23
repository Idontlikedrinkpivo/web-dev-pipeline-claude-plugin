#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run on the built images what a platform team runs before accepting a service, so nothing new turns up there.

    python3 image_preflight.py contents <image>...
    python3 image_preflight.py stand [<project dir>] [--file docker-compose.test.yml] [--secret-free <image>]

  contents   needs no shell in the image: lists it with `docker export`. Checks the numeric non-root USER, the
             version in the environment, and that the app's own folders hold no compose file, .env*, Dockerfile,
             test, document, client source, key or working config (migrations are runtime and stay). In the static
             files of a client, no link to a public CDN. Nothing about a network built in: no 127.0.0.11 (Docker's
             DNS) in the image's environment or under /etc/nginx, no proxy_pass to a written address there.
  stand      brings the test compose file up as its own project, on free ports, so the stand that is up stays as it is —
             under UID 5000 (read-only root, no capabilities —
             as the file already says) and checks: every app service starts; with the database stopped, the backend
             neither exits nor is restarted by Docker, liveness is 200, readiness 503, a restarted backend stays up;
             the frontend starts with no backend and answers 404 on the service addresses (/metrics, /health/live,
             /actuator); probes and scrapes leave no line in the backend's log; /metrics is Prometheus
             text; `docker stop` ends each app service with code 0, and a request to the frontend begun before the stop
             still gets an answer. Takes the copy down at the end.
             The copy is named `<stand>-preflight-<6 hex>` and labelled dev-pipeline.project / .stage, so an interrupted
             run is found by the clean-up; nothing is built or pulled, and its images are compared with the running
             stand's. Refused before it starts, as the copy would write into the stand or take its place: an external or
             `name:`d volume or network, a writable bind mount, container_name, the host's or another container's network.
             --secret-free <image> also runs the image alone, APP_ENV=prod, no network. With every variable of
             deploy/prod.env.example filled with made-up values no refusal may name one; then with each
             `[required] [secret]` empty in turn it must exit non-zero and name that one — a refusal for another reason
             does not count. Neither the values nor the container's output is printed.

Exit 0 — clean; 1 — a line per problem; 2 — it could not run (no Docker, no compose file). Standard library only.
"""
from __future__ import annotations

import base64
import json
import os
import re
import secrets
import signal
import socket
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

FOREIGN_UID = "5000:5000"
DOCKER_DNS = "127.0.0.11"
SKIP_TREES = ("node_modules/", ".venv/", "site-packages/", "/python/")
FORBIDDEN = [
    (re.compile(r"(^|/)(docker-compose[^/]*|compose(\.[^/]*)?)\.ya?ml$"), "compose-файл"),
    (re.compile(r"(^|/)\.env(\.[^/]*)?$"), "файл переменных"),
    (re.compile(r"(^|/)Dockerfile[^/]*$|(^|/)\.dockerignore$"), "файл сборки"),
    (re.compile(r"(^|/)\.git(/|$)"), "папка .git"),
    (re.compile(r"\.(pem|key|crt|p12|pfx)$"), "ключ или сертификат"),
    (re.compile(r"(^|/)(tests?|__tests__)/|\.(test|spec)\.[cm]?[jt]sx?$|(^|/)test_[^/]*\.py$|_test\.go$"), "тест"),
    (re.compile(r"(^|/)config\.(ya?ml|json|toml)$"), "рабочий конфиг"),
    (re.compile(r"\.(tsx|jsx)$"), "исходник фронта"),
    (re.compile(r"\.go$|(^|/)go\.(mod|sum)$"), "исходник Go: образу нужен только собранный файл"),
    (re.compile(r"\.md$"), "документ"),
]
CDN = re.compile(r"https?://(fonts\.googleapis\.com|fonts\.gstatic\.com|cdnjs\.cloudflare\.com|cdn\.jsdelivr\.net|"
                 r"unpkg\.com|ajax\.googleapis\.com|code\.jquery\.com|cdn\.tailwindcss\.com)")
STATIC_DIRS = ("usr/share/nginx/html/", ".next/static/")
ENV_FILE = "deploy/prod.env.example"
PREFLIGHT_STAGE = "preflight"  # no stage of the chain runs under it: what is left of a copy is nobody's live stand
CLOSED_PATHS = ("/metrics", "/metrics/", "/health", "/health/live", "/actuator", "/actuator/health")  # the backend's, never the site's
SECRET_WAIT = 20  # seconds to refuse in; the run with every variable filled, the control, waits as long


def run(cmd: list[str], timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def own_path(name: str, workdir: str) -> bool:
    """A path the project put there, not the base image's."""
    if any(skip in f"/{name}" for skip in SKIP_TREES):
        return False
    if name.startswith("usr/share/nginx/html/"):
        return True
    return bool(workdir) and name.startswith(workdir + "/")


def check_image(image: str, out: list[str]) -> None:
    info = run(["docker", "image", "inspect", image])
    if info.returncode != 0:
        out.append(f"{image}: образа нет локально")
        return
    config = json.loads(info.stdout)[0]["Config"]
    user = (config.get("User") or "").split(":")[0]
    if not user.isdigit() or user == "0":
        out.append(f"{image}: USER «{user or 'нет'}» — нужен числовой uid, не 0")
    env = dict(e.split("=", 1) for e in config.get("Env") or [] if "=" in e)
    if env.get("APP_VERSION", "dev") == "dev" or env.get("CI_COMMIT_SHORT_SHA", "unknown") == "unknown":
        out.append(f"{image}: в окружении образа нет APP_VERSION и CI_COMMIT_SHORT_SHA — соберите через build-images.sh")
    for key, value in env.items():
        if DOCKER_DNS in value:
            out.append(f"{image}: {key}={value} — DNS Docker зашит в образ; в кластере его нет (images.md → Frontend image)")
    workdir = (config.get("WorkingDir") or "").strip("/")
    created = run(["docker", "create", *label_args(copy_labels(Path.cwd())), image])
    if created.returncode != 0:
        out.append(f"{image}: docker create не прошёл: {created.stderr.strip()[-160:]}")
        return
    cid = created.stdout.strip()
    try:
        with tempfile.TemporaryFile() as tmp:
            subprocess.run(["docker", "export", cid], stdout=tmp, check=True)
            tmp.seek(0)
            with tarfile.open(fileobj=tmp) as tar:
                for member in tar:
                    name = member.name.lstrip("./")
                    if member.isfile() and name.startswith("etc/nginx/"):
                        handle = tar.extractfile(member)
                        text = (handle.read() if handle else b"").decode("utf-8", "replace")
                        if DOCKER_DNS in text:
                            out.append(f"{image}: /{name} — литерал {DOCKER_DNS}: DNS Docker зашит в образ")
                        for addr in re.findall(r"(?m)^\s*proxy_pass\s+([^;\s$][^;\s]*)", text):
                            out.append(f"{image}: /{name} — proxy_pass {addr}: адрес бэкенда зашит в образ")
                    if not member.isfile() or not own_path(name, workdir):
                        continue
                    relative = name[len(workdir) + 1:] if workdir and name.startswith(workdir + "/") else name
                    if relative.startswith("documentation/") and not relative.startswith("documentation/db/migrations/"):
                        out.append(f"{image}: /{name} — документация в образе")
                        continue
                    for pattern, what in FORBIDDEN:
                        if pattern.search(relative):
                            out.append(f"{image}: /{name} — {what} в образе")
                            break
                    if any(d in name for d in STATIC_DIRS) and name.endswith((".html", ".js", ".mjs", ".css")):
                        handle = tar.extractfile(member)
                        found = CDN.search((handle.read() if handle else b"").decode("utf-8", "replace"))
                        if found:
                            out.append(f"{image}: /{name} грузит {found.group(1)} — в закрытом контуре CDN недоступен")
    finally:
        run(["docker", "rm", "-f", "-v", cid])


def get(url: str, timeout: float = 4) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as answer:
            return answer.status, answer.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace")
    except OSError:
        return 0, ""


def wait_for(url: str, status: int, seconds: int = 40) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if get(url)[0] == status:
            return True
        time.sleep(1)
    return False


def answer_while_stopping(port: int, stop, closed_in: float = 5) -> int:
    """The status given to a request that had begun before `stop`; 0 — it was cut off. The body is held half sent until the
    server takes no new connections, so the application needs no slow address; any status counts, a 502 too."""
    body = b'{"preflight": "stop"}'
    head = ("POST /api/preflight-stop HTTP/1.1\r\nHost: localhost\r\nContent-Type: application/json\r\n"
            f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n").encode()
    stopping = threading.Thread(target=stop)
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=15) as client:
            client.sendall(head + body[:10])
            time.sleep(0.5)  # the server has read the half: the request is in progress
            stopping.start()
            end = time.monotonic() + closed_in  # below Docker's 10 s, after which it kills the container
            while time.monotonic() < end and get(f"http://127.0.0.1:{port}/", 1)[0]:
                time.sleep(0.2)
            client.sendall(body[10:])
            reply = b""
            while b"\r\n" not in reply:
                part = client.recv(4096)
                if not part:
                    break
                reply += part
        status = re.match(rb"HTTP/1\.[01] (\d{3})\b", reply)
        return int(status.group(1)) if status else 0
    except OSError:
        return 0
    finally:
        if stopping.ident is None:
            stop()
        else:
            stopping.join()


class Stand:
    def __init__(self, root: Path, file: str) -> None:
        self.root, self.file = root, file
        self.project: str | None = None  # unset: the stand's own name, as the compose file gives it
        self.override: Path | None = None

    def compose(self, *args: str, timeout: int = 600) -> subprocess.CompletedProcess:
        cmd = ["docker", "compose", "--project-directory", str(self.root)]
        if self.project:
            cmd += ["-p", self.project]
        # The stand's own .local file, as `make up-test` passes it (docker-compose.test.yml -> .env.test.local).
        stand_env = re.match(r"docker-compose\.([a-z]+)\.ya?ml$", Path(self.file).name)
        if stand_env and (self.root / f".env.{stand_env.group(1)}.local").is_file():
            cmd += ["--env-file", str(self.root / f".env.{stand_env.group(1)}.local")]
        cmd += ["-f", str(self.root / self.file)]  # -f is read from the current folder, --project-directory aside
        if self.override:
            cmd += ["-f", str(self.override)]
        return run(cmd + list(args), timeout=timeout)

    def url(self, service: str, target: int, path: str) -> str | None:
        port = self.compose("port", service, str(target))
        if port.returncode != 0 or ":" not in port.stdout:
            return None
        return f"http://127.0.0.1:{port.stdout.strip().rsplit(':', 1)[1]}{path}"

    def container(self, service: str) -> str:
        return self.compose("ps", "-aq", service).stdout.strip().split("\n")[0]

    def running(self, service: str) -> bool:
        return run(["docker", "inspect", "--format", "{{.State.Running}}", self.container(service)]).stdout.strip() == "true"


def restart_count(stand: Stand, service: str) -> str:
    """How many times Docker's restart policy has brought the service back."""
    return run(["docker", "inspect", "--format", "{{.RestartCount}}", stand.container(service)]).stdout.strip()


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def copy_name(stand_project: str) -> str:
    """`<the stand's name>-preflight-<6 hex>`: new each time, and by its start the clean-up (leftovers.py) knows a volume
    an interrupted run left."""
    base = re.sub(r"-(?:test|dev|demo|prod|e2e|live|local)$", "", stand_project)
    return f"{base}-preflight-{secrets.token_hex(3)}"


def copy_labels(root: Path) -> dict:
    return {"dev-pipeline.project": str(root), "dev-pipeline.stage": PREFLIGHT_STAGE}


def label_args(labels: dict) -> list[str]:
    return [word for key, value in labels.items() for word in ("--label", f"{key}={value}")]


def override_text(services: dict, apps: list[str], labels: dict | None = None, images: dict | None = None,
                  volumes: tuple = (), networks: tuple = ()) -> str:
    """The copy's differences from the stand's file: the foreign UID for the app's containers, a free host port for every
    published one — the stand itself holds the ports the file names (`!override`: compose 2.24.4 or newer), the stand's
    image where the file names none (compose would call it after the copy), the labels of the clean-up, merged with the
    file's own."""
    marks = ["    labels:"] + [f"      {json.dumps(key)}: {json.dumps(value.replace('$', '$$'), ensure_ascii=False)}"
                               for key, value in labels.items()] if labels else []
    lines, used = ["services:"], set()
    for name, service in services.items():
        ports = []
        for entry in service.get("ports") or []:
            port = free_port()
            while port in used:
                port = free_port()
            used.add(port)
            ports.append(f'"127.0.0.1:{port}:{entry["target"]}"')
        own = ([f'    user: "{FOREIGN_UID}"'] if name in apps else []) + (
            [f"    image: {json.dumps(images[name])}"] if images and name in images else []) + (
            [f"    ports: !override [{', '.join(ports)}]"] if ports else []) + marks
        if own:
            lines += [f"  {name}:", *own]
    for group, keys in (("volumes", volumes), ("networks", networks)):
        if marks and keys:
            lines.append(f"{group}:")
            for key in keys:
                lines += [f"  {key}:", *marks]
    return "\n".join(lines) + "\n"


def isolation_problems(config: dict) -> list[str]:
    """Why a copy of this file would not be a separate stand. `config` is resolved under the copy's random name, so a
    volume or network whose name does not carry it has a name of its own — the same one for every copy."""
    found, project = [], config["name"]
    groups = (("volumes", "том", "писала бы в данные стенда"), ("networks", "сеть", "вошла бы в чужую сеть"))
    for group, what, harm in groups:
        for key, settings in (config.get(group) or {}).items():
            settings = settings or {}
            device = (settings.get("driver_opts") or {}).get("device")
            if settings.get("external") or project not in settings.get("name", f"{project}_{key}"):
                found.append(f"{what} {key}: внешний или со своим `name:` — копия {harm}; уберите `external` и `name`")
            elif group == "volumes" and device and settings["driver_opts"].get("type") != "tmpfs":
                found.append(f"том {key}: лежит в {device} — копия писала бы в данные стенда; нужен обычный том")
    for name, service in config["services"].items():
        if service.get("container_name"):
            found.append(f"{name}: container_name «{service['container_name']}» — копия столкнётся со стендом; уберите")
        foreign = [v for v in service.get("volumes_from") or [] if str(v).startswith("container:")]
        if str(service.get("network_mode")).startswith(("host", "container:")) or service.get("external_links") or foreign:
            found.append(f"{name}: network_mode, external_links или volumes_from выводят копию за пределы её сети и томов")
        for mount in service.get("volumes") or []:
            if mount.get("type") == "bind" and not mount.get("read_only"):
                found.append(f"{name}: {mount.get('source')} смонтирован на запись — копия писала бы туда же, куда и стенд; "
                             "данные держите в томе, а что сервис только читает, монтируйте с :ro")
    return found


def stand_images(root: Path, file: str, project: str, services: dict) -> dict:
    """{service: (image ID, image name)} of the stand this very file brought up; empty when none of it runs."""
    wanted, found, running = os.path.realpath(root / file), {}, False
    for name in services:
        listed = run(["docker", "ps", "-aq", "--filter", f"label=com.docker.compose.project={project}",
                      "--filter", f"label=com.docker.compose.service={name}",
                      "--filter", "label=com.docker.compose.oneoff=False"]).stdout.split()
        for cid in listed:
            info = json.loads(run(["docker", "inspect", cid]).stdout)[0]
            files = (info["Config"].get("Labels") or {}).get("com.docker.compose.project.config_files", "")
            if wanted in [os.path.realpath(each) for each in files.split(",") if each]:
                found[name] = (info["Image"], info["Config"]["Image"])
                running = running or info["State"]["Running"]
    return found if running else {}


def compare_images(stand: Stand, running: dict, apps: list[str], out: list[str]) -> None:
    """The copy must have checked what the stand runs, not what a later build left under the same tag."""
    if not running:
        print(f"  стенд из {stand.file} не поднят — сверить образы копии не с чем: проверены те, что есть локально")
        return
    other = [name for name, (image, _) in running.items()
             if run(["docker", "inspect", "--format", "{{.Image}}", stand.container(name)]).stdout.strip() != image]
    out.extend(f"копия проверила не тот образ: {name} — у работающего стенда другой (пересобран после `make up-test`?); "
               "поднимите стенд заново и повторите" for name in other)
    if not other:
        print(f"  образы копии те же, что у работающего стенда: {', '.join(running)}")
    absent = [name for name in apps if name not in running]
    if absent:
        print(f"  на стенде нет контейнеров сервисов {', '.join(absent)} — их образы не сверены")


def up_problem(error: str) -> str:
    """Why the copy did not come up: a busy port is the machine's, anything else is first suspected of the foreign UID."""
    tail = error.strip()[-300:]
    if re.search(r"port is already allocated|address already in use|ports are not available", error, re.I):
        return ("порт занят: копия стенда не поднялась, образ тут ни при чём — обновите Docker Compose до 2.24.4 или новее "
                f"(старый не даёт копии свои порты) и повторите: {tail}")
    return f"чужой UID: стенд под {FOREIGN_UID} не поднялся: {tail}"


def first_target(service: dict) -> int | None:
    ports = service.get("ports") or []
    return int(ports[0]["target"]) if ports else None


def check_stand(root: Path, file: str, secret_free: str | None, out: list[str]) -> None:
    stand = Stand(root, file)
    config = stand.compose("config", "--format", "json")
    if config.returncode != 0:
        out.append(f"{file}: compose не читается: {config.stderr.strip()[-200:]}")
        return
    stand_project = json.loads(config.stdout)["name"]
    stand.project = copy_name(stand_project)
    check_copy(stand, stand_project, out)
    if secret_free:
        check_no_secrets(secret_free, root, stand.project, out)


def check_copy(stand: Stand, stand_project: str, out: list[str]) -> None:
    resolved = stand.compose("config", "--format", "json")  # again, under the copy's name
    if resolved.returncode != 0:
        out.append(f"{stand.file}: compose не читается: {resolved.stderr.strip()[-200:]}")
        return
    config = json.loads(resolved.stdout)
    services = config["services"]
    apps = [name for name, svc in services.items() if svc.get("build")]
    stores = [name for name, svc in services.items()
              if not svc.get("build") and re.search(r"postgres|mysql|mariadb", str(svc.get("image")), re.I)]
    if not apps:
        out.append(f"{stand.file}: нет сервисов с build — проверять нечего")
        return
    shared = isolation_problems(config)
    if shared:
        out.extend(f"{stand.file}: {line}" for line in shared)
        return
    running = stand_images(stand.root, stand.file, stand_project, services)
    images = {name: running[name][1] if name in running else f"{stand_project}-{name}"
              for name in apps if not services[name].get("image")}
    missing = [(name, ref) for name, ref in ((n, images.get(n) or s.get("image")) for n, s in services.items())
               if run(["docker", "image", "inspect", ref]).returncode != 0]
    if missing:
        out.extend(f"нет образа {ref} (сервис {name}) — копия ничего не собирает и не скачивает: поднимите стенд "
                   "`make up-test` и повторите" for name, ref in missing)
        return
    with tempfile.NamedTemporaryFile("w", suffix=".yml", encoding="utf-8", delete=False) as handle:
        handle.write(override_text(services, apps, copy_labels(stand.root), images,
                                   tuple(config.get("volumes") or {}), tuple(config.get("networks") or {})))
    stand.override = Path(handle.name)
    try:
        up = stand.compose("up", "-d", "--wait", "--no-build", "--pull", "never", timeout=1200)
        if up.returncode != 0:
            out.append(up_problem(up.stderr))
            return
        print(f"  стенд поднят под UID {FOREIGN_UID}: {', '.join(apps)}")
        compare_images(stand, running, apps, out)
        backend, frontend = services.get("backend"), services.get("frontend")
        target = first_target(backend) if backend else None
        base = stand.url("backend", target, "") if target else None
        if base:
            check_backend(stand, base, stores, out)
        else:
            print("  backend без опубликованного порта — проверки живости и логов пропущены")
        if frontend and backend:
            check_frontend(stand, first_target(frontend), out)
            if base:  # started again a moment ago: the stop below is judged only once it listens for the signal
                wait_for(base + "/health/live", 200)
        for name in sorted(apps, key=lambda each: each != "frontend"):  # the frontend while it has a backend to ask
            if name == "migrate":
                continue
            entry = stand.url(name, first_target(services[name]) or 0, "") if name == "frontend" else None
            if entry and get(entry + "/")[0]:
                if not answer_while_stopping(int(entry.rsplit(":", 1)[1]), lambda: stand.compose("stop", "frontend")):
                    out.append("остановка: frontend оборвал запрос, начатый до неё, — у пользователя пропадёт загрузка или "
                               "сохранение. Для nginx в Dockerfile фронта нужна строка STOPSIGNAL SIGQUIT, а в настройке — "
                               "worker_shutdown_timeout 25s (images.md → Frontend image); исправьте, поднимите стенд заново "
                               "(make up-test) и повторите")
            else:
                if name == "frontend":
                    print("  frontend не отвечает на опубликованном порту — ответ на запрос, начатый до остановки, не проверен")
                stand.compose("stop", name)
            code = run(["docker", "inspect", "--format", "{{.State.ExitCode}}", stand.container(name)]).stdout.strip()
            if code != "0":
                out.append(f"остановка: {name} завершился с кодом {code}, нужен 0")
    finally:
        down = stand.compose("down", "-v", "--remove-orphans")
        stand.override.unlink(missing_ok=True)
        if down.returncode != 0:
            out.append(f"копия не убрана: docker compose -p {stand.project} down -v — {down.stderr.strip()[-160:]}")


def check_backend(stand: Stand, base: str, stores: list[str], out: list[str]) -> None:
    if not wait_for(base + "/health/ready", 200):
        out.append("готовность: /health/ready не ответил 200 на поднятом стенде")
    status, body = get(base + "/metrics")
    if status != 200 or "# TYPE" not in body:
        out.append(f"метрики: /metrics ответил {status}, нет формата Prometheus")
    elif "app_build_info" not in body:
        out.append("метрики: нет app_build_info — версия сборки не видна")
    since = str(int(time.time()))
    for path in ("/health/live", "/health/ready", "/metrics"):
        for _ in range(3):
            get(base + path)
    time.sleep(1)
    logs = stand.compose("logs", "--no-color", "--no-log-prefix", "--since", since, "backend").stdout
    noisy = [line for line in logs.splitlines() if re.search(r"/health/(live|ready)|/metrics", line)]
    if noisy:
        out.append(f"шум проб: успешные обращения к служебным путям попали в лог ({len(noisy)} строк): {noisy[0][:120]}")
    if not stores:
        print("  нет базы в compose — проверка без базы пропущена")
        return
    get(base + "/health/ready")  # leaves a connection idle in the pool, for the stop to break
    before = restart_count(stand, "backend")
    stand.compose("stop", *stores)
    if not wait_for(base + "/health/ready", 503, 20):
        out.append("без базы: /health/ready не ответил 503")
    if get(base + "/health/live")[0] != 200:
        out.append("без базы: /health/live не 200 — сбой базы будет перезапускать поды по кругу")
    # Read before the manual restart below: it starts Docker's count again, and the stand hides the crash.
    if restart_count(stand, "backend") != before or not stand.running("backend"):
        out.append("без базы: backend упал вместе с соединением — обрыв соединения с базой не обработан "
                   "(у пула pg нужен обработчик error)")
    stand.compose("restart", "backend")
    time.sleep(5)
    if not stand.running("backend") or not wait_for(base + "/health/live", 200, 20):
        out.append("без базы: перезапущенный backend упал — нужна повторная попытка и готовность 503")
    stand.compose("start", *stores)
    if not wait_for(base + "/health/ready", 200, 40):
        out.append("база вернулась, а /health/ready не вернулся к 200")


def check_frontend(stand: Stand, target: int | None, out: list[str]) -> None:
    stand.compose("stop", "backend")
    stand.compose("restart", "frontend")
    time.sleep(4)
    if not stand.running("frontend"):
        logs = stand.compose("logs", "--no-color", "--tail", "3", "frontend").stdout.strip()[-200:]
        out.append(f"фронт без бэкенда не стартует — адрес ищется один раз при старте: {logs}")
    url = stand.url("frontend", target, "") if target else None
    if url:
        if not wait_for(url + "/", 200, 15):
            out.append("фронт без бэкенда: главная страница не отвечает 200")
        else:
            check_closed(url, stand.compose("exec", "-T", "frontend", "nginx", "-v").returncode == 0, out)
    stand.compose("start", "backend")


def check_closed(url: str, nginx: bool, out: list[str]) -> None:
    """The backend's service addresses are closed at the entry: the site's page with a 200 there reads as a live service. A frontend
    without nginx (Next.js on Node) has a health address of its own: of it only the metrics are asked."""
    answers = {path: get(url + path) for path in CLOSED_PATHS}
    if "# TYPE" in answers["/metrics"][1]:
        out.append("метрики доступны через вход: /metrics фронта отдаёт Prometheus — закройте его" +
                   (" (location = /metrics { return 404; }) в nginx/templates/default.conf.template" if nginx else ""))
        del answers["/metrics"]
    opened = [f"{path} → {status}" for path, (status, _) in answers.items() if status != 404]
    if opened and nginx:
        out.append(f"служебные адреса фронта отвечают не 404: {', '.join(opened)} — мониторинг и сканеры примут страницу "
                   "сайта за ответ сервиса; добавьте в nginx/templates/default.conf.template location с return 404 для "
                   "/metrics, /health и /actuator из образца плагина (deploy-topology → assets/nginx), пересоберите образ")


def env_variables(text: str) -> list[dict]:
    """The backend's variables of the kit file, in its order; a commented-out line declares its variable too. The
    frontend's block is nginx's: the backend does not read it."""
    found: dict = {}
    block, marks = "", ""
    for raw in text.splitlines():
        line = raw.strip()
        head = re.match(r"#\s*=====\s*(.*?)\s*=====$", line)
        pair = re.match(r"([A-Za-z_]\w*)=(.*)$", line) or re.match(r"#\s*([A-Z_][A-Z0-9_]*)=(<.*>|\S*)$", line)
        if head:
            block, marks = head.group(1), ""
        elif pair:
            live = not line.startswith("#")
            name, value = pair.group(1), pair.group(2).strip().strip("\"'")
            if block != "frontend" and (live or name not in found):
                found[name] = {"name": name, "value": value, "purpose": marks,
                               "required": "[required]" in marks, "secret": "[secret]" in marks}
            marks = "" if live else marks
        elif line.startswith("#"):
            marks += " " + line.lstrip("# ")
        else:
            marks = ""
    return list(found.values())


URL_SHAPES = (  # a connection string by the store its name tells, for a URL variable with no shape in the file
    (r"REDIS", "redis://:{}@redis.invalid:6379/0"),
    (r"AMQP|RABBIT", "amqp://app:{}@mq.invalid:5672/"),
    (r"MONGO", "mongodb://app:{}@db.invalid:27017/app"),
    (r"MYSQL", "mysql://app:{}@db.invalid:3306/app"),
    (r"DATABASE|POSTGRES|(^|_)DB_", "postgresql://app:{}@db.invalid:5432/app"),
)
NAMED_VALUES = (  # what a variable's name says its value looks like; the first that fits
    (r"(^|_)(URL|URI|ENDPOINT|DSN|WEBHOOK|ORIGIN)S?(_|$)", "https://app.example.com"),
    (r"(TIMEOUT|WORKERS|RETRIES|INTERVAL|_(SEC|SECONDS|MS|MB|SIZE|COUNT|LIMIT|TTL|DAYS|HOURS|MINUTES))$", "10"),
    (r"(^|_)PORT$", "8080"),
    (r"(^|_)(HOST|SERVER)$", "db.invalid"),
    (r"CIDR|PROXIES|SUBNET", "10.0.0.0/8"),
    (r"_ENABLED?$|^ENABLE_|_SSL$|_TLS$|DEBUG$", "false"),
)


def fake_part(word: str) -> str:
    """One `<…>` of a value's shape."""
    word = word.lower()
    if re.search(r"парол|секрет|ключ|токен|password|secret|key|token", word):
        return secrets.token_hex(32)
    if re.search(r"порт|port", word):
        return "5432"
    return "db.invalid" if re.search(r"хост|адрес|сервер|host", word) else "app"


def fake_value(name: str, value: str, purpose: str) -> str:
    """A made-up value that looks right. What the file states (the schema's default) stays; `<…>` and an empty value are
    filled, by the shape given or else by the name and the description."""
    if value and "<" not in value:
        return value
    if value and not re.fullmatch(r"<[^<>]*>", value):  # postgresql://<пользователь>:<пароль>@<хост>…
        return re.sub(r"<([^<>]*)>", lambda part: fake_part(part.group(1)), value)
    upper, hint = name.upper(), f"{purpose} {value}".lower()
    if "fernet" in hint or "FERNET" in upper:
        return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
    if "base64" in hint:
        return base64.b64encode(secrets.token_bytes(32)).decode()
    if re.search(r"\bhex\b", hint):
        return secrets.token_hex(32)
    if re.search(r"EMAIL|MAIL_FROM|SENDER", upper) and not re.search(r"URL|TOKEN|KEY|PASSWORD|SECRET", upper):
        return "admin@example.com"
    if re.search(r"URL|URI|DSN", upper):
        for kind, scheme in URL_SHAPES:
            if re.search(kind, upper):
                return scheme.format(secrets.token_hex(16))
    for kind, made in NAMED_VALUES:
        if re.search(kind, upper):
            return made
    if re.search(r"SECRET|TOKEN|KEY|PASSWORD|PASSWD|SALT|PEPPER", upper):
        return secrets.token_hex(32)
    return "app-" + secrets.token_hex(4)


def named(text: str, names: list[str]) -> list[str]:
    """The variables the text names. pydantic prints a field in lower case, so a name with `_` is found in any case; a
    one-word name only as written — «debug» or «port» are ordinary words of a log."""
    return [n for n in names if re.search(rf"(?<![A-Za-z0-9_]){n}(?![A-Za-z0-9_])", text, re.I if "_" in n else 0)]


def refusal_run(image: str, env: dict, name: str, labels: dict) -> tuple[dict | None, str]:
    """The image's container with these variables and no network: (its State, its output) once it has exited or
    SECRET_WAIT seconds have passed; (None, docker's error) when it did not start."""
    cmd = ["docker", "run", "-d", "--name", name, "--network", "none", "--user", FOREIGN_UID, "--read-only", "--tmpfs",
           "/tmp", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", *label_args(labels)]
    for key, value in env.items():
        cmd += ["-e", f"{key}={value}"]
    try:
        started = run(cmd + [image])
        if started.returncode != 0:
            return None, started.stderr.strip()[-160:]
        end = time.monotonic() + SECRET_WAIT
        while True:
            state = json.loads(run(["docker", "inspect", name]).stdout)[0]["State"]
            if not state["Running"] or time.monotonic() >= end:
                break
            time.sleep(0.5)
        logs = run(["docker", "logs", name])
        return state, logs.stdout + logs.stderr
    finally:
        run(["docker", "rm", "-f", "-v", name])


def secret_problem(state: dict | None, text: str, secret: str, names: list[str], rejected: list[str]) -> str:
    """What is wrong with the start that had only `secret` empty; "" when it refused and named it."""
    if state is None:
        return f"— контейнер не запущен: {text}"
    if state["Running"]:
        return f"продолжает работать {SECRET_WAIT} с — должен отказать и назвать переменную"
    if state["ExitCode"] == 0:
        return "завершился с кодом 0 — отказ должен быть ненулевым"
    seen = named(text, names)
    if secret in seen:
        return ""
    others = [name for name in seen if name not in rejected]
    if others:
        return f"отказал, но назвал {', '.join(others)}, а не её"
    if seen:
        return "отказал из-за значений, что не удалось подобрать, — не проверено"
    if not text.strip():
        return "завершился без сообщения — назовите переменную"
    return "отказал, не назвав её: причина отказа другая или имя не названо"


def check_no_secrets(image: str, root: Path, prefix: str, out: list[str]) -> None:
    """A prod start must refuse without each required secret, by its name. First everything is filled with made-up values
    and no refusal may name a variable — the control, without which any crash would pass for the right refusal. Then one
    start per `[required] [secret]` with only that one empty."""
    path = root / ENV_FILE
    if not path.is_file():
        out.append(f"без секретов: нет {ENV_FILE} — проверить отказ нечем: соберите файл генератором проекта (env:doc)")
        return
    variables = env_variables(path.read_text(encoding="utf-8"))
    required = [v["name"] for v in variables if v["required"] and v["secret"]]
    if not required:
        print(f"  без секретов: в {ENV_FILE} нет обязательных секретов — проверять нечего")
        return
    names = [v["name"] for v in variables]
    optional = [v["name"] for v in variables if not v["required"]]
    env = {v["name"]: fake_value(v["name"], v["value"], v["purpose"]) for v in variables}
    env["APP_ENV"] = "prod"

    def start(values: dict) -> tuple[dict | None, str]:
        return refusal_run(image, values, f"{prefix}-secret-{secrets.token_hex(3)}", copy_labels(root))

    while True:
        state, text = start(env)
        if state is None:
            out.append(f"без секретов: контейнер {image} не запущен: {text}")
            return
        rejected = named(text, names) if not state["Running"] and state["ExitCode"] != 0 else []
        guessed = [name for name in rejected if name in optional and env[name]]
        if not guessed:
            break
        env.update(dict.fromkeys(guessed, ""))  # unset is allowed for them: a rejected guess proves nothing
    for name in rejected:
        out.append(f"без секретов: не смог подобрать значение для {name} — {image} называет её и при заполненных "
                   "переменных; проверьте вручную")
    proven = []
    for secret in (name for name in required if name not in rejected):
        state, text = start({**env, secret: ""})
        problem = secret_problem(state, text, secret, names, rejected)
        if problem:
            out.append(f"без секретов: {image} с пустой {secret} {problem}")
        else:
            proven.append(secret)
    if proven:
        print(f"  без секретов: {image} отказывается стартовать и называет переменную, когда пуста: {', '.join(proven)}")


def stand_args(rest: list[str]) -> tuple[str, str, str | None] | None:
    """(the project's folder, --file, --secret-free); None when an option has no value. An option's value is never the
    folder, although an image may be named like one (`backend`)."""
    options: dict = {"--file": "docker-compose.test.yml", "--secret-free": None}
    folders = []
    words = iter(rest)
    for word in words:
        if word in options:
            options[word] = next(words, None)
            if options[word] is None:
                return None
        elif not word.startswith("--"):
            folders.append(word)
    return (folders[0] if folders else "."), options["--file"], options["--secret-free"]


def main() -> int:
    # stopped from outside — a caller's time limit sends SIGTERM: an exit, so that the copy of the stand is still taken down
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    args = sys.argv[1:]
    if not args or args[0] not in ("contents", "stand"):
        print(__doc__)
        return 2
    if run(["docker", "version"]).returncode != 0:
        print("docker недоступен: проверка образа не выполнена")
        return 2
    out: list[str] = []
    if args[0] == "contents":
        images = [a for a in args[1:] if not a.startswith("--")]
        for image in images:
            check_image(image, out)
        title = f"образов {len(images)}"
    else:
        parsed = stand_args(args[1:])
        if parsed is None:
            print(__doc__)
            return 2
        folder, file, secret_free = parsed
        root = Path(folder).resolve()
        if not (root / file).exists():
            print(f"{root / file}: файла нет")
            return 2
        check_stand(root, file, secret_free, out)
        title = "стенд"
    for line in out:
        print("✗", line)
    print(f"image_preflight: {title}, проблем {len(out)}")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
