#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which project is meant — the one search every script and hook uses. A repository may hold several products (apps/booking,
apps/shop), each with its own documentation/, and a wrong guess commits, tags or deletes in somebody else's.

    python3 project_scope.py [<folder>]          # prints the project's folder
    python3 project_scope.py [<folder>] --new    # the user has answered: this very folder, a new project included
    python3 project_scope.py [<folder>] --id     # the project's own number, for the label dev-pipeline.image of its images
    python3 project_scope.py --hook <folder>     # for the shell hooks: the folder, one line with the question, or nothing

The order: the nearest folder with a project's marks (MARKS), from the given one up to the repository's root. None — the
projects git sees no deeper than three folders, and those only an open iteration/* branch holds (a fresh clone stands on
main): a single one asked for from the root is taken; several, or one asked for from another folder, are the user's
question — exit 2, its words and what to run after the answer. None at all — the root: a new project. Not a git
repository — the folder itself. A root that holds only documentation/plans/ beside other projects is asked about too: an
older version of the plugin opened iterations of a nested project there by mistake.
A repository with .claude-plugin/ in its root holds a plugin and its test projects: they are not searched for, and the
hooks keep silent in it — unless its root is a project of the pipeline itself (plugin_only). An example inside a document (documentation/…/documentation/…) is no project.

A project's own number, project_id(): for the reports and journals that lie outside it, where the folder's name alone would
mix two projects.

Scripts call resolve(); a script that calls another one passes --new with the folder it has settled. Hooks call active(),
which never raises or exits and starts no git while the marks lie in the folder or above it. Python 3.9+, standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

STAMP, PLANS = "documentation/.dev-pipeline.json", "documentation/plans"
MARKS = (STAMP, "documentation/requirements/srs/srs.md",
         "documentation/requirements/business-requirements/business-requirements.md", PLANS)
# a path in git that marks a project: its folder, at most three deep and not inside a documentation/
SCRIPT_COPY = re.compile(r"/dev-pipeline-(?:read|tag|close|review)-")   # a temporary folder of the plugin's scripts: nobody's work
MARKED = re.compile(r"((?:(?!documentation/)[^/]+/){0,3})(?:" + "|".join(map(re.escape, MARKS[:-1])) + rf"|{PLANS}/.+)", re.S)


def git(top: Path, *args: str) -> str:
    try:
        r = subprocess.run(["git", "-C", str(top), *args], capture_output=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return ""
    return os.fsdecode(r.stdout) if r.returncode == 0 else ""


def marks(folder: Path) -> list[str]:
    return [m for m in MARKS if (folder / m).exists()]


def repository(here: Path) -> Path | None:
    """The root of the checkout a folder lies in — a worktree's own root, a submodule's own; None outside git."""
    return next((d for d in (here, *here.parents) if (d / ".git").exists()), None)


def common_dir(top: Path) -> Path | None:
    """The git directory every checkout of one repository shares."""
    said = git(top, "rev-parse", "--git-common-dir").strip()
    return (top / said).resolve() if said else None


def nearest(here: Path, top: Path) -> Path | None:
    ups = [d for d in (here, *here.parents) if d == top or top in d.parents]
    return next((d for d in ups if "documentation" not in d.relative_to(top).parts and marks(d)), None)


def folders(names: list[str]) -> set[str]:
    return {m[1] for m in map(MARKED.fullmatch, names) if m}


def on_branches(top: Path) -> dict[Path, str]:
    """{folder: the branch} of the projects an open iteration/* branch holds and this checkout does not."""
    out: dict[Path, str] = {}
    refs = git(top, "for-each-ref", "--no-merged=HEAD", "--sort=-committerdate", "--count=10", "--format=%(refname)",
               "refs/heads/iteration/", "refs/remotes/origin/iteration/")
    for ref in refs.split():
        names, plans = git(top, "ls-tree", "-r", "-z", "--name-only", ref).split("\0"), f"{PLANS}/{ref.rsplit('/', 1)[-1]}/"
        held = folders(names)
        for f in {f for f in held if any(n.startswith(f + plans) for n in names)} or held:   # whose version the branch is
            if f"{f}{plans}summary.md" not in names and not marks(top / f):
                out.setdefault(top / f, ref[ref.index("iteration/"):])
    return out


def version_of(root: Path, ref: str) -> bool:
    """Whether the version an iteration/* branch is named by may be this project's: False — only another project of the repository
    has its plans/<version>/ open there."""
    top = repository(root)
    plans = f"{PLANS}/{ref.rsplit('/', 1)[-1]}/"
    names = git(top, "ls-tree", "-r", "-z", "--name-only", ref).split("\0") if top else []
    held = {f for f in folders(names) if f"{f}{plans}summary.md" not in names and any(n.startswith(f + plans) for n in names)}
    return not held or root in {top / f for f in held}


def taken(root: Path, version: str) -> Path | None:
    """The other project of the repository that has this version already. The branch iteration/<version>, the tag v<version> and
    pipeline-work/<version>/ are one for the whole repository, so two projects cannot share a number."""
    top = repository(root)
    beside = others(root) if top else []
    if not beside or (root / PLANS / version).exists():
        return None
    if on_disk := next((p for p in beside if (p / PLANS / version).exists()), None):
        return on_disk
    for ref in (f"refs/heads/iteration/{version}", f"refs/remotes/origin/iteration/{version}", f"refs/tags/v{version}"):
        names = git(top, "ls-tree", "-r", "-z", "--name-only", ref).split("\0")
        held = {top / f for f in folders(names) if any(n.startswith(f"{f}{PLANS}/{version}/") for n in names)}
        if held:
            return None if root in held else sorted(held)[0]
    return None


def free_version(root: Path) -> str:
    """The next MINOR after every version the repository's projects have used."""
    top = repository(root) or root
    said = git(top, "for-each-ref", "--format=%(refname)", "refs/tags/v*", "refs/heads/iteration/", "refs/remotes/origin/iteration/").split()
    said += [p.name for q in (root, *others(root)) for p in (q / PLANS).glob("*/")]
    used = [tuple(map(int, m.groups())) for s in said if (m := re.search(r"(?:^|/v?)(\d+)\.(\d+)\.(\d+)$", s))]
    major, minor, _ = max(used, default=(0, 0, 0))
    return f"{major}.{minor + 1}.0"


def projects(top: Path) -> list[Path]:
    """Every project of the repository: on disk and seen by git (tracked, or new and not ignored), or on an open branch."""
    seen = git(top, "--no-literal-pathspecs", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--",
               ":(glob)**/documentation/**")
    return sorted({top / f for f in folders(seen.split("\0")) if marks(top / f)} | set(on_branches(top)))


def others(root: Path) -> list[Path]:
    """The repository's projects besides this one: their code, containers and data are not its own."""
    top = repository(root)
    return [p for p in projects(top) if p != root] if top else []


def recorded_id(root: Path) -> str:
    """The stamp's "id", "" when there is none fit to be part of a file's name."""
    try:
        said = json.loads((root / STAMP).read_text(encoding="utf-8")).get("id")
    except (OSError, ValueError, AttributeError):
        return ""
    return said if isinstance(said, str) and re.fullmatch(r"\w{1,40}", said) else ""


def computed_id(root: Path) -> tuple[str, bool]:
    """(the number the project's place gives it: the repository's oldest first commit and the path inside it, the full path
    without one; whether it will stay — False while there is no commit or the history is cut, a shallow clone)."""
    top = repository(root)
    rows = [r.split() for r in git(top, "log", "--no-show-signature", "--max-parents=0", "--format=%ct %H", "HEAD").splitlines()] if top else []
    first = min(rows, key=lambda r: (int(r[0]), r[1]))[1] if rows else ""
    seed = f"{first}:{root.relative_to(top).as_posix()}" if first else str(root)
    stable = bool(first) and git(top, "rev-parse", "--is-shallow-repository").strip() == "false"
    return hashlib.sha1(os.fsencode(seed)).hexdigest()[:12], stable


def project_id(root: str | Path) -> str:
    """The recorded number, else the computed one: the same in every worktree and clone, and kept when the folder moves."""
    root = Path(root).resolve()
    said, mine = recorded_id(root), computed_id(root)[0]
    # a folder copied inside the repository takes the stamp with it: the copy goes by its own place
    if not said or said != mine and any(recorded_id(p) == said for p in others(root)):
        return mine
    return said


def mark_id(data: dict, root: Path) -> None:
    """Give a stamp about to be written the number, once, and only one that will not change."""
    if not data.get("id"):
        number, stable = computed_id(Path(root).resolve())
        if stable:
            data["id"] = number


def choose(here: Path, top: Path | None) -> tuple[Path | None, list[Path]]:
    """(the project meant, []), (None, the ones it may be) — a question — or (None, []): there is none."""
    if top is None:
        return (here if marks(here) else None), []
    found = nearest(here, top)
    # a documentation/ of its own without marks: an older project, or one just begun — which is meant, nothing here tells
    unmarked = found != here and (here / "documentation").is_dir() and "documentation" not in here.relative_to(top).parts
    if found and not unmarked and (found != top or marks(top) != [PLANS]) or (top / ".claude-plugin").is_dir():
        return found, []
    every = projects(top)
    if found and found not in every:
        every.insert(0, found)
    if here in every and (here != top or len(every) == 1):
        return here, []
    if len(every) == 1 and not unmarked and (found or here == top):
        return every[0], []
    return None, every


def named(p: Path, top: Path) -> str:
    return p.relative_to(top).as_posix() if p != top else "корень репозитория"


def question(here: Path, top: Path, every: list[Path], line: bool = False) -> str:
    if len(every) == 1:
        there = "в корне репозитория" if here == top else f"в папке {named(here, top)}"
        return f"В этом репозитории уже есть проект: {named(every[0], top)}. Продолжаем его или ведём отдельный проект {there}?"
    names = [named(p, top) for p in every]
    return "В этом репозитории несколько проектов:" + (f" {', '.join(names)}. " if line else "".join(f"\n  - {n}" for n in names) + "\n") \
        + "С каким работаем?"


def stop(text: str, code: int) -> None:
    print(text, file=sys.stderr)
    sys.exit(code)


def resolve(given: str | Path = ".", new: bool = False, ahead: bool = False) -> Path:
    """The project's folder for a script; a question for the user ends the run with exit 2, a folder that is not there — with
    exit 1. `new` — the user has answered: this very folder. `ahead` — the caller can enter a project that is only on a branch."""
    here = Path(given).resolve()
    top = repository(here)
    if new:
        return here
    one, every = choose(here, top)
    if one != here and not here.is_dir():
        stop(f"Папки {here} нет — проверьте путь. Новый проект в ней — та же команда с ключом --new.", 1)
    if top is None:
        return here
    if every:
        # the root is asked about only while it has no sure marks: without --new the same question would come again
        ways = " или ".join(shlex.quote(str(p)) + " --new" * (p == top) for p in every)
        own = f"; отдельный проект — {shlex.quote(str(here))} --new" if here not in every else ""
        stop(f"{question(here, top, every)}\n→ Спросите пользователя этими словами, сами не выбирайте. После ответа — та же команда "
             f"с папкой проекта: {ways}{own}", 2)
    one = one or (here if (here / "documentation").is_dir() else top)
    if not ahead and not one.is_dir():
        branch = on_branches(top)[one]
        enter = shlex.join(["python3", str(Path(__file__).with_name("open_iteration.py")), branch.split("/")[-1], str(one)])
        stop(f"Проект {named(one, top)} есть только на ветке {branch}, здесь его папки ещё нет.\n→ Войти: {enter}", 2)
    if one != here:
        print(f"Проект: {one} (папка запуска: {here}; новый проект в ней самой — ключ --new)", file=sys.stderr)
    return one


def live(folder: Path) -> bool:
    """A hook wants the plugin's own trace, the stamp or the plans: requirements alone lie in other people's repositories too."""
    return bool({STAMP, PLANS} & set(marks(folder)))


def plugin_only(top: Path) -> bool:
    """The repository of a plugin: its test projects are nobody's work. A plugin made by the pipeline is a project as any other."""
    return (top / ".claude-plugin").is_dir() and not live(top)


def session(start: str | Path) -> tuple[list[Path], str]:
    """(the projects a session opened in `start` may work on, the question that chooses between them)."""
    here = Path(start).resolve()
    top = repository(here)
    if top and plugin_only(top):
        return [], ""
    one, every = choose(here, top)
    found = [p for p in ([one] if one else every) if live(p) or not marks(p)]   # no marks: on a branch
    return found, question(here, top, every, line=True) if found and not one else ""


def active(start: str | Path) -> list[Path]:
    """One project, several while nobody has said which, none — another repository, or the plugin's own."""
    try:
        return session(start)[0]
    except Exception:
        return []


def seen_from(root: Path) -> Callable[[str], str | None]:
    """How the project sees a file git names from the repository's top: its own from its folder (src/a.ts), the code that lies in
    no project — ../../packages/ui/a.ts, for the project may be built of it — and another project's not at all (None)."""
    root = root.resolve()
    top = repository(root) or root
    prefix = "" if top == root else git(root, "rev-parse", "--show-prefix").rstrip("\n")
    foreign: dict[str, bool] = {}

    def see(path: str) -> str | None:
        folder = path.rpartition("/")[0]
        if folder not in foreign:
            its = nearest(top / folder, top)
            at = None if its is None else "" if its == top else its.relative_to(top).as_posix() + "/"
            # a root with nothing but plans/ is no project beside others (see choose)
            foreign[folder] = at is not None and (len(at) > len(prefix) if f"{folder}/".startswith(prefix) else at != "" or marks(top) != [PLANS])
        return None if foreign[folder] else path[len(prefix):] if path.startswith(prefix) else "../" * prefix.count("/") + path
    return see


def of_file(file: Path, start: Path) -> Path | None:
    """The project a changed file's own path names: what stands before its first documentation/. Only in the checkout the session is
    in: an executor's worktree gets no pages and no site."""
    file, start = file.resolve(), start.resolve()
    top = repository(start)
    base = top or start
    if repository(file) != top or base not in file.parents or plugin_only(base):
        return None
    parts = file.relative_to(base).parts
    return base.joinpath(*parts[:parts.index("documentation")]) if "documentation" in parts else None


def main() -> None:
    args = sys.argv[1:]
    if {"-h", "--help"} & set(args):
        sys.exit(__doc__)
    given = next((a for a in args if not a.startswith("--")), ".")
    if "--hook" not in args:
        root = resolve(given, "--new" in args)
        if "--id" in args and not recorded_id(root) and not computed_id(root)[1]:
            print("номер временный: в репозитории ещё нет коммита или копия неполная (shallow), потом он изменится. Не записывайте его; "
                  "сначала первый коммит или git fetch --unshallow", file=sys.stderr)
        print(project_id(root) if "--id" in args else root)
        return
    found, ask = session(given)
    if ask:
        print(f"dev-pipeline: {ask} Если пользователь ещё не ответил, спросите его этими словами до этапа или правки по конвейеру, "
              "сами не выбирайте; выбранную папку передавайте всем скриптам.")
    elif found:
        print(found[0])


if __name__ == "__main__":
    main()
