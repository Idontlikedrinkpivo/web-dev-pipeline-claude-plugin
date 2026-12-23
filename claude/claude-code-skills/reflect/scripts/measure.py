#!/usr/bin/env python3
"""What a project's pipeline runs cost, and who spent it — from Claude Code's own session logs, for `reflect`.

usage:
  measure.py <project-dir> [--since YYYY-MM-DD[THH:MM]] [--also <old-project-dir> ...] [--alone]
             [--progress <plans/<version>/progress.md> ...] [--units <git range>]
             [--json <out.json>] [--input <fixture>@<commit>]
  measure.py <project-dir> --price <version> [--since …] [--also …] [--alone]

--price prints one finished row «Цена» for the version's summary table and nothing else: the chats with calls, the
rounds of fixes after the checks (the «Исправления по …» lines in §1 of the version's plan), the dollars at list price,
the period and what the figure leaves out; when it cannot be counted, the same row says why. The period starts at
--since, else where `sessions.py` says the version was opened.

--json also writes the run's figures (total, by group, the session's spend and peak, executors over 250k, unit
acceptance) for compare.py, which compares several runs of two variants (reflect/references/comparing.md), and what
compare.py checks before it does: whether the journals were read whole, the input the run was given (--input) and the
token weights of the units.

--alone reads only the sessions of the folder itself and its subfolders, not of the repository's other working trees:
for one run of a comparison. An iteration's cost keeps them, so it is off by default.

Under «Окно» (the first and the last call found) the line «Прочитано: <since> — <now> UTC · журналы …» says which
period was read and whether all of it: a journal that does not open and a line that does not parse are counted, and the
spend shown is then no less than that. The line a running session is still writing is not such a line.

--progress (one per iteration whose progress file is still there) and --units (the iterations' git range, e.g.
v2.1.2..HEAD) add «Принятие задач»: how many plan units passed their review the first time, how many went back,
and what one accepted unit cost — executors and code review together, divided by the units accepted. From the
progress file's «Статус» and «Ревью» columns, found by the table's header. In the review cell the words come first,
the code in brackets after them («принято с первого ревью (COMMIT)», «исправлено после ревью (FIX_THEN_COMMIT: …)»):
redone is `RETURN_…`, `×2` and more, «круг…» and «раунд…» but the first one, «возвращ…», «эскалац…», «переделан…»; fixed is
`FIX_THEN_COMMIT`, «исправлено после…», «исправлено в F…»; the first time takes a proof — `COMMIT` or «с первого
ревью»; anything else («—», an empty cell) is an unknown outcome, counted apart and left out of the share. An arrow
alone is no round. Each progress file read is also saved outside the project —
~/.claude (or $CLAUDE_CONFIG_DIR)/dev-pipeline-feedback/.acceptance/<project>-<number>/<version>.txt
(project_memory.kept) — because reflect runs at the iteration's close before the cleanup removes the file; a later run
reads the saved numbers for a version whose file is gone. Without either, from git — a unit with more than one commit carrying its Plan-Unit line was fixed after its
commit; git does not see the returns before the commit, so there is no first-review share then.
From the progress files it also splits the units by grade — the executor cell names it (mechanical-worker 0,
impl-lite Low, impl-medium Mid, impl-hard High, impl-ui UI) — and by those outcomes, so the table shows which grade
loses the most.

Reads the project's main sessions (found as `sessions.py list` finds them) and every subagent transcript beside
them (<session>/subagents/agent-*.jsonl with its .meta.json, which names the agent: `dev-pipeline:impl-medium`).
Prints, in Russian Markdown: the total; the spend by group (the session itself, executors, code review, document
writers, document and plan review, Figma, UI runs, audit, other) and by agent; the models; the context the agents
reached; the flags worth a look. Read-only.

A call is one model request — a unique message id, counted once even when a resumed session repeats it or the log
writes it as several lines. Spend is in normalized units, relative to one input token, so runs and roles compare:
output ×5, cache write ×1.25 (×2 for the one-hour cache), cache read ×0.05 on Opus and Sonnet 5.5 and 5.6, ×0.025 on
Fable 5.1 and 5.2, ×0.1 on the rest. A unit is the model's own input-token price, so the models table gives each
model's dollars at list price (PRICES below); a Haiku 5.5 call with a prompt over 100,000 tokens costs five times the
dollars, its units unchanged. A model with no row there gets no dollars, and the report says so at the top.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline" / "scripts"))
import project_memory  # noqa: E402 — the one place that knows where the feedback folder is and how its files are named

W_IN, W_WRITE, W_WRITE_1H, W_READ, W_OUT = 1.0, 1.25, 2.0, 0.1, 5.0
# a unit is one uncached input token's price, so writes and output weigh the same at every model; the input price and
# the cache read differ: (dollars per million input tokens, cache read as a share of that price). A model with no row
# reads the cache at W_READ and gets no dollars. List prices, checked 2026-12-23:
# https://platform.claude.com/docs/en/about-claude/pricing
PRICES = {
    "claude-fable-5-2": (8.0, 0.025), "claude-fable-5-1": (10.0, 0.025),
    "claude-opus-5-6": (4.0, 0.05), "claude-opus-5-5": (4.0, 0.05), "claude-opus-5": (5.0, 0.1),
    "claude-opus-4-8": (5.0, 0.1), "claude-opus-4-7": (5.0, 0.1), "claude-opus-4-6": (5.0, 0.1),
    "claude-opus-4-5": (5.0, 0.1),
    "claude-sonnet-5-6": (2.0, 0.05), "claude-sonnet-5-5": (2.0, 0.05), "claude-sonnet-5": (2.0, 0.1),
    "claude-sonnet-4-6": (3.0, 0.1),
    "claude-haiku-5-5": (0.10, 0.1), "claude-haiku-4-5": (1.0, 0.1),
}
# a call whose whole prompt (input, cache writes, cache reads) is over the size costs this many times the dollars, for
# every token kind; its units stay relative to the model's own base input token
LONG_PROMPT = {"claude-haiku-5-5": (100_000, 5.0)}


def model_id(model: str) -> str:
    """The table's name for a logged id, which may carry `[1m]` or a date (`claude-haiku-4-5-20251001`)."""
    return re.sub(r"(\[[^\]]*\]|-\d{8})+$", "", model or "")


def w_read(model: str) -> float:
    return PRICES.get(model_id(model), (0.0, W_READ))[1]
IDLE = 300            # a gap longer than this between two calls of the session is a pause, not work
SMALL, BIG = 100_000, 250_000   # an executor that peaked below SMALL paid its cold start for little work; above BIG,
#                                 every call re-reads a context that big (cache reads grow with the square of the work)

GROUPS = [  # (group, agent names without the plugin prefix)
    ("Исполнители", {"impl-lite", "impl-medium", "impl-hard", "impl-critical", "impl-ui", "mechanical-worker"}),
    ("Ревью кода", {"review-medium", "review-hard", "review-full-plan"}),
    ("Писатели документов", {"srs-author", "design-lite", "design-medium", "design-hard", "plan-lite",
                             "plan-medium", "plan-hard", "doc-typist", "screen-writer", "ui-test-writer",
                             "diagram-artist"}),
    ("Ревью документов и плана", {"doc-review-low", "doc-review-medium", "doc-review-hard", "plan-review-medium",
                                  "plan-review-hard", "docs-consistency-checker"}),
    ("Макеты в Figma", {"figma-opus", "figma-sonnet"}),
    ("Прогон UI-тестов", {"ui-test-runner"}),
    ("Аудит безопасности", {"security-auditor"}),
    ("Аудит кода", {"code-auditor"}),
    ("Поиск по коду и разбор сессий", {"code-explorer", "session-reviewer"}),
]
SESSION = "Сессия (оркестратор)"


def group_of(agent: str) -> str:
    if agent == SESSION:
        return SESSION
    name = agent.split(":", 1)[-1]
    return next((g for g, names in GROUPS if name in names), "Прочие агенты")


class Agent:
    def __init__(self, kind: str, label: str):
        self.kind, self.label = kind, label
        self.calls = 0
        self.tokens = defaultdict(int)          # in, write, write1h, read, out
        self.read_units = 0.0                   # cache reads at each model's weight
        self.units = 0.0
        self.peak = 0
        self.first_ctx = 0
        self.t0 = self.t1 = ""
        self.models: dict = defaultdict(float)
        self.usd: dict = defaultdict(float)     # list-price dollars by model, priced call by call


def add_call(a: Agent, usage: dict, model: str, ts: str) -> float:
    cc = usage.get("cache_creation") or {}
    w1h = int(cc.get("ephemeral_1h_input_tokens") or 0)
    write = int(usage.get("cache_creation_input_tokens") or 0)
    tin, read, out = (int(usage.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "output_tokens"))
    return add_counts(a, tin, max(write - w1h, 0), w1h, read, out, model, ts)


def add_counts(a: Agent, tin: int, w5: int, w1h: int, read: int, out: int, model: str, ts: str) -> float:
    """One model call: uncached input, cache writes (5-minute, one-hour), cache reads, output."""
    units = W_IN * tin + W_WRITE * w5 + W_WRITE_1H * w1h + w_read(model) * read + W_OUT * out
    ctx = tin + w5 + w1h + read
    a.calls += 1
    for k, v in (("in", tin), ("write", w5), ("write1h", w1h), ("read", read), ("out", out)):
        a.tokens[k] += v
    a.units += units
    a.read_units += w_read(model) * read
    a.peak = max(a.peak, ctx)
    a.first_ctx = a.first_ctx or ctx
    a.models[model or "?"] += units
    if model_id(model) in PRICES:
        size, times = LONG_PROMPT.get(model_id(model), (0, 1.0))
        a.usd[model] += units * PRICES[model_id(model)][0] / 1e6 * (times if ctx > size else 1.0)
    if ts:
        a.t0 = min(a.t0, ts) if a.t0 else ts
        a.t1 = max(a.t1, ts)
    return units


def utc(seconds: float, shape: str) -> str:
    return datetime.fromtimestamp(seconds, timezone.utc).strftime(shape)


def mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


class Lost:
    """What the journals held and this run could not read: it is in none of the sums."""
    def __init__(self):
        self.files: set = set()
        self.lines = 0

    def whole(self) -> bool:
        return not (self.files or self.lines)


def read_log(path: Path, a: Agent, seen: set, since: str | None, beats: list | None = None,
             lost: Lost | None = None) -> None:
    lost = lost or Lost()
    written = mtime(path)
    # a file last written before the window holds nothing of it: what is broken there does not make the window short
    outside = bool(since and written) and utc(written, "%Y-%m-%dT%H:%M")[:len(since)] < since
    # a session still running is in the middle of its last line
    session = path.parent.parent.name if path.parent.name == "subagents" else path.stem
    live = session == os.environ.get("CLAUDE_CODE_SESSION_ID") or time.time() - written < IDLE
    try:
        with open(path, errors="ignore") as fh:
            for line in fh:
                e = None
                if '"usage"' in line:
                    try:
                        e = json.loads(line)
                        broken = False
                    except json.JSONDecodeError:
                        broken = True
                else:   # a line cut before the word «usage» still shows it: a whole one ends with «}»
                    broken = bool(line.strip()) and not line.rstrip().endswith("}")
                if broken:
                    stamp = re.search(r'"timestamp":"([0-9T:.\-]{19})', line)
                    early = bool(since and stamp) and stamp.group(1)[:len(since)] < since
                    if not (outside or early or (live and not line.endswith("\n"))):
                        lost.lines += 1
                if e is None:
                    continue
                m = e.get("message") or {}
                usage, mid = m.get("usage"), m.get("id")
                if e.get("type") != "assistant" or not usage or not mid or mid in seen:
                    continue
                ts = (e.get("timestamp") or "")[:19]
                if since and ts and ts[:len(since)] < since:
                    continue
                seen.add(mid)
                add_call(a, usage, m.get("model", ""), ts)
                if beats is not None and ts:
                    beats.append(ts)
    except OSError:
        if not outside:
            lost.files.add(str(path))


def active_minutes(beats: list) -> int:
    from datetime import datetime
    ts = sorted(datetime.fromisoformat(b) for b in beats)
    return int(sum(min((b - a).total_seconds(), IDLE) for a, b in zip(ts, ts[1:])) // 60)


def fmt(n: float) -> str:
    return f"{n / 1e6:.1f} млн" if n >= 1e6 else f"{n / 1e3:.0f} тыс."


STORE = project_memory.reports() / ".acceptance"   # outside every project


GRADES = (("mechanical-worker", "0"), ("impl-lite", "Low"), ("impl-medium", "Mid"), ("impl-hard", "High"),
          ("impl-ui", "UI"))
GRADE_NAMES = {"0": "0 — механическая", "Low": "Low — простая", "Mid": "Mid — средняя", "High": "High — сложная",
               "UI": "UI — экран", "?": "не указана"}
OUTCOMES = ("accepted", "first", "fixed", "redone", "unknown")
BY_GRADE: dict = {}   # grade -> the counts in OUTCOMES' order, filled by acceptance()
# the review cell by its codes and words; an arrow alone also stands in an explanation («гонка удаления → NotFound»)
# and in «RETURN_TO_EXECUTOR → COMMIT», which RETURN already names. «1280×800» is a size, «с первого круга» no round
REDONE = (r"RETURN|(?<!\d)(?<!\d )×\s*(?:[2-9]|\d{2,})|(?<!\w)[xх]\s?(?:[2-9]|\d{2,})\b|возвращ|эскалац|переделан|раунд|круг"
          r"|(?:втор|трет|четв[её]рт)\w+ (?:раз|ревью)|\bне принят")
FIXED = r"FIX_THEN|исправлено после|исправлено в F\d"
FIRST = r"\bCOMMIT\b|с первого ревью"
# said about the first time, though in the words of a repeat: taken out before the repeats are looked for
ONCE = r"(?<!не )(?:перв\w+|одн\w+|(?<!\d)1) (?:раунд|круг)\w*|(?:раунд|круг)\w*:? 1\b|(?:без|нет) (?:возвращ|эскалац)\w*"


def outcome(review: str) -> int:
    """The place in OUTCOMES of what the review cell says; without proof of the first time — unknown."""
    for place, words in ((3, REDONE), (2, FIXED), (1, FIRST)):
        if re.search(words, re.sub(ONCE, " ", review, flags=re.I) if place == 3 else review, re.I):
            return place
    return 4


def table_rows(text: str) -> list:
    """(status, review, executor) of every plan unit's row, the columns taken by the header of its table."""
    columns = [3, 4, 2]   # the shape of work → references/progress-file.md, for a table without a header
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", re.sub(r"^\||(?<!\\)\|$", "", line))]
        if cells[0] == "U" and {"Статус", "Ревью"} <= set(cells):
            columns = [cells.index(name) if name in cells else len(cells) for name in ("Статус", "Ревью", "Исполнитель")]
        elif re.fullmatch(r"U\d+", cells[0]):
            rows.append(tuple(cells[i] if i < len(cells) else "" for i in columns))
    return rows


def add_to(total: dict, grade: str, numbers: list) -> None:
    total[grade] = [x + y for x, y in zip(total.get(grade, [0] * len(OUTCOMES)), numbers)]


def acceptance(progress: list, rng: str, cwd: str) -> tuple:
    """(accepted, first time, sent back, unknown, kind, source) over the plan units of the progress files, else of git;
    kind: "progress" — a file was read, "saved" — only the numbers saved from files now gone, "git", "" — nothing."""
    total = [0] * len(OUTCOMES)
    project = project_memory.of(cwd)
    BY_GRADE.clear()
    read = kept = False
    for path in progress:
        version = Path(path).parent.name
        saved = project_memory.kept(STORE, project, also=version) / f"{version}.txt"
        mine: dict = {}
        try:
            text = Path(path).read_text(encoding="utf-8")
        except OSError:
            try:  # removed by the close's cleanup: the numbers this script saved while the file was there
                lines = saved.read_text(encoding="utf-8").splitlines()
                numbers = [int(x) for x in lines[0].split()[:4]]
                a, f, b, u = numbers if len(numbers) == 4 else numbers + [0]   # an older copy has no «unknown»
            except (OSError, ValueError, IndexError):
                continue
            kept = True
            total = [total[0] + a, total[1] + f, total[2] + b, 0, total[4] + u]
            for row in lines[1:]:   # «<grade> <accepted> <first> <fixed> <redone> [<unknown>]»
                g, *n = row.split()
                if len(n) in (4, 5) and all(x.isdigit() for x in n):
                    add_to(BY_GRADE, g, [int(x) for x in n] + [0] * (len(OUTCOMES) - len(n)))
            continue
        read = True
        a = f = b = u = 0
        for status, review, executor in table_rows(text):
            if "✅" not in status:
                continue
            place = outcome(review)
            grade = next((g for name, g in GRADES if name in executor), "?")
            add_to(mine, grade, [int(i in (0, place)) for i in range(len(OUTCOMES))])
            a, f, b, u = a + 1, f + (place == 1), b + (place in (2, 3)), u + (place == 4)
        total = [total[0] + a, total[1] + f, total[2] + b, 0, total[4] + u]
        try:
            saved = project_memory.kept(STORE, project, write=True, also=version) / f"{version}.txt"
            saved.parent.mkdir(parents=True, exist_ok=True)
            saved.write_text(f"{a} {f} {b} {u}\n" + "".join(f"{g} {' '.join(map(str, n))}\n" for g, n in mine.items()),
                             encoding="utf-8")
        except OSError:
            pass
        for g, n in mine.items():
            add_to(BY_GRADE, g, n)
    accepted, first, back, _, unknown = total
    if accepted:
        return (accepted, first, back, unknown, "progress" if read else "saved",
                "файлы прогресса" if read else "сохранённые числа файлов прогресса")
    if not rng:
        return 0, 0, 0, 0, "", ""
    log = subprocess.run(["git", "-C", cwd, "log", rng, "--format=%B"], capture_output=True, text=True).stdout
    ids = re.findall(r"^Plan-Unit:\s*(\S+/U\d+)\s*$", log, re.M)
    count: dict = defaultdict(int)
    for unit in ids:
        count[unit] += 1
    back = sum(1 for n in count.values() if n > 1)
    return len(count), len(count) - back, back, 0, "git", f"git {rng} (возвраты до коммита не видны)"


def given(args: list, name: str) -> str | None:
    """The value after the option, or None."""
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        sys.exit(__doc__)
    cwd = args[0]
    since = (given(args, "--since") or "").replace(" ", "T") or None
    also = [args[i + 1] for i, a in enumerate(args) if a == "--also" and i + 1 < len(args)]
    alone = "--alone" in args
    if "--price" in args:
        version = given(args, "--price")
        if not version:
            sys.exit(__doc__)
        print(price_row(cwd, version, since, also, alone))
        return
    mains = main_logs(cwd, also, alone)
    if not mains:
        sys.exit(f"no sessions for {cwd}")
    lost = Lost()
    session, agents, active, beats = collect(mains, since, lost)
    report(args, cwd, since, session, agents, active, beats, lost)


def main_logs(cwd: str, also: list, alone: bool) -> list:
    """The project's main session logs, found as `sessions.py list` finds them; alone — of the folder itself only."""
    from sessions import MAX_NAME, ours, sanitized, session_dirs, worktrees
    dirs, roots = session_dirs(cwd, also)
    copies: list = []
    if alone:   # neither the repository's other working trees nor one nested in this folder, removed ones included
        roots = [os.path.abspath(p) for p in [cwd] + also]
        for r in roots:
            real = os.path.realpath(r)
            copies.append(os.path.join(r, ".claude", "worktrees"))
            copies += [os.path.join(r, os.path.relpath(w, real)) for w in worktrees(r) if w.startswith(real + os.sep)]
    exact = {sanitized(r) for r in roots if len(sanitized(r)) <= MAX_NAME}
    mains = [p for d in dirs for p in d.glob("*.jsonl") if d.name in exact or ours(p, roots)]
    return [p for p in mains if not (copies and ours(p, copies))]


def collect(mains: list, since: str | None, lost: Lost) -> tuple:
    """(the session, its agents, how many sessions were active, the session's call times) from Claude Code's logs."""
    seen: set = set()
    session = Agent(SESSION, SESSION)
    beats: list = []
    agents: list = []
    active = 0
    for p in sorted(mains, key=mtime):
        before = session.calls
        read_log(p, session, seen, since, beats, lost)
        for log in sorted((p.parent / p.stem / "subagents").glob("agent-*.jsonl")):
            try:
                meta = json.loads(log.with_suffix(".meta.json").read_text())
            except (OSError, ValueError):
                meta = {}
            a = Agent(meta.get("agentType") or "?", (meta.get("description") or "")[:60])
            read_log(log, a, seen, since, lost=lost)
            if a.calls:
                agents.append(a)
        active += session.calls > before
    return session, agents, active, beats


def moment(text: str) -> str:
    """«YYYY-MM-DD HH:MM» from a --since value or a logged time; a date alone is its midnight."""
    day, clock = text[:10], text[11:16]
    return f"{day} {clock + ':00' if len(clock) == 2 else clock or '00:00'}"


def read_line(start: str, lost: Lost) -> str:
    """Which period this run read and whether all of it — read by project_memory.py, keep its shape."""
    whole = "полные" if lost.whole() else f"неполные: файлов {len(lost.files)}, строк {lost.lines}"
    return f"Прочитано: {start} — {utc(time.time(), '%Y-%m-%d %H:%M')} UTC · журналы {whole}"


def by_model(every: list) -> tuple:
    """(units by model, the models worth a row with their units, those of them with no price, dollars by model)."""
    models: dict = defaultdict(float)
    usd: dict = defaultdict(float)
    for a in every:
        for m, u in a.models.items():
            models[m] += u
        for m, d in a.usd.items():
            usd[m] += d
    # «<synthetic>» is Claude Code's own placeholder, not a model
    shown = [(m, u) for m, u in sorted(models.items(), key=lambda kv: -kv[1]) if u >= 0.5 and not m.startswith("<")]
    return models, shown, [m for m, _ in shown if model_id(m) not in PRICES], usd


def money(n: float) -> str:
    return f"{n:,.0f}".replace(",", " ")


def fix_rounds(cwd: str, version: str) -> str:
    """The rounds of fixes after the checks: each adds its «Исправления по …» line to §1 of the version's plan."""
    try:
        text = (Path(cwd) / "documentation" / "plans" / version / "plan.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "кругов исправлений: плана нет"
    head = re.search(r"^##\s+1\b.*$", text, re.M)
    if not head:
        return "кругов исправлений: в плане нет раздела 1"
    first = re.split(r"^##\s", text[head.end():], maxsplit=1, flags=re.M)[0]
    rounds = re.findall(r"^[ \t]*(?:(?:[-*+]|\d+[.])[ \t]+)?[*]*Исправления по ", first, re.M)
    return f"кругов исправлений {len(rounds)}"


def tagged(cwd: str, version: str) -> bool:
    return subprocess.run(["git", "-C", cwd, "rev-parse", "-q", "--verify", f"refs/tags/v{version}"], capture_output=True).returncode == 0


def others(cwd: str, version: str) -> list:
    """The other versions open now: a log does not say which of two its chat worked on, so the sum holds both."""
    plans = Path(cwd) / "documentation" / "plans"
    try:
        said = json.loads((plans.parent / ".dev-pipeline.json").read_text(encoding="utf-8")).get("opened", "")
    except (OSError, ValueError, AttributeError):
        said = ""
    named = {str(x).partition("·")[0].strip() for x in (said if isinstance(said, list) else [said])}
    named |= {p.name for p in plans.glob("*") if p.is_dir()}
    return sorted(v for v in named - {version} if re.fullmatch(r"\d+\.\d+\.\d+", v) and not (plans / v / "summary.md").exists()
                  and not tagged(cwd, v))


def price(cwd: str, version: str, since: str | None, also: list, alone: bool) -> str:
    """The value of the summary's «Цена» row, or why there is none."""
    project = str(project_memory.of(cwd))   # the chats are looked for by the folder given, the documents lie in the project's
    if not since:
        if tagged(project, version):
            return f"не рассчитана — версия {version} уже закрыта, её цена записана в documentation/plans/{version}/summary.md"
        start, why = project_memory.opened(project, version)
        if not start:
            return f"не рассчитана — начало версии {version} неизвестно: {why}"
        since = start.replace(" ", "T")
    mains = main_logs(cwd, also, alone)
    if not mains:
        return "не рассчитана — на этом компьютере нет журналов разговоров этого проекта"
    lost = Lost()
    session, agents, active, _ = collect(mains, since, lost)
    every = [session] + agents
    if not sum(a.units for a in every):
        return (f"не рассчитана — в журналах с {moment(since)} UTC нет ни одного обращения к модели"
                + ("" if lost.whole() else ", а часть журналов не прочиталась"))
    _, shown, unpriced, usd = by_model(every)
    dollars = sum(usd[m] for m, _ in shown if m not in unpriced)
    cost = ("сумма не посчитана" if unpriced and not dollars else
            "меньше 1 $" if dollars < 1 else f"~{money(dollars)} $")
    ends = max(a.t1 for a in every if a.t1)
    caveats = "оценка: журналы только этого компьютера, закрытие версии не вошло, счёт по подписке другой"
    if not lost.whole():
        caveats += f"; журналы неполные (файлов {len(lost.files)}, строк {lost.lines} — расход не меньше)"
    if beside := others(project, version):
        caveats += f"; рядом открыта версия {', '.join(beside)} — её чаты в сумме"
    caveats += "".join(f"; нет цены модели {m} — в сумму не вошла" for m in unpriced)
    return f"чатов {active} · {fix_rounds(project, version)} · {cost} · {since[:10]} — {ends[:10]} · {caveats}"


def price_row(cwd: str, version: str, since: str | None, also: list, alone: bool) -> str:
    try:
        value = price(cwd, version, since, also, alone)
    except Exception as e:   # the close writes this row whatever happened: a reason, never a traceback instead of it
        value = f"не рассчитана — подсчёт не получился ({type(e).__name__})"
    value = " ".join(value.split()).replace("|", "/")
    return f"| Цена | чатов · кругов исправлений после проверок · расход по ценам API | {value} | measure.py |"


def report(args: list, cwd: str, since: str | None, session, agents: list, active: int, beats: list, lost: Lost) -> None:
    every = [session] + agents
    total = sum(a.units for a in every)
    if not total:
        if since:   # the window was read all the same: without this line it would be read again
            print(read_line(moment(since), lost))
        sys.exit("no model calls in that window")
    stamps = [t for a in every for t in (a.t0, a.t1) if t]
    models, shown, unpriced, usd = by_model(every)
    print(f"## Расход · {Path(cwd).name}" + (f" · с {given(args, '--since')}" if since else ""))
    print()
    print(f"Окно: {min(stamps)[:16].replace('T', ' ')} — {max(stamps)[:16].replace('T', ' ')} · "
          f"сессий: {active} · агентов запущено: {len(agents)} · вызовов модели: {sum(a.calls for a in every)} · "
          f"всего: **{fmt(total)}** единиц · работа сессии: ~{active_minutes(beats) // 60} ч {active_minutes(beats) % 60} мин")
    print(read_line(moment(since or min(stamps)), lost))
    if not lost.whole():
        print()
        print("**Журналы прочитаны не целиком** — расход не меньше указанного.")
    if unpriced:
        print()
        print(f"**Нет в таблице цен: {', '.join(unpriced)}** ({sum(models[m] for m in unpriced) / total:.0%} единиц) — "
              "их доллары не посчитаны, чтение кэша взято по ×0,1; таблицу цен в measure.py нужно дополнить.")
    print()
    print("Единицы — токены, приведённые к цене входного токена своей модели: вывод ×5, запись в кэш ×1,25 (часовой "
          "×2), чтение кэша ×0,05 у Opus и Sonnet 5.5 и 5.6, ×0,025 у Fable 5.1 и 5.2, ×0,1 у остальных. Единица Opus "
          "5.6 дороже единицы Sonnet 5.6 вдвое — деньги по моделям в таблице «По моделям»; у Haiku 5.5 вызов с запросом "
          "длиннее 100 тыс. токенов в долларах впятеро дороже, в единицах — нет.")

    by_group: dict = defaultdict(lambda: [0.0, 0, 0])
    for a in every:
        g = by_group[group_of(a.kind)]
        g[0] += a.units
        g[1] += 1 if a is not session else 0
        g[2] += a.calls
    print("\n#### По группам\n")
    print("| Группа | Доля | Единиц | Агентов | Вызовов |")
    print("|---|---|---|---|---|")
    for name, (u, n, c) in sorted(by_group.items(), key=lambda kv: -kv[1][0]):
        print(f"| {name} | {u / total:.0%} | {fmt(u)} | {n or '—'} | {c} |")

    by_kind: dict = defaultdict(list)
    for a in agents:
        by_kind[a.kind].append(a)
    print("\n#### По агентам\n")
    print("| Агент | Запусков | Единиц | На запуск | Пик контекста, средний · max | Старт, средний |")
    print("|---|---|---|---|---|---|")
    for kind, xs in sorted(by_kind.items(), key=lambda kv: -sum(a.units for a in kv[1])):
        u = sum(a.units for a in xs)
        print(f"| {kind} | {len(xs)} | {fmt(u)} | {fmt(u / len(xs))} | {fmt(sum(a.peak for a in xs) / len(xs))} · "
              f"{fmt(max(a.peak for a in xs))} | {fmt(sum(a.first_ctx for a in xs) / len(xs))} |")
    print(f"| {SESSION} | — | {fmt(session.units)} | — | max {fmt(session.peak)} | — |")

    print("\n#### По моделям\n")
    print("| Модель | Доля | Единиц | Долларов |")
    print("|---|---|---|---|")
    usd_total = 0.0
    for m, u in shown:
        cost = None if m in unpriced else usd[m]
        usd_total += cost or 0
        print(f"| {m} | {u / total:.0%} | {fmt(u)} | {money(cost) if cost is not None else '—'} |")
    print(f"\nВсего по списочным ценам API: ~{money(usd_total)} $"
          + (f" (без {', '.join(unpriced)}: цены нет в скрипте)" if unpriced else "")
          + ". Подписка платит иначе — это цена той же работы через API.")

    toks = defaultdict(int)
    for a in every:
        for k, v in a.tokens.items():
            toks[k] += v
    parts = {"чтение кэша": sum(a.read_units for a in every), "запись в кэш": W_WRITE * toks["write"] + W_WRITE_1H * toks["write1h"],
             "вывод": W_OUT * toks["out"], "вход без кэша": W_IN * toks["in"]}
    print("\n#### Из чего сложились единицы\n")
    print(" · ".join(f"{k}: {v / total:.0%}" for k, v in sorted(parts.items(), key=lambda kv: -kv[1])))

    execs = [a for a in agents if group_of(a.kind) == "Исполнители"]
    flags = []
    if execs:
        small = [a for a in execs if a.peak < SMALL]
        big = [a for a in execs if a.peak > BIG]
        if small:
            flags.append(f"исполнителей с пиком контекста меньше {SMALL // 1000} тыс.: {len(small)} из {len(execs)} — "
                         f"их старт (в среднем {fmt(sum(a.first_ctx for a in small) / len(small))}) почти весь их "
                         "расход; задачи такого размера дешевле объединять")
        if big:
            flags.append(f"исполнителей с пиком больше {BIG // 1000} тыс.: {len(big)} из {len(execs)} — каждый их вызов "
                         "перечитывает большой контекст; такие задачи дешевле делить")
    review = by_group.get("Ревью кода", [0.0])[0]
    built = by_group.get("Исполнители", [0.0])[0]
    if built and review > built * 0.6:
        flags.append(f"ревью кода стоит {review / built:.0%} от работы исполнителей")
    if session.units / total > 0.4:
        flags.append(f"сама сессия — {session.units / total:.0%} расхода: оркестратор держит большой контекст "
                     f"(пик {fmt(session.peak)})")
    accepted = first = back = unknown = 0
    kind = source = ""
    progress = [args[i + 1] for i, a in enumerate(args) if a == "--progress" and i + 1 < len(args)]
    rng = given(args, "--units") or ""
    if progress or rng:
        accepted, first, back, unknown, kind, source = acceptance(progress, rng, cwd)
        print("\n#### Принятие задач\n")
        if accepted:
            cost = (by_group.get("Исполнители", [0.0])[0] + by_group.get("Ревью кода", [0.0])[0]) / accepted
            known = accepted - unknown
            if kind == "git":
                told = f"без исправлений после коммита: {first} ({first / accepted:.0%})"
            elif not known:
                told = "с первого ревью: неизвестно — итог ревью не записан ни у одной"
            else:
                told = (f"с первого ревью: {first} ({first / known:.0%}"
                        + (f" из {known} с известным итогом)" if unknown else ")"))
            print(f"Задач принято: {accepted} · {told} · возвращались: {back}"
                  + (f" · итог ревью неизвестен: {unknown} (в долю не входят)" if unknown else "")
                  + f" · одна принятая задача (исполнители и ревью кода): **{fmt(cost)}** единиц · источник: {source}")
            print("Стоимость одной задачи считается по всему окну: работа других итераций в том же окне её завышает.")
            if kind != "git" and known and first / known < 0.5:
                flags.append(f"с первого ревью прошло меньше половины задач ({first / known:.0%}) — переделки "
                             "стоят больше, чем экономят проверки; смотреть пакеты и границы задач")
            if BY_GRADE:
                print("\n**По сложности задач** — сложность по исполнителю в файле прогресса:\n")
                print("| Сложность | Задач | С первого ревью | Исправлено после ревью | Переделано | Итог неизвестен "
                      "| С первого раза |")
                print("|---|---|---|---|---|---|---|")
                order = ["0", "Low", "Mid", "High", "UI", "?"]
                for g in sorted(BY_GRADE, key=lambda x: order.index(x) if x in order else len(order)):
                    a, f, x, r, u = BY_GRADE[g]
                    if not a:
                        continue
                    share = f"{f / (a - u):.0%}" if a > u else "—"
                    print(f"| {GRADE_NAMES.get(g, g)} | {a} | {f} | {x} | {r} | {u} | {share} |")
                    if a - u >= 3 and f / (a - u) < 0.5:
                        flags.append(f"задачи сложности {GRADE_NAMES.get(g, g)}: с первого ревью {share} ({f} из {a - u}) — "
                                     "здесь и просаживаемся; смотреть их пакеты, грейд в плане и исполнителя")
        else:
            print("нет данных: файлов прогресса нет, коммитов с Plan-Unit в диапазоне нет")
    print("\n#### На что посмотреть\n")
    print("\n".join(f"- {f}" for f in flags) if flags else "- ничего необычного по порогам скрипта")
    if given(args, "--json"):
        built = by_group.get("Исполнители", [0.0])[0] + by_group.get("Ревью кода", [0.0])[0]
        known = accepted - unknown
        Path(given(args, "--json")).write_text(json.dumps({
            "complete": lost.whole(), "input": given(args, "--input"),
            "weights": {"in": W_IN, "write": W_WRITE, "write_1h": W_WRITE_1H, "out": W_OUT, "read_other": W_READ,
                        "read": {model_id(m): w_read(m) for m in models if not m.startswith(("<", "?"))}},
            "period": {"from": moment(since or min(stamps)), "to": moment(max(stamps))},
            "by_grade": {g: dict(zip(OUTCOMES, n)) for g, n in BY_GRADE.items()},
            "total": total, "groups": {k: v[0] for k, v in by_group.items()},
            "session": session.units, "session_peak": session.peak, "calls": sum(a.calls for a in every),
            "executors": len(execs), "executors_over_250k": sum(1 for a in execs if a.peak > BIG),
            "accepted": accepted, "first_review": first, "sent_back": back, "unknown_review": unknown,
            "acceptance_source": kind or None,
            "first_review_share": first / known if known and kind != "git" else None,
            "per_accepted_unit": built / accepted if accepted else None,
        }, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
