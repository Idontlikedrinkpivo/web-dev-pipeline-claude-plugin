"""Save a unit's uncommitted files as a patch, bring them back here or on another machine, send the branch past them.

    python3 save_patch.py save [--local] <version> <unit> <own path>…
    python3 save_patch.py restore <patch>
    python3 save_patch.py send <patch> [<arguments of push_branch.py>…]
    python3 save_patch.py undo <patch>
    python3 save_patch.py drop <version> <unit> [<patch of another chat>…]

save     the named files, or everything changed in a named folder, as they lie on disk against the last commit — modified,
         new, deleted, staged or not — into documentation/plans/<version>/<unit>-<chat>-<time>.patch, which goes to
         GitHub with the reports. The folder and the index stay as they are, other people's marks included. The patch is
         laid on a clean copy of the commit first, and the files are read once more: a patch that does not give the same
         files, or a file changed meanwhile — nothing is written. From a worktree of a parallel stream it goes to the plans/ of the
         checkout that has the iteration's branch: the stream's own folder is removed and never pushed. The changed files that stayed out are named: one of them
         may be the session's own. The iteration's reports never go in, they have a commit of their own.
         What looks like a secret (hooks/secret_scan.py) and is not in the last commit's files, a new .env* file or a key
         store sends the patch to <git dir>/pipeline-work/<version>/ instead, on this machine only; so does --local, for
         an attempt nobody continues elsewhere.
restore  lays the patch on the folder. Its files are compared by content, not by the commit: a push rewrites commits. The
         patch is here already — says so. Its files were changed by a commit or hold uncommitted edits — nothing is done.
send     push_branch.py with the patch among its --own, and its exit code. When origin has others' commits, uncommitted
         files would keep them out and the push would be refused: if the patch's files are the only uncommitted ones and the
         patch holds them exactly, they go back to the last commit by name for the time of the push and are laid back after
         it, whatever it gave.
undo     the patch's files back to the last commit by name, once the patch is seen to hold them exactly.
         These three move files, so they stop where git would lose something without a word: an ignored file lying where a
         file of the patch comes or goes, a file its clean filter gives back changed (line endings alone do not count).
drop     after the unit's commit: deletes this chat's patches of the unit and those named, never another chat's by itself.

While save works it holds the index.lock of this checkout; a lock that is taken is somebody's work and is left alone.
Exit: 0 done; 1 not done, the line says why, and the files in the folder and the patch are where they were; send — also the
codes of push_branch.py; 2 — the repository holds several projects: the user says whose the patch is, then from that folder. Python 3.9+, standard library only.
"""
from __future__ import annotations

import codecs
import contextlib
import itertools
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "hooks"))
from secret_scan import SHAPES, kinds, random_looking  # noqa: E402
sys.path.insert(0, str(HERE))
import project_scope  # noqa: E402

# the caller's settings that would change what git reads or prints here; the names below are names, never patterns
ENV = {k: v for k, v in os.environ.items()
       if not k.endswith("_PATHSPECS") and k not in ("GIT_INDEX_FILE", "GIT_EXTERNAL_DIFF", "GIT_DIFF_OPTS")}
UNFINISHED = {"rebase-merge": "ребейз", "rebase-apply": "ребейз", "MERGE_HEAD": "слияние",
              "CHERRY_PICK_HEAD": "перенос коммита", "REVERT_HEAD": "отмена коммита"}
ENV_FILE = re.compile(r"(?:^|/)(?:[^/]*\.env|\.env\.(?!(?:example|sample|template|dist)$)[^/]*)$")
KEY_STORE = re.compile(r"\.(?:p12|pfx|jks|keystore|kdbx|ppk)$", re.I)
# `${DB_PASSWORD}`, an f-string's {password}, $DB_PASSWORD, <пароль>, ***: a place for a password, not a password
PLACE = re.compile(r"\$?\{[^{}]*\}|\$[A-Z_][A-Z0-9_]*|<[^<>]*>|\*+")
TOP = ""        # the checkout's root: git runs there, every path is relative to it
GIT_DIR = ""    # this checkout's own git folder: a linked worktree has its own index


def fail(text: str) -> None:
    print(f"патч: {text}")
    sys.exit(1)


def git(*args: str, index: str = "", feed: bytes = b"", check: bool = True) -> subprocess.CompletedProcess:
    env = {**ENV, "GIT_OPTIONAL_LOCKS": "0", **({"GIT_INDEX_FILE": index} if index else {})}
    literal = ["--literal-pathspecs"] if args[0] != "check-ignore" else []   # the one command that refuses it
    r = subprocess.run(["git", "-C", TOP or ".", *literal, "-c", "core.safecrlf=false", "-c", "core.quotepath=false", *args],
                       input=feed, capture_output=True, env=env)
    if check and r.returncode:
        fail(f"git {args[0]} не выполнился — {complaint(r)}")
    return r


def complaint(r: subprocess.CompletedProcess) -> str:
    return (r.stderr.decode("utf-8", "replace").strip().splitlines() or ["без объяснения"])[-1]


def text(*args: str, **kw) -> str:
    return os.fsdecode(git(*args, **kw).stdout).strip()


def inside(path) -> str:
    """The path as git calls it, from the checkout's root."""
    return os.path.relpath(path, TOP).replace(os.sep, "/")


def listed(paths) -> str:
    paths = list(paths)
    return "".join(f"\n  · {p}" for p in paths[:40]) + (f"\n  … и ещё {len(paths) - 40}" if len(paths) > 40 else "")


def start() -> None:
    global TOP, GIT_DIR
    TOP = text("rev-parse", "--show-toplevel", check=False)
    if not TOP:
        fail("здесь нет репозитория git — запустите из папки проекта")
    GIT_DIR = text("rev-parse", "--absolute-git-dir")
    if git("rev-parse", "-q", "--verify", "HEAD^{commit}", check=False).returncode:
        fail("в репозитории ещё нет ни одного коммита — патч не к чему привязать, сначала первый коммит")


def unfinished() -> str:
    return next((what for name, what in UNFINISHED.items() if os.path.exists(os.path.join(GIT_DIR, name))), "")


def see_through() -> None:
    """From here a stop request waits for the end: the lock is ours, or the unit's files are out of the folder. The
    commands started here still get the signal, so nothing hangs. A handler, not SIG_IGN, which they would inherit."""
    for s in ("SIGINT", "SIGTERM", "SIGHUP"):
        if hasattr(signal, s):
            signal.signal(getattr(signal, s), lambda *_: None)


def on_disk(path: str) -> bool:
    full = os.path.join(TOP, path)
    return os.path.lexists(full) and (os.path.islink(full) or not os.path.isdir(full))


def changed() -> dict[str, str]:
    """path → git's two letters, of every file that differs from the last commit; ignored files are not among them."""
    rows = git("status", "--porcelain", "-z", "--untracked-files=all", "--no-renames", "--ignore-submodules=none").stdout
    return {os.fsdecode(r[3:]): os.fsdecode(r[:2]) for r in rows.split(b"\0") if r}


def tree(paths, tmp: str) -> str:
    """The last commit's tree with these files as they are on disk now, through an index of its own, <tmp>/index."""
    index = os.path.join(tmp, "index")
    git("read-tree", "HEAD", index=index)
    paths = list(paths)
    names = lambda there: b"".join(os.fsencode(p) + b"\0" for p in paths if on_disk(p) == there)
    git("update-index", "--force-remove", "-z", "--stdin", index=index, feed=names(False))
    git("update-index", "--add", "--replace", "-z", "--stdin", index=index, feed=names(True))
    return text("write-tree", index=index)


def patched(patch: bytes, tmp: str) -> str:
    """The last commit's tree with the patch laid on it, "" when it does not lie."""
    index = os.path.join(tmp, "clean")
    git("read-tree", "HEAD", index=index)
    if git("apply", "--cached", "--whitespace=nowarn", "--no-ignore-whitespace", "-", index=index, feed=patch, check=False).returncode:
        return ""
    return text("write-tree", index=index)


def same(blob: str, named: str) -> bool:
    """A patch git made by itself names contents by the first letters only."""
    return blob.startswith(named) if named else not blob


def differ(a: str, b: str) -> dict[str, tuple[str, str]]:
    """path → (contents in a, contents in b), "" where there is no file."""
    raw = git("diff-tree", "-r", "-z", "--raw", "--no-abbrev", "--no-renames", a, b).stdout.split(b"\0")
    return {os.fsdecode(name): tuple(i.strip("0") and i for i in os.fsdecode(row).split()[2:4])
            for row, name in zip(raw[::2], raw[1::2])}


# ---- save ------------------------------------------------------------------------------------------------------------
def project(version: str = "") -> Path:
    """The nearest folder upwards that holds the iteration, else any documentation/. None above — the repository's only project
    with this iteration; which it is cannot be told — a question."""
    here = Path.cwd().resolve()
    ups = [p for p in (here, *here.parents) if p == Path(TOP) or Path(TOP) in p.parents]
    found = next((p for rel in (f"documentation/plans/{version}", "documentation") for p in ups if (p / rel).is_dir()), None)
    if found:
        return found
    one, every = project_scope.choose(here, Path(TOP))
    own = [p for p in every if version and (p / "documentation/plans" / version).is_dir()]
    if every and len(own) != 1:
        print(f"патч: {project_scope.question(here, Path(TOP), own or every)}\n→ Спросите пользователя этими словами, сами не выбирайте. "
              "После ответа — та же команда из папки проекта")
        sys.exit(2)
    return one or (own[0] if own else Path(TOP))


def places(version: str) -> tuple[Path, Path]:
    """Where the unit's patches lie: with the reports, in git — in the checkout that is on the iteration's branch, this one when
    none is; and in the git folder all worktrees share, which outlives them."""
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        fail(f"«{version}» — не версия вида 1.2.0; порядок: версия, задача, потом пути")
    common = text("rev-parse", "--path-format=absolute", "--git-common-dir")
    plans = Path("documentation", "plans", version)
    home = project(version)
    for tree_ in text("worktree", "list", "--porcelain").split("\n\n"):
        rows = tree_.splitlines()
        if f"branch refs/heads/iteration/{version}" in rows and rows[0].startswith("worktree "):
            top = Path(rows[0][len("worktree "):])
            if top.is_dir() and not os.path.samefile(top, TOP):
                here = top / os.path.relpath(home, TOP)
                home = here if (here / plans).is_dir() else top
    return home / plans, Path(common) / "pipeline-work" / version


def label(unit: str) -> str:
    return re.sub(r"[^\w.-]+", "_", unit).strip("._-") or "unit"


def chat() -> str:
    return re.sub(r"\W", "", os.environ.get("CLAUDE_CODE_SESSION_ID", ""))[:8]


def named(arg: str) -> str:
    """What the session named, as git calls it; the last part is not followed, it may be a link itself."""
    full = os.path.abspath(arg)
    rel = inside(os.path.join(os.path.realpath(os.path.dirname(full)), os.path.basename(full)))
    if rel == ".." or rel.startswith("../"):
        fail(f"{arg} — вне этого репозитория, ничего не сохранено")
    return rel


def under(path: str, folder: str) -> bool:
    path, folder = (unicodedata.normalize("NFC", x) for x in (path, folder))   # «й» comes as one letter or as two
    return folder == "." or path == folder or path.startswith(folder + "/")


@contextlib.contextmanager
def index_lock():
    path = os.path.join(GIT_DIR, "index.lock")
    try:
        lock = open(path, "x")
    except FileExistsError:
        age = time.time() - os.stat(path).st_mtime
        old = f"{age:.0f} с" if age < 120 else f"{age / 60:.0f} мин" if age < 7200 else f"{age / 3600:.0f} ч"
        fail(f"ничего не сохранено — сейчас работает другая команда git: занят {path}, ему {old}. Чужую блокировку не "
             "снимаю; повторите чуть позже")
    try:
        lock.write(f"save_patch.py, pid {os.getpid()}\n")
        yield
    finally:
        with contextlib.suppress(FileNotFoundError):
            mine = os.path.samestat(os.fstat(lock.fileno()), os.stat(path))
            lock.close()
            if mine:
                os.unlink(path)


def unquoted(source: str) -> str:
    """Code and JSON as the scan reads a chat message: `apiKey = "…"` and `"password": "…"` without the quotes around `=` and `:`."""
    return re.sub(r"""["'`]?(\s*(?::=|=>|[:=(,])\s*)[bru]?["'`]""", r"\1", source)


def secrets(files: dict[str, tuple[str, str]], apart: str = "") -> list[str]:
    """«kind — file» for what the last commit does not hold yet. A changed file is read whole: a key swapped under its
    old BEGIN line shows no shape in the added lines alone, and what was there before is in the commit anyway.
    `apart` — a folder whose own files in the commit do not count: a report already committed is no proof it may go."""
    found = []
    for path, (old, new) in files.items():
        if not new:
            continue
        if KEY_STORE.search(path) or not old and ENV_FILE.search(path):
            found.append(("хранилище ключей" if KEY_STORE.search(path) else "файл настроек стенда") + f" — {path}")
            continue
        before, now = (git("cat-file", "blob", blob).stdout.decode("utf-8", "surrogateescape").replace("\0", "\n")
                       if blob else "" for blob in (old, new))

        def known(value: str) -> bool:
            where = git("grep", "-lzF", "-e", value, "HEAD", check=False).stdout.split(b"\0")
            return value in before or any(w and not (apart and os.fsdecode(w)[len("HEAD:"):].startswith(apart)) for w in where)

        def blank(m: re.Match) -> str:
            hit = m.group(m.re.groups)   # the last shape's value is its group, the others are the value whole
            values = [hit]
            login = re.search(r"//([^\s:/@]+:([^\s@/]+)@)", hit)
            if login:   # the address around it differs from stand to stand
                hit = login.group(1)
                values = [] if PLACE.fullmatch(login.group(2)) else [hit]
            elif hit.startswith("-----BEGIN"):   # this line is the same for every key: the key is what follows
                values = re.findall(r"[A-Za-z0-9+/=]{40,}", m.string[m.end():m.end() + 5000].split("-----END", 1)[0])
            elif m.re.groups and not random_looking(hit):
                return m.group(0)
            return m.group(0).replace(hit, "") if all(map(known, values)) else m.group(0)

        now = unquoted(now)
        for _, _, shape in SHAPES:
            now = re.sub(shape, blank, now)
        found += [f"{kind} — {path}" for kind, _ in kinds(now)]
    return found


def diff(files: dict, to: str, head: str, tmp: str) -> bytes:
    """The patch, git's own settings of the user aside. A carriage return inside would not survive the patch's own commit
    under core.autocrlf, so files with them go in as binary."""
    args = ("diff-tree", "-r", "-p", "--binary", "--full-index", "--no-renames", "--no-ext-diff", "--no-textconv", "--no-color",
            "--src-prefix=a/", "--dst-prefix=b/", "HEAD", to)
    body = git(*args).stdout
    if b"\r" in body:
        Path(tmp, "binary").write_text("* -diff\n")
        body = git("-c", f"core.attributesFile={tmp}/binary", *args).stdout
    names = "".join(f"#   {p if p.isprintable() else ascii(p)}\n" for p in files)
    return f"{head}{names}\n".encode("utf-8", "backslashreplace") + body


def left_out(path: str, reports: str) -> str:
    """Why nothing under this named path went into the patch."""
    if (path + "/").startswith(reports):
        return "отчёты итерации в патч не идут, у них свой коммит"
    if not os.path.lexists(os.path.join(TOP, path)):
        return "такого пути нет — опечатка или файл ещё не создан"
    if git("check-ignore", "-q", "--", path, check=False).returncode == 0:
        return "вне git (.gitignore) — остаётся только на этом компьютере"
    return "правок нет"


def save(*args: str) -> None:
    local = "--local" in args[:3]
    version, unit, *own = [a for i, a in enumerate(args) if i > 2 or a != "--local"]
    own = own[own[:1] == ["--"]:]
    plans, work = places(version)
    if not own:
        fail("не названы файлы задачи: save <версия> <задача> <путь>…")
    if unfinished():
        fail(f"идёт {unfinished()} — сначала закончите его или отмените, потом сохраняйте")
    if not local and not plans.is_dir():   # never made here: a mistyped number would look like one more open iteration
        fail(f"нет папки {plans} — проверьте номер версии и папку проекта; с --local патч ляжет в папку git и не уйдёт")
    wanted = {named(a): a for a in own}
    reports = inside(plans.parent) + "/"
    apart = lambda p: p.startswith((reports, ".pipeline-work/"))   # committed on their own; an executor's notes in a worktree
    mine = lambda rows: sorted(p for p in rows if not apart(p) and any(under(p, o) for o in wanted))
    see_through()
    with index_lock(), tempfile.TemporaryDirectory() as tmp:
        rows = changed()
        paths = mine(rows)
        for p in paths:
            if "D" not in rows[p] and os.path.isdir(os.path.join(TOP, p)) and not on_disk(p):
                fail(f"{p} — репозиторий внутри репозитория: его правки сохраните в нём самом, здесь уберите из списка")
        now = tree(paths, tmp)
        files = differ("HEAD", now)
        notes = [f"{arg}: {left_out(o, reports)}" for o, arg in wanted.items() if not any(under(p, o) for p in files)]
        if not files:
            fail("сохранять нечего" + listed(notes))
        patch = diff(files, now, f"# Незаконченная правка: вернуть в папку — save_patch.py restore <этот файл>\n# задача: {unit} · "
                     f"версия: {version} · сохранено: {time.strftime('%Y-%m-%d %H:%M')}\n# база: {text('rev-parse', 'HEAD')} "
                     "(для справки: отправка переписывает коммиты)\n# файлы:\n", tmp)
        if patched(patch, tmp) != now:
            fail("ничего не сохранено — патч на чистой копии дал не те же файлы; папка не тронута")
        risky = [] if local else secrets(files)
        if mine(changed()) != paths or tree(paths, tmp) != now:
            fail("ничего не сохранено — файлы менялись, пока шло сохранение: остановите того, кто их пишет, и повторите")
        folder = work if local or risky else plans
        work.mkdir(parents=True, exist_ok=True)
        stem = f"{label(unit)}-{chat() or 'nochat'}-{time.strftime('%Y%m%d-%H%M%S')}"
        for n in itertools.count(1):
            path = folder / f"{stem}{f'-{n}' if n > 1 else ''}.patch"
            with contextlib.suppress(FileExistsError), open(path, "xb") as f:
                try:
                    f.write(patch)
                    f.flush()
                except OSError:
                    path.unlink()
                    raise
                break
    away = inside(path).startswith("../")   # in git, but in another checkout
    print(f"патч: {path if folder == work or away else os.path.relpath(path, plans.parents[2])} — файлов: {len(files)}, папка не тронута"
          + listed(files))
    if risky:
        print("Похоже на секрет, поэтому патч не в plans/ и на GitHub не уйдёт — он только на этом компьютере:" + listed(risky))
    elif not local and subprocess.run(["git", "-C", str(plans), "check-ignore", "-q", "--", path.name], env=ENV).returncode == 0:
        print("Патч закрыт строкой .gitignore: чтобы он ушёл с отчётами, добавьте его через git add -f")
    if away and folder == plans:
        print("Это папка с веткой итерации: коммитить, отправлять и накладывать патч — из неё")
    if notes:
        print("Не вошло из названного:" + listed(notes))
    others = [p for p in rows if p not in files and not apart(p)]
    if others:
        print(f"Изменены и не названы ({len(others)}) — если среди них есть ваши, сохраните ещё раз вместе с ними:" + listed(others))


# ---- restore, send, undo, drop ---------------------------------------------------------------------------------------
def contents(data: bytes) -> dict[str, tuple[str, str]]:
    """The files of a patch: path → (contents before, contents after), "" — no file, "?" — only the mode changed."""
    files = {}
    for part in re.split(rb"^(?=diff --git )", data, flags=re.M)[1:]:
        name = part.partition(b"\n")[0][len(b"diff --git "):]
        name = name[:len(name) // 2]   # «a/x b/x»: one name twice, there are no renames
        name = codecs.escape_decode(name[1:-1])[0] if name.startswith(b'"') else name
        ids = re.search(rb"^index ([0-9a-f]+)\.\.([0-9a-f]+)", part, re.M)
        path_, now = os.fsdecode(name[2:]), tuple(i.decode().strip("0") and i.decode() for i in ids.groups()) if ids else ("?", "?")
        files[path_] = (files[path_][0], now[1]) if path_ in files else now   # a link made a file is two parts: gone, new
    return files


def opened(arg: str) -> tuple[Path, bytes, dict[str, tuple[str, str]]]:
    """The patch, its text and its files."""
    path = Path(arg).resolve() if Path(arg).is_file() else \
        next((p.resolve() for p in (project() / arg, Path(TOP) / arg) if p.is_file()), None)
    if not path:
        fail(f"нет такого файла: {arg}")
    data = path.read_bytes()
    if data.count(b"\n") == data.count(b"\r\n"):   # checked out under core.autocrlf; its own lines never end so
        data = data.replace(b"\r\n", b"\n")
    files = contents(data)
    if not files:
        fail(f"{path} — не патч: правок в нём нет")
    return path, data, files


def state(data: bytes, files: dict, tmp: str) -> tuple[str, list[str]]:
    """How the folder stands to the patch: base — its files are as before it, here — as after it, more — after it and
    edited since, done — the last commit holds it, moved — commits changed them, edited — uncommitted edits, broken — the
    patch gives other files."""
    held = {os.fsdecode(r.partition(b"\t")[2]): os.fsdecode(r.split()[2]) for r in git("ls-tree", "-r", "-z", "HEAD").stdout.split(b"\0") if r}
    moved = [p for p, (old, _) in files.items() if old != "?" and not same(held.get(p, ""), old)]
    now = tree(files, tmp)
    edited = list(differ("HEAD", now))
    if not moved:
        after = patched(data, tmp)
        gives = differ("HEAD", after) if after else {}
        if not gives or not all(all(map(same, gives.get(p, ("", "")), ids)) for p, ids in files.items() if "?" not in ids):
            return "broken", []
        if now == after or not edited:
            return ("here" if now == after else "base"), []
    if any(b != "?" for _, b in files.values()) and all(b == "?" or same(held.get(p, ""), b) for p, (_, b) in files.items()):
        return "done", edited
    if git("apply", "-R", "--check", "--no-ignore-whitespace", "-", feed=data, check=False).returncode == 0:
        return "more", edited or moved
    return ("moved", moved) if moved else ("edited", edited)


WHY = {"done": "эта правка уже закоммичена, патч больше не нужен: save_patch.py drop <версия> <задача>",
       "hidden": "git молча стёр бы файлы, которые вне git (.gitignore), — уберите их с этого места сами:",
       "raw": "git вернул бы эти файлы не такими, какие они сейчас (фильтр из .gitattributes):", "moved": "эти файлы изменились в коммитах после сохранения:", "edited": "в этих файлах есть незакоммиченные правки:",
       "more": "после сохранения эти файлы меняли ещё:", "base": "этой правки в папке сейчас нет",
       "broken": "патч повреждён: он даёт не те файлы, что были сохранены", "failed": "git не смог записать файлы:"}


def in_the_way(files: dict) -> list[str]:
    """Ignored files where the patch's files come or go: git deletes those without asking — a folder in a file's place, a
    file in a folder's."""
    spots = {p for p in files if os.path.isdir(os.path.join(TOP, p)) and not on_disk(p)}
    spots |= {str(up) for p in files for up in PurePosixPath(p).parents if str(up) != "." and on_disk(str(up))}
    rows = git("ls-files", "-o", "-i", "--exclude-standard", "-z", "--", *sorted(spots)).stdout if spots else b""
    return [os.fsdecode(r) for r in rows.split(b"\0") if r]


def lossy(files: dict) -> list[str]:
    """The patch's files a checkout would not give back as they lie here: a clean filter took something out of them."""
    out = []
    for p, (_, blob) in files.items():
        full = Path(TOP, p)
        if blob in ("", "?") or full.is_symlink() or not full.is_file():
            continue
        given, lying = (x.replace(b"\r\n", b"\n") for x in (git("cat-file", "--filters", f"--path={p}", blob).stdout, full.read_bytes()))
        out += [p] * (given != lying)
    return out


def leaving(data: bytes, files: dict, tmp: str) -> tuple[str, list[str]]:
    """state(), and for «here» — whether the files can leave the folder and come back whole."""
    what, names = state(data, files, tmp)
    for why, found in (("hidden", in_the_way), ("raw", lossy)) if what == "here" else ():
        if found(files):
            return why, found(files)
    return what, names


def switch(was: str, to: str, tmp: str) -> str:
    """The files that differ between the two trees, from the first to the second; what git said when it would not. It
    checks all of them against what state() has just read before it writes any, so an edit made meanwhile is never lost."""
    r = git("read-tree", "-m", "-u", "--no-sparse-checkout", was, to, index=os.path.join(tmp, "index"), check=False)
    return complaint(r) if r.returncode else ""


def lay(data: bytes, files: dict) -> tuple[str, list[str]]:
    """Lays the patch on a folder that is at its base: laid, else the state that was in the way and its files."""
    with tempfile.TemporaryDirectory() as tmp:
        what, names = state(data, files, tmp)
        if what != "base":
            return what, names
        if in_the_way(files):
            return "hidden", in_the_way(files)
        after = patched(data, tmp)
        said = switch("HEAD", after, tmp)
        wrong = [p for p, (a, b) in differ(tree(files, tmp), after).items() if a != b]
        return ("failed", [said] * bool(said) + wrong) if said or wrong else ("laid", [])


def back(files: dict, tmp: str) -> None:
    """After state() said «here»: the files to the last commit by name, new ones deleted. The index first — when another
    command holds it, nothing has changed yet."""
    git("reset", "-q", "HEAD", "--", *files)
    said = switch(text("write-tree", index=os.path.join(tmp, "index")), "HEAD", tmp)
    if said:
        fail(f"файлы к последнему коммиту не вернулись — {said}")


def by_hand(path: Path) -> str:
    return f'наложить вручную: git -C "{TOP}" apply --3way "{path}"'


def restore(arg: str) -> None:
    path, data, files = opened(arg)
    if unfinished():
        fail(f"идёт {unfinished()} — сначала закончите его или отмените; правка сохранена: {path}")
    see_through()
    what, names = lay(data, files)
    if what == "done":
        print(f"патч: {WHY[what]}" + (f"\nПосле коммита эти файлы меняли ещё:{listed(names)}" if names else ""))
    elif what == "laid":
        print(f"патч: правка возвращена в папку, файлов: {len(files)}" + listed(files))
    elif what in ("here", "more"):
        print("патч: эта правка уже в папке, ничего не изменено" + (f"; {WHY[what]}{listed(names)}" if names else ""))
    else:
        fail(f"не наложен — {WHY[what]}{listed(names)}\nПравка сохранена: {path}" + f", {by_hand(path)}" * (what == "moved"))


def undo(arg: str) -> None:
    path, data, files = opened(arg)
    see_through()
    with tempfile.TemporaryDirectory() as tmp:
        what, names = leaving(data, files, tmp)
        if what != "here":
            fail(f"папка не тронута — {WHY[what]}{listed(names)}")
        back(files, tmp)
    print(f"патч: файлы вернулись к последнему коммиту, правка сохранена: {path}" + listed(files))


def send(arg: str, *more: str) -> None:
    path, data, files = opened(arg)
    branch = text("rev-parse", "--abbrev-ref", "HEAD")

    at = path.parent   # …/documentation/plans/<version> of this checkout says whose the patch is
    home = path.parents[3] if at.match("documentation/plans/*") and project_scope.repository(at) == Path(TOP) else project(at.name)
    # a patch of plans/ that was not committed would stay here while the branch goes without it
    own = ["--own", os.path.relpath(path, home)] if Path(TOP) in path.parents and "pipeline-work" not in path.parts else []

    def push() -> int:
        sys.stdout.flush()
        return subprocess.run([sys.executable, str(HERE / "push_branch.py"), str(home), "--new", *more, *own]).returncode

    behind = branch.startswith("iteration/") and not unfinished() \
        and git("fetch", "-q", "origin", branch, check=False).returncode == 0 and text("rev-list", "--count", "HEAD..FETCH_HEAD") != "0"
    rows = changed()
    if not behind or not rows:   # nothing to take from origin, or nothing in the way of taking it
        sys.exit(push())
    kept = f"ветка не ушла, правка сохранена здесь: {path}\nВ origin/{branch} есть чужие коммиты, а взять их мешает "
    others = [p for p in rows if p not in files]
    if others:
        fail(f"{kept}незакоммиченное не из этого патча. Свои отчёты и сам патч закоммитьте и повторите; чужое не "
             "трогайте — ветка уйдёт, когда его закоммитят:" + listed(others))
    see_through()
    code = 1
    with tempfile.TemporaryDirectory() as tmp:
        what, names = leaving(data, files, tmp)
        if what != "here":
            fail(f"{kept}сама эта правка: {WHY[what]}{listed(names)}" if what in ("hidden", "raw") else
                 f"{kept}правка, которая не совпала с патчем: {WHY[what]}{listed(names)}\nСохраните файлы заново, "
                 "закоммитьте новый патч и повторите с ним")
        print(f"патч: на время отправки правка убрана из папки, она сохранена: {path}")
        try:
            back(files, tmp)
            code = push()
        finally:
            if unfinished():   # the push was killed inside its rebase: nothing was under way before it
                git("rebase", "--abort", check=False)
            what, names = lay(data, files)
            if what in ("laid", "here"):
                print("патч: правка снова в папке")
            elif what == "done":   # somebody else's commit brought the same
                print(f"патч: {WHY[what]}")
            else:
                print(f"патч: правка сохранена: {path}, {by_hand(path)}\nСама не легла — {WHY[what]}{listed(names)}")
                code = 1
    sys.exit(code)


def drop(version: str, unit: str, *others: str) -> None:
    folders = places(version)
    lying = [p for f in folders if f.is_dir() for p in sorted(f.glob("*.patch"))]
    of_unit = lambda who: [p for p in lying if re.fullmatch(rf"{re.escape(label(unit))}-{who}-\d{{8}}-\d{{6}}(-\d+)?\.patch", p.name)]
    gone = of_unit(chat()) if chat() else []
    for arg in others:
        path = next((p for p in lying if p.name == Path(arg).name), None)
        if not path:
            fail(f"{arg} — не патч версии {version}, ничего не удалено")
        gone.append(path)
    gone = sorted(set(gone))
    for p in gone:
        p.unlink()
    left = [p.name for p in of_unit("[^-]+") if p not in gone]
    print(f"патч: удалено: {len(gone)}" + listed(p.name for p in gone))
    if any(p.parent == folders[0] for p in gone):
        print("Удаление закоммитьте вместе с отчётами итерации")
    if left:
        print("Остались патчи этой задачи из других чатов — удалить можно, назвав их:" + listed(left))


COMMANDS = {"save": (save, 3, 0), "restore": (restore, 1, 1), "send": (send, 1, 0), "undo": (undo, 1, 1), "drop": (drop, 2, 0)}


def main() -> None:
    name, args = (sys.argv[1:] or [""])[0], sys.argv[2:]
    command, least, most = COMMANDS.get(name, (None, 0, 0))
    if not command or len(args) < least or most and len(args) > most:
        sys.exit(__doc__)
    sys.stdout.reconfigure(errors="backslashreplace")   # a file name may hold bytes that are no text
    try:
        start()
        command(*args)
    except KeyboardInterrupt:
        fail("прервано")
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        fail(f"не получилось — {e}")


if __name__ == "__main__":
    main()
