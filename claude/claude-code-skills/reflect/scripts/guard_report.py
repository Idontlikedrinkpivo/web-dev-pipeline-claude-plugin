#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""What the plugin's command guard (hooks/guard.py) refused in a project, for reflect's «### Отказы хука».

    python3 guard_report.py <project dir> [--since YYYY-MM-DD[THH:MM]]

Reads ~/.claude (or $CLAUDE_CONFIG_DIR)/dev-pipeline-feedback/.guard/<project folder>-<number>.jsonl
(project_memory.kept) — one line per refusal, written by the hook — and prints a block to paste unchanged: the count per rule and, for each rule, up to three distinct
commands it refused, the oldest first. --since is universal time, as in every command of reflect; a line without a zone
was written in this computer's local time. Reflect reads those commands: a refusal of a command that was right is a
finding on the hook (its rule is too wide); a rule that fires again and again in one session is a finding on the skill
that keeps asking for that command. Standard library only.
"""
from __future__ import annotations

import collections
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline" / "scripts"))
import project_memory  # noqa: E402

NAMES = {"commit-sweeps-index": "коммит без путей при чужих файлах в индексе", "commit-chained": "коммит склеен с проверкой", "commit-on-main": "коммит в main во время итерации",
         "merge-before-close": "слияние в main до закрытия итерации",
         "plan-unit-trailer": "Plan-Unit, который git не прочитает", "sed-i": "sed -i в виде для другой системы",
         "progress-from-shell": "файл прогресса из оболочки", "wipe-shared-tree": "stash / reset / clean в общей папке",
         "edit-outside-worktree": "правка основной папки из worktree", "bar-by-hand": "полоса прогресса в Edit руками",
         "container-unlabelled": "контейнер без меток проекта и этапа", "other": "другое"}


def when(text: str, zoneless=None) -> datetime | None:
    """The moment a time stamp names, None when it is none. Without a zone it is in <zoneless>, or local time."""
    try:
        t = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None and zoneless:
        t = t.replace(tzinfo=zoneless)
    return t.astimezone(timezone.utc)


def main() -> None:
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    project = project_memory.of(args[0])
    since = args[args.index("--since") + 1] if "--since" in args[:-1] else ""
    start = when(since, timezone.utc) if since else None
    if since and not start:
        sys.exit(f"guard_report: --since «{since}» — дата или время, как 2026-01-02T10:00")
    rows = []
    f = project_memory.kept(project_memory.reports() / ".guard", project, ".jsonl")
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            at = when(r.get("ts", ""))
            if at and (not start or at >= start):
                rows.append(dict(r, at=at))
    rows.sort(key=lambda r: r["at"])
    print("### Отказы хука")
    print()
    if not rows:
        print(f"Отказов нет{' с ' + since if since else ''}.")
        return
    by = collections.defaultdict(list)
    for r in rows:
        by[r.get("rule", "other")].append(r)
    print(f"Всего: {len(rows)} ({rows[0]['at']:%Y-%m-%d} — {rows[-1]['at']:%Y-%m-%d})")
    print()
    print("| Правило | Отказов | Примеры команд |")
    print("|---|---|---|")
    for rule, rs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        seen, examples = set(), []
        for r in rs:
            w = " ".join(r.get("what", "").split())[:110]
            if w and w not in seen:
                seen.add(w)
                examples.append(f"`{w.replace('|', '¦').replace('`', '')}`")
            if len(examples) == 3:
                break
        print(f"| {NAMES.get(rule, rule)} | {len(rs)} | {'<br>'.join(examples) or '—'} |")


if __name__ == "__main__":
    main()
