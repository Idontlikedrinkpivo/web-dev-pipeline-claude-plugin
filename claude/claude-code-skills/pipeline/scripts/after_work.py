#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The two checks after the code — the UI acceptance run and the security audit — read from their reports and git.

    python3 after_work.py [<project dir>]                  # where each stands and what comes next
    python3 after_work.py [<project dir>] stand [--wait]   # may the audit send requests to the test stand now

In an iteration of the new order both open together once `work` closes, and what they find goes into one fix plan
(pipeline → references/two-checks.md). Nothing about them is remembered by a session: each report says it itself, so another
session and another machine read the same. Two lines of a report are read:

    Verdict: …        `идёт …` while it runs; then PASS | DEFECTS | BLOCKED (test-run.md), PASS | FIX (security-audit.md),
                      with «коммит <sha>» — the code that was checked
                      (`остановлен …` — the user did not want to wait for it: it starts over after the fixes)
    Исправить: …      the user's choice, right under the verdict, by the rows' numbers: «TC-3, TC-7», «F2» — or «нет — <why>»;
                      none yet — not asked

A row counts as answered when a unit of plan.md cites it and is either not done or was committed after the report's commit, or
when a commit after it names the row (a hotfix). Code that differs from the report's commit makes the report old: what
changed is checked again. The files are compared, not the commits (changed): a change nobody marked with Plan-Unit counts, a
branch moved on top of a colleague's document does not. Documents are documentation/ without what the program is built from or
checked against (the API contract, the migrations), and the notes for people: *.md at the root, README.md. Any other *.md lies
among the code and may be part of it, a prompt for a model say. For the acceptance alone the test cases count too: a changed
case has not been run. Not code either is what the stages after the checks commit themselves, nor the licence, the change log and
the editors' files (OWN, bare).

stand    exit 0 — free: the acceptance has ended, was refused, or nobody runs one; 1 — busy: it runs or is about to; 2 — it
         should be running and is silent, or was stopped: look before waiting on. --wait asks every half a minute and ends on
         0 or 2 — run it in the background, its end wakes the session. With 0 a second line says whose the stand is: the
         addresses of this project's test stand by Docker, or that it is not up — whatever answers on its port is another's.
Both     exit 2 also when the repository holds several projects and none was named: project_scope.py asks which.

where_am_i.py, subsessions.py, leftovers.py and close_iteration.py read the checks from here. Standard library only.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import project_scope
import where_am_i as w

CHECKS = {"ui": ("test-run.md", "проверка приложения", "ui-test-cases run", 13),
          "audit": ("security-audit.md", "аудит безопасности", "security-audit", 14)}
CONTRACTS = ("documentation/api/", "documentation/db/migrations/")   # in documentation/, yet the code is built from them
CASES = re.compile(r"documentation/ui/(?:.+/)?test-cases(?:/(?!README)[^/]+)?\.md")
OPENAPI = "documentation/api/openapi.yaml"
# What the stages commit themselves, most of it after the checks: the browser suite, the kit's scripts, tests and variables file,
# the workflow, the stand's skill; and what no program is made of — the licence, the change log, the editors' and git's own files.
# Counted as code it would hold back every close. A version or a source of dependencies (.nvmrc, .npmrc) is code. The places are exact: src/deploy/ and src/e2e-encryption/ are code. So are a Dockerfile, nginx, the compose files, docker/db-init and the config
# schema, though the same stage writes them: the image, the rights in the database and the settings come from there.
OWN = re.compile(r"""
      (?:(?!(?:src|app|lib|internal|pkg)/)[^/]+/)*?e2e/.*          # the suite's folder; one inside the code is the code's
    | (?:.*/)?playwright[\w.-]*\.config\.\w+
    | (?:[^/]+/)?tests?/deploy/.*                                  # what holds the kit and the operations document to the facts
    | (?:[^/]+/)?(?:scripts/env[-_]doc\.\w+|cmd/envdoc/.*)         # renders the variables files, never runs in the image
    | scripts/(?:build-images|fill-kit-env|image-smoke|e2e-stands)\.sh
    | scripts/(?:trivy_images|scan_summary|image_source)\.py
    | (?:deploy/prod)?\.env\.example | (?:.*/)?[^/]*\.dockerignore | (?:.*/)?\.gitignore
    | Makefile | Taskfile\.ya?ml | justfile | VERSION              # VERSION: the service's number, no more
    | \.github/.* | \.gitlab-ci\.yml | \.circleci/.* | \.gitleaks(?:\.toml|ignore)
    | (?:[^/]+/)?\.claude/.* | \.context/.*                       # the stand's skill; the sessions' notes
    | (?:LICENSE|CHANGELOG)(?:-[A-Z\d.-]+)?(?:\.(?:md|txt|rst))? | (?:.*/)?\.(?:editorconfig|gitattributes)
    | (?:[^/]+/)?(?:\.(?:vscode|idea|husky)/.*|\.mcp\.json)""", re.X)
WRITTEN = re.compile(r"documentation/api/openapi\.yaml|(?:.*/)?(?:package(?:-lock)?\.json|pnpm-lock\.yaml|pyproject\.toml|uv\.lock)")   # see bare
COMMANDS = re.compile(r"(?:test|e2e|audit|build-images)\b")   # commands of package.json that run a check or the kit, never the program
BROWSERS = re.compile(r"(?:^|.*/)node_modules/(?:@playwright/|playwright|fsevents$)")   # fsevents: Playwright brings it on a Mac
PNPM = re.compile(r"'?(?:@playwright/[\w-]+|playwright(?:-core)?|fsevents)(?:@|'?:)")   # the same in pnpm-lock.yaml
NOTES = {"ui": "resume.md", "audit": "resume-audit.md"}
CODE = re.compile(r"U\d+|chat-\d+")
ROWS = re.compile(r"(?<![\w-])(?:TC-\d+|F-?\d+)\b")
QUIET = 60   # minutes a running acceptance may leave its report untouched: one long case, not a dead run
QUIET_AUDIT = 120   # the audit's: a live attack by Shannon goes on for up to an hour and a half
ROW = re.compile(r"^\|\s*\d+\s*\|(.*)\|(.*)\|(.*)\|(.*)\|(.*)\|(.*)\|\s*$", re.M)


def undone(root: Path, folder: Path) -> str:
    """Why the run cannot be called closed, from its plan and git: units not done yet, or nothing to count them by."""
    script = Path(__file__).resolve().parents[2] / "work" / "scripts" / "plan_state.py"
    try:
        out = subprocess.run([sys.executable, str(script), str(folder / "plan.md")], cwd=root, capture_output=True,
                             text=True, timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        out = ""
    m = re.search(r"^todo\s+(\d+) — (.*)$", out, re.M)
    return "задачи плана не прочитаны" if not m else "" if m.group(1) == "0" else f"не сделаны задачи {m.group(2)}"


def report(folder: Path, key: str) -> tuple[str, list, str]:
    """(state, the rows to fix, the commit checked) of one check."""
    text = w.read(folder / CHECKS[key][0])
    said = re.search(r"^Verdict:\s*(.+)$", text, re.M)
    if not said:
        return "нет", [], ""
    line = said.group(1).strip()
    sha = re.search(r"коммит\w*\s+`?([0-9a-f]{7,40})", line)
    sha = sha.group(1) if sha else ""
    if line.startswith("останов") or line.startswith("идёт") and parked(folder, key):
        return "остановлена", [], sha
    if line.startswith("идёт"):
        return "идёт", [], sha
    if line.startswith("PASS"):
        return "пройдена", [], sha
    choice = re.search(r"^Исправить:\s*(.+)$", text, re.M)
    if not choice:
        return "ждёт выбора", [], sha
    if choice.group(1).strip().lower().startswith("нет"):
        return "оставлена", [], sha
    rows = ROWS.findall(re.split(r" [—–] |\bкроме\b", choice.group(1))[0])
    return ("исправить" if rows else "не прочитано"), list(dict.fromkeys(rows)), sha


def is_code(path: str, key: str = "") -> bool:
    """Whether a changed file can change what the check looked at. The path is from the project's folder; the code shared by the
    projects of one repository (../../packages/ui) is judged by its place from the repository's top."""
    path = path.strip().strip('"').rpartition("../")[2]
    if path.startswith("documentation/"):
        return path.startswith(CONTRACTS) and not path.endswith(".md") or key == "ui" and bool(CASES.fullmatch(path))
    return bool(path) and not OWN.fullmatch(path) and not (path.endswith(".md") and ("/" not in path or path.endswith("/README.md")))


def raw(root: Path, *args: str) -> str | None:
    """git's answer as it is; None — it refused. Here «no difference» and «no such commit» must not look alike."""
    try:
        p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None


def bare_pnpm(text: str) -> str:
    """pnpm-lock.yaml without Playwright's own blocks. Whoever else needs it still names it with its exact version, and a program's
    own dependency on it stays, so nothing of the program is hidden. yarn.lock has neither the exact version there nor what is
    for development only: compared as it is."""
    kept, top, group, skip = [], "", "", None
    for line in filter(str.strip, text.split("\n")):
        key, deep = line.strip(), len(line) - len(line.lstrip())
        if skip is not None and deep > skip:
            continue
        skip = None
        top, group = key if deep == 0 else top, key if deep == 4 else group
        if PNPM.match(key) and (top in ("packages:", "snapshots:") and deep == 2 or (top, group, deep) == ("importers:", "devDependencies:", 6)):
            skip = deep
        else:
            kept.append(line)
    return re.sub(r"^    devDependencies:\n(?!      )", "", "\n".join(kept) + "\n", flags=re.M)   # Playwright was all there was


def bare(path: str, text: str) -> str:
    """A file that is code, without the lines the stages write into it after the checks: the stamp of the API contract, the
    service's number (a small iteration has no plan to raise it, the kit does), Playwright and the commands that run it."""
    def own(d: dict) -> dict:   # one package's own description
        keep = lambda name, drop: {k: v for k, v in (d.get(name) or {}).items() if not drop(k)}
        return {**d, "version": "", "devDependencies": keep("devDependencies", lambda k: "playwright" in k), "scripts": keep("scripts", COMMANDS.match)}
    name = path.rpartition("/")[2]
    if path == OPENAPI:
        return re.sub(r"^info:\n(?:[ \t]+.*\n?|\n)*", "", text, flags=re.M)
    if name == "pyproject.toml":
        return re.sub(r"^version\s*=.*$", "", text, count=1, flags=re.M)
    if name == "uv.lock":   # the project's own entry, not a dependency's
        return re.sub(r"^version = .*\n(?=source = \{ (?:virtual|editable) )", "", text, flags=re.M)
    if name == "pnpm-lock.yaml":
        return bare_pnpm(text)
    if name in ("package.json", "package-lock.json"):
        try:
            data = own(json.loads(text))
            if name == "package-lock.json":
                data["packages"] = {k: v if "node_modules/" in k else own(v) for k, v in data["packages"].items()
                                    if not (BROWSERS.match(k) and v.get("dev"))}
            return json.dumps(data, sort_keys=True)
        except (ValueError, KeyError, TypeError, AttributeError):   # not the shape npm writes: compared as it is
            return text
    return text


def changed(root: Path, sha: str, ref: str | None = "HEAD", key: str = "") -> list[str] | None:
    """The files of code that differ between two commits, from the project's folder: its own and the code the repository's projects
    share, never another project's (project_scope.seen_from); None — git does not know one of them (or no sha was given). The
    contents are compared, so it does not matter who committed what and how the branch was moved since.
    ref None — against the files as they lie here, new ones git does not know left out: they are as often notes as code.
    key "ui" — with the test cases, as the acceptance sees it."""
    # --no-renames: a file moved out of the code is named too; -z: a name with a space or in Russian comes as it is
    out = raw(root, "diff", "--no-relative", "--no-renames", "--ignore-submodules=dirty", "--name-only", "-z", sha, *([ref] if ref else []), "--") if sha else None
    if out is None:
        return None
    def same(path: str) -> bool:
        was = raw(root, "show", f"{sha}:./{path}")
        now = raw(root, "show", f"{ref}:./{path}") if ref else w.read(root / path)
        return was is not None and now is not None and bare(path, was) == bare(path, now) != ""
    return [f for f in map(project_scope.seen_from(root), filter(None, out.split("\0")))
            if f and is_code(f, key) and not (WRITTEN.fullmatch(f) and same(f))]


def compared(root: Path, version: str, key: str, sha: str, ref: str = "HEAD") -> str:
    """The commit a report is compared with: its own, or, when this copy has no such commit — sending the branch from another
    machine put it on top of others' work and made new commits of it (push_branch.py) — the first one that brought the number into the
    report. "" — neither is here."""
    if not sha or w.git_ok(root, "rev-parse", "-q", "--verify", f"{sha}^{{commit}}"):
        return sha
    said = w.git(root, "log", "--reverse", f"-S{sha}", "--format=%H", ref, "--", f"documentation/plans/{version}/{CHECKS[key][0]}")
    return said.partition("\n")[0]


def moved(root: Path, version: str, key: str, sha: str, ref: str = "HEAD") -> str:
    """What to say when a report is compared not with its own commit: the colleagues' code the branch was put on is not seen."""
    base = compared(root, version, key, sha, ref)
    return "" if base == sha else (f"коммита {sha} из строки Verdict здесь нет, поэтому сверено с коммитом отчёта {base[:8]}: код коллег, "
                                   "который попал в ветку до него, так не виден")


def unseen(sha: str) -> str:
    """Why nobody can say which code a report is about, and what to do."""
    return (f"не видно, какой код проверяли: коммита {sha} из строки Verdict здесь нет — выполните git fetch" if sha else
            "не видно, какой код проверяли: в строке Verdict нет коммита — допишите «· коммит <номер>», тот, на котором шла проверка")


def after(root: Path, base: str, ref: str, *args: str) -> list[str]:
    """The commits after base, oldest first; those a moved branch only repeats (the same change under a new number) left out."""
    return w.git(root, "-c", "core.quotepath=off", "log", "--reverse", "--right-only", "--cherry-pick", *args, f"{base}...{ref}").split("\x1e")


def since(root: Path, version: str, sha: str, documents: bool = False, key: str = "", ref: str = "HEAD") -> list[str] | None:
    """What came in after the report's commit, by names people know: the units and chat changes, and the files no such commit
    explains. [] — the code is what the check saw. documents: the units that changed only documents too. None — there is no
    commit to compare with."""
    base = compared(root, version, key, sha, ref) if key else sha
    files = changed(root, base, ref, key)
    if files is None or not files and not documents:
        return files
    units, named, loose = [], set(), set()   # the marks only name a change: whether there is one, the files have said
    see = project_scope.seen_from(root)
    for one in after(root, base, ref, "--no-relative", "--no-renames", "--name-only", "--format=%x1e%B%x1f"):
        said, _, touched = one.partition("\x1f")
        mine = {see(f) for f in touched.split("\n") if f} & set(files)
        ids = re.findall(rf"^Plan-Unit:\s*{re.escape(version)}/(\S+)\s*$", said, re.M)
        units += [u for u in ids if mine or documents and CODE.fullmatch(u)]
        (named if ids else loose).update(mine)
    return [*dict.fromkeys(units), *(f for f in files if f in loose or f not in named)]


def stale(root: Path, version: str, folder: Path, key: str, ref: str = "HEAD") -> list[str] | None:
    """What came in between the check and ref and has to be looked at again; None — the report names no commit to compare with.
    A check with rows chosen to fix looks again after any of its units, one that changed only a document too: its case or finding
    is still open in the report."""
    state, _, sha = report(folder, key)
    return since(root, version, sha, documents=state in ("исправить", "не прочитано"), key=key, ref=ref)


def unanswered(root: Path, folder: Path, version: str, key: str) -> list[str]:
    """The rows chosen to fix that neither a unit nor a commit has taken yet."""
    _, rows, sha = report(folder, key)
    name = CHECKS[key][0]
    fresh = set(since(root, version, sha, documents=True, key=key) or [])
    done = {u.removeprefix(f"{version}/") for u in w.plan_units(root, "HEAD")}
    blocks = re.split(r"^### (?=U\d+\.)", w.read(folder / "plan.md"), flags=re.M)[1:]
    taken = [b for b in blocks if (u := b.partition(".")[0]) in fresh or u not in done]
    base = compared(root, version, key, sha)
    said = "\n".join(after(root, base, "HEAD", "--format=%x1e%B")) if base else ""
    def has(text: str, row: str) -> bool:
        return bool(re.search(rf"(?<![\w-]){re.escape(row)}(?![\w-])", text))
    return [r for r in rows if not any(name in b and has(b, r) for b in taken) and not has(said, r)]


def parked(folder: Path, key: str) -> bool:
    """Stopped for the fixes («исправляй сейчас»): its session waits for them, whatever its report still says."""
    return any(r[1] == key and r[5] in ("ждёт", "не открыта") and r[3] == "после разработка" for r in table(folder))


def dead_notes(root: Path, folder: Path) -> list[str]:
    """Resume notes nobody goes on from: their check was refused, or stopped for good and starts over."""
    refused = w.declined(root / "documentation", folder.name)
    dead = [k for k in CHECKS if (folder / NOTES[k]).is_file() and (CHECKS[k][3] in refused or report(folder, k)[0] == "остановлена")]
    # resume.md may be another run's: the code's, for one
    return [NOTES[k] for k in dead if k == "audit"
            or re.match(r"#[^\n]*(UI|приёмк|проверк\w+ приложения|тест-кейс)", w.read(folder / NOTES[k]))]


def quiet(root: Path, folder: Path, key: str = "ui") -> float:
    """Minutes since the check last wrote into its report. The time is read from the report («обновлено …») or its commit, as
    the file's own time on another machine is when the branch arrived; that one counts only for changes made here."""
    path, rel = folder / CHECKS[key][0], f"documentation/plans/{folder.name}/{CHECKS[key][0]}"
    times = []
    for said, zone in re.findall(r"обновлено (\d{4}-\d\d-\d\d \d\d:\d\d)(?: ?([+-]\d\d:?\d\d))?", w.read(path)):
        try:   # with no offset (a report of an older plugin) — this machine's zone
            times.append(datetime.strptime(said + zone, "%Y-%m-%d %H:%M" + ("%z" if zone else "")).timestamp())
        except (ValueError, OverflowError):
            pass
    if w.git(root, "status", "--porcelain", "--ignored", "--", rel):
        times.append(path.stat().st_mtime)
    elif (stamp := w.git(root, "log", "-1", "--format=%ct", "--", rel)).strip().isdigit():
        times.append(int(stamp))
    return (time.time() - min(max(times), time.time())) / 60 if times else 0


def silent(root: Path, folder: Path) -> str:
    """The audit that runs by its report and has long written nothing there. While the acceptance runs it may be waiting for the
    stand, so it is not judged."""
    if report(folder, "audit")[0] != "идёт" or report(folder, "ui")[0] == "идёт" or (mins := quiet(root, folder, "audit")) <= QUIET_AUDIT:
        return ""
    return f"аудит безопасности числится идущим, а его отчёт не менялся {mins:.0f} мин — посмотреть, жив ли он"


def table(folder: Path) -> list[list[str]]:
    """The rows of this machine's list of sessions."""
    return [[c.strip() for c in m.groups()] for m in ROW.finditer(w.read(folder / "sessions.md"))]


def session(folder: Path, key: str) -> str:
    """The state of the check's nested session in this machine's list, "" when nobody opened one."""
    return next((r[5] for r in reversed(table(folder)) if r[1] == key and r[5] != "убран"), "")


def chosen(folder: Path) -> tuple[list, list, list]:
    """(names, report paths, rows) of the checks with rows to fix — the words of the message to the plan's session."""
    keys = [k for k in CHECKS if report(folder, k)[0] == "исправить"]
    return ([CHECKS[k][1] if k == "audit" else "UI-тесты" for k in keys],
            [f"documentation/plans/{folder.name}/{CHECKS[k][0]}" for k in keys],
            [", ".join(report(folder, k)[1]) for k in keys])


def applies(root: Path, folder: Path, version: str | None) -> bool:
    """Both checks open together only in an iteration of the new order that has a plan; a small one goes by its own rules."""
    return w.stands_first(root, version) and (folder / "plan.md").is_file()


def state(root: Path, folder: Path, version: str, screens: bool | None) -> tuple[list, list]:
    """(lines, open points) about the two checks."""
    doc = root / "documentation"
    refused = w.declined(doc, version)
    live = [k for k in CHECKS if CHECKS[k][3] not in refused and not (k == "ui" and screens is False)]
    at = {k: report(folder, k) for k in live}
    started = [k for k in live if at[k][0] != "нет"]
    over = [k for k in live if at[k][0] == "остановлена"]   # made way for the fixes: after them it starts over
    left = undone(root, folder)
    if left:
        return ([f"проверки после разработки: ждут её — {left}"],
                [f"{left} — исправления по отчётам проверок, work" if any(at[k][0] == "исправить" for k in live) else
                 f"{left} — work"] if started else [])
    running = [k for k in live if at[k][0] == "идёт" or at[k][0] == "нет" and session(folder, k) == "идёт"]
    dead = dead_notes(root, folder)
    if (folder / "resume.md").is_file() and "resume.md" not in dead and "ui" not in running:
        return ["проверки после разработки: сначала закончить прогон, чья записка resume.md"], []
    lines, opens = [], []
    lines += [f"{n} — записка проверки, от которой отказались или которую остановили (начнётся заново): удалить" for n in dead]
    words = lambda keys: ", ".join(CHECKS[k][1] for k in keys)
    todo = [k for k in live if at[k][0] == "нет" and k not in running]
    ask = [k for k in live if at[k][0] in ("ждёт выбора", "не прочитано") and not (at[k][0] == "не прочитано" and stale(root, version, folder, k))]
    fix = {k: rows for k in live if at[k][0] == "исправить" and (rows := unanswered(root, folder, version, k))}
    old = {k: new for k in live if at[k][0] not in ("идёт", "нет", "остановлена") and k not in ask and k not in fix
           and (new := stale(root, version, folder, k))}
    for k in started:
        if at[k][0] not in ("идёт", "остановлена"):
            if stale(root, version, folder, k) is None:
                opens.append(f"{CHECKS[k][1]}: {unseen(at[k][2])}; не нашёлся — перепроверить")
            elif note := moved(root, version, k, at[k][2]):
                lines.append(f"{CHECKS[k][1]}: {note}")
    if running:
        lines.append(f"идёт: {words(running)}")
    if at.get("ui", ("",))[0] == "идёт" and (mins := quiet(root, folder)) > QUIET:
        opens.append(f"проверка приложения числится идущей, а её отчёт не менялся {mins:.0f} мин — посмотреть, жив ли прогон")
    if silent(root, folder) and "audit" in live:
        opens.append(silent(root, folder))
    if todo:
        names = ", ".join(f"{CHECKS[k][1]} ({CHECKS[k][2]})"
                          + (" — только если есть экраны" if k == "ui" and screens is None else "")
                          + (" — тестового стенда нет, сначала вопрос о нём (pipeline → references/transition-texts.md → No stand)"
                             if k == "ui" and not w.stands_ready(root, folder) else "") for k in todo)
        opens.append(("можно начать сейчас, обе сразу: " if len(todo) == 2 else "можно начать сейчас"
                      + (", рядом с идущей: " if running else ": ")) + names + " (pipeline → references/two-checks.md)")
    alone = todo and not table(folder)   # one session: the user chooses once, knowing what both found
    for k in ask:
        opens.append(f"{CHECKS[k][1]}: в строке «Исправить» нет номеров строк — записать их: «Исправить: TC-3, TC-12» или «F2»"
                     if at[k][0] == "не прочитано" else
                     f"{CHECKS[k][1]}: есть что решить — спросить, что исправляем, " + (f"после второй проверки ({words(todo)}), "
                     if alone else "") + "и записать ответ в отчёт строкой «Исправить: …»")
    if fix:
        rows = "; ".join(f"{CHECKS[k][0]} — {', '.join(r)}" for k, r in fix.items())
        wait = running + todo + ask
        opens.append(f"план исправлений ждёт, пока не закончены: {words(wait)}; уже выбрано: {rows}" if wait else
                     f"один план исправлений: {rows} (plan, MODE fix)")
    elif old and not ask:
        news = list(dict.fromkeys(u for new in old.values() for u in new))
        opens.append(f"после отчёта код менялся ({', '.join(news[:6])}{' …' if len(news) > 6 else ''}) — перепроверить затронутое: "
                     f"{words(old)} (pipeline → references/two-checks.md)")
    if over:
        (lines if fix else opens).append(f"остановлена, начать заново{' после исправлений' if fix else ''}: {words(over)}")
    if not (opens or running):
        lines.append("проверки после разработки закончены" + ("" if live else ": обеих нет") + " — дальше комплект поставки")
    return lines, opens


def stand(root: Path, waited: float = 0) -> tuple[int, str]:
    """Whether the acceptance leaves the test stand to others now: (0 free | 1 busy | 2 look, the line)."""
    open_, _ = w.iterations(root / "documentation/plans")
    branch = w.git(root, "symbolic-ref", "-q", "--short", "HEAD").removeprefix("iteration/")
    version = branch if branch in open_ else open_[-1] if open_ else None
    if not version:
        return 0, "свободен: открытой итерации нет"
    folder = root / "documentation/plans" / version
    if 13 in w.declined(root / "documentation", version):
        return 0, "свободен: от проверки приложения отказались"
    (said, _, sha), row = report(folder, "ui"), session(folder, "ui")
    if row == "остановлена" and said in ("идёт", "нет"):   # «остановлен» in the report: the user said not to wait
        return 2, "проверка приложения остановлена — спросить, ждать ли её"
    if said == "идёт":
        mins = quiet(root, folder)
        return (2, f"проверка приложения числится идущей, а её отчёт не менялся {mins:.0f} мин — посмотреть, жив ли прогон") \
            if mins > QUIET else (1, "занят: идёт проверка приложения")
    if row in ("идёт", "ждёт") and (said in ("нет", "остановлена") or stale(root, version, folder, "ui")):
        return (2, f"проверка приложения не началась за {waited:.0f} мин — посмотреть, что с её сессией") if waited > QUIET \
            else (1, "занят: проверка приложения вот-вот начнётся")
    return 0, "свободен: проверка приложения закончена" if said not in ("нет", "остановлена") else \
        "свободен: проверку приложения никто не ведёт"


def whose(root: Path) -> str:
    """Where this project's own test stand answers. An open port proves nothing: another project's stand may hold it."""
    import leftovers   # it reads this file too: imported here, not at the top
    label = leftovers.LABEL
    code, out = leftovers.run(["docker", "ps", "--format", "\t".join(["{{.Names}}", label % "com.docker.compose.project",
                               label % "com.docker.compose.project.working_dir", "{{.Ports}}"])])
    if code:
        return "чей стенд, не проверено: docker не отвечает — запросы не отправлять"
    tests = {name for name, test in leftovers.stands(root).items() if test}
    shared = lambda d: w.git(Path(d), "rev-parse", "--path-format=absolute", "--git-common-dir")   # the same in every worktree
    found = []
    for name, proj, folder, ports in ((row.split("\t") + [""] * 3)[:4] for row in out.splitlines() if row):
        if proj in tests and (not Path(folder).is_dir() or Path(folder) == root or shared(folder) == shared(root) != ""):
            found += [f"{name} — {at}" for at in re.findall(r"([\d.]+:\d+)->", ports)]
    return "стенд этого проекта: " + "; ".join(sorted(set(found))) + " — запросы только сюда" if found else \
        "стенд этого проекта не поднят — запросы не отправлять: на его порту может отвечать чужое приложение"


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = project_scope.resolve(args[0] if args and args[0] != "stand" else ".", "--new" in sys.argv[1:])
    if "stand" in args:
        begun = time.time()
        code, line = stand(root)
        while code == 1 and "--wait" in sys.argv[1:]:
            time.sleep(30)
            code, line = stand(root, (time.time() - begun) / 60)
        print(f"стенд: {line}")
        if not code:
            print(whose(root))
        sys.exit(code)
    for version in w.iterations(root / "documentation/plans")[0]:
        folder = root / "documentation/plans" / version
        if not applies(root, folder, version):
            print(f"{version}: проверки идут по одной — итерация прежнего порядка или без плана")
            continue
        lines, opens = state(root, folder, version, w.product_screens(root, folder, version))
        print("\n".join([f"{version}:"] + [f"  {x}" for x in lines] + [f"  - {x}" for x in opens]))


if __name__ == "__main__":
    main()
