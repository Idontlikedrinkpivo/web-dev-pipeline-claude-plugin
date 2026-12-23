#!/usr/bin/env python3
"""The diagrams a stage has drawn or redrawn — what the chat shows when the stage closes.

  stage_diagrams.py <project> <version> <stage>     stage: brd, srs, db, arch or deploy (subsessions.py names them so)

One line per picture: «<path from the project root>\t<kind> «<title>»», overview pictures first, then sequences area by
area. Nothing drawn, or a stage whose document has no diagrams — nothing is printed, exit code 0.

Run it after the stage's close commit. The stage began at its previous close commit of this version (a stage opened again
shows only what the second round drew); without one, and for a stage that has no close commit, at the first commit of the
version's branch. It reads commits, not the list of nested sessions: a mark there moves at every pause, and a clone on another
computer has no list. Only the stage's own folder counts, so a stage running beside it stays out. A picture that came
with main — a hotfix taken into the version's branch — is not this stage's. A deleted picture is not named.
"""
from __future__ import annotations

import re
import sys
from html import unescape
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "pipeline" / "scripts"))
sys.path.insert(0, str(HERE))
import where_am_i as state  # noqa: E402 — how a stage's close commit is recognised
from svgkit import utf8_output  # noqa: E402

FOLDERS = {"brd": "documentation/requirements/business-requirements/", "srs": "documentation/requirements/srs/",
           "db": "documentation/db/", "arch": "documentation/architecture/", "deploy": "documentation/deploy/"}
# the order a reader takes them in: the whole before its parts
KINDS = {"process": "Бизнес-процесс", "use-cases": "Use Case", "states": "Состояния", "context": "Контекст",
         "containers": "Контейнеры", "modules": "Модули", "er": "База данных", "infrastructure": "Инфраструктура",
         "sequence": "Последовательность"}
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def main_lines(root: Path) -> list[str]:
    """The main branch as it is known here and on origin; [] when the work goes on in it."""
    names = ("origin/main", "main", "origin/master", "master")
    if state.git(root, "branch", "--show-current") in names:
        return []
    return [ref for ref in names if state.git_ok(root, "rev-parse", "-q", "--verify", ref)]


def branch_start(root: Path, version: str) -> str:
    """Where the version's work began: the point its branch left main — here or on origin, whichever has moved further —
    or the previous release's tag, whichever is later. Neither — the commit before the version's plan folder, when an older
    version has one too; "" — the first release, kept in main itself."""
    points = [state.git(root, "merge-base", "HEAD", ref) for ref in main_lines(root)]
    tags = [t for t in state.git(root, "tag", "--merged", "HEAD", "--list", "v*").split()
            if re.fullmatch(r"v\d+\.\d+\.\d+", t) and state.vkey(t[1:]) < state.vkey(version)]
    points = [p for p in points + sorted(tags, key=lambda t: state.vkey(t[1:]))[-1:] if p]
    plans = root / "documentation/plans"
    if not points and any(re.fullmatch(r"\d+\.\d+\.\d+", p.name) and state.vkey(p.name) < state.vkey(version)
                          for p in (plans.iterdir() if plans.is_dir() else ())):
        opened = state.git(root, "rev-list", "HEAD", "--", f"documentation/plans/{version}").split()[-1:]
        points = [state.git(root, "rev-parse", "-q", "--verify", f"{opened[0]}~1")] if opened else []
        points = [p for p in points if p]
    return min(points, key=lambda p: int(state.git(root, "rev-list", "--count", f"{p}..HEAD") or 0), default="")


UNANSWERED = "не запускался"   # a gate nobody answered: the user stopped at its question


def last_close(root: Path, docs: list, start: str, end: str, finished: bool = False) -> str:
    """The newest commit after start, up to end, that closed the stage of any of its documents; "" — none. finished —
    a stop at a gate's question is passed over: it has the form of a close, and the stage goes on after it."""
    def close(doc: object, tip: str) -> str:
        while True:
            sha, subject = state.close_commit(root, doc, f"{start}..{tip}" if start else tip)
            if not (sha and finished and UNANSWERED in subject):
                return sha
            if not state.git_ok(root, "rev-parse", "-q", "--verify", f"{sha}~1"):
                return ""
            tip = f"{sha}~1"
    closes = {close(doc, end) for doc in docs} - {""}
    log = state.git(root, "rev-list", f"{start}..{end}" if start else end).split() if closes else []
    return next((sha for sha in log if sha in closes), "")


def stage_start(root: Path, version: str, stage: str) -> str:
    start = branch_start(root, version)
    docs = [d for d in state.registry(root) if d.rel.startswith(FOLDERS[stage]) and state.stage_key(d)]
    now = last_close(root, docs, start, "HEAD")
    before = last_close(root, docs, start, f"{now}~1", finished=True) if now else ""
    return before or start or EMPTY_TREE


def caption(svg: Path) -> tuple[str, str]:
    """(kind, title) from the picture itself; a picture without them goes by its file name."""
    text = svg.read_text(encoding="utf-8", errors="replace")
    kind = re.search(r'<svg\b[^>]*\bdata-kind="([^"]*)"', text)
    title = re.search(r"<title>(?:.*? · )?(.*?)</title>", text, re.S)
    return kind[1] if kind else "", unescape(title[1]).strip() if title else svg.stem


def own(root: Path, start: str, folder: str) -> set | None:
    """The files the version's own commits touched after start; None — every changed file counts: the work goes on in
    main, or main already holds the branch."""
    others = [ref for ref in main_lines(root) if not state.git_ok(root, "merge-base", "--is-ancestor", "HEAD", ref)]
    if not others or start == EMPTY_TREE:
        return None
    names = state.git(root, "log", "--relative", "--name-only", "-z", "--no-renames", "--format=", f"{start}..HEAD",
                      "--not", *others, "--", folder)
    return {n.strip("\n") for n in names.split("\0")}


def pictures(root: Path, version: str, stage: str) -> list[tuple[str, str]]:
    """[(path from the root, caption)] of the stage's new and redrawn pictures."""
    if stage not in FOLDERS:
        return []
    start = stage_start(root, version, stage)
    changed = state.git(root, "diff", "--relative", "--name-only", "-z", "--no-renames", "--diff-filter=d",
                        start, "HEAD", "--", FOLDERS[stage])
    mine = own(root, start, FOLDERS[stage])
    order, found = list(KINDS), []
    for rel in filter(None, changed.split("\0")):
        svg = root / rel
        if svg.suffix != ".svg" or svg.parent.name != "diagrams" or not svg.is_file():
            continue
        if mine is not None and rel not in mine:
            continue
        kind, title = caption(svg)
        rank = order.index(kind) if kind in order else len(order)
        found.append((rank, rel, f"{KINDS.get(kind, 'Схема')} «{title}»"))
    return [(rel, words) for _, rel, words in sorted(found)]


def main() -> None:
    utf8_output()
    if len(sys.argv) != 4 or not re.fullmatch(r"\d+\.\d+\.\d+", sys.argv[2]):
        sys.exit(__doc__)
    for rel, words in pictures(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3]):
        print(f"{rel}\t{words}")


if __name__ == "__main__":
    main()
