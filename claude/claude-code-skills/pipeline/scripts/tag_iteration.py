#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Send an iteration's branch and place its tag v<version> (pipeline → End of the pipeline, step 4) — at the close, or
later, when the branch could not be sent at the close.

    python3 tag_iteration.py [<project dir>] [<version>] [--local | --forget]

Why one command: sending may move this branch's commits on top of others', which makes new commits of them; a tag placed
before that stays on a commit the branch no longer has. So the branch goes first (push_branch.py), the tag after it.
- At the close it first wants steps 0–3 of close_iteration.py and the finished full test set, before the push and, when
  the push brought others' commits, after it.
- From here until the tag stands a mark says the close did not reach its end, whatever stopped it. where_am_i.py and
  open_iteration.py read that mark and nothing else: a project that tags by its own scheme, an old release without a
  tag, or a colleague's clone has no mark and hears nothing. A mark is a ref of this machine; it outlives the cleanup of
  the working files and goes away with the tag. Two kinds:
    refs/pipeline/untagged/<version>/open     stopped before the tag on others' conflicting commits, a document's form,
                                              steps 0–3 or a killed run: the session fixes it, the next run checks the
                                              steps again and tags the branch's last commit;
    refs/pipeline/untagged/<version>/commit   the branch was not sent (no access, no network, a run stopped while it
                                              waited): the close goes on without the tag, and this is the commit it
                                              belongs on.
- Run again after the second kind, it tags the marked commit, not the branch's last one: what the cleanup committed after the close does
  not belong to the version. When sending rewrote the marked commit, its copy on the branch is found by author, author
  date and subject, which a rebase keeps.
- The project's folder may be on another branch by then, the next iteration open in it: the branch is sent from a
  temporary worktree, so neither the branch nor an uncommitted file here changes. One left by a killed run is removed
  by the next: it is known by its folder's name, other worktrees are not touched.
- --local: the user will never send this branch from here and said yes to a tag on this machine alone. Only for a
  marked version. --forget: the user said yes to leaving the version without a tag; the mark goes, nothing else.
A tag origin already has is taken from there, also with --local, never placed a second time on another commit. A version
whose summary was not committed on this machine gets no tag here: its owner may hold one not pushed yet. Never pushes a
tag.

Exit 0: the tag stands (--forget: the mark is gone); 1: not sent; 2 and 3: push_branch.py's (others' commits conflict; a document's
form is broken); 4: the close has not come to the tag, or the arguments are wrong. Standard library only.
"""
from __future__ import annotations

import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MARK = "refs/pipeline/untagged/"
TREE = "dev-pipeline-tag-"   # the temporary worktree's folder: <TREE><version>-<pid>-…


class Stopped(Exception):
    """The run was told to end (a tool's time limit sends SIGTERM): leave the mark and remove the worktree first."""


def git(root: Path, *args: str) -> tuple[int, str]:
    p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return p.returncode, p.stdout.strip()


def stop(text: str, code: int) -> None:
    print(f"tag: {text}")
    sys.exit(code)


def before_tag(root: Path, version: str) -> list[str]:
    """The lines of close_iteration.py that hold the tag back: steps 0–3, and the full test set of step 4."""
    out = subprocess.run([sys.executable, str(HERE / "close_iteration.py"), str(root), "--version", version],
                         capture_output=True, text=True)
    lines = out.stdout.splitlines()
    if not any(re.match(r"\S+ 4 метка", l) for l in lines):
        return [(out.stdout + out.stderr).strip()[-600:] or "close_iteration.py не ответил"]
    return [l for l in lines if re.match(r"✗ [0-3] ", l) or re.match(r"✗ 4 .*Полный набор", l)]


def clear_left(root: Path, version: str) -> None:
    """Remove the worktree a killed run of this script left for this version — git would refuse the branch to the next."""
    for line in git(root, "worktree", "list", "--porcelain")[1].splitlines():
        m = re.fullmatch(rf"worktree (.*/{TREE}{re.escape(version)}-(\d+)-[^/]*/tree)", line)
        if not m:
            continue
        try:
            os.kill(int(m.group(2)), 0)
        except ProcessLookupError:
            git(root, "worktree", "remove", "--force", m.group(1))
            shutil.rmtree(Path(m.group(1)).parent, ignore_errors=True)
        except OSError:
            pass   # alive, another user's
        else:
            stop(f"эту метку уже ставит другой запуск (процесс {m.group(2)}) — дождитесь его", 4)


def send(root: Path, branch: str, version: str) -> int:
    """push_branch.py on that branch — here when it is checked out here, else in a temporary worktree."""
    push = lambda where: subprocess.run([sys.executable, str(HERE / "push_branch.py"), str(where)]).returncode
    if git(root, "symbolic-ref", "-q", "--short", "HEAD")[1] == branch:
        return push(root)
    with tempfile.TemporaryDirectory(prefix=f"{TREE}{version}-{os.getpid()}-") as t:
        tree = Path(t) / "tree"
        try:
            p = subprocess.run(["git", "-C", str(root), "worktree", "add", "-q", str(tree), branch], capture_output=True, text=True)
            if p.returncode:
                stop(f"не открыть ветку {branch} рядом: {p.stderr.strip()}", 4)
            return push(tree / git(root, "rev-parse", "--show-prefix")[1])
        finally:
            git(root, "worktree", "remove", "--force", str(tree))


def take_from_origin(root: Path, tag: str) -> bool:
    """The tag origin already has, fetched; False when it has none or does not answer."""
    if git(root, "remote", "get-url", "origin")[0]:
        return False
    try:
        return subprocess.run(["git", "-C", str(root), "fetch", "-q", "origin", f"refs/tags/{tag}:refs/tags/{tag}"],
                              capture_output=True, stdin=subprocess.DEVNULL, timeout=30).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def closed_elsewhere(root: Path, branch: str, version: str) -> str:
    """Who committed the iteration's summary, when that was not done on this machine; "" when it was, or there is none.
    This machine's commits are in the branch's reflog; author, author date and subject outlive a rebase."""
    key = "%an%x09%at%x09%s"
    _, mine = git(root, "log", "-1", f"--format={key}", branch, "--", f"documentation/plans/{version}/summary.md")
    _, log = git(root, "log", "-g", f"--format=%gs%x09{key}", branch, "--")
    here = {l.split("\t", 1)[1] for l in log.splitlines() if l.startswith("commit")}
    return mine.split("\t", 1)[0] if mine and mine not in here else ""


def on_branch(root: Path, commit: str, branch: str) -> str:
    """The commit itself when the branch has it, else its copy there after a rebase — or of the nearest earlier commit
    that has one: a commit that became empty is dropped. "" when nothing matches."""
    if git(root, "merge-base", "--is-ancestor", commit, branch)[0] == 0:
        return commit
    key = "--format=%H%x09%an%x09%at%x09%s"
    rows = lambda *rev: [l.split("\t", 1) for l in git(root, "log", key, "-n", "500", *rev)[1].splitlines()]
    copies: dict = {}
    for sha, k in rows(branch):   # newest first: of two commits alike the later one, the close is the end of the work
        copies.setdefault(k, sha)
    return next((copies[k] for _, k in rows("--first-parent", commit) if k in copies), "")


def main() -> None:
    args = sys.argv[1:]
    local, forget = "--local" in args, "--forget" in args
    args = [a for a in args if a not in ("--local", "--forget")]
    version = next((a for a in args if re.fullmatch(r"\d+\.\d+\.\d+", a)), "")
    root = Path(next((a for a in args if a != version), ".")).resolve()
    if not version:
        m = re.fullmatch(r"iteration/(\d+\.\d+\.\d+)", git(root, "symbolic-ref", "-q", "--short", "HEAD")[1])
        if not m:
            stop("назовите версию: tag_iteration.py <проект> <версия>", 4)
        version = m.group(1)
    branch, tag = f"iteration/{version}", f"v{version}"
    opened, fixed = f"{MARK}{version}/open", f"{MARK}{version}/commit"
    marked = git(root, "rev-parse", "-q", "--verify", fixed)[1]
    started = git(root, "rev-parse", "-q", "--verify", opened)[0] == 0

    def unmark() -> None:
        for ref in (opened, fixed):
            git(root, "update-ref", "-d", ref)

    def place(commit: str, note: str) -> None:
        if git(root, "tag", tag, commit)[0]:
            stop(f"git не поставил метку {tag} на {commit[:8]}", 4)
        unmark()
        stop(f"метка {tag} поставлена на {commit[:8]}{note}", 0)

    if forget:
        unmark()
        stop(f"напоминание о метке {tag} снято, метка не ставилась", 0)
    if git(root, "rev-parse", "-q", "--verify", f"refs/tags/{tag}")[0] == 0:
        unmark()
        stop(f"метка {tag} уже стоит", 0)
    if local and not (marked or started):
        stop(f"--local только завершает закрытие, которое остановилось перед меткой; у {version} такого следа нет", 4)
    if take_from_origin(root, tag):
        unmark()
        stop(f"метка {tag} уже есть в origin — взята оттуда", 0)
    if local and marked:
        place(marked, " только на этой машине, ветка не отправлена")
    if git(root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}")[0]:
        stop(f"ветки {branch} здесь нет" + ("; с согласия пользователя метку ставит --local" if marked else ""), 4)
    if not (marked or started):
        owner = closed_elsewhere(root, branch, version)
        if owner:
            stop(f"версию {version} закрывали не на этой машине, а метки {tag} нет ни здесь, ни в origin. Вторую не ставлю: "
                 f"у того, кто закрывал ({owner}), она может стоять неотправленной — попросите выполнить "
                 f"git push origin {tag}", 4)
    tip = git(root, "rev-parse", branch)[1]
    if not marked:
        left = before_tag(root, version)
        if left:
            stop("рано — закрытие не дошло до метки:\n" + "\n".join(left), 4)
        if local:
            place(tip, " только на этой машине, ветка не отправлена")
        git(root, "update-ref", opened, tip)
    clear_left(root, version)

    def told(*_: object) -> None:
        raise Stopped

    for s in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(s, told)
    try:
        code = send(root, branch, version)
    except Stopped:
        code = 1
        print("tag: запуск остановлен, не дождавшись отправки")
    now = git(root, "rev-parse", branch)[1]
    if code == 1:
        commit = (on_branch(root, marked, branch) or marked) if marked else now
        git(root, "update-ref", fixed, commit)
        git(root, "update-ref", "-d", opened)
        stop(f"метка {tag} не поставлена — ветка не отправлена; след оставлен, следующие сессии напомнят", 1)
    if code:
        stop(f"метка {tag} не поставлена — сначала решить то, что выше, потом запустить эту команду снова", code)
    if not marked and now != tip:
        left = before_tag(root, version)
        if left:
            stop("ветка отправлена, но с чужими коммитами закрытие снова не готово к метке:\n" + "\n".join(left), 4)
    commit = on_branch(root, marked, branch) if marked else now
    if not commit:
        stop(f"на ветке {branch} не нашёлся коммит, на котором закрыли версию ({marked[:8]}): покажите пользователю "
             "последние коммиты и спросите, на какой поставить метку", 4)
    origin = git(root, "remote", "get-url", "origin")[0] == 0
    place(commit, f"; отправляет её пользователь: git push origin {tag}" if origin else "")


if __name__ == "__main__":
    main()
