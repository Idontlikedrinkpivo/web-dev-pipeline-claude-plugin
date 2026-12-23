#!/usr/bin/env python3
"""Which user test cases an acceptance run takes in pass 1: the cases the iteration touched, from git and the files.

usage: python3 affected_cases.py <project dir> [--since <tag or ref>] [--plan <plan.md>] [--failed <test-run.md>]
                                 [--touch S-1,cancelBooking] [--rest <test-run.md>] [--code-only] [--until <commit>]

Prints one line per case in scope, `TC-<n><TAB><reason>[; <reason>…]`, then `затронуто: …` (the touched surface,
for the chat line) and last `всего: N из M`. A case is in scope when its «Экран» line or «Трассировка» names a
screen `S-n` (directly, by a frame nodeId of that screen, or by a modal `M-n` of it) or an operationId touched since
`--since`, when the case itself is new or changed since then, or when it failed (❌, ⛔) and has not passed since in that
same browser and mode: a pass in one browser never hides a failure in another. The failures are read from the whole of this
version's test-run.md and of the previous one's, taken from its tag (the close removes the file; a tag without one — the
tag before it); `--failed <test-run.md>`: from that file instead. A report that is not there is named on a «не видно:» line.
What the program is built from — libraries, build settings, Docker (BUILD below) — takes every case, «сборка: <file>».
Without `--until` the folder as it lies is compared with `--since`, new files git does not know included.
Touched: screen specs and frames-register rows changed in `git diff <since> -- documentation`; operations whose
block or `operationId:` line the diff of `documentation/api` changes; SRS headings and lines naming UC-/BR-/FR- ids
(matched to the cases' «Проверяет» line); `--plan`: S-ids, screen-spec paths and operationIds in each unit's
«Документы», «Файлы» and «Цель»; `--touch`: screens and operations named by hand (a small iteration's unit).
`--rest <test-run.md>`: instead, the cases that have not passed on the code as it is now — the close's full set, 0 when
each has. Every case answers by its latest result in the report, a repeat's and a разбор's included, and by the commit of
the section that gave it (a repeat with none in its heading — its run's): out of every run; not passed, unless the user left it
(«Исправить:» without it); passed, but the code after that commit reaches its screen or operation, or its own text changed, or
what the program is built from did. A
cross-cutting case comes back after any change of the program (after_work.changed: not the suite, the kit, the stamps; nor the
tests beside the code). What is not automated comes back only when its text changed. A section with no commit, or with one git
does not know, proves nothing: its cases are named with the reason. «Полный набор перед меткой — заменён …» is the user's no to
running again what passed and what no run took: both count from that section's commit.
Every browser is counted apart: a case has passed when it has in each chosen one, and each result keeps its own commit, so after
a change of the code a repeat in one browser leaves the case waiting for the other («не прогонялся в <браузер>» — no result there).
A mode run in one browser and not in another counts the same way. Chosen: the names on the report's «Браузеры:» line up to its
first « · » (none there — the list under it); with no such line, the browsers of its tables. The results of a browser taken off the
line hold nothing. A report with no «Браузер» column anywhere is from before it and is read as it was; where there are several
browsers, a pass with none in its row says nothing of any of them. A row still waiting (⏳, 🔄, 🔍) never clears a failure.
A case passed in some of the browsers only is named once more on the line «не во всех выбранных браузерах: …».
`--until <commit>`: the version as it is in that commit, not as it lies on the disk — the changes up to it, and the cases, the
frames register, the specs and the imports read from it.
The code changed since `--since` (outside documentation/) touches too, in every mode: an operation, when a changed
line names its operationId; a screen, when the frontend's import graph leads from a changed file up to its page
(`code_reach.py` — a shared button, field or hook reaches every screen that uses it, which no trace names). What the
graph cannot tie to a screen — the app shell (the entry, the router, the root layout and what only they import) and
code outside the screens (the server's shared code, a file nothing imports) — is named on the `затронуто:` line. So is, apart,
the code of the repository outside the project's folder (packages/ui): the graph ends at that folder, and which screens it reaches
is not known — the cross-cutting cases answer for it. Another project of the repository touches nothing here (project_scope.py).
Every case marked `**Сквозной:** да` is in scope, always, reason «сквозной»: the few cases that walk each role's way
in and main scenario and open each screen, so a break in the shell or the shared code shows in every run, not first
at the close's full set. A set with no such case gets the line «сквозных кейсов в наборе нет …» when the shell or
code outside the screens changed.
`--code-only`: the touched surface from the code alone, not from the documents — a re-stamp of the SRS, the API and
every screen spec touches nearly every case (991 of 1010 in ai-initiatives 2.3.0) while the code changed in three
places; a `--plan` unit counts only when the files its «Файлы» list changed. New and changed cases and the failed
ones count as always.
`--since` defaults to the newest `v*` tag reachable from HEAD that is not the current version (the branch
`iteration/<v>`); none → every case, reason «первая итерация». Exit 0 always; 1 — no test-cases folder, or no such --until.
Standard library only, Python 3.9+.
"""
from __future__ import annotations
import argparse, json, re, subprocess, sys, tempfile
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_trace import CASE, TRACE, NODE, OP  # noqa: E402  the same parsing as the trace check
import code_reach  # noqa: E402  the screens a code change reaches
sys.path.append(str(Path(__file__).resolve().parents[2] / "pipeline" / "scripts"))
import after_work  # noqa: E402  what counts as a change of the program
import project_scope  # noqa: E402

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
BROWSERS = (("Chrome", r"chrom|edge|яндекс"), ("Firefox", r"firefox"), ("Safari", r"safari|webkit"))   # one per engine
UNNAMED = "браузер не записан"
WAITS = ("", "⏳", "🔄", "🔍")   # the first sign of a status that is no result yet
COMMIT = re.compile(r"\bкоммит\w*\s+`?([0-9a-f]{7,40})\b")
# What the program is built from: a change here can break any screen. The files of the tests, the linters and the dev stand
# are not in it; after_work.changed has already left out a version or Playwright written into a manifest.
BUILD = re.compile(r"""
      (?:.*/)?(?:
          package(?:-lock)?\.json | npm-shrinkwrap\.json | pnpm-(?:lock|workspace)\.yaml | yarn\.lock | bun\.lockb?
        | pyproject\.toml | uv\.lock | poetry\.lock | requirements(?!-(?:dev|test))[\w-]*\.txt | requirements/(?!dev|test)[\w-]+\.txt | go\.(?:mod|sum|work)
        | \.nvmrc | \.npmrc | \.python-version | \.babelrc
        | (?:vite|next|webpack|babel|postcss|tailwind|svelte)\.config\.[cm]?[jt]s
        | [jt]sconfig(?!\.(?:test|spec|vitest|e2e|eslint)\.)(?:\.[\w-]+)?\.json
        | (?!(?:Dockerfile\.dev|dev\.Dockerfile)$)(?:Dockerfile[^/]*|[^/]*\.Dockerfile)
        | (?:docker-)?compose(?![^/]*\bdev\b)[^/]*\.ya?ml
      )
    | (?:(?!(?:src|app|lib|internal|pkg)/)[^/]+/)?(?:docker|nginx)/(?!(?:.*/)?(?:Dockerfile\.dev|dev\.Dockerfile)$).*""", re.X)
# tables of pyproject.toml that set up the linters and the tests, not the program
CHECKERS = re.compile(r"^\[\[?tool\.(?:ruff|mypy|pytest|coverage|black|isort|pyright)\b[^\n]*\n(?:(?!\[)[^\n]*\n?)*", re.M)

# a whole line of comment; the first lines of a Dockerfile that look like one can be orders to the builder
COMMENT = re.compile(r"^[ \t]*#(?![ \t]*(?:syntax|escape|check)[ \t]*=).*$", re.M | re.I)


def git(root: Path, *args: str) -> str | None:
    r = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=false", *args], capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else None


def from_top(name: str) -> str:
    """The shared code's place in the repository: ../../packages/ui/a.ts → packages/ui/a.ts."""
    return name.rpartition("../")[2]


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
    if git(root, "diff", "--quiet", ref, "--", ".") is not None and not any(f.endswith(code_reach.SRC) for f in untracked(root)):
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


@lru_cache(None)
def untracked(root: Path, *paths: str) -> tuple[str, ...]:
    """The new files git does not know yet, under `paths`."""
    out = git(root, "--no-literal-pathspecs", "ls-files", "-z", "--others", "--exclude-standard", "--", *(paths or (".",)))
    return tuple(f for f in (out or "").split("\0") if f)


def span(since: str, end: str | None) -> list[str]:
    """What git diff compares; no end — `since` against the folder as it lies."""
    return [f"{since}..{end}"] if end else [since]


def names(root: Path, since: str, end: str | None, *paths: str) -> list[str]:
    """The files under `paths` that differ since `since`, with no end the new ones too."""
    out = git(root, "--no-literal-pathspecs", "diff", "--relative", "--name-only", *span(since, end), "--", *paths) or ""
    return [f for f in out.split("\n") if f] + ([] if end else list(untracked(root, *paths)))


def changed(root: Path, since: str, path: str, end: str | None = "HEAD") -> list[tuple[int, str]]:
    """(new-side line number, text) of every added or removed line of the diff since `since`; every line of a new file."""
    if not end and path in untracked(root):
        return list(enumerate(text_at(root, None, path).splitlines(), 1))
    out, line = [], 0
    for d in (git(root, "diff", "-U0", *span(since, end), "--", path) or "").splitlines():
        m = HUNK.match(d)
        if m:
            line = int(m.group(1))
        elif d[:1] in "+-" and not d.startswith(("+++", "---")):
            out.append((line, d[1:]))
            line += d[0] == "+"
    return out


def touched_ops(root: Path, since: str, until: str | None, end: str | None) -> set[str]:
    ops = set()
    for f in names(root, since, end, "documentation/api"):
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
        for n, text in changed(root, since, f, end):
            if OPID.match(text):
                ops.add(OPID.match(text).group(1))
            for j, b in enumerate(blocks):
                end = blocks[j + 1][1] if j + 1 < len(blocks) else len(lines) + 1
                if b[1] <= n < end:
                    ops.update(b[2])
    return ops


def of_product(text: str) -> str:
    """A package.json without what sets up the linters and the tests."""
    try:
        d = json.loads(text)
        d = {k: v for k, v in d.items() if k not in ("lint-staged", "eslintConfig", "prettier", "jest", "vitest")}
        d["scripts"] = {k: v for k, v in (d.get("scripts") or {}).items() if not re.match(r"(?:lint|format|typecheck|check)\b", k)}
        return json.dumps(d, sort_keys=True)
    except (ValueError, AttributeError):
        return text


def built(root: Path, files: list[str], since: str, end: str | None) -> list[str]:
    """Those of the program's changed files it is built from. A pyproject.toml that differs in its linters and tests is not one,
    nor a Dockerfile, a compose or an nginx file that differs in its comments: the kit writes there after the checks."""
    def same(f: str) -> bool:
        name = f.rpartition("/")[2]
        if name == "pyproject.toml":
            strip = lambda text: CHECKERS.sub("", after_work.bare(f, text)).strip()
        elif name == "package.json":
            strip = lambda text: of_product(after_work.bare(f, text))
        elif "ockerfile" in name or name.endswith((".yml", ".yaml", ".conf", ".txt", ".toml")):
            strip = lambda text: "\n".join(x.rstrip() for x in COMMENT.sub("", text).splitlines() if x.strip())
        else:
            return False
        was, now = (strip(text_at(root, ref, f)) for ref in (since, end))
        return was == now != ""
    # not code_reach.is_test: by its name docker-compose.test.yml is a test, and it is the very stand the cases run on
    return [f for f in dict.fromkeys(files) if BUILD.fullmatch(from_top(f)) and not re.search(r"(?:^|/)(?:tests?|__tests__|__mocks__)/", f) and not same(f)]


def passed(status: str) -> bool:
    return "✅" in status or bool(re.match(r"\W*прош[её]л\b", status, re.I))


def failed(status: str) -> bool:
    return "❌" in status or "⛔" in status


def browsers_in(text: str) -> list[str]:
    """The browsers a cell or a line names, one per engine («webkit» and «Safari» are the same)."""
    return [name for name, pattern in BROWSERS if re.search(pattern, text, re.I)]


def tables(part: str) -> list[tuple[str, dict[str, str]]]:
    """(the first cell, {column: cell}) of every row of a section's tables that gives a case its status."""
    out, cols = [], None
    for ln in part.splitlines()[1:]:
        if not ln.lstrip().startswith("|"):
            cols = None
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", ln.strip()[1:])]
        if cols is None:   # the table's first line
            cols = cells
        elif "Статус" in cols and len(cells) > cols.index("Статус") and re.match(r"\W*TC-\d", cells[0]):
            out.append((cells[0], dict(zip(cols, cells))))
    return out


def ran_in(text: str) -> list[str]:
    """The browsers the rows of the report's runs name."""
    ran = {b for part in re.split(r"^(?=## )", text, flags=re.M) if RUN.match(part) for _, row in tables(part)
           for b in browsers_in(row.get("Браузер", ""))}
    return [name for name, _ in BROWSERS if name in ran]


def chosen_browsers(text: str) -> tuple[list[str], bool]:
    """(the browsers the version's runs go in, whether the report's own line names them)."""
    line = re.search(r"^\W*Браузеры[*_ ]*:(.*)\n?((?:\s*[-*+] .*\n?)*)", text, re.M)
    if not line:
        return ran_in(text), False
    named = browsers_in(re.sub(r"\([^)]*\bне\b[^)]*\)", "", line.group(1).split(" · ")[0]))
    if not named:   # the names stand only in the list under the line
        items = [x for x in line.group(2).splitlines() if not re.search(r"не провер|вручную", x, re.I)]
        named = browsers_in("\n".join(re.split(r" [—–-] ", x.strip()[2:])[0] for x in items))
    return named or ran_in(text), bool(named)


def mode(row: tuple) -> str:
    """The mode or the role a row of results is of; "" — it names none."""
    return ", ".join(x for x in (row[0].strip("() "), *row[2:]) if x)


def modes(rows: dict) -> set[str]:
    """The modes a case has rows for; nothing when a row does not say its mode: it may be any."""
    said = {mode(r) for r in rows}
    return set() if "" in said else said


def results(text: str, browsers: list[str], final: bool = False) -> dict[str, dict[str, dict[tuple, tuple[str, str, str, bool]]]]:
    """TC -> browser -> {its row: (latest status, the section that gave it, that section's commit, whether the row named its browser)}.
    The browser is "" when the report names none at all. In a browser, a case run in several modes has a row for each and is through
    when all are; a section that names the case otherwise answers for all of its rows there, but for a mode it does not have.
    final: only a pass or a failure is a result, a row with anything else is passed over."""
    out: dict[str, dict[str, dict]] = {}
    commits: dict[str, str] = {}
    several = len(browsers) > 1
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
            out = {tc: {b: {row: (st.replace(UNNAMED + ": ", ""), at, sha if passed(st) else was, known) for row, (st, at, was, known) in rows.items()}
                        for b, rows in by.items()} for tc, by in out.items()}
        label = name + (" · " + re.split(r" — | · ", more[inner.end():])[0].strip() if inner else "")
        fresh: dict[tuple[str, str], dict] = {}
        for first, cells in tables(part):
            status, named = cells["Статус"], browsers_in(cells.get("Браузер", ""))
            if final and not (passed(status) or failed(status)):
                continue
            row = (re.sub(r"TC-\d+", "", first).strip(" ,*"), *(cells.get(h, "") for h in ("Кейс", "Режим", "Роль")))
            if not named and several and passed(status):
                status = f"{UNNAMED}: {status}"
            for tc in re.findall(r"TC-\d+", first):
                for b in named or browsers or [""]:
                    was = out.get(tc, {}).get(b, {})
                    if not named and several and not failed(status) and any(known for *_, known in was.values()):
                        continue   # which browser it speaks of is not said: a named result stands
                    rows = fresh.setdefault((tc, b), {})
                    if row not in rows or passed(rows[row][0]):   # two rows under one name: the worse one speaks
                        rows[row] = was[row] if status[:1] in WAITS and row in was and failed(was[row][0]) else (status, label, sha, bool(named))
        for (tc, b), rows in fresh.items():
            was = out.setdefault(tc, {}).get(b, {})
            if not rows.keys() <= was.keys():
                was = {r: v for r, v in was.items() if modes(rows) and modes(was) and mode(r) not in modes(rows)}
            out[tc][b] = {**was, **rows}
    return out


def still_failed(reports: list[str]) -> dict[str, list[str]]:
    """{a case that failed and has not passed since: the browsers it failed in}, by the whole of each report, the oldest first.
    The newest report that names browsers says which count."""
    browsers, by_line = next((x for x in map(chosen_browsers, reversed(reports)) if x[0]), ([], False))
    got = results("\n".join(reports), browsers, final=True)
    bad = {c: [b for b, rows in by.items() if (not by_line or b in browsers) and any(failed(r[0]) for r in rows.values())]
           for c, by in got.items()}
    return {c: bs for c, bs in bad.items() if bs}


def history(root: Path, until: str | None, current: str | None) -> tuple[list[str], list[str]]:
    """(the run reports of the previous version and of this one, what to say when one is missing). The previous one is read
    from its tag, the close removes the file; a tag without one (a patch with no run) is passed over."""
    opened = after_work.w.iterations(root / "documentation/plans")[0]
    version = current[1:] if current else opened[-1] if opened else ""
    report = lambda ref, v: text_at(root, ref, f"documentation/plans/{v}/test-run.md")
    tags = (git(root, "tag", "--merged", until or "HEAD", "--list", "v*", "--sort=-v:refname") or "").split()
    tags = [t for t in tags if t != f"v{version}"]
    before = next((text for t in tags if (text := report(t, t[1:]))), "")
    now = report(until, version) if version else ""
    gap = [] if before or now and not tags else \
        ["отчёта прогона в метках прошлых версий нет — упавшие в них не добавлены" if now else
         "отчёта прогона нет ни у этой версии, ни в метках прошлых — упавшие раньше не добавлены"]
    return [x for x in (before, now) if x], gap


def scope(root: Path, cases: dict, order: list[str], since: str, until: str | None, a: argparse.Namespace,
          files: list[str] | None = None, fell: dict[str, list[str]] = {}) -> tuple[dict[str, list[str]], list[str]]:
    """({case: why it is touched since `since`}, the touched surface). files — for --rest: what changed in the program, by the same
    count the close goes by, the API contract and the migrations included."""
    reasons: dict[str, list[str]] = {c: [] for c in order}
    surface: list[str] = []
    end = None if files is None and until is None else until or "HEAD"   # None: the folder as it lies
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
    for f in [] if a.code_only else names(root, since, end, "documentation"):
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
    for o in (touched_ops(root, since, until, end) if api or not a.code_only else []):
        ops.setdefault(o, "OpenAPI изменён")
    known_ops = {o for c in cases.values() for o, _ in OP.findall(c[0])}
    if files is None:   # from the repository's top: the code the project shares with its neighbours lies outside its folder
        rows = git(root, "diff", "--no-relative", "--name-only", "-z", *span(since, end)) or ""
        rows += "" if end else git(root, "--no-literal-pathspecs", "ls-files", "-z", "--full-name", "--others", "--exclude-standard", "--", ":/") or ""
        code = list(map(project_scope.seen_from(root), filter(None, rows.split("\0"))))
    else:
        code = files
    code = [f for f in code if f and not f.startswith("documentation/") and not from_top(f).startswith(".")]   # .context/, .claude/: notes, not the app
    shared = [f for f in code if f.startswith("../") and (files or f.endswith(code_reach.CODE + code_reach.STYLES) and not code_reach.is_test(f))]
    code = [f for f in code if not f.startswith("../")]
    named_op = set()
    for f in code + shared:
        lines = "\n".join(t for _, t in changed(root, since, f, end))
        for o in known_ops:
            if re.search(rf"\b{re.escape(o)}\b", lines):
                ops.setdefault(o, f"код изменён: {from_top(f)}")
                named_op.add(f)
    reached, shell, other = code_reach.split(root, code)
    for s, fs in reached.items():
        screens.setdefault(s, f"код: {fs[0]}" + (f" и ещё {len(fs) - 1}" if len(fs) > 1 else ""))
    if files:   # what no screen owns is named here in full: a dependency, the image, a migration
        other = [f for f in files if f not in shell and f not in shared and not any(f in fs for fs in reached.values())]
    program = files
    if program is None:
        program = (after_work.changed(root, since, end) or []) + ([] if end else [f for f in untracked(root) if after_work.is_code(f)])
    build = built(root, program, since, end)
    if build:
        why = f"сборка: {from_top(build[0])}" + (f" и ещё {len(build) - 1}" if len(build) > 1 else "")
        for c in order:
            reasons[c].append(why)
    other = [f for f in other if f not in named_op and f not in build]
    shared = [f for f in shared if f not in build]
    smoke = [c for c in order if SMOKE.search(cases[c][1])]
    for c in smoke if files is None or files else []:
        reasons[c].append("сквозной" if files is None else "сквозной, а код менялся")
    if a.plan and Path(a.plan).exists():
        units = re.split(r"^###\s+(?=U\d+\.)", Path(a.plan).read_text(errors="replace"), flags=re.M)[1:]
        for u in units:
            uid = u.split(".", 1)[0]
            part = "\n".join(re.findall(r"^\|\s*\*\*(?:Документы|Файлы)\*\*\s*\|.*$|^\*\*Цель\*\*.*$", u, re.M))
            if a.code_only:   # the unit counts only when its files changed since --since
                if not any(from_top(f) in part for f in code + shared):
                    continue
            for s in SID.findall(part):
                screens.setdefault(s, f"в плане: {uid}")
            for o in known_ops & set(re.findall(r"`([A-Za-z_]\w*)`", part)):
                ops.setdefault(o, f"в плане: {uid}")
    for t in (a.touch or "").split(","):
        t = t.strip()
        if t:
            (screens if SID.fullmatch(t) else ops)[t] = "названо вручную"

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
        if c in fell:
            reasons[c].append("упал в прошлом прогоне" + (f" ({', '.join(fell[c])})" if any(fell[c]) else ""))
    surface += [f"экран {s}" for s in sorted(screens)] + [f"операция {o}" for o in sorted(ops)]
    for label, fs in (("сборка", [*map(from_top, build)]), ("каркас приложения", shell), ("код вне экранов", other), ("общий код вне папки проекта", [*map(from_top, shared)])):
        if fs:
            surface.append(f"{label}: {', '.join(fs[:3])}" + (f" и ещё {len(fs) - 3}" if len(fs) > 3 else ""))
    if smoke and files is None:
        surface.append(f"сквозных кейсов: {len(smoke)}")
    elif not smoke and not build and (shell or other or shared):
        surface.append("сквозных кейсов в наборе нет — каркас и код вне экранов этим прогоном не проверены")
    surface += [f"{r} изменено" for r in sorted(reqs)] + ([f"упали в прошлый раз: {len(fell)}"] if fell else [])
    return reasons, surface


def rest(root: Path, cases: dict, order: list[str], report: Path, until: str | None, a: argparse.Namespace) -> tuple[dict, list, list, dict]:
    """({case: why it has not passed on the code as it is}, the touched surface, what could not be compared, {case: the browsers it
    lacks} for one that some of the chosen browsers have and some do not)."""
    text = report.read_text(errors="replace") if report.is_file() else ""
    browsers, by_line = chosen_browsers(text)
    got, version = results(text, browsers), report.resolve().parent.name
    state, picked, _ = after_work.report(report.resolve().parent, "ui")
    fulls = [h for h in re.findall(r"^## Полный набор перед меткой(.*)$", text, re.M) if not re.match(r"\s*·\s*(?:разбор|повтор)", h)]
    narrowed = "".join(COMMIT.findall(fulls[-1])[:1]) if fulls and NARROWED.search(fulls[-1]) else None
    reasons: dict[str, list[str]] = {c: [] for c in order}
    surface: list[str] = []
    unseen: list[str] = []
    since: dict[str, list] = {}   # commit of the report -> (case, only its text matters, section, browser)
    lacks: dict[str, set] = {c: set() for c in order}
    uneven: set[str] = set()   # lacks a browser whatever the others say: never run there, or it is not written where
    for c in order:
        if c not in got and narrowed is None:
            reasons[c].append("не входил ни в один прогон")
            continue
        by = {b: group for b, group in got.get(c, {}).items() if not by_line or b in browsers}   # a browser taken off the line is out
        left_failed = any(failed(r[0]) and (state == "оставлена" or state == "исправить" and c not in picked) for g in by.values() for r in g.values())
        absent = [] if left_failed else [b for b in browsers if b not in by]   # the user's no is to the case, in every browser
        # the user's no to more runs is about browsers they had seen, not about one put on the line later
        never = [b for b in absent if c in got and (narrowed is None or b not in ran_in(text))]
        named = {b: modes(g) for b, g in by.items()}
        short = {b: sorted(set().union(*named.values()) - m) for b, m in named.items()} if all(named.values()) and narrowed is None else {}
        for b, gone in [*((b, []) for b in never), *((b, m) for b, m in short.items() if m)]:
            reasons[c].append(f"не прогонялся в {b}" + (f": {', '.join(gone)}" if gone else ""))
            lacks[c].add(b)
            uneven.add(c)
        absent = [b for b in absent if b not in never]
        rows = [(b, *row[:3]) for b, group in by.items() for row in group.values()]
        for b, status, label, sha in rows + ([("", "✅", "Полный набор", narrowed)] if narrowed is not None and (absent or c not in got) else []):
            if status.startswith(UNNAMED):
                reasons[c].append(f"{UNNAMED} — {label}: допишите столбец «Браузер» или прогоните в каждом выбранном")
                lacks[c].add(b)
                uneven.add(c)
                continue
            left = "⏭" in status or not passed(status) and status[:1] not in WAITS and (state == "оставлена" or state == "исправить" and c not in picked)
            if left or passed(status):
                since.setdefault(sha, []).append((c, left, label, b))
            else:
                lacks[c].add(b)
                reasons[c].append(f"не прошёл — {label}{', ' + b if b else ''}: {status or 'результата нет'}")
    for sha, rows in since.items():
        base = after_work.compared(root, version, "ui", sha, until or "HEAD")
        files = after_work.changed(root, base, until or "HEAD")
        named = list(dict.fromkeys(f"«{label}»" for _, _, label, _ in rows))
        labels = ", ".join(named[:3]) + (f" и ещё {len(named) - 3}" if len(named) > 3 else "")
        if files is None:
            unseen.append(f"в заголовке раздела {labels} нет коммита — допишите «· коммит <номер>», тот, на котором шёл прогон" if not sha else
                          f"коммита {sha} из заголовка раздела {labels} здесь нет — выполните git fetch")
            for c, left, _, b in rows:
                if not left:
                    lacks[c].add(b)
                    reasons[c].append("не видно, на каком коде прошёл" + (f" ({b})" if b else ""))
            continue
        if base != sha:
            unseen.append(f"коммита {sha} из заголовка раздела {labels} здесь нет, сверено с коммитом отчёта {base[:8]}: код коллег, который "
                          "попал в ветку до него, так не виден")
        # a changed unit test or a session's notes (.agents/) change nothing on a screen
        files = [f for f in files if BUILD.fullmatch(from_top(f)) or not from_top(f).startswith(".") and not code_reach.is_test(f)]
        touched, where = scope(root, cases, order, base, until, a, files)
        surface += where
        stale: dict[tuple, list] = {}
        for c, left, _, b in rows:
            why = ["кейса в том коммите нет" if r == "новый кейс" else r for r in touched[c] if not left or r == "кейс изменён"]
            if why:
                lacks[c].add(b)
                stale.setdefault((c, ", ".join(dict.fromkeys(why))), []).append(b)
        for (c, why), bs in stale.items():
            at = ", ".join(b for b in dict.fromkeys(bs) if b)
            reasons[c].append(f"после прогона на {sha[:8]}{f' ({at})' if at else ''}: {why}")
    part = {c: [b for b in browsers if b in lacks[c]] for c in order if len(browsers) > 1 and (c in uneven or 0 < len(lacks[c] & {*browsers}) < len(browsers))}
    return reasons, surface, unseen, part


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

    def out(reasons: dict[str, list[str]], surface: list[str], unseen: list[str] = [], part: dict[str, list[str]] = {}) -> None:
        hit = [c for c in order if reasons[c]]
        for c in hit:
            print(f"{c}\t{'; '.join(dict.fromkeys(reasons[c]))}")
        for line in unseen:
            print("не видно: " + line)
        if part:
            print("не во всех выбранных браузерах: " + "; ".join(f"{c} — {', '.join(bs)}" for c, bs in part.items()))
        if surface:
            print("затронуто: " + " · ".join(dict.fromkeys(surface)))
        print(f"всего: {len(hit)} из {len(order)}")
        sys.exit(0)

    if a.rest:
        a.plan = a.touch = None
        a.code_only = True
        out(*rest(root, cases, order, Path(a.rest), until, a))
    since = a.since
    branch = (git(root, "rev-parse", "--abbrev-ref", "HEAD") or "").strip()
    current = "v" + branch.split("/", 1)[1] if branch.startswith("iteration/") else None
    if since is None:
        tags = (git(root, "tag", "--merged", "HEAD", "--list", "v*", "--sort=-v:refname") or "").split()
        since = next((t for t in tags if t != current), None)
    if since is None or git(root, "rev-parse", "--verify", "-q", since + "^{commit}") is None:
        why = "первая итерация" if since is None else f"метки {since} нет — весь набор"
        out({c: [why] for c in order}, [])
    if a.failed is None:
        reports, gaps = history(root, until, current)
    else:
        given = Path(a.failed)
        reports = [given.read_text(errors="replace")] if given.is_file() else []
        gaps = [] if reports else [f"отчёта {a.failed} нет — упавшие раньше не добавлены"]
    reasons, surface = scope(root, cases, order, since, until, a, fell=still_failed(reports))
    out(reasons, surface or [f"после {since} в экранах, операциях и сборке изменений нет"], gaps)


if __name__ == "__main__":
    main()
