#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Does the project map (documentation/project-map/project-map.md) still describe the project?

    python3 map_check.py [<project dir>]      # exit 0 — it does, or there is no map; 1 — a line per mismatch

Every session reads the map first, so a wrong line sends each of them the wrong way. Дашборд руководителя 1.3.0: the map
named one container while the stand ran four, and an `/entrypoint.sh` nobody had any more; found on the iteration's last day.

Checked:
  - every path in backticks exists. A path whose first folder is in the repository's root is taken from the root; any
    other one («`paths/`» beside `openapi.yaml`, «`src/a.ts`» of one part) may be anywhere in the tree; a path inside an
    image («`/entrypoint.sh`») by its file name. Placeholders (`<area>`, `*`), routes and ignored files are left out;
  - every compose file of the project and every service in it is named in the map, and a line «контейнеры: …» names no
    service the compose files lack.

The map's owner fixes it: `repo-scaffold` (a map-only run), or `deploy-topology` when it changed the stands. Standard library only.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline" / "scripts"))
from leftovers import compose_files  # noqa: E402

SKILLS = Path(__file__).resolve().parents[2]
MAP = "documentation/project-map/project-map.md"
CODE = re.compile(r"`([^`\n]+)`")
PLAIN = re.compile(r"^[\w.@-][\w./@-]*$")
IN_IMAGE = re.compile(r"^/(?:[\w.-]+/)*[\w-]+\.(?:sh|py|js|mjs|conf)$")
IN_COMMAND = re.compile(r"^[\w.-][\w./-]*/[\w.-]+\.(?:sh|ya?ml)$")


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=false", *args], capture_output=True, text=True).stdout


def paths(text: str) -> list[str]:
    """The path-like tokens of the map, each once, in order."""
    out: dict[str, None] = {}
    for token in CODE.findall(text):
        words = token.split()
        for w in words:
            w = w[2:] if w.startswith("./") else w
            if len(words) == 1 and (IN_IMAGE.match(w) or ("/" in w and PLAIN.match(w) and not w.startswith("@"))) or \
                    len(words) > 1 and IN_COMMAND.match(w):
                out[w] = None
    return list(out)


def missing(root: Path, tokens: list[str]) -> list[str]:
    tree = ["/" + f for f in (git(root, "ls-files") + git(root, "ls-files", "-o", "--exclude-standard")).splitlines()]
    out = []
    for t in tokens:
        bare = t.rstrip("/")
        if t.startswith("/"):
            found = any(f.endswith("/" + Path(t).name) for f in tree)
        elif (root / bare).exists():
            found = True
        elif (root / bare.split("/")[0]).exists():
            found = False
        elif "/" in bare and "." in Path(bare).name and not (SKILLS / bare.split("/")[0]).is_dir():
            found = any(f.endswith("/" + bare) for f in tree)
        else:                       # `application/json`, `scan/` of a kit, a script of the plugin — not a path to judge
            continue
        if not found and not (not t.startswith("/") and git(root, "check-ignore", "--no-index", bare).strip()):
            out.append(t)
    return out


def services(f: Path) -> list[str]:
    out, inside, step = [], False, None
    for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
        if re.match(r"\S", line) and not line.startswith("#"):
            inside = bool(re.match(r"services:\s*(?:#.*)?$", line))
            continue
        m = re.match(r"( +)([\w.-]+):", line) if inside else None
        if m:
            step = step or len(m.group(1))
            if len(m.group(1)) == step:
                out.append(m.group(2))
    return out


def problems(root: Path) -> list[str]:
    text = (root / MAP).read_text(encoding="utf-8", errors="replace")
    out = [f"путь `{p}` — такого в проекте нет" for p in missing(root, paths(text))]
    named = lambda s: re.search(rf"(?<![\w.-]){re.escape(s)}(?![\w-])", text)
    every: set[str] = set()
    for f in compose_files(root):
        rel, its = f.relative_to(root).as_posix(), services(f)
        every.update(its)
        if not named(f.name):
            out.append(f"compose-файл `{rel}` в карте не назван")
        lost = [s for s in its if not named(s)]
        if lost:
            out.append(f"контейнеры из `{rel}` в карте не названы: {', '.join(lost)}")
    for m in re.finditer(r"контейнеры:([^\n]*)", text, re.I):
        gone = [s for s in dict.fromkeys(CODE.findall(m.group(1).split(". ")[0])) if re.fullmatch(r"[a-z][\w-]*", s) and s not in every]
        if gone:
            out.append(f"контейнеров нет ни в одном compose-файле: {', '.join(gone)}")
    return out


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not (root / MAP).is_file():
        print("карта проекта: файла нет — сверять нечего")
        return
    found = problems(root)
    for p in found:
        print(f"✗ {p}")
    print(f"карта проекта: расхождений {len(found)}" if found else "карта проекта: пути и контейнеры совпадают с проектом")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
