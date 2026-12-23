"""Open (or re-enter) an iteration: the branch, the plans folder, .gitignore — every stage that opens one runs this.

    python3 open_iteration.py <version> [<project dir>]
        [--init]                # not a git repository yet: create one (git init, branch main) — the user said yes
        [--allow-unmerged]      # the user chose to start from main although an earlier iteration is not merged
        [--base <branch or tag>]  # the user chose to start from there (an earlier iteration not merged yet; a patch — from
                                # the tag of the released version)
        [--allow-open]          # the user wants a second open iteration beside the one already open; refused while the open one has
                                # files not committed outside documentation/plans/: they would come along and go out with the second
        [--carry]               # the user said the changes not committed here belong to this version: they move along
        [--new]                 # the user said: a new project in this very folder (project_scope.py asked)

What it does, in order (pipeline → references/service-version.md):
1. With a remote: fetch it and fast-forward the local main branch (main, else master) from it.
2. The branch iteration/<version> exists here or on the remote: switch to it (a teammate's iteration is tracked).
   Changes not committed here would move into that version with the switch, so it stops with exit 2 and names them; the
   files this script commits itself (CARRIED) do not count, nor do files git does not track: they belong to no branch.
   Otherwise: an earlier iteration/* branch whose content is not in main stops the run with exit 2 — the new
   iteration would start without it; ask the user, then rerun with --allow-unmerged or --base. A closed version is in main
   when its tag is, or its summary.md with no code changed after it, or with those changes too (work/scripts/plan_state.py →
   came_in): a branch merged before its last fixes left them out. Where git cannot tell, the question is whether it is merged,
   and to start on top of it is offered for the last closed version only: an older branch is an old base. Then
   create the branch from main (the working tree's uncommitted changes come along) and switch to it.
3. Creates documentation/plans/<version>/; keeps in .gitignore the lines for this machine's files there (session
   ids, progress pages, screenshots — the folder itself is in git: pipeline → references/service-version.md → The
   iteration's files in git); a project that ignored the folder whole gets the old line replaced. That commit holds
   .gitignore alone, on the iteration branch, when nothing else is staged. The files the old line kept out are named and
   left as they are: once the whole folder went in, older versions' archives and docx with it, and which of them belong
   in git is the user's to say. Until then a line in .gitignore says that they wait; every run names them again, and
   upgrade-docs/changes.json (plans-in-git) counts the change as not finished. An iteration that
   only starts gets the order of its stages recorded in documentation/.dev-pipeline.json; one under way keeps its own
   (subsessions.py → start_chain). That line, and how the user wants the transitions asked when it was recorded before the
   branch existed, are committed here.
4. Prints what the opening stage says next: who runs the design (products with screens, asked once —
   pipeline → references/design-owner.md) and the plugin's code changes still pending (upgrade-code), those the user
   already chose for a plan apart.
5. What was found after the last release (documentation/plans/after-release.md) waited uncommitted in the working tree: it is
   committed on this branch, and the rows no version has taken are printed (pipeline → references/project-memory.md).

Exit codes: 0 done; 1 error (message says why); 2 a decision for the user (message names the options, nothing
changed) — which project of the repository is meant included; 3 not a git repository (rerun with --init after the user's yes). Python 3.9+, standard library only.
"""
from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import project_memory as memory  # noqa: E402
import project_scope  # noqa: E402
sys.path.insert(0, str(HERE.parent.parent / "work" / "scripts"))
import plan_state  # noqa: E402 — whether a closed version is in main: one answer for an iteration and for a fix
PLANS_RX = re.compile(r"^/?documentation/plans/?(\*\*?)?\s*$")   # the old line: the whole folder ignored
LOCAL = ("# dev-pipeline: файлы итерации — в git, кроме файлов этой машины",
         "documentation/plans/**/sessions.md", "documentation/plans/**/.progress-*", "documentation/plans/**/*.html",
         "documentation/plans/**/*.png", "documentation/plans/**/*.jpg", "documentation/plans/**/*.webm")
# stands in .gitignore from the old line's removal to the user's answer; changes.json (plans-in-git) looks for its beginning
WAITING = "# dev-pipeline: прежние файлы documentation/plans/ не разобраны — решает пользователь; решено — убрать эту строку"
VERSION_RX = re.compile(r"\d+\.\d+\.\d+")
# written before the version's branch is checked out, committed there by this script (after_release, commit_answers)
CARRIED = ("documentation/plans/after-release.md", "documentation/.dev-pipeline.json")
SCREEN_RX = re.compile(r"экран|интерфейс|страниц|макет|веб-приложен|мобильн|\bUI\b|frontend|фронт", re.I)


def git(root: Path, *args: str, check: bool = False, timeout: int = 120) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        fail(f"git {' '.join(args)}: {(r.stderr or r.stdout).strip()}")
    return r


def out(root: Path, *args: str) -> str:
    return git(root, *args).stdout.strip()


def fail(msg: str, code: int = 1) -> None:
    print(f"open_iteration: {msg}")
    sys.exit(code)


def has_ref(root: Path, ref: str) -> bool:
    return git(root, "rev-parse", "-q", "--verify", ref + "^{commit}").returncode == 0


def vkey(v: str) -> tuple:
    return tuple(int(x) for x in v.split("."))


def main_branch(root: Path, remote: bool) -> str | None:
    for b in ("main", "master"):
        if has_ref(root, f"refs/heads/{b}"):
            return b
    if remote:
        head = out(root, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD")
        if head.startswith("origin/"):
            return head[len("origin/"):]
        for b in ("main", "master"):
            if has_ref(root, f"refs/remotes/origin/{b}"):
                return b
    return None


def merged(root: Path, ref: str, into: str) -> bool:
    """True when ref's content is in `into`: an ancestor, or merging it would change nothing (a squash merge)."""
    if git(root, "merge-base", "--is-ancestor", ref, into).returncode == 0:
        return True
    r = git(root, "merge-tree", "--write-tree", into, ref)
    if r.returncode != 0:
        return False  # a conflict, or a git without --write-tree: not provably merged
    return r.stdout.split()[0] == out(root, "rev-parse", f"{into}^{{tree}}")


def unsaved(root: Path) -> list[str]:
    """The tracked files changed and not committed anywhere in the repository, but for CARRIED."""
    r = git(root, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=no", "--ignore-submodules=dirty")
    own = {out(root, "rev-parse", "--show-prefix") + p for p in CARRIED}
    return [x[3:] for x in r.stdout.split("\0") if x and x[3:] not in own]


def switch(root: Path, branch: str, here: str, *args: str) -> None:
    r = git(root, "switch", "-q", *args)
    if r.returncode != 0:
        fail(f"на ветку {branch} не перешёл, ничего не изменено. git: {(r.stderr or r.stdout).strip()}\n"
             f"Что сделать: если git называет файлы, которые переход затёр бы, — сначала сохранить их коммитом на "
             + (f"«{here}»" if here != "вне ветки" else "новой ветке (git switch -c <имя>)") + " и запустить снова; если ветка открыта в другой папке — работать там. Не прятать правки в stash.")


def not_in_main(root: Path, refs: list[str], main_ref: str) -> tuple[list[str], list[str], set[str], dict[str, str]]:
    """(the iteration branches whose work main lacks; those of closed versions git cannot tell about; the closed versions that
    are no base for a new one: a later version is closed, so their branches lack what was released since; {branch: the code it
    changed after the summary main holds} — merged, but not whole)."""
    number = lambda name: name.rsplit("/", 1)[-1]
    tags = {t[1:] for t in out(root, "tag", "--list", "v*").split() if VERSION_RX.fullmatch(t[1:])}
    summary = "documentation/plans/{}/summary.md".format
    closed = tags | {number(r) for r in refs if VERSION_RX.fullmatch(number(r)) and git(
        root, "cat-file", "-e", f"{r}:./{summary(number(r))}").returncode == 0}
    order = lambda name: vkey(number(name)) if VERSION_RX.fullmatch(number(name)) else (0, 0, 0)
    lacks, unsure, late = [], [], {}
    for ref in refs:
        into = f"origin/{main_ref}" if ref.startswith("origin/") and has_ref(root, f"refs/remotes/origin/{main_ref}") else main_ref
        name = ref[len("origin/"):] if ref.startswith("origin/") and ref[len("origin/"):] in refs else ref
        v = number(ref)
        tip = f"refs/tags/v{v}" if v in tags else ref
        there = merged(root, ref, into) or v in closed and plan_state.came_in(root, tip, v, into)
        if not there:
            (unsure if there is None else lacks).append(name)
            files = plan_state.late_code(root, tip, v, into) if v in closed else None
            if files:
                late[name] = plan_state.files_named(files)
    # a version older than one that is in main already was asked about when that one was opened
    inside = {t[1:] for t in out(root, "tag", "--merged", main_ref, "--list", "v*").split()} & tags
    inside |= set(re.findall(rf"^{summary('([0-9.]+)')}$", out(root, "ls-tree", "-r", "--name-only", main_ref, "--", "documentation/plans/"), re.M))
    inside -= {number(n) for n in unsure}   # its summary may be there without its last fixes: it does not answer for itself
    newest = max((vkey(v) for v in inside if VERSION_RX.fullmatch(v)), default=(0, 0, 0))
    return (sorted(set(lacks), key=order), sorted({n for n in unsure if n not in lacks and order(n) > newest}, key=order),
            closed - {max(closed, key=vkey, default="")}, late)


def ask_merge(root: Path, refs: list[str], main_ref: str, allowed: bool) -> str:
    """Stop with a question when main may lack an earlier iteration; the note to print when the user has answered it."""
    lacks, unsure, old, late = not_in_main(root, refs, main_ref)
    if not lacks and not unsure:
        return ""
    if allowed:
        return f"started from {main_ref}; {', '.join([*lacks, *unsure])} — merged or left out by the user's word"
    top = (lacks or unsure)[-1]
    v = top.rsplit("/", 1)[-1]
    tail = (f". Do not offer to start on top of {top}: a later version is closed, that branch is an old base" if v in old else
            f"; C. start on top of it — rerun with --base {top}") + ". The branch was not created."
    if lacks:
        half = "; ".join(f"{n} — its summary is in {main_ref}, the code changed after it is not: {late[n]}" for n in lacks if n in late)
        fail(f"not merged into {main_ref}: {', '.join(lacks)}. {f'Merged before the last fixes: {half}. Say so to the user. ' if half else ''}"
             f"A new iteration from {main_ref} would start without that "
             f"work. " + (f"Git cannot tell about {', '.join(unsure)}: ask first, as a question of its own, whether it is merged. " if unsure else "")
             + f"Ask the user (one question): A. merge it first (on GitHub), then rerun; B. start from {main_ref} anyway — rerun with "
             f"--allow-unmerged" + tail, 2)
    if top in late:
        fail(f"git cannot tell whether {top} is in {main_ref} whole: its summary is there, but the version changed code after it "
             f"({late[top]}), and {main_ref} does not show those changes — merged before the last fixes, or whole, with a conflict settled "
             f"by hand. Ask the user (one question): «Версия {v} слита в {main_ref} вместе с последними исправлениями?» Its reason: «После итога "
             f"в версии ещё правили {late[top]}. Итог в {main_ref} есть, а этих правок там не видно: ветку могли слить раньше них.» A. yes — "
             f"rerun with --allow-unmerged; B. no, merge the branch once more first (on GitHub), then rerun" + tail
             + (f" Git cannot tell about {', '.join(unsure[:-1])} either." if unsure[1:] else ""), 2)
    fail(f"git cannot tell whether {', '.join(unsure)} is in {main_ref}: neither its tag nor its summary.md is there, and {main_ref} "
         f"changed the same files since — a squash merge with later edits looks like that too. Ask the user (one question, its text: "
         f"pipeline → references/transition-texts.md → A small change): «Версия {v} уже слита в {main_ref}?» A. yes — rerun with "
         f"--allow-unmerged; B. no, merge it first (on GitHub), then rerun" + tail, 2)
    return ""


def outside(root: Path) -> list[str]:
    """The files of documentation/plans/ that are neither in git nor kept out of it by a line of .gitignore."""
    r = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--others", "--exclude-standard", "--", "documentation/plans"],
                       capture_output=True)
    return sorted(x for x in r.stdout.decode("utf-8", "replace").split("\0") if x)


def gitignore(root: Path) -> tuple[bool, bool]:
    """.gitignore keeps this machine's files of documentation/plans/ out, not the folder: (changed, the old
    whole-folder line was there)."""
    p = root / ".gitignore"
    text = p.read_text(encoding="utf-8") if p.exists() else ""
    lines = text.splitlines()
    old = any(PLANS_RX.match(l.strip()) for l in lines)
    keep = [l for l in lines if not PLANS_RX.match(l.strip())]
    add = [l for l in LOCAL if l not in keep]
    if not old and not add:
        return False, False
    write = lambda rows: p.write_text("\n".join(rows) + "\n", encoding="utf-8")
    write(keep + add)
    if old and WAITING not in keep and outside(root):
        write(keep + add + [WAITING])
    return True, old


def commit_gitignore(root: Path, state: tuple[bool, bool], notes: list) -> None:
    changed, old = state
    if not changed:
        return
    if git(root, "rev-parse", "-q", "--verify", "HEAD").returncode == 0 and \
            git(root, "diff", "--cached", "--quiet").returncode != 0:
        notes.append("other changes are staged, so .gitignore was left uncommitted: commit it on its own "
                     "(«chore: файлы итерации в git») before the stage's commit")
        return
    git(root, "add", ".gitignore", check=True)
    git(root, "commit", "-q", "-m", "chore: файлы итерации в git" if old else "chore: файлы этой машины вне git", check=True)
    notes.append("committed .gitignore: documentation/plans/ is in git but for this machine's files")


def not_sorted_out(root: Path, version: str) -> str | None:
    """The files the old line kept out of git, while the user has not said which of them go in; None — nothing waits."""
    p = root / ".gitignore"
    if not p.exists() or WAITING not in p.read_text(encoding="utf-8").splitlines():
        return None
    files = outside(root)
    mark = "убрать из .gitignore строку «# dev-pipeline: прежние файлы … не разобраны …» и закоммитить его"
    if not files:
        return ("Прежние файлы documentation/plans/: на этом компьютере неразобранных нет. Они были здесь и ответ пользователя "
                f"получен — {mark}. Лежали на другом компьютере — разобрать их там.")
    mine = [f for f in files if f.startswith(f"documentation/plans/{version}/") and f.endswith((".md", ".patch"))]
    rest = [f for f in files if f not in mine]
    named = lambda some: ", ".join(f[len("documentation/plans/"):] for f in some[:5]) + (f" и ещё {len(some) - 5}" if some[5:] else "")
    g = "git" if root == Path(".").resolve() else f"git -C {shlex.quote(str(root))}"

    def command(message: str, paths: list[str]) -> str:
        line = " ".join(map(shlex.quote, paths))
        return f'  {g} add -- {line} && {g} commit -q -m "{message}" -- {line}'
    rows = [f"Прежние файлы documentation/plans/ не разобраны, их {len(files)}: раньше папка была вне git целиком. Какие из них "
            "хранить в git — вопрос пользователю, сам скрипт их не коммитит."]
    if mine:
        rows += [f"Отчёты открытой итерации {version} ({len(mine)}): {named(mine)} — без них на другом компьютере её не продолжить. Команда:",
                 command(f"chore: отчёты итерации {version}", mine)]
    if rest:
        # a past version goes whole; of the open one, file by file: its folder also holds the reports above
        parts = sorted({f if f.split("/")[2] == version else "/".join(f.split("/")[:3]) for f in rest})
        rows += [f"Остальное ({len(rest)}): {named(rest)}. Команда — оставить в ней те папки и файлы, которые выбрал пользователь:",
                 command("chore: прежние файлы plans/ в git", parts),
                 "Что остаётся вне git — строкой в .gitignore, например «" + parts[0] + ("/" if (root / parts[0]).is_dir() else "") + "»."]
    return "\n".join([*rows, f"После ответа: {mark}."])


def design_line(root: Path, picked_up: bool = False) -> str:
    doc = root / "documentation"
    regs = sorted(doc.glob("ui/frames-register.md")) + sorted(doc.glob("ui/*/frames-register.md"))
    for reg in regs:
        m = re.search(r"Дизайн ведёт:?\**:?\s*([^\n|]+)", reg.read_text(encoding="utf-8", errors="replace"))
        if m and m.group(1).strip(" *`"):
            return (f"Design: «{m.group(1).strip(' *`')}» per {reg.relative_to(root)} — say it in one line, no "
                    "question (pipeline → references/design-owner.md).")
    try:   # before the register exists the answer sits in the project's marker file, committed with the documents
        early = json.loads((doc / ".dev-pipeline.json").read_text(encoding="utf-8")).get("design", "")
    except (OSError, ValueError, AttributeError):
        early = ""
    if early:
        return (f"Design: «{early}» per documentation/.dev-pipeline.json — say it in one line, no question "
                "(pipeline → references/design-owner.md).")
    if picked_up:  # another session opened this iteration and asked it there; the answer is not on the branch yet
        return ("Design: not recorded on the branch — do not ask it now; `ui-design` asks it when it starts "
                "(pipeline → references/design-owner.md → When to ask).")
    if regs:
        return ("Design: the product has screens and the frames register names no owner — ask once who runs the "
                "design (pipeline → references/design-owner.md).")
    srcs = [doc / "requirements/business-requirements/business-requirements.md", doc / "requirements/srs/srs.md"]
    srcs += sorted((doc / "requirements/srs/areas").glob("*.md")) if (doc / "requirements/srs/areas").is_dir() else []
    if any(p.is_file() and SCREEN_RX.search(p.read_text(encoding="utf-8", errors="replace")) for p in srcs):
        return ("Design: the documents speak of screens — ask once who runs the design, right after the version "
                "(pipeline → references/design-owner.md).")
    return ("Design: no sign of screens in the documents yet — if the request has them, ask who runs the design now; "
            "otherwise at the fork after the SRS (pipeline → references/design-owner.md).")


def unfinished_files(root: Path) -> list[str]:
    """What is not committed here, new files too — but for the iterations' reports and the project's answers file, which is asked and
    committed by itself."""
    r = subprocess.run(["git", "-C", str(root), "--no-literal-pathspecs", "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all",
                        "--", ":(top)", ":(exclude)documentation/plans", ":(exclude)documentation/.dev-pipeline.json"], capture_output=True)
    return sorted(x[3:] for x in r.stdout.decode("utf-8", "replace").split("\0") if x)


def after_release(root: Path, version: str, notes: list) -> str | None:
    """Commit the list of what was found after a release by its own path, and name the rows to ask about."""
    if git(root, "status", "--porcelain", "--", memory.AFTER).stdout.strip() and (root / memory.AFTER).is_file():
        git(root, "add", "--", memory.AFTER)
        r = git(root, "commit", "-q", "-m", "chore: найдено после выпуска", "--", memory.AFTER)
        notes.append(f"committed {memory.AFTER}" if r.returncode == 0 else
                     f"NOT committed: {memory.AFTER} — commit it by its path")
    waiting, taken, odd = memory.after_release(root, version)
    if odd:
        notes.append(memory.unread(odd))
    if not waiting or taken or memory.asked(root, version):   # nothing to ask, or asked already — «ничего» is an answer too
        return None
    return (f"Найдено после выпуска, ждёт: {len(waiting)} — " + memory.named(waiting, 10) + ". Ask once which of them this version "
            "takes and write the answer into the file; a small iteration only marks its own (pipeline → references/project-memory.md → Found after the release).")


def code_changes(root: Path, version: str) -> str | None:
    fmt = HERE.parent.parent / "upgrade-docs" / "scripts"
    if not (root / "documentation").is_dir() or not (fmt / "project_format.py").is_file():
        return None
    try:
        sys.path.insert(0, str(fmt))
        import project_format
        todo, chosen = project_format.pending(root, "code"), project_format.planned(root)
        ver = project_format.ver
    except Exception:
        return None
    # chosen for this version, the next one ("") or an earlier one that did not make it: the answer is given
    mine = [c for c in todo if c["id"] in chosen and ver(chosen[c["id"]]) <= ver(version)]
    later = [c for c in todo if c["id"] in chosen and c not in mine]
    waiting = [c for c in todo if c["id"] not in chosen]
    named = lambda some: "; ".join(f"{c['id']} «{c['title']}»" for c in some)
    lines = []
    if mine:
        lines.append(f"Plugin code changes the user already chose for this iteration's plan: {named(mine)} — `plan` makes them "
                     "its first units without asking again.")
    if later:
        lines.append("Plugin code changes the user already chose for a later version, leave them to it: "
                     + "; ".join(f"{named([c])} ({chosen[c['id']]})" for c in later) + ".")
    if waiting:
        lines.append(f"Plugin code changes still pending (upgrade-code): {named(waiting)} — offer /dev-pipeline:upgrade-code, or "
                     "`plan` makes them this iteration's first unit.")
    return "\n".join(lines) or None


def main() -> None:
    args = sys.argv[1:]
    flags = {a for a in args if a.startswith("--")}
    base_arg = args[args.index("--base") + 1] if "--base" in args else None
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--base")]
    if not pos or not re.fullmatch(r"\d+\.\d+\.\d+", pos[0]):
        sys.exit(__doc__)
    version = pos[0]
    root = Path(pos[1] if len(pos) > 1 else ".").resolve()
    if project_scope.repository(root):
        root = project_scope.resolve(root, "--new" in flags, ahead=True)
        if neighbour := project_scope.taken(root, version):
            fail(f"номер {version} уже занят другим проектом этого репозитория ({project_scope.named(neighbour, project_scope.repository(root))}), ничего "
                 f"не изменено. Ветка iteration/{version} и метка v{version} — одни на весь репозиторий, поэтому номера версий у его проектов не "
                 f"повторяются.\nСкажите это пользователю и предложите свободный номер: {project_scope.free_version(root)}", 2)
        root.mkdir(parents=True, exist_ok=True)   # new, or only on the branch so far; git does not see an empty folder
    branch = f"iteration/{version}"
    notes: list = []
    created = False

    top = git(root, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        if "--init" not in flags:
            fail(f"{root} is not a git repository. The pipeline commits every stage on an iteration branch: ask the "
                 "user, then rerun with --init (git init, branch main).", 3)
        if git(root, "init", "-q", "-b", "main").returncode != 0:
            git(root, "init", "-q", check=True)
            git(root, "symbolic-ref", "HEAD", "refs/heads/main", check=True)
        notes.append("created a git repository (branch main)")

    plans = root / "documentation" / "plans"
    folder = plans / version
    if (folder / "summary.md").exists():
        fail(f"iteration {version} is closed (documentation/plans/{version}/summary.md): the next iteration takes the "
             "next number (pipeline → references/service-version.md).")
    others = sorted((p.name for p in plans.iterdir() if p.is_dir() and re.fullmatch(r"\d+\.\d+\.\d+", p.name)
                     and p.name != version and not (p / "summary.md").exists()), key=vkey) if plans.is_dir() else []
    if others and "--allow-open" not in flags:
        fail(f"iteration {', '.join(others)} is open (no summary.md): it is the current iteration — reuse it. "
             f"Open {version} beside it only on the user's yes: rerun with --allow-open.", 2)

    if "--allow-open" in flags and out(root, "symbolic-ref", "-q", "--short", "HEAD") != branch and (files := unfinished_files(root)):
        fail(f"not committed here: {plan_state.files_named(files)}. They would come along into {branch}, and unfinished code of the open "
             "iteration would go out with it. Save the open unit's files and put them back to the last commit (pipeline/scripts/save_patch.py save, "
             "then undo — work → references/chat-change.md → A defect in the released version); ask the user about files that are not yours. "
             "Nothing was changed.")

    has_origin = "origin" in out(root, "remote").split()
    remote = has_origin
    if remote:
        r = git(root, "fetch", "-q", "--prune", "origin", timeout=90)
        if r.returncode != 0:
            why = ((r.stderr or r.stdout).strip().splitlines() or ["?"])[-1]
            notes.append(f"fetch from origin failed ({why}): main is as it is on this machine")
            remote = False
        elif neighbour := project_scope.taken(root, version):   # known only now
            fail(f"номер {version} на сервере уже занят другим проектом этого репозитория "
                 f"({project_scope.named(neighbour, project_scope.repository(root))}), ничего не изменено.\nСкажите это пользователю и предложите "
                 f"свободный номер: {project_scope.free_version(root)}", 2)
    unborn = git(root, "rev-parse", "-q", "--verify", "HEAD").returncode != 0
    current = out(root, "symbolic-ref", "-q", "--short", "HEAD")
    # picked up: the branch exists (here or on origin) but this machine has no folder for it — a fresh clone, or a
    # colleague's pushed work; the one-time design question was that session's, not this one's
    picked_up = not folder.is_dir() and (has_ref(root, f"refs/heads/{branch}") or has_ref(root, f"refs/remotes/origin/{branch}"))
    main_ref = main_branch(root, remote) or (current if unborn else None)

    local = has_ref(root, f"refs/heads/{branch}")
    theirs = remote and has_ref(root, f"refs/remotes/origin/{branch}")
    here = current or "вне ветки"
    changed = unsaved(root) if current != branch and (local or theirs) else []
    if changed and "--carry" not in flags:
        named = "".join(f"\n  {p}" for p in changed[:15]) + (f"\n  … и ещё {len(changed) - 15}" if changed[15:] else "")
        keep = f"сохранить их коммитом на «{here}»" if current else ("завести для них ветку (git switch -c <имя>) и сохранить коммитом на ней: "
                                                                      "сейчас папка вне ветки, такой коммит потерялся бы при переходе")
        fail(f"на ветку {branch} не перешёл, ничего не изменено: в папке на «{here}» есть несохранённые (незакоммиченные) "
             f"правки, переход перенёс бы их в версию {version}:{named}\n"
             f"Спросите пользователя одним вопросом: это правки версии {version}? A. Да — тот же запуск с --carry: правки переедут "
             f"вместе с переходом. B. Нет — сначала {keep}, потом тот же запуск. "
             "Не прятать их в stash и не отменять.", 2)
    if current == branch:
        notes.append(f"already on {branch}")
    elif local:
        switch(root, branch, here, branch)
        notes.append(f"switched to the existing branch {branch}")
    elif theirs:
        switch(root, branch, here, "-c", branch, "--track", f"origin/{branch}")
        notes.append(f"switched to {branch} from origin (someone else opened it)")
    else:
        if unborn:
            # no commit yet: main gets its first commit (.gitignore), so the iteration has something to branch from
            gitignore(root)
            git(root, "add", ".gitignore", check=True)
            git(root, "commit", "-q", "-m", "chore: начало репозитория", "--", ".gitignore", check=True)
            main_ref = out(root, "symbolic-ref", "-q", "--short", "HEAD")
            notes.append(f"first commit on {main_ref}: .gitignore with this machine's files of documentation/plans/")
        elif remote and main_ref and has_ref(root, f"refs/remotes/origin/{main_ref}"):
            if current == main_ref:
                r = git(root, "merge", "-q", "--ff-only", f"origin/{main_ref}")
            else:
                r = git(root, "fetch", "-q", ".", f"refs/remotes/origin/{main_ref}:refs/heads/{main_ref}")
            if r.returncode == 0:
                notes.append(f"{main_ref} updated from origin")
            else:
                notes.append(f"{main_ref} not fast-forwarded from origin (diverged or blocked): "
                             f"{(r.stderr or r.stdout).strip().splitlines()[-1:]}")
        if not main_ref and not base_arg:
            fail("no main branch (main or master) to start from — a question for the user: which branch the iteration "
                 "starts from; rerun with --base <branch>. The branch was not created.", 2)
        if not base_arg and not unborn:
            refs = [r for r in out(root, "for-each-ref", "--format=%(refname:short)", "refs/heads/iteration/",
                                   "refs/remotes/origin/iteration/").split() if r not in (branch, f"origin/{branch}")]
            note = ask_merge(root, refs, main_ref, "--allow-unmerged" in flags)
            if note:
                notes.append(note)
        start = base_arg or main_ref
        if not has_ref(root, start):
            fail(f"no branch {start} to start from")
        r = git(root, "switch", "-q", "-c", branch, start)
        if r.returncode != 0:
            fail(f"could not create {branch} from {start}: {(r.stderr or r.stdout).strip()} — the working tree has "
                 "changes that conflict with it; ask the user how to handle them (never stash on your own).")
        notes.append(f"created {branch} from {start} and switched to it")
        created = True

    import subsessions   # beside this script
    broken = subsessions.start_chain(root, version, created)   # before this run's own commits, which would read as work
    if broken:   # stopped with nothing of the iteration written: a commit or a file here would make the next run read it as
        fail(f"{broken}. Ветка {branch} открыта, в ней ничего не записано.")   # under way
    folder.mkdir(parents=True, exist_ok=True)
    commit_gitignore(root, gitignore(root), notes)
    said = subsessions.commit_answers(root, version)
    if said:
        notes.append(said)

    found = after_release(root, version, notes)

    print(f"Iteration {version}: branch {branch}, folder documentation/plans/{version}/"
          + (" (another open iteration: " + ", ".join(others) + ")" if others else ""))
    for n in notes:
        print(f"- {n}")
    print(design_line(root, picked_up))
    line = code_changes(root, version)
    if line:
        print(line)
    if found:
        print(found)
    waits = not_sorted_out(root, version)
    if waits:
        print(waits)
    import where_am_i   # beside this script; asked here too, since a new iteration may open with no «где я» before it
    import older_files
    for late in [*where_am_i.untagged(root), where_am_i.stray_chain(root, version), older_files.line(root, version)]:
        if late:
            print(f"!! {late}")
    if not has_origin:
        print("No remote (origin): everything stays local; the push at each stage's close needs one.")


if __name__ == "__main__":
    main()
