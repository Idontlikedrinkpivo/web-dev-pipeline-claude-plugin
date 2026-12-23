#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The iteration's nested sessions — each named for its job before it opens — in documentation/plans/<version>/sessions.md.

    python3 subsessions.py <project dir> <version> plan <stage>...
    python3 subsessions.py <project dir> <version> set <row> <session id> [--replace | --swap]
    python3 subsessions.py <project dir> <version> mark <row | session id> <state> ["<причина>"] [--anyway="<слова пользователя>"]
    python3 subsessions.py <project dir> <version> after <row | session id> <stage key>
    python3 subsessions.py <project dir> <version> parent <session id>
    python3 subsessions.py <project dir> <version> add <stage key>
    python3 subsessions.py <project dir> <version> fix <who sends back: ui | audit | check | work> [--now]
    python3 subsessions.py <project dir> <version> decision <owner stage key> "<было> → <стало>" --by="<кто>" --from=<stage key> [--hotfix=chat-<n>]
    python3 subsessions.py <project dir> <version> technical <self "<слова пользователя>" | ask>
    python3 subsessions.py <project dir> <version> transitions [each | forks]
    python3 subsessions.py <project dir> <version> show
    python3 subsessions.py <project dir> <version> whoami <session id>
    python3 subsessions.py <project dir> <version> closing <stage key> <дальше…> [--nothing-asked | --no-transcript] [--keep=<why>]

A folder that is not a project's, in a repository that holds some, is a question — exit 2; `--new` — this very folder (project_scope.py).

plan    the stages kept for this iteration (keys below, any order) become rows in chain order, each with its title —
        «<version> · <its place in the chain, two digits> <word>», «1.0.0 · 02 SRS», so a sidebar sorted by name or
        by creation reads as the chain:
        one row per stage, and no parts: a stage over the context limit goes on in its own session, compacted by the
        host. A stage already in the list under an older title («прогон») is not added again.
        The fixes a check sends back (UI tests, the audit) go to the rows «план» and «разработка» (fix). Rows already in
        the file keep their ids and states, so a later plan — a continued iteration, a stage added — only adds rows.
        A document stage whose documents all carry this version's stamp is closed and not opened, with a note.
        sessions.md is out of git (its ids are this machine's), so on a fresh clone the first `plan` or `add` restores
        what git knows: each stage closed in this version — by its stamp, or by a passed verdict in the version's folder; the
        run only when every unit of the plan is committed too — becomes a row «закрыт» with no session. Nothing is opened for it; a change of its document takes `add`.
        Prints the rows still to open, in order: the parent opens them in this user turn with these titles. The
        screen specs get «после API» in their «Когда» column when the API stage is in the list and not closed: the
        row is opened with the rest, but «начинай» waits for «ЭТАП API ЗАКРЫТ» (pipeline → What to offer at a close).
set     a row's session id, once opened (state → ждёт). One session holds one row: an id that stands in another row, or is the
        parent's, refuses, and so does a row another session holds. --replace — that session is gone (deleted): the new one takes its row.
        --swap — the ids of two rows were mixed up: the rows exchange them.
mark    a row's state: ждёт · идёт · закрыт · передан (a plugin before 1.2.293) · остановлена · убран.
        «идёт» for a stage starting for the first time asks where_am_i.py what it waits for (lacking) and refuses while an input is not
        committed or its stage not closed; an input that is nowhere, in the list neither, is only named. A row for corrections, one
        that was stopped or closed, and a stage the product does without are not asked. --anyway="<words>" — the user wants it now:
        their words are kept in the list.
        «остановлена» takes the reason as one more word, kept until the row's state changes and printed by show: «по просьбе
        пользователя» → «остановлена: по просьбе пользователя»; one that begins with «ждёт ответа: » is a stage standing on a
        question → «ждёт ответа: <о чём>». With none, show says «причина не названа». A stop, not a question, reminds the
        plugin's author of reflect. «закрыт» also prints the rows that waited for this stage («после <этап>»): send them «начинай» now.
after   a row waits for a stage: its «Когда» becomes «после <этап>» — the parent sets it when a stage's report says
        «ждёт: <stage> после <stage>»; «after <row> none» puts it back in the queue («по очереди»).
parent  the parent's own session id, so a parent after a compaction or a new one on «продолжим» finds the list.
add     a row «<version> · NN <word>: правки» for a stage whose document a changed decision touches when that stage
        has no live session (closed and archived, a fresh clone, never in the list): «Когда» is «по решению», the
        stage's own row keeps its state. The parent opens it in a user turn and sends it «РЕШЕНИЕ ИЗМЕНЕНО» —
        never runs that document's writer itself (pipeline → references/decision-changes.md → Under a parent
        session). A «правки» row of the stage not yet closed is reused, not added twice.
        The two checks after the code — «UI-тесты» and the audit — open together in an iteration of the new order (pipeline →
        references/two-checks.md): `mark` of the run's close names both, `show` the one that may start beside the other.
fix     a check found what to fix («ИСПРАВИТЬ · …»): the plan's row goes back to «идёт», the run's waits «после план», the
        check's «после разработка» — so `mark … закрыт` of each prints the next one. The sessions are the ones already
        open; a stage with no id in the list gets a «правки» row to open in a user turn (pipeline →
        references/parent-session.md → Checks, the close, the state). «fix work»: a decision, or small requests from the chat, need units the plan does not
        have (work → references/fixes-and-decisions.md) — the plan goes to «идёт», the run itself waits for it.
        Of the two checks after the code the first to call it only waits («исправления — вместе со второй проверкой»): there is
        one plan for both, and `mark` says when to call it again. --now — the user's word not to wait: the other check, stopped, starts over on the fixed code. Then both checks run over the fixes, the passed one too.
decision  the message «РЕШЕНИЕ ИЗМЕНЕНО · …» and the session it goes to: the owner stage's own, or how to open one. <кто> is
        a source — «пользователь: «<слова>»», «документ <путь>», «макет <nodeId>», «по поручению: «<слова>»» (only under
        «technical self»); anything else refuses: a decision nobody made must not reach a document as the user's.
        --hotfix adds the line each document's commit must carry, so where_am_i.py knows it for a hotfix's edit.
technical  who settles a technical detail no document holds: «ask» — the user, the default; «self» — the session, with the
        user's words that said so. Kept in the file, printed by show and whoami.
transitions  how the user wants the transitions between the stages asked in this iteration: «each» — at every stage,
        «forks» — only where there is something to choose (pipeline → SKILL.md → Asking before a transition). Kept with the
        branches' order in documentation/.dev-pipeline.json, so every session and another machine read it; works with no
        list of sessions too. Committed here by its own path when the iteration's branch is checked out; before the branch
        exists open_iteration.py commits it. With no word — prints what is recorded. show and whoami print it too.
show    the table, then: the stage in work, the next one to start, the rows not opened yet — the input of «продолжим».
        A row in work also gets the age of its last write — its progress file, else the newest of the version's folder,
        the run's files and the last commit — counted from its start at the earliest; over 30 minutes — «⚠»: look before
        saying it goes on. A row in work whose stage has closed since the row started (its close commit, a check's passed
        verdict) says so instead: its report is on the way, and after 30 minutes lost — «⚠ … прочитайте сессию».
whoami  the row of a nested session by its own id: its stage and its skill — for a session after a compaction or a clear.
closing the message «ЭТАП <stage> ЗАКРЫТ · дальше: …» a nested session sends its parent — printed only when the
        handover check of this very chat ran: its digest `<git dir>/pipeline-work/<version>/handover/<key>.md`, not empty, and
        beside it `<key>-report.md`, the checker's report, not older than the digest and with nothing left in it: STATUS ALL
        ON DISK, MISSING and DIFFERENT both none. A finding is not closed by a commit, only by the report of a second look.
        `--nothing-asked` when the digest holds no word of the user's (a line «USER:» refuses), `--no-transcript` when sessions.py
        found no transcript — each said in the message. Closed, the files get the name `<key>-closed-<time>…`: a stage closed
        again needs a digest of its own, and the refusal gives its --since; those of `close` go for good. <дальше…> is the stages, or «ждёт: …», «остановиться». Then runs
        leftovers.py: anything left refuses, unless `--keep=<why>` names why it stays. A screen-spec stage closed
        with no check at all is what this refuses (pipeline → references/handover-check.md). The line ends with the
        diagrams the stage drew or redrew, «· схемы: <file> — <caption>; …» (diagrams/scripts/stage_diagrams.py): the
        parent shows them in its chat. None drawn — no such part.

Stage keys, in chain order (pipeline → SKILL.md, the chain table): brd srs db api arch scaffold stands ci design specs
cases check plan work ui audit deploy ops close. An iteration opened before the stands had a stage of their own keeps its
order and its numbers — no `stands`, and `ci` after `ops` (pipeline → references/old-order.md); which of the two an
iteration goes by is written in it: `plan` records it for an iteration that has not started, open_iteration.py for the rest.
Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import project_scope  # noqa: E402
try:
    import where_am_i as w  # the document registry and its stamps
except Exception:  # a broken neighbour must not break the list
    w = None
try:
    import after_work as checks  # the two checks after the code, from their reports
except Exception:
    checks = None

# key -> (title word, skill to run, a long stage)
STAGES = {
    "brd": ("бизнес-требования", "brainstorm", False),
    "srs": ("SRS", "srs-writer", False),
    "db": ("схема БД", "db-schema-design", False),
    "api": ("API", "openapi-spec-generator", False),
    "arch": ("архитектура", "clean-architecture-design", False),
    "scaffold": ("каркас", "repo-scaffold", False),
    "stands": ("стенды", "deploy-topology MODE stands", False),
    "ci": ("CI", "ci-pipeline", False),
    "design": ("макеты", "ui-design", True),
    "specs": ("ТЗ на экраны", "screen-spec", True),
    "cases": ("тест-кейсы", "ui-test-cases write", False),
    "check": ("сверка документов", "docs-consistency", False),
    "plan": ("план", "plan", False),
    "work": ("разработка", "work", True),   # «прогон» read as a test run; the user named it so
    "ui": ("UI-тесты", "ui-test-cases run", True),
    "audit": ("аудит безопасности", "security-audit", False),
    "deploy": ("релиз", "deploy-topology", False),
    "ops": ("эксплуатация", "operations-doc", False),
    "close": ("закрытие", "pipeline — End of the pipeline", False),
}
NEW_CHAIN = list(STAGES)
OLD_CHAIN = [k for k in STAGES if k not in ("stands", "ci", "close")] + ["ci", "close"]
CHAIN = NEW_CHAIN   # main() takes the order this iteration goes by
FIX = "по решению"   # «Когда» of a «правки» row: opened for a changed decision, not by the chain
CHECKS = ("check", "ui", "audit")   # the stages that send work back
AFTER_RUN = f"после {STAGES['work'][0]}"
PAIR = ("ui", "audit")   # opened together after the run, and what both find goes into one fix plan (two-checks.md)
BOTH = "исправления — вместе со второй проверкой"   # its rows are chosen, the plan waits for the other check
NEW_UNITS = f"после {STAGES['plan'][0]} — новые задачи"   # the run waits for units a decision added to its plan
AGAIN = "НАЧНИ ЗАНОВО · код: <коммит>"   # to a check stopped before its end: a whole run, not a look at what the fixes touched
ADDS = "сейчас — новые задачи"   # the plan's «правки» row opened to add them: its first message is ADD_UNITS
ADD_UNITS = ("«ИСПРАВЛЕНИЯ · разработка · решение: <было> → <стало> · документы: <коммит> · просьбы: «<слова>» · начинай: "
             "/dev-pipeline:plan MODE increment — в открытый план» (чего нет, того не писать)")
FIXES = "ИСПРАВЛЕНИЯ · задачи: <номера> · hotfix: <строки> · начинай"   # a part that has nothing is left out
STATES = ("не открыта", "ждёт", "идёт", "закрыт", "передан", "остановлена", "убран")
PROGRESS = {"scaffold": ["progress-scaffold.md"], "design": ["progress-design.md"], "specs": ["progress-screen-specs.md"],
            "cases": ["progress-test-cases.md"], "work": ["progress.md", "progress-mutation.md"], "ui": ["test-run.md"],
            "audit": ["security-audit.md"], "stands": ["progress-stands.md"], "ci": ["progress-ci.md"], "deploy": ["progress-deploy.md", "progress-stands.md"]}
QUIET = 30   # minutes without a write after which «идёт» has to be checked
TECHNICAL = "Технические решения: "
STOPPED = "- Остановка: "   # why a row stands, in the words the parent passed
EARLY = "- Начат раньше входов: "   # a stage the user wanted before its inputs were ready, with their words
SOURCE = re.compile(r"(пользователь|по поручению)\s*:\s*[«\"].*\w.*[»\"]|(документ|макет)\s+\S.*", re.S)
HEAD = "| # | Подсессия | Этап | Навык | Когда | Id | Состояние |"
ROW = re.compile(r"^\|\s*(\d+)\s*\|(.*)\|(.*)\|(.*)\|(.*)\|(.*)\|(.*)\|\s*$")


def rows_for(version: str, key: str) -> list[dict]:
    word, skill, _ = STAGES[key]
    # the stage's place in the chain, two digits: a sidebar sorted by name keeps the chain order too («API» sorted
    # before «SRS», «архитектура» before «схема БД» — the user, 2026-11-04)
    n = CHAIN.index(key) + 1
    return [dict(title=f"{version} · {n:02d} {word}", stage=key, skill=skill, when="по очереди")]


def read(path: Path) -> tuple[str, list[dict]]:
    parent, rows = "", []
    if not path.exists():
        return parent, rows
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^Родительская сессия:\s*(\S+)", line)
        if m:
            parent = m.group(1)
        m = ROW.match(line)
        if m:
            _, title, stage, skill, when, sid, state = (c.strip() for c in m.groups())
            rows.append(dict(title=title, stage=stage, skill=skill, when=when, id=sid.strip("`"), state=state))
        m = re.match(r"^<!-- начато (\d+): (.+) -->$", line)
        for r in rows if m else []:
            if r["title"] == m.group(2):
                r["since"] = int(m.group(1))
        m = re.match(rf"^{EARLY}«(.+?)» — (.+)$", line)
        for r in rows if m else []:
            if r["title"] == m.group(1):
                r["early"] = m.group(2)
        m = re.match(rf"^{STOPPED}«(.+?)» — (.+)$", line)
        for r in rows if m else []:
            if r["title"] == m.group(1):
                r["why"] = m.group(2)
    return parent, rows


def asks(r: dict) -> bool:
    """A row that stands on a question to the user, not on a stop."""
    return r.get("state") == "остановлена" and r.get("why", "").startswith("ждёт ответа")


def label(r: dict) -> str:
    """The row's state as the user reads it: a stop by its reason."""
    if r.get("state") != "остановлена":
        return r.get("state") or "не открыта"
    return r["why"] if asks(r) else f"остановлена: {r.get('why') or 'причина не названа'}"


def technical(path: Path) -> str:
    """The user's words that gave technical details to the session, or "" — then they are asked."""
    text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    m = re.search(rf"^{TECHNICAL}решает сессия — (.+)$", text, re.M)
    return m.group(1) if m else ""


def technical_line(words: str) -> str:
    return TECHNICAL + (f"решает сессия — {words}" if words else "спрашивать пользователя")


def git_out(root: Path, *args: str) -> tuple[int, str]:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


MARK = "documentation/.dev-pipeline.json"


def commit_answers(root: Path, version: str) -> str:
    """Commit what was recorded for this iteration beside the project's other answers — how the transitions are asked, the
    order of the stages — by the file's own path, on the iteration's branch; the line to say, or "" when there is nothing
    to do. open_iteration.py calls it too: the parent records both before the branch exists."""
    doc = root / "documentation"
    way = w.answer(doc, "transitions", version) if w else ""
    if not way and not (w and (w.answer(doc, "chain", version) or w.refusals(doc, version)[0])):
        return ""
    if git_out(root, "symbolic-ref", "-q", "--short", "HEAD")[1] != f"iteration/{version}":
        return f"в git ещё не записано: ветки iteration/{version} нет, запись закоммитит open_iteration.py, когда откроет её"
    if not git_out(root, "status", "--porcelain", "--", MARK)[1]:
        return ""
    git_out(root, "add", "--", MARK)
    subject = f"chore: переходы между этапами — спрашивать {way}" if way else f"chore: порядок этапов итерации {version}"
    code, out = git_out(root, "commit", "-q", "-m", subject, "--", MARK)
    return (f"закоммичено: {MARK}" if not code else
            f"НЕ закоммичено ({out.splitlines()[-1] if out else 'ошибка git'}) — закоммитьте {MARK} по его пути")


def record(root: Path, key: str, value: str) -> bool:
    """Write one answer beside the others, their keys kept; False when the file is broken — it is not overwritten."""
    path = root / MARK
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        data[key] = value
        if key == "chain":   # an iteration starts: the stamp gets the project's number
            project_scope.mark_id(data, root)
    except (ValueError, TypeError):
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def set_transitions(root: Path, version: str, way: str) -> str:
    """Write the way of asking beside the project's other answers, their keys kept."""
    branch = f"iteration/{version}"
    if git_out(root, "symbolic-ref", "-q", "--short", "HEAD")[1] != branch and any(
            git_out(root, "rev-parse", "-q", "--verify", f"refs/{where}/{branch}")[0] == 0 for where in ("heads", "remotes/origin")):
        # the branch carries its own copy of the file: an edit made outside it would block the switch
        sys.exit(f"sessions: не записано — ветка {branch} есть, а открыта другая: сначала open_iteration.py {version}")
    if not record(root, "transitions", beside_open(root, "transitions", version, f"{version} · {w.WAYS[way]}")):
        sys.exit(f"sessions: не записано — {MARK} испорчен, поправьте его")
    return commit_answers(root, version)


def beside_open(root: Path, key: str, version: str, line: str) -> str | list[str]:
    """The value to record under a key: this iteration's line beside those of the other iterations still open (a folder with
    files and no summary.md); with none of them the line alone, a plain string."""
    said = (w.answers(root) or {}).get(key, "")
    other = [x for x in (said if isinstance(said, list) else [said]) if isinstance(x, str)
             and (head := x.partition("·")[0].strip()) != version and re.fullmatch(r"\d+\.\d+\.\d+", head)
             and (f := root / "documentation/plans" / head).is_dir() and any(f.iterdir()) and not (f / "summary.md").exists()]
    return [*other, line] if other else line


def renumber(root: Path, version: str) -> None:
    """Finish a rename that left the answers under the iteration's former number (service-version.md → The level, re-checked)."""
    data = w.answers(root) or {}
    was = w.former_names(root, version, data)
    if not was:
        return
    def new(x):
        head, dot, tail = x.partition("·") if isinstance(x, str) else ("", "", "")
        return f"{version} ·{tail}" if dot and head.strip() in was else x
    data = {k: [new(x) for x in v] if isinstance(v, list) else new(v) for k, v in data.items()}
    if isinstance(data.get("planned"), dict):   # {change: version}: under the old number it would wait for a version that never comes
        data["planned"] = {k: version if v in was else v for k, v in data["planned"].items()}
    (root / MARK).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def repair(root: Path, commit: str) -> bool:
    """A commit that only made an unreadable answers file readable: what a stopped start asks for, not the iteration's work."""
    if git_out(root, "diff-tree", "-r", "--no-commit-id", "--name-only", "--relative", commit)[1] != MARK:
        return False
    code, before = git_out(root, "show", f"{commit}^:./{MARK}")
    try:
        return not code and not isinstance(json.loads(before or "{}"), dict)
    except ValueError:
        return True


def start_chain(root: Path, version: str, created: bool = False) -> str:
    """Record that an iteration just starting goes by the order with the stands after the skeleton. One that is under way —
    its folder holds a file, or its branch a commit of its own other than the file's repair — keeps the order it was opened with, so nothing is written
    for it. A start cut off before this line is still a start: no files, no commits. The problem to say, or ""."""
    if w is None:
        return ""
    renumber(root, version)
    if w.stands_first(root, version):
        return ""
    folder = root / "documentation" / "plans" / version
    if folder.is_dir() and any(folder.iterdir()):
        return ""
    name = f"iteration/{version}"
    for ref in (() if created else (f"refs/heads/{name}", f"refs/remotes/origin/{name}")):
        if git_out(root, "rev-parse", "-q", "--verify", ref)[0] == 0 and not all(repair(root, c) for c in git_out(
                root, "rev-list", ref, "--not", f"--exclude={name}", "--branches", f"--exclude=origin/{name}",
                "--remotes")[1].split()):
            return ""
    # another iteration still open keeps its line: the next one's list can be made while this one runs
    line = beside_open(root, "chain", version, f"{version} · стенды и CI сразу после каркаса")
    # when it was opened, for reflect and the price in the summary: a commit's date moves with a rebase, the folder's with a clone
    at = beside_open(root, "opened", version, f"{version} · {time.strftime('%Y-%m-%d %H:%M', time.gmtime())}")
    return "" if record(root, "chain", line) and record(root, "opened", at) else (
        f"порядок этапов не записан — {MARK} испорчен: поправьте его (коммит — только с этим файлом) и запустите снова")


def rest_not_asked(rows: list[dict]) -> str:
    """An increment opens with its requirements sessions alone; once the SRS closes, the rest of the list is asked."""
    chain = [r for r in rows if r["when"] != FIX and r.get("state") != "убран"]
    if not chain or any(r["stage"] not in ("brd", "srs") for r in chain) or not any(
            r["stage"] == "srs" and r.get("state") == "закрыт" for r in chain):
        return ""
    return ("SRS закрыт, а в списке только требования: если об остальных этапах ещё не спрашивали — спросить сейчас, по тому, "
            "что назвал SRS (pipeline → references/parent-session.md → An increment)")


def age(path: Path) -> float:
    return max(0.0, (time.time() - path.stat().st_mtime) / 60)


def last_write(root: Path, folder: Path, stage: str) -> tuple[float, str] | None:
    """(minutes ago, what) of the stage's last write: its own progress file; without one, the newest trace of any work."""
    own = [folder / n for n in PROGRESS.get(stage, []) if (folder / n).is_file()]
    if own:
        return min((age(p), p.name) for p in own)
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True).stdout.strip()
    common = git("rev-parse", "--path-format=absolute", "--git-common-dir")
    runs = Path(common) / "pipeline-work" / folder.name if common else None
    found = [(age(p), p.name) for d in (folder, runs) if d and d.is_dir() for p in d.iterdir()
             if p.is_file() and p.name != "sessions.md"]
    commit = git("log", "-1", "--format=%ct")
    if commit:
        found.append(((time.time() - int(commit)) / 60, "последний коммит"))
    return min(found) if found else None


def write(path: Path, version: str, parent: str, rows: list[dict], words: str | None = None) -> None:
    words = technical(path) if words is None else words
    lines = [f"# Подсессии итерации {version}", "",
             "Ведёт родительская сессия; правит только `pipeline/scripts/subsessions.py` "
             "(pipeline → references/parent-session.md). В git не хранится.", "",
             f"Родительская сессия: {parent or '—'}", "", technical_line(words), "", HEAD, "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        sid = f"`{r['id']}`" if r.get("id") else ""
        lines.append(f"| {i} | {r['title']} | {r['stage']} | {r['skill']} | {r['when']} | {sid} | "
                     f"{r.get('state') or 'не открыта'} |")
    # when a row went to work: a stage just started or reopened has old files, and that is not silence
    lines += [""] + [f"<!-- начато {r.setdefault('since', int(time.time()))}: {r['title']} -->" for r in rows
                     if r.get("state") == "идёт"]
    lines += [f"{EARLY}«{r['title']}» — {r['early']}" for r in rows if r.get("early")]
    lines += [f"{STOPPED}«{r['title']}» — {r['why']}" for r in rows if r.get("why") and r.get("state") == "остановлена"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def stamped(root: Path, version: str) -> set[str]:
    """Document stages closed in this iteration: every document of the stage carries the version's stamp."""
    if w is None:
        return set()
    by_stage: dict[int, list] = {}
    for d in w.registry(root):
        if d.path.is_file():
            # a first release is written at its version already: open until its stage's close commit
            by_stage.setdefault(d.stage, []).append(
                d.meta.get("version") == version and not (d.gate in ("review", "srs") and w.unstamped(root, d, version)))
    number = {1: "brd", 2: "srs", 3: "db", 4: "api", 5: "arch", 8: "specs"}
    return {number[n] for n, marks in by_stage.items() if n in number and marks and all(marks)}


def closed_ago(root: Path, folder: Path, r: dict) -> float | None:
    """Minutes since the stage of a row «идёт» closed, by its commit or its check's verdict; None — it did not, or did before the
    row started (a stage reopened, a check looking again over the fixes). By the stage's close commit, not by the version in
    every document: an increment leaves the documents it did not change at their old one."""
    stage, times = r["stage"], []
    if w is None or r["title"].endswith(": правки") or r["when"] in (FIX, ADDS, AFTER_RUN):
        return None
    git = lambda *a: w.git(root, "log", "-1", "--format=%ct", *a).strip()
    docs, report = [], folder / "docs-consistency.md"
    if stage in PAIR and checks:
        if checks.report(folder, stage)[0] in ("пройдена", "оставлена"):
            times.append(time.time() - checks.quiet(root, folder, stage) * 60)
    elif stage == "check":
        if report.is_file() and w.consistency(root, folder)[1] is None:
            times.append(git("--", report.relative_to(root).as_posix()) or report.stat().st_mtime)
    elif stage == "brd":
        times.append(git("--grep=^docs: бизнес-требования · допрос:", w.branch_span(root)))
    elif stage in ("srs", "db", "api", "arch", "specs"):
        docs = [d for d in w.registry(root) if d.stage == w.SESSION_STAGE[stage] and d.path.is_file()]
        shas = {w.close_commit(root, d, w.branch_span(root))[0] for d in docs} - {""}
        times += [git(sha) for sha in shas]
    last = max((float(x) for x in times if x), default=0)
    if not last or last < r.get("since", 0) or any(w.unstamped(root, d, folder.name) for d in docs):
        return None
    return max(0.0, (time.time() - last) / 60)


def restore(root: Path, version: str, rows: list[dict]) -> None:
    """No list on this machine (a fresh clone, another computer): rows «закрыт» without a session for what git says is
    closed in this version. A closed row too many hides work not done, a missing one only costs a command: what is not
    certain gets no row and a line saying so. The same rows whichever command came first; `plan` reopens what it names."""
    if rows:
        return
    folder = root / "documentation" / "plans" / version
    passed = {k for k, name in (("ui", "test-run.md"), ("audit", "security-audit.md"))
              if re.search(r"^Verdict:\s*PASS\b", w.read(folder / name) if w else "", re.M)}
    left = ("" if not (folder / "plan.md").is_file() else checks.undone(root, folder) if checks else "задачи плана не прочитаны")
    if checks and checks.applies(root, folder, version):   # a check passed before the fixes of the other is not over
        passed = {k for k in passed if not checks.since(root, version, checks.report(folder, k)[2], key=k)}
    if left:
        passed = set()   # units came after these checks (fixes, a new decision): neither the run nor they are over
    elif passed and (folder / "plan.md").is_file():
        passed.add("work")   # every unit is committed, and a check of the finished code passed
    if w and (folder / "plan.md").is_file() and not w.plan_state(folder)[1]:
        passed.add("plan")
    if w and (folder / "docs-consistency.md").is_file() and w.consistency(root, folder)[1] is None:
        passed.add("check")
    for key in sorted(stamped(root, version) | passed, key=CHAIN.index):
        rows.extend(dict(r, id="", state="закрыт") for r in rows_for(version, key))
    if rows:
        print("sessions: списка на этом компьютере не было; закрыты по git, подсессий для них нет: "
              + ", ".join(STAGES[r["stage"]][0] for r in rows))
    if (folder / "plan.md").is_file() and "work" not in passed:
        print(f"sessions: разработка закрытой не отмечена — {left or 'проверки после неё не пройдены'}; строки для неё и для проверок "
              "после неё нет, добавить: subsessions.py … plan work <проверки>")


def order_key(stage: str) -> int:
    key = stage.removesuffix("-fix")
    return CHAIN.index(key) if key in CHAIN else len(CHAIN)


def refused(root: Path, version: str) -> set[str]:
    """Which of the two checks the user refused (`"declined"`): its session stays in the list, but nothing starts or waits for it."""
    said = w.declined(root / "documentation", version) if w else {}
    return {key for key in PAIR if checks and checks.CHECKS[key][3] in said}


def stopped(folder: Path, stage: str) -> bool:
    """A check stopped before its end, by its report: nothing waits for it, and it starts over."""
    return bool(checks) and stage in PAIR and checks.report(folder, stage)[0] == "остановлена"


def unfinished(rows: list[dict], stage: str, no: set[str], folder: Path) -> dict | None:
    """The other check of the pair while it is still to end: opened or to be opened, and its findings not handed over."""
    r = next((r for r in reversed(rows) if r["stage"] in PAIR and r["stage"] != stage and r["stage"] not in no
              and r.get("state") != "убран"), None)
    return r if r and r.get("state") != "закрыт" and r["when"] != BOTH and not stopped(folder, r["stage"]) else None


def show(rows: list[dict], root: Path, folder: Path) -> None:
    for i, r in enumerate(rows, 1):
        print(f"{i:>2}. {r['title']} — {label(r)}" + (f" · {r['id']}" if r.get("id") else "")
              + ("" if r["when"] == "по очереди" else f" ({r['when']})"))
    busy = [r for r in rows if r.get("state") == "идёт"]
    live = busy + [r for r in rows if asks(r)]   # a stage on a question is not over: what follows waits for it
    planning = next((r.get("state") != "закрыт" for r in reversed(rows) if r["stage"] == "plan"), False)
    waits = any(r["when"] == NEW_UNITS and r.get("state") == "ждёт" for r in rows)
    adding = waits and planning
    held = waits or any(r["stage"] in CHECKS and r["when"] == AFTER_RUN and r.get("state") == "ждёт" for r in rows)
    pair = CHAIN is NEW_CHAIN and checks is not None and checks.applies(root, folder, folder.name)
    kept = next((r for r in rows if r["when"] == BOTH), None)
    no = refused(root, folder.name)
    open_checks = [r for r in rows if r["stage"] in PAIR and r["stage"] not in no and r.get("state") in ("идёт", "ждёт", "остановлена", "не открыта")
                   ] if pair else []
    nxt = None if held else next((r for r in rows if r.get("state") == "ждёт" and r["when"] == "по очереди"
                                     and r["stage"] not in no), None)
    queued = lambda r: r["when"] == "по очереди" or r["when"].startswith("после ")
    unopened = [r for r in rows if r.get("state") in ("не открыта", "", None) and queued(r)]
    later = [r for r in rows if r.get("state") in ("не открыта", "", None) and not queued(r) and r["when"] not in (FIX, ADDS)]
    fixes = [r for r in rows if r.get("state") in ("не открыта", "", None) and r["when"] == FIX]
    waiting = [r for r in rows if r.get("state") == "ждёт" and r["when"].startswith("после ")]
    print()
    print("в работе: " + (", ".join(f"«{r['title']}» ({r['id']})" for r in busy) or "ничего"))
    for r in busy:
        ago = closed_ago(root, folder, r)
        if ago is not None:
            print(f"⚠ «{r['title']}» ({r['id']}): этап закрыт, сообщения не было — прочитайте сессию (закрыт {ago:.0f} мин назад)"
                  if ago > QUIET else f"«{r['title']}»: этап закрыт {ago:.0f} мин назад, сообщения о закрытии ещё нет")
            continue
        seen = last_write(root, folder, r["stage"])
        begun = (time.time() - r["since"]) / 60 if r.get("since") else None
        if begun is not None and (not seen or begun < seen[0]):
            seen = (begun, "начало работы, записей после него нет")
        if seen:
            quiet = seen[0] > QUIET
            print(("⚠ " if quiet else "") + f"«{r['title']}»: последняя запись {seen[0]:.0f} мин назад ({seen[1]})"
                  + (" — не пишите «идёт»: проверьте сессию и её процессы, она стоит или ждёт ответа" if quiet else ""))
    for r in rows:
        if r.get("state") == "остановлена" and pair and r["stage"] not in no and stopped(folder, r["stage"]):
            print(f"остановлена: «{r['title']}» ({r['id']}) — начать заново, «{AGAIN}»: "
                  + ("когда закончатся вторая проверка и исправления" if busy or held or kept else "сейчас"))
        elif asks(r):
            print(f"ждёт ответа: «{r['title']}» ({r['id']}) — отвечают в ней самой; «продолжай» — только с ответом")
        elif r.get("state") == "остановлена":
            print(f"остановлена: «{r['title']}» ({r['id']}) — продолжить сообщением «продолжай»")
    for i, r in enumerate(rows, 1):
        if r["stage"] in no and r.get("state") not in ("закрыт", "убран"):
            print(f"от этапа «{STAGES[r['stage']][0]}» пользователь отказался: «начинай» не отправлять, mark {i} убран")
    running = next((r for r in rows if r["stage"] == "work" and r.get("state") not in ("закрыт", "убран")), None)
    start = [r for r in open_checks if r.get("state") == "ждёт" and r["when"] == "по очереди"] if not held and not running and not any(
        r["stage"] not in PAIR for r in live) else []
    if start or kept or (nxt and nxt["stage"] == "deploy" and open_checks):
        late = unfinished(rows, kept["stage"], no, folder) if kept else None
        print("дальше: " + "; ".join(
            [f"«{r['title']}» ({r['id']}) — отправить «начинай» сейчас" + (": проверки идут рядом" if len(open_checks) > 1 or kept else "")
             for r in start]
            + ([f"«{kept['title']}» ждёт исправлений вместе с «{late['title']}» — план после неё" if late else
                f"обе проверки закончены — subsessions.py … fix {kept['stage']}"] if kept else [])
            + ([] if start or kept else ["ничего, пока идут проверки после разработки: комплект — после обеих и их исправлений"])))
    else:
        print("дальше: " + (f"«{nxt['title']}» ({nxt['id']}) — отправить «начинай»"
                        + (" по «ЭТАП … ЗАКРЫТ» идущего этапа; сейчас — только вторая ветка: экраны рядом с проектированием"
                           if live else "") if nxt else
                         "ничего — план дописывает задачи, за ним продолжит разработка" if adding else
                         "план дописан — продолжает разработка, строка ниже" if waits else
                         "ничего до повторной проверки — идут исправления" if held else "очередных нет"))
    if rest_not_asked(rows):
        print(rest_not_asked(rows))
    for r in waiting:
        fixing = any(c["stage"] in CHECKS and c["when"] == AFTER_RUN and c.get("state") == "ждёт" for c in rows)
        word = ("ИСПРАВЛЕНИЯ · задачи: <номера> · продолжай" if r["when"] == NEW_UNITS else "начинай" if not fixing else
                AGAIN if pair and stopped(folder, r["stage"]) else "ИСПРАВЛЕНИЯ ВНЕСЕНЫ · коммиты: <от>..<до> · перепроверь"
                if r["stage"] in CHECKS else FIXES)
        print(f"сейчас отправить: «{r['title']}» ({r['id']}) — «{word}»" if r["when"] == NEW_UNITS and not adding else
              f"ждёт входа: «{r['title']}» ({r['id']}) — «{word}» {r['when']} (по «ЭТАП … ЗАКРЫТ» того этапа)")
    for r in rows:
        if r["when"] == ADDS and r.get("state") in ("не открыта", "", None, "ждёт"):
            print(f"{rows.index(r) + 1}. «{r['title']}» — " + (f"({r['id']}) отправить" if r.get("id") else "открыть в ход "
                  "пользователя, set <строка> <id>, затем отправить") + f" {ADD_UNITS}")
    if unopened:
        print("не открыты — открыть ВСЕ в этот ход пользователя, с этими названиями, без нового вопроса: " + "; ".join(
            f"{rows.index(r) + 1}. «{r['title']}»" for r in unopened))
    if fixes:
        print("правки закрытых этапов — открыть в ход пользователя и отправить «РЕШЕНИЕ ИЗМЕНЕНО»: " + "; ".join(
            f"{rows.index(r) + 1}. «{r['title']}»" for r in fixes))
    if later:   # a part from a list made before 1.2.256: a stage now goes on in its own session after a clear
        print("старые строки частей — не открывать, этап продолжается в своей подсессии (mark … убран): " + "; ".join(
            f"{rows.index(r) + 1}. «{r['title']}»" for r in later))


def bare(sid: str | None) -> str:
    """A session id as it is compared: the app gives the same one with «local_» and without."""
    return (sid or "").strip().strip("`").removeprefix("local_").lower()


def holder(rows: list[dict], row: dict, sid: str) -> dict | None:
    """The other row this session stands in; one dropped («убран») holds nobody."""
    return next((r for r in rows if r is not row and r.get("id") and r.get("state") != "убран" and bare(r["id"]) == bare(sid)), None)


def taken(rows: list[dict], row: dict, sid: str, parent: str, replace: bool) -> str:
    """Why this session cannot take this row; "" — it can."""
    own = holder(rows, row, sid)
    if own:
        return (f"сессия {sid} уже стоит в строке {rows.index(own) + 1}. «{own['title']}»: у одной сессии один этап. Проверьте id; "
                "id двух строк перепутаны — повторите с --swap, строки обменяются сессиями")
    if parent and bare(parent) == bare(sid):
        return f"{sid} — родительская сессия, этап она не ведёт: нужен id подсессии"
    if row.get("id") and bare(row["id"]) != bare(sid) and not replace:
        return (f"строку «{row['title']}» уже ведёт сессия {row['id']} ({row.get('state')}). Она в архиве — верните её оттуда; "
                "удалена — повторите с --replace, новая займёт её место")
    return ""


def inputs(root: Path, version: str, rows: list[dict], row: dict) -> tuple[list[str], list[str]]:
    """What a stage about to start waits for: (what refuses, what is only named)."""
    stage = w.SESSION_STAGE.get(row["stage"]) if w else None
    if stage is None or row.get("state") not in ("ждёт", "не открыта", "") or row.get("early") or row["title"].endswith(": правки") or (
            row["when"] in (FIX, ADDS, AFTER_RUN, NEW_UNITS, BOTH)):
        return [], []
    now = w.stages_now(root, w.registry(root), root / "documentation" / "plans" / version, version)
    if stage in now.absent:
        return [], []
    # still to be done by this list; an input neither here nor in the list was left out by the user, or an old project never had it
    ahead = {w.SESSION_STAGE.get(r["stage"]) for r in rows if r.get("state") not in ("закрыт", "убран")}
    hard, soft = [], []
    for n, words in w.lacking(now, stage):
        unsure = now.shown is None and n in (7, 8, 9)   # nothing says whether the product has screens
        must = n is None or not unsure and (n in (2, 3, 4, 5) or n in now.have or n in now.unready or n in ahead)
        (hard if must else soft).append(words + (" (если у продукта есть экраны)" if unsure else ""))
    return hard, soft


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    if len(args) < 3:
        sys.exit(__doc__)
    root, version, cmd, rest = project_scope.resolve(args[0], "--new" in flags), args[1], args[2], args[3:]
    path = root / "documentation" / "plans" / version / "sessions.md"
    parent, rows = read(path)
    broken = start_chain(root, version) if cmd == "plan" else ""
    if broken:
        sys.exit(f"sessions: {broken}")
    global CHAIN
    CHAIN = NEW_CHAIN if w is None or w.stands_first(root, version) else OLD_CHAIN
    together = lambda: CHAIN is NEW_CHAIN and checks is not None and checks.applies(root, path.parent, version)
    if cmd in ("plan", "add") and "stands" in rest and CHAIN is OLD_CHAIN:
        sys.exit("sessions: итерация открыта по прежнему порядку — отдельного этапа стендов в ней нет, стенды делает «релиз» "
                 "(deploy); нужны раньше — его сессии, которая ждёт, отправить «начинай: /dev-pipeline:deploy-topology MODE stands», "
                 "а add deploy — только если её в списке нет (pipeline → references/old-order.md)")

    if cmd == "plan":
        bad = [k for k in rest if k not in STAGES]
        if bad or not rest:
            sys.exit(f"sessions: неизвестные этапы {bad} — ключи: {' '.join(STAGES)}")
        restore(root, version, rows)
        have = {r["title"] for r in rows}
        done = stamped(root, version) - {r["stage"] for r in rows if r.get("state") != "закрыт"}
        for key in sorted(done & set(rest), key=CHAIN.index):
            print(f"sessions: «{STAGES[key][0]}» уже закрыт в {version} (документы со штампом) — подсессия не нужна")
        for key in sorted(set(rest) - done, key=CHAIN.index):
            own = [r for r in rows if r["stage"] == key]
            if own and all(r.get("state") == "закрыт" and not r.get("id") for r in own):   # restored from git
                own[0]["state"] = "не открыта"
                print(f"sessions: «{STAGES[key][0]}» по git закрыт — открывается снова, раз он назван")
            staged = {r["stage"] for r in rows if " · часть " not in r["title"]}   # an older title of the stage counts
            for r in rows_for(version, key):
                if r["title"] not in have and key not in staged:
                    if key == "specs" and "api" in (set(rest) | staged) and "api" not in done:
                        r["when"] = f"после {STAGES['api'][0]}"   # the screen specs need the contract
                    rows.append(dict(r, id="", state="не открыта"))
        rows.sort(key=lambda r: order_key(r["stage"]))   # stable: a part stays after its stage
        write(path, version, parent, rows)
        show(rows, root, path.parent)
    elif cmd == "set" and len(rest) == 2 and rest[0].isdigit() and 0 < int(rest[0]) <= len(rows):
        r = rows[int(rest[0]) - 1]
        other = holder(rows, r, rest[1]) if "--swap" in flags else None
        if other:   # the ids went into each other's rows
            r["id"], other["id"] = other["id"], r.get("id") or ""
            if not other["id"]:
                r["state"], other["state"] = other["state"], "не открыта"
            write(path, version, parent, rows)
            print(f"sessions: «{r['title']}» — {r['id']}, {r['state']}; «{other['title']}» — {other['id'] or 'без сессии'}, {other['state']}")
            return
        for x in rows:   # a dropped row gives its session away
            if x is not r and x.get("state") == "убран" and x.get("id") and bare(x["id"]) == bare(rest[1]):
                x["id"] = ""
        no = taken(rows, r, rest[1], parent, "--replace" in flags)
        if no:
            sys.exit(f"sessions: не записано — {no}")
        if r.get("id") and bare(r["id"]) == bare(rest[1]):
            print(f"sessions: {rest[0]}. «{r['title']}» — эта сессия уже записана, {r['state']}")
            return
        r["id"], r["state"] = rest[1], "закрыт" if r.get("id") and r.get("state") == "закрыт" else "ждёт"
        write(path, version, parent, rows)
        print(f"sessions: {rest[0]}. «{r['title']}» — {rest[1]}, {r['state']}")
    elif cmd == "mark" and (len(rest) == 2 and rest[1] in STATES or len(rest) == 3 and rest[1] == "остановлена"):
        hit = [r for i, r in enumerate(rows, 1) if rest[0] in (str(i), r.get("id"))]
        if not hit:
            sys.exit(f"sessions: строки «{rest[0]}» нет — subsessions.py … show")
        said = next((" ".join(f.split("=", 1)[1].split()).strip("«»\"' ") for f in sys.argv[1:] if f.startswith("--anyway=")), "")
        if "--anyway" in flags or any(f.startswith("--anyway=") for f in flags) and not said:
            sys.exit("sessions: --anyway без слов пользователя не действует: --anyway=\"<его слова>\"")
        hard, soft = inputs(root, version, rows, hit[0]) if rest[1] == "идёт" else ([], [])
        if hard and not said:
            sys.exit(f"sessions: «{hit[0]['title']}» начинать рано — не готово: {', '.join(hard)}. Сначала закоммитить это и закрыть этап. "
                     "Такого этапа у продукта нет — записать это в \"capabilities\" (pipeline → references/next-stage.md). Пользователь "
                     f"хочет начать сейчас — mark {rest[0]} идёт --anyway=\"<его слова>\"")
        if hard:
            hit[0]["early"] = f"пользователь: «{said}»; не было готово: {', '.join(hard)}"
            print(f"sessions: начат раньше входов, слова пользователя записаны в список; не готово: {', '.join(hard)}")
        if soft:
            print(f"sessions: внимание, нет: {', '.join(soft)} — и в списке этого этапа нет. Он нужен — сначала он; не нужен — продолжайте")
        hit[0]["state"] = rest[1]
        hit[0].pop("since", None)
        why = " ".join(rest[2].split()) if len(rest) > 2 else ""   # the stage's own «жду ответа …» reads as the parent's
        hit[0]["why"] = re.sub(r"^жд(?:у|[её]т) ответа\b[\s:·—-]*", "ждёт ответа: ", why, flags=re.I).rstrip(" :")
        write(path, version, parent, rows)
        print(f"sessions: «{hit[0]['title']}» — {label(hit[0])}")
        import project_memory   # beside this script
        if rest[1] == "остановлена" and not asks(hit[0]) and project_memory.plugin_author(root):   # for the others the close alone runs it
            print("sessions: остановка — запустите reflect (навык dev-pipeline:reflect) за время с прошлого разбора; не нужно "
                  "только на короткое «подожди» и на «стоп · до исправлений»")
        if rest[1] == "закрыт" and hit[0]["stage"] == "work" and together() and not any(r["when"] == AFTER_RUN for r in rows):
            no = refused(root, version)
            first = [r for r in rows if r["stage"] in PAIR and r["stage"] not in no and r["when"] == "по очереди" and r.get("state") == "ждёт"]
            for r in first:
                print(f"sessions: теперь можно: «{r['title']}» ({r['id']}) — отправить «начинай»"
                      + (" (обеим сразу; названа только одна — только ей)" if len(first) > 1 else ""))
        if rest[1] in ("закрыт", "убран") and hit[0]["stage"] in PAIR and (kept := [r for r in rows if r["when"] == BOTH]) \
                and not unfinished(rows, kept[0]["stage"], refused(root, version), path.parent):
            print(f"sessions: вторая проверка закончена, «{kept[0]['title']}» ждёт исправлений — теперь: subsessions.py … fix {kept[0]['stage']}")
        elif rest[1] == "закрыт" and hit[0]["stage"] in PAIR and together():
            for r in rows:
                if r["stage"] in PAIR and r is not hit[0] and r.get("state") == "остановлена" and stopped(path.parent, r["stage"]) \
                        and r["stage"] not in refused(root, version):
                    print(f"sessions: теперь можно: «{r['title']}» ({r['id']}) — отправить «{AGAIN}»")
        if rest[1] == "закрыт" and hit[0]["stage"] in STAGES:
            word = f"после {STAGES[hit[0]['stage']][0]}"
            freed = [r for r in rows if r["when"] in (word, f"{word} — новые задачи") and r.get("state") == "ждёт"]
            for r in freed:
                fixing = any(c["stage"] in CHECKS and c["when"] == AFTER_RUN and c.get("state") == "ждёт" for c in rows)
                send = ("ИСПРАВЛЕНИЯ · задачи: <номера> · продолжай" if r["when"] == NEW_UNITS else
                        "начинай" if not fixing else AGAIN if together() and stopped(path.parent, r["stage"]) else
                        "ИСПРАВЛЕНИЯ ВНЕСЕНЫ · коммиты: <от>..<до> · перепроверь"
                        if r["stage"] in CHECKS else FIXES)
                print(f"sessions: теперь можно: «{r['title']}» ({r['id']}) — отправить «{send}»"
                      + (" (чего нет, того не писать)" if send == FIXES else ""))
            if hit[0]["stage"] == "srs" and rest_not_asked(rows):
                print(f"sessions: {rest_not_asked(rows)}")
    elif cmd == "after" and len(rest) == 2 and (rest[1] in STAGES or rest[1] == "none"):
        hit = [r for i, r in enumerate(rows, 1) if rest[0] in (str(i), r.get("id"))]
        if not hit:
            sys.exit(f"sessions: строки «{rest[0]}» нет — subsessions.py … show")
        hit[0]["when"] = "по очереди" if rest[1] == "none" else f"после {STAGES[rest[1]][0]}"
        write(path, version, parent, rows)
        print(f"sessions: «{hit[0]['title']}» — {hit[0]['when']}")
    elif cmd == "add" and len(rest) == 1 and rest[0] in STAGES:
        restore(root, version, rows)
        base = rows_for(version, rest[0])[0]
        title = f"{base['title']}: правки"
        hit = next((r for r in rows if r["title"] == title and r.get("state") not in ("закрыт", "убран")), None)
        if not hit:
            hit = dict(base, title=title, when=FIX, id="", state="не открыта")
            rows.append(hit)
            rows.sort(key=lambda r: order_key(r["stage"]))
            write(path, version, parent, rows)
        print(f"sessions: {rows.index(hit) + 1}. «{title}» — {hit['state']}"
              + (f" · {hit['id']}" if hit.get("id") else " — открыть в ход пользователя, затем set <строка> <id>"))
    elif cmd == "fix" and rest == ["work"]:
        live = lambda key: next((r for r in reversed(rows) if r["stage"] == key and r.get("id")
                                 and r.get("state") != "убран"), None)
        run, plan = live("work"), live("plan")
        if not run:
            sys.exit(f"sessions: сессии этапа «{STAGES['work'][0]}» в списке нет — subsessions.py … show")
        if not plan:
            title = rows_for(version, "plan")[0]["title"] + ": правки"
            plan = next((r for r in rows if r["title"] == title and r.get("state") != "убран"), None)
            if not plan:
                plan = dict(rows_for(version, "plan")[0], title=title, id="")
                rows.append(plan)
            plan["state"], plan["when"] = "не открыта", ADDS
        else:
            plan["state"] = "идёт"
            plan.pop("since", None)
        run["state"], run["when"] = "ждёт", NEW_UNITS
        rows.sort(key=lambda r: order_key(r["stage"]))
        write(path, version, parent, rows)
        print(f"sessions: {rows.index(plan) + 1}. «{plan['title']}» " + (f"({plan['id']}) — сейчас отправить {ADD_UNITS}" if plan["id"]
              else f"— сессии нет: открыть в ход пользователя, set <строка> <id>, затем {ADD_UNITS}"))
        print(f"sessions: «{run['title']}» ({run['id']}) ждёт; после закрытия плана — «ИСПРАВЛЕНИЯ · задачи: <номера> · "
              "продолжай»")
    elif cmd == "fix" and len(rest) == 1 and rest[0] in CHECKS:
        live = lambda key: next((r for r in reversed(rows) if r["stage"] == key and r.get("id")
                                 and r.get("state") != "убран"), None)
        check = live(rest[0])
        if not check:
            sys.exit(f"sessions: сессии этапа «{STAGES[rest[0]][0]}» в списке нет — subsessions.py … show")
        pair = rest[0] in PAIR and together()
        no = refused(root, version) if pair else set()
        for key in PAIR if pair else ():   # it ran on another machine: its report is here, its session is not
            state = checks.report(path.parent, key)[0]
            if key != rest[0] and key not in no and state != "нет" and not any(r["stage"] == key and r.get("state") != "убран" for r in rows):
                over = state in ("пройдена", "оставлена", "исправить")
                rows.append(dict(rows_for(version, key)[0], id="", state="закрыт" if over else "не открыта"))
                rows[-1]["title"] += ": правки"
        other = unfinished(rows, rest[0], no, path.parent) if pair else None
        hurry, other = (other, None) if "--now" in flags else (None, other)
        if other:   # one plan for both: its code would change under a check still running
            check["state"], check["when"] = "ждёт", BOTH
            write(path, version, parent, rows)
            print(f"sessions: «{check['title']}» — строки выбраны, план исправлений пока не отправлять: «{other['title']}» "
                  f"({other.get('id') or 'сессии нет'}) — {other.get('state') or 'не открыта'}. План один на обе проверки; её отчёт "
                  "или «ЭТАП … ЗАКРЫТ» скажет, что отправить")
            if other["stage"] == "audit" and (dead := checks.silent(root, path.parent)):
                print(f"sessions: {dead}; никто не ведёт — спросить пользователя, ждать ли его; не ждать — fix {rest[0]} --now")
            return
        turn = {}
        for key, state, when in (("plan", "идёт", "по очереди"), ("work", "ждёт", f"после {STAGES['plan'][0]}")):
            r = live(key)
            if r:
                r["state"], r["when"] = state, when
                r.pop("since", None)
            else:
                r = dict(rows_for(version, key)[0], when=when, id="", state="не открыта")
                r["title"] += ": правки"
                rows.append(r)
            turn[key] = r
        again = [check]
        check["state"], check["when"] = "ждёт", AFTER_RUN
        mate = next((r for r in reversed(rows) if r["stage"] in PAIR and r["stage"] != rest[0] and r["stage"] not in no
                     and r.get("state") != "убран"), None) if pair else None
        if mate:   # a check that found nothing looked at the code before these fixes
            if not mate.get("id") and not mate["title"].endswith(": правки"):
                mate = dict(rows_for(version, mate["stage"])[0], id="", state="не открыта")
                mate["title"] += ": правки"
                rows.append(mate)
            mate["state"], mate["when"] = "ждёт" if mate.get("id") else "не открыта", AFTER_RUN
            again.append(mate)
        rows.sort(key=lambda r: order_key(r["stage"]))
        write(path, version, parent, rows)
        names, reports, picked = checks.chosen(path.parent) if pair else ([], [], [])
        what = (f"«ИСПРАВЛЕНИЯ · {', '.join(names)} · отчёты: {', '.join(reports)} · строки: {'; '.join(picked)} · начинай: "
                "/dev-pipeline:plan MODE fix»" if names else "«ИСПРАВЛЕНИЯ · <проверка> · отчёт: <путь> · строки: <номера> · "
                "начинай: /dev-pipeline:plan MODE fix»")
        if hurry:   # the plan's session reads the other report too, and it may still say «идёт»
            what = what.replace(" · начинай:", f" · «{STAGES[hurry['stage']][0]}» не ждать: так решил пользователь · начинай:")
        for key, what in (("plan", f"сейчас отправить {what}"),
                          ("work", f"после закрытия плана — «{FIXES}» (чего нет, того не писать)")):
            r = turn[key]
            print(f"sessions: {rows.index(r) + 1}. «{r['title']}» " + (f"({r['id']}) — {what}" if r.get("id") else
                  f"— сессии нет: открыть в ход пользователя, set <строка> <id>, затем {what}"))
        if hurry and not hurry.get("id"):   # nobody here can answer «стоп»
            report = checks.CHECKS[hurry["stage"]][0]
            print(f"sessions: «{hurry['title']}» — сессии на этой машине нет, ответа «ОСТАНОВЛЕНА» не ждать. Сделать самой: первая строка Verdict в "
                  f"{report} — «остановлен до исправлений», записку {checks.NOTES[hurry['stage']]} удалить, закоммитить оба")
        for r in sorted(again, key=lambda r: order_key(r["stage"])):
            send = AGAIN if pair and stopped(path.parent, r["stage"]) else "ИСПРАВЛЕНИЯ ВНЕСЕНЫ · коммиты: <от>..<до> · перепроверь"
            print(f"sessions: «{r['title']}» " + (f"({r['id']}) ждёт" if r.get("id") else "— сессии нет: открыть в ход пользователя, "
                  "set <строка> <id>") + f"; после закрытия разработки — «{send}»")
    elif cmd == "decision" and len(rest) == 2 and rest[0] in STAGES and "→" in rest[1]:
        value = lambda name: next((f.split("=", 1)[1].strip() for f in sys.argv[1:] if f.startswith(f"--{name}=")), "")
        by, sender, hotfix = value("by"), value("from"), value("hotfix")
        if hotfix and not re.fullmatch(r"chat-\d+", hotfix):
            sys.exit(f"sessions: не отправляю — --hotfix={hotfix}: нужен номер правки, chat-<n> (work → references/chat-change.md, "
                     "шаг 6)")
        if not SOURCE.fullmatch(by):
            sys.exit(f"sessions: не отправляю — «решил {by or '?'}» не называет источник. Годится: --by='пользователь: «его слова»', "
                     "--by='документ <путь, раздел>', --by='макет <nodeId>'. Пользователь ещё не ответил — сначала вопрос ему")
        if by.startswith("по поручению") and not technical(path):
            sys.exit("sessions: не отправляю — пользователь не поручал решать технические вопросы самой: спросите его, "
                     "или запишите его слова: technical self \"<слова>\"")
        owner = next((r for r in reversed(rows) if r["stage"] == rest[0] and r.get("id")
                      and r.get("state") not in ("убран", "не открыта")), None)
        print(f"РЕШЕНИЕ ИЗМЕНЕНО · {rest[1]} · решил {by} · от {STAGES[sender][0] if sender in STAGES else sender or 'родительской'}"
              + (f" · hotfix: только эти строки, без ревью и сверки; в коммите строка Plan-Unit: {version}/{hotfix}" if hotfix else ""))
        print(f"sessions: отправить в «{owner['title']}» ({owner['id']}), затем mark … идёт; сессия в архиве или удалена — "
              f"add {rest[0]}" if owner else f"sessions: сессии этапа «{STAGES[rest[0]][0]}» в списке нет — add {rest[0]}, открыть "
              "в ход пользователя и отправить ей; в сессию другого этапа не отправлять")
    elif cmd == "technical" and rest and (rest == ["ask"] or (rest[0] == "self" and len(rest) == 2 and rest[1].strip())):
        words = "" if rest[0] == "ask" else "«" + " ".join(rest[1].split()).strip("«»") + "»"
        write(path, version, parent, rows, words)
        print("sessions: " + technical_line(words))
    elif cmd == "transitions" and w and (not rest or (len(rest) == 1 and rest[0] in w.WAYS)):
        note = set_transitions(root, version, rest[0]) if rest else ""
        print(w.transitions_line(root / "documentation", version))
        if note:
            print(f"sessions: {note}")
    elif cmd == "parent" and len(rest) == 1:
        write(path, version, rest[0], rows)
        print(f"sessions: родительская сессия — {rest[0]}")
    elif cmd == "show":
        if not rows:
            restore(root, version, rows)
            sys.exit(f"sessions: списка нет ({path.relative_to(root)}) — составьте: subsessions.py … plan <оставшиеся этапы>; "
                     "правка документа закрытого этапа — add <этап>")
        print(f"Родительская сессия: {parent or '—'}")
        print(technical_line(technical(path)))
        if w:
            print(w.transitions_line(root / "documentation", version))
        show(rows, root, path.parent)
    elif cmd == "whoami" and len(rest) == 1:
        hit = next((r for r in rows if bare(r.get("id")) and bare(r.get("id")) == bare(rest[0])), None)
        if not hit:
            print(f"sessions: сессии {rest[0]} в списке нет. Свой id берите из get_session с «self»; строки списка:",
                  file=sys.stderr)
            for i, r in enumerate(rows, 1):
                print(f"{i:>2}. {r['title']} — {r.get('state') or 'не открыта'} · {r.get('id') or 'id нет'}",
                      file=sys.stderr)
            sys.exit(f"Найдите себя по названию сессии; не нашли — спросите родительскую ({parent or 'id неизвестен'})")
        print(f"ты — «{hit['title']}»: этап {hit['stage']}, навык {hit['skill']}, {hit['when']}, состояние "
              f"{hit['state']}; родительская сессия — {parent or '—'}")
        print(technical_line(technical(path)))
        if w:
            print(w.transitions_line(root / "documentation", version, nested=True))
    elif cmd == "closing" and rest and rest[0] in STAGES:
        closing(root, version, rest[0], " ".join(rest[1:]) or "—", flags)
    else:
        sys.exit(__doc__)


def unsettled(report: str) -> tuple[list[str], str]:
    """(the findings a handover report leaves open, what cannot be read in it) — both empty: everything is on disk. The form is the
    writer's — bold, a colon, a list or a table row, «none» or «нет»; a field left out or blank is not taken for «none»."""
    field, found = "", {"STATUS": [], "MISSING": [], "DIFFERENT": []}
    for line in report.splitlines():
        if re.fullmatch(r"\W*", line) and not re.search("[—–]", line) and line.strip() != "-":
            continue   # blank, a rule, a fence
        head = re.match(r"[\s>#*_`|\-\d.)]*(?:(STATUS|MISSING|DIFFERENT|DETAILS)\b|((?i:status|missing|different|details))"
                        r"(?=[*_`]*\s*:))(.*)", line)
        if head:
            field, line = (head[1] or head[2]).upper(), re.sub(r"^[\s*_`|:]+", "", head[3])
        if field in found and line.strip():
            found[field].append(line.strip())
    none = re.compile(r"\W*(?:none(?: found)?|nothing|n/?a|no|0|нет(?: расхождений)?|расхождений нет|ничего|пусто)?\W*", re.I)
    status = [re.sub(r"[\W_]+", " ", s).strip().upper() for s in found["STATUS"]]
    left = [f"{f}: {s}" for f in ("MISSING", "DIFFERENT") for s in found[f] if not none.fullmatch(s)]
    if left:
        return left, ""
    blank = [f for f in found if not found[f]]
    if blank:
        return [], f"не заполнено: {', '.join(blank)}"
    if status != ["ALL ON DISK"]:
        return [], f"STATUS «{' / '.join(found['STATUS'])[:120]}», а в MISSING и DIFFERENT ничего нет"
    return [], ""


def closing(root: Path, version: str, key: str, nxt: str, flags: set[str]) -> None:
    """The close report, only after the handover check and the stage's leftovers."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True).stdout.strip()
    # a folder of its own: the files right in <version>/ are read as a sign that the stage's work goes on (last_write)
    work = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir") or root / ".git") / "pipeline-work" / version / "handover"
    digest, report = work / f"{key}.md", work / f"{key}-report.md"
    word = STAGES[key][0]
    before = max((p for p in work.glob(f"{key}-closed-*.md") if not p.stem.endswith(("-report", "-details"))), default=None)
    text = digest.read_text(encoding="utf-8", errors="replace") if digest.exists() else ""
    said = len(re.findall(r"^\[[^\]\n]*\] USER: ", text, re.M))
    whose, chat = re.match(r"# сессия (\S+)\n", text), os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if "--no-transcript" in flags:
        check = "проверка передачи: пропущена — переписка сессии не найдена (sessions.py mine)"
    elif not digest.exists():
        since = time.strftime("%Y-%m-%dT%H:%M", time.gmtime(before.stat().st_mtime)) if before else ""
        sys.exit(f"sessions: не закрываю «{word}» — " + (f"с прошлого закрытия разговор продолжился, а новой сводки нет ({digest}): "
                 f"sessions.py mine … --since {since}, " if before else f"проверки передачи не было (нет {digest}): ")
                 + "pipeline → references/handover-check.md, шаг 1")
    elif whose and chat and whose[1] != chat:
        sys.exit(f"sessions: не закрываю «{word}» — сводка сделана по другому чату ({whose[1]}), а этот — {chat}: сделайте её заново "
                 "(pipeline → references/handover-check.md, шаг 1)")
    elif not text[whose.end() if whose else 0:].strip():
        sys.exit(f"sessions: не закрываю «{word}» — сводка разговора пустая ({digest}): сделайте её заново по id этой сессии "
                 "(pipeline → references/handover-check.md, шаг 1)")
    elif "--nothing-asked" in flags and said:
        sys.exit(f"sessions: не закрываю «{word}» — в сводке есть слова пользователя (сообщений: {said}), --nothing-asked не подходит: "
                 "нужен handover-checker (pipeline → references/handover-check.md, шаги 2–3)")
    elif "--nothing-asked" in flags:
        check = "проверка передачи: не нужна — " + ("с прошлой пользователь ничего не писал" if before
                                                    else "пользователю вопросов не было")
    elif not report.exists():
        sys.exit(f"sessions: не закрываю «{word}» — нет отчёта проверки передачи ({report}): сохраните ответ "
                 "handover-checker туда (pipeline → references/handover-check.md, шаги 2–3)")
    elif report.stat().st_mtime < digest.stat().st_mtime:
        sys.exit(f"sessions: не закрываю «{word}» — отчёт проверки передачи старше сводки, он не о ней ({report}): отдайте "
                 "сводку handover-checker и сохраните новый отчёт (pipeline → references/handover-check.md, шаги 2–3)")
    else:
        left, unclear = unsettled(report.read_text(encoding="utf-8", errors="replace"))
        if left:
            sys.exit(f"sessions: не закрываю «{word}» — решения не записаны или записаны иначе, чем договорились:\n"
                     + "\n".join(f"  · {l[:300]}" for l in left[:10]) + (f"\n  · … ещё {len(left) - 10}" if len(left) > 10 else "")
                     + "\nзапишите, закоммитьте, дайте тому же проверяющему перепроверить их и замените отчёт — одного коммита мало "
                     "(pipeline → references/handover-check.md, шаг 3)")
        if unclear:
            sys.exit(f"sessions: не закрываю «{word}» — отчёт проверки передачи не понять: {unclear} ({report}). Попросите "
                     "проверяющего прислать его ещё раз по форме (handover-check.md → The report)")
        check = "проверка передачи: всё на диске"
    look = [str(Path(__file__).resolve().parent / "leftovers.py"), str(root), "--new", f"--stage={key}", f"--version={version}"]
    left = subprocess.run([sys.executable, *look], capture_output=True, text=True)
    lines = [l for l in left.stdout.splitlines() if l.strip()]
    keep = next((f.split("=", 1)[1] for f in flags if f.startswith("--keep=")), "")
    if left.returncode and not keep:
        sys.exit("sessions: не закрываю — этап оставил за собой:\n" + "\n".join(lines)
                 + f"\nуберите одним вызовом — python3 {shlex.join([*look, '--remove'])} — и запустите снова, или --keep=<почему остаётся>")
    stands = lines[-1] if lines else "стенды: не проверены"
    if left.returncode:
        stands = f"{stands} — остаётся: {keep}"
    stamp = time.strftime("%Y-%m-%dT%H%M%S", time.gmtime())
    for part in ("", "-report", "-details"):   # the next close of this stage needs a check of its own
        if (work / f"{key}{part}.md").exists():
            (work / f"{key}{part}.md").rename(work / f"{key}-closed-{stamp}{part}.md")
    if key == "close":   # leftovers.py --close has taken the version's folder away: these must not bring it back
        for p in work.glob("close-closed-*.md"):
            p.unlink()
        for d in (work, work.parent):
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
    tail = nxt if re.match(r"(ждёт|остановиться)", nxt) else f"дальше: {nxt}"
    print(f"ЭТАП {word} ЗАКРЫТ · {tail} · {check} · {stands}{diagrams(root, version, key)}")


def diagrams(root: Path, version: str, key: str) -> str:
    """« · схемы: <file> — <caption>; …» for the close line; "" when the stage drew none. A failed list never stops a close."""
    tool = Path(__file__).resolve().parents[2] / "diagrams/scripts/stage_diagrams.py"
    listed = subprocess.run([sys.executable, str(tool), str(root), version, key], capture_output=True, text=True, encoding="utf-8")
    if listed.returncode:
        return " · схемы: список не получен"
    drawn = [line.replace("\t", " — ", 1) for line in listed.stdout.splitlines() if line.strip()]
    return " · схемы: " + "; ".join(drawn) if drawn else ""


if __name__ == "__main__":
    main()
