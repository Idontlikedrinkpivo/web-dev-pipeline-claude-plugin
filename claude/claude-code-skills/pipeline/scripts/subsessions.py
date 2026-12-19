#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The iteration's nested sessions — each named for its job before it opens — in documentation/plans/<version>/sessions.md.

    python3 subsessions.py <project dir> <version> plan <stage>...
    python3 subsessions.py <project dir> <version> set <row> <session id>
    python3 subsessions.py <project dir> <version> mark <row | session id> <state>
    python3 subsessions.py <project dir> <version> after <row | session id> <stage key>
    python3 subsessions.py <project dir> <version> parent <session id>
    python3 subsessions.py <project dir> <version> add <stage key>
    python3 subsessions.py <project dir> <version> fix <check key: ui | audit | check>
    python3 subsessions.py <project dir> <version> show
    python3 subsessions.py <project dir> <version> whoami <session id>
    python3 subsessions.py <project dir> <version> closing <stage key> <дальше…> [--nothing-asked | --no-transcript] [--keep=<why>]

plan    the stages kept for this iteration (keys below, any order) become rows in chain order, each with its title —
        «<version> · <its place in the chain, two digits> <word>», «1.0.0 · 02 SRS», so a sidebar sorted by name or
        by creation reads as the chain:
        one row per stage, and no parts: a stage over the context limit goes on in its own session, which the parent
        clears and starts again. A stage already in the list under an older title («прогон») is not added again.
        The fixes a check sends back (UI tests, the audit) go to the rows «план» and «разработка» (fix). Rows already in
        the file keep their ids and states, so a later plan — a continued iteration, a stage added — only adds rows.
        A document stage whose documents all carry this version's stamp is closed and skipped, with a note: on a
        fresh clone (sessions.md is out of git: its ids are this machine's) the list holds only the stages left.
        Prints the rows still to open, in order: the parent opens them in this user turn with these titles. The
        screen specs get «после API» in their «Когда» column when the API stage is in the list and not closed: the
        row is opened with the rest, but «начинай» waits for «ЭТАП API ЗАКРЫТ» (pipeline → What to offer at a close).
set     a row's session id, once opened (state → ждёт).
mark    a row's state: ждёт · идёт · закрыт · передан (handed over, to be cleared and started again) · убран. «закрыт»
        also prints the rows that waited for this stage («после <этап>»): send them «начинай» now.
after   a row waits for a stage: its «Когда» becomes «после <этап>» — the parent sets it when a stage's report says
        «ждёт: <stage> после <stage>»; «after <row> none» puts it back in the queue («по очереди»).
parent  the parent's own session id, so a parent after a compaction or a new one on «продолжим» finds the list.
add     a row «<version> · NN <word>: правки» for a stage whose document a changed decision touches when that stage
        has no live session (closed and archived, a fresh clone, never in the list): «Когда» is «по решению», the
        stage's own row keeps its state. The parent opens it in a user turn and sends it «РЕШЕНИЕ ИЗМЕНЕНО» —
        never runs that document's writer itself (pipeline → references/decision-changes.md → Under a parent
        session). A «правки» row of the stage not yet closed is reused, not added twice.
fix     a check found what to fix («ИСПРАВИТЬ · …»): the plan's row goes back to «идёт», the run's waits «после план», the
        check's «после разработка» — so `mark … закрыт` of each prints the next one. The sessions are the ones already
        open; a stage with no id in the list gets a «правки» row to open in a user turn (pipeline →
        references/parent-session.md → Checks, the close, the state).
show    the table, then: the stage in work, the next one to start, the rows not opened yet — the input of «продолжим».
whoami  the row of a nested session by its own id: its stage and its skill — for a session after a compaction or a clear.
closing the message «ЭТАП <stage> ЗАКРЫТ · дальше: …» a nested session sends its parent — printed only when the
        handover check ran: the digest `<git dir>/pipeline-work/handover-<key>.md` and the checker's report saved
        beside it as `handover-<key>-report.md` (with MISSING, a commit later than the report — the decisions
        written down); `--nothing-asked` for a stage that asked the user nothing, `--no-transcript` when sessions.py
        found no transcript — each said in the message. <дальше…> is the stages, or «ждёт: …», «остановиться». Then runs
        leftovers.py: anything left refuses, unless `--keep=<why>` names why it stays. A screen-spec stage closed
        with no check at all (ai-initiatives 2.3.0) is what this refuses (pipeline → references/handover-check.md).

Stage keys, in chain order (pipeline → SKILL.md, the chain table): brd srs db api arch scaffold design specs cases
check plan work ui audit deploy ops ci close. Standard library only.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import where_am_i as w  # the document registry and its stamps
except Exception:  # a broken neighbour must not break the list
    w = None

# key -> (title word, skill to run, a long stage — one that may hand over to a next part)
STAGES = {
    "brd": ("бизнес-требования", "brainstorm", False),
    "srs": ("SRS", "srs-writer", False),
    "db": ("схема БД", "db-schema-design", False),
    "api": ("API", "openapi-spec-generator", False),
    "arch": ("архитектура", "clean-architecture-design", False),
    "scaffold": ("каркас", "repo-scaffold", False),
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
    "ci": ("CI", "ci-pipeline", False),
    "close": ("закрытие", "pipeline — End of the pipeline", False),
}
FIX = "по решению"   # «Когда» of a «правки» row: opened for a changed decision, not by the chain
CHECKS = ("check", "ui", "audit")   # the stages that send work back
AFTER_RUN = f"после {STAGES['work'][0]}"
STATES = ("не открыта", "ждёт", "идёт", "закрыт", "передан", "убран")
HEAD = "| # | Подсессия | Этап | Навык | Когда | Id | Состояние |"
ROW = re.compile(r"^\|\s*(\d+)\s*\|(.*)\|(.*)\|(.*)\|(.*)\|(.*)\|(.*)\|\s*$")


def rows_for(version: str, key: str) -> list[dict]:
    word, skill, _ = STAGES[key]
    # the stage's place in the chain, two digits: a sidebar sorted by name keeps the chain order too («API» sorted
    # before «SRS», «архитектура» before «схема БД» — the user, 2026-11-04)
    n = list(STAGES).index(key) + 1
    return [dict(title=f"{version} · {n:02d} {word}", stage=key, skill=skill, when="по очереди")]


def read(path: Path) -> tuple[str, list[dict]]:
    parent, rows = "", []
    if not path.exists():
        return parent, rows
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^Родительская сессия:\s*(\S+)", line)
        if m:
            parent = m.group(1)
        m = ROW.match(line)
        if m:
            _, title, stage, skill, when, sid, state = (c.strip() for c in m.groups())
            rows.append(dict(title=title, stage=stage, skill=skill, when=when, id=sid.strip("`"), state=state))
    return parent, rows


def write(path: Path, version: str, parent: str, rows: list[dict]) -> None:
    lines = [f"# Подсессии итерации {version}", "",
             "Ведёт родительская сессия; правит только `pipeline/scripts/subsessions.py` "
             "(pipeline → references/parent-session.md). В git не хранится.", "",
             f"Родительская сессия: {parent or '—'}", "", HEAD, "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        sid = f"`{r['id']}`" if r.get("id") else ""
        lines.append(f"| {i} | {r['title']} | {r['stage']} | {r['skill']} | {r['when']} | {sid} | "
                     f"{r.get('state') or 'не открыта'} |")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def stamped(root: Path, version: str) -> set[str]:
    """Document stages closed in this iteration: every document of the stage carries the version's stamp."""
    if w is None:
        return set()
    by_stage: dict[int, list] = {}
    for d in w.registry(root):
        if d.path.is_file():
            by_stage.setdefault(d.stage, []).append(d.meta.get("version") == version)
    number = {1: "brd", 2: "srs", 3: "db", 4: "api", 5: "arch", 8: "specs"}
    return {number[n] for n, marks in by_stage.items() if n in number and marks and all(marks)}


def order_key(stage: str) -> int:
    keys = list(STAGES)
    return keys.index(stage.removesuffix("-fix")) if stage.removesuffix("-fix") in keys else len(keys)


def show(rows: list[dict]) -> None:
    for i, r in enumerate(rows, 1):
        print(f"{i:>2}. {r['title']} — {r.get('state') or 'не открыта'}" + (f" · {r['id']}" if r.get("id") else "")
              + ("" if r["when"] == "по очереди" else f" ({r['when']})"))
    busy = [r for r in rows if r.get("state") == "идёт"]
    held = any(r["stage"] in CHECKS and r["when"] == AFTER_RUN and r.get("state") == "ждёт" for r in rows)
    nxt = None if held else next((r for r in rows if r.get("state") == "ждёт" and r["when"] == "по очереди"), None)
    queued = lambda r: r["when"] == "по очереди" or r["when"].startswith("после ")
    unopened = [r for r in rows if r.get("state") in ("не открыта", "", None) and queued(r)]
    later = [r for r in rows if r.get("state") in ("не открыта", "", None) and not queued(r) and r["when"] != FIX]
    fixes = [r for r in rows if r.get("state") in ("не открыта", "", None) and r["when"] == FIX]
    waiting = [r for r in rows if r.get("state") == "ждёт" and r["when"].startswith("после ")]
    print()
    print("в работе: " + (", ".join(f"«{r['title']}» ({r['id']})" for r in busy) or "ничего"))
    print("дальше: " + (f"«{nxt['title']}» ({nxt['id']}) — отправить «начинай»" if nxt else
                         "ничего до повторной проверки — идут исправления" if held else "очередных нет"))
    for r in waiting:
        print(f"ждёт входа: «{r['title']}» ({r['id']}) — «начинай» {r['when']} (по «ЭТАП … ЗАКРЫТ» того этапа)")
    if unopened:
        print("не открыты — открыть ВСЕ в этот ход пользователя, с этими названиями, без нового вопроса: " + "; ".join(
            f"{rows.index(r) + 1}. «{r['title']}»" for r in unopened))
    if fixes:
        print("правки закрытых этапов — открыть в ход пользователя и отправить «РЕШЕНИЕ ИЗМЕНЕНО»: " + "; ".join(
            f"{rows.index(r) + 1}. «{r['title']}»" for r in fixes))
    if later:   # a part from a list made before 1.2.256: a stage now goes on in its own session after a clear
        print("старые строки частей — не открывать, этап продолжается в своей подсессии (mark … убран): " + "; ".join(
            f"{rows.index(r) + 1}. «{r['title']}»" for r in later))


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    if len(args) < 3:
        sys.exit(__doc__)
    root, version, cmd, rest = Path(args[0]).resolve(), args[1], args[2], args[3:]
    path = root / "documentation" / "plans" / version / "sessions.md"
    parent, rows = read(path)

    if cmd == "plan":
        bad = [k for k in rest if k not in STAGES]
        if bad or not rest:
            sys.exit(f"sessions: неизвестные этапы {bad} — ключи: {' '.join(STAGES)}")
        have = {r["title"] for r in rows}
        done = stamped(root, version) - {r["stage"] for r in rows}
        for key in sorted(done & set(rest), key=list(STAGES).index):
            print(f"sessions: «{STAGES[key][0]}» уже закрыт в {version} (документы со штампом) — подсессия не нужна")
        for key in sorted(set(rest) - done, key=list(STAGES).index):
            staged = {r["stage"] for r in rows if " · часть " not in r["title"]}   # an older title of the stage counts
            for r in rows_for(version, key):
                if r["title"] not in have and key not in staged:
                    if key == "specs" and "api" in (set(rest) | staged) and "api" not in done:
                        r["when"] = f"после {STAGES['api'][0]}"   # the screen specs need the contract
                    rows.append(dict(r, id="", state="не открыта"))
        rows.sort(key=lambda r: order_key(r["stage"]))   # stable: a part stays after its stage
        write(path, version, parent, rows)
        show(rows)
    elif cmd == "set" and len(rest) == 2 and rest[0].isdigit() and 0 < int(rest[0]) <= len(rows):
        r = rows[int(rest[0]) - 1]
        r["id"], r["state"] = rest[1], "ждёт"
        write(path, version, parent, rows)
        print(f"sessions: {rest[0]}. «{r['title']}» — {rest[1]}, ждёт")
    elif cmd == "mark" and len(rest) == 2 and rest[1] in STATES:
        hit = [r for i, r in enumerate(rows, 1) if rest[0] in (str(i), r.get("id"))]
        if not hit:
            sys.exit(f"sessions: строки «{rest[0]}» нет — subsessions.py … show")
        hit[0]["state"] = rest[1]
        write(path, version, parent, rows)
        print(f"sessions: «{hit[0]['title']}» — {rest[1]}")
        if rest[1] == "закрыт" and hit[0]["stage"] in STAGES:
            freed = [r for r in rows if r["when"] == f"после {STAGES[hit[0]['stage']][0]}" and r.get("state") == "ждёт"]
            for r in freed:
                fixing = any(c["stage"] in CHECKS and c["when"] == AFTER_RUN and c.get("state") == "ждёт" for c in rows)
                send = ("начинай" if not fixing else "ИСПРАВЛЕНИЯ ВНЕСЕНЫ · коммиты: <от>..<до> · перепроверь"
                        if r["stage"] in CHECKS else "ИСПРАВЛЕНИЯ · задачи: <номера> · начинай")
                print(f"sessions: теперь можно: «{r['title']}» ({r['id']}) — отправить «{send}»")
    elif cmd == "after" and len(rest) == 2 and (rest[1] in STAGES or rest[1] == "none"):
        hit = [r for i, r in enumerate(rows, 1) if rest[0] in (str(i), r.get("id"))]
        if not hit:
            sys.exit(f"sessions: строки «{rest[0]}» нет — subsessions.py … show")
        hit[0]["when"] = "по очереди" if rest[1] == "none" else f"после {STAGES[rest[1]][0]}"
        write(path, version, parent, rows)
        print(f"sessions: «{hit[0]['title']}» — {hit[0]['when']}")
    elif cmd == "add" and len(rest) == 1 and rest[0] in STAGES:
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
    elif cmd == "fix" and len(rest) == 1 and rest[0] in CHECKS:
        live = lambda key: next((r for r in reversed(rows) if r["stage"] == key and r.get("id")
                                 and r.get("state") != "убран"), None)
        check = live(rest[0])
        if not check:
            sys.exit(f"sessions: сессии этапа «{STAGES[rest[0]][0]}» в списке нет — subsessions.py … show")
        turn = {}
        for key, state, when in (("plan", "идёт", "по очереди"), ("work", "ждёт", f"после {STAGES['plan'][0]}")):
            r = live(key)
            if r:
                r["state"], r["when"] = state, when
            else:
                r = dict(rows_for(version, key)[0], when=when, id="", state="не открыта")
                r["title"] += ": правки"
                rows.append(r)
            turn[key] = r
        check["state"], check["when"] = "ждёт", AFTER_RUN
        rows.sort(key=lambda r: order_key(r["stage"]))
        write(path, version, parent, rows)
        for key, what in (("plan", "сейчас отправить «ИСПРАВЛЕНИЯ · <проверка> · отчёт: <путь> · строки: <номера> · начинай: "
                                   "/dev-pipeline:plan MODE fix»"),
                          ("work", "после закрытия плана — «ИСПРАВЛЕНИЯ · задачи: <номера> · начинай»")):
            r = turn[key]
            print(f"sessions: {rows.index(r) + 1}. «{r['title']}» " + (f"({r['id']}) — {what}" if r.get("id") else
                  f"— сессии нет: открыть в ход пользователя, set <строка> <id>, затем {what}"))
        print(f"sessions: «{check['title']}» ({check['id']}) ждёт; после закрытия разработки — «ИСПРАВЛЕНИЯ ВНЕСЕНЫ · "
              "коммиты: <от>..<до> · перепроверь»")
    elif cmd == "parent" and len(rest) == 1:
        write(path, version, rest[0], rows)
        print(f"sessions: родительская сессия — {rest[0]}")
    elif cmd == "show":
        if not rows:
            sys.exit(f"sessions: списка нет ({path.relative_to(root)}) — составьте: subsessions.py … plan <этапы>")
        print(f"Родительская сессия: {parent or '—'}")
        show(rows)
    elif cmd == "whoami" and len(rest) == 1:
        bare = lambda s: (s or "").strip().strip("`").removeprefix("local_").lower()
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
    elif cmd == "closing" and rest and rest[0] in STAGES:
        closing(root, rest[0], " ".join(rest[1:]) or "—", flags)
    else:
        sys.exit(__doc__)


def closing(root: Path, key: str, nxt: str, flags: set[str]) -> None:
    """The close report, only after the handover check and the stage's leftovers."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True).stdout.strip()
    work = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir") or root / ".git") / "pipeline-work"
    digest, report = work / f"handover-{key}.md", work / f"handover-{key}-report.md"
    word = STAGES[key][0]
    if "--no-transcript" in flags:
        check = "проверка передачи: пропущена — переписка сессии не найдена (sessions.py mine)"
    elif not digest.exists():
        sys.exit(f"sessions: не закрываю «{word}» — проверки передачи не было (нет {digest}): "
                 "pipeline → references/handover-check.md, шаг 1")
    elif "--nothing-asked" in flags:
        check = "проверка передачи: не нужна — пользователю вопросов не было"
    elif not report.exists():
        sys.exit(f"sessions: не закрываю «{word}» — нет отчёта проверки передачи ({report}): сохраните ответ "
                 "handover-checker туда (pipeline → references/handover-check.md, шаги 2–3)")
    else:
        text = report.read_text(encoding="utf-8", errors="replace")
        if re.search(r"STATUS\W+MISSING", text):   # «STATUS: MISSING», «**STATUS** MISSING» say the same
            last = int(git("log", "-1", "--format=%ct") or 0)
            if last < int(report.stat().st_mtime):
                sys.exit(f"sessions: не закрываю «{word}» — проверка передачи нашла незаписанное, а коммита после неё "
                         "нет: запишите решения в документы, закоммитьте и запустите снова")
            check = "проверка передачи: недостающее записано"
        elif re.search(r"STATUS\W+ALL ON DISK", text):
            check = "проверка передачи: всё на диске"
        else:
            sys.exit(f"sessions: не закрываю «{word}» — в {report} нет строки «STATUS ALL ON DISK» или «STATUS MISSING»")
    left = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "leftovers.py"), str(root)],
                          capture_output=True, text=True)
    lines = [l for l in left.stdout.splitlines() if l.strip()]
    keep = next((f.split("=", 1)[1] for f in flags if f.startswith("--keep=")), "")
    if left.returncode and not keep:
        sys.exit("sessions: не закрываю — этап оставил за собой:\n" + "\n".join(lines)
                 + "\nуберите своё и запустите снова, или --keep=<почему остаётся>")
    stands = lines[-1] if lines else "стенды: не проверены"
    if left.returncode:
        stands = f"{stands} — остаётся: {keep}"
    tail = nxt if re.match(r"(ждёт|остановиться)", nxt) else f"дальше: {nxt}"
    print(f"ЭТАП {word} ЗАКРЫТ · {tail} · {check} · {stands}")


if __name__ == "__main__":
    main()
