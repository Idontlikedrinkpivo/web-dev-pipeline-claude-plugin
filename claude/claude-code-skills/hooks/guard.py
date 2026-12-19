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
- Bash `git commit` without paths in a shared folder while the index holds files this command did not add — it would
  take another session's staged work into its own commit (commit e5a1fb2 took six files of unit U60, Project manager
  assistant 0.1.0); name the paths (pipeline → references/parent-session.md → One tree, one index);
- Bash `sed -i` without a suffix argument (`sed -i ''` and `sed -i.bak` pass) — BSD sed on macOS takes the next
  argument as the backup suffix and corrupts files; Edit instead;
- Bash that writes a progress file (documentation/plans/…/progress*.md, test-run.md, security-audit.md) by a
  redirect, tee, sed -i / perl -i or a Python heredoc — also when the same command runs a progress script — the page
  is redrawn only after Edit/Write or by the progress scripts (pipeline → references/progress-keeping.md → How). In
  Python what is judged is the file opened for writing, not a progress file the script only reads;
- Bash `git stash`, `git reset --hard`, `git clean`, `git checkout -- .` / `git restore .` in the main working tree
  — they wipe other agents' and the user's uncommitted work (run-hygiene → Executors in the shared tree);
- Edit / Write of a file outside the worktree the agent runs in — its edit lands in the main tree
  (executor-catalog → worker-prompt RULES);
- Edit of a progress file whose new text carries a bar (twenty or more █/░ cells) — the bar is set by
  progress_set.py; a hand-copied bar came out 104 cells long with no percent (pipeline → progress-keeping.md → How).

- Bash `docker run` / `docker create` that leaves a container behind (no `--rm`, or `-d`, and no removal in the command) without the labels of its project and
  stage: nobody could tell later whose it was — 61 such runs in Дашборд руководителя, a hand-started test database ran
  six hours beside the user's stand (pipeline → references/handover-check.md → The stage's leftovers).

Acts only in a pipeline project: documentation/.dev-pipeline.json or documentation/plans/ (as session-start.sh). Never fails the tool call on its own error. Each
refusal is also logged outside the project (~/.claude/dev-pipeline-feedback/.guard/<project>.jsonl), and reflect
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
from datetime import datetime
from pathlib import Path

# the tool as a command, not a word inside a file name: `git add vitest.config.ts` was refused as a test run
RUNNER = re.compile(r"(?<![\w./-])(?:npm (?:run )?(?:test|lint|typecheck)|npx (?:vitest|jest|tsc|eslint|playwright test)|"
                    r"pnpm (?:run )?(?:test|lint|typecheck)|yarn (?:test|lint|typecheck)|pytest|"
                    r"uv run (?:pytest|ruff|mypy)|ruff check|mypy|tsc|vitest)(?![\w.-])|\brun_check\.py\b")
COMMIT = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?commit\b")
CHAIN = re.compile(r"&&|\|\||;|\n")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n(.*?)\n\s*\2(?=\s|$|\))", re.S)
PROGRESS_FILE = re.compile(r"documentation/plans/[^/\s'\"]+/(?:progress[\w-]*\.md|test-run\.md|security-audit\.md)$")
PROGRESS_NAME = re.compile(r"^/?(?:progress[\w-]*|test-run|security-audit)\.md$")   # the end of a path joined in the code


def deny(why: str) -> str:
    return "dev-pipeline: " + why


def heredocs(cmd: str) -> tuple[str, list[str]]:
    """The command with its here-document bodies taken out, and the bodies."""
    bodies = [m.group(3) for m in HEREDOC.finditer(cmd)]
    return HEREDOC.sub("<<HEREDOC", cmd), bodies


def unquoted(cmd: str) -> str:
    return re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", "Q", cmd)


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
    if not COMMIT.search(bare):
        return None
    parts = [p for p in CHAIN.split(unquoted(bare)) if p.strip()]
    if len(parts) > 1 and any(RUNNER.search(p) for p in parts if not COMMIT.search(p)):
        return deny("git commit is chained to a test, lint or typecheck run in one command, so it lands before anyone "
                    "has read the output. Run the check first (run_check.py), read its summary, then commit in its own "
                    "call (work → references/run-hygiene.md → Commits).")
    if branch in ("main", "master") and open_iteration:
        return deny(f"this commit would land on {branch} while iteration {open_iteration} is open; every commit of "
                    f"the iteration goes on iteration/{open_iteration}. Switch with "
                    f"`python3 <pipeline>/scripts/open_iteration.py {open_iteration}` (it only switches) and commit "
                    "there (pipeline → One branch per iteration).")
    message = commit_message(cmd, bodies)
    if message and trailer_lost(message):
        return deny("git would not read this commit's `Plan-Unit:` line as a trailer (a blank line or another -m "
                    "splits it from the last paragraph), so the unit reads as unmapped. Put `Plan-Unit: "
                    "<version>/<id>` (on a fix branch: `fix/<name>`) and `Co-Authored-By:` together in the message's last paragraph, no blank line "
                    "between them (work → references/run-hygiene.md → Commits).")
    return None


MOVES_MAIN = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?(?:fetch\s+\.\s+\S+:(?:refs/heads/)?(?:main|master)\b"
                        r"|update-ref\s+refs/heads/(?:main|master)\b|push\s+\S+\s+\S*:(?:refs/heads/)?(?:main|master)\b)")
MERGE = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?merge(?![\w-])(?!\s+--abort)")   # not merge-base
TO_MAIN = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?(?:checkout|switch)\s+(?:-\S+\s+)*(?:main|master)\b")


def merge_issue(bare: str, branch: str, open_iteration: str | None, tagged: bool) -> str | None:
    """main/master moved — a local merge or fast-forward, a push to it — or the iteration branch deleted while the
    open iteration has no tag: the close (audit, summary, tag) has not run (pipeline → End of the pipeline). A
    command that tags the iteration first passes."""
    if not open_iteration or tagged or re.search(rf"\bgit\s+tag\s+(?:-\S+\s+)*v{re.escape(open_iteration)}\b", bare):
        return None
    drop = re.search(rf"\bgit\s+(?:-C\s+\S+\s+)?branch\s+(?:-\S+\s+)*-[dD]\w*\s+(?:\S+\s+)*"
                     rf"iteration/{re.escape(open_iteration)}(?![\w.])", bare)   # this iteration's branch only
    if MOVES_MAIN.search(bare) or drop or (MERGE.search(bare) and (branch in ("main", "master") or TO_MAIN.search(bare))):
        return deny(f"iteration {open_iteration} is not closed (no tag v{open_iteration}): moving main/master or "
                    "deleting the iteration branch now skips its close — the audit, the summary, the tag. Run "
                    "close_iteration.py, tell the user the steps it marks ✗ and ask «Слить как есть или сначала "
                    "закрыть итерацию?» (pipeline → End of the pipeline); merging as it is stays the user's, on GitHub.")
    return None


def bad_sed(cmd: str) -> bool:
    """`sed -i` written the GNU way: on macOS the next word becomes the backup suffix. `sed -i ''`, `sed -i.bak` pass."""
    for m in re.finditer(r"(?:^|[\s;&|(])sed\s+((?:-[A-Za-z]+\s+)*)-i(\S*)(?:\s+(\S+))?", cmd):
        if m.group(2):          # -i.bak, -i'' — a suffix attached
            continue
        if m.group(3) in ("''", '""'):
            continue
        return True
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
    var = {m[0]: m[1].strip("'\"") for m in re.findall(r"(?:^|[\s;&|])(\w+)=(\"[^\"]*\"|'[^']*'|[^\s;&|]+)", bare)}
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
    def one(m: re.Match) -> str:
        inner = m.group(0)[1:-1]
        return "Q" if re.search(r"[;&|\n]", inner) or "/" not in inner else inner.replace(" ", "_")
    return re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", one, cmd)


def destructive(bare: str) -> bool:
    """A stash of everything, reset --hard, clean -f or checkout of the whole tree run in the shared folder — not
    one run after `cd` into a worktree of its own or with `git -C` on one: resetting a stream's worktree `wt-c` was
    refused 3 times as if it were the main tree (ai-initiatives 2.3.0)."""
    in_own = False
    for seg in CHAIN.split(paths_kept(bare)):
        seg = seg.strip()
        cd = re.match(r"cd\s+(\S+)", seg)
        if cd:
            in_own = bool(OWN_WORKTREE.search(cd.group(1)))
            continue
        target = re.search(r"\bgit\s+-C\s+(\S+)", seg)
        if in_own or (target and OWN_WORKTREE.search(target.group(1))):
            continue
        for m in re.finditer(r"\bgit\s+(?:-C\s+\S+\s+)?stash\b([^|]*)", seg):
            rest = m.group(1).split()
            sub = rest[0] if rest and not rest[0].startswith("-") else "push"
            if sub in ("push", "save") and "--" not in rest:
                return True
        if re.search(r"\bgit\s+(?:-C\s+\S+\s+)?(?:reset\s+(?:\S+\s+)*--hard\b|clean\s+(?:\S+\s+)*-\w*f"
                     r"|checkout\s+(?:-q\s+)?(?:--\s+)?\.(?:\s|$)|restore\s+(?!.*--staged)(?:--\S+\s+)*\.(?:\s|$))", seg):
            return True
    return False


DOCKER_RUN = re.compile(r"(?:^|[;&|(]|\bthen|\bdo)\s*(?:\w+=\S*\s+)*(?:timeout\s+\S+\s+)?docker\s+(?:container\s+)?(run|create)\b(.*)")


def unlabelled_container(bare: str) -> bool:
    """A `docker run` / `create` whose container outlives the command and does not say whose it is; one the same command
    removes later, or by a trap, does not outlive it."""
    stays = False
    if re.search(r"\btrap\b[^\n]*\bdocker\s+(?:rm|stop|kill)\b", bare):
        return False
    for seg in CHAIN.split(paths_kept(re.sub(r"\\\n\s*", " ", bare))):
        m = DOCKER_RUN.search(seg.strip())
        if m and (m.group(1) == "create" or "--rm" not in m.group(2).split()
                  or re.search(r"\s(?:-[a-zA-Z]*d[a-zA-Z]*|--detach)(?=\s)", m.group(2))):
            stays = True
        elif re.search(r"\bdocker\s+(?:container\s+)?(?:rm|stop|kill)\b", seg):
            stays = False
    return stays


def decide(tool: str, inp: dict, cwd: str, *, branch: str = "", open_iteration: str | None = None,
           worktree_root: str | None = None, main_root: str | None = None, project: str = "") -> str | None:
    """A refusal text, or None to let the call through."""
    if tool == "Bash":
        cmd = str(inp.get("command", ""))
        bare, bodies = heredocs(cmd)
        why = commit_issue(cmd, bare, bodies, branch, open_iteration)
        if why:
            return why
        if bad_sed(bare):
            return deny("`sed -i` without a suffix argument: BSD sed on macOS takes the next word as the backup "
                        "suffix and corrupts the file. Change files with the Edit tool (or `sed -i ''` if a shell "
                        "edit is unavoidable).")
        if writes_progress(bare, bodies):
            return deny("this command writes a progress file from the shell; the page the user watches is redrawn "
                        "only after Edit/Write or by the progress scripts. Change rows with Edit, the bar and count "
                        "with progress_set.py, a new section's bar with its --create "
                        "(pipeline → references/progress-keeping.md → How).")
        if "dev-pipeline.project" not in bare and unlabelled_container(bare):
            return deny("this container stays after the command, and nothing says whose it is, so no stage would remove it. A "
                        "one-off command: add --rm and drop -d. One that has to stay: add --name <stand>-<what> "
                        f"--label dev-pipeline.project=\"{project or main_root or cwd}\" --label "
                        f"dev-pipeline.stage=<{open_iteration or 'version'}/stage> (stage=user for a stand the user asked for), "
                        "and write it into resume.md → «Запущено» (pipeline → references/handover-check.md → The stage's "
                        "leftovers).")
        if not worktree_root and destructive(bare) and "/.claude/worktrees/" not in bare:
            return deny("git stash (of everything) / reset --hard / clean -f / checkout -- . in the main working "
                        "tree wipe uncommitted work of other agents and of the user. Restore only the files you "
                        "changed, by name (`git checkout -- <file>`, `git stash push -- <paths>`), or ask the user "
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
            plans = os.path.join(main, "documentation", "plans")   # read and written in the main tree only: the worktree's copy is the branch's last commit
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


def host_home() -> Path:
    """The host's own folder: $CODEX_HOME, ~/.codex for the Codex build (its manifest is .codex-plugin), else
    ~/.claude."""
    if os.environ.get("CODEX_HOME"):
        return Path(os.environ["CODEX_HOME"])
    codex = (Path(__file__).resolve().parent.parent / ".codex-plugin").is_dir()
    return Path.home() / (".codex" if codex else ".claude")


def log_refusal(project: str, tool: str, inp: dict, why: str) -> None:
    """One line per refusal outside the project, for reflect's «Отказы хука» (reflect/scripts/guard_report.py): how
    often each rule fires in real work, and the commands to judge whether a refusal was wrong."""
    store = host_home() / "dev-pipeline-feedback" / ".guard"
    store.mkdir(parents=True, exist_ok=True)
    rule = next((code for code, mark in RULES if mark in why), "other")
    what = inp if isinstance(inp, str) else str(inp.get("command") or inp.get("file_path") or inp.get("notebook_path") or "")
    row = {"ts": datetime.now().isoformat(timespec="seconds"), "rule": rule, "tool": tool, "what": what[:240]}
    with (store / f"{Path(project).resolve().name}.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def commit_dir(cmd: str, cwd: str) -> str:
    """The folder whose repository the commit lands in: `git -C <dir> commit`, else the last `cd <dir>` before the
    commit, else the session's cwd — a live refusal came from reading the branch of the session's folder while the
    command had changed into the project («cd <project> && … git commit» on the iteration branch)."""
    bare = heredocs(cmd)[0]
    at = COMMIT.search(bare)
    if not at:
        return cwd
    m = re.search(r"\bgit\s+-C\s+(['\"]?)([^'\"\s]+)\1\s+commit\b", bare)
    if m:
        return os.path.join(cwd, os.path.expanduser(m.group(2)))
    cds = re.findall(r"(?:^|[;&|(]\s*)cd\s+(['\"]?)([^'\"\s;&|]+)\1", bare[: at.start()])
    return os.path.join(cwd, os.path.expanduser(cds[-1][1])) if cds else cwd


def git(cwd: str, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return ""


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
    top = git(cwd, "rev-parse", "--show-toplevel")
    is_worktree = bool(top) and git(cwd, "rev-parse", "--absolute-git-dir") != os.path.realpath(
        git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir") or "-")
    main_root = os.path.dirname(git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")) if is_worktree else None
    project = os.environ.get("CLAUDE_PROJECT_DIR") or main_root or top or cwd   # the stamp lives in the main tree
    doc = os.path.join(project, "documentation")   # a pipeline project: the stamp, or plans/ (as session-start.sh)
    if not (os.path.isfile(os.path.join(doc, ".dev-pipeline.json")) or os.path.isdir(os.path.join(doc, "plans"))):
        return
    branch, sweep = "", None
    if tool == "Bash" and re.search(r"\b(?:merge|fetch|update-ref|push|branch)\b", str(inp.get("command", ""))):
        cmd = str(inp.get("command", ""))
        target = commit_dir(cmd, cwd)
        if os.path.realpath(git(target, "rev-parse", "--show-toplevel") or "-") == \
                os.path.realpath(git(project, "rev-parse", "--show-toplevel") or "+"):
            it = open_iteration(project)
            tagged = bool(it) and bool(git(project, "rev-parse", "-q", "--verify", f"refs/tags/v{it}"))
            why = merge_issue(heredocs(cmd)[0], git(target, "rev-parse", "--abbrev-ref", "HEAD"), it, tagged)
            if why:
                try:
                    log_refusal(project, tool, inp, why)
                except Exception:
                    pass
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                         "permissionDecisionReason": why}}, ensure_ascii=False))
                return
    if tool == "Bash" and "commit" in str(inp):
        target = commit_dir(str(inp.get("command", "")), cwd)
        # the iteration rule is about this project's repository only, not another one the command commits to
        if os.path.realpath(git(target, "rev-parse", "--show-toplevel") or "-") == \
                os.path.realpath(git(project, "rev-parse", "--show-toplevel") or "+"):
            branch = git(target, "rev-parse", "--abbrev-ref", "HEAD")
            gd = git(target, "rev-parse", "--absolute-git-dir")
            # a worktree has an index of its own; a merge, a pick or a rebase is concluded without paths
            if not is_worktree and not any(os.path.exists(os.path.join(gd, n)) for n in (
                    "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")):
                staged = git(target, "-c", "core.quotepath=false", "diff", "--cached", "--name-only").splitlines()
                swept = sweeps_index(heredocs(str(inp.get("command", "")))[0], staged,
                                     git(target, "rev-parse", "--show-prefix"))
                if swept:
                    sweep = sweep_refusal(swept)
    why = decide(tool, inp, cwd, branch=branch, open_iteration=open_iteration(project) if branch else None,
                 worktree_root=top if is_worktree else None, main_root=main_root, project=project) or sweep
    if why:
        try:
            log_refusal(project, tool, inp, why)
        except Exception:
            pass
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": why}}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass  # a guard must never break the tool call it watches
