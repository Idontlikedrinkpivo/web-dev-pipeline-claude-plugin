"""How big this session's context is now — the last model call recorded in its own transcript.

    python3 context_size.py <project-dir> [--limit <tokens>] [--next high|mid|low|<tokens>] [--session <id>]

Prints one line: the context of the session's last call, in tokens, and whether it is over the limit («за порогом»).
A measure only, for a person or a reflect question: since 1.2.293 no stage hands over on it — the host compacts the
session, and the plugin's PreCompact hook holds that until the unit in flight is committed (pipeline →
references/context.md → Compaction). The session is the one the command runs in: CLAUDE_CODE_SESSION_ID, which is also
the name of its transcript file (a subagent gets its main session's). Another session is measured only when named with
--session <id>. No id, no transcript of this project under that name, or no model call since the last compaction —
«контекст: неизвестно», exit 0: a neighbouring session's size is never printed instead, it would pass for this one's.
Limit: --limit, else the integer `context_limit` in <project-dir>/documentation/.dev-pipeline.json, else 300000.
The context: input + cache read + cache write of the last assistant message. Exit 2 over the limit is a mark only:
nothing is to be done on it.
--next adds what an item usually takes (a High unit 120 thousand, a Mid 70, a Low 35, or a number) and exits 2 when
the context and it pass the limit. In Claude Desktop the app's own `mcp__ccd_session_mgmt__get_usage` (session
"self") gives the same with the window.
Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def claude_session(cwd: str, sid: str) -> tuple[bool, int, str]:
    """(this project has a transcript named sid, the context of its last model call or 0 when there is no fresh one,
    that call's time). No other session's transcript is ever read in its place."""
    from sessions import MAX_NAME, ours, sanitized, session_dirs, worktrees
    if not re.fullmatch(r"[\w-]+", sid):
        return False, 0, ""
    dirs, roots = session_dirs(cwd, worktrees(cwd))  # a session opened in the main folder may work in a worktree
    exact = {sanitized(r) for r in roots if len(sanitized(r)) <= MAX_NAME}
    named = [p for d in dirs for p in [d / f"{sid}.jsonl"] if p.is_file() and (d.name in exact or ours(p, roots))]
    if not named:
        return False, 0, ""
    ctx, ts = 0, ""
    with open(max(named, key=lambda x: x.stat().st_mtime), errors="ignore") as fh:
        for line in fh:
            if '"usage"' not in line and '"compact_boundary"' not in line:
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            u = (e.get("message") or {}).get("usage") or {}
            if e.get("type") == "system" and e.get("subtype") == "compact_boundary":
                ctx = 0  # what was measured before a compaction is no longer the session's size
            elif e.get("type") == "assistant" and u:
                total = sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens",
                                                          "cache_creation_input_tokens"))
                if total:  # a failed call is written with a usage of zeros
                    ctx, ts = total, (e.get("timestamp") or "")[:16]
    return True, ctx, ts


def main() -> None:
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    limit, from_project = 300_000, False
    if "--limit" in args:
        limit = int(args[args.index("--limit") + 1])
    else:  # the project's own threshold: it depends on the model's window, which only the project knows
        try:
            v = json.loads((Path(args[0]) / "documentation" / ".dev-pipeline.json").read_text(encoding="utf-8")).get("context_limit")
            if isinstance(v, int) and not isinstance(v, bool) and v > 0:
                limit, from_project = v, True
        except (OSError, ValueError, AttributeError):
            pass
    want = args[args.index("--session") + 1] if "--session" in args and args.index("--session") + 1 < len(args) else ""
    sid = want or os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    nxt = args[args.index("--next") + 1].lower() if "--next" in args and args.index("--next") + 1 < len(args) else ""
    ahead = {"high": 120_000, "mid": 70_000, "low": 35_000}.get(nxt) or (int(nxt) if nxt.isdigit() else 0)
    threshold = f"порог {limit // 1000} тыс." + (" (context_limit проекта)" if from_project else "")
    found, ctx, ts = claude_session(args[0], sid)
    if not ctx:
        why = (f"свежего замера нет: после сжатия или в только что начатой сессии модель ещё не отвечала (сессия {sid[:8]})"
               if found else
               f"переписки сессии {sid} среди сессий этого проекта нет" if sid else
               "номер своей сессии не передан (CLAUDE_CODE_SESSION_ID), другую называют через --session <id>")
        print(f"контекст: неизвестно — {why} · {threshold}" + (f" · следующий пункт ~{ahead // 1000} тыс." if ahead else "")
              + " — без паузы и без вопроса пользователю")
        return
    over = ctx > limit
    early = not over and ahead and ctx + ahead > limit
    print(f"контекст: {ctx // 1000} тыс. токенов (сессия {sid[:8]}, {ts.replace('T', ' ')}) · {threshold}"
          + (" · за порогом" if over else "")
          + (f" · следующий пункт (~{ahead // 1000} тыс.) перейдёт порог" if early else "")
          + (" — без паузы и без вопроса пользователю" if over or early else ""))
    over = over or bool(early)
    sys.exit(2 if over else 0)


if __name__ == "__main__":
    main()
