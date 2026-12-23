"""Where the project stands, from the files and git only — the input of pipeline → «Where am I» and of `continue`.

    python3 where_am_i.py [<project dir>]

Prints, in Russian: the branch; the open iteration(s) — two open ones end in a request to ask which is current;
a resume note left by a stopped run (read it first), how long ago the run last wrote here — under half an hour it may
still go on in another window — and whether the note is behind the code; progress files with unfinished rows; each pipeline document
with its version, gates and pins (stale when a «ломает» row came after the pin); the plan's review, the
document-set check, the UI run and the audit with their verdicts; the order chosen after the SRS and the screens'
check against the requirements (references/branch-order.md, docs-consistency → Early mode); how the user wants the
transitions between the stages asked (SKILL.md → Asking before a transition); the open questions of every document by addressee
(doc-versioning/scripts/open_questions.py --pending), each addressee stage still ahead an open point next to that
stage's own; the readiness of the stages between the SRS and the plan — which can start now (their inputs on the branch
and closed), which wait for what, which a nested session holds (plans/<version>/sessions.md), which are written but not closed — the input of
pipeline → What to offer at a close; what the product does not have ("capabilities" of documentation/.dev-pipeline.json) and
the stages that leaves out; and, last, the open points in chain order. On a
clone still on main (no documentation/plans/) the closed iterations come from the tags v<version> and the units landed
since the last tag from the Plan-Unit: trailers; an iteration branch with no tag and no folder here (the current
one, or one on origin not merged into main) is the open iteration, with the open_iteration.py command to enter it.
A document committed on the iteration's branch but not stamped with its version marks its stage as still open
(pipeline → Commit each document as soon as it is written). The numbers are those of the order the iteration was opened
with, read from the iteration and not from the plugin's version (stands_first below; references/old-order.md). Read-only. Python 3.9+, standard library only.
"""
from __future__ import annotations

import functools
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "docs-consistency" / "scripts"))
try:
    import checked as dc_checked  # the document set and its hashes, shared with docs-consistency
except Exception:  # a broken neighbour must not break the answer
    dc_checked = None
sys.path.insert(0, str(HERE.parent.parent / "doc-versioning" / "scripts"))
try:
    import open_questions as oq  # the open questions of every document by addressee (doc-versioning → Открытые вопросы)
except Exception:
    oq = None
sys.path.insert(0, str(HERE))
import project_memory as memory  # noqa: E402 — the list of what was found after a release

PROGRESS = {  # file -> (stage, which statuses mean «not finished»)
    "progress-design.md": ("ui-design", "⏳🔄🔍🔁⛔"), "progress-screen-specs.md": ("screen-spec", "⏳🔄🔍🔁⛔"),
    "progress-test-cases.md": ("ui-test-cases write", "⏳🔄🔍🔁⛔"),
    "progress-scaffold.md": ("repo-scaffold", "⏳🔄🔍🔁⛔"), "progress.md": ("work", "⏳🔄🔍🔁⛔"),
    "progress-stands.md": ("deploy-topology (стенды)", "⏳🔄🔍🔁⛔"), "progress-deploy.md": ("deploy-topology", "⏳🔄🔍🔁⛔"),
    "progress-ci.md": ("ci-pipeline", "⏳🔄🔍🔁⛔"),
    "test-run.md": ("ui-test-cases run", "⏳🔄"), "security-audit.md": ("security-audit", "⏳🔄🔍"),
}
STATUS_WORD = {"⏳": "ждут", "🔄": "в работе", "🔍": "на проверке", "🔁": "возвращены", "⛔": "остановлены"}
VERSION_RX = re.compile(r"\d+\.\d+\.\d+")


def git(root: Path, *args: str) -> str:
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def plan_units(root: Path, rng: str) -> list[str]:
    """Plan-Unit ids of the commits in rng, read from the message body: a Plan-Unit line that a blank line
    keeps out of git's trailer block still counts (work → references/run-hygiene.md → Commits)."""
    return re.findall(r"^Plan-Unit:\s*(\S+)\s*$", git(root, "log", rng, "--format=%B"), re.M)


def git_ok(root: Path, *args: str) -> bool:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=60).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def vkey(v: str) -> tuple:
    """1.2.0 / 1.2 / v3 (the old numbers: doc-versioning → references/changelog.md → Old numbers) as a comparable tuple."""
    v = v.strip().strip('"\'')
    old = re.fullmatch(r"v(\d+)", v)
    nums = [int(x) for x in re.findall(r"\d+", v)] if not old else [int(old.group(1))]
    return tuple((nums + [0, 0, 0])[:3]) if not old else (-1, nums[0], 0)  # an old number precedes every release


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def front(text: str) -> dict:
    """The frontmatter's scalar keys and its `sources:` list."""
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    meta: dict = {"sources": []}
    key = None
    for line in m.group(1).splitlines():
        kv = re.match(r"([A-Za-z_][\w-]*):\s*(.*)$", line)
        if kv:
            key = kv.group(1)
            if kv.group(2).strip():
                meta[key] = kv.group(2).strip().strip('"\'')
            continue
        item = re.match(r"\s+-\s+(.+)$", line)
        if item and key == "sources":
            meta["sources"].append(item.group(1).strip().strip('"\''))
    return meta


def openapi_info(text: str) -> dict:
    m = re.search(r"^info:\n((?:[ \t]+.*\n?|\n)*)", text, re.M)
    if not m:
        return {"sources": []}
    block = m.group(1)
    meta: dict = {"sources": []}
    for k, rk in (("version", "version"), ("x-reviewed", "reviewed")):
        mm = re.search(rf"^  {k}:\s*['\"]?([^'\"\n]+)", block, re.M)
        if mm:
            meta[rk] = mm.group(1).strip()
    src = re.search(r"^  x-sources:\n((?:    - .*\n?)+)", block, re.M)
    if src:
        meta["sources"] = [l.strip()[2:].strip().strip('"\'') for l in src.group(1).splitlines() if l.strip()]
    rows = []
    log = re.search(r"^  x-changelog:\n((?:    .*\n?)+)", block, re.M)
    if log:
        for item in re.split(r"^    - ", log.group(1), flags=re.M)[1:]:
            ver = re.search(r"version:\s*['\"]?([^'\"\n]+)", item)
            typ = re.search(r"type:\s*['\"]?([^'\"\n]+)", item)
            chg = re.search(r"change:\s*['\"]?([^'\"\n]+)", item)
            if ver:
                rows.append((ver.group(1).strip(), (typ.group(1) if typ else "").strip(), (chg.group(1) if chg else "").strip()))
    meta["rows"] = rows
    return meta


def journal(text: str) -> list:
    """The «Журнал изменений» rows as (version, type, change)."""
    m = re.search(r"^## Журнал изменений\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    rows = []
    for line in (m.group(1).splitlines() if m else []):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 4 and VERSION_RX.search(cells[0]) and not set(cells[0]) <= set("-: "):
            rows.append((cells[0], cells[3], cells[2]))
    return rows


class Doc:
    def __init__(self, root: Path, rel: str, label: str, stage: int, gate: str = ""):
        self.root, self.rel, self.label, self.stage, self.gate = root, rel, label, stage, gate
        self.path = root / rel
        text = read(self.path)
        if rel.endswith("openapi.yaml"):
            self.meta = openapi_info(text)
            self.rows = self.meta.get("rows", [])
        else:
            self.meta = front(text)
            self.rows = journal(text)


def registry(root: Path) -> list:
    """The pipeline's documents at their canonical paths (doc-versioning → Registry), in chain order."""
    d = "documentation/"
    docs = [
        Doc(root, d + "requirements/business-requirements/business-requirements.md", "бизнес-требования", 1, "grill"),
        Doc(root, d + "requirements/srs/srs.md", "SRS", 2, "srs"),
        Doc(root, d + "db/schema.md", "схема БД", 3, "review"),
        Doc(root, d + "api/openapi.yaml", "API (OpenAPI)", 4, "review"),
        Doc(root, d + "architecture/architecture.md", "архитектура — основа", 5, "review"),
        Doc(root, d + "architecture/domain.md", "доменная модель", 5, "review"),
    ]
    for p in sorted((root / d / "architecture/scenarios").glob("*/*.md")):
        docs.append(Doc(root, p.relative_to(root).as_posix(), f"сценарии {p.parent.name}/{p.stem}", 5, "review"))
    for p in sorted((root / d / "ui").glob("screen-specs/S-*.md")) + sorted((root / d / "ui").glob("*/screen-specs/S-*.md")):
        docs.append(Doc(root, p.relative_to(root).as_posix(), f"ТЗ на экран {p.stem.split('-')[0]}-{p.stem.split('-')[1]}"
                        if p.stem.count("-") else p.stem, 8, "review"))
    return docs


def pins(doc: Doc, by_path: dict) -> list:
    """One line per pin that is behind its source: stale (a «ломает» after it), behind («добавляет»), refresh."""
    out = []
    for src in doc.meta.get("sources", []):
        if "@" not in src:
            continue
        path, pin = src.rsplit("@", 1)
        source = by_path.get(path)
        if not source or not source.path.is_file() or "version" not in source.meta:
            continue
        cur = source.meta["version"]
        if vkey(pin) >= vkey(cur):
            continue
        after = [r for r in source.rows if vkey(r[0]) > vkey(pin)]
        types = {r[1] for r in after}
        if "ломает" in types:
            what = "; ".join(r[2][:70] for r in after if r[1] == "ломает")[:200]
            out.append(f"устарел: {Path(path).name}@{pin}, сейчас {cur} — ломает: {what}")
        elif "добавляет" in types:
            out.append(f"отстаёт: {Path(path).name}@{pin}, сейчас {cur} — только «добавляет» (дело сверки документов)")
        else:
            out.append(f"пин обновится штампом: {Path(path).name}@{pin}, сейчас {cur} — только «уточняет»")
    return out


def srs_gates(root: Path) -> tuple:
    """The SRS's last stamp commit: (subject, grill, review, commits after it, uncommitted). The whole log, not the
    folder's: a close commit with nothing to stamp is empty (doc-versioning → version-birth, step 2)."""
    log = git(root, "log", "--format=%H\t%s", "-n", "3000")
    for line in log.splitlines():
        sha, _, subj = line.partition("\t")
        if re.match(r"docs: SRS \d", subj):
            grill = re.search(r"grill:\s*([^·]+)", subj)
            review = re.search(r"review:\s*([^·]+)", subj)
            after = git(root, "log", "--oneline", f"{sha}..HEAD", "--", "documentation/requirements/srs/")
            dirty = git(root, "status", "--porcelain", "--", "documentation/requirements/srs/")
            return (subj, grill.group(1).strip() if grill else "в штампе не названо",
                    review.group(1).strip() if review else "в штампе не названо",
                    len(after.splitlines()) if after else 0, bool(dirty))
    return None


def progress(folder: Path) -> list:
    out = []
    for name, (stage, unfinished) in PROGRESS.items():
        p = folder / name
        text = read(p)
        if not text:
            continue
        rows = [l for l in text.splitlines() if l.startswith("|") and not re.match(r"\|\s*-", l)]
        counts = {s: sum(1 for l in rows if s in l) for s in unfinished}
        left = {s: n for s, n in counts.items() if n}
        bar = re.search(r"[█░]{5,}[^\n]*?(\d{1,3})\s*%", text)
        count = re.search(r"^[^|#\n]{0,40}?(\d+\s*из\s*\d+[^\n]*)$", text, re.M)
        verdict = re.search(r"^Verdict:\s*(\S+)", text, re.M)
        state = (count.group(1).strip() if count else (bar.group(1) + "%" if bar else ""))
        tail = ", ".join(f"{STATUS_WORD[s]} {n}" for s, n in left.items())
        out.append((name, stage, state, tail, verdict.group(1) if verdict else "", bool(left)))
    return out


def written_here(folder: Path) -> dict:
    """{file name: when} of what the asking chat itself wrote into this version's folder, by its own transcript: after a
    compaction it reads its own fresh files and must not take itself for another window."""
    chat, out = re.sub(r"[^\w-]", "", os.environ.get("CLAUDE_CODE_SESSION_ID", "")), {}
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    for log in (home / "projects").glob(f"*/{chat}.jsonl") if chat else ():
        try:
            with open(log, encoding="utf-8", errors="replace") as fh:
                lines = [l for l in fh if f"plans/{folder.name}/" in l]
        except OSError:
            continue
        for line in lines:
            try:
                row = json.loads(line)
                result = row.get("toolUseResult")   # of an edit that went through: a read has no path here, a refused edit is a text
                path = result.get("filePath") if isinstance(result, dict) else ""
                when = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")).timestamp()
                if path and Path(path).parent.resolve() == folder:
                    out[Path(path).name] = max(when, out.get(Path(path).name, 0))
            except (ValueError, KeyError, TypeError, AttributeError):
                continue   # a line cut short, or of another shape
    return out


def last_trace(root: Path, folder: Path, note: str) -> tuple[float, str] | None:
    """(minutes ago, file) of the stopped run's last write by somebody else; None when nothing says it goes on: the chat that
    asks leads it, or every report is committed — a stop does that, and in a fresh clone a file's time is the clone's."""
    from subsessions import age   # it reads this file: imported here, not at the top
    folder = folder.resolve()
    audit = ("security-audit.md", "resume-audit.md")
    rows = git(root, "status", "--porcelain", "-z", "--untracked-files=all", "--ignored", "--", str(folder)).split("\0")
    names = {r.rsplit("/", 1)[-1] for r in rows}
    files = [folder / n for n in names if n.endswith(".md") and n != "sessions.md" and (n in audit) == (note in audit)
             and (folder / n).is_file()]
    if not files:
        return None
    mine = written_here(folder)
    theirs = lambda p: p.stat().st_mtime > mine.get(p.name, 0) + 60   # the two clocks are read a moment apart
    if note in mine and not theirs(folder / note):
        return None
    if note not in audit:   # the agents of a run write there; a machine that only received the branch has no such folder
        runs = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "pipeline-work" / folder.name
        files += [p for p in runs.iterdir() if p.is_file()] if runs.is_dir() else []
    return min(((age(p), p.name) for p in files if theirs(p)), default=None)


def behind(root: Path, text: str) -> str:
    """The last commit of the code when the note is older than it, «<sha> (<time>)». By the minute, as the note has no seconds,
    and by the author's date: a push may lay the same commits anew, later than the note. Reports and the site's pages, always
    committed after the note, are not the code."""
    said = re.search(r"Обновлено:[\s*]*(\d{4}-\d\d-\d\d)[ T](\d\d:\d\d)(?::\d\d)?(?: ?([+-]\d\d:?\d\d))?", text)
    sha, _, when = git(root, "--no-literal-pathspecs", "log", "-1", "--format=%h %at", "--", ".", ":(exclude)documentation/plans",
                       ":(exclude)documentation/_web-docs").partition(" ")
    if not said or not when.isdigit():
        return ""
    try:   # with no offset — this machine's zone
        noted = datetime.strptime(" ".join(filter(None, said.groups())), "%Y-%m-%d %H:%M" + (" %z" if said.group(3) else "")).timestamp()
    except (ValueError, OverflowError):
        return ""
    return f"{sha} ({datetime.fromtimestamp(int(when)):%Y-%m-%d %H:%M})" if int(when) // 60 > noted // 60 else ""


def iterations(plans: Path) -> tuple:
    if not plans.is_dir():
        return [], []
    vs = sorted((p for p in plans.iterdir() if p.is_dir() and re.fullmatch(r"\d+\.\d+\.\d+", p.name)),
                key=lambda p: vkey(p.name))
    return [p.name for p in vs if not (p / "summary.md").exists()], [p.name for p in vs if (p / "summary.md").exists()]


def ask_origin(root: Path, *refs: str, wait: int = 3) -> dict | None:
    """What origin holds under these names, {ref: sha}; None — it did not answer or did not let us in. Asked by the way, often
    with nobody at the keyboard: no password is ever asked for, and past the wait the whole group is ended, ssh included."""
    ssh = os.environ.get("GIT_SSH_COMMAND") or git(root, "config", "core.sshCommand") or "ssh"
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "", "SSH_ASKPASS_REQUIRE": "never", "GCM_INTERACTIVE": "never"}
    if "GIT_SSH" not in env:   # a program of the user's own, which may not know these options
        env["GIT_SSH_COMMAND"] = f"{ssh} -o BatchMode=yes -o ConnectTimeout={wait}"
    try:
        p = subprocess.Popen(["git", "-C", str(root), "ls-remote", "origin", *refs], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True, env=env, start_new_session=True)
    except OSError:
        return None
    try:
        out, _ = p.communicate(timeout=wait)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        return None
    return {ref: sha for sha, _, ref in (l.partition("\t") for l in out.splitlines())} if p.returncode == 0 else None


def closed_versions(root: Path) -> dict:
    """{version: the ref that holds its committed summary.md}: what is open here first, then the iteration branches, here and on
    origin — a next iteration cut from main before the merge has no folder of the closed one."""
    names = git(root, "ls-tree", "-r", "--name-only", "HEAD", "--", "documentation/plans/").splitlines()
    out = {m.group(1): "HEAD" for n in names if (m := re.fullmatch(r"documentation/plans/(\d+\.\d+\.\d+)/summary\.md", n))}
    for ref in git(root, "for-each-ref", "--format=%(refname)", "refs/heads/iteration/", "refs/remotes/origin/iteration/").split():
        v = ref.rsplit("/", 1)[-1]
        if VERSION_RX.fullmatch(v) and v not in out and git_ok(root, "cat-file", "-e", f"{ref}:./documentation/plans/{v}/summary.md"):
            out[v] = ref
    return out


def no_tag(root: Path, version: str, ref: str = "") -> bool:
    """Whether the user said this version stays without a tag (tag_iteration.py --forget writes it into "declined")."""
    lines = [x for r in {"", ref} for x in [(answers(root, r) or {}).get("declined")] if isinstance(x, list)]
    return any(re.match(rf"{re.escape(version)}\s*·\s*метк", str(x), re.I) for one in lines for x in one)


def lost_tag(root: Path, marked: set) -> str:
    """Why the last closed version counts as left without its tag when no mark says so: its session ended between the summary and
    tag_iteration.py, or that was another machine. "" — the tag is here or on origin, the user refused it, or the project does
    without such tags: it has others and none is v<number>, or a second version is closed and there is not one tag. A first
    version with no tag at all is named: that is how every project's first close looks when it is cut off."""
    closed = closed_versions(root)
    v = max(closed, key=vkey, default="")
    tags = git(root, "tag", "--list").split()
    ours = lambda names: any(re.fullmatch(r"v\d+\.\d+\.\d+", t) for t in names)
    if not v or v in marked or f"v{v}" in tags or (not ours(tags) if tags else len(closed) > 1) or no_tag(root, v, closed[v]):
        return ""
    where, more = " нет", ""
    if git_ok(root, "remote", "get-url", "origin"):   # the only question to the server, and only with a tag missing
        there = ask_origin(root, f"refs/tags/v{v}" if tags else "refs/tags/*")
        names = {r.removeprefix("refs/tags/") for r in there or ()}
        if f"v{v}" in names or names and not ours(names):
            return ""
        where = " нет ни здесь, ни в origin" if there is not None else (
            " здесь нет; есть ли она в origin, не проверено: сервер не ответил")
        more = "; есть в origin — возьмёт её оттуда, закрывали на другой машине — не поставит, а назовёт, кого попросить"
    who = git(root, "log", "-1", "--diff-filter=A", "--format=%an, %as", closed[v], "--", f"documentation/plans/{v}/summary.md")
    return (f"закрытие итерации {v} не доведено: итог закоммичен ({who or 'автор не виден'}), а метки v{v}{where}. "
            f"Запустить python3 \"{HERE / 'tag_iteration.py'}\" \"{root}\" {v} — проверит закрытие, отправит ветку и поставит метку{more}")


def untagged(root: Path) -> list:
    """A line per iteration whose close did not reach its tag. A mark tag_iteration.py left on this machine
    (refs/pipeline/untagged/<version>/<kind>) names any version and the cause; without one the last closed version alone is
    looked at (lost_tag)."""
    out, marked = [], set()
    for ref in git(root, "for-each-ref", "--format=%(refname)", "refs/pipeline/untagged/").split():
        v, kind = ref.split("/")[-2:]
        marked.add(v)
        if not git_ok(root, "rev-parse", "-q", "--verify", f"refs/tags/v{v}"):
            why = (f"ветка iteration/{v} при закрытии не отправилась" if kind == "commit" else
                   "закрытие остановилось перед меткой — на чужих коммитах, на ошибке в документе или на прерванном запуске")
            out.append(f"закрытие итерации {v} не доведено, метки v{v} нет: {why}. "
                       f"Запустить python3 \"{HERE / 'tag_iteration.py'}\" \"{root}\" {v} — отправит ветку и поставит метку, "
                       "открытую здесь ветку и незакоммиченное не тронет")
    lost = lost_tag(root, marked)
    return [line + ". Отправлять никогда не будут или метка не нужна — pipeline → references/where-am-i.md, п. 2"
            for line in [*out, *([lost] if lost else [])]]


def main_ref(root: Path) -> str | None:
    return next((b for b in ("origin/main", "main", "origin/master", "master")
                 if git_ok(root, "rev-parse", "-q", "--verify", b)), None)


def branch_iterations(root: Path, branch: str, closed: list) -> list:
    """Open iterations named only by a branch, with no plans/ folder here (a fresh clone, or another person's pushed
    work): [(version, ref)] — the current branch alone when it is one, else every iteration branch here or on origin
    whose version is not closed — no tag, no summary on it — and is not merged into main."""
    done = set(closed) | set(closed_versions(root)) | {t[1:] for t in git(root, "tag", "--list", "v*").split()}
    m = re.match(r"iteration/(\d+\.\d+\.\d+)$", branch)
    if m:
        return [] if m.group(1) in done else [(m.group(1), branch)]
    into = main_ref(root)
    found: dict = {}
    for ref in git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads/iteration/",
                   "refs/remotes/origin/iteration/").split():
        v = ref.rsplit("/", 1)[-1]
        if VERSION_RX.fullmatch(v) and v not in done and v not in found and not (
                into and git_ok(root, "merge-base", "--is-ancestor", ref, into)):
            found[v] = ref
    return sorted(found.items(), key=lambda kv: vkey(kv[0]))


DOC_FILES = {"documentation/requirements/srs/srs.md": "documentation/requirements/srs",
             "documentation/db/schema.md": "documentation/db", "documentation/api/openapi.yaml": "documentation/api"}
NOT_A_STAGE_COMMIT = re.compile(r"^docs: решение изменено|\(плагин \d")


WRITTEN = re.compile(r"написан[аоы]?, этап не закрыт")
# the stage-close commit of each document's stage: «docs: <документ> <version> · review: …», empty when nothing was
# stamped — a first release, or nothing changed since the last stamp (doc-versioning → version-birth, step 2). The
# document's name stands before the version («ТЗ на экраны 2.3.0 — … API 860f…» is no API close), and a non-empty
# commit counts only if it touched the document's own file — a stamp moves its version line.
CLOSE_KEY = (("requirements/srs/", r"\bSRS\b"), ("db/", r"схем\w* БД"), ("api/", r"\bAPI\b"),
             ("architecture/", r"архитектур|доменн\w* модел|сценари"), ("screen-specs/", r"ТЗ на экран"))
NOT_CLOSE = re.compile(r"этап не закрыт|^docs: решение изменено|— как есть|\(плагин \d")
ALL_CLOSE = re.compile(r"^docs: документы \S+ перед тегом|^docs: publish document versions")


def stage_key(doc: Doc) -> str | None:
    """How a commit subject names the document's stage («SRS», «схема БД», «API», «архитектура», «ТЗ на экран»)."""
    return next((k for part, k in CLOSE_KEY if part in doc.rel), None)


def close_commit(root: Path, doc: Doc, span: str = "HEAD") -> tuple[str, str]:
    """The newest commit in span that closed the document's stage — read from the whole log, since an empty close
    commit touches no file: (sha, subject), or ("", "")."""
    key = stage_key(doc)
    if not key:
        return "", ""
    for line in git(root, "log", "--format=%H\t%s", "-n", "3000", span).splitlines():
        sha, _, subj = line.partition("\t")
        if ALL_CLOSE.search(subj):
            return sha, subj
        name = re.match(r"docs: (.+?)\s\d+\.\d+\.\d+\b(.*)", subj)   # the document's name comes before the version
        if not name or not re.search(key, name.group(1)) or "review:" not in name.group(2) or NOT_CLOSE.search(subj):
            continue
        files = git(root, "show", "--name-only", "--format=", sha).split()
        if not files or doc.rel in files:   # empty, or it stamped this document (the version line is in its file)
            return sha, subj
    return "", ""


def gate_state(subject: str, gate: str) -> str:
    """A gate's state named in a close commit — «grill: пропущен», «review: прошёл» — or ""."""
    m = re.search(rf"{gate}:\s*([^·]+)", subject)
    return m.group(1).strip() if m else ""


def unstamped(root: Path, doc: Doc, version: str | None) -> bool:
    """Written or changed on this iteration's branch by its stage, and its stage not closed yet (its gates and its
    stamp). Decision changes and plugin-format commits do not count. A first release is written at the iteration's
    version already: it is open from its writer's commit («написан, этап не закрыт») to its stage's close commit."""
    if not version or not doc.path.is_file():
        return False
    into = main_ref(root)
    base = git(root, "merge-base", "HEAD", into) if into else ""
    span = f"{base}..HEAD" if base else "HEAD"
    log = git(root, "log", "--format=%H\t%s", span, "--", DOC_FILES.get(doc.rel, doc.rel)).splitlines()
    if doc.meta.get("version") != version:
        return any(l.partition("\t")[2] and not NOT_A_STAGE_COMMIT.search(l.partition("\t")[2]) for l in log)
    key = stage_key(doc) or "."   # another stage's writer commit may touch these files (a migration with the
    written = {l.partition("\t")[0] for l in log    # architecture) — it does not reopen this stage
               if WRITTEN.search(l.partition("\t")[2]) and re.search(key, l.partition("\t")[2])}
    if not written:
        return False
    closed, _ = close_commit(root, doc, span)
    for line in git(root, "log", "--format=%H", span).splitlines():   # newest first: which came last
        if line == closed:
            return False
        if line in written:
            return True
    return False


def plan_state(folder: Path) -> list:
    out, opens = [], []
    plan, review = folder / "plan.md", folder / "plan-review.md"
    if plan.is_file():
        line = "план: plan.md"
        if not review.is_file():
            line += " · plan-review: не запускался"
            opens.append("ревью плана (plan-review) не запускалось — `plan` запускает его сам")
        else:
            head = read(review).splitlines()[:3]
            verdict = next((l.split(":", 1)[1].strip() for l in head if l.startswith("Verdict:")), "нет строки Verdict")
            line += f" · plan-review: {verdict}"
            chk = next((l.split(":", 1)[1].strip() for l in head if l.startswith("checked:")), None)
            if chk:
                now = hashlib.sha256(plan.read_bytes()).hexdigest()
                if not (now.startswith(chk) or chk.startswith(now)):
                    line += " · план изменён после проверки"
                    opens.append("план изменён после plan-review — проверить заново до work")
            if not verdict.startswith("PASS"):
                opens.append(f"plan-review: {verdict} — план не прошёл проверку")
        out.append(line)
    return out, opens


def plan_files(root: Path, version: str, ref: str = "") -> set[str]:
    """The files git holds in documentation/plans/<version>/, by their path inside it."""
    where = f"documentation/plans/{version}/"
    return {p[len(where):] for p in git(root, "-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", ref or "HEAD", "--",
                                        where).splitlines() if p.startswith(where)}


@functools.lru_cache(maxsize=None)
def moved_to(root: Path, old: str, ref: str) -> frozenset:
    """The versions whose folders took files in the commit that emptied plans/<old>/. Read once a run: for a number with no
    files git walks the whole history, and every answer read from the file asks again."""
    moved = git(root, "log", "-1", "--format=%H", ref, "--", f"documentation/plans/{old}")
    names = git(root, "diff-tree", "-r", "--no-commit-id", "--name-status", "--no-renames", "--relative", moved) if moved else ""
    return frozenset(re.findall(r'^A\s+"?documentation/plans/(\d+\.\d+\.\d+)/', names, re.M))


def renamed(root: Path, old: str, new: str, ref: str = "", seen: tuple = ()) -> bool:
    """Whether the iteration <new> is <old> under another number: `plan` changed its level (pipeline →
    references/service-version.md → The level, re-checked). Git itself has to show the move — the commit that emptied the old
    folder filled the new one, or the same files lie in the new folder with nothing committed yet. A number with no files and
    no tag proves nothing: it is as well the next version, whose list is made while this one is still open."""
    if git(root, "rev-parse", "-q", "--verify", f"refs/tags/v{old}"):
        return False
    here, plans = plan_files(root, old, ref), root / "documentation/plans"
    if here:
        return not ref and not any((plans / old / p).is_file() for p in here) and any((plans / new / p).is_file() for p in here)
    to = moved_to(root, old, ref or "HEAD") - {old, *seen}
    return new in to or any(renamed(root, v, new, ref, (*seen, old)) for v in to)


def former_names(root: Path, version: str | None, data: dict, ref: str = "") -> set[str]:
    """Numbers the answers file still carries for this iteration from before it was renamed: the rename is several steps in
    several places, and a session can stop between them. Without this the iteration would lose its order, answers and refusals."""
    lines = [x for v in data.values() for x in (v if isinstance(v, list) else [v])]
    heads = {str(x).partition("·")[0].strip() for x in lines if "·" in str(x)} - {version}
    return {h for h in heads if re.fullmatch(r"\d+\.\d+\.\d+", h) and renamed(root, h, version, ref)} if version else set()


def answers(root: Path, ref: str = "") -> dict | None:
    """documentation/.dev-pipeline.json, here or on another branch; None — it is there and cannot be read."""
    try:
        import json as _json
        data = _json.loads((git(root, "show", f"{ref}:./documentation/.dev-pipeline.json") if ref else
                            read(root / "documentation/.dev-pipeline.json")) or "{}")
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def answer(doc: Path, key: str, version: str | None, ref: str = "") -> str:
    """An answer recorded for this iteration only: the text after «<version> · » of that key in
    documentation/.dev-pipeline.json (or in another branch's copy), "" when the line is absent, broken or of
    another version. "chain" and "transitions" may hold a line for each open iteration."""
    data = answers(doc.parent, ref) or {}
    said = data.get(key, "")
    lines = {h.strip(): tail.strip().lower() for h, _, tail in (str(x).partition("·") for x in (said if isinstance(said, list) else [said]))}
    if not version or not any(lines):
        return ""
    if version in lines:
        return lines[version]
    return next((lines[h] for h in sorted(former_names(doc.parent, version, data, ref)) if h in lines), "")


def order(doc: Path, version: str | None) -> str:
    """The answer to the order question (pipeline → references/branch-order.md); with none — an iteration opened before
    the rule, or one with no screens to draw — nothing is held back."""
    return answer(doc, "order", version)


# A stage's id in this file and in open_questions.py is its number in the order before 1.2.322, when the stands, the kit and
# the CI workflow were all built after the audit; the stands became a stage of their own with the new order, so their id
# stands outside it. What is printed and what "declined" holds is the stage's place in the iteration's own order.
CI, KIT, STANDS = 17, 15, 20
TAG = 21   # no stage: the version's tag, which the user may refuse too (tag_iteration.py --forget)
NEW_ORDER = (1, 2, 3, 4, 5, 6, STANDS, CI, 7, 8, 9, 10, 11, 12, 13, 14, KIT, 16)
STANDS_FIRST = "стенды и ci сразу после каркаса"   # the value of "chain"; answer() reads in lower case


def stands_first(root: Path, version: str | None) -> bool:
    """Whether this iteration goes by the order with the stands and CI right after the skeleton. The iteration says it
    itself: open_iteration.py (or subsessions.py plan, when the list is made before the branch) writes "chain" beside the
    other answers when the iteration starts. No line — it was opened before that order and is finished by the old one
    (references/old-order.md), whatever plugin runs now. No version — nothing is open, the next iteration is a new one."""
    if not version:
        return True
    if answer(root / "documentation", "chain", version) == STANDS_FIRST:
        return True
    return any(answer(root / "documentation", "chain", version, ref) == STANDS_FIRST
               for ref in (f"refs/heads/iteration/{version}", f"refs/remotes/origin/iteration/{version}"))


def stray_chain(root: Path, version: str | None) -> str:
    """Said when this iteration goes by the old order while "chain" names a number the project does not have: most likely the
    iteration was renamed in a way git does not show (two commits, a history cut short, a folder with nothing in git yet), and
    without this line it would go by the old order in silence. A branch with nothing of its own is a rename's leftover."""
    if not version or stands_first(root, version):
        return ""
    said = (answers(root) or {}).get("chain", "")
    heads = {str(x).partition("·")[0].strip() for x in (said if isinstance(said, list) else [said])} - {version}
    lost = [h for h in sorted(heads) if re.fullmatch(r"\d+\.\d+\.\d+", h)
            and not (root / "documentation/plans" / h).is_dir() and not plan_files(root, h)
            and not git_ok(root, "rev-parse", "-q", "--verify", f"refs/tags/v{h}")
            and not any(git(root, "rev-list", "-n", "1", ref, "--not", "HEAD")
                        for ref in (f"refs/heads/iteration/{h}", f"refs/remotes/origin/iteration/{h}"))]
    if not lost:
        return ""
    return (f"порядок этапов в documentation/.dev-pipeline.json записан для {', '.join(lost)}, а такой версии в проекте нет: ни папки, "
            f"ни метки, ни своей ветки. Если это прежний номер итерации {version} — поставить в файле {version} во всех записях с ним, "
            "закоммитить и запустить снова; если нет — удалить эту запись. До этого итерация идёт по прежнему порядку")


def place(stage: int, new: bool) -> int:
    """The number a person sees for a stage id, in the iteration's order."""
    return NEW_ORDER.index(stage) + 1 if new and stage in NEW_ORDER else stage


def stage_at(number: int, new: bool) -> int:
    """place() read backwards."""
    return NEW_ORDER[number - 1] if new and 0 < number <= len(NEW_ORDER) else number


WAYS = {"each": "на каждом этапе", "forks": "только на развилках и остановках"}


def transitions_line(doc: Path, version: str | None, nested: bool = False) -> str:
    """How the transitions are asked in this iteration, and what that means at a close (pipeline → SKILL.md → Asking
    before a transition). Never chosen is a state of its own: neither way is assumed for the user. The line to write
    instead of a question is printed here because a session reads this output at every close, the texts' file not always."""
    way = answer(doc, "transitions", version)
    line = ("«<Что готово>. Дальше — <этап>, в сессии «<название>». Остановить можно в любой момент: напишите «стоп» в той сессии.»"
            if nested else "«<Что готово>, перехожу к <этап>. Остановить можно в любой момент: напишите «стоп».» — и начать его (в подсессии — строка из whoami, следующий этап здесь не начинать)")
    return "Переходы между этапами: " + (
        f"спрашивать {way}" + (f" — вопрос, где ответы только «Да» и «Остановиться», не задавать: написать пользователю {line}. "
                               "Остальное спрашивать всегда, ревью документа тоже: отказ от ревью — только слова пользователя о самом "
                               "ревью (pipeline → references/gates.md → What is always asked)"
                               if way == WAYS["forks"] else "") if way in WAYS.values() else
        "как спрашивать, не выбрано — выбор предложить в первом же таком вопросе (pipeline → references/transition-texts.md → "
        "How transitions are asked)") + stack_line(doc, nested) + order_line(doc, version)


def order_line(doc: Path, version: str | None) -> str:
    """Said at every close of an iteration opened by the old order: the chain table the session reads is the new one."""
    if stands_first(doc.parent, version):
        return ""
    if answers(doc.parent) is None:
        return (". Порядок этапов не прочитан: documentation/.dev-pipeline.json испорчен — поправить его и запустить снова, до этого "
                "следующий этап не предлагать")
    return (". Порядок этапов — прежний, с ним итерация открыта: отдельного этапа стендов нет, CI не после каркаса; после аудита "
            "(14) — релиз (15: стенды, если их нет, и комплект), эксплуатация (16), CI (17), закрытие. Следующий этап — по "
            "pipeline → references/old-order.md, а не по таблице SKILL.md")


def stack_line(doc: Path, nested: bool) -> str:
    """A new project's architecture begins with the stack question in place of the transition, whichever way transitions are
    asked (clean-architecture-design → references/stack-proposal.md); said only while there is an SRS and no architecture."""
    if not (doc / "requirements/srs/srs.md").is_file() or (doc / "architecture/architecture.md").is_file():
        return ""
    return (". Архитектура нового проекта: " +
            ("о переходе к ней спрашивает её собственная сессия — вопросом о стеке или, когда стек уже назван, обычным; "
             "закрывающая сессия говорит только строку" if nested else
             "пока стек никто не назвал, вместо вопроса «Проектируем архитектуру?» — вопрос о стеке") +
            " (pipeline → references/transition-texts.md → Design)")


REFUSED = ((r"стенд", STANDS), (r"ci\b", CI), (r"сверк", 10), (r"ui|при[её]мк", 13), (r"аудит", 14), (r"комплект|релиз", KIT),
           (r"эксплуатац|инструкц", 16), (r"бизнес", 1), (r"srs", 2), (r"схем", 3), (r"api", 4), (r"архитект", 5), (r"каркас", 6),
           (r"макет", 7), (r"тз", 8), (r"тест-кейс", 9), (r"план", 11), (r"разработ", 12), (r"метк", TAG))


def refusals(doc: Path, version: str | None) -> tuple[dict, list]:
    """({stage id: reason}, [lines not understood]) of "declined" in documentation/.dev-pipeline.json: «<version> · <stage>
    · <reason>» (pipeline → SKILL.md → Asking before a transition). The stage is its word, the same in either order. Lines
    of plugins before 1.2.322 hold a number, written from the order the iteration goes by and read by it."""
    data = answers(doc.parent) or {}
    lines = data.get("declined", [])
    out, odd, new, was = {}, [], stands_first(doc.parent, version), former_names(doc.parent, version, data)
    for line in lines if isinstance(lines, list) else []:
        part = [x.strip() for x in str(line).split("·", 2)]
        if not version or not part[0] or part[0] not in {version, *was}:
            continue
        word = part[1].lower() if len(part) > 1 else ""
        n = stage_at(int(word), new) if word.isdigit() else next((n for rx, n in REFUSED if re.match(rx, word)), None)
        if n is None:
            odd.append(str(line))
        else:
            out[n] = part[2] if len(part) == 3 and part[2] else "пользователь отказался"
    return out, odd


def declined(doc: Path, version: str | None) -> dict:
    """Stages the user refused in this iteration and did not build after all: the stands refused at the skeleton are asked
    about again where they are needed, and once they stand, the old refusal must not keep CI away."""
    folder = doc / "plans" / version if version else None
    return {n: why for n, why in refusals(doc, version)[0].items() if not built_anyway(doc.parent, folder, n)}


def built_anyway(root: Path, folder: Path | None, n: int) -> bool:
    return (n == STANDS and stands_ready(root, folder) or n == CI and ci_ready(root, folder)[0] or
            n == TAG and bool(folder) and git_ok(root, "rev-parse", "-q", "--verify", f"refs/tags/v{folder.name}"))


def refusal_lines(doc: Path, version: str | None) -> list:
    """What to say about the refusals, in the order of the iteration's chain; close_iteration.py prints them too."""
    new = stands_first(doc.parent, version)
    said, odd = refusals(doc, version)
    live = declined(doc, version)
    out = [f"отказ от этапа {place(n, new)}: {said[n]} — снова не предлагать, при закрытии перенести в итог" if n in live else
           f"отказ от этапа {place(n, new)} больше не действует: этап сделан — убрать его строку из \"declined\""
           for n in sorted(said, key=lambda n: place(n, new)) if n != TAG]
    if TAG in said:
        out.append(f"версия {version} остаётся без метки: {said[TAG]} — не напоминать" if TAG in live else
                   f"отказ от метки v{version} больше не действует: метка стоит — убрать его строку из \"declined\"")
    return out + [f"!! отказ не прочитан: «{x}» — этап назвать словом: стенды, CI, сверка документов, UI-тесты, аудит, комплект, "
                  "эксплуатация" for x in odd]


HOTFIX_EDIT = re.compile(r"^Plan-Unit:\s*(?:\d+\.\d+\.\d+/chat-\d+|fix/\S+)\s*$", re.M)


def by_hotfix(root: Path, path: str, was: str) -> bool:
    """Every commit that moved the file since the check (its hash then: was) is a hotfix's documents' commit — «docs:
    решение изменено — …» with the trailer chat-<n> or fix/<name> (work → references/chat-change.md, step 2). The user
    gave up the check of such lines; a changed decision without that trailer still makes the check stale."""
    if git(root, "status", "--porcelain", "--", path):
        return False
    for c in git(root, "log", "--format=%H%x1f%B%x1e", "--", path).split("\x1e"):
        sha, _, body = c.strip().partition("\x1f")
        if not body.startswith("docs: решение изменено") or not HOTFIX_EDIT.search(body):
            return False
        if git(root, "rev-parse", "-q", "--verify", f"{sha}^:./{path}").startswith(was[:7]):
            return True
    return False


def moved_since(root: Path, rep: Path, patterns: list | None = None) -> tuple[list, list]:
    """What moved since the check: (what makes it stale, the names of the files only hotfixes touched)."""
    if dc_checked is None:
        return [], []
    then = dc_checked.recorded(rep)
    moved = dc_checked.diff(root, rep, patterns)
    fixed = [p for k, p in moved if k == "changed" and by_hotfix(root, p, then[p])]
    return [(k, p) for k, p in moved if p not in fixed], [Path(p).name for p in fixed]


def screens_check(root: Path, folder: Path | None) -> tuple:
    """(line, open point, passed) for the early check — the screens against the requirements, the mockups' gate
    (docs-consistency → Early mode; report plans/<version>/screens-check.md). No report → ("", None, False)."""
    rep = folder / "screens-check.md" if folder else None
    if rep is None or not rep.is_file():
        return "", None, False
    verdict = (read(rep).splitlines() or [""])[0].replace("Verdict:", "").strip() or "нет строки Verdict"
    line = f"сверка экранов со спецификацией: {verdict}"
    moved, fixed = moved_since(root, rep, dc_checked.EARLY_PATTERNS if dc_checked else None)
    if moved:
        names = ", ".join(Path(p).name for _, p in moved[:4]) + (" …" if len(moved) > 4 else "")
        return (f"{line} · после неё изменены: {names}",
                "сверка экранов устарела: спецификация или реестр кадров изменились после неё — сверить заново "
                "(ui-design → references/after-frames.md, шаг 2)", False)
    if fixed:
        line += f" · после неё hotfix поправил строки: {', '.join(fixed)} — повтор не нужен"
    ok = verdict.startswith("PASS")
    return line, None if ok else f"сверка экранов со спецификацией: {verdict}", ok


def consistency(root: Path, folder: Path) -> tuple:
    rep = folder / "docs-consistency.md"
    if not rep.is_file():
        return "сверка (docs-consistency): не запускалась в этой итерации", None
    verdict = (read(rep).splitlines() or [""])[0].replace("Verdict:", "").strip() or "нет строки Verdict"
    line = f"сверка (docs-consistency): {verdict}"
    if dc_checked is not None:
        moved, fixed = moved_since(root, rep)
        if moved:
            kinds = {}
            for k, p in moved:
                kinds.setdefault(k, []).append(Path(p).name)
            word = {"changed": "изменены", "gone": "удалены", "new": "не проверялись (новые)"}
            line += " · после сверки: " + "; ".join(f"{word[k]} {', '.join(v[:4])}{' …' if len(v) > 4 else ''}"
                                                    for k, v in kinds.items())
            return line, "сверка устарела: документы изменились после неё — сверить документы заново"
        line += (f" · после сверки hotfix поправил строки: {', '.join(fixed)} — повтор не нужен" if fixed else
                 " · документы с тех пор не менялись")
    return line, None if verdict.startswith("PASS") else f"сверка: {verdict}"


# the stands' point stands right after the skeleton's
OPEN_STAGE = ((r"этап (\d+)", None), (r"^deploy-topology \(стенды\)", 6), (r"бизнес-требован", 1), (r"\bSRS\b", 2), (r"«схема БД", 3), (r"«API", 4),
              (r"«архитектура|«доменная|«сценарии", 5), (r"^repo-scaffold", 6), (r"^ui-design|^макеты", 7),
              (r"«ТЗ на экран|^screen-spec", 8), (r"^ui-test-cases write", 9), (r"^сверка", 10),
              (r"проверка приложения|^ui-test-cases run", 13), (r"аудит|^security-audit", 14),  # before «план»:
              (r"план|plan-review", 11), (r"^work ", 12), (r"^deploy-topology", 15))  # their points name a fix plan


def open_stage(point: str, new: bool) -> int | None:
    """The stage id an open point belongs to, read from its words; None for a resume note and the like."""
    for rx, n in OPEN_STAGE:
        m = re.search(rx, point)
        if m:
            return stage_at(int(m.group(1)), new) if n is None else n
    return None


def position(root: Path, docs: list, version: str | None, folder: Path | None, after_close: bool) -> int:
    """How far the chain has come: the furthest stage this iteration wrote or ran; with no open iteration, 0 after a
    closed one (the next starts from the top), else the furthest stage whose document exists."""
    doc = root / "documentation"
    if version:
        reached = [d.stage for d in docs if d.path.is_file() and d.meta.get("version") == version]
        if folder:
            reached += [n for name, n in (("docs-consistency.md", 10), ("plan.md", 11), ("progress.md", 12),
                                          ("test-run.md", 13), ("security-audit.md", 14)) if (folder / name).is_file()]
        return max(reached, default=0)
    if after_close:
        return 0
    reached = [d.stage for d in docs if d.path.is_file()]
    reached += [7] if any(frames_state(r)[0] for r in list(doc.glob("ui/frames-register.md"))
                          + list(doc.glob("ui/*/frames-register.md"))) else []
    reached += [n for n, globs in ((9, ("ui/test-cases/README.md", "ui/*/test-cases/README.md")),
                                   (6, ("project-map/project-map.md",)), (15, ("deploy/deploy.md",)),
                                   (16, ("operations/operations.md",))) if any(any(doc.glob(g)) for g in globs)]
    return max(reached, default=0)


def frames_state(reg: Path) -> tuple[int, int]:
    """(screen rows in a frames register, rows done — «готово к разработке» or dropped «снят в редизайне»). A register
    holding only the Figma link has no rows: the mockups are not drawn, the stage is not done. Counting the file
    alone dropped the mockups from the offer after the SRS (live run 2026-11-19)."""
    rows = done = 0
    for line in read(reg).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.lstrip().startswith("|") or not re.match(r"S-\d", cells[0]):
            continue
        rows += 1
        status = cells[-1].lower()
        done += status.startswith("готово") or "снят" in status
    return rows, done


def mockups_done(doc: Path) -> bool:
    regs = sorted(doc.glob("ui/frames-register.md")) + sorted(doc.glob("ui/*/frames-register.md"))
    states = [frames_state(r) for r in regs]
    return bool(states) and all(rows and rows == done for rows, done in states)


STAGE_NAMES = {1: ("бизнес-требования", "brainstorm"), 2: ("SRS", "srs-writer"), 3: ("схема БД", "db-schema-design"),
               4: ("API", "openapi-spec-generator"), 5: ("архитектура", "clean-architecture-design"),
               6: ("каркас", "repo-scaffold"), 7: ("макеты", "ui-design"), 8: ("ТЗ на экраны", "screen-spec"),
               9: ("тест-кейсы", "ui-test-cases write"), 10: ("сверка документов", "docs-consistency"),
               STANDS: ("стенды", "deploy-topology MODE stands"), CI: ("CI", "ci-pipeline")}
# what each stage needs on the branch before it starts (pipeline → references/team.md → What a stage needs)
NEEDS = {3: (2,), 4: (2, 3), 5: (2, 3, 4), 6: (5,), 7: (2,), 8: (7, 4), 9: (8,), 10: (6, 9)}
SESSION_STAGE = {"brd": 1, "srs": 2, "db": 3, "api": 4, "arch": 5, "scaffold": 6, "design": 7, "specs": 8, "cases": 9,
                 "check": 10, "stands": STANDS, "ci": CI}


def session_rows(folder: Path | None, states: tuple = ("идёт", "передан")) -> dict:
    """Stages a nested session holds now — rows «идёт» or «передан» of plans/<version>/sessions.md
    (pipeline → references/parent-session.md): {stage: (title, state)}."""
    out: dict = {}
    if not folder:
        return out
    for line in read(folder / "sessions.md").splitlines():
        m = re.match(r"^\|\s*\d+\s*\|(.*)\|(.*)\|(.*)\|(.*)\|(.*)\|(.*)\|\s*$", line)
        if not m:
            continue
        title, key, _, _, _, state = (c.strip() for c in m.groups())
        n = SESSION_STAGE.get(key.removesuffix("-fix"))
        if n and state in states:
            out[n] = (title, state)
    return out


# the SRS row every product gets since 1.2.289: an NFR row whose category names browsers, however it is worded — another
# fixed category («Производительность (браузер)») is not it, nor is an actor or a term «Браузер»
BROWSERS = re.compile(r"^\s*\|(?:[ \t*_`]*NFR-[^|\n]*\|(?![ \t*_]*(?:Производительност|Над[её]жност|Безопасност|Масштабируемост|Соответстви|Наблюдаемост))[^|\n]*браузер"
                      r"|(?:[^|\n]*\|)?[ \t*_]*Поддерживаемые браузеры)[^|\n]*\|.*", re.I | re.M)
NO_WEB = re.compile(r"Не применимо.*нет веб-интерфейса", re.I)
# What a product may do without: the key in "capabilities" of documentation/.dev-pipeline.json → the stages it leaves out, why
LACKS = {"storage": ((3,), "нет хранилища"), "http": ((4,), "нет HTTP"), "screens": ((7, 8, 9), "нет экранов")}


def browsers(doc: Path) -> tuple[bool | None, str]:
    """(whether the SRS names browsers, the file that does); None — it has no such row."""
    said = [(p, r) for p in sorted((doc / "requirements/srs").rglob("*.md")) for r in BROWSERS.findall(read(p))]
    named = next((p.relative_to(doc.parent).as_posix() for p, r in said if not NO_WEB.search(r)), "")
    return bool(named) if said else None, named


def drawn(doc: Path) -> str:
    """What shows that there are screens to look at: the test cases, else a frames register with screens in it. "" — neither; a
    register with nothing but the link to Figma is a plan to draw."""
    cases = sorted(doc.glob("ui/**/test-cases/*.md")) + sorted(doc.glob("ui/**/test-cases.md"))
    found = [p.parent if p.parent.name == "test-cases" else p for p in cases] + [
        p for p in sorted(doc.glob("ui/**/frames-register.md")) if frames_state(p)[0]]
    return found[0].relative_to(doc.parent).as_posix() if found else ""


def capabilities(root: Path) -> tuple[dict, list]:
    """({key of LACKS: true | false}, [what is wrong with the record]) — what the product has, as the session that closed the SRS
    wrote it down (references/next-stage.md → What the product does not have). A «false» against a document of its stage is out of
    date: it is named and not followed, or the stage would drop out in silence together with the document."""
    doc, data = root / "documentation", answers(root) or {}
    said, where = data.get("capabilities", {}), '"capabilities" в documentation/.dev-pipeline.json'
    if not isinstance(said, dict):
        said = {"": said}
    odd = [k for k, v in said.items() if k not in LACKS or not isinstance(v, bool)]
    out = {k: v for k, v in said.items() if k not in odd}
    wrong = [f"запись не прочитана: {where} — нужны ключи storage, http, screens и у каждого true или false"] if odd else []
    seen = {"storage": ["db/schema.*"], "http": ["api/openapi.*"], "screens": ["ui/**/screen-specs/S-*.md", "ui/**/frames-register.md"]}
    for key in [k for k, v in out.items() if v is False]:
        found = [p.relative_to(root).as_posix() for g in seen[key] for p in sorted(doc.glob(g))]
        if key == "screens":
            found = [x for x in (drawn(doc), *found, browsers(doc)[1]) if x]
        if found:
            del out[key]
            wrong.append(f"запись устарела: {where} говорит «{LACKS[key][1]}» (\"{key}\": false), а {found[0]} говорит обратное — уберите "
                         f"\"{key}\" из записи и закоммитьте, а если записано верно, приведите документы к ней; до этого этапы идут, как если бы записи не было")
    return out, wrong


def screens(doc: Path, have: set, asked: str, design: str, rows: dict) -> bool | None:
    """Whether the product has screens, from what the project already records: True — a trace of the design branch (a
    register, a spec, a case, a session, the answer about the order or the design) or browsers named in the SRS; False — the SRS's browsers row says
    «Не применимо — нет веб-интерфейса» (srs-writer → references/srs-template.md, §4); None — nothing says, the reader looks.
    The record of what the product has (capabilities) stands above the answers and the browsers row — a mobile application has
    screens and no browsers — and below the work itself."""
    if have & {7, 8, 9} or rows.keys() & {7, 8, 9} or any(doc.glob("ui/**/frames-register.md")):
        return True
    recorded = capabilities(doc.parent)[0].get("screens")
    if recorded is not None:
        return recorded
    return True if asked or design else browsers(doc)[0]


def product_screens(root: Path, folder: Path | None, version: str | None) -> bool | None:
    """screens() for a caller that has not read the documents: the stages after the code ask the same question."""
    doc, data = root / "documentation", answers(root) or {}
    have = {d.stage for d in registry(root) if d.path.is_file()} | ({9} if any(doc.glob("ui/**/test-cases/README.md")) else set())
    return screens(doc, have, order(doc, version), str(data.get("design", "")), session_rows(folder, ("ждёт", "идёт", "закрыт")))


def ci_files(root: Path) -> list:
    return sorted((root / ".github/workflows").glob("*.y*ml")) + [p for p in (root / ".gitlab-ci.yml", root / ".circleci/config.yml")
                                                                  if p.is_file()]


# what the workflow repeats besides its own files (ci-pipeline → Step 2, 3, 4), and the commands of package.json
CI_REPEATS = re.compile(r"\.github/workflows/[^/]+\.ya?ml|\.gitlab-ci\.yml|\.circleci/config\.yml|docker-compose\.test\.yml|(?:[^/]+/)?Makefile")
CHECKS = re.compile(r"\b(?:(?:es)?lint|ruff|mypy|typecheck|(?:py|vi)?tests?|jest|check)\b")


def ci_ready(root: Path, folder: Path | None) -> tuple[bool, str]:
    """(CI is done, what to say about it). Done: a committed workflow and a commit that closed the stage (`Stage-Closed: ci
    <version>`, any version). A project from before that line has only the workflow — then it has to run a check: a file that
    publishes a site was taken for CI. The stage stopped half way is not done. What changed since the closing commit in what the
    workflow repeats is only said: it asks for Step 8 again and opens nothing."""
    files = [p.relative_to(root).as_posix() for p in ci_files(root)]
    if not files:
        return False, ""
    if folder and any(name == "progress-ci.md" and left for name, *_, left in progress(folder)):
        return False, "не закончен: продолжить с первого незакрытого шага progress-ci.md"
    dirty = [f for f in files if git(root, "status", "--porcelain", "--untracked-files=all", "--", f)]
    clean = [f for f in files if f not in dirty]
    if not clean:
        return False, "не закончен: файл не закоммичен"
    closed = git(root, "log", "-n", "1", "--format=%H", "-E", "--grep=^Stage-Closed: ci( |$)")
    if not closed:
        return (True, "") if any(CHECKS.search(read(root / f)) for f in clean) else (False, "проверок кода в этих файлах нет")
    changed = [f for f in git(root, "diff", "--name-only", "--relative", closed).splitlines() if CI_REPEATS.fullmatch(f)]
    for p in [root / "package.json", *sorted(root.glob("*/package.json"))]:   # its version moves in every release, the commands do not
        name = p.relative_to(root).as_posix()
        if p.is_file() and commands(read(p)) != commands(git(root, "show", f"{closed}:./{name}")):
            changed.append(f"{name} (scripts)")
    return True, f"изменились {', '.join(changed)} — повторить пробный прогон (ci-pipeline, шаг 8)" if changed else ""


def commands(text: str) -> object:
    try:
        return json.loads(text or "{}").get("scripts")
    except (ValueError, AttributeError):
        return None


def no_services(refused: dict) -> bool:
    """The stands were refused because nothing needs them, not for want of time: CI then has checks to run and no stand to miss."""
    return bool(re.search(r"\bне нуж(?:ен|н)", refused.get(STANDS, ""), re.I))


def stands_ready(root: Path, folder: Path | None) -> bool:
    """The test stand and the skill that says how to run it are there, and no stage is still half way through them."""
    half = folder is not None and any(name == "progress-stands.md" and left for name, *_, left in progress(folder))
    return (root / "docker-compose.test.yml").is_file() and not half and any(
        p.is_file() for g in (".claude", "*/.claude") for p in root.glob(g + "/skills/verify/SKILL.md"))


def readiness(root: Path, docs: list, folder: Path | None, open_stages: dict, version: str | None = None) -> list:
    """The stages between the SRS and the plan by readiness — the input of pipeline → What to offer at a close: a stage is done when its document
    is on the branch and its stage is closed («этап не закрыт» is not done); it can start when every input it needs
    is done; it waits otherwise; a stage a nested session holds is named with that session, not offered. The chain's
    order between the branches is not assumed: after the API the architecture and the screen specs are both ready."""
    doc = root / "documentation"
    have = {d.stage for d in docs if d.path.is_file()}
    try:
        import json as _json
        design = str(_json.loads(read(doc / ".dev-pipeline.json") or "{}").get("design", ""))
    except ValueError:
        design = ""
    if mockups_done(doc) or design.lower().startswith("без макетов"):
        have.add(7)
    if (doc / "project-map/project-map.md").is_file():
        have.add(6)
    if any(doc.glob("ui/test-cases/README.md")) or any(doc.glob("ui/*/test-cases/README.md")):
        have.add(9)
    refused = declined(doc, version)
    if (folder and (folder / "docs-consistency.md").is_file()) or 10 in refused:
        have.add(10)
    # the stands and CI are built before the documents meet, so that the first unit of code already has both; an
    # iteration of the old order builds them after the audit and nothing here waits for them
    new = stands_first(root, version)
    chain = [n for n in NEW_ORDER if n in STAGE_NAMES and n > 2] if new else list(range(3, 11))
    needs = {**NEEDS, STANDS: (6,), CI: (STANDS,), 10: (6, STANDS, CI, 9)} if new else NEEDS
    if new:
        have |= ({STANDS} if stands_ready(root, folder) or STANDS in refused else set()) | (
            {CI} if ci_ready(root, folder)[0] or CI in refused or STANDS in refused and not no_services(refused) else set())
    done = {n for n in have if n not in open_stages}
    if 2 not in done:   # before the SRS everything waits for it
        return []
    late = 10 in done   # after the meeting point the chain is one, but the stands and CI may have been passed over
    if late:
        chain = [n for n in (STANDS, CI) if new and n not in done]
        if not chain:
            return []
        open_stages = {n: v for n, v in open_stages.items() if n in chain}
    busy = {n: v for n, v in session_rows(folder).items() if not late or n in chain}
    opened = session_rows(folder, ("ждёт",))   # opened ahead, waiting for the parent's «начинай»

    def name(m: int) -> str:
        word = STAGE_NAMES[m][0]
        if m in busy:
            return f"{word} (идёт в подсессии)"
        if m in open_stages:
            return f"{word} (написан, этап не закрыт)"
        return word

    # the order question's answer (references/branch-order.md): with «сначала экраны» the backend branch's stages wait
    # for the mockups and their check; the screen specs wait for that check whenever the order was asked at all
    asked = order(doc, version)
    shown = screens(doc, have, asked, design, {**busy, **opened})
    recorded = {n: LACKS[key][1] for key, has in capabilities(root)[0].items() if not has for n in LACKS[key][0]
                if key != "screens" or shown is False}   # not False: a session draws them already
    absent = {*recorded, *((7, 8, 9) if shown is False else ())}
    done |= absent
    if shown is False:
        asked = ""   # an order between the screens and the backend: nothing to hold back
    checked_ok = screens_check(root, folder)[2]
    hold = {n: [] for n in STAGE_NAMES}
    if asked.startswith("сначала экраны"):
        for n in (3, 4, 5):
            if 7 not in done:
                hold[n].append("макеты")
            elif not checked_ok:
                hold[n].append("сверка экранов со спецификацией")
    if asked and 7 in done and not checked_ok:
        hold[8].append("сверка экранов со спецификацией")

    look = {7: " — только если у системы есть экраны: это сказано в SRS, проверить там; экранов нет — этапа нет, не предлагать его, "
               "и развилки с этапами дизайна тогда нет", 8: " — только если есть экраны", 9: " — только если есть экраны"
            } if shown is None else {}
    can, wait = [], []
    for n in chain:
        if n in done or n in busy or n in open_stages:
            continue
        word, skill = STAGE_NAMES[n]
        missing = [m for m in needs[n] if m not in done]
        if missing or hold[n]:
            wait.append(f"{word} ({skill}) — нет: " + ", ".join(
                [name(m) + (" (если есть экраны)" if n == 10 and m in look else "") for m in missing] + hold[n]) + look.get(n, ""))
        else:
            can.append(f"{word} ({skill}) — входы на ветке: " + ", ".join(
                STAGE_NAMES[m][0] for m in needs[n] if m not in refused and not (m == CI and STANDS in refused)
                and m not in absent)
                       + (f"; подсессия «{opened[n][0]}» уже открыта, ждёт «начинай»" if n in opened else "") + look.get(n, ""))
    lines = ["Пропущено раньше: не собрано и отказа нет — предложить до следующего этапа:" if late else
             "Готовность этапов (сделан = документ на ветке и этап закрыт; этап, которого у продукта нет — без "
             "хранилища, без HTTP, без экранов, — пропускается и записывается один раз: pipeline → references/next-stage.md):"]
    lines += [f"  можно начать сейчас: {c}" for c in can] or ["  можно начать сейчас: ничего"]
    lines += [f"  ждёт входов: {w}" for w in wait]
    if recorded and not late:
        words = {why: ", ".join(STAGE_NAMES[n][0] for n in recorded if recorded[n] == why) for why in recorded.values()}
        lines.append("  нет у продукта, не предлагать: " + "; ".join(f"{names} — {why}" for why, names in words.items()) +
                     " (\"capabilities\" в documentation/.dev-pipeline.json; эта версия SRS это добавляет — убрать запись тем же коммитом)")
    if shown is False and 7 not in recorded and not late:
        lines.append("  нет у продукта, не предлагать: макеты, ТЗ на экраны, тест-кейсы — в SRS «Поддерживаемые браузеры: не применимо, нет "
                     "веб-интерфейса» (этапы есть, если есть другие экраны, например мобильное приложение, или эта версия SRS "
                     "добавляет экран — тогда исправить строку о браузерах)")
    if new and STANDS in refused and CI not in refused and not no_services(refused) and not ci_ready(root, folder)[0]:
        lines.append("  CI не предлагать: он повторяет тестовый стенд, а от стендов отказались — в итог идёт та же причина")
    lines += [f"  идёт в подсессии: {STAGE_NAMES[n][0]} — «{t}» ({st})" for n, (t, st) in sorted(busy.items())]
    lines += [f"  не закрыт здесь: {STAGE_NAMES[n][0]} — дописать и закрыть этап" for n in sorted(open_stages)
              if n in STAGE_NAMES and n not in busy]
    return lines


def question_opens(opens: list, rows: list, pos: int, open_stages: dict, new: bool) -> None:
    """One open point per addressee stage still ahead (or open now), right before that stage's own point — so the
    answer names the stage's questions with the stage; blocks before every staged point."""
    by: dict = {}
    for r in rows:
        if r.stage is not None and (r.stage == 0 or r.stage > pos or r.stage in open_stages):
            by.setdefault((r.stage, r.addressee), []).append(r)
    for (stage, name), rs in sorted(by.items()):
        point = (f"вопросы «Блокирует старт»: {len(rs)} — ответить до следующего этапа" if stage == 0
                 else f"вопросы для этапа «{name}»: {len(rs)} — решить на нём")
        marks = [open_stage(o, new) for o in opens]
        at = next((i for i, s in enumerate(marks) if s == stage and stage), None)
        if at is None:
            at = next((i for i, s in enumerate(marks) if s is not None and s > stage), len(opens))
        opens.insert(at, point)


def starts_over(root: Path, folder: Path, name: str) -> bool:
    """A report of one of the two checks that was stopped for good: it is not finished, it starts anew."""
    import after_work   # it reads this file: imported here, not at the top
    key = next((k for k, c in after_work.CHECKS.items() if c[0] == name), None)
    return bool(key) and after_work.applies(root, folder, folder.name) and after_work.report(folder, key)[0] == "остановлена"


def main() -> None:
    given = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    top = git(given, "rev-parse", "--show-toplevel")
    # a system in a subfolder of a bigger repository keeps its own documentation/ (doc-versioning → monorepo)
    root = given if (given / "documentation").is_dir() or not top else Path(top)
    doc = root / "documentation"
    plans = doc / "plans"
    print(f"Проект: {root}")
    branch = git(root, "symbolic-ref", "-q", "--short", "HEAD") or "(не git или detached HEAD)"
    dirty = git(root, "status", "--porcelain", "--", ".")
    print(f"Ветка: {branch} · незакоммичено: {len(dirty.splitlines()) if dirty else 'ничего'}")
    opens: list = []

    open_, closed = iterations(plans)
    for late in untagged(root):
        print(f"!! {late}")
        opens.append(late)
    by_branch = [] if open_ else branch_iterations(root, branch, closed)
    if open_:
        print(f"Итерации: открыта {', '.join(open_)}" + (f"; закрыты {', '.join(closed)}" if closed else ""))
        if len(open_) > 1:
            print(f"!! Открыто итераций: {len(open_)} ({', '.join(open_)}). Спросите пользователя, какую продолжаем, "
                  "прежде чем что-то штамповать или коммитить (одним вопросом).")
    elif by_branch:
        for v, ref in by_branch:
            print(f"Итерация {v} открыта по ветке {ref}: папки documentation/plans/{v}/ здесь нет (клон на другой ветке "
                  "или работа другого человека)")
        if len(by_branch) > 1:
            print(f"!! Открытых веток итераций: {len(by_branch)}. Спросите пользователя, какую продолжаем (одним "
                  "вопросом).")
        v = by_branch[0][0]
        print(f"  войти: python3 \"{HERE / 'open_iteration.py'}\" {v} — переключит на ветку и создаст папку; номер "
              "версии не спрашивать")
        print("  сверка документов, план, разработка, приёмка и аудит по файлам здесь не видны: их отчёты придут с веткой (plans/ в git с 1.2.260; у более ранних — на машине, где шли)")
        opens.append(f"войти в итерацию {v} (ветка {by_branch[0][1]}): open_iteration.py {v}")
    elif closed:
        print(f"Итерации: открытых нет; закрыты {', '.join(closed)} — следующая откроется первым этапом "
              "(open_iteration.py)")
    else:
        tags = sorted((t for t in git(root, "tag", "--list", "v*").split() if VERSION_RX.fullmatch(t[1:])),
                      key=lambda t: vkey(t[1:]))
        since = f"{tags[-1]}..HEAD" if tags else "HEAD"
        units = plan_units(root, since)
        print("Итерации: documentation/plans/ нет (клон на main, проект до первой итерации или файлы итерации не отправлены)")
        print(f"  теги: {', '.join(tags) if tags else 'нет'} · задач с Plan-Unit после "
              f"{tags[-1] if tags else 'начала'}: {len(set(units))}" + (f" ({', '.join(sorted(set(units))[:8])}"
                                                                         f"{' …' if len(set(units)) > 8 else ''})" if units else ""))
    cur = open_[-1] if open_ else None
    here = branch.removeprefix("iteration/")   # of two open ones, the branch's own — unless it is the rest of a rename
    if here in open_ and here != cur and not renamed(root, here, cur):
        cur = here
    it_version = cur or (by_branch[0][0] if by_branch else None)
    if not it_version:
        print("  открытой итерации нет: каким путём пойдёт просьба — hotfix, малая итерация, приращение, полный путь — "
              "решает таблица pipeline → references/entry.md")
    waiting, taken, odd = memory.after_release(root, it_version)
    if waiting or taken:   # kept outside the version folders: nothing else tells the next version about it
        print(f"Найдено после выпуска ({memory.AFTER}): ждёт {len(waiting)}"
              + (f" — {memory.named(waiting)}" if waiting else "") + (f" · взято в {it_version}: {len(taken)}" if it_version else ""))
        if waiting and not it_version:
            opens.append(f"после выпуска найдено: {len(waiting)} — с этого списка начинается следующая версия "
                         "(pipeline → references/project-memory.md)")
    if odd:
        print(f"!! {memory.unread(odd)}")
    folder = plans / cur if cur else None
    new = stands_first(root, it_version)
    stray = stray_chain(root, it_version)
    if stray:
        print(f"!! {stray}")
        opens.append(stray)
    lacks, wrong = capabilities(root)
    for line in wrong:
        print(f"!! {line}")
        opens.append(line)
    at = lambda stage: place(stage, new)

    for note in ("resume.md", "resume-audit.md") if folder else ():   # the audit runs beside the acceptance: a note each
        if not (folder / note).is_file():
            continue
        import after_work   # it reads this file: imported here, not at the top
        if note in after_work.dead_notes(root, folder):
            continue   # its check starts over: the line about the two checks says to delete it
        text = read(folder / note)
        upd, seen, newer = re.search(r"Обновлено:[\s*]*([^·\n]+)", text), last_trace(root, folder, note), behind(root, text)
        ago = "" if not seen else f"{seen[0]:.0f} мин" if seen[0] < 120 else f"{seen[0] / 60:.0f} ч" if seen[0] < 2880 else f"{seen[0] / 1440:.0f} дн."
        busy = seen and seen[0] < 30
        print(f"Прерванный прогон: documentation/plans/{cur}/{note}" + (f" (обновлено {upd.group(1).strip()})" if upd else "")
              + (f" · последняя запись {ago} назад ({seen[1]})" if seen else "")
              + " — прочитать первым и сверить с git (pipeline → references/pause-and-resume.md)")
        if busy:
            print("  !! возможно, ещё идёт в другом окне: пока не ясно, закрыта ли та сессия, ничего не запускать и не коммитить "
                  "(там же → Picking up)")
        if newer:
            print(f"  !! записка старше коммита {newer}: сверить с кодом — часть записанного могла быть уже сделана")
        opens.append("прерванный прогон — " + ("возможно, ещё идёт в другом окне: сначала узнать, закрыта ли та сессия, потом " if busy else "")
                     + f"продолжить по documentation/plans/{cur}/{note}")

    if folder:
        rows = progress(folder)
        if rows:
            print("Файлы прогресса:")
        for name, stage, state, tail, verdict, unfinished in rows:
            print(f"  {name} ({stage}): {state}" + (f" · {tail}" if tail else "") + (f" · Verdict: {verdict}" if verdict else ""))
            if unfinished and not starts_over(root, folder, name):   # the line about the two checks says what to do with it
                opens.append(f"{stage} не закончен ({name}: {tail})")

    docs = registry(root)
    by_path = {d.rel: d for d in docs}
    open_stages: dict = {}
    print("Документы:")
    for d in docs:
        if not d.path.is_file():
            if d.stage <= 5 and "scenarios" not in d.rel:
                why = next((why for key, (stages, why) in LACKS.items() if d.stage in stages and lacks.get(key) is False), "")
                print(f"  {at(d.stage)}. {d.label}: нет" + (f" — у продукта {why}" if why else ""))
            continue
        meta, bits = d.meta, []
        if meta.get("version"):
            bits.append(meta["version"])
        if d.gate == "grill":
            g, u = meta.get("grilled"), meta.get("updated")
            said = re.search(r"^docs: бизнес-требования · допрос:\s*(.+)$",
                             git(root, "log", "--format=%s", "-n", "3000"), re.M)
            if not g and said and not said.group(1).strip().startswith("не запускался"):
                bits.append(f"допрос: {said.group(1).strip()}")      # the commit says it: «пропущен»
            elif not g:
                bits.append("допрос: не запускался")
                opens.append("допрос бизнес-требований (grill-me) не запускался")
            elif u and u > g:
                bits.append(f"допрос {g}, документ изменён {u} — допрос не по текущему тексту")
                opens.append("бизнес-требования изменены после допроса")
            else:
                bits.append(f"допрос {g}")
        elif d.gate == "srs":
            st = srs_gates(root)
            if st is None:
                bits.append("штампа нет (ворота не записаны)")
                opens.append("SRS без штампа: допрос и ревью не записаны — спросить о допросе")
            else:
                subj, grill, review, after, dirty_srs = st
                bits.append(f"допрос: {grill} · ревью: {review}")
                if after or dirty_srs:
                    bits.append("после штампа: " + ", ".join(x for x in (f"коммитов {after}" if after else "",
                                                                          "есть незакоммиченное" if dirty_srs else "") if x))
                for gate, val in (("допрос SRS", grill), ("ревью SRS", review)):
                    if val.startswith("не запускался") or val == "в штампе не названо":
                        opens.append(f"{gate}: {val}")
        elif d.gate == "review":
            said = gate_state(close_commit(root, d)[1], "review")
            if meta.get("reviewed"):
                bits.append(f"ревью: {meta['reviewed']}")
            elif said:
                bits.append(f"ревью: {said}")                         # the stage's close commit says it
                if said.startswith("не запускался"):
                    opens.append(f"ревью «{d.label}»: не запускался")
            else:
                bits.append("ревью: нет отметки (пропущено или не запускалось)")
        draft = d.gate == "review" and unstamped(root, d, it_version)
        for p in pins(d, by_path):
            bits.append(p)
            if p.startswith("устарел") and not draft:  # a draft of this iteration gets its pins with the stamp
                opens.append(f"устарел документ «{d.label}» — этап {at(d.stage)} обновляет его по журналу источника")
        if draft:
            bits.append(f"написан в итерации {it_version}, этап не закрыт (нет коммита закрытия этапа)")
            open_stages.setdefault(d.stage, []).append(d.label)
        print(f"  {at(d.stage)}. {d.label}: " + " · ".join(bits))
    for stage, labels in open_stages.items():
        opens.append(f"этап {at(stage)} не закрыт: {', '.join(labels[:4])}{' …' if len(labels) > 4 else ''} — написаны и "
                     "закоммичены, проверка и закрытие этапа не сделаны")
    ui = sorted(doc.glob("ui/frames-register.md")) + sorted(doc.glob("ui/*/frames-register.md"))
    specs = sorted(doc.glob("ui/screen-specs/S-*.md")) + sorted(doc.glob("ui/*/screen-specs/S-*.md"))
    if specs and not ui:   # screens described, no mockups: decided («без макетов»), or never asked
        try:
            import json as _json
            design = str(_json.loads(read(doc / ".dev-pipeline.json") or "{}").get("design", ""))
        except ValueError:
            design = ""
        if design.lower().startswith("без макетов"):
            print(f"  {at(7)}. макеты: нет — по решению «{design}»")
        else:
            print(f"  {at(7)}. макеты: нет — ТЗ на экраны ({len(specs)}) написаны без макетов, решения работать без них нет")
            opens.append("макеты: у продукта есть экраны, а макетов нет и нет решения работать без них — до плана "
                         "спросить, кто рисует макеты (pipeline → references/design-owner.md; D — без макетов)")
    for reg in ui:
        owner = re.search(r"Дизайн ведёт:?\**:?\s*([^\n|]+)", read(reg))
        rows, done = frames_state(reg)
        drawn = (f"экранов {rows}, готово к разработке {done}" if rows
                 else "экранов нет — макеты не нарисованы")
        print(f"  {at(7)}. макеты: {reg.relative_to(root)} · {drawn}"
              + (f" · дизайн ведёт: {owner.group(1).strip(' *`')}" if owner else ""))
    tc = sorted(doc.glob("ui/test-cases/README.md")) + sorted(doc.glob("ui/*/test-cases/README.md"))
    for t in tc:
        print(f"  {at(9)}. тест-кейсы: {t.parent.relative_to(root)}")
    extra = [("6. каркас — карта проекта", doc / "project-map/project-map.md"),
             (f"{at(KIT)}. развёртывание", doc / "deploy/deploy.md"), (f"{at(16)}. эксплуатация", doc / "operations/operations.md")]
    for label, p in extra:
        if p.is_file():
            print(f"  {label}: {p.relative_to(root)}")
    if new and (root / "docker-compose.test.yml").is_file():
        print(f"  {at(STANDS)}. стенды: docker-compose.test.yml" + ("" if stands_ready(root, folder) else
              " · не закончены: нет скилла verify или этап остановлен на полпути"))
    ci = ci_files(root)
    if ci:
        said = ci_ready(root, folder)[1]
        print(f"  {at(CI)}. CI: {', '.join(c.name for c in ci)}" + (f" · {said}" if said else ""))

    if folder:
        print(f"Итерация {cur}:")
        early_line, early_issue, early_ok = screens_check(root, folder)
        asked = order(doc, it_version)
        if early_line:
            print(f"  {at(7)}. {early_line}")
            if early_issue:
                opens.append(early_issue)
        elif asked and mockups_done(doc) and not (folder / "docs-consistency.md").is_file():
            print(f"  {at(7)}. сверка экранов со спецификацией: не запускалась")
            opens.append("макеты готовы, а экраны не сверены со спецификацией — посмотреть макеты и сверить "
                         "(ui-design → references/after-frames.md)")
        if asked:
            print(f"  порядок после SRS: {asked}")
        line, issue = consistency(root, folder)
        print(f"  {at(10)}. {line}")
        if issue and (folder / "docs-consistency.md").is_file():
            opens.append(issue)
        lines, plan_opens = plan_state(folder)
        for l in lines:
            print(f"  {at(11)}. {l}")
        opens += plan_opens
        base = "main" if git(root, "rev-parse", "-q", "--verify", "main") else "master"
        units = plan_units(root, f"{base}..HEAD")
        if units:
            print(f"  {at(12)}. задач с Plan-Unit на ветке: {len(set(units))}")
        # no plan, but the summary's row or a chat-change commit of this version: a small iteration (pipeline →
        # SKILL.md → A small iteration) goes to its close — else «else stage 10» sent it back to the plan
        if not (folder / "plan.md").is_file() and (re.search(r"^\| Малая итерация \|", read(folder / "summary.md"), re.M)
                                                   or any(u.startswith(f"{cur}/chat-") for u in units)):
            print(f"  {at(12)}. малая итерация — плана нет, одна правка из чата")
            opens.append("малая итерация: план не нужен — дальше закрытие (pipeline → End of the pipeline), "
                         "в итоге строка «Малая итерация»")
        import after_work   # it reads this file: imported here, not at the top
        together = after_work.applies(root, folder, cur)
        for name, label, n in (("test-run.md", "проверка приложения", 13), ("security-audit.md", "аудит безопасности", 14)):
            v = re.search(r"^Verdict:\s*(\S+)", read(folder / name), re.M)
            if v:
                print(f"  {at(n)}. {label}: {v.group(1)}")
                if v.group(1) in ("DEFECTS", "FIX") and not together:
                    opens.append(f"{label}: {v.group(1)} — план исправлений (plan, MODE fix)")
        if together:
            said, points = after_work.state(root, folder, cur, product_screens(root, folder, cur))
            for line in said:
                print(f"  {at(13)}–{at(14)}. {line}")
            opens += points
        for line in refusal_lines(doc, it_version):
            print(f"  {line}")

    try:
        rows = oq.collect(root) if oq is not None else []
    except Exception:  # a broken question file must not break the answer
        rows = []
    if rows:   # each question stays in its document's file; the addressee stage reads them here and with --for
        print("Открытые вопросы по адресатам:")
        for line in oq.pending(rows):
            print(f"  {line}")
        after_close = bool(closed or git(root, "tag", "--list", "v*"))
        question_opens(opens, rows, position(root, docs, it_version, folder, after_close), open_stages, new)

    # the list of nested sessions stays on the machine that opened them (pipeline → references/parent-session.md)
    if folder and folder.is_dir() and not (folder / "sessions.md").is_file():
        print("Подсессии: списка здесь нет — их не открывали или открывали на другом компьютере, в git его нет; закрытые "
              "этапы видны выше по документам; родительская сессия "
              "составит его сама (subsessions.py … plan <оставшиеся>; правка закрытого этапа — add <этап>)")
    if it_version:
        print(transitions_line(doc, it_version))
        for line in readiness(root, docs, folder, open_stages, it_version):
            print(line)

    blank = not it_version and not closed and not any(d.path.is_file() for d in docs) and not git(root, "tag", "--list", "v*")
    print("Открытые пункты (по порядку):" if opens else "Открытых пунктов нет: ни документов, ни версий — новый продукт "
          "или код без документов (pipeline → references/entry.md → An empty project)." if blank else "Открытых пунктов по файлам нет — следующий этап по готовности "
          "(блок выше) и таблице pipeline." if it_version else
          "Открытых пунктов по файлам нет — спросить, что делаем дальше (pipeline → references/entry.md).")
    for o in dict.fromkeys(opens):
        print(f"  - {o}")


if __name__ == "__main__":
    main()
