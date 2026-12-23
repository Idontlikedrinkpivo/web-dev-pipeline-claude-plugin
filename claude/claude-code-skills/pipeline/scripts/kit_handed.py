#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write down that a version's kit was handed over: release/<version>/ПЕРЕДАН, one line «<date, UTC> <image tag>»
(pipeline → references/service-version.md → A rebuilt kit). Only on the user's word. With the mark the build script never
builds that version again.

    python3 kit_handed.py [<project dir>] [<version>] [--new]

The version, when not named: the newest folder of release/; an argument that is neither a version (1.4.0, v1.4.0) nor a folder
is refused — the mark must not land on another kit. The tag is what the kit itself says — the archive's
manifest.json, else DEPLOY.md, else the «Релиз» row of the version's summary (the kit was built on another machine) — never
made up. A mark already there stays as it is. The project is the one project_scope.py finds from the folder; --new — this very
folder. Exit 0 — the mark stands; 1 — nothing was written, the line says what is missing; 2 — several projects here, the user
is asked which. Standard library only.
"""
from __future__ import annotations

import json
import re
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import project_scope  # noqa: E402

VERSION = re.compile(r"\d+(?:\.\d+)+")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""


def archived(path: Path) -> str:
    """The names the archive of `docker save` gives its images; "" — it cannot be read."""
    try:
        with tarfile.open(path) as tar:
            return " ".join(tag for image in json.load(tar.extractfile("manifest.json")) for tag in image.get("RepoTags") or [])
    except (OSError, KeyError, ValueError, TypeError, AttributeError, tarfile.TarError):
        return ""


def image_tag(root: Path, version: str) -> str:
    home = root / "release" / version
    row = re.search(r"^\| Релиз \|[^|]*\|([^|]*)\|", read(root / "documentation/plans" / version / "summary.md"), re.M)
    said = [lambda: " ".join(map(archived, sorted(home.glob("*.tar")))), lambda: read(home / "DEPLOY.md"), lambda: row.group(1) if row else ""]
    for where in said:
        if found := re.search(rf"(?<![\d.]){re.escape(version)}-\d{{8}}-\d{{4}}(?!\d)", where()):
            return found.group(0)
    return ""


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--new"]
    versions = [a[1:] if a[:1] == "v" else a for a in args if VERSION.fullmatch(a[1:] if a[:1] == "v" else a)]
    others = [a for a in args if not VERSION.fullmatch(a[1:] if a[:1] == "v" else a)]
    wrong = [a for a in others if not Path(a).is_dir()] + others[1:] + versions[1:]
    if wrong:
        print(f"передача: отметку не поставил — не понял «{wrong[0]}»: нужны папка проекта и одна версия, например kit_handed.py . 1.4.0")
        sys.exit(1)
    version = versions[0] if versions else ""
    root = project_scope.resolve(others[0] if others else ".", "--new" in sys.argv)
    if not version:
        kits = [p.name for p in (root / "release").glob("*") if p.is_dir() and VERSION.fullmatch(p.name)]
        version = max(kits, key=lambda v: tuple(map(int, v.split("."))), default="")
    if not version:
        print("передача: отметку не поставил — в release/ нет комплектов; назовите версию: kit_handed.py <проект> <версия>")
        sys.exit(1)
    mark = root / "release" / version / "ПЕРЕДАН"
    if mark.is_file():
        print(f"передача: отметка о комплекте {version} уже стоит — release/{version}/ПЕРЕДАН: {read(mark).strip()}")
        return
    tag = image_tag(root, version)
    if not tag:
        print(f"передача: отметку не поставил — тег образов не найден ни в release/{version}/ (архив, DEPLOY.md), ни в строке «Релиз» "
              "итога; спросите пользователя, какую версию он отдал")
        sys.exit(1)
    line = f"{datetime.now(timezone.utc):%Y-%m-%d} {tag}"
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text(line + "\n", encoding="utf-8")
    print(f"передача: комплект {version} отмечен переданным — release/{version}/ПЕРЕДАН: {line}. Эту версию больше не пересобирают, "
          "документ добавляют в неё без сборки")


if __name__ == "__main__":
    main()
