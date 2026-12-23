#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Is everything in a git worktree kept somewhere else — asked before `git reset --hard` in it and before it is removed: both
take an uncommitted edit without a word.

    python3 worktree_saved.py <worktree>             # exit 0 — kept, 1 — not: the files are named; nothing is changed
    python3 worktree_saved.py --removal <worktree>   # the same, and every file git ignores that would go with the folder

Kept: a file whose contents, at the same path, are in a commit of another branch, or in a patch — `U<n>.patch` of a wave in
<git>/pipeline-work/, one of save_patch.py beside the reports; a deletion recorded there too; what is staged counts apart from
what lies in the folder. The commits of the worktree itself have to be on another branch, on origin or under a tag. A merge or a
rebase half done, a submodule or a repository inside — not kept: nothing here can tell. `.pipeline-work/` (an executor's reports)
is not looked at: whoever takes a unit home reads and copies them first.

What git ignores is not lost by a reset, only by a removal: --removal names each such file — a built kit, settings, a list of
sessions, screenshots — unless a command makes it again or the main checkout has the same at that path. Names only, never contents.
leftovers.py asks only_here() itself.
Standard library only.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import save_patch  # noqa: E402

REPORTS = ".pipeline-work"
# ignored, and made again by a command: dependencies, builds, caches, test artifacts
MADE = re.compile(r"node_modules|\.?venv|__pycache__|dist|coverage|htmlcov|\.coverage(?:\..+)?|\.next|\.nuxt|\.output|\.turbo|"
                  r"\.vite|\.cache|\.parcel-cache|\.pnpm-store|\.eslintcache|\.stylelintcache|\.(?:pytest|mypy|ruff|import_linter)_cache|\.tox|\.nox|"
                  r"\.nyc_output|\.npm|storybook-static|playwright-report|blob-report|test-results|.+\.(?:pyc|egg-info|tsbuildinfo)|\.DS_Store|"
                  + re.escape(REPORTS))
# names a person uses too: a builder's only beside its own file, and not what is written by hand or signs a release
BUILT = {"build": ("package.json", "build.gradle", "build.gradle.kts", "pyproject.toml", "setup.py", "CMakeLists.txt"), "out": ("package.json",),
         "bin": ("go.mod",), "target": ("Cargo.toml", "pom.xml")}
BY_HAND = re.compile(r".+\.(?:sh|sql|md|docx?|xlsx?|pdf|csv|jks|keystore|p12|pfx|pem|key|env)|\.env.*", re.I)


def git(tree: Path, *args: str, index: str = "", feed: bytes = b"") -> bytes | None:
    """git's answer; None — it refused."""
    env = {**save_patch.ENV, "GIT_OPTIONAL_LOCKS": "0", **({"GIT_INDEX_FILE": index} if index else {})}
    try:
        r = subprocess.run(["git", "-C", str(tree), "-c", "core.safecrlf=false", *args], input=feed, capture_output=True, env=env, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def pairs(raw: bytes) -> list[tuple[str, tuple[str, str, str, str]]]:
    """[(path, (mode before, mode after, contents before, contents after))] of `--raw -z --no-renames`."""
    out, parts = [], raw.split(b"\0")
    for row, name in zip(parts, parts[1:]):
        if m := re.search(rb":(\d+) (\d+) ([0-9a-f]+) ([0-9a-f]+) \w$", row):
            out.append((os.fsdecode(name), tuple(os.fsdecode(x) for x in m.groups())))
    return out


def patches(tree: Path) -> list[Path]:
    """Every saved patch outside this worktree: of the waves, and beside the reports of any other checkout."""
    common = Path(os.fsdecode(git(tree, "rev-parse", "--path-format=absolute", "--git-common-dir") or b"").strip())
    out = list((common / "pipeline-work").rglob("*.patch"))
    for row in os.fsdecode(git(tree, "worktree", "list", "--porcelain", "-z") or b"").split("\0"):
        top = Path(row[len("worktree "):]) if row.startswith("worktree ") else None
        if top and top.is_dir() and top.resolve() != tree:
            names = git(top, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", ":(glob)**/documentation/plans/*/*.patch") or b""
            out += [top / os.fsdecode(n) for n in names.split(b"\0") if n]
    return [p for p in out if p.is_file()]


def unsaved(tree: Path) -> list[str]:
    """What would be lost with this worktree, in words; [] — nothing. A doubt is a loss."""
    tree = tree.resolve()
    top = git(tree, "rev-parse", "--show-toplevel", "--absolute-git-dir")
    if top is None or git(tree, "rev-parse", "-q", "--verify", "HEAD^{commit}") is None:
        return ["git здесь не отвечает"]
    top, own = (Path(x) for x in os.fsdecode(top).splitlines())
    out = [f"не закончено: {what}" for name, what in save_patch.UNFINISHED.items() if (own / name).exists()][:1]
    if any((own / "modules").glob("*")):
        out.append("внутри раскрыт подмодуль")
    out += lost_commits(top, "HEAD", os.fsdecode(git(top, "symbolic-ref", "-q", "--short", "HEAD") or b"").strip())

    status = git(top, "status", "--porcelain", "-z", "--untracked-files=all", "--no-renames", "--ignore-submodules=none")
    hidden = git(top, "ls-files", "-v", "-z")
    if status is None or hidden is None:
        return out + ["git status не выполнился"]
    paths = [os.fsdecode(r[3:]) for r in status.split(b"\0") if r]
    # an edit under assume-unchanged or skip-worktree is not in the status
    paths += [os.fsdecode(r[2:]) for r in hidden.split(b"\0") if r[:1].islower() or r[:1] == b"S" and os.path.lexists(top / os.fsdecode(r[2:]))]
    paths = sorted({p for p in paths if REPORTS not in p.split("/")})
    nested = [p for p in paths if (top / p).is_dir() and not (top / p).is_symlink()]
    out += [f"{p} (вложенный репозиторий)" for p in nested]
    paths = [p for p in paths if p not in nested]
    if not paths:
        return out

    with tempfile.TemporaryDirectory() as tmp:   # the folder as a tree of git, through an index of its own
        index = os.path.join(tmp, "index")
        feed = lambda there: b"".join(os.fsencode(p) + b"\0" for p in paths if os.path.lexists(top / p) == there)
        made = git(top, "read-tree", "HEAD", index=index) is not None \
            and git(top, "update-index", "--force-remove", "-z", "--stdin", index=index, feed=feed(False)) is not None \
            and git(top, "update-index", "--add", "--replace", "-z", "--stdin", index=index, feed=feed(True)) is not None
        disk = git(top, "diff-index", "--cached", "--raw", "-z", "--no-abbrev", "--no-renames", "HEAD", index=index) if made else None
    staged = git(top, "diff-index", "--cached", "--raw", "-z", "--no-abbrev", "--no-renames", "--ignore-submodules=none", "HEAD")
    if disk is None or staged is None:
        return out + paths
    changes = [(p, c) for p, c in pairs(disk) + pairs(staged) if REPORTS not in p.split("/") and p not in nested]
    if not changes:
        return out

    kept = {(p, c[1], c[3]) for p, c in committed(top, {p for p, _ in changes}, "--not", "HEAD")}
    laid: dict[str, set] = {}
    touched = {p for p, _ in changes}
    for patch in patches(top):
        files = save_patch.contents(patch.read_bytes())
        if touched & set(files) and git(top, "apply", "--numstat", str(patch)) is not None:   # cut short, it holds nothing
            for p, now in files.items():
                laid.setdefault(p, set()).add(now[1])

    def safe(path: str, c: tuple[str, str, str, str]) -> bool:
        if (path, c[1], c[3]) in kept:
            return True
        if c[2] == c[3]:   # the mode alone
            return "?" in laid.get(path, ())
        blob = c[3].strip("0") and c[3]
        return any(save_patch.same(blob, named) and named != "?" for named in laid.get(path, ()))
    lost = {p for p, c in changes if not safe(p, c)}
    return out + sorted(lost)


def committed(top: Path, paths: set[str], *besides: str) -> list:
    """What the commits of every branch and tag did to these files (pairs)."""
    return pairs(git(top, "--literal-pathspecs", "-c", "log.showSignature=false", "log", "--branches", "--remotes", "--tags", *besides, "--raw",
                     "-z", "--no-abbrev", "--no-renames", "--format=", "--", *sorted(paths)) or b"")


def landed(top: Path, patch: Path) -> bool:
    """Does git have every file as the patch leaves it — then the patch is no longer the only copy. A doubt is a no."""
    data = patch.read_bytes()
    files = save_patch.contents(data)
    if not files:
        return not data.strip()
    have: dict[str, set] = {}
    for p, c in committed(top, set(files)):
        have.setdefault(p, set()).add(c[3].strip("0") and c[3])
    return all(now != "?" and any(save_patch.same(blob, now) for blob in have.get(p, ())) for p, (_, now) in files.items())


def lost_commits(repo: Path, head: str, branch: str) -> list[str]:
    """The commits under `head` that no other branch, no branch of origin and no tag holds."""
    n = git(repo, "rev-list", "--count", head, "--not", *([f"--exclude={branch}"] if branch else []), "--branches", "--remotes", "--tags")
    if n is None:
        return ["коммиты не прочитаны"]
    return [f"коммитов, которых нет ни в одной другой ветке: {int(n)}" + (f" (ветка {branch})" if branch else "")] if int(n) else []


def made(tree: Path, path: Path) -> bool:
    """Is this ignored file, named from the worktree's root, one a command makes again."""
    if any(MADE.fullmatch(part) for part in path.parts):
        return True
    return not BY_HAND.fullmatch(path.name) and any(
        (tree.joinpath(*path.parts[:n]) / mark).is_file() for n, part in enumerate(path.parts[:-1]) for mark in BUILT.get(part, ()))


def only_here(tree: Path, main: Path, each: bool = False) -> list[str]:
    """The files git ignores that would go with the folder: neither made by a command (MADE), nor empty, nor the same byte for
    byte as in the main checkout. Their names only — a stand's settings hold passwords. A folder is one line; each — file by file."""
    rows = git(tree, "status", "--porcelain", "-z", "--ignored=matching", "--untracked-files=all", "--no-renames")
    if rows is None:
        return ["git status не выполнился"]
    out = []
    for path in (os.fsdecode(r[3:]) for r in rows.split(b"\0") if r[:2] == b"!!"):
        if any(MADE.fullmatch(part) for part in path.rstrip("/").split("/")):   # not walked: node_modules is large
            continue
        p = tree / path
        files = [f for f in p.rglob("*") if not f.is_dir() or f.is_symlink()] if p.is_dir() and not p.is_symlink() else [p]
        lost = [f.relative_to(tree).as_posix() for f in files if not made(tree, f.relative_to(tree)) and not twin(f, main / f.relative_to(tree))]
        out += sorted(lost) if each else [path] if lost else []
    return out


def twin(file: Path, other: Path) -> bool:
    try:
        return file.is_symlink() or file.stat().st_size == 0 or \
            other.is_file() and other.stat().st_size == file.stat().st_size and other.read_bytes() == file.read_bytes()
    except OSError:
        return False


def shortly(lost: list[str], n: int = 5) -> str:
    return "; ".join(lost[:n]) + (f" и ещё {len(lost) - n}" if len(lost) > n else "")


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    removal = "--removal" in sys.argv[1:]
    if len(args) != 1 or len(sys.argv) != 2 + removal:
        sys.exit(__doc__)
    tree = Path(args[0])
    if not tree.is_dir():
        sys.exit(f"копия: папки {tree} нет")
    lost = unsaved(tree)
    if removal:
        rows = git(tree, "worktree", "list", "--porcelain", "-z")
        main_tree = Path(os.fsdecode((rows or b"").split(b"\0")[0]).removeprefix("worktree "))
        top = Path(os.fsdecode(git(tree, "rev-parse", "--show-toplevel") or b"").strip() or tree)
        if rows is None:
            here = ["git worktree list не выполнился"]
        elif main_tree.resolve() == top.resolve():
            sys.exit(f"копия: {tree} — основная папка, её не удаляют")
        else:
            here = only_here(top, main_tree, each=True)
        if here:
            print(f"копия {tree}: вне git, в основной папке таких нет — " + "".join(f"\n  · {x}" for x in here)
                  + "\nНужное — скопировать по тому же пути в основную папку, не поверх другого; о ненужном спросить пользователя по именам")
            if not lost:
                sys.exit(1)
    if lost:
        print(f"копия {tree}: не сохранено — " + "".join(f"\n  · {x}" for x in lost)
              + "\nНе сбрасывать и не удалять: сначала забрать эти правки (патч U<n>.patch или коммит), потом запустить снова")
        sys.exit(1)
    print(f"копия {tree}: всё сохранено — в коммитах другой ветки или в патчах")


if __name__ == "__main__":
    main()
