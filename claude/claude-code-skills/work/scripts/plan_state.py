"""Where a plan's execution stands, from git — what `work` reads before its first dispatch and after a compaction.

    python3 plan_state.py <documentation/plans/<version>/plan.md> [--base <branch>] [--range <BASE>]
    python3 plan_state.py <…/plan.md> --files U<n> [--tree <copy>] [--also <path>]…
                                                    what is changed and not committed against the unit's «Файлы»
    python3 plan_state.py <project folder>          no plan: on a branch fix/<name> — what is done there; on any other
                                                    branch — where a fix outside an iteration starts
    python3 plan_state.py <project folder> --review review-medium|review-hard [<file> …]
                                                    on a branch fix/<name>: the diff for the reviewer and the «Reviewed:»
                                                    line for the commit

Prints one line per fact:

    plan      the plan, its version, how many units it has
    where     the branch the done units are read from; a wrong branch or a linked worktree is named
    lint      plan/scripts/plan_lint.py over the plan: its mechanical errors stop the run like a failed gate
    review    the plan-review gate: plan-review.md says «Verdict: PASS» and its «checked:» line is the sha256 of
              plan.md as it is now — or why the gate does not pass (no review, another verdict, the plan changed)
    done      units with a «Plan-Unit: <version>/U<n>» trailer on the iteration branch (git log <base>..<branch>)
    todo      units without one, in plan order — the default scope of a run
    ready     todo units whose «Зависит от» are all done — what may be dispatched now
    waiting   todo units still waiting, with what they wait for
    other     the iteration's other trailers (review-fix-<n>, health-<n>, decision-<n>, verify-skill, stand,
              version, chat-<n>), so a run numbers its next one from here
    count     «<done> из <total>» — the numbers of the progress file's count line
    low-unreviewed  only when there are any: done units «Сложность: Low» that «Low-партии» of run-report.md does not list as
              reviewed («U3, U4 → <review file>»); an impl-ui unit has a review of its own. Between waves they are normal

--files prints `files` (the unit, how many files changed, in which folder), a line `outside` per changed file the unit's «Файлы»
does not list — with the other units of the plan that list it, for in a shared folder it may be a neighbour's work — and `untouched`,
the listed paths nothing was done to. New, deleted and both names of a renamed file count; the iteration's reports, the site
(the commit hook adds it), agents' notes and worktrees inside the folder do not. --tree — an executor's worktree (else the
plan's own tree); --also — a path added to the list by a decision the run report records. It changes nothing.

With --range <BASE> (code-review-full, Step 1: BASE is the HEAD the last whole review covered), three more lines map
every commit of BASE..HEAD to its «Plan-Unit: <version>/<kind>» trailer, read from the message body:

    range     BASE..HEAD and how many commits it holds
    mapped    each kind found in the range (U<n>, review-fix-<n>, health-<n>, decision-<n>, verify-skill, stand,
              version, chat-<n>) with its commit count — the run report must list each
    units     the plan's units with a U<n> trailer in the range — compare with the units the run report marks
              committed: one missing here, or one here the report lacks, means the report is stale
    unmapped  one line per commit with no trailer of this version, or with a kind outside that list or a U<n> the
              plan lacks: short sha, subject, files touched — read its diff with the rest. «fix/<name>» counts as mapped
              only when the commit came in by a merge: written straight on this branch it is not a fix made elsewhere.
              A squashed or fast-forwarded fix cannot be told from that and stays here too.
              The merge of a fix branch itself is left out when it changed no file; any other merge is listed.
              A patch released meanwhile and merged by its tag is mapped as v<version>, all of it: the stamp of its documents, its
              kit and the merge commit have no trailer, and its own close has looked at them

On a branch `fix/<name>` there is no plan and no version being built (work → references/chat-change.md): with the project
folder, or a plan path that does not exist, the lines are `fix` (the branch and where it starts: main, or the tag of a
closed version not merged yet), `done` (its commits with «Plan-Unit: fix/<name>»), `unmapped` (its commits without one),
`review` (whether the branch as committed is what the reviewer read) and `tree` (files not committed — a fix interrupted in
the middle).

--review ties the two together. It writes the diff from the branch's start — its documents and earlier fixes with it — to a
file for the reviewer and prints `line`, «Reviewed: <fingerprint> · <reviewer>», for the commit's last paragraph. <file> … are
the files of this fix not committed yet, new and deleted ones too; whatever else is changed here is named in `left`, never taken
in. The line is made with the diff, before the verdict: code changed after that — by a fix for a red test, by a later commit —
gives another fingerprint, and `review` says STALE. The fingerprint is of the changed lines and three around them, not of the
commits: a branch moved onto a newer main keeps it, unless main changed the lines beside. The site and the notes of
documentation/plans/ are not in it: they are rebuilt and filled in after the review.

On any other branch the project folder alone gives one line, `start`: is the last tagged version in the main branch?
`merged` — cut from the main branch; `not merged` — cut from the tag; `unknown` — the main branch changed the same files
since and holds no summary of the version, so git cannot tell a squash merge with later edits from a version that never came
in, or holds the summary but does not show the code the version changed after it: ask the user.

Done is read from the whole iteration branch, not from the run's start: a second run in the same iteration (units
appended to the plan after the first run, a fix plan) sees the first run's units as done and dispatches only the
new ones. A unit with a trailer is never dispatched again.

The plan is this copy's own: one reached by a link, or lying in another worktree of the repository than the one the script
runs in, is refused (exit 2) — its review and reports would be read from one branch and the commits from another.

Exit 0: the gate passes and the branch is the iteration's. Exit 2: something to do first (the lines say what) — low-unreviewed
too, once no unit is left in todo. With --files: 0 — nothing outside, 1 — something outside, 2 — it cannot be told.
Exit 1: the plan cannot be read. For a project folder: 0; on a branch fix/<name> 2 when what is committed was not reviewed, and
with --review 2 when there is no line to give. Standard library only.
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

UNIT = re.compile(r"^###\s+U(\d+)\.", re.M)
KINDS = re.compile(r"U\d+|review-fix-\d+|health-\d+|decision-\d+|verify-skill|stand|version|chat-\d+")
DEPS = re.compile(r"^\|\s*\*\*(?:Зависит от|Depends on)\*\*\s*\|(.*)\|\s*$", re.M)
SHA = re.compile(r"\b[0-9a-f]{64}\b")


def git(cwd: Path, *args: str) -> str:
    try:
        r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def raw(cwd: Path, *args: str, index: str = "") -> tuple:
    """(git's answer in bytes, None when it refused; its error). index — an index file of our own in place of the project's."""
    try:   # APART is written in git's path patterns, which a caller's GIT_LITERAL_PATHSPECS turns off
        r = subprocess.run(["git", "-C", str(cwd), "--no-literal-pathspecs", *args], capture_output=True, timeout=60,
                           env={**os.environ, **({"GIT_INDEX_FILE": index} if index else {})})
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, str(e)
    return (r.stdout if r.returncode == 0 else None), r.stderr.decode("utf-8", "replace").strip()


def has_ref(cwd: Path, ref: str) -> bool:
    return bool(git(cwd, "rev-parse", "--verify", "--quiet", ref + "^{commit}"))


def units_of(text: str) -> list:
    """[(n, [deps])] in plan order; a block runs from its «### U<n>.» heading to the next heading of level ≤ 3."""
    out = []
    marks = list(UNIT.finditer(text))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        nxt = re.search(r"^#{1,3}\s", text[m.end():end], re.M)
        block = text[m.end(): m.end() + nxt.start()] if nxt else text[m.end():end]
        d = DEPS.search(block)
        deps = sorted({int(x) for x in re.findall(r"\bU(\d+)\b", d.group(1))}) if d else []
        out.append((int(m.group(1)), deps))
    return out


def plan_lint():
    """plan/scripts/plan_lint.py: how a unit's block and its «Файлы» are read. Loaded when asked for, as after_work below."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plan" / "scripts"))
    import plan_lint as module
    return module


ID = r"U\d+(?:[`\s]*(?:[–—-]|…|\.\.+)[`\s]*U?\d+)?"                 # `U3`, `U3–U5`, `U3-5`
LISTED = re.compile(rf"({ID}(?:[`\s,/·+*]*(?:и\s+)?[`\s]*{ID})*)[`\s*]*→")


def in_batches(report: str, ids: list) -> set:
    """The units of `ids` that «Low-партии» of the run report lists as reviewed: «U3, U4 → <review file>», every run's line, a list
    too. Only the numbers right before an arrow count: words («ждёт партии U7», «хелпер понадобится U5») name no reviewed unit, a file's name neither."""
    out, on = set(), False
    for line in report.splitlines():
        label = re.match(r"[\s>#*_-]*Low-партии[\s*_]*[—–:-]*", line)
        if not label and re.match(r"\s*(?:\*\*|#|\|)", line):
            on = False
        on = on or bool(label)
        if not on:
            continue
        for part in (line[label.end():] if label else line).split(";"):
            part = re.sub(r"(?<![^\s`,])(?!U\d+(?:/U\d+)+(?![^\s`,]))[^\s`,]*(?:/|\.md)[^\s`,]*", " ", part)   # «U3/U4» is no path
            part = part.replace("->", "→")
            said = " ".join(LISTED.findall(part))
            if "→" not in part:
                said = "" if re.search(r"[^\W\d_]", re.sub(r"\bU\d+", "", part)) else part
            for a, b in re.findall(r"\bU(\d+)(?:[`\s]*(?:[–—-]|…|\.\.+)[`\s]*U?(\d+))?", said):
                out.update(n for n in ids if int(a) <= n <= int(b or a))
    return out


def low_unreviewed(plan: Path, text: str, done: list) -> list:
    field = lambda u, name: u["f"].get(name, "").strip("`* ")
    low = [u["id"] for u in plan_lint().units(text) if u["id"] in done and field(u, "Сложность").startswith("Low")
           and not field(u, "Исполнитель").startswith("impl-ui")]
    report = plan.parent / "run-report.md"
    seen = in_batches(report.read_text(encoding="utf-8", errors="replace"), low) if low and report.is_file() else set()
    return [n for n in low if n not in seen]


def unit_files(plan: Path, text: str, home: Path, asked: list) -> int:
    """The --files lines."""
    value = lambda name: [asked[i + 1] for i, a in enumerate(asked[:-1]) if a == name]
    lint, name = plan_lint(), (value("--files") or [""])[0].lstrip("Uu")
    us = lint.units(text)
    unit = next((u for u in us if str(u["id"]) == name), None)
    if not unit:
        print(f"files     which unit? --files U<n>, one of the plan's (got «{name}»)")
        return 2
    tree = Path((value("--tree") or [home])[0]).resolve()
    top = git(tree, "rev-parse", "--show-toplevel")
    if not top or value("--tree") and Path(top).resolve() != tree:
        print(f"files     {tree} is not the root of a working copy" + (f": it lies in {top}" if top else ""))
        return 2
    # both names of a moved file; the user's status.* settings and the index lock of a neighbour's git left alone
    out, why = raw(Path(top), "--no-optional-locks", "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all")
    if out is None:
        print(f"files     git does not answer in {top}: {why.splitlines()[0] if why else '?'}")
        return 2
    under = git(home, "rev-parse", "--show-prefix")   # home — the plan's folder: the project may be a folder of a bigger repository
    under = under[:under.rfind("documentation/plans/")] if "documentation/plans/" in under else ""
    short = lambda p: p[len(under):] if under and p.startswith(under) else p
    apart = ("documentation/plans/", "documentation/_web-docs/", ".pipeline-work/", "pipeline-work/", ".claude/worktrees/")
    changed = {}
    for row in out.decode("utf-8", "replace").split("\0"):
        if row and not row[3:].startswith(apart) and not short(row[3:]).startswith(apart):
            changed[row[3:]] = "new" if "?" in row[:2] or "A" in row[:2] else "deleted" if "D" in row[:2] else "changed"

    def listed(u: dict) -> set:
        """What files_of reads, and any other name in backticks that is a changed path: `docs/Мой отчёт.md`."""
        rest = {t.strip().rstrip("/") for t in re.findall(r"`([^`]+)`", u["f"].get("Файлы", ""))}
        return lint.files_of(u) | {t for t in rest if any(within(t, p, set()) for p in changed)}

    def within(one: str, path: str, folders: set) -> bool:
        """Whether a name of the list takes this path. `b.ts` after `dir/a.ts` is written by its name alone, as plan_lint reads it
        (folders — those the list names), unless the project's root has a file of that name: then it is that one."""
        root = Path(top) / under
        if not path.startswith(under):    # above a project that lies in a subfolder: a name the project has too means the project's
            first = one.split("/")[0]
            return "*" not in first and not (root / first).exists() and lint.covers({one}, path)
        folder, _, name = short(path).rpartition("/")
        return (lint.covers({one}, path) or lint.covers({one}, short(path))
                or name == one and folder in folders and not (root / one).exists() and under + one not in changed)

    folders = lambda names: {n.rsplit("/", 1)[0] for n in names if "/" in n}
    mine = listed(unit) | {re.sub(r"^\./", "", p).rstrip("/") for p in value("--also")}
    outside = [p for p in sorted(changed) if not any(within(one, p, folders(mine)) for one in mine)]
    others = {u["id"]: listed(u) for u in us if u is not unit}
    print(f"files     U{unit['id']} · {len(changed)} changed in {top}")
    for p in outside:
        whose = [f"U{n}" for n, names in others.items() if any(within(one, p, folders(names)) for one in names)]
        print(f"outside   {p} — {changed[p]}" + (f" · in «Файлы» of {', '.join(whose)}" if whose else ""))
    if not outside:
        print("outside   —")
    print("untouched " + (", ".join(sorted(one for one in mine if not any(within(one, p, folders(mine)) for p in changed))) or "—"))
    return 1 if outside else 0


def not_own(plan: Path) -> str:
    """Why this plan is not the one of the copy the script runs in; "" — it is. Another project's plan, or a run from a folder outside
    git, is the caller's business; a project reached whole by a link (/tmp on macOS) is itself."""
    top = lambda at: git(at, "rev-parse", "--path-format=absolute", "--show-toplevel", "--git-common-dir").split("\n")
    held, real, here = top(plan.parent.parent.parent), top(plan.resolve().parent), top(Path.cwd())
    where = next((p for p in (plan, plan.parent, plan.parent.parent) if p.is_symlink()), None)
    if where:
        return f"{where} is a link to {where.resolve()}"
    for a in (held, here):
        if len(real) == len(a) == 2 and a[1] == real[1] and a[0] != real[0]:
            return f"it lies in {real[0]}, and this copy is {a[0]}"
    return ""


def review_gate(plan: Path) -> tuple:
    """(ok, line) for plan-review.md beside the plan."""
    rv = plan.parent / "plan-review.md"
    if not rv.exists():
        return False, "review    none — plan-review.md is missing: run plan-review before the first dispatch"
    head = rv.read_text(encoding="utf-8", errors="replace").splitlines()[:6]
    verdict = ""
    if head and head[0].strip().lower().startswith("verdict:"):
        verdict = head[0].split(":", 1)[1].strip().split()[0].strip("`*·") if head[0].split(":", 1)[1].strip() else ""
    if verdict.upper() != "PASS":
        return False, f"review    {verdict or 'no verdict line'} — plan-review did not pass: run its rounds first"
    checked = next((SHA.search(l).group(0) for l in head if l.strip().lower().startswith("checked:") and SHA.search(l)), "")
    now = hashlib.sha256(plan.read_bytes()).hexdigest()
    if not checked:
        return False, ("review    PASS without a «checked:» line — the review predates the plan's hash: "
                       "run plan-review again over plan.md as it is now")
    if checked != now:
        return False, (f"review    STALE — plan.md changed after plan-review (checked {checked[:12]}, now {now[:12]}): "
                       "run plan-review again before any dispatch")
    return True, f"review    PASS · checked {now[:12]} = plan.md"


# written after the review and read by no reviewer; at any depth, for the project may be a folder of a bigger repository
APART = (":(top)", ":(top,exclude,glob)**/documentation/_web-docs/**", ":(top,exclude,glob)**/documentation/plans/**")
REVIEWED = re.compile(r"^Reviewed:\s*([0-9a-f]{16})\b\W*(\S*)", re.M)


def fix_start(cwd: Path, base: str = "") -> tuple:
    """(the commit a branch fix/<name> starts from, the name of what it was cut from)."""
    refs = [base] if base else main_refs(cwd)[::-1]
    # both together: the branch is cut from origin/main, and a local main that lags behind would add the colleagues' commits to it
    start = git(cwd, "merge-base", "HEAD", *refs) if refs else ""
    base = next((r for r in refs if git(cwd, "merge-base", "HEAD", r) == start), refs[0] if refs else "")
    tag = git(cwd, "describe", "--tags", "--abbrev=0", "--match", "v[0-9]*", "HEAD")
    # cut from the tag of a version main does not have yet: counted from main, that version's own commits read as the fix's
    if tag and (not start or git(cwd, "merge-base", start, tag) == start != git(cwd, "rev-parse", tag + "^{commit}")):
        start, base = git(cwd, "rev-parse", tag + "^{commit}"), tag
    return start, base


def fingerprint(cwd: Path, start: str, tree: str) -> str:
    """What changed between the two, in 16 digits; "" — nothing. Every option is set here: the user's diff.* settings would give the
    same change another text. Line numbers and blob ids go, or a branch moved onto a newer main would never match; a binary file has
    nothing but its ids. git patch-id drops whitespace, and in Python an indent is code."""
    out, _ = raw(cwd, "-c", "core.quotepath=on", "-c", "diff.suppressBlankEmpty=false", "-c", "core.attributesFile=/dev/null", "diff-tree", "-r", "-p",
                 "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames", "--no-relative", "--full-index", "-U3", "--inter-hunk-context=0",
                 "--diff-algorithm=myers", "--indent-heuristic", "--src-prefix=a/", "--dst-prefix=b/", "--submodule=short",
                 "--ignore-submodules=none", "-O/dev/null", start, tree, "--", *APART)
    if not out:
        return ""
    h, ids = hashlib.sha256(), b""
    for line in out.split(b"\n"):   # a line of a file starts with a space, + or -: these three are git's own
        if line.startswith(b"index "):
            ids = line
            continue
        h.update((ids + line if line.startswith(b"Binary files ") else b"@@" if line.startswith(b"@@") else line) + b"\n")
    return h.hexdigest()[:16]


def review_line(cwd: Path, branch: str, start: str) -> tuple:
    """(ok, line): whether what is committed on the branch is what the last recorded review read."""
    now = fingerprint(cwd, start, "HEAD") if start else ""
    if not now:
        return True, "review    — nothing to review on the branch"
    log = [c.strip("\n").split("\x1f", 2) for c in git(cwd, "log", "--format=%h%x1f%s%x1f%B%x1e", f"{start}..HEAD").split("\x1e") if c.strip()]
    at = next((i for i, c in enumerate(log) if REVIEWED.search(c[2])), None)
    said, who = REVIEWED.search(log[at][2]).groups() if at is not None else ("", "review-medium")
    if said == now:
        return True, f"review    ok — {who} read the branch as it is committed"
    who = who or "review-medium"
    again = (f"`plan_state.py <project folder> --review {who}`, code-review-unit over the file it names, then the line it prints beside "
             f"«Plan-Unit: {branch}» in a commit (nothing left to commit — `git commit --allow-empty`)")
    if at is None:
        return False, ("review    none — no commit here has a «Reviewed:» line: the code is not committed yet, or nothing says it was reviewed "
                       f"(a fix begun under an older plugin has no such line). Code already committed: {again}")
    came = "; ".join(f"{c[0]} {c[1]}" for c in log[:at])
    return False, (f"review    STALE — " + (f"after the review recorded in {log[at][0]} came {came}" if came else
                   f"{log[at][0]} is not what its reviewer read: the code changed between the review and the commit, a file was left out, or "
                   "the branch was moved onto lines changed beside") + f". Review again: {again}")


def open_version(cwd: Path) -> str:
    """The iteration open in this checkout, "" — none: a fix made between versions."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline" / "scripts"))
    import project_memory
    import project_scope
    here = cwd.resolve()
    top = project_scope.repository(here)
    return project_memory.current(top and project_scope.nearest(here, top) or here) or ""


def for_review(cwd: Path, branch: str, base: str, who: str, files: list) -> int:
    """The --review lines. The branch with these files is put together in an index of its own, so nothing the user has staged moves."""
    if not branch.startswith("fix/"):
        print(f"review    only for a branch fix/<name>, here is {branch}: elsewhere the diff is built by code-review-unit, Step 1")
        return 2
    if who not in ("review-medium", "review-hard"):
        print(f"review    who reviews comes first: --review review-medium|review-hard <file> … (got «{who}»)")
        return 2
    start, base = fix_start(cwd, base)
    if not start:
        print("review    no main branch and no version tag here, so the branch has no start: name it with --base <branch>")
        return 2
    with tempfile.TemporaryDirectory(prefix="dev-pipeline-review-") as t:
        index = str(Path(t) / "index")
        raw(cwd, "read-tree", "HEAD", index=index)
        if files:   # literally: the brackets of src/app/[id]/ are a name
            done, why = raw(cwd, "--literal-pathspecs", "add", "-A", "--", *files, index=index)
            if done is None:
                print(f"review    git does not take these files: {why.splitlines()[0] if why else '?'}")
                return 2
        tree = (raw(cwd, "write-tree", index=index)[0] or b"").decode().strip()
    mark = fingerprint(cwd, start, tree) if tree else ""
    if not mark:
        print(f"review    nothing differs from {base}: name the files of the fix after the reviewer")
        return 2
    folder = Path(git(cwd, "rev-parse", "--absolute-git-dir"))
    common = git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    path = (Path(common) if common else folder) / "pipeline-work" / open_version(cwd) / (branch.replace("/", "-") + ".diff")
    path.parent.mkdir(parents=True, exist_ok=True)
    diff = lambda *a: raw(cwd, "-c", "core.quotepath=off", "diff", "--no-ext-diff", "--no-color", "--no-relative", "--src-prefix=a/", "--dst-prefix=b/",
                          *a, start, tree, "--", *APART)[0] or b""
    path.write_bytes(diff("--stat") + b"\n" + diff("-U10"))
    names = lambda out: {x.decode("utf-8", "replace") for x in (out or b"").split(b"\0") if x}
    taken = names(raw(cwd, "diff-tree", "-r", "-z", "--name-only", "--no-renames", "--no-relative", "HEAD", tree)[0])
    here = {x[3:] for x in names(raw(cwd, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", "--", *APART)[0])}
    left = sorted(here - taken)
    print(f"fix       {branch} · from {base}")
    print(f"diff      {path} · {len(diff('--name-only').splitlines())} files — what the reviewer reads: the branch from its start with the files named")
    print("left      " + (", ".join(left[:12]) + (f" and {len(left) - 12} more" if len(left) > 12 else "") +
                          " — changed here and not named: somebody else's, or forgotten" if left else "—"))
    print(f"line      Reviewed: {mark} · {who}")
    return 0


def fix_lines(cwd: Path, branch: str, base: str) -> tuple:
    """(ok, the state of a branch fix/<name>): there is no plan to compare with, so git alone answers."""
    start, base = fix_start(cwd, base)
    log = git(cwd, "log", "--reverse", "--format=%h%x1f%s%x1f%B%x1e", *([f"{start}..HEAD"] if start else ["-n", "50"]))
    done, stray = [], []
    for c in [c.strip("\n").split("\x1f", 2) for c in log.split("\x1e") if c.strip()]:
        mine = re.search(rf"^Plan-Unit:\s*{re.escape(branch)}\s*$", c[2], re.M)
        (done if mine else stray).append(f"{c[0]} {c[1]}")
    dirty = git(cwd, "status", "--porcelain").splitlines()
    ok, reviewed = review_line(cwd, branch, start)
    return ok, [f"fix       {branch} · from {base or '?'} · no plan on a fix branch: work → references/chat-change.md",
                f"done      {len(done)}" + (" — " + "; ".join(done) if done else ""),
                "unmapped  " + ("; ".join(stray) + f" — no «Plan-Unit: {branch}»" if stray else "—"),
                reviewed,
                "tree      " + (f"{len(dirty)} files not committed — finish or restore them first" if dirty else "clean")]


def main_refs(cwd: Path) -> list:
    """The main branch as it stands here: on the remote first (a merge lands there before a pull), then the local one."""
    head = git(cwd, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD")
    names = ["main", "master"] + ([head[len("origin/"):]] if head.startswith("origin/") else [])
    name = next((n for n in names if has_ref(cwd, f"refs/remotes/origin/{n}") or has_ref(cwd, f"refs/heads/{n}")), "")
    return [r for r in (f"origin/{name}", name) if name and has_ref(cwd, r)]


def after_work():
    """pipeline/scripts/after_work.py: which files count as code, and how two commits of it differ. Loaded when asked for: the
    other modes of this script do without it."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline" / "scripts"))
    import after_work as module
    return module


def late_code(cwd: Path, tip: str, version: str, ref: str) -> list | None:
    """The files of code the version changed after the summary that `ref` holds; None — no summary of it has ever been there. The
    summary is committed before the full test set and the fixes that follow it, so a branch merged in between brings the
    summary without them. The history is asked, not the tree: the folder may have been cleared since."""
    page = f"documentation/plans/{version}/summary.md"
    texts = lambda at: [(c, git(cwd, "rev-parse", "-q", "--verify", f"{c}:./{page}"))
                        for c in git(cwd, "log", "--reverse", "--topo-order", "--format=%H", at, "--", page).split()]
    there = {blob for _, blob in texts(ref) if blob}
    if not there:
        return None
    first: dict = {}   # each text of the summary → the version's first commit with it
    for c, blob in texts(tip):
        first.setdefault(blob, c)
    if not first:   # tagged before its summary: what came in with the summary came after the tag
        return []
    # the newest text that is in main tells how far the version had gone when it was merged; none of them is there (written anew
    # while merging) — count from the first
    held = [c for blob, c in first.items() if blob in there] or list(first.values())[:1]
    return after_work().changed(cwd, held[-1], tip)


def came_in(cwd: Path, tip: str, version: str, ref: str) -> bool | None:
    """Whether a closed version is in the main branch `ref`; None — git cannot tell. tip: its tag, or its branch while it has
    none. open_iteration.py asks the same before it cuts the next iteration."""
    if git(cwd, "merge-base", tip, ref) == git(cwd, "rev-parse", tip + "^{commit}"):
        return True
    if git(cwd, "merge-tree", "--write-tree", ref, tip).split("\n")[0] == git(cwd, "rev-parse", f"{ref}^{{tree}}"):
        return True
    # the summary comes in with the version by any merge, a squash too, whatever is edited after; it speaks for the code that was
    # there when it was written, not for the fixes made later
    late = late_code(cwd, tip, version, ref)
    if late == []:
        return True
    fork = git(cwd, "merge-base", ref, tip)   # a squash or a rebase of the version would have touched its files there
    if late and fork:
        # the fixes came in too when there was a commit in `ref` to which merging the version adds no code: later edits of the same
        # lines hide that today, not then. The commit that completed the version touched one of these files; 50 is a bound on time
        for c in git(cwd, "--literal-pathspecs", "log", "--reverse", "--topo-order", "--format=%H", f"{fork}..{ref}", "--",
                     f"documentation/plans/{version}/summary.md", *late).split()[:50]:
            both = git(cwd, "merge-tree", "--write-tree", c, tip)   # "" — a conflict: proves nothing
            if both and after_work().changed(cwd, c, both) == []:
                return True
    own = set(git(cwd, "diff", "--name-only", fork, tip).splitlines()) if fork else set()
    since = set(git(cwd, "log", "--no-merges", "--name-only", "--format=", f"{fork}..{ref}").splitlines()) if fork else set()
    return None if not own or own & since else False


def files_named(files: list) -> str:
    return ", ".join(files[:5]) + (f" and {len(files) - 5} more" if len(files) > 5 else "")


def start_line(cwd: Path) -> str:
    """Where a fix outside an iteration is cut from. A wrong «not merged» cuts it without the fixes made since, a wrong
    «merged» without the version itself — so anything git does not settle is a question."""
    refs = main_refs(cwd)
    if not refs:
        return "start     unknown — no main branch found here: ask the user which branch holds the released code"
    tags = [t for t in git(cwd, "tag", "--list", "v*").split() if re.fullmatch(r"v\d+\.\d+\.\d+", t)]
    if not tags:
        return f"start     {refs[0]} — no version is tagged here"
    tag = max(tags, key=lambda t: tuple(int(x) for x in t[1:].split(".")))
    found = [(ref, came_in(cwd, tag, tag[1:], ref)) for ref in refs]
    for ref, there in found:
        if there:
            return f"start     {ref} — {tag} is merged there"
    late = next(((ref, files) for ref, there in found if (files := late_code(cwd, tag, tag[1:], ref))), None)
    if late:
        ref, files = late
        said = f"{ref} holds the summary of {tag}, not the code {tag} changed after it ({files_named(files)})"
        if dict(found)[ref] is False:
            return f"start     {tag} — {said}: merged before its last fixes, a fix from {ref} would lack them"
        return (f"start     unknown — {said} — or git cannot see it there: merged before its last fixes, or whole, with a conflict settled "
                f"by hand. Ask the user, naming the files: «Версия {tag[1:]} слита в {ref.split('/')[-1]} вместе с последними исправлениями?»")
    for ref, there in found:
        if there is None:
            return (f"start     unknown — {ref} changed the files of {tag} after their common commit: a squash merge with later "
                    f"edits, or {tag} never came in. Ask the user: «Версия {tag[1:]} уже слита в {ref.split('/')[-1]}?»")
    return f"start     {tag} — not merged into {refs[0]}: a fix from there would lack this version"


def range_lines(cwd: Path, version: str, base: str, plan_ids: list) -> list:
    """The --range lines: every commit of base..HEAD mapped to its trailer kind, or named as unmapped."""
    if not has_ref(cwd, base):
        return [f"range     {base} is not a commit here — pass the BASE the run report records"]
    log = git(cwd, "log", f"{base}..HEAD", "--format=%h%x1f%s%x1f%B%x1e")
    straight = set(git(cwd, "log", "--first-parent", f"{base}..HEAD", "--format=%h").split())
    merges = set(git(cwd, "log", "--merges", f"{base}..HEAD", "--format=%h").split())
    commits = [c.strip("\n").split("\x1f", 2) for c in log.split("\x1e") if c.strip()]
    patch: dict = {}   # a commit of a version merged in → its tag
    for tag in [t for t in git(cwd, "tag", "--merged", "HEAD", "--sort=v:refname", "--list", "v*").split() if re.fullmatch(r"v\d+\.\d+\.\d+", t)]:
        tip = git(cwd, "log", "-1", "--format=%h", tag)
        if tip not in straight:   # the tag of a version this one stands on is on the branch's own line: that is no merge
            patch.update({s: patch.get(s, tag) for s in git(cwd, "log", f"{base}..{tag}", "--format=%h").split() if s not in straight})
            patch.update({m: tag for m in straight & merges if git(cwd, "log", "-1", "--format=%h", f"{m}^2") == tip})
    kinds: dict = {}
    units = set()
    unmapped = []
    for sha, subject, body in commits:
        if sha in patch:
            kinds[patch[sha]] = kinds.get(patch[sha], 0) + 1
            continue
        found = re.findall(rf"^Plan-Unit:\s*{re.escape(version)}/(\S+)\s*$", body, re.M)
        # a fix made on its own branch and merged while the iteration ran: it is not on this branch's own line
        fixed = [] if sha in straight else re.findall(r"^Plan-Unit:\s*(fix/\S+)\s*$", body, re.M)
        for k in fixed:
            kinds[k] = kinds.get(k, 0) + 1
        good = [k for k in found if KINDS.fullmatch(k) and not (k[0] == "U" and int(k[1:]) not in plan_ids)]
        for k in good:
            kind = "U<n>" if k.startswith("U") else re.sub(r"-\d+$", "-<n>", k)
            kinds[kind] = kinds.get(kind, 0) + 1
            if k.startswith("U"):
                units.add(int(k[1:]))
        if not good and not fixed:
            files = [f for f in git(cwd, "show", "--name-only", "--format=", "-z", sha).split("\0") if f]
            if files and all(re.search(r"(?:^|/)documentation/(?:plans/|\.dev-pipeline\.json$)", f) for f in files):   # the project may be a subfolder
                continue   # the iteration's reports, or the user's answers kept for it (how transitions are asked) — no unit of the run
            if not files and sha in merges:
                brought = [b.split("\x1f") for b in git(cwd, "log", "--no-merges", "--format=%h%x1f%B%x1e", f"{sha}^1..{sha}").split("\x1e") if b.strip()]
                if all(b[0].strip() in patch or re.search(r"^Plan-Unit:\s*fix/\S+\s*$", b[1], re.M) for b in brought):
                    continue   # the merge of a fix branch or of a patch: its commits are mapped above, it changed nothing itself
            why = f" · trailer {', '.join(found)} is not a kind of this run" if found else ""
            unmapped.append(f"unmapped  {sha} {subject} — {len(files)} files{why}")
    out = [f"range     {base}..HEAD · {len(commits)} commits",
           "mapped    " + (" · ".join(f"{k} ×{n}" for k, n in sorted(kinds.items())) or "—"),
           "units     " + (" ".join(f"U{n}" for n in plan_ids if n in units) or "—")]
    return out + (unmapped or ["unmapped  —"])


def main() -> int:
    args = sys.argv[1:]
    asked = args[args.index("--review") + 1:] if "--review" in args else None   # the reviewer and the files
    args = args[:args.index("--review")] if asked is not None else args
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args else 1
    plan = Path(os.path.abspath(args[0]))  # not resolved: a link to another copy's plan is to be seen (not_own)
    base = args[args.index("--base") + 1] if "--base" in args and args.index("--base") + 1 < len(args) else ""
    rbase = args[args.index("--range") + 1] if "--range" in args and args.index("--range") + 1 < len(args) else ""
    version = plan.parent.name
    cwd = plan if plan.is_dir() else plan.parent
    if not cwd.exists():
        cwd = Path.cwd()

    gitdir = git(cwd, "rev-parse", "--absolute-git-dir")
    common = git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")  # git ≥ 2.31
    if not common and gitdir:
        rel = git(cwd, "rev-parse", "--git-common-dir")
        common = str((cwd / rel).resolve()) if rel else gitdir
    linked = bool(gitdir and common and Path(gitdir).resolve() != Path(common).resolve())
    main_tree = ""
    if linked:
        wl = git(cwd, "worktree", "list", "--porcelain").splitlines()
        main_tree = wl[0][len("worktree "):] if wl and wl[0].startswith("worktree ") else str(Path(common).parent)

    if "--files" in args and not plan.is_file():
        print(f"plan      not found: {plan} — --files compares with a unit of the plan")
        return 2
    if asked is not None or not plan.is_file():
        here = git(cwd, "rev-parse", "--abbrev-ref", "HEAD")
        if here == "HEAD":   # detached: the fix branch whose tip this is
            tips = git(cwd, "for-each-ref", "--points-at", "HEAD", "--format=%(refname)", "refs/heads/fix/",
                       "refs/remotes/origin/fix/").splitlines()
            here = re.sub(r"^refs/(heads|remotes/origin)/", "", tips[0]) if tips else here
        if asked is not None:
            return for_review(cwd, here, base, asked[0] if asked else "", asked[1:])
        if here.startswith("fix/"):
            ok, lines = fix_lines(cwd, here, base)
            print("\n".join(lines))
            return 0 if ok else 2
        if plan.is_dir() and has_ref(cwd, "HEAD"):
            print(start_line(cwd))
            return 0
        print(f"plan      not found: {plan}")
        if linked:
            print(f"where     this session runs in a linked worktree ({Path.cwd()}); the plan is not committed on this "
                  f"branch yet, so it lives in the main working tree {main_tree} — open the session there")
        return 1

    foreign = not_own(plan)
    if foreign:
        print(f"plan      {plan} is not this copy's own: {foreign}. Its reviews and reports would be read from there, the commits from "
              f"here.\n          The version is built in that copy — run this there. It is built here — take the link away if there is one, copy "
              f"the folder {version}/ into documentation/plans/ of this copy and commit it on iteration/{version} by its paths "
              "(git add -- …), sessions.md left out (work → references/run-hygiene.md → Finishing an older iteration while a newer one is open)")
        return 2
    text = plan.read_text(encoding="utf-8", errors="replace")
    if "--files" in args:
        return unit_files(plan, text, cwd, args[1:])
    units = units_of(text)
    if not units:
        print(f"plan      {plan} · version {version} · no «### U<n>.» unit found")
        return 1
    print(f"plan      {plan} · version {version} · units {len(units)}")

    problems = 0
    lint = Path(__file__).resolve().parents[2] / "plan" / "scripts" / "plan_lint.py"
    if lint.exists():
        r = subprocess.run([sys.executable, str(lint), str(plan)], capture_output=True, text=True)
        last = (r.stdout.strip().splitlines() or ["?"])[-1]
        if r.returncode:
            problems += 1
            print(f"lint      {last} — fix the plan (plan_lint.py prints each line), then plan-review again")
        else:
            print(f"lint      {last}")
    branch = f"iteration/{version}"
    head = git(cwd, "rev-parse", "--abbrev-ref", "HEAD")
    ref = branch if has_ref(cwd, branch) else "HEAD"
    if not base:
        base = next((b for b in ("main", "master", "origin/main", "origin/master") if has_ref(cwd, b)), "")
    rng = f"{base}..{ref}" if base and git(cwd, "rev-parse", base) != git(cwd, "rev-parse", ref) else ref
    where = f"where     done read from {rng}"
    if linked and head == branch:
        where += (" · a linked worktree on the iteration's own branch — finishing an older iteration "
                  "(work → references/run-hygiene.md); one stand per machine")
    elif linked:
        where += (f" · this session runs in a linked worktree on {head or '?'}, not {branch}; the iteration's files "
                  f"live in {main_tree} — stop and open the session there")
        problems += 1
    elif head != branch:
        where += f" · HEAD is on {head or '?'}, not {branch} — switch to it before the first dispatch"
        problems += 1
    print(where)

    ok, line = review_gate(plan)
    print(line)
    problems += 0 if ok else 1

    log = git(cwd, "log", rng, "--format=%B")
    trailers = re.findall(rf"^Plan-Unit:\s*{re.escape(version)}/(\S+)\s*$", log, re.M)
    done_ids = {int(t[1:]) for t in trailers if re.fullmatch(r"U\d+", t)}
    other = sorted({t for t in trailers if not re.fullmatch(r"U\d+", t)})
    plan_ids = [n for n, _ in units]
    done = [n for n in plan_ids if n in done_ids]
    todo = [n for n in plan_ids if n not in done_ids]
    deps = dict(units)
    ready = [n for n in todo if all(d in done_ids for d in deps[n])]
    waiting = [n for n in todo if n not in ready]
    unknown = sorted(done_ids - set(plan_ids))

    def ids(xs: list) -> str:
        return " ".join(f"U{n}" for n in xs) or "—"

    print(f"done      {len(done)} — {ids(done)}" + (f" · trailers of units not in the plan: {ids(unknown)}" if unknown else ""))
    print(f"todo      {len(todo)} — {ids(todo)}")
    print(f"ready     {ids(ready)}")
    print("waiting   " + ("; ".join(f"U{n} ← {ids([d for d in deps[n] if d not in done_ids])}" for n in waiting) or "—"))
    print(f"other     {' '.join(other) or '—'}")
    print(f"count     {len(done)} из {len(units)}")
    low = low_unreviewed(plan, text, done)
    if low:
        print(f"low-unreviewed {ids(low)} — committed, and «Low-партии» of run-report.md does not list them as reviewed («U3, U4 → <review "
              "file>»): the next Low batch takes them (work → Step 3)" + ("" if todo else "; no unit is left to do, so it is due now, before the close"))
        problems += 0 if todo else 1
    if rbase:
        print("\n".join(range_lines(cwd, version, rbase, plan_ids)))
    return 2 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
