"""Rebuild the documentation site in the background after a document changes; make it match before a commit.

    python3 rebuild.py <project dir> [--api]   # queue a rebuild (--api: the contract changed, rebuild its page)
    python3 rebuild.py <project dir> --api --force   # a build the user asked for: also a first site the hook
                                               # would not start (another repository, a declined site)
    python3 rebuild.py <project dir> --wait    # block until no rebuild runs or is queued, and build a site that
                                               # does not match its documents (a script, a merge or the shell
                                               # changed them, which starts no hook). Exit 0: it matches them.
                                               # Exit 2: it does not — one line says why
    python3 rebuild.py <project dir> --wait --report   # then print the last build's report (pages, ids, links)
    python3 rebuild.py <project dir> --if-outdated  # open-docs: the same wait and check, then build a missing site
                                               # or rebuild one another plugin version built; one line says which
                                               # (exit 1: no documentation/ at all, exit 2: the build failed)

`docs-site` and `open-docs` build through this script, never by calling build_site.py beside a running worker: the
worker swaps the whole site folder in at the end of its build, so a second, parallel build loses its output or
its folder mid-write.

Called by the plugin's PostToolUse hook (hooks/site-rebuild.sh) on every edit under documentation/ — plans/ and the
site itself left out. A pipeline project without a site gets one at its first document (a full build, the API page
too) — not another repository that merely has a documentation/ folder, and not a project whose user declined the
site for good (`docs-site` in documentation/.dev-pipeline.json → skipped). One build
runs at a time: an edit during a build queues exactly one more, so a burst of edits costs two builds, not twenty.
Without --api the bundled contract is reused (bundling it takes seconds to minutes); with it, rebundled.

Whether the site matches the documents is decided by their content (build_site.fingerprint, kept in the site), not
by their dates: a deletion counts, a fresh clone does not. A build that fails leaves the previous site, so its
fingerprint stays behind and the next call tries again by itself. State in <git dir>/pipeline-work/:
site-build.lock (there while a build runs: an OS lock the worker and its builder hold, so a dead one blocks nothing),
site-build.pending (a queued rebuild, «api» when the contract changed), site-build.failed (what the last build was
when it failed), site-build.api-tried and site-build.api-said (the poorer API page this machine could not better, and
the one the user was told of) and site-build.log (the last build's report); a project in a subfolder
has its own set, in sites/<its folder>/, or the worker of its neighbour would take its place in the queue. The site is
swapped in whole at the end of a build, so a reader never sees half of it.
"""
from __future__ import annotations

import fcntl
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # build_site is imported where it is needed: a queued rebuild does without it
# seconds a build may take, and a call waits for another's (the tests shorten it)
LIMIT = float(os.environ.get("DEV_PIPELINE_SITE_LIMIT") or 600)


def work_dir(root: Path, create: bool = True) -> Path:
    try:
        git, _, inner = subprocess.run(["git", "-C", str(root), "rev-parse", "--git-dir", "--show-prefix"], capture_output=True,
                                       text=True, timeout=10).stdout.strip("\n").partition("\n")
    except Exception:
        git = inner = ""
    base = (root / git) if git and not os.path.isabs(git) else Path(git) if git else root
    d = base.resolve() / "pipeline-work" / ("sites/" + inner if inner else "")
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def wanted(root: Path) -> bool:
    """A first site only in a pipeline project (requirements, plans or the plugin stamp under documentation/) — the
    plugin is installed per user, and another repository's documentation/ is not its business — and not when the
    user declined the site for good (upgrade-docs → skip docs-site)."""
    doc = root / "documentation"
    if not any((doc / p).exists() for p in ("requirements", "plans", ".dev-pipeline.json")):
        return False
    try:
        return "docs-site" not in (json.loads((doc / ".dev-pipeline.json").read_text()).get("skipped") or [])
    except (OSError, ValueError, AttributeError):
        return True


def lock_file(lock: Path):
    """The open lock file when this process got the lock, else None: two callers cannot both get it, and it goes
    with its holders."""
    for _ in range(10):  # another call's look at the lock (busy) holds it for an instant
        held = open(lock, "a")
        try:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if os.fstat(held.fileno()).st_ino == os.stat(lock).st_ino:  # not a file its last holder just removed
                return held
        except OSError:
            pass
        held.close()
        time.sleep(0.05)
    return None


def busy(lock: Path) -> bool:
    try:
        with open(lock) as f:
            fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return False


def build(root: Path, log: Path, api: bool, lock: int) -> int:
    """One run of the builder, its output in the log; the exit code. A failed one leaves no half-built folder."""
    doc = root / "documentation"
    cmd = [sys.executable, str(HERE / "build_site.py"), "--docs", str(doc), "--out", str(doc / "_web-docs")]
    with open(log, "w", encoding="utf-8") as out:
        try:
            # pass_fds: the builder holds the lock too — a worker killed beside it lets nobody start a second one
            code = subprocess.run(cmd + ([] if api else ["--keep-api"]), cwd=root, stdout=out, stderr=subprocess.STDOUT,
                                  timeout=LIMIT, pass_fds=(lock,), env={**os.environ, "PYTHONIOENCODING": "utf-8"}).returncode
        except subprocess.TimeoutExpired:
            code = 1
            out.write(f"\nсборка не уложилась в {LIMIT:g} с и остановлена\n")
        except OSError as e:
            code = 1
            out.write(f"\nсборщик не запустился: {e}\n")
    if code:
        shutil.rmtree(doc / "._web-docs.building", ignore_errors=True)  # or git would pick it up
    return code


def worker(root: Path, d: Path):
    """Build while a rebuild is queued. The last build's exit code; None when nothing was built here (another worker
    holds the lock, or nothing is queued)."""
    from build_site import recorded
    lock, pending, log, failed = (d / f"site-build.{x}" for x in ("lock", "pending", "log", "failed"))
    code = None
    while pending.exists():  # looked at again after the lock is let go: an edit may queue in between
        held = lock_file(lock)
        if held is None:
            break
        with held:
            while pending.exists():
                what = pending.read_text().strip()
                pending.unlink()
                code = build(root, log, what == "api", held.fileno())
                if code:
                    failed.write_text(what)
                else:
                    failed.unlink(missing_ok=True)
                    have = recorded(root / "documentation" / "_web-docs")
                    if poorer(have):  # this machine has tried
                        (d / "site-build.api-tried").write_text(attempt(have), encoding="utf-8")
            lock.unlink(missing_ok=True)  # while still held: the file stands only while a build may run
    return code


def last_line(log: Path) -> str:
    try:
        lines = [x.strip() for x in log.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
    except OSError:
        lines = []
    return lines[-1][:300] if lines else "сборщик ничего не сообщил"


def api_of(have: dict) -> str:
    """The contract's value a site carries, without the mark of a poorer page."""
    from build_site import TABLE, UNCHECKED
    value = have.get("api") or ""
    return next((value[len(m):] for m in (TABLE, UNCHECKED) if value.startswith(m)), value)


def poorer(have: dict) -> bool:
    """The API page is a table, or an old one nobody could check: a machine tries once to make the real one."""
    return api_of(have) != (have.get("api") or "")


def attempt(have: dict) -> str:
    """What site-build.api-tried holds: the page and what this machine lacks, so installing Node.js is a new try."""
    from build_site import tool_versions
    return f"{have['api']} {tool_versions.node_problem('@redocly/cli')}"


def same(state: Path, value: str) -> bool:
    try:
        return state.read_text(encoding="utf-8") == value
    except OSError:
        return False


def api_note(root: Path, d: Path) -> str:
    """What to tell the user of a poorer API page, once per contract on this machine; else ""."""
    from build_site import TABLE, recorded
    have = recorded(root / "documentation" / "_web-docs")
    if not poorer(have) or same(d / "site-build.api-said", have["api"]):
        return ""
    d.mkdir(parents=True, exist_ok=True)
    (d / "site-build.api-said").write_text(have["api"])
    return ("site: страница API — таблица операций вместо интерактивной: " if have["api"].startswith(TABLE) else
            "site: страница API осталась прежней, совпадает ли она с контрактом, неизвестно: ") + \
        "собрать новую здесь не вышло (нужны Node.js и сеть). Скажите пользователю"


def lagging(root: Path, d: Path) -> str:
    """«page» or «api» — what to build when the site does not match the documents — or "". With no site yet, only a
    pipeline project that has documents lags."""
    from build_site import fingerprint, recorded, sources
    doc = root / "documentation"
    site = doc / "_web-docs"
    if not (site / "index.html").exists():
        return "api" if wanted(root) and sources(doc) else ""
    have, now = recorded(site), fingerprint(doc)
    if api_of(have) != now["api"] or poorer(have) and not same(d / "site-build.api-tried", attempt(have)):
        return "api"
    return "" if have.get("docs") == now["docs"] else "page"


def settle(root: Path, d: Path) -> tuple:
    """Bring the site to its documents: wait for a running rebuild, run a queued one, build a lagging site or retry
    a failed build. Returns (why it does not match — "" when it does, how many builds ran here)."""
    lock, pending, log, failed = (d / f"site-build.{x}" for x in ("lock", "pending", "log", "failed"))
    end, built = time.monotonic() + LIMIT, 0
    try:
        while True:
            queued = pending.exists()  # before the lock: a worker takes the lock first, then the queue
            if busy(lock):
                if time.monotonic() > end:
                    return f"сборка ещё идёт дольше {LIMIT:g} с, вторую рядом не запускаю", built
                time.sleep(0.2)
                continue
            what = lagging(root, d) or (failed.read_text().strip() if failed.exists() else "")
            if not queued and not pending.exists():
                if not what:
                    return "", built
                if built >= 3:
                    return "документы меняются во время сборки", built
                d.mkdir(parents=True, exist_ok=True)
                pending.write_text(what)
            elif what == "api":
                pending.write_text(what)
            code = worker(root, d)
            if code:
                if failed.exists() and not (root / "documentation" / "_web-docs" / "index.html").exists() and not wanted(root):
                    failed.unlink()  # a site asked for once, not the pipeline's: said now, not at every commit
                return last_line(log), built
            built += code == 0
    except OSError as e:
        return f"{type(e).__name__}: {e}", built


def if_outdated(root: Path) -> int:
    """A missing site is built, a lagging one and one another plugin version built are rebuilt (a new version's site
    features — a back button, a new page — appear only after a rebuild); all through the queue, and waited for."""
    doc = root / "documentation"
    if not doc.is_dir():
        print("site: documentation/ нет — показывать нечего")
        return 1
    try:
        d = work_dir(root)
    except OSError as e:
        print(f"site: НЕ проверен — {type(e).__name__}: {e}. " + ("Есть прежний сайт, он мог устареть"
              if (doc / "_web-docs" / "index.html").exists() else "Сайта нет"))
        return 2
    from build_site import plugin_version
    want = plugin_version()
    index, stamp = doc / "_web-docs" / "index.html", doc / "_web-docs" / "assets" / "plugin-version.txt"
    version = lambda: stamp.read_text(encoding="utf-8").strip() if stamp.exists() else ""
    had, have = index.exists(), version()
    why, built = settle(root, d)
    if not why and (not index.exists() or version() != want):
        (d / "site-build.pending").write_text("api")
        why, more = settle(root, d)
        built += more
    if why:
        print(f"site: НЕ пересобран — {why}. Есть прежний сайт, он устарел" if index.exists()
              else f"site: НЕ собран — {why}. Сайта нет")
        return 2
    if not had:
        done = "собран сейчас"
    elif have != want:
        done = f"пересобран для плагина {want or '?'}" + (f" (был собран плагином {have})" if have else "")
    elif built:
        done = "пересобран: документы изменились"
    else:
        done = ""
    print(f"site: {done} — в git войдёт со следующим коммитом документов" if done else f"site: актуален (плагин {want or '?'})")
    note = api_note(root, d)
    if note:
        print(note)
    return 0


def main() -> None:
    args = sys.argv[1:]
    root = Path(next((a for a in args if not a.startswith("--")), os.getcwd())).resolve()
    if "--if-outdated" in args:
        sys.exit(if_outdated(root))
    first = not (root / "documentation" / "_web-docs" / "index.html").exists()
    if first and "--wait" not in args and "--worker" not in args and "--force" not in args and not wanted(root):
        return  # no site, and this project is not the pipeline's or declined one
    d = work_dir(root, create="--wait" not in args)
    lock, pending = d / "site-build.lock", d / "site-build.pending"
    if "--wait" in args:
        why = settle(root, d)[0]
        if why:
            state = "НЕ пересобран, сайт устарел" if (root / "documentation" / "_web-docs" / "index.html").exists() \
                else "НЕ собран, сайта нет"
            print(f"site: {state} — documentation/_web-docs не коммитьте: документы закоммитьте без него и скажите "
                  f"пользователю. Причина: {why}")
            sys.exit(2)
        note = api_note(root, d)
        if note:
            print(note)
        if "--report" in args:
            log = d / "site-build.log"
            print(log.read_text(encoding="utf-8").rstrip() if log.exists() else "no build has run yet")
        return
    if "--worker" in args:
        worker(root, d)
        return
    api = "--api" in args or first  # the first build makes the API page as well
    if api or not pending.exists() or pending.read_text().strip() != "api":
        pending.write_text("api" if api else "page")
    if not busy(lock):  # two calls may both start one: the lock lets one build
        subprocess.Popen([sys.executable, __file__, str(root), "--worker"], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, start_new_session=True, cwd=root)


if __name__ == "__main__":
    main()
