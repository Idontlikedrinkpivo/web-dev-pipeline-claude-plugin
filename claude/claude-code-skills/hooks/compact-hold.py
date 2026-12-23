#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dev-pipeline: PreCompact — automatic compaction waits for a boundary between units in the session that runs `work`,
and every compaction in a pipeline project is told what its summary must keep.

Why: auto-compaction fires at any moment. In the ai-initiatives 2.3.0 run (2026-11-17/18) six of eight compactions of
the development session fell in the middle of a unit — an executor out, a review round open, fixes at the executor —
and the session only came through because it wrote every step into resume.md. A session cannot compact itself, a
parent's «/compact» arrives as plain text, and a parent's clear_session was refused by the auto-mode classifier, so
the plugin's own hand-over never worked there; the session stopped at «готово к /compact» and waited for the user.
Claude Code skips a proactive auto-compaction a PreCompact hook blocks and the conversation goes on uncompacted, so
holding it until the unit is committed puts the compaction where nothing is in flight.

How (trigger `auto` only — a `/compact` the user typed always runs):
- the session ran `work`: its transcript loaded the work skill;
- a unit is in flight: the newest `documentation/plans/<version>/progress.md` has a row whose status is none of
  «⏳ ждёт», «✅ готово», «⛔ остановлено», «⏭ пропущено» (so «🔄 в работе», «🔍 ревью»);
- the compaction is this session's own: an executor compacts too, and the host names the main session's transcript for
  it. Held by the main session's size, executors grew to 822 thousand tokens. `agent_id` in the input marks an executor;
  whether the host sends it is not documented, so the log line says if it came, and without it the executors' own
  transcripts tell (`executor_compacts`). An executor's compaction is never held: its unit is in flight to its end;
- there is room: the model's window is 1M (Fable, Opus 4.7+, Sonnet 5+, Haiku 5.5+, a `[1m]` id) and
  CLAUDE_CODE_DISABLE_1M_CONTEXT is not set, and the context is under the hold cap — `context_limit` of
  documentation/.dev-pipeline.json (300000 when absent) plus 150000. Past the cap the compaction goes through
  mid-unit and resume.md carries the step (work → run-hygiene.md → Context). On a 200K window nothing is held: a
  blocked compaction there would be the one that recovers from the context-limit error, and the request would fail.
All four → block, with the reason. Otherwise the hook prints what the summary must keep (its stdout becomes the
compaction's instructions). Each decision is one line in plans/<version>/.progress-compact.log (outside git).

    stdin: the PreCompact JSON (transcript_path, trigger, cwd)

Acts only in a repository with a pipeline project (pipeline/scripts/project_scope.py); of several the one whose
progress.md is the newest is the one at work. Never fails on its own error: anything unexpected lets the compaction run.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline" / "scripts"))
from project_scope import active  # noqa: E402

HEADROOM = 150_000
DEFAULT_LIMIT = 300_000
WORK_SKILL = re.compile(r"Base directory for this skill: [^\n\"]*?/work(?:\\n|\n|\s|$)")
MODEL = re.compile(r"claude-(opus|sonnet|haiku)-(\d+)-(\d+)")
AUTO_WINDOW = 400_000    # the host's own window on a 1M model when nothing sets one (it was the whole 1M before 2.1.334)
NEAR = 0.75              # at a compaction a conversation's last answer measured 0.79 of its window or more
LEAST = 100_000          # the smallest window the host takes
FRESH = 600              # seconds: an executor whose transcript is older is not making a request
TAIL = 1_000_000         # bytes of a transcript read from its end
SETTLED = ("⏳", "✅", "⛔", "⏭")   # waiting, done, stopped, skipped — nothing out

KEEP = """This is a dev-pipeline project. Keep in the summary, each with its exact name:
- the stage this session runs, the version, and whether it reports to a parent session (its id);
- the item in hand and its step: the unit (U<n>), its executor and task id if one is out, the review round and its
  open findings, the commit hash if it is committed; the next item;
- every decision the chat settled that no document or commit holds yet, and every rule the user or the parent gave
  this session (no pauses, what needs the user's consent);
- every file path the session works with, verbatim and whole — never shortened to a file name;
- the files that hold the state: documentation/plans/<version>/resume.md, the progress file, the run report.
After the compaction the state is read from those files and git, not from this summary."""


class Talk:
    """One conversation as its transcript shows it: the size of its last answer and whether it is asking the model now."""

    def __init__(self, side: bool) -> None:
        self.side, self.tokens, self.model = side, 0, ""
        self.asks, self.open, self.answer = False, set(), None

    def feed(self, line: str) -> None:
        if '"assistant"' not in line and '"user"' not in line and '"compact_boundary"' not in line:
            return
        try:
            d = json.loads(line)
        except ValueError:
            return
        if not isinstance(d, dict) or bool(d.get("isSidechain")) != self.side:
            return
        if d.get("subtype") == "compact_boundary":   # what was measured before it is gone from the context
            self.tokens = 0
        if d.get("type") not in ("assistant", "user"):
            return
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        parts = [c for c in msg.get("content") or [] if isinstance(c, dict)] if isinstance(msg.get("content"), list) else []
        if d["type"] == "user":
            self.open -= {c.get("tool_use_id") for c in parts}
            self.asks = not self.open   # every call has its result: the next thing is a request to the model
            return
        self.asks = False
        if (msg.get("id") or "") != self.answer:
            self.open, self.answer = set(), msg.get("id") or ""
        self.open |= {c.get("id") for c in parts if c.get("type") == "tool_use"}
        u = msg.get("usage") or {}
        size = sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        if size:
            self.tokens = size
        if str(msg.get("model") or "").startswith("claude"):   # not «<synthetic>», the app's own entries
            self.model = msg["model"]


def read_talk(path: Path, side: bool = False) -> Talk:
    """The transcript by its end, a longer piece when that holds no answer (a picture is one line of megabytes)."""
    with open(path, "rb") as f:
        size = f.seek(0, 2)
        for part in (TAIL, 8 * TAIL):
            talk = Talk(side)
            f.seek(max(0, size - part))
            if size > part:
                f.readline()   # the line cut in two
            for line in f:
                talk.feed(line.decode("utf-8", "replace"))
            if talk.answer is not None or size <= part:
                break
    return talk


def ran_work(path: Path) -> bool:
    with open(path, "rb") as f:
        return any(b"Base directory for this skill" in line and WORK_SKILL.search(line.decode("utf-8", "replace")) for line in f)


def executors(transcript: Path) -> list[Talk]:
    """The session's executors whose transcripts were written just now: <session id>/subagents/ beside its own."""
    out, now = [], time.time()
    for p in (transcript.with_suffix("") / "subagents").rglob("agent-*.jsonl"):
        try:
            if now - p.stat().st_mtime < FRESH:
                out.append(read_talk(p, side=True))
        except Exception:
            pass   # one unreadable transcript does not decide for the rest
    return out


def executor_compacts(main: Talk, others: list[Talk], window: int) -> bool:
    """Whose compaction the host asks about, when it does not say: it names the main session's transcript for both.
    The one being compacted is near the window and about to ask the model. No executor near it — the main session. One
    is near — still the main session if it is near too and is asking just now, else the executor. When both ask at
    once the main session is taken: it asks for seconds and then waits, so the executor's next try finds it idle."""
    if main.tokens < NEAR * LEAST:
        return True   # under any window there can be
    own = lambda t: window if one_million(t.model) else min(window, 200_000)
    return any(t.tokens >= NEAR * own(t) for t in others) and not (main.asks and main.tokens >= NEAR * own(main))


def one_million(model: str) -> bool:
    if os.environ.get("CLAUDE_CODE_DISABLE_1M_CONTEXT"):
        return False
    m = model.lower()
    if "fable" in m or "[1m]" in m:
        return True
    r = MODEL.search(m)
    if not r:
        return False
    family, major, minor = r.group(1), int(r.group(2)), int(r.group(3))
    return {"opus": (major, minor) >= (4, 7), "sonnet": major >= 5,
            "haiku": (major, minor) >= (5, 5)}[family]


def context_limit(project: str) -> int:
    try:
        v = json.loads(Path(project, "documentation", ".dev-pipeline.json").read_text(encoding="utf-8"))
        n = int(v.get("context_limit") or DEFAULT_LIMIT)
        return n if n > 0 else DEFAULT_LIMIT
    except Exception:
        return DEFAULT_LIMIT


def auto_window(project: str, model: str) -> int:
    """The auto-compact window in force, as pipeline/scripts/compact_window.py finds it."""
    try:
        sys.dont_write_bytecode = True
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline" / "scripts"))
        from compact_window import window
        return window(Path(project), model)[0] or AUTO_WINDOW
    except Exception:
        return AUTO_WINDOW


def newest_progress(projects: list[Path]) -> Path | None:
    files = [p for project in projects for p in (project / "documentation/plans").glob("*/progress.md") if p.is_file()]
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


def in_flight(progress: Path) -> list[str]:
    """Units whose status is neither waiting nor done, from every table with a «Статус» column."""
    out: list[str] = []
    col = -1
    for line in progress.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.lstrip().startswith("|"):
            col = -1
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "Статус" in cells:
            col = cells.index("Статус")
            continue
        if col < 0 or col >= len(cells) or set(cells[0]) <= set("-: "):
            continue
        status = cells[col]
        if status and not status.startswith(SETTLED):
            out.append(f"{cells[0]} {status}")
    return out


def log(progress: Path | None, text: str) -> None:
    if progress is None:
        return
    try:
        with open(progress.parent / ".progress-compact.log", "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat(timespec='seconds')} {text}\n")
    except OSError:
        pass


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    projects = active(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd())
    if not projects:
        return
    trigger = data.get("trigger") or ""
    progress = newest_progress(projects)
    t = data.get("transcript_path")
    if trigger == "auto" and t and Path(t).is_file() and progress is not None:
        # agent_id marks an executor; agent_type alone does not: a session started with --agent has one too
        known = bool(data.get("agent_id"))
        main_talk = read_talk(Path(t))
        tokens, model = main_talk.tokens, main_talk.model
        if ran_work(Path(t)):
            units = in_flight(progress)
            what, sign = "; ".join(units), f" · agent_id {'yes' if known else 'no'}"
            project = str(progress.parents[3])
            cap = context_limit(project) + HEADROOM
            executor = known or (bool(units) and executor_compacts(main_talk, executors(Path(t)), auto_window(project, model)))
            if units and one_million(model) and tokens < cap and not executor:
                reason = (f"dev-pipeline: compaction held until {', '.join(units)} is committed — work compacts "
                          f"between units (context {tokens // 1000}k, held up to {cap // 1000}k).")
                log(progress, f"held {tokens} {what}{sign}")
                print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
                return
            why = "" if not units else " (an executor's, not this session's)" if executor else \
                " (window not 1M)" if not one_million(model) else f" (above cap {cap // 1000}k)"
            log(progress, f"passed {tokens} {what or 'between units'}{why}{sign}")
    elif progress is not None:
        log(progress, f"{trigger or 'unknown'} compaction")
    print(KEEP)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
