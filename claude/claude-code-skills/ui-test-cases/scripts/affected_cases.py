#!/usr/bin/env python3
"""Which user test cases an acceptance run takes in pass 1: the cases the iteration touched, from git and the files.

usage: python3 affected_cases.py <project dir> [--since <tag or ref>] [--plan <plan.md>] [--failed <test-run.md>]
                                 [--touch S-1,cancelBooking] [--rest <test-run.md>] [--code-only] [--until <commit>]

Prints one line per case in scope, `TC-<n><TAB><reason>[; <reason>…]`, then `затронуто: …` (the touched surface,
for the chat line) and last `всего: N из M`. A case is in scope when its «Экран» line or «Трассировка» names a
screen `S-n` (directly, by a frame nodeId of that screen, or by a modal `M-n` of it) or an operationId touched since
`--since`, when the case itself is new or changed since then, or when it failed (❌, ⛔) in the last run of `--failed`.
Touched: screen specs and frames-register rows changed in `git diff <since>..HEAD -- documentation`; operations whose
block or `operationId:` line the diff of `documentation/api` changes; SRS headings and lines naming UC-/BR-/FR- ids
(matched to the cases' «Проверяет» line); `--plan`: S-ids, screen-spec paths and operationIds in each unit's
«Документы», «Файлы» and «Цель»; `--touch`: screens and operations named by hand (a small iteration's unit).
`--rest <test-run.md>`: instead, the cases that have not passed on the code as it is now — the close's full set, 0 when
each has. Every case answers by its latest result in the report, a repeat's and a разбор's included, and by the commit of
the section that gave it (a repeat with none in its heading — its run's): out of every run; not passed, unless the user left it
(«Исправить:» without it); passed, but the code after that commit reaches its screen or operation, or its own text changed. A
cross-cutting case comes back after any change of the program (after_work.changed: not the suite, the kit, the stamps; nor the
tests beside the code). What is not automated comes back only when its text changed. A section with no commit, or with one git
does not know, proves nothing: its cases are named with the reason. «Полный набор перед меткой — заменён …» is the user's no to
running again what passed and what no run took: both count from that section's commit.
`--until <commit>`: the version as it is in that commit, not as it lies on the disk — the changes up to it, and the cases, the
frames register, the specs and the imports read from it.
The code changed since `--since` (outside documentation/) touches too, in every mode: an operation, when a changed
line names its operationId; a screen, when the frontend's import graph leads from a changed file up to its page
(`code_reach.py` — a shared button, field or hook reaches every screen that uses it, which no trace names). What the
graph cannot tie to a screen — the app shell (the entry, the router, the root layout and what only they import) and
code outside the screens (the server's shared code, a file nothing imports) — is named on the `затронуто:` line.
Every case marked `**Сквозной:** да` is in scope, always, reason «сквозной»: the few cases that walk each role's way
in and main scenario and open each screen, so a break in the shell or the shared code shows in every run, not first
at the close's full set. A set with no such case gets the line «сквозных кейсов в наборе нет …» when the shell or
code outside the screens changed.
`--code-only`: the touched surface from the code alone, not from the documents — a re-stamp of the SRS, the API and
every screen spec touches nearly every case (991 of 1010 in ai-initiatives 2.3.0) while the code changed in three
places; a `--plan` unit counts only when the files its «Файлы» list changed. New and changed cases and `--failed`
count as always.
`--since` defaults to the newest `v*` tag reachable from HEAD that is not the current version (the branch
`iteration/<v>`); none → every case, reason «первая итерация». Exit 0 always; 1 — no test-cases folder, or no such --until.
Standard library only, Python 3.9+.
"""
from __future__ import annotations
import argparse, re, subprocess, sys, tempfile
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_trace import CASE, TRACE, NODE, OP  # noqa: E402  the same parsing as the trace check
import code_reach  # noqa: E402  the screens a code change reaches

SID = re.compile(r"\bS-\d+\b")
SMOKE = re.compile(r"^\*\*Сквозной:\*\*\s*да\b", re.M)
MID = re.compile(r"\bM\d+\b")
REQ = re.compile(r"\b(?:UC|BR|FR|NFR)-\d+\b")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
METHOD = re.compile(r"^(\s*)(get|post|put|patch|delete|head|options):\s*$")
OPID = re.compile(r"""^\s*operationId:\s*['"]?([^'"\s#]+)""")
CASE_FILE = re.compile(r"^documentation/ui/(?:.+/)?test-cases(?:/[^/]+)?\.md$")
REGISTER = re.compile(r"/frames-register\.md$")
SPEC = re.compile(r"/screen-specs/S-\d+\b[^/]*\.md$")
RUN = re.compile(r"## (Прогон \d+|Полный набор)\b(.*)")
NARROWED = re.compile(r"замен[её]н")
COMMIT = re.compile(r"\bкоммит\w*\s+`?([0-9a-f]{7,40})\b")


def git(root: Path, *args: str) -> str | None:
    r = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=false", *args], capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else None


def cases_of(texts: dict[str, str]) -> dict[str, tuple[str, str]]:
    """TC id -> (the case's whole text, its head above the trace)."""
    out = {}
    for text in texts.values():
        heads = list(CASE.finditer(text))
        for i, h in enumerate(heads):
            body = text[h.start(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
            t = TRACE.search(body)
            out[h.group(1)] = (body.strip(), body[: t.start()] if t else body)
    return out


def text_at(root: Path, ref: str | None, path: str) -> str:
    """A file as it lies here, or as it is in a commit; "" — there is none."""
    if ref:
        return git(root, "show", f"{ref}:./{path}") or ""
    return (root / path).read_text(errors="replace") if (root / path).is_file() else ""


@lru_cache(None)
def documents(root: Path, ref: str | None, pat: re.Pattern) -> dict[str, str]:
    """{path: text} of the documents of documentation/ui whose path the pattern takes."""
    names = [p.relative_to(root).as_posix() for p in sorted(root.glob("documentation/ui/**/*.md"))] if ref is None else \
        (git(root, "ls-tree", "-r", "--name-only", ref, "--", "documentation/ui") or "").splitlines()
    return {n: text_at(root, ref, n) for n in names if pat.search(n)}


def graph_at(root: Path, ref: str, build: type) -> "code_reach.Graph":
    """The import graph of a commit. code_reach.py reads the disk, and there may lie another branch or the next version: a graph of
    those would miss a screen. So the sources of the commit are laid out aside, unless the disk holds the same."""
    if git(root, "diff", "--quiet", ref, "--", ".") is not None:
        return build(root)
    rows = [r.split("\t", 1) for r in (git(root, "ls-tree", "-r", "-z", ref) or "").split("\0") if r]
    want = [(meta.split()[2], name) for meta, name in rows if meta.startswith("100") and
            (name.endswith(code_reach.SRC) or name.rpartition("/")[2] in ("tsconfig.json", "jsconfig.json"))]
    data = subprocess.run(["git", "-C", str(root), "cat-file", "--batch"], capture_output=True, check=True,
                          input="".join(sha + "\n" for sha, _ in want).encode()).stdout
    listed = code_reach.tracked
    with tempfile.TemporaryDirectory() as t:
        at = 0
        for _, name in want:   # «<sha> blob <size>\n<content>\n» one after another
            start = data.index(b"\n", at) + 1
            at = start + int(data[at:start].split()[2]) + 1
            path = Path(t) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data[start:at - 1])
        code_reach.tracked = lambda _: [name for _, name in rows]
        try:
            return build(Path(t))
        finally:
            code_reach.tracked = listed


def changed(root: Path, since: str, path: str, until: str = "HEAD") -> list[tuple[int, str]]:
    """(new-side line number, text) of every added or removed line of the diff since `since`."""
    out, line = [], 0
    for d in (git(root, "diff", "-U0", f"{since}..{until}", "--", path) or "").splitlines():
        m = HUNK.match(d)
        if m:
            line = int(m.group(1))
        elif d[:1] in "+-" and not d.startswith(("+++", "---")):
            out.append((line, d[1:]))
            line += d[0] == "+"
    return out


def touched_ops(root: Path, since: str, until: str | None = None) -> set[str]:
    ops = set()
    for f in (git(root, "diff", "--relative", "--name-only", f"{since}..{until or 'HEAD'}", "--", "documentation/api") or "").splitlines():
        lines = text_at(root, until, f).splitlines()
        blocks, cur = [], None  # (start, end, operationId) per method block
        for i, ln in enumerate(lines, 1):
            m = METHOD.match(ln)
            if m or (cur and ln.strip() and len(ln) - len(ln.lstrip()) <= cur[0]):
                cur = (len(m.group(1)), i, []) if m else None
                if cur:
                    blocks.append(cur)
            if cur and OPID.match(ln):
                cur[2].append(OPID.match(ln).group(1))
        for n, text in changed(root, since, f, until or "HEAD"):
            if OPID.match(text):
                ops.add(OPID.match(text).group(1))
            for j, b in enumerate(blocks):
                end = blocks[j + 1][1] if j + 1 < len(blocks) else len(lines) + 1
                if b[1] <= n < end:
                    ops.update(b[2])
    return ops


def passed(status: str) -> bool:
    return "✅" in status or bool(re.match(r"\W*прош[её]л\b", status, re.I))


def results(text: str) -> dict[str, dict[tuple, tuple[str, str, str]]]:
    """TC -> {its row: (latest status, the section that gave it, that section's commit)}. A case run in several modes has a row for
    each and is through when all are; a section that names the case otherwise answers for all of its rows."""
    out: dict[str, dict] = {}
    commits: dict[str, str] = {}
    for part in re.split(r"^(?=## )", text, flags=re.M):
        m = RUN.match(part)
        if not m:
            continue
        name, more = m.groups()
        own = COMMIT.search(more)
        inner = re.match(r"\s*·\s*(?!коммит|идёт|заверш)", more)   # the run's разбор or repeat: only the tests were fixed, the code is the run's
        sha = own.group(1) if own else commits.get(name, "") if inner else ""
        if not inner:
            commits[name] = sha
        if not inner and name == "Полный набор" and NARROWED.search(more):
            out = {tc: {row: (st, at, sha if passed(st) else was) for row, (st, at, was) in rows.items()} for tc, rows in out.items()}
        label = name + (" · " + re.split(r" — | · ", more[inner.end():])[0].strip() if inner else "")
        fresh: dict[str, dict] = {}
        cols: list[str] | None = None
        for ln in part.splitlines()[1:]:
            if not ln.lstrip().startswith("|"):
                cols = None
                continue
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", ln.strip()[1:])]
            if cols is None:   # the table's first line
                cols = cells
                continue
            if "Статус" not in cols or len(cells) <= cols.index("Статус") or not re.match(r"\W*TC-\d", cells[0]):
                continue
            status = cells[cols.index("Статус")]
            row = (re.sub(r"TC-\d+", "", cells[0]).strip(" ,*"), *(c for c, h in zip(cells, cols) if h in ("Кейс", "Режим", "Роль", "Браузер")))
            for tc in re.findall(r"TC-\d+", cells[0]):
                rows = fresh.setdefault(tc, {})
                if row not in rows or passed(rows[row][0]):   # two rows under one name: the worse one speaks
                    rows[row] = (status, label, sha)
        for tc, rows in fresh.items():
            was = out.get(tc, {})
            out[tc] = {**was, **rows} if rows.keys() <= was.keys() else rows
    return out


def last_failed(report: Path) -> set[str]:
    """The cases that failed in the report's last run: from its last «## Прогон <n> —» heading to the end."""
    text = report.read_text(errors="replace") if report.exists() else ""
    starts = [m.start() for m in re.finditer(r"^## Прогон \d+ —", text, re.M)]
    return {c for c, rows in results(text[starts[-1]:] if starts else "").items() if any("❌" in r[0] or "⛔" in r[0] for r in rows.values())}


def scope(root: Path, cases: dict, order: list[str], since: str, until: str | None, a: argparse.Namespace,
          files: list[str] | None = None) -> tuple[dict[str, list[str]], list[str]]:
    """({case: why it is touched since `since`}, the touched surface). files — for --rest: what changed in the program, by the same
    count the close goes by, the API contract and the migrations included."""
    reasons: dict[str, list[str]] = {c: [] for c in order}
    surface: list[str] = []
    end = until or "HEAD"
    register = "\n".join(documents(root, until, REGISTER).values())
    node_screen, modal_screen = {}, {}
    for row in re.findall(r"^\|\s*(S-\d+)\s*\|(.*)$", register, re.M):
        for n in NODE.findall(row[1]):
            node_screen.setdefault(n, set()).add(row[0])
        for m in MID.findall(row[1]):
            modal_screen.setdefault(m, set()).add(row[0])
    for name, text in documents(root, until, SPEC).items():
        fm = re.search(r"^figma:.*?/\s*(\S+)", text, re.M)
        if fm:
            node_screen.setdefault(fm.group(1), set()).add(SID.match(Path(name).name).group(0))

    screens: dict[str, str] = {}  # S-n -> why
    ops: dict[str, str] = {}
    reqs: dict[str, str] = {}
    doc_diff = "" if a.code_only else git(root, "diff", "--relative", "--name-only", f"{since}..{end}", "--", "documentation") or ""
    for f in doc_diff.splitlines():
        name = Path(f).name
        if "/screen-specs/" in f and SID.match(name):
            screens.setdefault(SID.match(name).group(0), "ТЗ изменено")
        elif name == "frames-register.md":
            for _, text in changed(root, since, f, end):
                m = re.match(r"\|\s*(S-\d+)\s*\|", text)
                if m:
                    screens.setdefault(m.group(1), "реестр кадров изменён")
        elif "/requirements/srs/" in f and (now := text_at(root, until, f)):
            lines = now.splitlines()
            for n, text in changed(root, since, f, end):
                head = next((lines[i] for i in range(min(n, len(lines)) - 1, -1, -1) if lines[i].startswith("#")), "")
                for r in REQ.findall(text + " " + head):
                    reqs.setdefault(r, "требование изменено")
    api = any(f.startswith("documentation/api/") for f in files or [])
    for o in (touched_ops(root, since, until) if api or not a.code_only else []):
        ops.setdefault(o, "OpenAPI изменён")
    known_ops = {o for c in cases.values() for o, _ in OP.findall(c[0])}
    code = (git(root, "--no-literal-pathspecs", "diff", "--relative", "--name-only", f"{since}..{end}", "--", ".", ":(exclude)documentation") or "").split("\n") \
        if files is None else [f for f in files if not f.startswith("documentation/")]
    code = [f for f in code if f and not f.startswith(".")]   # .context/, .claude/: notes, not the app
    named_op = set()
    for f in code:
        lines = "\n".join(t for _, t in changed(root, since, f, end))
        for o in known_ops:
            if re.search(rf"\b{re.escape(o)}\b", lines):
                ops.setdefault(o, f"код изменён: {f}")
                named_op.add(f)
    reached, shell, other = code_reach.split(root, code)
    for s, fs in reached.items():
        screens.setdefault(s, f"код: {fs[0]}" + (f" и ещё {len(fs) - 1}" if len(fs) > 1 else ""))
    if files:   # what no screen owns is named here in full: a dependency, the image, a migration
        other = [f for f in files if f not in shell and not any(f in fs for fs in reached.values())]
    other = [f for f in other if f not in named_op]
    smoke = [c for c in order if SMOKE.search(cases[c][1])]
    for c in smoke if files is None or files else []:
        reasons[c].append("сквозной" if files is None else "сквозной, а код менялся")
    if a.plan and Path(a.plan).exists():
        units = re.split(r"^###\s+(?=U\d+\.)", Path(a.plan).read_text(errors="replace"), flags=re.M)[1:]
        for u in units:
            uid = u.split(".", 1)[0]
            part = "\n".join(re.findall(r"^\|\s*\*\*(?:Документы|Файлы)\*\*\s*\|.*$|^\*\*Цель\*\*.*$", u, re.M))
            if a.code_only:   # the unit counts only when its files changed since --since
                if not any(f in part for f in code):
                    continue
            for s in SID.findall(part):
                screens.setdefault(s, f"в плане: {uid}")
            for o in known_ops & set(re.findall(r"`([A-Za-z_]\w*)`", part)):
                ops.setdefault(o, f"в плане: {uid}")
    for t in (a.touch or "").split(","):
        t = t.strip()
        if t:
            (screens if SID.fullmatch(t) else ops)[t] = "названо вручную"
    failed = last_failed(Path(a.failed)) if a.failed else set()

    old = cases_of(documents(root, since, CASE_FILE))
    for c in order:
        text, head = cases[c]
        trace = text[len(head):]
        own = set(SID.findall(head.split("|", 1)[0]))  # named screens win: a shared modal (M2) is not every owner's
        if not own:
            own = {s for m in MID.findall(head.split("|", 1)[0] + trace) for s in modal_screen.get(m, ())}
            own |= {s for n in NODE.findall(trace) for s in node_screen.get(n, ())}
        if c not in old:
            reasons[c].append("новый кейс")
        elif old[c][0] != text:
            reasons[c].append("кейс изменён")
        for s in sorted(own & screens.keys()):
            reasons[c].append(f"экран {s} ({screens[s]})")
        for o, _ in OP.findall(trace):
            if o in ops:
                reasons[c].append(f"операция {o} ({ops[o]})")
        checks = re.search(r"Проверяет:\**(.*)", head)
        for r in sorted(set(REQ.findall(checks.group(1) if checks else "")) & reqs.keys()):
            reasons[c].append(f"{r} ({reqs[r]})")
        if c in failed:
            reasons[c].append("упал в прошлом прогоне")
    surface += [f"экран {s}" for s in sorted(screens)] + [f"операция {o}" for o in sorted(ops)]
    for label, fs in (("каркас приложения", shell), ("код вне экранов", other)):
        if fs:
            surface.append(f"{label}: {', '.join(fs[:3])}" + (f" и ещё {len(fs) - 3}" if len(fs) > 3 else ""))
    if smoke and files is None:
        surface.append(f"сквозных кейсов: {len(smoke)}")
    elif not smoke and (shell or other):
        surface.append("сквозных кейсов в наборе нет — каркас и код вне экранов этим прогоном не проверены")
    surface += [f"{r} изменено" for r in sorted(reqs)] + ([f"упали в прошлый раз: {len(failed)}"] if failed else [])
    return reasons, surface


def rest(root: Path, cases: dict, order: list[str], report: Path, until: str | None, a: argparse.Namespace) -> tuple[dict, list, list]:
    """({case: why it has not passed on the code as it is}, the touched surface, what could not be compared)."""
    sys.path.append(str(Path(__file__).resolve().parents[2] / "pipeline" / "scripts"))
    import after_work   # noqa: E402  only here: the other modes need nothing of the pipeline
    text = report.read_text(errors="replace") if report.is_file() else ""
    got, version = results(text), report.resolve().parent.name
    state, chosen, _ = after_work.report(report.resolve().parent, "ui")
    fulls = [h for h in re.findall(r"^## Полный набор перед меткой(.*)$", text, re.M) if not re.match(r"\s*·\s*(?:разбор|повтор)", h)]
    narrowed = "".join(COMMIT.findall(fulls[-1])[:1]) if fulls and NARROWED.search(fulls[-1]) else None
    reasons: dict[str, list[str]] = {c: [] for c in order}
    surface: list[str] = []
    unseen: list[str] = []
    since: dict[str, list] = {}   # commit of the report -> (case, only its text matters, section)
    for c in order:
        if c not in got and narrowed is None:
            reasons[c].append("не входил ни в один прогон")
            continue
        for status, label, sha in got[c].values() if c in got else [("✅", "Полный набор", narrowed)]:
            left = "⏭" in status or not passed(status) and (state == "оставлена" or state == "исправить" and c not in chosen)
            if left or passed(status):
                since.setdefault(sha, []).append((c, left, label))
            else:
                reasons[c].append(f"не прошёл — {label}: {status or 'результата нет'}")
    for sha, rows in since.items():
        base = after_work.compared(root, version, "ui", sha, until or "HEAD")
        files = after_work.changed(root, base, until or "HEAD")
        named = list(dict.fromkeys(f"«{label}»" for _, _, label in rows))
        labels = ", ".join(named[:3]) + (f" и ещё {len(named) - 3}" if len(named) > 3 else "")
        if files is None:
            unseen.append(f"в заголовке раздела {labels} нет коммита — допишите «· коммит <номер>», тот, на котором шёл прогон" if not sha else
                          f"коммита {sha} из заголовка раздела {labels} здесь нет — выполните git fetch")
            for c, left, _ in rows:
                if not left:
                    reasons[c].append("не видно, на каком коде прошёл")
            continue
        if base != sha:
            unseen.append(f"коммита {sha} из заголовка раздела {labels} здесь нет, сверено с коммитом отчёта {base[:8]}: код коллег, который "
                          "попал в ветку до него, так не виден")
        # a changed unit test or a session's notes (.agents/) change nothing on a screen
        files = [f for f in files if not f.startswith(".") and not code_reach.is_test(f)]
        touched, where = scope(root, cases, order, base, until, a, files)
        surface += where
        for c, left, _ in rows:
            why = ["кейса в том коммите нет" if r == "новый кейс" else r for r in touched[c] if not left or r == "кейс изменён"]
            if why:
                reasons[c].append(f"после прогона на {sha[:8]}: {', '.join(dict.fromkeys(why))}")
    return reasons, surface, unseen


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    for o in ("--since", "--plan", "--failed", "--touch", "--rest", "--until"):
        ap.add_argument(o)
    ap.add_argument("--code-only", action="store_true")
    a = ap.parse_args()
    root, until = Path(a.project).resolve(), a.until
    if until and git(root, "rev-parse", "--verify", "-q", until + "^{commit}") is None:
        print(f"affected-cases: коммита {until} здесь нет — выполните git fetch"); sys.exit(1)
    now = documents(root, until, CASE_FILE)
    if not now:
        print("affected-cases: нет папки documentation/ui/test-cases/" + (f" в {until}" if until else "") + " — прогонять нечего"); sys.exit(1)
    build = code_reach.Graph   # one graph for every commit of the report: reading all the sources is the slow part
    code_reach.Graph = lru_cache(None)((lambda r: graph_at(r, until, build)) if until else build)
    cases = cases_of(now)
    order = sorted(cases, key=lambda c: int(c[3:]))

    def out(reasons: dict[str, list[str]], surface: list[str], unseen: list[str] = []) -> None:
        hit = [c for c in order if reasons[c]]
        for c in hit:
            print(f"{c}\t{'; '.join(dict.fromkeys(reasons[c]))}")
        for line in unseen:
            print("не видно: " + line)
        if surface:
            print("затронуто: " + " · ".join(dict.fromkeys(surface)))
        print(f"всего: {len(hit)} из {len(order)}")
        sys.exit(0)

    if a.rest:
        a.plan = a.touch = a.failed = None
        a.code_only = True
        out(*rest(root, cases, order, Path(a.rest), until, a))
    since = a.since
    if since is None:
        branch = (git(root, "rev-parse", "--abbrev-ref", "HEAD") or "").strip()
        current = "v" + branch.split("/", 1)[1] if branch.startswith("iteration/") else None
        tags = (git(root, "tag", "--merged", "HEAD", "--list", "v*", "--sort=-v:refname") or "").split()
        since = next((t for t in tags if t != current), None)
    if since is None or git(root, "rev-parse", "--verify", "-q", since + "^{commit}") is None:
        why = "первая итерация" if since is None else f"метки {since} нет — весь набор"
        out({c: [why] for c in order}, [])
    out(*scope(root, cases, order, since, until, a))


if __name__ == "__main__":
    main()
