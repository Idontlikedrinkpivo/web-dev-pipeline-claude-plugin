#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""What earlier versions left to the next one, printed for the stage that starts it (pipeline → references/project-memory.md).

    python3 project_memory.py [<project dir>] [--version <v>] [--new]

Three parts, each said to be absent when it is: the live lessons of documentation/plans/lessons.md; of the last closed
version's summary.md (of those the branch holds) — the escaped defects, the manual interventions and what was promised; the
rows of documentation/plans/after-release.md waiting for a version (not its «Сделано») and whether this version has been
asked about them. The version: --version, else the iteration branch, else the newest open folder; it
decides which version is «the last closed» one and which rows are taken into this one.

What lies outside a project about it — the plugin author's report, the guard's refusals, the saved acceptance numbers — is
named «<folder>-<number>» (kept), the number telling two folders named alike apart (project_scope.project_id).

Also imported: where_am_i.py and open_iteration.py (the list), close_iteration.py (promises, rows still taken, the lessons'
last review, reports), reflect's sessions.py, measure.py and guard_report.py, hooks/guard.py and subsessions.py. Exit 0;
2 — several projects here and none named (project_scope.py asks which). Standard library only.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import project_scope  # noqa: E402

LESSONS = "documentation/plans/lessons.md"
AFTER = "documentation/plans/after-release.md"
MANY = 15   # live lessons; why this number: pipeline → references/project-memory.md → Lessons: the file
VERSION = re.compile(r"\d+\.\d+\.\d+")
# «О-1», a promise's number; typed by hand the letter comes out Cyrillic or Latin. With «из 1.2.0» it is that summary's number
PROMISE = re.compile(r"(?<!\w)[ОO][-‑–](\d+)(?!\d)(?:\s+из\s+(?:версии\s+)?v?(\d+\.\d+\.\d+))?")


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""


def vkey(v: str) -> tuple:
    return tuple(int(x) for x in v.split("."))


def table(text: str, heading: str = "") -> list[list[str]]:
    """The filled rows of the first table after the heading (of the text, without one) and before the next heading.
    Rows still empty, or holding the template's <…>, are not rows."""
    if heading:
        m = re.search(rf"^## {re.escape(heading)}\s*$", text, re.M)
        if not m:
            return []
        text = text[m.end():]
    text = re.split(r"^## ", text, maxsplit=1, flags=re.M)[0]
    rows, ruled = [], False
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            if ruled:
                break
            continue
        cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip("|"))]
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            ruled = True
        elif ruled and any(c not in ("", "—", "-") for c in cells) and not any(re.fullmatch(r"<.*>", c) for c in cells):
            rows.append(cells)
    return rows


def lessons(root: Path) -> list[list[str]]:
    return table(read(root / LESSONS))


def reviewed(root: Path) -> str:
    """The version of the lessons file's «Последний разбор: версия …» line."""
    m = re.search(r"^Последний разбор: версия (\d+\.\d+\.\d+)", read(root / LESSONS), re.M)
    return m.group(1) if m else ""


def after_release(root: Path, version: str | None = None) -> tuple[list, list, list]:
    """(waiting, taken into <version>, with a state nobody can read) rows of the list. A row taken into another version waits
    too: that version closed or was dropped without it, and a row nobody counts is lost. The state is looked for from the last
    cell back to the third, so a column somebody added does not hide it, and the words of the finding are not taken for it."""
    waiting, taken, odd = [], [], []
    for row in table(read(root / AFTER)):
        states = [re.match(r"\W*(?:ждет\b|взято в (\d+\.\d+\.\d+))", re.sub(r"\s+", " ", c).lower().replace("ё", "е"))
                  for c in reversed(row[2:])]
        m = next((s for s in states if s), None)
        (odd if not m else taken if version and m.group(1) == version else waiting).append(row)
    return waiting, taken, odd


def unread(odd: list) -> str:
    """The line about rows whose state is neither of the two, or ""."""
    return (f"состояние не понятно в {AFTER}: " + "; ".join(f"{r[0]} — «{r[-1]}»" for r in odd[:6])
            + (f" и ещё {len(odd) - 6}" if len(odd) > 6 else "")
            + " — напишите «ждёт» или «взято в <версия>», а сделанное перенесите в раздел «## Сделано» того же файла") if odd else ""


def asked(root: Path, version: str | None) -> str:
    """What the user chose when <version> was asked about the list («Спрошено в 1.3.0: взято — …; оставлено — …»), or ""."""
    m = re.search(rf"^\W*Спрошено в {re.escape(version)}(?![\d.]*\d)[ \t]*:?[ \t]*(.*)$", read(root / AFTER), re.M | re.I) if version else None
    return (m.group(1).strip() or "ответ не записан") if m else ""


def named(rows: list, limit: int = 4) -> str:
    return "; ".join(f"{r[0]} {r[1]}" if len(r) > 1 else r[0] for r in rows[:limit]) + (
        f" и ещё {len(rows) - limit}" if len(rows) > limit else "")


def last_closed(root: Path, version: str | None = None, ref: str = "HEAD") -> Path | None:
    """summary.md of the newest closed version, older than <version> when one is given. Only of those <ref> holds: a folder of
    another line of work lying uncommitted on the disk is not this branch's past. No repository, or no summary in its
    history — every folder. The text is read from the disk, where the user still fills its tables."""
    plans = root / "documentation" / "plans"
    tree = subprocess.run(["git", "-C", str(root), "ls-tree", "-r", "-z", "--name-only", ref, "--", "documentation/plans/"],
                          capture_output=True, text=True).stdout   # paths from <root>, also in a subfolder of the repository
    held = set(re.findall(r"documentation/plans/([\d.]+)/summary\.md\0", tree))
    found = [p for p in plans.iterdir() if p.is_dir() and VERSION.fullmatch(p.name) and (p / "summary.md").is_file()
             and (not held or p.name in held) and (not version or vkey(p.name) < vkey(version))] if plans.is_dir() else []
    return max(found, key=lambda p: vkey(p.name)) / "summary.md" if found else None


def promised(summary: Path | None) -> list[list[str]]:
    return table(read(summary), "Обещано следующей версии") if summary else []


def past_row(summary: Path) -> str:
    """What the «Прошлый итог» row of a summary says; "" — nothing."""
    said = re.search(r"^\| Прошлый итог \|[^|]*\|([^|]*)\|", read(summary), re.M)
    return said.group(1).strip() if said and said.group(1).strip() not in ("—", "-") else ""


def promise(row: list) -> tuple[int, str] | None:
    """(a promise's number, the version it is from — "" for the summary's own); None — a row written without a number. A promise
    carried over may stand under its old name, «О-2 из 1.0.0» in the number's place: it is owed like the others."""
    m = PROMISE.match(row[0].lstrip(" *`"))
    return (int(m.group(1)), m.group(2) or "") if m else None


def number(row: list) -> int | None:
    """A promise's own number in the summary that made it; None — a row written without one, or under an older summary's."""
    n, of = promise(row) or (None, "")
    return None if of else n


def name(row: list, old: str = "") -> str:
    """What a promise is called: «О-2», with <old>, the version of its summary, «О-2 из <old>» — the name a later summary uses. One
    carried over keeps its first name through all of them."""
    n, of = promise(row) or (None, "")
    return "" if n is None else f"О-{n}" + (f" из {of or old}" if of or old else "")


def shown(row: list) -> str:
    return f"{name(row)} «{row[1]}»" if promise(row) and len(row) > 1 else row[0]


def unanswered(last: Path, summary: Path) -> list[list[str]]:
    """The numbered promises of <last> that <summary> says nothing of. A summary numbers its own promises anew, so among them
    only «О-2 из <that version>» means the old one; in «Прошлый итог» a bare number does too. One that <last> itself carried over,
    «О-2 из 1.0.0», is answered for by that name, or by <last>'s version when <last> has no О-2 of its own to confuse it with. Rows
    with no number — a summary from before the numbers — are not asked one by one."""
    old, owed = last.parent.name, promised(last)
    said = {(int(n), of or old) for n, of in PROMISE.findall(past_row(summary))}
    said |= {(int(n), of) for row in promised(summary) for cell in row for n, of in PROMISE.findall(cell) if of}
    own = {number(r) for r in owed}
    def answered(n: int, of: str) -> bool:
        return (n, of or old) in said or bool(of) and n not in own and (n, old) in said
    return [r for r in owed if (p := promise(r)) and not answered(*p)]


def reports() -> Path:
    """The folder of the plugin author's reports: one place for whoever writes, reads or looks for them."""
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "dev-pipeline-feedback"


def of(given: str | Path) -> Path:
    """The project a reflect script was started for: the one project_scope finds, else the folder itself."""
    found = project_scope.active(given)
    return found[0] if len(found) == 1 else Path(given).resolve()


def own_name(root: Path) -> str:
    """«<folder>-<number>». A worktree of a project at the repository's root goes by the main checkout's folder, as its number
    is the same one."""
    root = root.resolve()
    name = root.name
    if (root / ".git").is_file():
        common = project_scope.common_dir(root)
        name = common.parent.name if common and common.name == ".git" else name
    return f"{name}-{project_scope.project_id(root)}"


def namesakes(old: Path, root: Path, also: str) -> bool:
    """A report or a folder of saved numbers, named by the folder alone, that tells of a version this project never had: it is
    a namesake's, or partly so."""
    plans = root / "documentation" / "plans"
    had = {p.name for d in (plans, plans / "archive") if d.is_dir() for p in d.iterdir() if VERSION.fullmatch(p.name)} | {also}
    said = {p.stem for p in old.glob("*.txt")} if old.is_dir() else set(re.findall(
        r"^## [^\n]*?(?<![\d.])(\d+\.\d+\.\d+)(?![\d.])", read(old), re.M)) if old.suffix == ".md" else set()
    return not said <= had


def kept(folder: Path, root: Path, suffix: str = "", write: bool = False, also: str = "") -> Path:
    """This project's file (or folder) in <folder>. One an earlier version of the plugin named by the folder's name alone is
    taken over by whoever writes (renamed), and read only while there is none with the number; never a namesake's. also — the
    version at hand, its folder in documentation/plans/ or not."""
    name = own_name(root)
    new, old = folder / (name + suffix), folder / (name.rpartition("-")[0] + suffix)
    if new.exists() or not old.exists() or namesakes(old, root, also):
        return new
    if not write:
        return old
    try:
        old.rename(new)
    except OSError:
        return old
    return new


def plugin_author() -> bool:
    """Whether the plugin's own faults are reviewed here unasked: a report lies in dev-pipeline-feedback. The folder alone says
    nothing — the plugin makes it for everyone (hooks/guard.py keeps its refusals there, measure.py its numbers)."""
    return any(reports().glob("*.md"))


def current(root: Path) -> str | None:
    branch = subprocess.run(["git", "-C", str(root), "symbolic-ref", "-q", "--short", "HEAD"], capture_output=True,
                            text=True).stdout.strip()
    m = re.fullmatch(r"iteration/(\d+\.\d+\.\d+)", branch)
    plans = root / "documentation" / "plans"
    if m and not (plans / m.group(1) / "summary.md").is_file():
        return m.group(1)
    open_ = [p.name for p in plans.iterdir() if p.is_dir() and VERSION.fullmatch(p.name)
             and not (p / "summary.md").is_file()] if plans.is_dir() else []
    return max(open_, key=vkey) if open_ else None


def main() -> None:
    args = sys.argv[1:]
    version = args[args.index("--version") + 1] if "--version" in args else None
    root = project_scope.resolve(next((a for a in args if not a.startswith("--") and a != version), "."), "--new" in args)
    version = version or current(root)

    rows = lessons(root)
    print(f"Уроки проекта ({LESSONS}):" if rows else
          f"Уроки проекта: действующих нет ({LESSONS})" if (root / LESSONS).is_file() else
          f"Уроки проекта: файла {LESSONS} нет — прошлых уроков не записано")
    for r in rows:
        print("  " + " · ".join(r))
    if len(rows) > MANY:
        print(f"!! уроков действует {len(rows)}, больше {MANY}: учтённое в документах и правилах проекта перенести в «Ушло в правила», "
              "похожие слить — это делает reflect в конце версии")

    last = last_closed(root, version)
    if not last:
        print("Прошлый итог: закрытых версий нет")
    else:
        text = read(last)
        found = [(label, r) for heading, label in (("Проскочившие дефекты", "проскочивший дефект"),
                                                   ("Ручные вмешательства", "поправили руками"),
                                                   ("Обещано следующей версии", "обещано"))
                 for r in table(text, heading)]
        print(f"Прошлый итог ({last.relative_to(root)}):" if found else
              f"Прошлый итог ({last.relative_to(root)}): дефектов, ручных правок и обещаний не записано")
        for label, r in found:
            print(f"  {label}: " + " · ".join(r))

    waiting, taken, odd = after_release(root, version)
    print(f"Найдено после выпуска ({AFTER}):" if waiting or taken or odd else "Найдено после выпуска: ничего не записано")
    for r in taken:
        print("  в этой версии: " + " · ".join(r))
    for r in waiting:
        print("  ждёт: " + " · ".join(r))
    if odd:
        print("  !! " + unread(odd))
    said = asked(root, version)
    if said:
        print(f"  уже спрошено в {version}: {said} — второй раз не спрашивать")
    elif version and waiting and not taken:
        print(f"  в {version} ещё не спрошено, что из этого взять")


if __name__ == "__main__":
    main()
