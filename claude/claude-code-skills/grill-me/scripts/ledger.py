#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The ledger of a grill, a document review or a brainstorm's input list: a file outside the repo that survives a
compaction or a cut-off session, so a decision already made is never asked again.

    python3 ledger.py open  --kind grill|review --doc <document path>   # create, or resume, the ledger of a document
    python3 ledger.py open  --kind grill --chat <topic-slug>            # a grill whose subject lives only in the chat
    python3 ledger.py open  --kind input                                # brainstorm: a list given as input
    python3 ledger.py add   <the same selector> "<line>" ["<line>" …]   # append one line per decision
    python3 ledger.py show  <the same selector>                         # print it
    python3 ledger.py close <the same selector>                         # move it to the archive — once its content has landed

Run from the project's root; `--new` — this very folder, when pipeline/scripts/project_scope.py asked which project is
meant. The file is `${TMPDIR:-/tmp}/<kind>-<repo>-<slug>-<hash>.md` — `<repo>` the project folder's name, `<slug>` the document's path under `documentation/` without the extension, slashes as dashes
(`requirements-srs-srs`, `plans-1.1.0-plan`); `chat-<topic-slug>` for a chat subject; `input` for the brainstorm list
(`brainstorm-<repo>-input-<hash>.md`); `<hash>` — 8 characters of the document's full path (the project's, for a chat
subject and the list), so two folders named alike never share one. Its first two lines, written by `open`:
`# <Гриль | Ревью | Список на входе> <path> · итерация <version> · <git hash-object of the document, 7 chars>` —
the version of the open `documentation/plans/<version>/` (no `summary.md`), else of the `iteration/<version>` branch,
else `—` — and `Путь: <the full path>`, which every command checks: a ledger naming another is refused.

Nothing is deleted or written over: `close` and a restart move the ledger to
`<git dir>/pipeline-work/<version>/ledgers/`, without a version to `archive/` beside it. A ledger an earlier version of
the plugin named without the hash is taken over once, when its document is this one by its content; else it is left
where it is and named.

`open` prints `path: <file>` and `state:`
  new        — no ledger: round 1;
  resumed    — read the lines it prints before anything else and never ask a logged decision again;
  restarted  — the old ledger was of another iteration: a past grill or review, moved to the archive; round 1;
  changed    — same iteration, but the document differs from the one round 1 saw (a decision changed elsewhere, or
               a review applied its fixes): keep the logged decisions and re-check what is left against the new text.
Exit 0; 2 — wrong arguments, `add` before `open`, a ledger of another document, or a question which project. Standard
library only.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline" / "scripts"))
import project_scope  # noqa: E402

TITLES = {"grill": "Гриль", "review": "Ревью", "input": "Список на входе"}
PREFIX = {"grill": "grill", "review": "review", "input": "brainstorm"}
VERSION = re.compile(r"^\d+\.\d+\.\d+$")


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def vkey(v: str) -> tuple:
    return tuple(int(x) for x in v.split("."))


def iteration(root: Path) -> str:
    plans = root / "documentation" / "plans"
    open_ = [p.name for p in plans.iterdir() if p.is_dir() and VERSION.match(p.name)
             and not (p / "summary.md").exists()] if plans.is_dir() else []
    if open_:
        return max(open_, key=vkey)
    branch = git("-C", str(root), "rev-parse", "--abbrev-ref", "HEAD")
    m = re.fullmatch(r"iteration/(\d+\.\d+\.\d+)", branch)
    return m.group(1) if m else "—"


def blob(path: Path) -> str:
    if not path.is_file():
        return "—"
    data = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()[:7]


def entries(path: Path) -> list:
    """The logged lines: all but the two the script wrote itself."""
    return [l for l in path.read_text(encoding="utf-8").splitlines()[2:] if l.strip()]


def check_owner(path: Path, full: str) -> None:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    if lines and lines[1:2] != [f"Путь: {full}"]:
        said = lines[1][6:] if len(lines) > 1 and lines[1].startswith("Путь: ") else "путь не записан"
        print(f"Журнал {path} начат для другого документа ({said}), ничего не изменено. Покажите это пользователю и "
              "спросите, что с ним делать.", file=sys.stderr)
        sys.exit(2)


def take_over(old: Path, path: Path, full: str, title: str, root: Path, doc_path: Path | None) -> str:
    """Move a ledger named without the hash under the new name when it is provably this document's — its header names a content
    this file has had. Otherwise the line that says where it lies, for nothing in it tells whose it is; "" — no such file."""
    if path.exists() or not old.is_file():
        return ""
    lines = old.read_text(encoding="utf-8", errors="replace").split("\n")
    digest = lines[0].rpartition(" · ")[2].strip()
    if doc_path and re.fullmatch(r"[0-9a-f]{7}", digest) and lines[0].startswith(title + " · итерация "):
        past = git("-C", str(root), "log", "--all", "--format=", "--raw", "--no-abbrev", "--", full)
        had = [blob(doc_path), *(sha for row in past.splitlines() for sha in row.split()[2:4] if sha.strip("0"))]   # zeroes: no file
        if any(sha.startswith(digest) for sha in had):
            path.write_text("\n".join([lines[0], f"Путь: {full}", *lines[1:]]), encoding="utf-8")
            old.unlink()
            return ""
    return (f"есть журнал прежнего образца: {old} — чей он, не видно, поэтому не взят. Если в нём ответы по этому "
            "проекту, не задавайте те же вопросы заново: прочитайте его и подтвердите у пользователя")


def home_of(doc: Path) -> Path:
    """What stands before the first documentation/ of the path inside the repository; outside git — before the last one."""
    top = project_scope.repository(doc.parent)
    parts = doc.relative_to(top).parts if top else ()
    if "documentation" in parts:
        return top.joinpath(*parts[:parts.index("documentation")])
    return Path(str(doc).rpartition("/documentation/")[0] or doc.parent)


def archive(root: Path, path: Path, version: str) -> Path:
    top = project_scope.repository(root)
    common = project_scope.common_dir(top) if top else None
    folder = common / "pipeline-work" / ("" if version == "—" else version) / "ledgers" if common else path.parent / "archive"
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"{path.stem}-{time.strftime('%Y-%m-%d-%H%M%S')}"
    to, n = folder / f"{stem}.md", 1
    while to.exists():
        n += 1
        to = folder / f"{stem}-{n}.md"
    shutil.move(str(path), str(to))
    return to


def usage(msg: str) -> None:
    print(msg, file=sys.stderr)
    print(__doc__.split("\n\n")[1], file=sys.stderr)
    sys.exit(2)


def parse(argv: list) -> tuple:
    if not argv or argv[0] not in ("open", "add", "show", "close"):
        usage("the first argument is open, add, show or close")
    cmd, rest = argv[0], argv[1:]
    opts: dict = {}
    lines: list = []
    i = 0
    while i < len(rest):
        if rest[i] in ("--kind", "--doc", "--chat") and i + 1 < len(rest):
            opts[rest[i][2:]] = rest[i + 1]
            i += 2
        else:
            lines.append(rest[i])
            i += 1
    kind = opts.get("kind")
    if kind not in TITLES:
        usage("--kind is grill, review or input")
    if kind == "input" and (opts.get("doc") or opts.get("chat")):
        usage("--kind input takes no --doc or --chat")
    if kind != "input" and bool(opts.get("doc")) == bool(opts.get("chat")):
        usage("give --doc <document path> or --chat <topic-slug>, one of them")
    if opts.get("chat") and kind != "grill":
        usage("--chat is for a grill only")
    return cmd, kind, opts.get("doc"), opts.get("chat"), lines


def main() -> None:
    cmd, kind, doc, chat, lines = parse([a for a in sys.argv[1:] if a != "--new"])
    # a document says by its own path whose it is
    given = Path(doc).resolve() if doc and (Path(doc).is_absolute() or Path(doc).is_file()) else None
    root = project_scope.resolve(home_of(given) if given else ".", "--new" in sys.argv[1:])
    doc_path = None
    if doc:
        doc_path = given or root / doc
        try:
            rel = doc_path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            usage(f"{doc} is outside the project {root}")
        under = rel.split("documentation/", 1)[-1]
        slug = re.sub(r"\.[^./]+$", "", under).replace("/", "-")
        shown = rel
    elif chat:
        slug, shown = "chat-" + re.sub(r"[^\w.-]+", "-", chat).strip("-"), "чат: " + chat
    else:
        slug, shown = "input", "список на входе"
    folder = Path(os.environ.get("TMPDIR") or "/tmp")
    stem = f"{PREFIX[kind]}-{root.name}-{slug}"
    full = str((doc_path or root).resolve())
    path = folder / f"{stem}-{hashlib.sha1(os.fsencode(full)).hexdigest()[:8]}.md"
    old = take_over(folder / f"{stem}.md", path, full, f"# {TITLES[kind]} {shown}", root, doc_path)
    check_owner(path, full)

    if cmd == "close":
        if not path.exists():
            print(f"path: {path}\nstate: none")
            return
        print(f"path: {path}\nstate: archived\narchive: {archive(root, path, iteration(root))}")
        return
    if cmd == "show":
        print(path.read_text(encoding="utf-8") if path.exists() else f"path: {path}\nstate: none")
        return
    if cmd == "add":
        if not path.exists():
            usage(f"no ledger at {path}: run open first")
        if not lines:
            usage("add takes at least one line")
        with path.open("a", encoding="utf-8") as f:
            for line in lines:
                f.write(line.rstrip("\n") + "\n")
        print(f"path: {path}\nlines: {len(entries(path))}")
        return

    version = iteration(root)
    digest = blob(doc_path) if doc_path else "—"
    header = f"# {TITLES[kind]} {shown} · итерация {version} · {digest}\nПуть: {full}\n"
    state = "new"
    if path.exists():
        text = path.read_text(encoding="utf-8")
        first = text.splitlines()[0] if text else ""
        m = re.search(r"· итерация (\S+) · (\S+)\s*$", first)
        if not m or m.group(1) != version:
            state = "restarted"
            was = m.group(1) if m else "?"
            kept = archive(root, path, version)
        elif doc_path and m.group(2) != digest:
            state = "changed"
        else:
            state = "resumed"
    if state in ("new", "restarted"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(header, encoding="utf-8")
    print(f"path: {path}")
    print(f"state: {state}" + (f" (the old ledger was of iteration {was}; kept in {kept})" if state == "restarted" else ""))
    if old:
        print(old)
    if state in ("resumed", "changed"):
        found = entries(path)
        print(f"lines: {len(found)}")
        for l in found:
            print(l)


if __name__ == "__main__":
    main()
