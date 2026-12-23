"""The one line a stage pastes in the chat about its progress: the count and a clickable link to the page.

    python3 progress_link.py <progress file .md>                 # the line; rebuilds the page first
    python3 progress_link.py <progress file .md> --desktop       # in the desktop app: start or reuse the server
    python3 progress_link.py <progress file .md> --count "2 из 5 исправлений"   # another count than the file's

Prints exactly one line, e.g.

    План: 3 из 6 · [progress.html](http://127.0.0.1:8790/progress.html)

The link is always the page beside the file (progress.md -> progress.html), never the Markdown. Its address:
- with --desktop (the session has the built-in browser), the progress server's http://127.0.0.1:<port>/ address
  (progress_server.py, started or reused): a page opened as a file is not reloaded there, a served one is;
- without it, the same server's address when one already runs for this folder, else the page's path from the
  repository root, which the user's own browser reloads by itself.
--desktop is remembered beside the file (.progress-desktop): a later call without it — after a context compaction
dropped the flag — still starts or reuses the server, so the link never falls back to a file path.
The Codex build always uses HTTP: its local HTML file preview can be blocked.
When HTTP was requested but cannot start, report the failure instead of a broken file link.

Before the line it stamps the «обновлено …» time of the file's general state line (progress_page.state_line), so
nobody edits the time by hand, and rebuilds the page — one of the four scripts allowed to write a progress file
outside Edit/Write. On stderr, never on stdout, each with its line: a bar with no count line under it or one that
disagrees with it, in every section, and a row whose status, in any «Статус…» column, is not one of the shared
words (a detail belongs after the colon).

The count is the file's count line (the line under its bar, «Сделано: 3 из 6», never one of a later `## `
section), without its label; the label is the stage's name. Paste the line as printed — never write the link by hand. Standard library only.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# the chat label per progress file (pipeline → references/progress-files.md → Which stages keep one) — the same
# words as FILES in progress_page.py (check_plugin.py compares them)
LABEL = {
    "progress.md": "План", "progress-design.md": "Макеты", "progress-screen-specs.md": "ТЗ на экраны",
    "progress-test-cases.md": "Тест-кейсы", "test-run.md": "UI-тестирование",
    "security-audit.md": "Аудит безопасности",
    "progress-scaffold.md": "Каркас", "progress-stands.md": "Стенды", "progress-ci.md": "CI", "progress-deploy.md": "Релиз", "progress-mutation.md": "Мутации",
}

# the words a status cell may start with, before any colon (pipeline → references/progress-files.md → Statuses);
# a stage adds its detail after the colon, never a new word — the page counts rows by these words
COMMON = {"⏳ ждёт", "🔄 в работе", "🔍 проверка", "🔍 ревью", "🔍 аудит", "🔍 разбор", "✅ готово", "🔁 возвращено",
          "⛔ остановлено", "⏭ пропущено"}
EXTRA = {
    # the e2e section's rows, written by progress_e2e.py
    "progress.md": {"✅ прошёл", "⛔ есть падения"},
    # a surviving mutant nobody can judge without the user (work → references/health.md → Read the result)
    "progress-mutation.md": {"❓ ждёт решения"},
    # a test case's outcome in the run report (ui-test-cases → references/run-report.md → Statuses)
    "test-run.md": {"✅ прошёл", "❌ не прошёл", "⛔ заблокирован", "⏭ не автоматизирован", "✅ тест исправлен, прошёл",
                    "⛔ тест не удалось исправить", "❌ дефект приложения", "🖼 расхождение с макетом",
                    "❓ пробел в ТЗ"},
}


def status_warnings(md: Path) -> list[str]:
    """One warning per cell of a «Статус…» column that is not one of the allowed words — «✅ закоммичен», «✅ прошёл
    после исправления теста»: the page counts it apart from «✅ прошёл», and the user reads a status nobody defined.
    Every such column of every table (a «Статус ревью» beside «Статус»); an empty cell or a word without a mark is
    not a status."""
    allowed = COMMON | EXTRA.get(md.name, set())
    out = []
    cols = None
    for n, line in enumerate(md.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if not line.lstrip().startswith("|"):
            cols = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if re.match(r"^\s*\|[\s:|-]+\|\s*$", line):
            continue
        if cols is None:
            cols = [k for k, c in enumerate(cells) if c.startswith("Статус")]
            continue
        for col in cols:
            cell = re.sub(r"[*`]", "", cells[col]) if col < len(cells) else ""
            if not cell or cell[:1].isalnum() or cell in ("—", "-"):
                continue
            label = re.split(r":|\s·\s", cell, 1)[0].strip()   # as progress_page.status_word reads it
            if label not in allowed:
                out.append(f"progress_link: {md.name}:{n}: row «{cells[0]}» has the status «{cell}» — not one of the "
                           f"statuses every progress file shares; use one of them and put the detail after a colon "
                           f"(pipeline → references/progress-files.md → Statuses)")
    return out


def rebuild(md: Path) -> None:
    """The page beside the file, as the hook would build it; a failure here never blocks the line."""
    try:
        import progress_page  # noqa: WPS433 — beside this script
        progress_page.page(md)
    except Exception:
        subprocess.run([sys.executable, str(HERE / "progress_page.py"), str(md)], capture_output=True)


def stamp_time(md: Path) -> None:
    """Set the «обновлено …» of the file's state line to now — this script runs after every finished item, so the
    time is the last report's, and no agent edits it by hand. A failure never blocks the line."""
    try:
        import progress_page
        text = md.read_text(encoding="utf-8", errors="replace")
        new = progress_page.stamp(text)
        if new != text:
            md.write_text(new, encoding="utf-8")
    except Exception:
        pass


def count_of(md: Path) -> str:
    text = md.read_text(encoding="utf-8", errors="replace")
    try:
        import progress_page   # the files whose count the page computes from the rows
        if md.name in progress_page.DERIVED:
            got = progress_page.derived(text)
            if got:
                return re.sub(r"^Готово:\s*", "", got[1]) + f" · {got[0]}%"
    except Exception:
        pass
    text = re.split(r"^## ", text, maxsplit=1, flags=re.M)[0]   # a section's count is never the file's
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    line = ""
    for i, l in enumerate(lines):  # the count line sits right under the bar's block
        if re.search(r"[█░]{5,}", l):
            after = [x for x in lines[i + 1:] if not x.startswith("```")]
            line = after[0] if after and re.search(r"\d+\s*из\s*\d+", after[0]) else ""
            break
    if not line:
        line = next((l for l in lines if re.search(r"\d+\s*из\s*\d+", l) and not l.startswith(("|", "#"))), "")
    line = re.sub(r"[*`]", "", line)
    return re.sub(r"^[^:·|]{1,40}:\s*", "", line).strip()  # «Сделано: 3 из 6» -> «3 из 6»


DERIVED_NAMES = {"progress-design.md", "progress-screen-specs.md", "progress-test-cases.md", "security-audit.md",
                 "progress-scaffold.md", "progress-stands.md", "progress-ci.md", "progress-deploy.md"}


def bar_warnings(md: Path) -> list[str]:
    """One warning per bar of the file — the top one and every section's — that has no count line «N из M» under it,
    or whose percent is not that count's. A count of passing cases is another measure than the bar of its run."""
    if md.name in DERIVED_NAMES:   # the page computes these bars from the rows; the file's own are not read
        return []
    try:
        import progress_page
        found = progress_page.bars(md.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return []
    out = []
    for b in found:
        at = f"progress_link: {md.name}:{b['line']}: the bar" + (f" of «{b['label']}»" if b["label"] else "")
        c = re.search(r"(\d+)\s*из\s*(\d+)", b["count"])
        if not c:
            out.append(f"{at} has no count line «N из M» under it — add «Сделано: N из M» there with Edit, then set "
                       "both with progress_set.py")
            continue
        if int(c[2]) == 0 or re.search(r"успешно|прошли|проходят", b["count"]):
            continue
        want = int(c[1]) * 100 // int(c[2])
        if abs(b["filled"] - want) > 1 or abs(b["pct"] - want) > 1:
            out.append(f"{at} shows {b['pct']}% but the count says {c[1]} из {c[2]} ({want}%) — set it with "
                       "progress_set.py (a file changed from the shell is not redrawn)")
    return out


def running(folder: Path) -> str | None:
    """The address of a progress server already serving this folder, or None. Starts nothing."""
    try:
        import progress_server
        pid_port = (folder / ".progress-server").read_text().split()[:2]
        port = int(pid_port[1])
        return f"http://127.0.0.1:{port}/" if progress_server.serves(port, folder) else None
    except Exception:
        return None


def start(folder: Path) -> str | None:
    r = subprocess.run([sys.executable, str(HERE / "progress_server.py"), str(folder)], capture_output=True,
                       text=True)
    out = r.stdout.strip().splitlines()
    return out[-1] if r.returncode == 0 and out and out[-1].startswith("http") else None


def repo_path(page: Path) -> str:
    try:
        top = subprocess.run(["git", "-C", str(page.parent), "rev-parse", "--show-toplevel"], capture_output=True,
                             text=True).stdout.strip()
        if top:
            return page.resolve().relative_to(Path(top).resolve()).as_posix()
    except (OSError, ValueError):
        pass
    try:
        return page.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return page.resolve().as_posix()


def main() -> None:
    args = sys.argv[1:]
    paths = [a for i, a in enumerate(args) if not a.startswith("-") and (not i or args[i - 1] != "--count")]
    if not paths:   # flags go before or after the path: «--desktop <file>» works as «<file> --desktop»
        sys.exit(__doc__)
    md = Path(paths[0])
    if md.suffix != ".md" or not md.is_file():
        sys.exit(f"progress_link: no progress file {md}")
    md = md.resolve()
    count = args[args.index("--count") + 1] if "--count" in args else count_of(md)
    stamp_time(md)
    rebuild(md)
    bars = bar_warnings(md)
    for w in status_warnings(md) + bars:
        print(w, file=sys.stderr)
    if not count and not bars and md.name not in DERIVED_NAMES:
        print(f"progress_link: {md.name}: no count line («Сделано: N из M») — the chat line has no count; add a bar "
              "with progress_set.py --create", file=sys.stderr)
    page = md.with_suffix(".html")
    marker = md.parent / ".progress-desktop"
    # Codex-only: native file previews can block HTML. This build must use HTTP
    # even in a fresh stage chat that has not created .progress-desktop yet.
    codex = (HERE.parents[2] / ".codex-plugin" / "plugin.json").is_file()
    desktop = codex or "--desktop" in args or marker.exists()
    if "--desktop" in args and not marker.exists():
        try:
            marker.write_text("1\n")
        except OSError:
            pass
    base = start(md.parent) if desktop else running(md.parent)
    if desktop and not base:
        sys.exit("progress_link: could not start the local HTTP server; no file link emitted. "
                 "Run progress_server.py for this folder to inspect the error.")
    if base:
        url = base + page.name
    else:
        url = repo_path(page)
        if " " in url or "(" in url or ")" in url:
            url = f"<{url}>"
    label = LABEL.get(md.name, md.stem)
    parts = [f"{label}: {count}" if count else label, f"[{page.name}]({url})"]
    print(" · ".join(parts))


if __name__ == "__main__":
    main()
