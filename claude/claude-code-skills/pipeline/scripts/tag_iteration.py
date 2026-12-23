#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Send an iteration's branch and place its tag v<version> (pipeline → End of the pipeline, step 4) — at the close, or
later, when the branch could not be sent at the close.

    python3 tag_iteration.py [<project dir>] [<version>] [--local | --forget] [--new]

Why one command: sending may move this branch's commits on top of others', which makes new commits of them; a tag placed
before that stays on a commit the branch no longer has. So the branch goes first (push_branch.py), the tag after it.
- At the close it first wants steps 0–3 of close_iteration.py and the finished full test set, before the push and, when
  the push brought others' commits, after it. They are read on the version's own branch, whatever is open here.
- From here until the tag stands a mark says the close did not reach its end, whatever stopped it. A mark is a ref of this
  machine; it outlives the cleanup of the working files and goes away with the tag. Two kinds:
    refs/pipeline/untagged/<version>/open     stopped before the tag on others' conflicting commits, a document's form,
                                              steps 0–3 or a killed run: the session fixes it, the next run checks the
                                              steps again and tags the branch's last commit;
    refs/pipeline/untagged/<version>/commit   the branch was not sent (no access, no network, a run stopped while it
                                              waited): the close goes on without the tag, and this is the commit that was
                                              checked and closed.
  where_am_i.py and open_iteration.py remind by the mark, and, with none, by the last closed version that has no tag here nor on
  origin (where_am_i.lost_tag): a session cut off before this command leaves no mark.
- Run again after the second kind, it tags the marked commit, not the branch's last one: what the cleanup committed after the
  close does not belong to the version. When sending rewrote the marked commit, its copy on the branch is found by author, author
  date and subject, which a rebase keeps — and the copy stands on whatever colleagues had sent. The code of the two is compared
  (after_work.changed): different — or the commit itself has no copy — and nothing is tagged: a tag names code somebody
  checked, so the user decides, and on a yes the tag is placed by hand with the command printed.
- The project's folder may be on another branch by then, the next iteration open in it: the branch is read and sent from a
  temporary worktree, so neither the branch nor an uncommitted file here changes. One left by a killed run is removed
  by the next: it is known by its folder's name, other worktrees are not touched.
- The tag stands already: it says what origin has under that name — the same, nothing yet, another commit — and whether the
  tagged commit is on the branch origin has. This is how the close learns that the user's push of the tag arrived.
- --local: the user will never send this branch from here and said yes to a tag on this machine alone. Only for a
  marked version. --forget: the user said yes to leaving the version without a tag; the mark goes, and the refusal is
  written into "declined" of documentation/.dev-pipeline.json, or the missing tag would be named for ever.
A tag origin already has is taken from there, also with --local, never placed a second time on another commit. A version
whose summary was not committed on this machine gets no tag here: its owner may hold one not pushed yet. Never pushes a
tag.
The branch merged and deleted: nothing is tagged, the user is asked with the commit that first brought the summary — not its last
edit, the user fills its tables long after the release — and with the version's fixes after it, where git shows them (merged_away).

Exit 0: the tag stands (--forget: the refusal is recorded); 1: not sent; 2 and 3: push_branch.py's (others' commits conflict, or a rebase
or a merge stands halfway; a document's form is broken), 2 before anything is done: project_scope.py asks which project; 4: the close has not come to the tag, the user has something to decide, or the arguments are wrong.
Standard library only.
"""
from __future__ import annotations

import contextlib
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import after_work  # noqa: E402 — which files count as code, and how two commits of it differ
import project_scope  # noqa: E402
import subsessions  # noqa: E402 — the project's answers file
import where_am_i as w  # noqa: E402
sys.path.insert(0, str(HERE.parent.parent / "work" / "scripts"))
import plan_state  # noqa: E402 — which branch is the main one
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


def before_tag(root: Path, where: Path, version: str) -> list[str]:
    """The lines of close_iteration.py that hold the tag back: steps 0–3, and the full test set of step 4. Read where the version's
    branch is checked out; the kit is not in git, so a temporary worktree borrows the project's own for the while."""
    kit, lent = root / "release" / version, where / "release" / version
    borrow = where != root and kit.is_dir() and not lent.exists()
    if borrow:
        lent.parent.mkdir(exist_ok=True)
        lent.symlink_to(kit)
    try:
        out = subprocess.run([sys.executable, str(HERE / "close_iteration.py"), str(where), "--version", version, "--new"],
                             capture_output=True, text=True)
    finally:
        if borrow:
            lent.unlink()   # the push that follows must see a clean tree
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


@contextlib.contextmanager
def tree_of(root: Path, branch: str, version: str):
    """The project's folder with that branch checked out: this one when the branch is open here, else a temporary worktree."""
    if git(root, "symbolic-ref", "-q", "--short", "HEAD")[1] == branch:
        yield root
        return
    with tempfile.TemporaryDirectory(prefix=f"{TREE}{version}-{os.getpid()}-") as t:
        tree = Path(t) / "tree"
        try:
            p = subprocess.run(["git", "-C", str(root), "worktree", "add", "-q", str(tree), branch], capture_output=True, text=True)
            if p.returncode:
                stop(f"не открыть ветку {branch} рядом: {p.stderr.strip()}", 4)
            yield tree / git(root, "rev-parse", "--show-prefix")[1]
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


def copies(root: Path, commit: str, branch: str) -> tuple[str, str]:
    """(the commit itself when the branch has it, else its copy there after a rebase; the copy of the nearest earlier commit when
    this one has none). A commit that became empty on others' work, or that a colleague sent too, is dropped by a rebase."""
    if git(root, "merge-base", "--is-ancestor", commit, branch)[0] == 0:
        return commit, ""
    key = "--format=%H%x09%an%x09%at%x09%s"
    rows = lambda *rev: [l.split("\t", 1) for l in git(root, "log", key, "-n", "500", *rev)[1].splitlines()]
    there: dict = {}
    for sha, k in rows(branch):   # newest first: of two commits alike the later one, the close is the end of the work
        there.setdefault(k, sha)
    mine = rows("--first-parent", commit)
    if mine and mine[0][1] in there:
        return there[mine[0][1]], ""
    return "", next((there[k] for _, k in mine if k in there), "")


def on_branch(root: Path, commit: str, branch: str) -> str:
    return copies(root, commit, branch)[0]


def named(root: Path, commit: str) -> str:
    return git(root, "log", "-1", "--format=%h («%s»)", commit)[1]


def listed(files: list[str]) -> str:
    return ", ".join(files[:10]) + (f" и ещё {len(files) - 10}" if len(files) > 10 else "")


def settle(root: Path, marked: str, branch: str, version: str) -> tuple[str, str]:
    """(the commit the tag belongs on, "") — or ("", what to ask the user): the code there is not the code that was closed."""
    tag = f"v{version}"
    commit, earlier = copies(root, marked, branch)
    again = f"python3 \"{Path(__file__).resolve()}\" \"{root}\" {version}"
    if not commit:
        differ = after_work.changed(root, marked, earlier) if earlier else []
        return "", (
            f"метка {tag} не поставлена — на ветке {branch} нет коммита, на котором закрыли версию: {named(root, marked)}. При переносе "
            "поверх чужих коммитов git его отбросил.\n"
            + (f"Ближайший более ранний, который на ветке есть, — {named(root, earlier)}; "
               + (f"код в нём другой: {listed(differ)}.\n" if differ else "сравнить их код не удалось.\n" if differ is None else
                  "код в нём тот же, но итога и отчётов может не быть.\n") if earlier else "")
            + f"Показать пользователю последние коммиты (git log --oneline -15 {branch}) и спросить: «На какой коммит ставим метку {tag}?»\n"
            f"Поставить: git tag {tag} <коммит> — и ещё раз запустить {again}")
    files = [] if commit == marked else after_work.changed(root, marked, commit)
    if files == []:
        return commit, ""
    brought = git(root, "log", "--right-only", "--cherry-pick", "--no-merges", "--format=%h %an: %s", f"{marked}...{commit}", "--",
                  *(files or []))[1].splitlines()
    return "", (
        f"метка {tag} не поставлена — "
        + (f"вместе с веткой в версию попал код, которого при закрытии не было: {listed(files)}.\n" if files else
           "не удалось сравнить код версии при закрытии и на отправленной ветке.\n")
        + f"Закрывали на {named(root, marked)}, на ветке {branch} это теперь {git(root, 'rev-parse', '--short', commit)[1]}.\n"
        + (f"Коммиты, которые его принесли: {'; '.join(brought[:5])}{f' и ещё {len(brought) - 5}' if len(brought) > 5 else ''}.\n" if brought else "")
        + f"Спросить пользователя: «В версию {version} попал код, который при закрытии никто не проверял. Ставим метку вместе с ним?»\n"
        f"  A. Да — git tag {tag} {commit[:12]}, потом ещё раз {again}\n"
        f"  B. Сначала проверить его — приёмка и аудит по этому коду (pipeline → references/two-checks.md), отчёты закоммитить на {branch}, "
        f"отправить её и поставить метку на её последний коммит: git tag {tag} {branch}")


def merged_away(root: Path, version: str) -> str:
    """The question about the tag of a version whose branch is gone; "" — its summary is nowhere here. The version ends where its
    branch was merged, or at the last commit that names it (Plan-Unit) — a merge without a merge commit leaves only that."""
    tag, again = f"v{version}", "Потом ещё раз эта команда: скажет, как отправить метку."
    # -m: a summary that only the merge commit itself brought is seen too; the oldest one, for it may have been removed and put back.
    # The main branch first: on another branch a merge of main looks like the merge that took the version in
    for ref in [*plan_state.main_refs(root), "HEAD"]:
        came = git(root, "log", "-m", "--diff-filter=A", "--format=%H", ref, "--", f"documentation/plans/{version}/summary.md")[1].split()
        if came:
            break
    else:
        return ""
    first = end = came[-1]
    within = lambda a, b: git(root, "merge-base", "--is-ancestor", a, b)[0] == 0
    for line in git(root, "rev-list", "--merges", "--parents", "--topo-order", "--reverse", "--ancestry-path", f"{first}..{ref}")[1].splitlines():
        main, *sides = line.split()[1:]
        if not within(first, main):   # the merge that took the version in; one of main into the branch has the summary on this side
            end = next(s for s in sides if within(first, s))
            break
    mark = f"^Plan-Unit: *{re.escape(version)}/"
    last = git(root, "log", "-1", "--topo-order", "--format=%H", f"--grep={mark}", f"{end}..{ref}")[1]
    alien = git(root, "log", "--no-merges", "--topo-order", "--invert-grep", f"--grep={mark}", "--format=%h «%s»",
                f"{end}..{last}")[1].splitlines() if last else []
    end = last or end
    short = lambda c: git(root, "rev-parse", "--short", c)[1]
    late = after_work.changed(root, first, end) if end != first else []
    if not late:
        return (f"Итог версии впервые появился в коммите {named(root, first)}. В метку войдёт код на этот коммит и ничего из того, что закоммитили "
                "позже; исправлений самой версии после него git не показывает.\n"
                f"Показать это пользователю и спросить: «Ставим метку {tag} на коммит с итогом версии?»\n"
                f"  A. Да — git tag {tag} {short(first)}. {again}\n"
                "  B. Метка не нужна — эта же команда с --forget")
    return (f"Итог версии впервые появился в коммите {named(root, first)}, но после него в версии ещё правили код: {listed(late)}. "
            f"Последний коммит версии — {named(root, end)}.\n"
            f"Показать это пользователю и спросить: «После итога версии {version} были исправления. На какой коммит ставим метку {tag}?»\n"
            f"  A. На последний коммит версии, вместе с исправлениями (рекомендую) — git tag {tag} {short(end)}. {again}\n"
            + (f"     Вместе с ним войдут коммиты без пометки этой версии: {'; '.join(alien[:5])}"
               f"{f' и ещё {len(alien) - 5}' if len(alien) > 5 else ''}.\n" if alien else "")
            + f"  B. На коммит с итогом, без исправлений — git tag {tag} {short(first)}. {again}\n"
            "  C. Метка не нужна — эта же команда с --forget")


def standing(root: Path, branch: str, tag: str) -> tuple[str, int]:
    """What origin says of a tag that stands here: (the words, the exit code — 4 when the user has something to decide)."""
    if git(root, "remote", "get-url", "origin")[0]:
        return "", 0
    here = git(root, "rev-parse", f"refs/tags/{tag}^{{commit}}")[1]
    mine, ours = f"refs/tags/{tag}", f"refs/heads/{branch}"
    said = w.ask_origin(root, mine, mine + "^{}", ours, wait=10)
    if said is None:
        return "; дошла ли она до origin, не проверено: сервер не ответил — запустить эту команду ещё раз, когда он будет доступен", 0
    theirs = said.get(mine + "^{}") or said.get(mine, "")   # an annotated tag has a sha of its own; its commit is what counts
    if theirs and theirs != here:
        return (f", но в origin под этим именем другая: там коммит {theirs[:8]}, здесь {here[:8]}. Ничего не отправлять и не удалять: "
                "показать пользователю оба коммита и спросить, какая метка верная.\n"
                f"  Та, что в origin, — git tag -d {tag}, потом ещё раз эта команда: возьмёт её оттуда.\n"
                f"  Та, что здесь, — её отправляет пользователь, заменяя прежнюю: git push --force origin refs/tags/{tag}"), 4
    text = "; в origin она есть" if theirs else f"; в origin её ещё нет, отправляет её пользователь: git push origin {tag}"
    head, seen = said.get(ours, ""), f"refs/remotes/origin/{branch}"
    within = lambda a, b: git(root, "merge-base", "--is-ancestor", a, b)[0] == 0
    if not head:
        return text + f"; ветки {branch} в origin нет — так и должно быть, если её удалили после слияния", 0
    if within(here, head) or within(here, seen):   # seen: a colleague sent more since, and nobody rewrites this branch
        return text + f"; её коммит {here[:8]} лежит в origin/{branch}", 0
    if git(root, "cat-file", "-e", f"{head}^{{commit}}")[0]:
        return text + f"; лежит ли её коммит в origin/{branch}, не видно: там новые коммиты — git fetch origin и ещё раз эта команда", 0
    if within(head, here):
        return text + f"; ветка в origin отстаёт от метки — отправить её: push_branch.py на ветке {branch}", 0
    if theirs:   # others may have taken the version by it already
        return text + f", но её коммита {here[:8]} в origin/{branch} нет: ветку после метки переложили. Отправленную метку не двигать", 0
    copy = on_branch(root, here, head)
    differ = after_work.changed(root, here, copy) if copy else []
    return (f", но её коммита {here[:8]} в origin/{branch} нет: ветку после метки переложили поверх чужих коммитов. В origin метки ещё нет, "
            "поэтому её можно переставить — спросить пользователя.\n"
            + (f"  Тот же коммит на ветке — {copy[:12]}" + (f", но вместе с ним пришёл код, которого при закрытии не было: {listed(differ)}" if differ
               else "" if differ == [] else ", сравнить код не удалось") + f". После «да»: git tag -f {tag} {copy[:12]}" if copy else
               f"  Его копии на ветке нет: показать последние коммиты (git log --oneline -15 origin/{branch}) и спросить, на какой ставить")
            + ", потом ещё раз эта команда"), 4


def refuse(root: Path, version: str) -> str:
    """Write down that this version stays without a tag, and commit it unless main is open: nothing is committed there, and
    open_iteration.py takes the file along to the next branch."""
    said = (w.answers(root) or {}).get("declined", [])
    line = f"{version} · метка · пользователь отказался"
    if not isinstance(said, list) or not w.no_tag(root, version) and not subsessions.record(root, "declined", [*said, line]):
        stop(f"отказ не записан — {subsessions.MARK} испорчен: поправить его и запустить снова", 4)
    if not git(root, "status", "--porcelain", "--", subsessions.MARK)[1]:
        return ""
    if git(root, "symbolic-ref", "-q", "--short", "HEAD")[1] in ("", "main", "master"):
        return f"; {subsessions.MARK} не закоммичен — его закоммитит open_iteration.py, открывая следующую итерацию"
    git(root, "add", "--", subsessions.MARK)
    code, _ = git(root, "commit", "-q", "-m", f"chore: версия {version} остаётся без метки", "--", subsessions.MARK)
    return f"; закоммитить {subsessions.MARK} по его пути" if code else ""


def main() -> None:
    args = sys.argv[1:]
    local, forget = "--local" in args, "--forget" in args
    new, args = "--new" in args, [a for a in args if a not in ("--local", "--forget", "--new")]
    version = next((a for a in args if re.fullmatch(r"\d+\.\d+\.\d+", a)), "")
    root = project_scope.resolve(next((a for a in args if a != version), "."), new)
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

    if git(root, "rev-parse", "-q", "--verify", f"refs/tags/{tag}")[0] == 0:
        unmark()
        text, code = standing(root, branch, tag)
        stop(f"метка {tag} уже стоит" + text, code)
    if forget:
        if not (marked or started) and version not in w.closed_versions(root):
            stop(f"закрытой версии {version} здесь нет — отказываться не от чего", 4)
        note = refuse(root, version)
        unmark()
        stop(f"версия {version} остаётся без метки: отказ записан, напоминаний больше не будет" + note, 0)
    if local and not (marked or started):
        stop(f"--local только завершает закрытие, которое остановилось перед меткой; у {version} такого следа нет", 4)
    if take_from_origin(root, tag):
        unmark()
        stop(f"метка {tag} уже есть в origin — взята оттуда", 0)
    here = git(root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}")[0] == 0
    if local and marked:
        commit, ask = settle(root, marked, branch, version) if here else (marked, "")
        if ask:
            stop(ask, 4)
        place(commit, " только на этой машине, ветка не отправлена")
    if not here:
        away = git(root, "rev-parse", "-q", "--verify", f"refs/remotes/origin/{branch}")[0] == 0
        ask = "" if marked or away else merged_away(root, version)
        stop(f"ветки {branch} здесь нет" + (
            "; с согласия пользователя метку ставит --local" if marked else
            f", а в origin она есть. Создать её, не переключаясь: git branch --track {branch} origin/{branch} — и запустить снова" if away else
            f" и в origin не видно — похоже, её слили и удалили. Метка {tag} не поставлена.\n{ask}" if ask else ""), 4)
    if not (marked or started):
        owner = closed_elsewhere(root, branch, version)
        if owner:
            stop(f"версию {version} закрывали не на этой машине, а метки {tag} нет ни здесь, ни в origin. Вторую не ставлю: "
                 f"у того, кто закрывал ({owner}), она может стоять неотправленной — попросите выполнить "
                 f"git push origin {tag}", 4)
    tip = git(root, "rev-parse", branch)[1]
    clear_left(root, version)

    def told(*_: object) -> None:
        raise Stopped

    for s in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(s, told)
    checked = bool(marked)
    try:
        with tree_of(root, branch, version) as where:
            if not marked:
                left = before_tag(root, where, version)
                if left:
                    stop("рано — закрытие не дошло до метки:\n" + "\n".join(left), 4)
                if local:
                    place(tip, " только на этой машине, ветка не отправлена")
                git(root, "update-ref", opened, tip)
                checked = True
            code = subprocess.run([sys.executable, str(HERE / "push_branch.py"), str(where), "--new"]).returncode
            now = git(root, "rev-parse", branch)[1]
            if not code and not marked and now != tip:
                left = before_tag(root, where, version)
                if left:
                    stop("ветка отправлена, но с чужими коммитами закрытие снова не готово к метке:\n" + "\n".join(left), 4)
    except Stopped:
        if not checked:
            stop(f"запуск остановлен до проверки закрытия, метка {tag} не поставлена — запустить снова", 1)
        code = 1
        print("tag: запуск остановлен, не дождавшись отправки")
    if code == 1:   # the commit that was checked, not what the branch became: a rebase before the refused push may have brought code
        git(root, "update-ref", fixed, marked or tip)
        git(root, "update-ref", "-d", opened)
        stop(f"метка {tag} не поставлена — ветка не отправлена; след оставлен, следующие сессии напомнят", 1)
    if code:
        stop(f"метка {tag} не поставлена — сначала решить то, что выше, потом запустить эту команду снова", code)
    commit, ask = settle(root, marked, branch, version) if marked else (now, "")
    if ask:
        stop(ask, 4)
    origin = git(root, "remote", "get-url", "origin")[0] == 0
    place(commit, f"; отправляет её пользователь: git push origin {tag} — потом запустить эту команду ещё раз: скажет, дошла ли метка"
          if origin else "")


if __name__ == "__main__":
    main()
