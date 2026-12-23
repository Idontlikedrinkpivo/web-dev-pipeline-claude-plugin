#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dev-pipeline: Stop — a turn that changed a progress file ends with the progress line, and the line's link is the
page, never the Markdown.

Why: the rule («After each item … run the script and paste its line»; «the link the user gets is always the page»)
was in the stage skills, in the packet of the nested session and in pipeline → references/progress-keeping.md, and a
live run (Дашборд руководителя 1.2.0, 2026-11-06) still went a whole hand-over without one line: the session edited
progress.md, dispatched, reviewed, and the user had to ask «где файл прогресса?» — and got a link to the .md.

How: the session's own transcript says what this turn did. Since the last message that started the turn (the user's,
a task notification, another session's message), was a progress file written — an Edit/Write/MultiEdit of
documentation/plans/<version>/progress*.md, test-run.md or security-audit.md; a progress_set.py / progress_e2e.py /
progress_link.py call on one; or a shell command that writes such a file or hands it to a script, when it changed on disk
during the turn (a heredoc wrote progress-container-split.md with open(…,'w') and the turn ended with no line —
2026-11-07)? Reading one, or naming it in a text, is neither: another session may have changed it meanwhile. An iteration
already tagged needs no line. Then the last message of the turn must carry a link to the page — a line pasted earlier is
far up the chat by the end: label `progress….html`, address ending in that same name, outside code, where it can be
clicked. And whatever the turn did, that message may not link the .md itself, by its label or its address. Either miss
blocks the stop once, with what to do; a second stop in a row (stop_hook_active) always passes, so the hook can never
trap the session.

    stdin: the Stop JSON (transcript_path, last_assistant_message, stop_hook_active, cwd). Without
    last_assistant_message the last message is the transcript's assistant text after the turn's last tool call.

Acts only in a repository with a pipeline project (pipeline/scripts/project_scope.py); of several each is looked at. Never fails on its own error.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

FILE = r"(?:progress[\w-]*|test-run|security-audit)\.md"
PROGRESS_PATH = re.compile(r"documentation/plans/[^/\s'\"]+/" + FILE + r"$")
PAGE = r"(?:progress[\w-]*|test-run|security-audit)\.html"
# [label](address), the address bare or in <…> around a path with spaces
LINK = re.compile(r"\[([^\]\n]*)\]\(\s*(<[^>\n]*>|[^)\n]*?)\s*\)")
FENCE = re.compile(r"\s*(`{3,}|~{3,})(.*)")
CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
SCRIPTS = re.compile(r"progress_(?:set|e2e|link)\.py")
NAMED = re.compile(r"documentation/plans/([^/\s'\"]+)/(" + FILE + r")")
ARGUMENT = re.compile(r"(?:^|[\s'\"])(?:[^\n'\"]*?documentation/plans/[^/\s'\"]+/)?(" + FILE + r")(?=['\"\s]|$)")
READERS = {"cat", "head", "tail", "sed", "grep", "rg", "egrep", "awk", "ls", "wc", "git", "open", "stat", "diff", "less", "cut",
           "sort", "uniq", "cd", "echo", "printf", "test", "[", "find", "cp", "cmp", "md5", "shasum", "for", "if", "while"}

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline" / "scripts"))
from project_scope import active  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import guard   # its reading of a shell command: heredocs, variables, what a Python body opens for writing
except Exception:   # the hook must live without it
    guard = None


def shell_files(cmd: str) -> tuple[set[str], set[tuple[str, str]]]:
    """(the progress files the plugin's scripts were called on, the (version, file) pairs the command writes or hands to
    a program that may write them)."""
    if guard is None:
        return set(), set()
    bare, bodies = guard.heredocs(cmd)
    opened = guard.shell_vars(bare)
    called: set[str] = set()
    named: set[tuple[str, str]] = set()
    for seg in guard.CHAIN.split(opened(bare)):
        m = SCRIPTS.search(seg)
        if m:
            called.update(ARGUMENT.findall(seg[m.end():]))
            continue
        words = [x for x in seg.split() if not re.match(r"\w+=", x)]
        if words and os.path.basename(words[0].strip("'\"(")) not in READERS and "<<HEREDOC" not in seg:
            named.update(NAMED.findall(seg))
    if guard.writes_progress(bare, bodies):
        named.update(NAMED.findall(opened(cmd)))
    return called, named


def tagged(project: str, version: str) -> bool:
    import subprocess
    try:
        return subprocess.run(["git", "-C", project, "rev-parse", "-q", "--verify", f"refs/tags/v{version}"],
                              capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def turn(transcript: Path) -> list[dict]:
    """The entries after the last message that started a turn: a user entry whose content is text, not tool
    results."""
    entries = []
    for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        content = (d.get("message") or {}).get("content")
        if d.get("type") == "user":
            is_result = isinstance(content, list) and any(
                isinstance(c, dict) and c.get("type") == "tool_result" for c in content)
            if not is_result:
                entries = []
                continue
        entries.append(d)
    return entries


def started(entries_before: str) -> float:
    """The turn's start as a Unix time, from its first entry's ISO timestamp; 0 when unknown."""
    from datetime import datetime
    try:
        return datetime.fromisoformat(entries_before.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def clickable(text: str) -> str:
    """The message without its code, where a link is only letters: fenced blocks, and inline spans that hold a link.
    A span without one is kept bare — [`progress.html`](…) is a link."""
    out, fence = [], ""
    for line in text.split("\n"):
        m = FENCE.match(line)
        if fence:
            if m and m[1].startswith(fence) and not m[2].strip():
                fence = ""
        elif m and not (m[1][0] == "`" and "`" in m[2]):
            fence = m[1]
        else:
            out.append(line)
    return CODE.sub(lambda m: "" if "](" in m[2] else m[2], "\n".join(out))


def links(text: str) -> tuple[bool, set[str]]:
    """(whether the message links a progress page, the progress .md files it links)."""
    page, md_links = False, set()
    for label, target in LINK.findall(clickable(text)):
        label, target = label.strip(), target.strip("<>").strip()
        address = re.split(r"[?#](?=[^/]*$)", target)[0]
        name = address.rsplit("/", 1)[-1]
        if re.fullmatch(PAGE, label) and name == label:
            page = True
        if "references/" in address:   # the plugin's own progress-*.md are its rules
            continue
        if re.search(r"(?:^|/)" + FILE + r"$", label):
            md_links.add(label.rsplit("/", 1)[-1])
        elif re.fullmatch(FILE, name):
            md_links.add(name)
    return page, md_links


def judge(entries: list[dict], project: str = "", since: float = 0.0) -> tuple[set[str], str]:
    """(progress files this turn wrote, its assistant text after its last tool call)."""
    wrote: set[str] = set()
    said: list[str] = []
    for d in entries:
        if d.get("type") != "assistant":
            continue
        for c in ((d.get("message") or {}).get("content") or []):
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use":
                said = []
                inp = c.get("input") or {}
                if c.get("name") in ("Edit", "Write", "MultiEdit"):
                    path = str(inp.get("file_path") or "").replace(os.sep, "/")
                    m = NAMED.search(path)
                    if PROGRESS_PATH.search(path) and not (project and tagged(project, m.group(1))):
                        wrote.add(os.path.basename(path))
                elif c.get("name") == "Bash":
                    cmd = str(inp.get("command") or "")
                    if not re.search(FILE, cmd):
                        continue
                    called, named = shell_files(cmd)
                    done = {v for v, _ in NAMED.findall(cmd) if project and tagged(project, v)}
                    if not done:
                        wrote |= called
                    # any other writer — python, a heredoc, a script: the file it names changed during the turn
                    for version, name in named if project and since else ():
                        f = os.path.join(project, "documentation", "plans", version, name)
                        try:
                            if version not in done and os.path.getmtime(f) >= since:
                                wrote.add(name)
                        except OSError:
                            pass
            elif c.get("type") == "text":
                said.append(str(c.get("text") or ""))
    return wrote, "\n".join(said)


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    if data.get("stop_hook_active"):
        return
    t = data.get("transcript_path")
    if not t or not Path(t).is_file():
        return
    entries = turn(Path(t))
    since = started(str(entries[0].get("timestamp") or "")) if entries else 0.0
    if not re.search(FILE, json.dumps([entries, data.get("last_assistant_message")], ensure_ascii=False)):   # nothing to say: the project is not looked for
        return
    projects = active(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd())
    if not projects:
        return
    seen = [judge(entries, str(p), since) for p in projects]
    wrote, said = set().union(*(s[0] for s in seen)), seen[0][1]
    answer = data.get("last_assistant_message")
    page, md_links = links(answer if isinstance(answer, str) and answer.strip() else said)
    reasons = []
    if wrote and not page:
        names = ", ".join(sorted(wrote))
        reasons.append(f"this turn changed {names} but its last message has no progress line. Run "
                       f"python3 \"<pipeline skill folder>/scripts/progress_link.py\" documentation/plans/<version>/"
                       f"{sorted(wrote)[0]} (add --desktop when the session has the built-in browser) and paste the "
                       "line it prints as the last line of your message, as plain text (in backticks or a code block the "
                       "link does not open) — the count and the link to the page")
    if md_links:
        names = ", ".join(sorted(md_links))
        reasons.append(f"your message links {names} itself; the user gets the page, never the Markdown — replace it "
                       "with the line progress_link.py prints")
    if reasons:
        print(json.dumps({"decision": "block", "reason": "dev-pipeline: " + "; ".join(reasons) +
                          " (pipeline → references/progress-keeping.md → After each item)."}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
