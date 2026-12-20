#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Were the running stand's images built from the files that are here now? Copied into a project's scripts/.

    python3 scripts/image_source.py stamp [--file docker-compose.test.yml]   # prints the stamp; up-test puts it into the images
    python3 scripts/image_source.py check [--file docker-compose.test.yml]   # compares; the verify skill's doctor runs it

The stamp is a hash of what Docker builds the images from. Which files those are is read from where Docker reads it: the
`build:` of each service (docker compose config), its Dockerfile, its context without what .dockerignore hides. So a
commit that touches only documents changes nothing, an uncommitted edit of the code does, and committing what was built
does not ask for a rebuild. Dates and commits are not compared: a rebuild from the cache keeps the image's old date, and
an image from another machine may name a commit this history lacks.

Files git ignores are left out (build output, test caches: they change at every run), so a git-ignored file that an image
does copy is not noticed. The stamp travels as the label LABEL, filled from IMAGE_SOURCE by the compose file.

check reads the label of the running containers. Exit 0: every image matches; 1: the line says why not and what to do;
2: it could not run (no Docker, no compose file, no `build:`). Standard library only, changes nothing.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

LABEL = "stand.source"
REBUILD = "пересоберите: make up-test"


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as err:
        return subprocess.CompletedProcess(cmd, 127, "", f"{cmd[0]}: {err}")


def compose(root: Path, file: str, *args: str) -> subprocess.CompletedProcess:
    cmd = ["docker", "compose"]
    stand = re.match(r"docker-compose\.([a-z]+)\.ya?ml$", Path(file).name)
    if stand and (root / f".env.{stand.group(1)}.local").is_file():   # the same file make up-<stand> passes
        cmd += ["--env-file", f".env.{stand.group(1)}.local"]
    return run([*cmd, "-f", file, *args], root)


def pattern(text: str) -> re.Pattern:
    """One .dockerignore pattern as a regular expression over a path relative to the context."""
    out, i = "", 0
    while i < len(text):
        if text.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif text.startswith("**", i):
            out, i = out + ".*", i + 2
        elif text[i] == "[" and "]" in text[i + 1:]:
            end = text.index("]", i + 1)
            out, i = out + text[i:end + 1], end + 1
        else:
            out += {"*": "[^/]*", "?": "[^/]"}.get(text[i], re.escape(text[i]))
            i += 1
    return re.compile(out)


def ignore_rules(context: Path, dockerfile: Path) -> list[tuple[bool, re.Pattern]]:
    """(hides?, pattern) in order; <Dockerfile>.dockerignore beside the Dockerfile wins over the context's, as in Docker."""
    own = dockerfile.with_name(dockerfile.name + ".dockerignore")
    source = own if own.is_file() else context / ".dockerignore"
    rules = []
    for line in source.read_text(encoding="utf-8").splitlines() if source.is_file() else []:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        text = os.path.normpath(line.lstrip("!").strip()).lstrip("/")
        if text not in ("", "."):
            rules.append((not line.startswith("!"), pattern(text)))
    return rules


def hidden(path: str, rules: list[tuple[bool, re.Pattern]]) -> bool:
    """The last rule that matches the path or a folder above it decides."""
    parts = path.split("/")
    names = ["/".join(parts[:n]) for n in range(1, len(parts) + 1)]
    result = False
    for hides, rx in rules:
        if hides != result and any(rx.fullmatch(name) for name in names):
            result = hides
    return result


def context_files(context: Path, dockerfile: Path) -> list[str]:
    listed = run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], context)
    if listed.returncode == 0:
        names = {n for n in listed.stdout.split("\0") if n}
    else:   # not a git checkout: all that Docker would send
        names = {p.relative_to(context).as_posix() for p in context.rglob("*") if p.is_symlink() or p.is_file()}
    rules = ignore_rules(context, dockerfile)
    return sorted(n for n in names if not hidden(n, rules) and ((context / n).is_symlink() or (context / n).is_file()))


def content(path: Path) -> bytes:
    if path.is_symlink():
        return b"link " + os.readlink(path).encode()
    return (b"x " if os.access(path, os.X_OK) else b"- ") + hashlib.sha256(path.read_bytes()).digest()


def sources(root: Path, config: dict) -> list[tuple[str, str, Path, Path]]:
    """(context's name, the other build keys, context, Dockerfile) of each different build in the compose file."""
    builds = {}
    for service in config.get("services", {}).values():
        build = service.get("build")
        if build:
            build = {k: v for k, v in ({"context": build} if isinstance(build, str) else build).items() if k != "labels"}
            context = (root / build.pop("context", ".")).resolve()
            rest = json.dumps(build, sort_keys=True, ensure_ascii=False)   # target, arguments: they change the image too
            builds[os.path.relpath(context, root.resolve()), rest] = (context, context / build.get("dockerfile", "Dockerfile"))
    return [(*key, *paths) for key, paths in sorted(builds.items())]


def stamp(root: Path, config: dict) -> str:
    """The hash of everything the compose file's images are built from; "" when it builds none."""
    builds, total = sources(root, config), hashlib.sha256()
    for name, rest, context, dockerfile in builds:
        total.update(f"{name}\0{rest}\0".encode())
        total.update(content(dockerfile) if dockerfile.is_file() else rest.encode())
        for file in context_files(context, dockerfile):
            total.update(file.encode() + b"\0" + content(context / file))
    return total.hexdigest()[:16] if builds else ""


def newest(root: Path, config: dict) -> str:
    """The file edited last among those the images are built from: usually the one that made the stamp differ."""
    files = [f for _, _, context, dockerfile in sources(root, config)
             for f in (dockerfile, *(context / n for n in context_files(context, dockerfile))) if f.exists()]
    return os.path.relpath(max(files, key=lambda f: f.stat().st_mtime), root.resolve()) if files else ""


def verdict(now: str, running: dict[str, str], last: str = "") -> tuple[bool, str]:
    """(matches?, the line) for {service: its container's label}."""
    if not running:
        return False, "контейнеров с нашими образами нет — поднимите стенд: make up-test"
    bare = sorted(s for s, label in running.items() if not label)
    if bare:
        return False, (f"{', '.join(bare)}: в образе нет отметки, из чего он собран (собран до её появления, на другой машине или не через "
                       f"make up-test) — сказать, тот ли это код, нельзя; {REBUILD}")
    old = sorted(s for s, label in running.items() if label != now)
    if old:
        return False, (f"{', '.join(old)}: файлы, из которых собирается образ, изменились после сборки — стенд работает на прежних"
                       + (f" (последним менялся {last})" if last else "") + f"; {REBUILD}")
    return True, f"{', '.join(sorted(running))}: собраны из текущих файлов ({now})"


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0] not in ("stamp", "check"):
        print(__doc__)
        return 2
    file = args[args.index("--file") + 1] if "--file" in args else "docker-compose.test.yml"
    root = Path.cwd()
    if not (root / file).is_file():
        print(f"image_source: {file} здесь нет — запускать из корня проекта", file=sys.stderr)
        return 2
    read = compose(root, file, "config", "--format", "json")
    if read.returncode:
        print(f"image_source: {file} не читается: {read.stderr.strip()[-300:]}", file=sys.stderr)
        return 2
    config = json.loads(read.stdout)
    now = stamp(root, config)
    if not now:
        print(f"image_source: в {file} нет сервисов с build", file=sys.stderr)
        return 2
    if args[0] == "stamp":
        print(now)
        return 0
    running = {}
    for name, service in config["services"].items():
        ids = compose(root, file, "ps", "-q", name).stdout.split() if service.get("build") else []
        for cid in ids:
            label = run(["docker", "inspect", "--format", f'{{{{index .Config.Labels "{LABEL}"}}}}', cid], root)
            running[name] = label.stdout.strip() if label.returncode == 0 else ""
    ok, line = verdict(now, running, newest(root, config))
    print(line)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
