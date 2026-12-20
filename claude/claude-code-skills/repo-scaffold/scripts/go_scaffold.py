#!/usr/bin/env python3
"""Lays the Go skeleton (repo-scaffold/assets/go) into a project: the files as they are, with the module's own name.

    python3 go_scaffold.py <project root> --module example.com/billing               # the module is the root
    python3 go_scaffold.py <project root> --module example.com/billing --dir backend  # the module is backend/

With --dir the Makefile stays in the root and works on that folder, and sqlc reads the migrations one level up. The
project's own files are never replaced: when one of the names is taken, nothing is written and the names are printed
(exit 1). The root file VERSION gets the service version (--version, else 0.1.0): go.mod has no field for it. Two
lines are added to .gitignore. What comes after is in references/stack-go.md. Standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "go"
MODULE = "example.com/service"
IGNORED = (".gen/", "bin/")


def files(folder: str) -> dict[str, str]:
    """Where each file goes, relative to the project's root, and its text before the module's name is put in."""
    out = {}
    for path in sorted(ASSETS.rglob("*")):
        if not path.is_file() or path.name == ".DS_Store":
            continue
        name, text = path.relative_to(ASSETS).as_posix(), path.read_text(encoding="utf-8")
        if folder and name == "Makefile":
            text = text.replace("GO_DIR := .\n", f"GO_DIR := {folder}\n").replace("DOCS := documentation\n", "DOCS := ../documentation\n")
        elif folder:
            if name == "sqlc.yaml":
                text = text.replace("schema: documentation/", "schema: ../documentation/")
            name = f"{folder}/{name}"
        out[name] = text
    return out


def main() -> int:
    args = argparse.ArgumentParser(description="Lays the Go skeleton into a project.")
    args.add_argument("root", type=Path)
    args.add_argument("--module", required=True, help="the module path, as in go.mod")
    args.add_argument("--dir", default="", help="the module's folder, one level below the root")
    args.add_argument("--version", default="0.1.0", help="the open iteration's number")
    given = args.parse_args()
    if not re.fullmatch(r"[a-z0-9.-]+(/[A-Za-z0-9._~-]+)*", given.module) or not re.fullmatch(r"\.?|[A-Za-z0-9_][A-Za-z0-9._-]*", given.dir):
        print("go_scaffold: --module — путь модуля (example.com/billing), --dir — имя одной папки")
        return 2
    planned = files("" if given.dir == "." else given.dir) | {"VERSION": given.version + "\n"}
    taken = [name for name in planned if (given.root / name).exists()]
    if taken:
        print("go_scaffold: эти файлы уже есть, ничего не записано:", *taken, sep="\n  ")
        return 1
    for name, text in planned.items():
        path = given.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text.replace(MODULE, given.module), encoding="utf-8")
    ignore = given.root / ".gitignore"
    now = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
    missing = [line for line in IGNORED if line not in now.splitlines()]
    if missing:
        ignore.write_text(now + ("" if not now or now.endswith("\n") else "\n") + "\n".join(missing) + "\n", encoding="utf-8")
    print(f"go_scaffold: файлов {len(planned)}, модуль {given.module}; дальше — references/stack-go.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
