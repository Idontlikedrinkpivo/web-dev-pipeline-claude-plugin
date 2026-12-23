"""Send the iteration branch, everything committed on it — at every stage's close and at every stop.

    python3 push_branch.py [<project dir>] [--own <path>…] [--new]

Pushes the current branch to `origin` only when all of these hold, and says in one line what it did:
- the branch is an iteration branch, `iteration/<version>` — never `main`, never another branch;
- the project has a remote named `origin`.
It sends only what is committed and commits nothing itself: in 2.3.0 it committed 336 files of documentation/plans
on its own — older versions' reports, archive/, docx, json — and pushed them (the user: send only what is committed).
Uncommitted files never stop it: the nested sessions of an iteration share one folder, so a file lying there is
usually another session's work in progress, and refusing over it kept up to 14 finished commits on one machine for
hours (Дашборд руководителя 1.3.0, five sessions). After the push it lists what under documentation/ stayed out: the
session commits its own of them by their paths and runs the script again, and leaves the others to whoever owns them.
For this iteration's reports — the `.md` files of documentation/plans/<version>/ and the `.patch` files of its unfinished
work (save_patch.py) — it prints the commit command (pipeline → references/service-version.md → The iteration's files in git).
--own names the reports the closing stage wrote itself, by their paths from the project folder: without them the stage did
not reach the others, so one that is missing or differs from the last commit — not added, only staged, ignored by git — is
exit 4: nothing is sent, and the command that commits it is printed. Everyone else's files are still only named.
Nothing uncommitted is ever stashed: the rebase is then skipped (it would need `--autostash`, which would move another
session's files) and the push is tried as it is; a clean tree is rebased without `--autostash`. Without a remote there
is nowhere to send, and it says only that.

A rebase, a merge, a cherry-pick, a revert or `git am` left halfway in this checkout (a bisect too, when it took the branch
off) is exit 2 before anything else: a stopped rebase hides the branch's name, a stopped merge would send the commits
without the work it holds, and both once ended with exit 0. Nothing is sent, continued or undone: it may be another
session's.

When `origin` already has the branch, it first takes the others' commits (`git pull --rebase`); a rebase that stops
on a conflict is undone (`git rebase --abort`) and the script stops with exit 2 — the session asks the user. So exit 2
has three meanings, and the line says which: several projects in the repository and none named (project_scope.py), an operation
somebody left unfinished, or others' commits that conflict. A conflict
only in the generated site documentation/_web-docs/ is not the user's: the upstream version of those files is taken, the
rebase goes on, the site is rebuilt once from the merged documents (docs-site/scripts/rebuild.py) and committed alone —
a build that fails commits nothing, is said with its reason and does not stop the push; other conflicts are the
user's. A push
the remote refuses (no access, no network, a branch moved meanwhile) is exit 1 with the reason and the command to
run by hand; the stage goes on, it is not a stop. Exit 3: a contract document the push carries fails
doc-versioning/scripts/doc_check.py (its lines are printed) — nothing is pushed until it is fixed;
or a unit's findings (`U<n>-returned.md`) quote what looks like a secret. Never `--force`,
never a tag. Exit 4: a report named with --own is not in git. Exit 0: pushed and confirmed, or nothing to push.
A call it cannot read is exit 1: 2 is a question to the user.
A push counts as sent only when `git ls-remote origin refs/heads/<branch>` afterwards returns the sha of HEAD (exit 1
with the command to check otherwise, also when git printed «Everything up-to-date» although commits were ahead):
a push's own output proves nothing — the 2.2.1 run took «Everything up-to-date» for success and the commit was not there.
Standard library only.
"""
from __future__ import annotations

import argparse
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import project_scope  # noqa: E402

SITE = "documentation/_web-docs"
REPORTS = (".md", ".patch")   # what of documentation/plans/<version>/ is the iteration's reports
# the caller's pathspec settings would change what the names below match
ENV = {**{k: v for k, v in os.environ.items() if not k.endswith("_PATHSPECS")}, "GIT_EDITOR": "true"}


def raw(root: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)


def git(root: str, *args: str) -> tuple[int, str]:
    p = raw(root, *args)
    return p.returncode, (p.stdout + p.stderr).strip()


def unfinished(root: str, branch: str) -> tuple[str, str, str] | None:
    """(what stands halfway in this checkout, the command that finishes it, the one that undoes it)."""
    code, folder = git(root, "rev-parse", "--absolute-git-dir")
    if code:
        return None
    here = Path(folder)
    both = lambda what, name: (what, f"git {name} --continue", f"git {name} --abort")
    if (here / "rebase-apply/applying").exists():
        return both("наложение патчей из писем", "am")
    if (here / "rebase-merge").exists() or (here / "rebase-apply").exists():
        return both("ребейз", "rebase")
    if (here / "MERGE_HEAD").exists():
        return both("слияние", "merge")
    try:   # a series: its stopped commit may be committed by hand already, the rest still waits
        waits = (here / "sequencer/todo").read_text(encoding="utf-8", errors="replace").split(maxsplit=1)[:1]
    except OSError:
        waits = []
    if (here / "CHERRY_PICK_HEAD").exists() or waits in (["pick"], ["p"]):
        return both("перенос коммита", "cherry-pick")
    if (here / "REVERT_HEAD").exists() or waits == ["revert"]:
        return both("отмена коммита", "revert")
    if branch == "HEAD" and (here / "BISECT_LOG").exists():   # begun and still on the branch, it is in nobody's way
        return "поиск коммита (git bisect)", "git bisect good/bad", "git bisect reset"
    return None


def changed(root: str, *paths: str) -> list[tuple[str, str, str]]:
    """[(git's two letters, the path from the project folder, the former path of a renamed file)] of what is not committed."""
    prefix = raw(root, "rev-parse", "--show-prefix").stdout.rstrip("\n")   # git counts these paths from the repository's root
    here = lambda p: p[len(prefix):] if p.startswith(prefix) else os.path.relpath(p, prefix or ".")
    fields = iter(raw(root, "--literal-pathspecs", "status", "--porcelain", "-z", "--untracked-files=all", "--", *paths).stdout.split("\0"))
    rows = []
    for f in fields:
        if f:
            rows.append((f[:2], here(f[3:]), here(next(fields)) if "R" in f[:2] or "C" in f[:2] else ""))
    return rows


def commit_command(root: str, version: str, add: list[str], paths: list[str], hidden: list[str] = ()) -> str:
    """One line to paste where this script was called: add these, commit exactly these paths."""
    g = "git" if os.path.realpath(root) == os.path.realpath(".") else f"git -C {shlex.quote(os.path.abspath(root))}"
    line = lambda names: " ".join(map(shlex.quote, names))
    parts = [f"{g} add -- {line(add)}"] * bool(add) + [f"{g} add -f -- {line(hidden)}"] * bool(hidden)
    return " && ".join([*parts, f'{g} commit -q -m "chore: отчёты итерации {version}" -- {line(paths)}'])


def own_missing(root: str, branch: str, own: list[str]) -> str:
    """What keeps the stage's own reports out of git, with the command that commits them; "" — all are in the last commit."""
    rows, add, hidden = [], [], []
    for given in own:
        full = Path(root, given)
        name = os.path.relpath(os.path.join(os.path.realpath(full.parent), full.name), os.path.realpath(root))
        if full.is_dir():
            rows.append(f"{given} — это папка, назвать нужно файл")
        elif not full.is_file():
            rows.append(f"{given} — файла нет: отчёт не написан или назван не тот путь")
        else:
            known = raw(root, "--literal-pathspecs", "ls-files", "-z", "--", name)
            if known.returncode:
                rows.append(f"{given} — лежит вне репозитория")
            elif known.stdout:
                if changed(root, name):
                    rows.append(f"{given} — не закоммичен")
                    add.append(name)
            else:
                rule = raw(root, "check-ignore", "-v", "--", name).stdout.split("\t")[0]
                rows.append(f"{given} — исключён из git ({rule}): если так решил пользователь, не называть его в --own" if rule
                            else f"{given} — не закоммичен")
                (hidden if rule else add).append(name)
    if not rows:
        return ""
    text = "push: не отправлено — отчёт этого этапа не в git:\n" + "\n".join(f"  · {r}" for r in rows)
    if add or hidden:
        text += ("\nЗакоммитить свой отчёт и запустить снова:\n  "
                 + commit_command(root, branch.split("/", 1)[1], add, [*add, *hidden], hidden))
    return text


def rebase_onto(root: str, upstream: str, site: str) -> tuple[int, str, bool]:
    """Rebase; a stop with conflicts only under the generated site takes the upstream side and goes on.

    `root` and `site` are the repository's: git names the files of a conflict from its root. Returns (code, output, site_resolved). During a rebase «ours» is the upstream being replayed onto."""
    code, out = git(root, "rebase", upstream)
    resolved = False
    while code:
        paths = [x for x in raw(root, "diff", "--name-only", "-z", "--diff-filter=U").stdout.split("\0") if x]
        if not paths or not all(x.startswith(site + "/") for x in paths):
            return code, out, resolved
        for x in paths:
            if git(root, "checkout", "--ours", "--", x)[0]:
                git(root, "rm", "-q", "--", x)  # the upstream deleted the page
        git(root, "add", "-A", "--", site)
        resolved = True
        code, out = git(root, "rebase", "--continue")
        if code and not git(root, "diff", "--name-only", "--diff-filter=U")[1]:
            code, out = git(root, "rebase", "--skip")  # the commit held only the site and is now empty
    return 0, out, resolved


def rebuild_site(root: str) -> None:
    """After a site conflict: one rebuild of the site from the merged documents and a commit of it alone. The push never
    waits for a site that did not build: that is said with the reason, nothing of it is committed, the push goes on."""
    script = Path(__file__).resolve().parents[2] / "docs-site" / "scripts" / "rebuild.py"
    taken = "push: конфликт только в сайте документации — взят вариант с сервера"
    left = "документы и код отправляю, сайт пересоберите позже"
    if not script.exists():
        print(f"{taken}; сайт НЕ пересобран: rebuild.py не найден; {left}")
        return
    # The merged pages come from two builds, yet the fingerprint may have merged cleanly and match: void its documents
    # line, so the check rebuilds. The contract's line stays — an unchanged API page is kept, also without Node.
    mark = Path(root, SITE, "assets", "sources.txt")
    if mark.exists():
        mark.write_text(re.sub(r"(?m)^docs .*", "docs -", mark.read_text(encoding="utf-8")), encoding="utf-8")
    r = subprocess.run([sys.executable, str(script), root, "--wait", "--report"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode:
        lines = (r.stdout + r.stderr).strip().splitlines()
        reason = lines[-1].split("Причина: ", 1)[-1] if lines else f"код {r.returncode}"
        git(root, "checkout", "-q", "--", f"{SITE}/assets/sources.txt")
        print(f"{taken}; сайт НЕ пересобран: {reason}; {left}")
        return
    table = re.search(r"API: (таблица операций.*?) · ids", r.stdout)
    print(f"{taken}, сайт пересобран" + (f"; страница API — {table[1]}, а не интерактивная" if table else ""))
    if git(root, "status", "--porcelain", "--", SITE)[1]:
        git(root, "add", "-A", "--", SITE)
        git(root, "commit", "-q", "-m", "docs: сайт документации (после слияния)", "--", SITE)


def form_problems(root: str, upstream: str | None) -> str:
    """doc_check.py over the contract documents this push carries: a document with a broken form is not final."""
    base = upstream or next((b for b in ("origin/main", "main", "origin/master", "master")
                             if git(root, "rev-parse", "-q", "--verify", b)[0] == 0), None)
    if not base:
        return ""
    names = raw(root, "diff", "--name-only", "--relative", "-z", f"{base}...HEAD", "--", "documentation").stdout
    docs = sorted({n for n in names.split("\0") if n and not n.startswith(("documentation/plans/", "documentation/_web-docs/"))})
    if not docs:
        return ""
    check = Path(__file__).resolve().parents[2] / "doc-versioning" / "scripts" / "doc_check.py"
    args = [sys.executable, str(check), root]
    for d in docs:
        args += ["--only", d]
    r = subprocess.run(args, capture_output=True, text=True)
    return "" if r.returncode == 0 else r.stdout.strip()


def quoted_secrets(root: str, upstream: str | None) -> list[str]:
    """«kind — file» in the units' findings this push carries: a reviewer quotes the very line it objects to. A value the
    code or the documents of the last commit hold goes with them anyway and is not counted."""
    base = upstream or next((b for b in ("origin/main", "main", "origin/master", "master")
                             if git(root, "rev-parse", "-q", "--verify", b)[0] == 0), None)
    names = raw(root, "diff", "--name-only", "--diff-filter=d", "-z", f"{base}...HEAD").stdout.split("\0") if base else []
    names = [n for n in names if re.search(r"(?:^|/)documentation/plans/.*-returned\.md$", n)]
    if not names:
        return []
    import save_patch
    save_patch.TOP = raw(root, "rev-parse", "--show-toplevel").stdout.rstrip("\n")
    blob = lambda ref, n: raw(save_patch.TOP, "rev-parse", "-q", "--verify", f"{ref}:{n}").stdout.strip()
    return save_patch.secrets({n: (blob(base, n), blob("HEAD", n)) for n in names}, names[0].split("documentation/plans/")[0] + "documentation/plans/")


def uncommitted_docs(root: str, branch: str) -> None:
    """Name what under documentation/ is not committed and so did not go, with the command for this iteration's own
    reports — the session runs it for its own files, this script commits nothing. Never a refusal."""
    rows = changed(root, "documentation")
    if not rows:
        return
    version = branch.split("/", 1)[1]
    mine = [r for r in rows if r[1].startswith(f"documentation/plans/{version}/") and r[1].endswith(REPORTS)]
    paths = lambda some: sorted({p for _, p, _ in some})
    other = [p for p in paths(rows) if p not in paths(mine)]
    print(f"push: в documentation/ не закоммичено {len(paths(rows))} файл(ов) — они не отправлены. Ваши среди них "
          "закоммитьте по путям и запустите снова; чужие не трогайте.")
    if mine:
        # git add refuses a file that is gone both from the disk and from the index; a renamed one goes with its former name
        add = [p for p in paths(mine) if os.path.lexists(os.path.join(root, p)) or any(r[1] == p and r[0][1] == "D" for r in mine)]
        whole = sorted({*paths(mine), *(old for _, _, old in mine if old)})
        print(f"Отчёты итерации {version} ({len(paths(mine))}) — уберите из команды те, что ведёт другая сессия:\n"
              f"  {commit_command(root, version, add, whole)}")
    if other:
        print("Не отчёты этой итерации — коммитит тот, чьи они (документ — его этап; чужое — пользователь):")
        for p in other[:40]:
            print(f"  · {p}")
        if len(other) > 40:
            print(f"  … и ещё {len(other) - 40}")


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        print(f"push: вызов не понят — {message}\npython3 push_branch.py [<папка проекта>] [--own <путь>…]")
        sys.exit(1)


def main() -> None:
    ask = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ask.add_argument("project", nargs="?", default=".")
    ask.add_argument("--own", nargs="+", action="extend", default=[], metavar="path")
    ask.add_argument("--new", action="store_true")
    call = ask.parse_args()
    root = str(project_scope.resolve(call.project, call.new))
    _, branch = git(root, "rev-parse", "--abbrev-ref", "HEAD")
    stands = unfinished(root, branch)
    if stands:
        what, finish, undo = stands
        print(f"push: идёт {what}: ничего не отправлено и не отменено; закончить (`{finish}`) или отменить (`{undo}`). "
              "Начато не в этом чате — не трогать: повторить позже, не сдвинулось — спросить пользователя.")
        sys.exit(2)
    if not branch.startswith("iteration/"):
        print(f"push: не отправляю — ветка {branch or '?'}, а отправляется только iteration/<версия>")
        sys.exit(0)
    lacking = own_missing(root, branch, call.own)
    if lacking:
        print(lacking)
        sys.exit(4)
    code, url = git(root, "remote", "get-url", "origin")
    if code:
        print("push: удалённого репозитория (origin) нет — отправлять некуда")
        sys.exit(0)
    manual = f"git pull --rebase origin {branch} && git push -u origin {branch}"
    fetched, out = git(root, "fetch", "origin", branch)
    # Uncommitted changes may be another session's work in this checkout: never stash them, skip the rebase.
    dirty = [l for l in git(root, "status", "--porcelain")[1].splitlines() if l.strip()]
    if fetched == 0 and dirty:
        print("push: в дереве незакоммиченные правки — ребейз пропущен, пробую отправить как есть")
    # nothing of others' to take — nothing to replay: a rebase would take apart a merge made here, a patch's tag (work → chat-change.md)
    if fetched == 0 and not dirty and git(root, "merge-base", "--is-ancestor", f"origin/{branch}", "HEAD")[0]:
        top, prefix = (raw(root, "rev-parse", x).stdout.rstrip("\n") for x in ("--show-toplevel", "--show-prefix"))
        code, out, site_fixed = rebase_onto(top, f"origin/{branch}", prefix + SITE)
        if code:
            git(root, "rebase", "--abort")
            clash = "\n".join(l for l in out.splitlines() if l.startswith("CONFLICT"))
            print(f"push: в origin/{branch} есть чужие коммиты, и они конфликтуют с этими — ничего не отправлено, "
                  f"ребейз отменён. Нужно решение пользователя.\n{clash}")
            sys.exit(2)
        if site_fixed:
            rebuild_site(root)
    ahead = git(root, "rev-list", "--count", f"origin/{branch}..HEAD")[1] if fetched == 0 else "?"
    if ahead == "0" and dirty and git(root, "rev-parse", "HEAD")[1] != git(root, "rev-parse", f"origin/{branch}")[1]:
        ahead = "?"  # not rebased and behind origin: let the push be refused, with the manual command
    if ahead == "0":
        print(f"push: origin/{branch} уже содержит всё закоммиченное — отправлять нечего")
        uncommitted_docs(root, branch)
        sys.exit(0)
    bad = form_problems(root, f"origin/{branch}" if fetched == 0 else None)
    if bad:
        print("push: не отправлено — у отправляемых документов ошибки формы (doc_check.py); исправьте, закоммитьте "
              "и отправьте снова:\n" + bad)
        sys.exit(3)
    leaks = quoted_secrets(root, f"origin/{branch}" if fetched == 0 else None)
    if leaks:
        print("push: не отправлено — в истории замечаний похоже на секрет (значение не повторяю): " + "; ".join(leaks) + ". Заменить на "
              "`***` и поправить тот же коммит, а не добавить новый: из истории git значение уйдёт на GitHub. Коммит не последний — "
              "спросить пользователя.")
        sys.exit(3)
    code, out = git(root, "push", "-u", "origin", branch)
    if code:
        print(f"push: не отправлено — {out.splitlines()[-1] if out else 'ошибка'}. Вручную: {manual}")
        sys.exit(1)
    _, head = git(root, "rev-parse", "HEAD")
    _, sha = git(root, "rev-parse", "--short", "HEAD")
    lc, ls = git(root, "ls-remote", "origin", f"refs/heads/{branch}")
    remote = ls.split()[0] if lc == 0 and ls.split() else ""
    if "Everything up-to-date" in out or remote != head:
        got = remote or "нет ответа"
        print(f"push: НЕ ПОДТВЕРЖДЕНО — origin/{branch} = {got}, HEAD = {head}; проверьте: "
              f"git ls-remote origin refs/heads/{branch}")
        sys.exit(1)
    print(f"push: отправлено — {sha} в origin/{branch}, подтверждено ls-remote")
    uncommitted_docs(root, branch)


if __name__ == "__main__":
    main()
