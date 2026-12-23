#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dev-pipeline: PreToolUse guard — refuse the few commands that broke real runs again and again although the rules
said not to (reflect's reports, the findings doc Т-19, Т-23, 2.1.x). Each refusal names the rule and what to do
instead; the model reads it and does the right thing. Only clear-cut cases are refused — everything else passes.

    stdin: the hook's JSON (tool_name, tool_input, cwd)   stdout: a deny decision, or nothing

Refused:
- Bash `git commit` chained in one command to a test, lint or typecheck run — the commit lands before anyone read
  the output (work → references/run-hygiene.md → Commits);
- Bash `git commit` on main / master while the project has an open iteration — every commit goes on
  `iteration/<version>` (pipeline → One branch per iteration);
- Bash `git commit` whose `Plan-Unit:` line is split from the next trailer by a blank line or another `-m` — git
  then drops it from the trailers and the unit reads as unmapped (run-hygiene → Commits);
- Bash that moves main / master or deletes the iteration's branch while the open iteration has no tag: a merge into
  main, a push or a local fetch whose target is main (any flags, `+`, several refspecs, `:main`, `--delete main`),
  `update-ref`, `branch -D iteration/<version>` — also from a linked worktree (pipeline → End of the pipeline);
- Bash `git commit` without paths in a shared folder while the index holds files this command did not add — it would
  take another session's staged work into its own commit (commit e5a1fb2 took six files of unit U60, Project manager
  assistant 0.1.0); name the paths (pipeline → references/parent-session.md → One tree, one index);
- Bash `sed -i` in the form this machine's sed spoils files with: on BSD sed (macOS) `-i` without a suffix argument
  takes the next word as one, on GNU sed (Linux, WSL) `-i ''` reads the script as a file; Edit instead;
- Bash that writes a progress file (documentation/plans/…/progress*.md, test-run.md, security-audit.md) by a
  redirect, tee, sed -i / perl -i or a Python heredoc — also when the same command runs a progress script — the page
  is redrawn only after Edit/Write or by the progress scripts (pipeline → references/progress-keeping.md → How). In
  Python what is judged is the file opened for writing, not a progress file the script only reads;
- Bash `git stash`, `git reset --hard`, `git clean -f`, `git checkout [<commit>] -- .` / `git restore .`, a forced switch
  (`git checkout -f`, `git switch -f`) anywhere but in the runner's own copy: from a worktree that is this worktree, from
  the main folder a stream's registered one, never the main folder itself — whatever `cd` or `git -C` leads there. They
  wipe other agents' and the user's uncommitted work (run-hygiene → Executors in the shared tree);
- Edit / Write of a file outside the worktree the agent runs in — its edit lands in the main tree
  (executor-catalog → worker-prompt RULES);
- Edit of a progress file whose new text carries a bar (twenty or more █/░ cells) — the bar is set by
  progress_set.py; a hand-copied bar came out 104 cells long with no percent (pipeline → progress-keeping.md → How).

- Bash `docker run` / `docker create` that leaves a container behind (no `--rm`, or `-d`, and no removal in the command) without
  both labels of its own, the project's (a full path) and the stage's; `docker compose run` without `--rm`, whose container
  passes for a part of the stand: nobody could tell later whose it was — 61 such runs in Дашборд руководителя, a hand-started
  test database ran six hours beside the user's stand (pipeline → references/handover-check.md → The stage's leftovers).

Acts only in a repository with a pipeline project (pipeline/scripts/project_scope.py). Which one of several the call is about its
file, its folder or a path in the command says; when nothing does, the rules that need no project hold all the same, and those
about an open iteration look at every project. Never fails the tool call on its own error. Each
refusal is also logged outside the project (~/.claude/dev-pipeline-feedback/.guard/<project>-<number>.jsonl), and reflect
reports them (reflect/scripts/guard_report.py).
`decide()` is pure, so `claude/tools/guard_replay.py` can run it over past sessions.
"""
from __future__ import annotations

import ast
import json
import os
import re
import shlex
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline" / "scripts"))
import project_scope as scope  # noqa: E402

# the tool as a command, not a word inside a file name: `git add vitest.config.ts` was refused as a test run
RUNNER = re.compile(r"(?<![\w./-])(?:npm (?:run )?(?:test|lint|typecheck)|npx (?:vitest|jest|tsc|eslint|playwright test)|"
                    r"pnpm (?:run )?(?:test|lint|typecheck)|yarn (?:test|lint|typecheck)|pytest|"
                    r"uv run (?:pytest|ruff|mypy)|ruff check|mypy|tsc|vitest)(?![\w.-])|\brun_check\.py\b")
COMMIT = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?commit\b")
CHAIN = re.compile(r"&&|\|\||;|\n")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w[\w.-]*)\1[^\n]*\n(.*?)\n\s*\2(?=\s|$|\))", re.S)
PROGRESS_FILE = re.compile(r"documentation/plans/[^/\s'\"]+/(?:progress[\w-]*\.md|test-run\.md|security-audit\.md)$")
PROGRESS_NAME = re.compile(r"^/?(?:progress[\w-]*|test-run|security-audit)\.md$")   # the end of a path joined in the code


def deny(why: str) -> str:
    return "dev-pipeline: " + why


def heredocs(cmd: str) -> tuple[str, list[str]]:
    """The command with its here-document bodies taken out, and the bodies."""
    bodies = [m.group(3) for m in HEREDOC.finditer(cmd)]
    return HEREDOC.sub("<<HEREDOC", cmd), bodies


DOUBLE = re.compile(r"\"(?:\\.|[^\"\\])*(\"?)")


def each_quoted(cmd: str, put) -> str:
    """The command with each quoted text `'…'`, `"…"` replaced by `put(the text with its quotes)`. A quote that is never
    closed stays; the quotes its scan has passed are not tried again — one lost quote in a long command with many `\\"`
    took 20 seconds, on every call."""
    out, at, i, dead = [], 0, 0, 0
    for m in re.finditer(r"['\"]", cmd):
        i = m.start()
        if i < at or (m.group() == '"' and i < dead):
            continue
        if m.group() == "'":
            end = cmd.find("'", i + 1) + 1
        else:
            d = DOUBLE.match(cmd, i)
            end = d.end() if d.group(1) else 0
            dead = d.end()
        if end:
            out += [cmd[at:i], put(cmd[i:end])]
            at = end
    return "".join(out) + cmd[at:]


def unquoted(cmd: str) -> str:
    return each_quoted(cmd, lambda _: "Q")


DEEP = 40   # `"$( "$( …`: past this many levels the text is read as plain, not to end in a RecursionError


def double_quoted(s: str, i: int, level: int = 0) -> tuple[int, str, list[str]] | None:
    """The "…" that opens at `i`: (where it ends, its text, the commands of its `$(…)` and backticks); None — no end."""
    text, subs = "", []
    i += 1
    while i < len(s):
        c = s[i]
        if c == '"':
            return i + 1, text, subs
        if c == "\\":
            text += s[i + 1:i + 2] if s[i + 1:i + 2] in ('"', "\\", "$", "`") else s[i:i + 2]
            i += 2
            continue
        end = substitution(s, i, level + 1)
        if end is None:
            return None
        if end:
            subs.append(s[i + (2 if c == "$" else 1): end - 1])
            text += "$(" + subs[-1] + ")"
            i = end
            continue
        run = re.compile(r"[^\"\\$`]+|\$").match(s, i)
        text += run.group()
        i = run.end()
    return None


def substitution(s: str, i: int, level: int = 0) -> int | None:
    """Where the `$(…)` or the backticks that open at `i` end; 0 — nothing opens there, None — it has no end."""
    if s[i] == "`":
        m = re.compile(r"`(?:\\.|[^`\\])*`", re.S).match(s, i)
        return m.end() if m else None
    if not s.startswith("$(", i):
        return 0
    if level > DEEP:
        return None
    depth, i = 1, i + 2
    while i < len(s):
        c = s[i]
        if c == "\\":
            i += 1
        elif c == "'":
            i = s.find("'", i + 1)
            if i < 0:
                return None
        elif c == '"':
            q = double_quoted(s, i, level)
            if q is None:
                return None
            i = q[0] - 1
        elif c == "#" and s[i - 1] in " \t\n;(":
            i = s.find("\n", i)
            if i < 0:
                return None
        elif c in "()":
            depth += 1 if c == "(" else -1
            if not depth:
                return i + 1
        i += 1
    return None


def shell_pieces(s: str):
    """A shell line piece by piece: ("word", its text without quotes, the commands substituted into it) or ("sep", the
    character, []). Comments, redirects and their targets are left out. Something never closed is read as plain text."""
    i, word, subs, target, nested = 0, None, [], False, True
    while i <= len(s):
        c = s[i] if i < len(s) else "\n"
        if c in " \t\r\n;&|()<>" or c == "`" and not nested:   # the word ends here
            redirect = c in "<>" or s.startswith("&>", i)
            if word is not None or subs:
                fd = redirect and c != "&" and (word or "").isdigit()   # the 2 of `2>`
                yield "word", None if target or fd else word, subs
                target = False
            word, subs = None, []
            if redirect:
                m = re.compile(r"&?[<>]+(&[\d-])?").match(s, i)
                i, target = m.end(), not m.group(1)
                continue
            if c not in " \t\r":
                target = False
                yield "sep", c, []
            i += 1
        elif c == "#" and word is None:
            end = s.find("\n", i)
            i = end if end >= 0 else len(s)
        elif c == "\\":
            if s[i + 1:i + 2] != "\n":   # a line continued: nothing is there
                word = (word or "") + s[i + 1:i + 2]
            i = min(i + 2, len(s))
        elif c == "'":
            end = s.find("'", i + 1)
            if end > 0:
                word = (word or "") + s[i + 1:end]
            i = end + 1 if end > 0 else i + 1
        elif c == '"':
            q = double_quoted(s, i) if nested else None
            if q:
                i, word, subs = q[0], (word or "") + q[1], subs + q[2]
                continue
            nested = False
            m = re.compile(DOUBLE.pattern, re.S).match(s, i)
            if m.group(1):
                word = (word or "") + m.group()[1:-1]
            i = m.end() if m.group(1) else i + 1
        else:
            end = substitution(s, i) if nested and c in "$`" else 0
            if end:
                subs.append(s[i + (2 if c == "$" else 1): end - 1])
                word = (word or "") + "$(" + subs[-1] + ")"
                i = end
                continue
            nested = nested and end is not None
            if c != "`":
                run = re.compile(r"\$?[^\s;&|()<>`'\"\\$]*").match(s, i)
                word = (word or "") + run.group()
                i = max(run.end(), i + 1)


LEAD = {"{", "!", "if", "then", "else", "elif", "do", "while", "until", "time"}   # shell words before the command


MAIN_DIR = "$\x02"   # the main folder in a path that was computed from `git rev-parse --git-common-dir`


def reach(base: str, to: str) -> str:
    """The folder `cd <to>` leads to from `base`. A path that starts with a variable or a command nobody can compute
    here starts anew: glued to the folder before it, `cd "$ROOT"` out of a worktree looked like a step deeper into it."""
    to = os.path.expanduser(to)
    if to.startswith("~"):   # `~2`, an unknown user
        to = "$" + to
    if to.startswith("$(") and "--git-common-dir" in to:   # the one computed path whose place is known: the main folder's .git
        head, _, rest = to.rpartition(")")
        to = MAIN_DIR + ("" if "dirname" in head else "/.git") + rest
        return MAIN_DIR + os.path.normpath("/" + to[len(MAIN_DIR):]).rstrip("/")
    path = os.path.normpath(os.path.join("" if to.startswith("$") else base, to))
    return path if "$" in path or not to.startswith("$") else os.path.join("$", path)


def git_calls(bare: str, folder: str = "", known=None, level: int = 0) -> list[tuple[str, str, list[str]]]:
    """The git commands a shell line runs, in order: (the folder `cd` and `git -C` name for it, "" for the session's
    own; the subcommand; its arguments). Read word by word, not by a pattern over the text: the same words inside
    quotes — a commit message, a search, an echo — are one word there and no command; `"$(git …)"` is one, and is read.
    A folder that depends on what cannot be computed here keeps its `$`. `known` puts in the outer line's variables."""
    own = shell_vars(bare)
    # twice: a variable may be set through another one, `S=/tmp/s; R=$S/repo`
    opened = lambda t: known(own(own(t))) if known else own(own(t))
    out: list[tuple[str, str, list[str]]] = []
    words: list[str] = []
    back = "$OLDPWD"        # where `cd -` returns
    outer: list[tuple[str, str]] = []   # the folders to come back to after `( … )`
    pushed: list[str] = []              # … and after `popd`
    for kind, text, subs in shell_pieces(bare):
        for sub in subs if level < DEEP else []:
            out += git_calls(sub, folder, opened, level + 1)
        if kind == "word":
            if text is not None:
                word = opened(text)
                words.append("$(" + word[1:] if word.startswith("`") else word)
            continue
        every = words
        while words and (words[0] in LEAD or re.match(r"\w+=", words[0])):
            words = words[1:]
        names = [os.path.basename(w) for w in words]
        # a shell inside the command; one behind `docker exec` or `ssh` runs elsewhere
        shell = next((i for i, n in enumerate(names[:-2]) if n in ("sh", "bash", "zsh") and re.fullmatch(
            r"-[a-z]*c", words[i + 1]) and (i == 0 or names[0] in ("timeout", "env", "nohup"))), None)
        if names[:1] in (["cd"], ["pushd"]):
            pushed += [folder] * (names[0] == "pushd")
            to = ([w for w in words[1:] if w not in ("--", "-P", "-L")] or ["~"])[0]
            old = re.match(r"(?:-$|~-|\$OLDPWD\b|\$\{OLDPWD\})/*(.*)", to)
            folder, back = reach(back, old.group(1)) if old else reach(folder, to), folder
        elif names[:1] == ["popd"] and pushed:
            folder = pushed.pop()
        elif names[:1] == ["eval"]:
            out += git_calls(" ".join(words[1:]), folder, opened, level + 1) if level < DEEP else []
        elif shell is not None:
            out += git_calls(words[shell + 2], folder, opened, level + 1) if level < DEEP else []
        elif "git" in names and names[0] not in ("echo", "printf"):
            i, at, files = names.index("git") + 1, folder, ""   # files — the folder git writes into when it is named apart
            before = every[:len(every) - len(words) + i - 1]
            for n, w in enumerate(before):
                if w.startswith("GIT_WORK_TREE="):
                    files = w.partition("=")[2]
                elif names[0] == "env" and (w in ("-C", "--chdir") and n + 1 < len(before) or w.startswith("--chdir=")):
                    at = reach(at, w.partition("=")[2] or before[n + 1])
            while i < len(words) and words[i].startswith("-"):
                if words[i] == "-C" and i + 1 < len(words):
                    at = reach(at, words[i + 1])
                elif words[i].startswith("--work-tree"):
                    files = words[i].partition("=")[2] or "".join(words[i + 1:i + 2])
                i += 2 if words[i] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") else 1
            if i < len(words):
                out.append((reach(at, files) if files else at, words[i], words[i + 1:]))
        words = []
        if text == "(":
            outer.append((folder, back))
        elif text == ")" and outer:
            folder, back = outer.pop()
    return out


def commit_message(cmd: str, bodies: list[str]) -> str | None:
    body = next((b for b in bodies if re.search(r"^Plan-Unit:", b, re.M)), None)
    if body is not None:
        return body
    seg = cmd[COMMIT.search(cmd).end():]
    try:
        words = shlex.split(seg, posix=True)
    except ValueError:
        return None
    msgs = []
    for i, w in enumerate(words):
        if w in ("-m", "--message") and i + 1 < len(words):
            msgs.append(words[i + 1])
        elif w.startswith("-m") and len(w) > 2:
            msgs.append(w[2:])
        elif w.startswith("--message="):
            msgs.append(w.split("=", 1)[1])
    return "\n\n".join(msgs) if msgs else None


def trailer_lost(message: str) -> bool:
    """True when the message has a `Plan-Unit:` line that git does not read as a trailer."""
    if not re.search(r"^Plan-Unit:", message, re.M):
        return False
    try:
        out = subprocess.run(["git", "interpret-trailers", "--parse"], input=message, capture_output=True,
                             text=True, timeout=5).stdout
    except Exception:
        return False
    return "Plan-Unit:" not in out


def commit_issue(cmd: str, bare: str, bodies: list[str], branch: str, open_iteration: str | None) -> str | None:
    parts = [p for p in CHAIN.split(unquoted(bare)) if p.strip()]
    if COMMIT.search(bare) and len(parts) > 1 and any(RUNNER.search(p) for p in parts if not COMMIT.search(p)):
        return deny("git commit is chained to a test, lint or typecheck run in one command, so it lands before anyone "
                    "has read the output. Run the check first (run_check.py), read its summary, then commit in its own "
                    "call (work → references/run-hygiene.md → Commits).")
    if branch in ("main", "master") and open_iteration and any(sub == "commit" for _, sub, _ in git_calls(bare)):
        return deny(f"this commit would land on {branch} while iteration {open_iteration} is open; every commit of "
                    f"the iteration goes on iteration/{open_iteration}. Switch with "
                    f"`python3 <pipeline>/scripts/open_iteration.py {open_iteration}` (it only switches) and commit "
                    "there (pipeline → One branch per iteration).")
    if not COMMIT.search(bare):
        return None
    message = commit_message(cmd, bodies)
    if message and trailer_lost(message):
        return deny("git would not read this commit's `Plan-Unit:` line as a trailer (a blank line or another -m "
                    "splits it from the last paragraph), so the unit reads as unmapped. Put `Plan-Unit: "
                    "<version>/<id>` (on a fix branch: `fix/<name>`) and `Co-Authored-By:` together in the message's last paragraph, no blank line "
                    "between them (work → references/run-hygiene.md → Commits).")
    return None


MAIN = {"main", "master", "refs/heads/main", "refs/heads/master"}


def moves_main(sub: str, args: list[str]) -> bool:
    """A push, a local fetch or an update-ref whose target is main / master. `git push origin main` passes: it sends the
    local main as it is, and nothing here lets the iteration into that one."""
    names = [a for a in args if not a.startswith("-")]
    if sub == "update-ref":
        return next((n for n in names if n.startswith("refs/")), "") in MAIN
    if sub == "push" and {"-d", "--delete"} & set(args):
        return bool(MAIN & set(names))
    return (sub == "push" or sub == "fetch" and "." in names) and any(
        ":" in n and n.rpartition(":")[2] in MAIN for n in names)


# the options of init, clone and `worktree add` that take the next word: that word is no path of the repository made
MADE_VALUED = {"-b", "-B", "--initial-branch", "--branch", "--template", "--separate-git-dir", "--object-format", "--ref-format", "-o",
               "--origin", "-u", "--upload-pack", "--reference", "--reference-if-able", "--depth", "--shallow-since", "--shallow-exclude",
               "-j", "--jobs", "--filter", "-c", "--config", "--server-option", "--bundle-uri", "--reason"}


def makes(folder: str, sub: str, args: list[str]) -> tuple[str, str]:
    """(the folder an init, a clone or a `worktree add` fills, the source of the clone)."""
    names = [a for i, a in enumerate(args) if not a.startswith("-") and (i == 0 or args[i - 1] not in MADE_VALUED)]
    if sub == "clone":
        source = names[0] if names else ""
        return reach(folder, names[1] if len(names) > 1 else re.sub(r"\.git$", "", os.path.basename(source.rstrip("/")))), source
    names = names[1:] if sub == "worktree" else names   # after `add`
    return (reach(folder, names[0]) if names else folder), ""


def merge_issue(bare: str, branch_at, open_iteration: str | None, tagged: bool) -> str | None:
    """main/master moved — a local merge or fast-forward, a push to it — or the iteration branch deleted while the
    open iteration has no tag: the close (audit, summary, tag) has not run (pipeline → End of the pipeline). A
    command that tags the iteration itself passes. `branch_at(folder)` — the branch checked out in the folder a
    command names, None when that is another project's repository."""
    if not open_iteration or tagged:
        return None
    calls = [c for c in git_calls(bare) if c[1] in ("tag", "checkout", "switch", "merge", "push", "fetch", "update-ref", "branch",
                                                    "init", "clone", "worktree")]
    if any(sub == "tag" and f"v{open_iteration}" in args and not {"-d", "--delete", "-l", "--list", "-v", "--verify"} & set(args)
           for _, sub, args in calls):
        return None
    now: dict[str, str] = {}   # the branch a folder is on after this command's own checkouts
    # what this command itself made in a folder. A temporary folder alone excuses nothing: it may hold a worktree of
    # this project, and a clone's push goes back to the repository it was taken from
    made: dict[str, str] = {}
    for folder, sub, args in calls:
        names = [a for a in args if not a.startswith("-")]
        inside = [m for m in made if (folder + "/").startswith(m + "/")]
        kind = made[max(inside, key=len)] if inside else ""
        if sub in ("init", "clone") or sub == "worktree" and args[:1] == ["add"]:
            at, source = makes(folder, sub, args)
            new = sub if sub == "init" else kind if sub == "worktree" else \
                "copy" if re.search(r"\$|://|^[\w.-]+@", source) or branch_at(reach(folder, source)) is not None else "clone"
            if made.get(at, "init") == "init":   # two `$(mktemp -d)` look the same here: the stricter one stays
                made[at] = new
            if sub == "worktree" and len(names) > 2 and not {"-b", "-B"} & set(args):
                now[at] = names[2]   # `worktree add <path> main`
        if sub in ("tag", "init", "clone", "worktree"):
            continue
        other = branch_at(folder) is None and (bool(kind) or not inside)   # a worktree of this project stays this project
        if moves_main(sub, args):
            if kind == "init" and "$" in folder or other and kind != "copy":
                continue
        elif other or kind and "$" in folder:
            continue
        if sub in ("checkout", "switch"):
            if names and "--" not in args and (len(names) == 1 or {"-b", "-B", "-c", "-C"} & set(args)):
                now[folder] = names[0]
            continue
        drop = sub == "branch" and f"iteration/{open_iteration}" in names and any(
            a == "--delete" or re.fullmatch(r"-[a-zA-Z]*[dD][a-zA-Z]*", a) for a in args)   # this iteration's only
        into = sub == "merge" and "--abort" not in args and now.get(folder, branch_at(folder)) in ("main", "master")
        if drop or into or moves_main(sub, args):
            return deny(f"iteration {open_iteration} is not closed (no tag v{open_iteration}): moving main/master or "
                        "deleting the iteration branch now skips its close — the audit, the summary, the tag. Run "
                        "close_iteration.py, tell the user the steps it marks ✗ and ask «Слить как есть или сначала "
                        "закрыть итерацию?» (pipeline → End of the pipeline); merging as it is stays the user's, on GitHub.")
    return None


def bad_sed(cmd: str, gnu: bool = False) -> bool:
    """`sed -i` written for the other sed. BSD takes the next word as the backup suffix, so it wants `-i ''`; to GNU that
    empty word is the script. `-i''` reaches either as a bare `-i`; `-i.bak` works on both."""
    for m in re.finditer(r"(?:^|[\s;&|(])sed\s+((?:-[A-Za-z]+\s+)*)-i(\S*)(?:\s+(\S+))?", cmd):
        if m.group(2) not in ("", "''", '""'):   # -i.bak — a suffix attached
            continue
        if (not m.group(2) and m.group(3) in ("''", '""')) == gnu:
            return True
    return False


def gnu_sed() -> bool:
    """Only GNU sed (and busybox, which takes its forms) knows `--version`. The system's name would not do: a Mac may have GNU sed first."""
    try:
        return subprocess.run(["sed", "--version"], stdin=subprocess.DEVNULL, capture_output=True, timeout=5).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def py_writes_progress(body: str, argv: list[str]) -> bool:
    """True when this Python opens a progress file for writing. The names that hold its path are followed from the
    literal (or from sys.argv, when the command line passes the path) to open(…, 'w'), .write_text(…) and the like; a
    script that reads test-run.md and writes another file passes — such reads were refused at least five times
    (Дашборд руководителя 1.3.0), and a path passed as an argument went through."""
    try:
        tree = ast.parse(body)
    except (SyntaxError, ValueError):
        return False   # it would not run either
    held: set[str] = set()          # names that hold a progress file's path
    joined = "documentation/plans" in body or any("documentation/plans" in a for a in argv)
    SAME = {"resolve", "absolute", "expanduser", "strip", "as_posix"}   # still the same file; .read_text(), .with_suffix() are not

    def is_argv(node: ast.AST) -> bool:
        return getattr(node, "attr", getattr(node, "id", "")) == "argv"

    def is_path(node: ast.AST | None) -> bool:
        """The expression is (or may be) a progress file's path — not its contents."""
        if node is None:
            return False
        if isinstance(node, ast.Constant):
            return isinstance(node.value, str) and bool(PROGRESS_FILE.search(node.value) or (
                joined and PROGRESS_NAME.search(node.value)))
        if isinstance(node, ast.Name):
            return node.id in held
        if isinstance(node, ast.JoinedStr):
            tail = node.values[-1] if node.values else None
            return is_path(tail) or (isinstance(tail, ast.FormattedValue) and is_path(tail.value))
        if isinstance(node, ast.BinOp):                      # root / "progress.md", base + "/progress.md"
            return is_path(node.right)
        if isinstance(node, ast.Subscript):
            if is_argv(node.value):
                k = getattr(node.slice, "value", node.slice)
                k = getattr(k, "value", k)
                hit = argv[k:k + 1] if isinstance(k, int) and k >= 0 else argv   # a slice, a variable: any of them
                return any(PROGRESS_FILE.search(a) for a in hit)
            return is_path(node.value)
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            return any(is_path(e) for e in node.elts)
        if isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Attribute):
                if f.attr in ("join", "joinpath", "Path"):
                    return bool(node.args) and is_path(node.args[-1])
                return f.attr in SAME and is_path(f.value)
            return isinstance(f, ast.Name) and f.id in ("Path", "str", "sorted", "list") \
                and bool(node.args) and is_path(node.args[-1])
        return False

    def names(target: ast.AST) -> list[str]:
        return [n.id for n in ast.walk(target) if isinstance(n, ast.Name)]

    defs = {n.name: [a.arg for a in n.args.args] for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for _ in range(6):                                       # a path handed from name to name
        before = len(held)
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    if isinstance(t, ast.Tuple) and isinstance(n.value, ast.Tuple) and len(t.elts) == len(n.value.elts):
                        held.update(x for a, b in zip(t.elts, n.value.elts) if is_path(b) for x in names(a))
                    elif isinstance(t, ast.Tuple) and is_argv(n.value):
                        held.update(x for a, b in zip(t.elts, argv) if PROGRESS_FILE.search(b) for x in names(a))
                    elif is_path(n.value):
                        held.update(names(t))
            elif isinstance(n, (ast.AnnAssign, ast.NamedExpr)) and is_path(n.value):
                held.update(names(n.target))
            elif isinstance(n, (ast.For, ast.comprehension)) and is_path(n.iter):
                held.update(names(n.target))
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in defs:
                held.update(p for p, a in zip(defs[n.func.id], n.args) if is_path(a))
        if len(held) == before:
            break

    def writing(call: ast.Call, at: int) -> bool:
        mode = call.args[at] if len(call.args) > at else next((k.value for k in call.keywords if k.arg == "mode"), None)
        return isinstance(mode, ast.Constant) and isinstance(mode.value, str) and bool(re.search(r"[wax+]", mode.value))

    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        if isinstance(f, ast.Name) and f.id == "open" and n.args and is_path(n.args[0]) and writing(n, 1):
            return True
        if isinstance(f, ast.Attribute):
            if f.attr in ("write_text", "write_bytes") and is_path(f.value):
                return True
            if f.attr == "open" and ((is_path(f.value) and writing(n, 0)) or (n.args and is_path(n.args[0]) and writing(n, 1))):
                return True
    return False


def shell_vars(bare: str):
    """Opens `$f` where the same command assigned it: `f=…/progress.md; python3 - "$f" <<…`."""
    var = {m[0]: m[1].strip("'\"") for m in re.findall(r"(?:^|[\s;&|])(\w+)=(\"[^\"]*\"|'[^']*'|\$\([^()]*\)|[^\s;&|]+)", bare)}
    return lambda s: re.sub(r"\$\{?(\w+)\}?", lambda v: var.get(v.group(1), v.group(0)), s)


def python_args(bare: str, opened) -> list[str]:
    """sys.argv of the command's `python3 - <args> <<…` call: «-» first, then its arguments."""
    m = re.search(r"\bpython3?((?:\s+-[A-Za-z]\w*)*)(\s[^\n;|]*?)?<<HEREDOC", bare)
    words = re.findall(r"\"[^\"]*\"|'[^']*'|\S+", (m.group(2) or "") if m else "")
    words = [opened(w.strip("'\"")) for w in words]
    return words if words[:1] == ["-"] else ["-"] + words


def writes_progress(bare: str, bodies: list[str]) -> bool:
    # a progress script named in the same command exempts nothing: a heredoc that wrote progress-container-split.md
    # with open(…,'w') went through because the command then ran progress_link.py (Дашборд руководителя, 2026-11-07)
    targets = re.findall(r"(?:(?<![<>&\d])>{1,2}|\btee\s+(?:-a\s+)?)\s*['\"]?([^\s'\";|&)]+)", bare)
    if any(PROGRESS_FILE.search(t) for t in targets):
        return True
    # an in-place edit (`sed -i ''`, `perl -i`) of a progress file: the status changed, the page did not (2026-11-07)
    for seg in CHAIN.split(bare):   # the file named in the same command as the -i, not elsewhere in the line
        if re.search(r"\b(?:sed|perl)\b.*\s-i", seg) and any(PROGRESS_FILE.search(w.strip("'\"")) for w in seg.split()):
            return True
    if not bodies or not re.search(r"\bpython3?\b", bare):
        return False
    opened = shell_vars(bare)
    argv = python_args(bare, opened)
    return any(py_writes_progress(opened(b), argv) for b in bodies)


VALUED = {"-m", "--message", "-F", "--file", "-C", "-c", "--reuse-message", "--reedit-message", "--author", "--date",
          "-t", "--template", "--trailer", "--cleanup", "--fixup", "--squash"}


def commit_paths(bare: str) -> tuple[bool, bool]:
    """(the commit names its paths, or takes none from the index — `--only`; it is a dry run)."""
    flat = unquoted(bare)
    at = COMMIT.search(flat)
    if not at:
        return True, False
    words = re.split(r"&&|\|\||[;|\n)]|\d?>", flat[at.end():])[0].split()
    named = dry = False
    i = 0
    while i < len(words):
        w = words[i]
        if w == "--":
            named = named or i + 1 < len(words)
            break
        if w in VALUED:
            i += 1
        elif re.fullmatch(r"-[a-zA-Z]*[mFCct]", w):        # -qm "…", -am "…": the last letter takes the value
            i += 1
        elif w in ("--only", "-o") or w.startswith("--pathspec-from-file"):
            named = True
        elif w == "--dry-run":
            dry = True
        elif not w.startswith("-"):
            named = True
        i += 1
    return named, dry


def added_paths(bare: str) -> list[str] | None:
    """What the command's own `git add` names before its commit; None — everything (`-A`, `.`, `-u`)."""
    at = COMMIT.search(bare)
    out: list[str] = []
    for m in re.finditer(r"\bgit\s+(?:-C\s+\S+\s+)?(?:add|rm|mv)\s+([^\n;|&]*)", bare[: at.start()] if at else bare):
        for w in re.findall(r"\"[^\"]*\"|'[^']*'|\S+", m.group(1)):
            w = w.strip("'\"")
            if w in ("-A", "--all", "-u", "--update", ".", ":/"):
                return None
            if not w.startswith("-"):
                out.append(w)
    return out


def sweeps_index(bare: str, staged: list[str], prefix: str = "") -> list[str]:
    """The files already staged that a commit without paths would take although this command did not add them."""
    if not staged or not COMMIT.search(unquoted(bare)):
        return []
    named, dry = commit_paths(bare)
    if named or dry:
        return []
    added = added_paths(bare)
    if added is None:
        return staged
    if any("$" in a or "*" in a for a in added):   # the shell fills it in: what it names is not known here
        return []
    full = [os.path.normpath(os.path.join(prefix, a)) for a in added]
    return [s for s in staged if not any(s == a or s.startswith(a + "/") for a in full)]


# a worktree of its own: the harness's, or a parallel stream's under <git-common-dir>/pipeline-work/ (`wt-b`)
OWN_WORKTREE = re.compile(r"(?:^|/)\.claude/worktrees/|pipeline-work/|(?:^|/)wt-[\w.-]+(?:/|$)")


def paths_kept(cmd: str) -> str:
    """Quoted text blanked as `unquoted` does, but a quoted path («"$W/wt-c"») kept, its spaces joined — so a
    `cd` or `git -C` into an own worktree is still seen."""
    def one(text: str) -> str:
        inner = text[1:-1]
        return "Q" if re.search(r"[;&|\n]", inner) or "/" not in inner else inner.replace(" ", "_")
    return each_quoted(cmd, one)


EXCLUDE = re.compile(r":(?:[!^]|\([a-z,]*exclude[a-z,]*\))")
HERE = re.compile(r"\$(?:PWD\b|\{PWD\}|\(pwd\)|\(git rev-parse --show-toplevel\))")   # the runner's folder, spelled by the shell
NOWHERE = "/\x02" * 40   # stands for a folder nobody can compute here: only paths relative to it mean something


def whole(arg: str, at: str) -> bool:
    """The path takes in the whole folder `at` where the command runs: `.`, `..`, `src/..`, `:/`, `**`, `"$PWD"`, its full path."""
    magic = re.match(r":(?:/|\([a-z,]*\))?", arg)
    path = HERE.sub(lambda _: at, arg[magic.end():] if magic else arg)
    if not arg or "$" in path:
        return False
    if magic and ("/" in magic[0] or "top" in magic[0]):   # counted from the repository's root
        path = "./" + path if path.strip("/.*") else "."
    while re.search(r"(?:^|/)\*+/*$", path):   # `src/**` is all of src
        path = re.sub(r"(?:^|/)\*+/*$", "", path) or ("/" if path.startswith("/") else ".")
    path = os.path.normpath(os.path.join(at, path))
    return lies_in(at, path) or os.path.isabs(arg) and lies_in(true_path(at), true_path(path))


def takes_all(sub: str, args: list[str], at: str) -> bool:
    """Its paths are the whole folder — or everything but some: `checkout -- ':!documentation/plans'`."""
    paths = args[args.index("--") + 1:] if "--" in args else [
        a for i, a in enumerate(args) if not a.startswith("-") and not (sub == "restore" and i and args[i - 1] in ("-s", "--source"))
        and not (sub == "checkout" and re.fullmatch(r"(?:HEAD|@)(?:[~^]\d*)*", a))]
    return any(whole(p, at) for p in paths) or bool(paths) and all(map(EXCLUDE.match, paths))


def wipes(sub: str, args: list[str], folder: str = "", cwd: str = "") -> bool:
    """A git command that throws away everything uncommitted in its folder, not the files it names."""
    at = os.path.normpath(os.path.join(cwd, folder)) if "$" not in folder else ""
    everything = takes_all(sub, args, at if os.path.isabs(at) else NOWHERE)
    if sub == "stash":
        return (args[0] if args and not args[0].startswith("-") else "push") in ("push", "save") and (
            "--" not in args or everything)
    if sub == "reset":
        return bool({"--hard", "--merge"} & set(args))   # --merge drops what is staged
    if sub == "read-tree":
        return "--reset" in args and "-u" in args
    if sub in ("checkout-index", "rm"):
        letters = "".join(a[1:] for a in args if re.fullmatch(r"-[a-zA-Z]+", a))
        force = "f" in letters or "--force" in args
        return force and (everything and "--cached" not in args if sub == "rm" else "a" in letters or "--all" in args)
    if sub == "clean":
        # -e takes a pattern: the rest of its word or the next one
        flags = [a if a.startswith("--") else a.split("e")[0] for i, a in enumerate(args)
                 if a.startswith("-") and not (i and re.fullmatch(r"-[a-zA-Z]*e|--exclude", args[i - 1]))]
        has = lambda long, letter: any(a == long or re.match(rf"-[a-zA-Z]*{letter}", a) for a in flags)
        return has("--force", "f") and not has("--dry-run", "n")
    if sub == "restore":
        has = lambda long, letter: any(a == long or re.fullmatch(rf"-[a-zA-Z]*{letter}[a-zA-Z]*", a) for a in args)
        return everything and (has("--worktree", "W") or not has("--staged", "S"))
    if sub in ("checkout", "switch"):
        flags = args[: args.index("--")] if "--" in args else args
        # -f as one of a bundle (`-qf`), not the letter of a branch name (`-bfix`)
        forced = any(re.fullmatch(r"--force|--discard-changes|-[qdmtlp]*f[qdmtlp]*", a) for a in flags)
        named = "--" in args and args[-1] != "--" or len([a for a in args if not a.startswith("-")]) > 1 \
            and not any(re.match(r"-[bBcC]|--orphan|--create", a) for a in flags)   # `checkout -f HEAD a.ts`
        whole = everything and not {"--ours", "--theirs"} & set(flags)   # a conflict's side is not a wipe
        return bool(sub == "checkout" and whole or forced and not named)
    return False


def true_path(path: str) -> str:
    """The path as it can be compared: links followed (/tmp → /private/tmp), «й» in its one-letter form."""
    return unicodedata.normalize("NFC", os.path.realpath(path))


def lies_in(path: str, root: str) -> bool:
    return (path + os.sep).startswith(root.rstrip(os.sep) + os.sep)


ANY = "\x01"   # a part of a path that cannot be computed here


def holders(folder: str, cwd: str, home: str, trees: list[str]) -> list[str]:
    """The trees (`git worktree list`) a command's folder may lie in: one, none, or — behind a variable — each that its
    known names fit: `"$W/wt-c"` is the copy called wt-c, `"$W"` may be any."""
    deepest = lambda path: sorted((t for t in trees if lies_in(path, t)), key=len)[-1:]
    if folder.startswith(MAIN_DIR) and trees:
        return deepest(true_path(trees[0] + folder[len(MAIN_DIR):]))
    text, i = "", 0
    while i < len(folder):
        var = re.compile(r"\$(?:\{[^}]*\}|\([^/]*|\w*)|\*").match(folder, i)
        end = substitution(folder, i) or (var.end() if var else 0)
        text += "" if end and text.endswith(ANY) else ANY if end else folder[i]
        i = end or i + 1
    if not text.startswith(ANY):
        text = true_path(os.path.join(cwd, text))
    if ANY not in text:
        return deepest(text)
    first, _, rest = text.partition(os.sep)
    if first == ANY and rest and rest[0] != "." and ANY not in rest and os.path.isdir(os.path.join(home, rest)):
        return deepest(true_path(os.path.join(home, rest)))   # `"$ROOT/src"`: the runner's own tree has that folder
    parts = text.split(os.sep)
    shape = [".*" if p == ANY else "[^/]*".join(map(re.escape, p.split(ANY))) for p in parts]
    if first != ANY and text.startswith(ANY):   # `$P-old/…`: the variable may hold a whole path
        shape[0] = ".*" + shape[0]
    for n in range(len(parts), 0, -1):
        known = os.sep.join(shape[:n])
        fit = [t for t in trees if re.fullmatch(known, t)]
        if fit:
            return fit
    return []


FOR = re.compile(r"\bfor\s+(\w+)\s+in\s+([^;\n]+)")


def each_round(bare: str) -> list[list[tuple[str, str, list[str]]]]:
    """The git commands of the line, once for every value its `for` loops go through: `for w in wt-a wt-b; do git -C
    "$w" …` names its folders there."""
    loops = {m[1]: [text for kind, text, _ in shell_pieces(m[2]) if kind == "word" and text] for m in FOR.finditer(bare)}
    count = 1
    for values in loops.values():
        count *= len(values)
    if not loops or not 0 < count <= 32 or count * len(bare) > 100_000:   # every round reads the line anew
        return [git_calls(bare)]
    own = shell_vars(bare)
    put = lambda values: lambda t: own(re.sub(r"\$\{?(\w+)\}?", lambda v: values.get(v.group(1), v.group(0)), t))
    return [git_calls(bare, known=put(dict(zip(loops, values)))) for values in product(*loops.values())]


def destructive(bare: str, cwd: str = "", worktree_root: str | None = None, main_root: str | None = None,
                worktrees: list[str] | None = None) -> bool:
    """`wipes` run in a folder that is not the runner's own copy. From a worktree its own is that worktree alone: the main
    folder and another agent's copy are not, a repository of another project is not judged. From the main folder it is a
    registered worktree a stream works in, by its place or name (OWN_WORKTREE): resetting `wt-c` was refused 3 times as if
    it were the main tree (ai-initiatives 2.3.0). A copy this command itself makes is its own as well.
    `worktrees` — the folders of `git worktree list`, the main one first; None — not known, and the name alone decides."""
    if not any(wipes(sub, args, folder, cwd) for folder, sub, args in git_calls(bare)):
        return False
    trees = [true_path(t) for t in worktrees or []]
    own = true_path(worktree_root) if worktree_root else trees[0] if trees else ""
    for calls in each_round(bare):
        made: list[str] = []
        for folder, sub, args in calls:
            if sub == "clone" or sub == "worktree" and args[:1] == ["add"]:
                new = makes(folder, sub, args)[0]
                at = os.path.join(cwd, new)
                if "$" in new or not os.path.isdir(at) or not os.listdir(at):   # one that is there already is somebody's
                    made.append(new)
            if not wipes(sub, args, folder, cwd) or any(lies_in(folder, m) for m in made):
                continue
            if trees:
                at = holders(folder, cwd, own, trees)
                if worktree_root:
                    if at and not any(lies_in(t, own) for t in at):
                        return True
                elif not at or any(t == own or not OWN_WORKTREE.search(os.path.relpath(t, own)) for t in at):
                    return True
            elif not worktree_root:
                if not OWN_WORKTREE.search(folder):
                    return True
            elif main_root and folder and "$" not in folder:   # a variable: which folder it is cannot be told
                at, main = true_path(os.path.join(cwd, folder)), true_path(main_root)
                if lies_in(at, main) and not lies_in(at, own) and not OWN_WORKTREE.search(at[len(main):]):
                    return True
    return False


# what a docker command may stand behind and still run here; `ssh host docker …` runs elsewhere, `grep docker run` runs nothing
BEFORE = {"timeout", "env", "nohup", "sudo", "exec", "command", "nice", "caffeinate"}
DOCKER_VALUED = {"--context", "-c", "-H", "--host", "--config", "-l", "--log-level"}
COMPOSE_VALUED = {"-f", "--file", "-p", "--project-name", "--profile", "--env-file", "--project-directory", "--ansi", "--parallel", "--progress"}
# the options of `docker run`, `docker create` and `docker compose run` without a value; every other one takes the next word
RUN_FLAGS = {"--rm", "--detach", "--interactive", "--tty", "--no-tty", "--no-TTY", "--publish-all", "--init", "--privileged", "--read-only",
             "--no-healthcheck", "--oom-kill-disable", "--sig-proxy", "--disable-content-trust", "--use-api-socket", "--quiet", "--help",
             "--build", "--no-deps", "--service-ports", "--use-aliases", "--quiet-build", "--quiet-pull", "--remove-orphans"}


def docker_calls(bare: str, level: int = 0) -> list[tuple[str, list[str]]]:
    """The docker commands a shell line runs, in order: ("run", "create", "rm", "compose run", …; its arguments as written).
    Read word by word, as git_calls does: the same words in quotes, in a comment or an echo are no command."""
    out: list[tuple[str, list[str]]] = []
    words: list[str] = []
    for kind, text, subs in shell_pieces(bare):
        for sub in subs if level < DEEP else []:
            out += docker_calls(sub, level + 1)
        if kind == "word":
            words += [text] if text is not None else []
            continue
        while words and (words[0] in LEAD or re.match(r"\w+=", words[0])):
            words = words[1:]
        names, words, args = [os.path.basename(w) for w in words], [], words
        shell = next((i for i, n in enumerate(names[:-2]) if n in ("sh", "bash", "zsh") and re.fullmatch(r"-[a-z]*c", args[i + 1])
                      and (i == 0 or names[0] in BEFORE)), None)
        inner = args[1:2] if names[:1] in (["trap"], ["eval"]) else args[shell + 2:shell + 3] if shell is not None else []
        if inner:
            out += docker_calls(inner[0], level + 1) if level < DEEP else []
            continue
        at = next((i for i, n in enumerate(names) if n in ("docker", "docker-compose")), None)
        if at is None or at and names[0] not in BEFORE:
            continue
        said = "compose" if names[at] == "docker-compose" else ""
        i = at + 1
        while i < len(args):
            if args[i].startswith("-"):
                i += 2 if args[i] in (COMPOSE_VALUED if said == "compose" else DOCKER_VALUED) else 1
                continue
            said, i = f"{said} {args[i]}".strip(), i + 1
            if said not in ("container", "compose"):
                break
        out.append((said.replace("container ", ""), args[i:]))
    return out


def run_options(args: list[str], bare: str) -> tuple[dict[str, list[str]], str]:
    """({option: its values}, the image or the service) of a `docker run`; what stands after the image goes to the container. An
    option kept in a variable of the same line — `$L`, `"${L[@]}"` — is read there."""
    out: dict[str, list[str]] = {}
    args, left = list(args), 20
    while args:
        word = args.pop(0)
        var = re.fullmatch(r"\$\{?(\w+)(?:\[[@*]\])?\}?", word)
        if var and left:
            left -= 1
            set_ = re.search(rf"(?:^|[\s;&|(]){var[1]}=(\((?:[^()]|\$\([^()]*\))*\)|\"(?:\\.|[^\"\\])*\"|'[^']*'|[^\s;&|]+)", bare)
            text = set_[1] if set_ else ""
            text = text[1:-1].replace('\\"', '"') if text[:1] in ("(", '"', "'") else text
            args = [t for kind, t, _ in shell_pieces(text) if kind == "word" and t] + args
            continue
        if not word.startswith("-"):
            return out, word
        name, eq, value = word.partition("=")
        if not word.startswith("--"):   # -d, -dit, -dp 80:80, -p80:80, -l=a
            flags = re.match(r"-([ditPqT]*)(.?)(.*)", word, re.S)
            for f in flags[1]:
                out.setdefault("-" + f, []).append("")
            if not flags[2]:
                continue
            name, eq, value = "-" + flags[2], flags[3], flags[3].removeprefix("=")
        elif not eq and name in RUN_FLAGS:
            out.setdefault(name, []).append("")
            continue
        out.setdefault(name, []).append(value if eq else args.pop(0) if args else "")
    return out, ""


LABELS = ("dev-pipeline.project", "dev-pipeline.stage")
# the keys of pipeline/scripts/subsessions.py STAGES, the image check of deploy, the user's own: leftovers.py knows no other
STAGE_KEYS = ("brd", "srs", "db", "api", "arch", "scaffold", "stands", "ci", "design", "specs", "cases", "check", "plan", "work", "ui", "audit",
              "deploy", "ops", "close", "smoke", "user")


def unlabelled_container(bare: str) -> str:
    """What is wrong with the first `docker run` / `create` whose container outlives the command and does not say whose it is —
    each is judged by its own labels; one the same command removes later, or by a trap, does not outlive it. "" — nothing."""
    calls = docker_calls(bare) if "docker" in bare else []
    trap = re.search(r"\btrap\b", unquoted(bare))
    for i, (sub, args) in enumerate(calls):
        if sub not in ("run", "create", "compose run"):
            continue
        given, what = run_options(args, bare)
        if "--help" in given:
            continue
        once = "--rm" in given and given["--rm"][-1] != "false"
        if sub == "compose run":
            if not once:
                return f"`docker compose run {what}` leaves its container beside the stand's own: add --rm"
            continue
        if sub == "run" and once and not {"-d", "--detach"} & set(given):
            continue
        name = given.get("--name", [""])[-1]
        gone = [a for n, (s, rest) in enumerate(calls) if (trap or n > i) and (s == "rm" or once and s in ("stop", "kill"))
                for a in rest if not a.startswith("-")]
        if gone and (not name or "$" in name or any(a == name or "$" in a for a in gone)):   # a variable: which one, nobody can tell
            continue
        labels = dict(v.partition("=")[::2] for v in given.get("--label", []) + given.get("-l", []))
        lacks = [k for k in LABELS if not labels.get(k)]
        which = f"`docker {sub} {f'--name {name} ' if name else ''}{what}`"
        if lacks:
            return f"{which} has no {' and no '.join(lacks)}"
        if labels[LABELS[0]][0] not in "/$":
            return f"{which}: {LABELS[0]} is not the project's full path"
        stage = labels[LABELS[1]].rpartition("/")[2]
        if "$" not in stage and "`" not in stage and stage not in STAGE_KEYS:
            return f"{which}: `{stage}` in {LABELS[1]} is no stage's key ({', '.join(STAGE_KEYS)})"
    return ""


def decide(tool: str, inp: dict, cwd: str, *, branch: str = "", open_iteration: str | None = None,
           worktree_root: str | None = None, main_root: str | None = None, project: str = "",
           worktrees: list[str] | None = None, inner: str = "", gnu_sed: bool = False) -> str | None:
    """A refusal text, or None to let the call through. `inner` — the project's folder inside its repository."""
    if tool == "Bash":
        cmd = str(inp.get("command", ""))
        bare, bodies = heredocs(cmd)
        why = commit_issue(cmd, bare, bodies, branch, open_iteration)
        if why:
            return why
        if bad_sed(bare, gnu_sed):
            return deny(("`sed -i ''` on GNU sed: the empty word is read as the script and the script as a file. " if gnu_sed else
                         "`sed -i` without a suffix argument: BSD sed takes the next word as the backup suffix and corrupts "
                         "the file. ") + "Change files with the Edit tool; if a shell edit is unavoidable, "
                        "`sed -i.bak '…' file && rm file.bak` works on every system.")
        if writes_progress(bare, bodies):
            return deny("this command writes a progress file from the shell; the page the user watches is redrawn "
                        "only after Edit/Write or by the progress scripts. Change rows with Edit, the bar and count "
                        "with progress_set.py, a new section's bar with its --create "
                        "(pipeline → references/progress-keeping.md → How).")
        lacks = unlabelled_container(bare)
        if lacks:
            return deny(f"this container stays after the command, and nothing says whose it is, so no stage would remove it: {lacks}. A "
                        "one-off command: add --rm and drop -d. One that has to stay carries both labels, each `docker run` its own: "
                        f"--name <stand>-<what> --label dev-pipeline.project=\"{project or main_root or cwd}\" --label "
                        f"dev-pipeline.stage=<{open_iteration or 'version'}/stage> (stage=user for a stand the user asked for), "
                        "and is written into resume.md → «Запущено» (pipeline → references/handover-check.md → The stage's "
                        "leftovers).")
        if destructive(bare, cwd, worktree_root, main_root, worktrees):
            whose = f"Your own copy is {worktree_root}: clean only there; another agent's copy is cleaned by the agent that works in it. " \
                if worktree_root else "From the main folder only a stream's worktree may be cleaned: one that `git worktree list` shows " \
                "under .claude/worktrees or pipeline-work, or named wt-*. "
            return deny("git stash (of everything) / reset --hard / clean -f / checkout -- . / checkout -f in a folder that is not "
                        f"your own copy wipe uncommitted work of other agents and of the user. {whose}Elsewhere restore only the files you "
                        "changed, by name (`git checkout -- <file>`, `git stash push -- <paths>`), switch branches without -f, or ask the user "
                        "(work → references/run-hygiene.md → Executors in the shared tree).")
    paths = []   # the files the edit writes: Claude Code's file_path, or the headers of Codex's apply_patch
    if tool == "apply_patch":
        patch = inp if isinstance(inp, str) else str(inp.get("command") or inp.get("input") or "")
        paths = re.findall(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$", patch, re.M)
    elif tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        paths = [str(inp.get("file_path") or inp.get("notebook_path") or "")]
    if tool in ("Edit", "MultiEdit") and paths and PROGRESS_FILE.search(paths[0].replace(os.sep, "/")):
        new_text = " ".join(str(e.get("new_string") or "") for e in inp.get("edits", [])) if tool == "MultiEdit" \
            else str(inp.get("new_string") or "")
        if re.search(r"[█░]{20,}", new_text):
            return deny("this edit writes the progress bar by hand; one cell off and the bar lies — a hand-copied "
                        "bar came out 104 cells long with no percent. Change the row with Edit, then set the bar "
                        "and the count with python3 \"<pipeline skill folder>/scripts/progress_set.py\" <file> "
                        "<done> <total> [--section \"<heading>\"]; a section that has no bar yet gets one with --create "
                        "(pipeline → references/progress-keeping.md → How).")
    if worktree_root and main_root:
        for path in paths:
            if not path:
                continue
            path = os.path.join(cwd, path)   # a relative patch path is the worktree's; an absolute one stays
            real, wt, main = (os.path.realpath(p) for p in (path, worktree_root, main_root))
            inside = lambda root: real == root or real.startswith(root + os.sep)
            plans = os.path.normpath(os.path.join(main, inner, "documentation", "plans"))   # read and written in the main tree only: the worktree's copy is the branch's last commit
            work = os.path.join(main, ".git", "pipeline-work")   # the packet's DETAILS FILE, review packets, stream worktrees: refused 5 times (2.3.0)
            if inside(main) and not inside(wt) and not inside(plans) and not inside(work):
                return deny(f"you work in the worktree {worktree_root}, but this edit targets {path} in the main "
                            "tree. Use the same path inside the worktree (executor-catalog → "
                            "references/worker-prompt.md → RULES).")
    return None


def sweep_refusal(files: list[str]) -> str:
    shown = ", ".join(files[:6]) + (f" and {len(files) - 6} more" if len(files) > 6 else "")
    return deny(f"git commit names no paths, and the index already holds files this command did not add: {shown}. "
                "Sessions and executors of one project share this index, so the commit would take someone else's work. "
                "Commit your own files by name — git add -- <path> <path>, then git commit -m \"…\" -- <path> <path> — "
                "and leave the others staged (pipeline → references/parent-session.md → One tree, one index).")


RULES = [("commit-sweeps-index", "names no paths"), ("commit-chained", "chained to a test"), ("commit-on-main", "would land on"), ("merge-before-close", "is not closed (no tag"),
         ("plan-unit-trailer", "Plan-Unit"), ("sed-i", "sed -i"), ("progress-from-shell", "progress file from the shell"),
         ("wipe-shared-tree", "git stash (of everything)"), ("edit-outside-worktree", "you work in the worktree"),
         ("bar-by-hand", "progress bar by hand"), ("container-unlabelled", "nothing says whose it is")]


def log_refusal(project: str, tool: str, inp: dict, why: str) -> None:
    """One line per refusal outside the project, for reflect's «Отказы хука» (reflect/scripts/guard_report.py): how
    often each rule fires in real work, and the commands to judge whether a refusal was wrong."""
    import project_memory   # only now: the project's number costs a git call, and most calls are not refused
    store = project_memory.reports() / ".guard"
    store.mkdir(parents=True, exist_ok=True)
    rule = next((code for code, mark in RULES if mark in why), "other")
    what = inp if isinstance(inp, str) else str(inp.get("command") or inp.get("file_path") or inp.get("notebook_path") or "")
    # universal time with its zone: reflect's --since is in it, as the session logs are
    row = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "rule": rule, "tool": tool, "what": what[:240]}
    with project_memory.kept(store, Path(project), ".jsonl", write=True).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def commit_dir(cmd: str, cwd: str) -> str:
    """The folder whose repository the commit lands in: `git -C <dir> commit`, else the `cd <dir>` before it, else the
    session's cwd — a live refusal came from reading the branch of the session's folder while the command had changed
    into the project («cd <project> && … git commit» on the iteration branch)."""
    return os.path.join(cwd, next((folder for folder, sub, _ in git_calls(heredocs(cmd)[0]) if sub == "commit"), ""))


def git(cwd: str, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return ""


def common_dir(cwd: str) -> str:
    """The .git all worktrees of a repository share; "" outside a repository."""
    d = git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return os.path.realpath(d) if d else ""


CD = re.compile(r"(?:^|[;&|(\n])\s*cd\s+(\"[^\"$]+\"|'[^']+'|[^\s;&|$\"'`]+)")


def near(home: str, root: Path | None, cwd: str, top: str, main_root: str | None, paths: list[str], bare: str) -> str:
    """The project the call works in, told by the marks alone, no git: that of the file it edits, of the folder its command goes
    into, of the session's own. Only inside the session's repository (`root`); in a worktree — the same folder of the main one,
    for the plans live there. "" — no marks on the way."""
    if not root:
        return home if scope.active(home) else ""
    spots = paths or [folder for folder, _, _ in git_calls(bare) if "$" not in folder and not folder.startswith(MAIN_DIR)]
    spots += [m.strip("\"'") for m in CD.findall(bare)[:1]]
    same = lambda a, b: bool(a and b) and true_path(str(a)) == true_path(str(b))
    for spot in [*spots, cwd, home]:
        at = Path(os.path.realpath(os.path.join(cwd, os.path.expanduser(spot))))
        own = scope.repository(at)
        if same(own, root) or same(own, top) and same(root, main_root):
            found = scope.nearest(at, own)
            if found and scope.live(found):
                return str(root / found.relative_to(own))
    return ""


def candidates(home: str, root: Path | None, cwd: str, cmd: str) -> list[str]:
    """No marks on the way: every project of the repository the call may be about — one, when it is the only one there and the
    session stands above it, or when the command names its folder. This asks git."""
    found = scope.active(cwd if root and scope.repository(Path(cwd).resolve()) == root else home)
    named = [p for p in found if root and re.search(rf"(?<![\w-]){re.escape(p.relative_to(root).as_posix())}(?![\w.-])", cmd)]
    return [str(p) for p in (named if len(named) == 1 else found)]


def open_of(projects: list[str], cmd: str = "") -> str | None:
    """The open iteration the call may harm; of several projects — the one whose branch the command names, when it names any."""
    its = [v for v in map(open_iteration, projects) if v]
    named = re.findall(r"\biteration/(\d+(?:\.\d+)*)", cmd) if len(projects) > 1 else []
    return next((v for v in its if not named or v in named), None)


def open_iteration(project: str) -> str | None:
    plans = os.path.join(project, "documentation", "plans")
    try:
        vs = [v for v in os.listdir(plans) if re.fullmatch(r"\d+(\.\d+)*", v)
              and not os.path.exists(os.path.join(plans, v, "summary.md"))]
    except OSError:
        return None
    return max(vs, key=lambda v: [int(x) for x in v.split(".")]) if vs else None


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    tool, inp = data.get("tool_name", ""), data.get("tool_input") or {}
    # Codex runs a command in its own workdir; Claude Code names the project in CLAUDE_PROJECT_DIR
    cwd = (inp.get("workdir") if isinstance(inp, dict) else None) or data.get("cwd") or os.getcwd()
    # one process for the three; inside .git itself there is no top, and git stops there: it goes last
    own_git, common, top = (git(cwd, "rev-parse", "--path-format=absolute", "--absolute-git-dir", "--git-common-dir",
                                "--show-toplevel").split("\n") + ["", ""])[:3]
    is_worktree = bool(top) and own_git != os.path.realpath(common or "-")
    main_root = os.path.dirname(common) if is_worktree else None
    home = os.environ.get("CLAUDE_PROJECT_DIR") or main_root or top or cwd   # the session's folder; the plans live in the main tree
    root = scope.repository(Path(home).resolve())
    if root and scope.plugin_only(root):   # the plugin's own repository
        return
    cmd = str(inp.get("command", "")) if tool == "Bash" else ""
    paths = [str(inp[k]) for k in ("file_path", "notebook_path") if inp.get(k)] if isinstance(inp, dict) else []
    project = near(home, root, cwd, top, main_root, paths, heredocs(cmd)[0])
    projects = [project] if project else []
    if not project and (re.search(r"\b(?:git|sed)\b", cmd) or decide(tool, inp, cwd, worktree_root=top if is_worktree else None, main_root=main_root)):
        projects = candidates(home, root, cwd, cmd)
    if not projects:
        return
    project = projects[0] if len(projects) == 1 else ""
    branch, sweep = "", None
    if tool == "Bash" and re.search(r"\b(?:merge|fetch|update-ref|push|branch)\b", cmd):
        shared = common_dir(home)

        def branch_at(folder: str) -> str | None:   # main belongs to the repository, so its worktrees count too
            own = "$" in folder and OWN_WORKTREE.search(folder)
            known = folder.partition("$")[0]   # `/tmp/run-$(date +%s)`: the part before the variable says enough
            at = os.path.join(cwd, folder) if "$" not in folder else os.path.dirname(known) if os.path.isabs(known) else cwd
            if not shared or common_dir(at) != shared:
                return None
            return "" if own else git(at, "rev-parse", "--abbrev-ref", "HEAD")

        it = open_of(projects, cmd)
        tagged = bool(it) and bool(git(home, "rev-parse", "-q", "--verify", f"refs/tags/v{it}"))
        why = merge_issue(heredocs(cmd)[0], branch_at, it, tagged)
        if why:
            try:
                log_refusal(project or home, tool, inp, why)
            except Exception:
                pass
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                     "permissionDecisionReason": why}}, ensure_ascii=False))
            return
    if tool == "Bash" and "commit" in str(inp):
        target = commit_dir(str(inp.get("command", "")), cwd)
        # the iteration rule is about this project's repository only, not another one the command commits to
        if os.path.realpath(git(target, "rev-parse", "--show-toplevel") or "-") == \
                os.path.realpath(git(home, "rev-parse", "--show-toplevel") or "+"):
            branch = git(target, "rev-parse", "--abbrev-ref", "HEAD")
            gd = git(target, "rev-parse", "--absolute-git-dir")
            # a worktree has an index of its own; a merge, a pick or a rebase is concluded without paths
            if os.path.realpath(gd) == common_dir(target) and not any(os.path.exists(os.path.join(gd, n)) for n in (
                    "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")):
                staged = git(target, "-c", "core.quotepath=false", "diff", "--cached", "--name-only").splitlines()
                swept = sweeps_index(heredocs(str(inp.get("command", "")))[0], staged,
                                     git(target, "rev-parse", "--show-prefix"))
                if swept:
                    sweep = sweep_refusal(swept)
    worktrees = None
    if tool == "Bash" and any(
            wipes(sub, args, folder, cwd) for folder, sub, args in git_calls(heredocs(str(inp.get("command", "")))[0])):
        listed = git(cwd if is_worktree else home, "worktree", "list", "--porcelain")
        worktrees = [line[len("worktree "):] for line in listed.splitlines() if line.startswith("worktree ")] or None
    why = decide(tool, inp, cwd, branch=branch, open_iteration=open_of(projects) if branch else None,
                 worktree_root=top if is_worktree else None, main_root=main_root, project=project or f"<{' or '.join(projects)}>",
                 worktrees=worktrees, inner=os.path.relpath(project, root) if project and root else "",
                 gnu_sed=tool == "Bash" and bool(re.search(r"\bsed\s.*-i", str(inp.get("command", "")))) and gnu_sed()) or sweep
    if why:
        try:
            log_refusal(project or home, tool, inp, why)
        except Exception:
            pass
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": why}}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass  # a guard must never break the tool call it watches
