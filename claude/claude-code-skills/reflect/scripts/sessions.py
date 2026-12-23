#!/usr/bin/env python3
"""Find this project's Claude Code sessions and boil each down to a readable digest for `reflect`.

usage:
  sessions.py list   <project-dir> [--since YYYY-MM-DD[THH:MM]] [--also <old-project-dir> ...]
                     one line per main session: path, start, end, size; a session copied
                     under several project folders is listed once, and a session whose typed
                     messages all reappear, in order, at the start of a longer one (it was
                     resumed into a new file) is marked «# повтор <id>» and skipped; one a parent cleared at a
                     hand-over and restarted (it opens with the waiting prompt and «продолжи с <item>») stays listed,
                     marked «# продолжение «<title>» после передачи · продолжает <id>»
  sessions.py digest <session.jsonl> <out.md> [--since …]  the session as a short chronological digest (from --since on):
                     the person's messages, the replies, skills and agents run, and the nested-session flow — the
                     card a parent opened it with, messages between sessions, sessions opened, renamed, archived,
                     and the hand-over chain: ПЕРЕДАН, ОЧИСТКА (approved | refused), ПРОДОЛЖЕНИЕ, ПРОДОЛЖАЙ ЗДЕСЬ —
                     where there is one, the digest opens with what these lines mean and what to look for in them
  sessions.py window <project-dir> [--version <v>]
                     the --since every other command takes: when the iteration was opened (project_memory.py → opened:
                     the recorded time, else the author's date of its first commit; neither — exit 1, ask the user), or
                     later — where this version's parts in ~/.claude/dev-pipeline-feedback/<project>-<number>.md (kept) stop following
                     one another (covered): a gap between two parts is read, a moment already read is not. UTC, as the
                     logs and the «Прочитано» line keep time. The version: --version, else the
                     iteration branch, else the newest plans/ folder without summary.md; then «часть: <n>» — this
                     iteration's sections already in that file plus one, the number the new section takes; and «разбор
                     плагина: да | нет» — whether the plugin's faults are looked for here unasked (the plugin's author), with the
                     reason, and a line when the question about it is still to be put
  sessions.py mine   <project-dir> <own session id | title> <out.md> [--since YYYY-MM-DD[THH:MM]]
                     a nested session's digest of its own conversation, for the check before its stage closes
                     (pipeline → references/handover-check.md): by its id — $CLAUDE_CODE_SESSION_ID, the name of its
                     transcript — or, without one, the newest session its waiting prompt calls by exactly this title
                     («1.0.0 · 02 SRS» is not «1.0.0 · 02 SRS: правки»). --since — a stage closed again: from then on.
                     The digest's first line, «# сессия <id>», says whose it is. Its messages are whole: the check looks for
                     decisions, and most messages between sessions are longer than the few hundred characters `digest` shows
  sessions.py errors <project-dir> <out.md> [--since YYYY-MM-DD[THH:MM]] [--also <old-project-dir> ...]
                     the failed tool calls of the main sessions AND of every agent they ran
                     (<session>/subagents/), grouped by kind and shape, most repeated first

The transcripts live in ~/.claude/projects/<project dir with every non-alphanumeric character as '-'>/. A path
whose name runs past 200 characters is cut there and gets a short hash (-Users-…-run-1--4izqz2), and a session
started in a worktree of the repository (the desktop app's, `git worktree add`, a folder nested in the project)
sits under the worktree's own path. So the folders read are: the project's own name, its shortened-and-hashed
form, the names of the repository's worktrees (`git worktree list`) and of folders nested in the project — each
session of a candidate kept only when the `cwd` it recorded is the project, one of those worktrees, or a folder
inside them. Only this project's sessions are read — never another project's. `digest` skips subagent transcripts
(in <session>/subagents/): the main session already shows what each dispatch returned. `errors` reads them: an agent
that fixed its own failed command says nothing about it to the session, and a wrong flag or path a skill gave shows
up only there. It reads no model; its digest goes to one session-reviewer.
"""
from __future__ import annotations
import json, os, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline" / "scripts"))
from project_memory import ask_standing, covered, kept, no_place, not_author, of, opened, reports, sections  # noqa: E402

HOME = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
MAX_NAME = 200  # a longer folder name is cut here and gets "-<hash>"


def sanitized(path: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(path))


def project_dir(cwd: str) -> Path:
    return HOME / "projects" / sanitized(cwd)


def worktrees(cwd: str) -> list:
    """The repository's working trees (the main one and every linked one), absolute paths."""
    try:
        out = subprocess.run(["git", "-C", cwd, "worktree", "list", "--porcelain"], capture_output=True, text=True,
                             timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [l[len("worktree "):] for l in out.splitlines() if l.startswith("worktree ")]


def recorded_cwd(path: Path) -> str:
    """The working folder the session recorded (its first «cwd» field), or ""."""
    try:
        with open(path, errors="ignore") as fh:
            for i, line in enumerate(fh):
                m = re.search(r'"cwd":"((?:[^"\\]|\\.)*)"', line)
                if m:
                    return json.loads('"' + m.group(1) + '"')
                if i > 200:
                    break
    except OSError:
        pass
    return ""


def session_dirs(cwd: str, also: list) -> tuple:
    """(folders to read, the roots a session's recorded cwd must sit in)."""
    roots = [os.path.abspath(p) for p in [cwd] + also]
    trees = worktrees(cwd)
    if trees:  # the project may be a folder inside the repository: the same folder inside each worktree
        rel = os.path.relpath(os.path.realpath(cwd), os.path.realpath(trees[0]))
        if not rel.startswith(".."):
            for w in trees:
                r = os.path.abspath(os.path.join(w, rel))
                if r not in roots:
                    roots.append(r)
    names = {sanitized(r) for r in roots}
    base = HOME / "projects"
    found = []
    for d in sorted(base.iterdir()) if base.is_dir() else []:
        if not d.is_dir():
            continue
        n = d.name
        for s in names:
            if (n == s or n.startswith(s + "-")  # the folder itself, or one nested in it (s + "-" + rest)
                    or (len(s) > MAX_NAME and n[:MAX_NAME] == s[:MAX_NAME])):  # shortened with a hash
                found.append(d)
                break
    return found, roots


def ours(path: Path, roots: list) -> bool:
    c = recorded_cwd(path)
    if not c:
        return False
    c = os.path.abspath(c)
    return any(c == r or c.startswith(r.rstrip(os.sep) + os.sep) for r in roots)


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def span(path: Path) -> tuple[str, str]:
    first = last = ""
    with open(path, errors="ignore") as fh:
        for line in fh:
            m = re.search(r'"timestamp":"([0-9T:.\-]+)Z?"', line)
            if m:
                first = first or m.group(1)
                last = m.group(1)
    return first[:16], last[:16]


def typed(path: Path) -> list[tuple]:
    """The human messages with their times: a resumed session's new file copies both, two nested sessions that open with
    the same prompt share neither."""
    out = []
    for line in open(path, errors="ignore"):
        if '"kind":"human"' not in line:
            continue
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        txt = text_of(d.get("message", {}).get("content")).strip()
        if txt:
            out.append((d.get("timestamp"), txt))
    return out


def in_window(cwd: str, since: str | None, also: list[str]) -> list[tuple]:
    """(path, start, end, typed messages, the longer session it is only the start of | None) of every main session."""
    dirs, roots = session_dirs(cwd, also)
    if not dirs:
        print(f"no sessions: {project_dir(cwd)}", file=sys.stderr)
        sys.exit(1)
    exact = {sanitized(r) for r in roots if len(sanitized(r)) <= MAX_NAME}
    seen: dict[str, Path] = {}
    for d in dirs:
        for p in d.glob("*.jsonl"):
            if d.name not in exact and not ours(p, roots):  # a prefix match is confirmed by the recorded cwd
                continue
            if p.stem not in seen or p.stat().st_size > seen[p.stem].stat().st_size:
                seen[p.stem] = p
    rows = []
    for p in sorted(seen.values(), key=lambda p: p.stat().st_mtime):
        a, b = span(p)
        if since and b and b[:len(since)] < since:  # a date, or a date and time (2026-10-09T12:10)
            continue
        rows.append((p, a, b, typed(p)))
    return [(p, a, b, msgs, next((q for q, _, _, m in rows if q != p and msgs and len(m) > len(msgs) and m[:len(msgs)] == msgs), None))
            for p, a, b, msgs in rows]


def cmd_list(cwd: str, since: str | None, also: list[str]) -> None:
    rows = in_window(cwd, since, also)
    for p, a, b, _, dup in rows:
        if dup:
            print(f"# повтор {dup.stem[:8]}: {p}")
            continue
        note = ""
        title = continuation_of(p)
        if title:  # a session cleared at a hand-over: the reviewer reads both transcripts as one stage
            prev = max(((qa, q) for q, qa, *_ in rows if q != p and qa <= a and opened_as(q) == title),
                       default=(None, None))[1]
            note = f"\t# продолжение «{title}» после передачи" + (f" · продолжает {prev.stem[:8]}" if prev else "")
        print(f"{p}\t{a}\t{b}\t{p.stat().st_size // 1024} KB{note}")


def cmd_mine(cwd: str, own: str, out: str, since: str | None = None) -> None:
    dirs, roots = session_dirs(cwd, [])
    exact = {sanitized(r) for r in roots if len(sanitized(r)) <= MAX_NAME}
    found = [p for d in dirs for p in d.glob("*.jsonl") if d.name in exact or ours(p, roots)]
    title = own.strip(" «»")
    if title and title == os.environ.get("CLAUDE_CODE_SESSION_ID"):   # this very chat, whatever folder it was opened in
        found += (HOME / "projects").glob(f"*/{title}.jsonl")
    mine = [p for p in found if p.stem == title] or [p for p in found if title and opened_as(p) == title]
    if not mine:
        print(f"no session of {cwd} is «{own}»: give $CLAUDE_CODE_SESSION_ID, or the whole title from the first message",
              file=sys.stderr)
        sys.exit(1)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    log = max(mine, key=lambda p: p.stat().st_mtime)
    cmd_digest(str(log), out, since, whole=True)
    Path(out).write_text(f"# сессия {log.stem}\n" + Path(out).read_text())   # subsessions.py closing refuses another chat's digest


CROSS = re.compile(r'<cross-session-message[^>]*?from-name="([^"]*)"[^>]*>(.*?)(?:</cross-session-message>|$)', re.S)
SESSION_TOOLS = {"SendMessage": "TO SESSION", "mcp__ccd_session_mgmt__send_message": "TO SESSION",
                 "mcp__ccd_session__start_session": "OPENS SESSION", "mcp__ccd_session_mgmt__set_session_title": "RENAMES",
                 "mcp__ccd_session_mgmt__archive_session": "ARCHIVES", "mcp__ccd_session_mgmt__stop_session": "STOPS",
                 "mcp__ccd_session_mgmt__set_session_effort": "SETS EFFORT"}
# The context hand-over (pipeline → references/parent-session.md → What comes back): the stage's «ПЕРЕДАН», the
# parent's clear of that same session — a new transcript file for it — then its waiting prompt with «начинай: продолжи
# с <item>», or «продолжай здесь с <item>» when the clear was refused. Shown as their own lines, so the reviewer sees
# the chain and where it broke instead of ordinary messages between sessions.
CLEAR_TOOL = "mcp__ccd_session_mgmt__clear_session"
PASSED_RX = re.compile(r"ПЕРЕДАН\s*·")
HERE_RX = re.compile(r"продолжай здесь с ([^;,\s«»]+)", re.I)
CONT_RX = re.compile(r"продолжи с (?!<)([^;,\s«»]+)")   # not the prompt's own «продолжи с <пункт>»
WAIT_RX = re.compile(r"Ты — подсессия «([^»]+)»")
OPENER = "Background (from the session that started this one)"
# a refusal in the clear's own answer; not «cannot» or «failed», which an approved answer may carry in passing
REFUSED_RX = re.compile(r"declin|refus|denied|reject|not allowed|отклон|отказ", re.I)


def continuation_of(path: Path) -> str:
    """The title of the stage this transcript continues after a hand-over, or "": its first user message is a
    waiting prompt sent by another session (not the card a session was opened with) and an early one says
    «продолжи с <item>»."""
    title, n = "", 0
    for line in open(path, errors="ignore"):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if d.get("type") != "user":
            continue
        txt = text_of(d.get("message", {}).get("content")).strip()
        if not txt:
            continue
        n += 1
        if n == 1:
            m = WAIT_RX.search(txt)
            if not m or txt.startswith(OPENER):
                return ""
            title = m.group(1)
        if CONT_RX.search(txt):
            return title
        if n >= 3:
            return ""
    return ""


def opened_as(path: Path) -> str:
    """The title in the waiting prompt a transcript opens with, or ""."""
    for n, line in enumerate(open(path, errors="ignore")):
        if n > 60:
            break
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        m = WAIT_RX.search(text_of(d.get("message", {}).get("content"))) if d.get("type") == "user" else None
        if m:
            return m.group(1)
    return ""


WHOLE = 20_000   # characters of one message in `mine`: a longer one is a pasted file or log
CUT = "…[обрезано: ещё "


def cut(text: str, limit: int, whole: bool = False) -> str:
    """The message up to its limit, and never silently: a checker took a cut task for the whole one and passed the stage.
    A whole message runs over many lines, and none of them may look like the start of another row."""
    limit = WHOLE if whole else limit
    shown = text if len(text) <= limit else f"{text[:limit]} {CUT}{len(text) - limit} знаков]"
    return shown.replace("\n", "\n  ") if whole else shown


def session_line(name: str, inp: dict, whole: bool = False) -> str:
    """A session tool call in one line: whom it addresses and what — the nested-session flow
    (pipeline → references/parent-session.md) the reviewer checks."""
    to = inp.get("to") or inp.get("session_id") or ""
    msg = str(inp.get("message", "") or "")
    if name.endswith("start_session"):
        what = f"«{inp.get('title', '')}» ({inp.get('initiation', '')}, model {inp.get('model', 'default')})"
    elif name.endswith("set_session_title"):
        what = f"{to} → «{inp.get('title', '')}»"
    elif name.endswith("set_session_effort"):
        what = f"{to} → {inp.get('effort', '')}"
    elif PASSED_RX.search(msg):
        return f"ПЕРЕДАН → {to}: {cut(msg, 500, whole)}"
    elif HERE_RX.search(msg):
        return f"ПРОДОЛЖАЙ ЗДЕСЬ → {to}: {cut(msg, 500, whole) if whole else HERE_RX.search(msg).group(1)}"
    else:
        what = f"{to}: {cut(msg, 500, whole)}" if msg else str(to)
    return f"{SESSION_TOOLS[name]}: {what}"


# only a run of an older plugin, or a fault of today's, has these lines: explained in the digest that holds them, not to every reviewer
CHAIN_RX = re.compile(r"\[[^\]]*\] (?:ПЕРЕДАН [→←]|ОЧИСТКА |ПРОДОЛЖЕНИЕ после передачи|ПРОДОЛЖАЙ ЗДЕСЬ)")
CHAIN_SAID = """# Передача этапа между сессиями: в этом дайджесте есть её строки
# ПЕРЕДАН → / ← — этап отчитался, что передаёт работу; ОЧИСТКА <id>: approved | refused — родительская сессия очистила его чат;
# ПРОДОЛЖЕНИЕ после передачи — очищенный чат начал заново; ПРОДОЛЖАЙ ЗДЕСЬ — в очистке отказано, чат идёт дальше.
# Так работал плагин до 1.2.293; теперь передача из-за контекста — сбой. Искать: ПЕРЕДАН, после которого нет ни ОЧИСТКИ, ни
# ПРОДОЛЖАЙ ЗДЕСЬ; продолжение, которое сделало заново уже закоммиченную задачу; правило, потерянное после передачи.
"""


def cmd_digest(src: str, out: str, since: str | None = None, whole: bool = False) -> None:
    rows: list[str] = []
    opened = False   # a nested session's first message is its card from the parent, not typed by the person
    first = None     # the first user message seen: a waiting prompt from another session marks a continuation
    cont = False     # a continuation whose «продолжи с <item>» is not shown yet
    clears: dict = {}  # clear_session call id → its row, filled in when its result comes
    since = since.replace("T", " ") if since else None
    for line in open(src, errors="ignore"):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        ts = (d.get("timestamp") or "")[:16].replace("T", " ")
        t = d.get("type")
        content = d.get("message", {}).get("content")
        if t == "attachment" and (d.get("attachment") or {}).get("type") == "queued_command":   # written while a turn ran
            t, d = "user", d["attachment"]
            content = d.get("prompt")
        if t == "user" and first is None and text_of(content).strip():
            first = text_of(content).strip()
            peer = isinstance(d.get("origin"), dict) and d["origin"].get("kind") == "peer"
            cont = peer and bool(WAIT_RX.search(first))
        if since and ts and ts < since:  # a part of the session an earlier reflect section already read
            continue
        if t == "user":
            origin = d.get("origin") if isinstance(d.get("origin"), dict) else {}
            txt = text_of(content).strip()
            for b in content if isinstance(content, list) else []:
                if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("tool_use_id") in clears:
                    i, cts, sid = clears.pop(b["tool_use_id"])
                    res = b.get("content")
                    res = " ".join(x.get("text", "") for x in res if isinstance(x, dict)) if isinstance(res, list) \
                        else str(res or "")
                    why = re.sub(r"\s+", " ", re.sub(r"</?tool_use_error>", "", res)).strip()[:200]
                    ok = not b.get("is_error") and not REFUSED_RX.search(why)
                    rows[i] = f"[{cts}] ОЧИСТКА {sid}: " + ("approved" if ok else f"refused: {why}")
            if origin.get("kind") == "peer":   # another session wrote: the parent's «начинай», a stage's report
                m = CROSS.search(txt)
                if m:
                    name, body = m.group(1), m.group(2).strip()
                    if PASSED_RX.search(body):
                        rows.append(f"[{ts}] ПЕРЕДАН ← «{name}»: {cut(body, 500, whole)}")
                    elif HERE_RX.search(body):
                        rows.append(f"[{ts}] ПРОДОЛЖАЙ ЗДЕСЬ: {HERE_RX.search(body).group(1)} (от «{name}»)" + (f": {cut(body, 700, whole)}" if whole else ""))
                    else:
                        rows.append(f"[{ts}] FROM SESSION «{name}»: {cut(body, 700, whole)}")
                    if cont and CONT_RX.search(body):
                        rows.append(f"[{ts}] ПРОДОЛЖЕНИЕ после передачи: {CONT_RX.search(body).group(1)}")
                        cont = False
                continue
            if origin.get("kind") != "human":
                if not opened and txt.startswith("Background (from the session that started this one)"):
                    rows.append(f"[{ts}] OPENED BY SESSION: {cut(txt, 1200, whole)}")
                    opened = True
                continue
            if txt:
                rows.append(f"[{ts}] USER: {cut(txt, 2000, whole)}")
        elif t == "assistant":
            for b in d.get("message", {}).get("content") or []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text" and b.get("text", "").strip():
                    rows.append(f"[{ts}] CLAUDE: {cut(b['text'].strip(), 700, whole)}")
                elif b.get("type") == "tool_use":
                    name, inp = b.get("name"), b.get("input") or {}
                    if name == "Skill":
                        rows.append(f"[{ts}] SKILL: {inp.get('skill')} {str(inp.get('args', ''))[:120]}")
                    elif name == "Agent":
                        rows.append(f"[{ts}] AGENT: {inp.get('subagent_type', 'general')} — {str(inp.get('description', ''))[:120]}")
                    elif name in SESSION_TOOLS:
                        rows.append(f"[{ts}] {session_line(name, inp, whole)}")
                    elif name == CLEAR_TOOL:
                        sid = inp.get("session_id") or inp.get("to") or ""
                        clears[b.get("id")] = (len(rows), ts, sid)
                        rows.append(f"[{ts}] ОЧИСТКА {sid}: результата нет")
        elif t == "system" and d.get("subtype") == "compact_boundary":
            rows.append(f"[{ts}] === CONTEXT COMPACTED ===")
    head = CHAIN_SAID if any(CHAIN_RX.match(x) for x in rows) else ""
    if any(CUT in x for x in rows):
        head += f"# «{CUT}<n> знаков]» — сообщение длиннее; остаток ищите по времени строки в переписке: {src}\n"
    Path(out).write_text(head + "\n".join(rows) + "\n")
    print(f"{out}: {len(rows)} entries")


KIND_RX = [  # (kind, pattern over the error text) — first match wins
    ("отказ в правах", r"permission|denied|not allowed|doesn't want to proceed|was rejected|requires approval"),
    ("правка не нашла текст", r"string to replace not found|found \d+ matches|has not been read|modified since"),
    ("нет файла или папки", r"no such file|not found|does not exist|cannot find|ENOENT|ModuleNotFoundError"),
    ("неверный флаг или аргумент", r"unknown (option|flag|argument)|unrecognized|invalid (option|argument)|usage:"),
    ("сеть или таймаут", r"timed? ?out|ETIMEDOUT|ECONNREFUSED|could not resolve|network|503|502"),
]
PROJECT_CHECK = re.compile(r"\b(test|vitest|jest|pytest|playwright|tsc|typecheck|lint|eslint|ruff|mypy|knip|"
                           r"stryker|mutmut|jscpd|depcruise|dependency-cruiser)\b")


def shape(s: str) -> str:
    """The same failure with other numbers, paths and ids is one shape."""
    s = re.sub(r"/[^\s'\"`]+", "<путь>", s)
    s = re.sub(r"\b[0-9a-f]{7,40}\b", "<id>", s)
    s = re.sub(r"\d+", "N", s)
    return re.sub(r"\s+", " ", s).strip()[:140]


def failures(path: Path, who: str, since: str | None) -> list:
    """(who, skill in use, tool, command or target, error text, timestamp) for each failed tool call of one log."""
    calls, out, skill = {}, [], ""
    for line in open(path, errors="ignore"):
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            continue
        ts = (o.get("timestamp") or "")[:16]
        if since and ts and ts < since:
            continue
        content = (o.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                inp = b.get("input") or {}
                name = b.get("name", "")
                if name == "Skill":
                    skill = str(inp.get("skill", "")).replace("dev-pipeline:", "")
                target = str(inp.get("command") or inp.get("file_path") or inp.get("skill") or inp.get("url")
                             or inp.get("pattern") or json.dumps(inp, ensure_ascii=False))[:300]
                m = re.search(r"(?:skills|claude-code-skills|dev-pipeline/[\d.]+)/([a-z0-9-]+)/(?:SKILL\.md|references/|scripts/)",
                              target)
                if m and name in ("Read", "Bash"):
                    skill = m.group(1)
                calls[b.get("id")] = (name, target, skill)
            elif b.get("type") == "tool_result" and b.get("is_error"):
                name, target, sk = calls.get(b.get("tool_use_id"), ("?", "", skill))
                err = b.get("content")
                if isinstance(err, list):
                    err = " ".join(x.get("text", "") for x in err if isinstance(x, dict))
                err = re.sub(r"</?tool_use_error>", "", str(err or "")).strip()
                out.append((who, sk, name, target, err, ts))
    return out


def cmd_errors(cwd: str, out: str, since: str | None, also: list) -> None:
    dirs, roots = session_dirs(cwd, also)
    exact = {sanitized(r) for r in roots if len(sanitized(r)) <= MAX_NAME}
    mains = [p for d in dirs for p in d.glob("*.jsonl") if d.name in exact or ours(p, roots)]
    rows = []
    for p in mains:
        rows += failures(p, "сессия", since)
        for log in sorted((p.parent / p.stem / "subagents").glob("agent-*.jsonl")):
            try:
                kind = json.loads(log.with_suffix(".meta.json").read_text()).get("agentType") or "агент"
            except (OSError, ValueError):
                kind = "агент"
            rows += failures(log, kind, since)
    groups: dict = {}
    for who, sk, tool, target, err, ts in rows:
        first = next((l for l in err.splitlines() if l.strip() and not l.startswith("Exit code")), err[:100])
        kind = next((k for k, rx in KIND_RX if re.search(rx, err, re.I)), "ошибка команды")
        if tool == "Bash" and kind == "ошибка команды" and PROJECT_CHECK.search(target):
            kind = "проверка проекта (скорее код, чем плагин)"
        head = " ".join(target.split()[:2]) if tool == "Bash" else tool
        key = (kind, tool, shape(head), shape(first))
        g = groups.setdefault(key, {"n": 0, "who": set(), "skills": set(), "ex": (target, err, ts), "ts": ts})
        g["n"] += 1
        g["who"].add(who)
        if sk:
            g["skills"].add(sk)
    order = sorted(groups.items(), key=lambda kv: (kv[0][0].startswith("проверка проекта"), -kv[1]["n"]))
    lines = [f"# Ошибки вызовов · {Path(cwd).name}" + (f" · с {since}" if since else ""), "",
             f"Вызовов с ошибкой: {len(rows)} · групп: {len(groups)} · журналов: сессии {len(mains)} и их агенты. "
             "Группа — одна и та же ошибка с другими числами и путями; «проверка проекта» — упавшие тесты и "
             "линтеры, обычно дело кода, а не плагина.", ""]
    for (kind, tool, head, first), g in order[:80]:
        target, err, ts = g["ex"]
        lines += [f"## ×{g['n']} · {kind} · {tool}",
                  f"- кто: {', '.join(sorted(g['who']))}" + (f" · скилл: {', '.join(sorted(g['skills']))}" if g["skills"] else ""),
                  f"- пример ({ts.replace('T', ' ')}): `{target[:240]}`",
                  "- ошибка: " + re.sub(r"\s+", " ", err)[:400], ""]
    if len(order) > 80:
        lines.append(f"… и ещё {len(order) - 80} групп по одному-двум случаям.")
    Path(out).write_text("\n".join(lines) + "\n")
    print(f"{out}: {len(rows)} failed calls in {len(groups)} groups")


def git_out(cwd: str, *args: str) -> str:
    try:
        r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def cmd_window(cwd: str, version: str | None) -> None:
    project = of(cwd)
    plans = project / "documentation" / "plans"
    m = re.fullmatch(r"iteration/(\d+\.\d+\.\d+)", git_out(cwd, "rev-parse", "--abbrev-ref", "HEAD"))
    if not version and m:
        version = m.group(1)
    if not version and plans.is_dir():
        vs = sorted((p for p in plans.iterdir() if p.is_dir() and re.fullmatch(r"\d+\.\d+\.\d+", p.name)
                     and not (p / "summary.md").exists()), key=lambda p: tuple(int(x) for x in p.name.split(".")))
        version = vs[-1].name if vs else None
    start, why = opened(project, version)
    if not start:
        print("window: не видно, когда открыта версия: ни записи, ни её коммитов — спросите пользователя, с какой даты читать")
        sys.exit(1)
    feedback = kept(reports(), project, ".md", write=True, also=version or "")
    text = feedback.read_text(encoding="utf-8", errors="replace") if feedback.exists() else ""
    done = sections(text, version)   # «### Дополнение» lines are not sections, one without «часть» counts as one
    until, gap = covered(text, version, start)
    if gap:
        start, why = until, f"с этого места до {gap} UTC переписку никто не разбирал (пропуск между частями в {feedback})"
    elif until > start:
        start, why = until, f"до этого места уже прочитано ({feedback})"
    print(f"window: итерация {version} · с {start} UTC — {why}")
    print(f"--since {start.replace(' ', 'T')}")
    print(f"часть: {len(done) + 1}")   # the number this section takes (reflect → The section → Its heading)
    no = not_author(project)
    print(f"разбор плагина: нет — {no}; по просьбе — отчёт: {feedback}" if no else f"разбор плагина: да — отчёт: {feedback}")
    if place := no_place(project):
        print(f"отчёт сюда не писать: {place} — спросите пользователя, куда его положить вне проекта")
    if ask_standing(project):
        print("прежние отчёты есть, а о постоянном разборе не спрашивали — задать этот вопрос один раз (reflect → The standing review)")


if __name__ == "__main__":
    since = dict(zip(sys.argv, sys.argv[1:])).get("--since")
    if "--since" in sys.argv and not since:
        sys.exit("sessions: --since без значения — дата или время, как 2026-01-02T10:00")
    if len(sys.argv) >= 3 and sys.argv[1] == "list":
        also = [sys.argv[i + 1] for i, x in enumerate(sys.argv) if x == "--also"]
        cmd_list(sys.argv[2], since, also)
    elif len(sys.argv) >= 4 and sys.argv[1] == "digest":
        cmd_digest(sys.argv[2], sys.argv[3], since)
    elif len(sys.argv) >= 5 and sys.argv[1] == "mine":
        cmd_mine(sys.argv[2], sys.argv[3], sys.argv[4], since)
    elif len(sys.argv) >= 3 and sys.argv[1] == "window":
        cmd_window(sys.argv[2], sys.argv[sys.argv.index("--version") + 1] if "--version" in sys.argv else None)
    elif len(sys.argv) >= 4 and sys.argv[1] == "errors":
        also = [sys.argv[i + 1] for i, x in enumerate(sys.argv) if x == "--also"]
        cmd_errors(sys.argv[2], sys.argv[3], since, also)
    else:
        print(__doc__)
        sys.exit(2)
