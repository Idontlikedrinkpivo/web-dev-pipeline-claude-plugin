"""Run a check (tests, lint, typecheck) with its full output in a file and a short summary on stdout.

    python3 run_check.py <name> -- <command and its arguments>

The orchestrator and the executors read the summary, not hundreds of lines of output: the exit code, how many
tests passed, failed and were skipped, the failing tests with the first lines of their errors, and the path of the
full log (under `<git dir>/pipeline-work/<version>/checks/` while an iteration is open, else `pipeline-work/checks/`). What is dropped is decided here, not by the reader. When the
output cannot be parsed, or the command failed and no failing test was named, the summary prints the last 60
lines instead — more, never less.

The counts of the previous run with the same <name> are kept beside the log: fewer tests than last time, or more
skipped, is flagged «⚠» — a test that quietly disappeared or was switched off. Exit code: the command's own.

Two refusals (exit 3, nothing run). The tests would wipe the stand's data: TEST_DATABASE_URL is the database of
DATABASE_URL, whoever logs in and however the server is written, or has no «test» in its name, or only DATABASE_URL is
set for a test command. And another run_check on the same test database is still running — two suites on one database
give false failures. Shares of a mutation run, each on its
own `<project>_test_mut_<k>`, run side by side (work → references/health.md).

A Playwright suite (`playwright test`, not `--list`) in a project with an open iteration's progress.md gets its
«e2e» section by itself: the suite's size from `--list`, `--reporter=list` added when no reporter is given, and
pipeline/scripts/progress_e2e.py run every minute over the streamed log and once at the end. A Playwright suite
without `-g` / `--grep` is flagged «⚠»: a unit's check runs only its own cases (work → Step 5.3), the whole suite
once at the end of a stream or the run. A Playwright run in which no test passed is a failure whatever its own exit
code says (exit 1): `-g TC-441` that matched nothing once came back as 0 and read as a pass.
`go test` hides the number of its tests and every skip unless it runs with -v or -json: -v is added to a bare
`go test`, and a target that runs it without -v (`make test`) is flagged «⚠». A `go test -run` that matched nothing
also exits 0 by itself and is a failure here.
Recognised: Vitest / Jest, pytest, Playwright, go test, tsc, ESLint, Ruff, golangci-lint; anything else gets the exit code and the tail.
Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlparse

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def git_dir(which: str = "--absolute-git-dir") -> Path:
    try:
        out = subprocess.run(["git", "rev-parse", "--path-format=absolute", which], capture_output=True, text=True).stdout.strip()
        if out:
            return Path(out)
    except OSError:
        pass
    return Path(".git")


GO_RESULT = re.compile(r"^\s*--- (PASS|FAIL|SKIP): (\S+)")
GO_PACKAGE = re.compile(r"^(?:ok  |FAIL)\t\S")


def go_plain(text: str) -> str:
    """The output of `go test -json` as -v prints it; any other text as it is."""
    if '"Action":"' not in text:
        return text
    out = []
    for line in text.splitlines(keepends=True):
        try:
            event = json.loads(line) if line.startswith("{") else None
        except ValueError:
            event = None
        out.append(event.get("Output", "") if isinstance(event, dict) and "Action" in event else line)
    return "".join(out)


def go_tests(text: str) -> list[tuple[str, str, str]]:
    """(PASS | FAIL | SKIP, the test, its first message) of every go test that has no subtests of its own."""
    found: list[tuple[str, str, str]] = []
    package: dict[str, str] = {}
    said: dict[str, str] = {}
    now = ""

    def close() -> None:                           # test names repeat between packages, so each package by itself
        parents = {name.rsplit("/", i)[0] for name in package for i in range(1, name.count("/") + 1)}
        found.extend((result, name, said.get(name, "")) for name, result in package.items() if name not in parents)
        package.clear()
        said.clear()

    for line in text.splitlines():
        m = re.match(r"^=== (?:RUN|NAME|CONT)\s+(\S+)", line)
        if m:
            now = m.group(1)
            continue
        m = GO_RESULT.match(line)
        if m:
            now = m.group(2)
            package[now] = m.group(1)
            continue
        m = re.match(r"^\s+(\S+\.go:\d+: .+)$", line)
        if m:
            said.setdefault(now, m.group(1).strip())
        if GO_PACKAGE.match(line):
            close()
    close()
    return found


def counts(text: str) -> dict:
    c: dict = {}
    for result, _, _ in go_tests(text):
        k = {"PASS": "passed", "FAIL": "failed", "SKIP": "skipped"}[result]
        c[k] = c.get(k, 0) + 1
    if c or re.search(r"^ok  \t\S", text, re.M):
        m = re.search(r"^(\d+) issues?:", text, re.M)      # golangci-lint before the tests in one target
        return {**c, "errors": int(m.group(1))} if m else c
    # Vitest / Jest: "Tests  12 passed | 1 failed | 2 skipped (15)" or "Tests: 1 failed, 12 passed, 15 total"
    m = re.search(r"^\s*Tests:?\s+(.*)$", text, re.M)
    if m:
        for n, k in re.findall(r"(\d+)\s+(passed|failed|skipped|todo|pending)", m.group(1)):
            c[k] = c.get(k, 0) + int(n)
    # pytest: "=== 3 failed, 40 passed, 2 skipped in 1.2s ==="
    m = re.search(r"^=+ (.*?) in [\d.]+s", text, re.M)
    if m and not c:
        for n, k in re.findall(r"(\d+) (passed|failed|skipped|error|errors|xfailed|xpassed)", m.group(1)):
            c["failed" if k.startswith("error") else k] = c.get(k, 0) + int(n)
    # Playwright: "  12 passed (30s)", "  1 failed", "  2 skipped", "  1 flaky"
    if not c:
        for n, k in re.findall(r"^\s+(\d+) (passed|failed|skipped|flaky|did not run)\b", text, re.M):
            c[k] = c.get(k, 0) + int(n)
    # tsc: "Found 3 errors"; ESLint: "✖ 5 problems (3 errors, 2 warnings)"; Ruff: "Found 4 errors."
    m = re.search(r"Found (\d+) errors?", text)
    if m:
        c["errors"] = int(m.group(1))
    m = re.search(r"✖ (\d+) problems? \((\d+) errors?, (\d+) warnings?\)", text)
    if m:
        c["errors"], c["warnings"] = int(m.group(2)), int(m.group(3))
    m = re.search(r"^(\d+) issues?:", text, re.M)          # golangci-lint
    if m:
        c["errors"] = int(m.group(1))
    return c


def failures(text: str) -> list[str]:
    pats = [r"^\s*(?:FAIL|×|✗|✘)\s+(.+)$", r"^FAILED (.+)$", r"^\s+\d+\) (\[[^\]]+\] › .+)$",
            r"^(.+\.(?:ts|tsx|js|py)\(\d+,\d+\): error .+)$", r"^(.+:\d+:\d+: \w+ .+)$",
            r"^(\S+\.go:\d+:\d+: .+)$", r"^(panic: .+)$", r"^FAIL\t(\S+ \[(?:build|setup) failed\])"]
    found: list[str] = [f"{name} — {said}" if said else name for result, name, said in go_tests(text) if result == "FAIL"]
    for p in pats if not found else pats[1:]:              # go's own «FAIL <package>» adds nothing to its tests
        for m in re.finditer(p, text, re.M):
            line = m.group(1).strip()[:240]
            if line not in found:
                found.append(line)
    return found[:30]


GO_TEST = re.compile(r"\bgo\s+(?:-C\s+\S+\s+)?test\b")
# `make` is here because `make test` and `make check` start the suite of a Go or a Python project
TEST_RUNNER = re.compile(r"\b(?:vitest|jest|pytest|playwright|stryker|mutmut|npm|pnpm|yarn|gotestsum|make)\b|" + GO_TEST.pattern)


# the tests themselves: `npm run build` or `make lint` with a stand's DATABASE_URL is no danger to it
DATABASE_TESTS = re.compile(r"(?:^|[\s/])(?:vitest|jest|pytest)(?=\s|$)|" + GO_TEST.pattern)


def db_name(url: str) -> str:
    return urlparse(url).path.lstrip("/").split("?")[0]


def db_place(url: str) -> tuple:
    """(server, port, database): one database has many addresses — `localhost` and `127.0.0.1`, another login, `sslmode`."""
    try:
        u = urlparse(url)
        said = dict(parse_qsl(u.query))   # libpq takes them from there too: postgres:///x?host=…&port=…
        host = u.hostname or said.get("host") or "localhost"
        return ("localhost" if host in ("127.0.0.1", "::1", "0.0.0.0") else host, u.port or int(said.get("port") or 5432),
                unquote(db_name(url)) or said.get("dbname", ""))
    except ValueError:
        return (url,)


def database_guard(cmd: list[str]) -> str:
    """Why this test run must not start, or "" (work → references/run-hygiene.md → The database)."""
    test_url, stand_url = os.environ.get("TEST_DATABASE_URL", ""), os.environ.get("DATABASE_URL", "")
    line = " ".join(cmd)
    if not test_url:
        if stand_url and DATABASE_TESTS.search(line):
            return ("задан только DATABASE_URL — тесты пошли бы по базе стенда. Нужна отдельная база в TEST_DATABASE_URL; "
                    "этим тестам база не нужна — запустить через env -u DATABASE_URL")
        return ""
    if not TEST_RUNNER.search(line):
        return ""
    if stand_url and db_place(test_url) == db_place(stand_url):
        return "TEST_DATABASE_URL совпадает с DATABASE_URL — тесты прошли бы по базе стенда"
    if "test" not in db_name(test_url).lower():
        return (f"в имени тестовой базы «{db_name(test_url)}» нет «test» — так названа не тестовая база; "
                "тесты, которые чистят и мигрируют схему, работают только на своей")
    return ""


def take_lock(folder: Path, name: str) -> Path | None:
    """One test run at a time on one test database: a second one refuses instead of colliding with the first."""
    url = os.environ.get("TEST_DATABASE_URL", "")
    if not url:
        return None
    locks = folder / "locks"
    locks.mkdir(parents=True, exist_ok=True)
    lock = locks / (hashlib.sha1(repr(db_place(url)).encode()).hexdigest()[:12] + ".lock")
    try:
        pid, started, who = lock.read_text().split("\t", 2)
        os.kill(int(pid), 0)                       # still running?
        print(f"{name}: не запущено — на этой тестовой базе ({db_name(url)}) уже идёт прогон «{who.strip()}» "
              f"(pid {pid}, с {started}). Дождитесь его конца: два прогона на одной базе дают ложные падения "
              "(work → references/run-hygiene.md → The database).")
        sys.exit(3)
    except (OSError, ValueError):
        pass                                       # no lock, or its run has ended
    lock.write_text(f"{os.getpid()}\t{datetime.now():%H:%M:%S}\t{name}")
    return lock


def go_verbose(cmd: list[str]) -> list[str]:
    """-v for a bare `go test`: without it neither the number of tests nor a skip is printed."""
    line = " ".join(cmd)
    if Path(cmd[0]).name != "go" or not GO_TEST.search(line) or re.search(r"\s--?(?:test\.)?(?:v|json)(?:[\s=]|$)", line):
        return cmd
    at = cmd.index("test") + 1
    return [*cmd[:at], "-v", *cmd[at:]]


PIPELINE = Path(__file__).resolve().parents[2] / "pipeline" / "scripts"


def project() -> Path | None:
    """The project this runs in. A check never stops to ask: with several, None — no e2e section, the log outside the versions."""
    sys.path.insert(0, str(PIPELINE))
    import project_scope
    mine = project_scope.active(".")
    return mine[0] if len(mine) == 1 else None


def logs() -> Path:
    """The folder of the logs: the open version's, for its close removes that one whole."""
    home, work = project(), git_dir() / "pipeline-work"
    if not home:
        return work / "checks"
    import project_memory   # project() has shown where it lies
    return work / (project_memory.current(home) or "") / "checks"


def e2e_progress(cmd: list[str]) -> tuple | None:
    """A Playwright suite in a project with an open iteration: (the command with a list reporter, the run's
    progress.md, the suite's size, the last update) — so the «e2e» section of the progress page appears and moves
    by itself (work → references/progress-file.md → The e2e section). None for anything else."""
    line = " ".join(cmd)
    if not re.search(r"playwright\s+test\b", line) or "--list" in line:
        return None
    home = project()
    vs = [p for p in ((home / "documentation/plans").glob("*") if home else ()) if p.is_dir() and re.fullmatch(r"\d+(\.\d+)*", p.name)
          and not (p / "summary.md").exists() and (p / "progress.md").exists()]
    if not vs:
        return None
    md = max(vs, key=lambda p: [int(x) for x in p.name.split(".")]) / "progress.md"
    try:
        listed = subprocess.run(cmd + ["--list"], capture_output=True, text=True, timeout=180).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"Total:\s*(\d+)\s+tests?", listed)
    if not m:
        return None
    if "--reporter" not in line:
        cmd = cmd + ["--reporter=list"]   # the list reporter's lines are what progress_e2e.py reads
    update_e2e(None, md, int(m.group(1)))
    return cmd, md, int(m.group(1)), time.time()


def update_e2e(log: Path | None, md: Path, total: int, done: bool = False) -> None:
    script = PIPELINE / "progress_e2e.py"
    if script.exists():
        args = [sys.executable, str(script), str(log or md.with_suffix(".nolog")), str(md), "--total", str(total)]
        subprocess.run(args + (["--done"] if done else []), capture_output=True, text=True)


def main() -> None:
    args = sys.argv[1:]
    if len(args) < 3 or args[1] != "--":
        sys.exit(__doc__)
    name, cmd = re.sub(r"[^\w.-]", "_", args[0]), args[2:]
    why = database_guard(cmd)
    if why:
        print(f"{name}: не запущено — {why}.")
        sys.exit(3)
    folder = logs()
    folder.mkdir(parents=True, exist_ok=True)
    lock = take_lock(git_dir("--git-common-dir") / "pipeline-work" / "checks", name)   # one for every worktree and version: they may share the database
    log = folder / f"{name}-{datetime.now():%Y%m%d-%H%M%S-%f}.log"
    line = " ".join(cmd)
    unfiltered = (re.search(r"playwright\s+test\b", line) and "--list" not in line
                  and not re.search(r"(?:^|\s)(?:-g|--grep)(?:\s|=|$)", line))
    cmd = go_verbose(cmd)
    e2e = e2e_progress(cmd)
    if e2e:
        cmd = e2e[0]
    try:
        with log.open("w", encoding="utf-8") as fh:   # streamed, so a long suite's progress can be read while it runs
            fh.write(f"$ {' '.join(cmd)}\n")
            fh.flush()
            proc = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT, text=True, errors="replace")
            while proc.poll() is None:
                time.sleep(2)
                if e2e and time.time() - e2e[3] >= float(os.environ.get("RUN_CHECK_E2E_EVERY", "60")):
                    e2e = (*e2e[:3], time.time())
                    update_e2e(log, e2e[1], e2e[2])
        if e2e:
            update_e2e(log, e2e[1], e2e[2], done=True)
    finally:
        if lock:
            lock.unlink(missing_ok=True)
    text = go_plain(ANSI.sub("", log.read_text(encoding="utf-8", errors="replace").split("\n", 1)[-1]))
    c = counts(text)
    last_file = folder / f"{name}.last.json"
    try:
        last = json.loads(last_file.read_text())
    except (OSError, ValueError):
        last = {}
    total = sum(v for k, v in c.items() if k in ("passed", "failed", "skipped", "flaky", "todo", "xfailed", "xpassed"))
    warn = []
    if unfiltered:
        warn.append(f"⚠ e2e без -g: прогнан весь набор ({total or '?'} тестов). Если это проверка юнита — "
                    "только его кейсы (-g с его TC); весь набор — один раз в конце потока или прогона")
    if re.search(r"^ok  \t\S+\t(?!.*\[no tests? )", text, re.M) and not any(k in c for k in ("passed", "failed", "skipped")):
        warn.append("⚠ go test без -v: ни числа тестов, ни пропущенных не видно — добавьте -v в цель, которая его запускает")
    if last.get("total") and total and total < last["total"]:
        warn.append(f"⚠ тестов стало меньше: было {last['total']}, стало {total}")
    if c.get("skipped", 0) > last.get("skipped", 0) and "skipped" in last:
        warn.append(f"⚠ пропущенных стало больше: было {last['skipped']}, стало {c['skipped']}")
    if total:
        last_file.write_text(json.dumps({"total": total, "skipped": c.get("skipped", 0)}))
    shown = " · ".join(f"{k} {v}" for k, v in c.items()) or "счётчиков не нашёл"
    print(f"{name}: код {proc.returncode} · {shown} · полный вывод: {log}")
    for w in warn:
        print(w)
    fails = failures(text) if proc.returncode or c.get("failed") or c.get("errors") else []
    for f in fails:
        print(f"  ✗ {f}")
    if (proc.returncode and not fails) or (not c and proc.returncode):
        print("— последние строки —")
        print("\n".join(text.rstrip().splitlines()[-60:]))
    ran = re.search(r"playwright\s+test\b", line) and "--list" not in line
    if ran and not proc.returncode and not c.get("passed") and not c.get("flaky") and \
            (c or re.search(r"No tests found|Running 0 tests", text) or not text.strip()):
        print(f"{name}: не пройдено — ни один тест не прошёл ({shown}); проверьте фильтр -g: названия берутся из "
              "спека (`playwright test --list`)")
        sys.exit(1)
    if not proc.returncode and "[no tests to run]" in text and not c.get("passed"):
        print(f"{name}: не пройдено — под -run не нашлось ни одного теста ({shown})")
        sys.exit(1)
    sys.exit(proc.returncode)


if __name__ == "__main__":
    main()
