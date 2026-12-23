"""Set a progress file's bar and count line from two numbers, so nobody copies a hundred-cell bar by hand.

    python3 progress_set.py <progress file .md> <done> <total> [--section "<heading>"]
                            [--create] [--label "<Сделано | Проверено | …>"]

Rewrites the first bar (`█…░… N%`) of the file — or of the section that starts at the heading given, e.g.
"## Исправления по финальному ревью" — and the «N из M» of the count line right under that bar, stamps the
«обновлено …» time of that section's state line (a section with none of its own: the file's general one), then
redraws the page beside the file. The rows themselves still
change with Edit, one row per call. A section without a bar is refused — never another section's bar changed instead;
--create puts one there, with its count line («Сделано: N из M», or --label's word), above the section's table. An Edit of the bar fails whenever the copy in the old string is off by one
cell; this script is one of the four allowed to write a progress file outside Edit/Write (pipeline →
references/progress-keeping.md → How). Percent = ⌊done × 100 / total⌋, the filled cells equal the percent.
Standard library only.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


HEADING = re.compile(r"^#{1,6} ", re.M)
BAR = re.compile(r"^[█░]{20,}\s*\d+\s*%[^\n]*$", re.M)


def own_part(text: str, start: int) -> int:
    """Where the section's own text ends: its first table, its state line or the next heading, whichever is first."""
    m = re.compile(r"^(?:\||#{1,6} |\W*(?:Состояние|Verdict|Вердикт)\b)", re.M).search(text, start)
    return m.start() if m else len(text)


def with_bar(text: str, start: int, label: str) -> str:
    """An empty bar and its count line, put above the section's table."""
    at = own_part(text, start)
    block = "```text\n" + "░" * 100 + f" 0%\n```\n\n{label}: 0 из 0\n\n"
    return text[:at].rstrip("\n") + "\n\n" + block + text[at:]


def main() -> None:
    args = sys.argv[1:]
    if len(args) < 3:
        sys.exit(__doc__)
    md, done, total = Path(args[0]), int(args[1]), int(args[2])
    heading = args[args.index("--section") + 1] if "--section" in args else ""
    if not md.is_file() or total <= 0 or not 0 <= done <= total:
        sys.exit(f"progress_set: need an existing file and 0 <= done <= total > 0 ({md}, {done}, {total})")
    text = md.read_text(encoding="utf-8")
    title = re.search(r"^# .*$", text, re.M)
    start, level = (title.end() if title else 0), 2
    if heading:
        m = re.search(rf"^{re.escape(heading)}\s*$", text, re.M)
        if not m:
            sys.exit(f"progress_set: no heading {heading!r} in {md}")
        start, level = m.end(), len(re.match(r"#*", heading).group(0)) or 6
    def own_bar() -> "re.Match | None":
        nxt = HEADING.search(text, start)
        return BAR.search(text, start, nxt.start() if nxt else len(text))
    b = own_bar()
    if not b and "--create" in args:
        text = with_bar(text, start, args[args.index("--label") + 1] if "--label" in args else "Сделано")
        b = own_bar()
    if not b:
        sys.exit(f"progress_set: no bar under {heading or 'the title'} in {md} — add --create to put one there")
    pct = done * 100 // total
    text = text[: b.start()] + "█" * pct + "░" * (100 - pct) + f" {pct}%" + text[b.end():]
    after = text.index("\n", b.start()) + 1
    c = re.compile(r"\d+\s*из\s*\d+").search(text, after)
    nxt = re.compile(r"^#{1,3} ", re.M).search(text, after)
    if c and (not nxt or c.start() < nxt.start()):
        text = text[: c.start()] + f"{done} из {total}" + text[c.end():]
    try:
        import progress_page
    except Exception as e:  # the page is a view; the file is already right
        progress_page = None
        print(f"progress_set: page not rebuilt ({e})", file=sys.stderr)
    if progress_page:
        nxt = re.compile(rf"^#{{1,{level}}} ", re.M).search(text, after)
        text = progress_page.stamp(text, after, nxt.start() if nxt else len(text))   # this section's state line: now
    md.write_text(text, encoding="utf-8")
    if progress_page:
        progress_page.page(md)
    print(f"{md.name}: {done} из {total} · {pct}%")


if __name__ == "__main__":
    main()
