#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Show what a redrawn diagram has that the last committed one had not: a copy with the new parts framed in orange.

    python3 changed.py <svg> --out <copy.svg> [--before <older svg>]

Without --before the older picture is the one in the last commit (HEAD). Compared by words, not by place: a moved card is no
change; a card, a link or a label with other words is. The picture itself is never written to: the copy is for the chat.

Prints «новое и изменённое: …», «убрано: …» and the copy's path. No copy is written when there is nothing to mark: «новая
картинка» — no older one, «по смыслу ничего не изменилось» — only the layout moved. Exit 0 in all these cases, 2 — bad call.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import check_diagram as cd
import svgkit

ORANGE = "#E8590C"
LEGEND = "Оранжевым обведено новое и изменённое"


def committed(svg: Path) -> Optional[bytes]:
    """The file as the last commit has it; None — it is not there, or this is no repository."""
    try:
        got = subprocess.run(["git", "-C", str(svg.resolve().parent), "show", f"HEAD:./{svg.name}"], capture_output=True)
    except OSError:
        return None
    return got.stdout if got.returncode == 0 else None


def parts(pic: cd.Picture) -> Tuple[List[tuple], List[tuple], List[tuple]]:
    """(boxes, links, labels) as (words, thing): the words are what two pictures are compared by."""
    said: Dict[str, str] = {x.id: cd.plain(" ".join(x.texts)) for x in pic.nodes + pic.groups}
    boxes = [(said[x.id], x) for x in pic.nodes + pic.groups if said[x.id] and x.shape is not None]
    kinds = {x.id: x.type for x in pic.nodes + pic.groups}

    def end(ident: Optional[str]) -> str:
        return said.get(ident or "") or kinds.get(ident or "", "")
    links = [(f"{end(x.a)} → {end(x.b)}", x) for x in pic.links]
    top = pic.view[1] + 90 if pic.view else 0   # the page's head is not a label
    labels = [(cd.plain(t.line), t) for t in pic.texts if t.node is None and not t.groups and t.box[1] >= top]
    return boxes, links, labels


def fresh(new: List[tuple], old: List[tuple]) -> List[tuple]:
    """The entries of new that old has no pair for."""
    left = Counter(words for words, _ in old)
    out = []
    for words, thing in new:
        if left[words] > 0:
            left[words] -= 1
        else:
            out.append((words, thing))
    return out


def frame(box: cd.Box, gap: float = 7) -> str:
    x, y, r, b = box
    return (f'<rect x="{svgkit.num(x - gap)}" y="{svgkit.num(y - gap)}" width="{svgkit.num(r - x + 2 * gap)}" '
            f'height="{svgkit.num(b - y + 2 * gap)}" rx="8" fill="none" stroke="{ORANGE}" stroke-width="4"/>')


def trace(link: cd.Link) -> str:
    d = "".join("M" + "L".join(f"{svgkit.num(x)} {svgkit.num(y)}" for x, y in part) for part in link.parts)
    return f'<path d="{d}" fill="none" stroke="{ORANGE}" stroke-width="4"/>'


def marked(source: str, pic: cd.Picture, body: List[str]) -> str:
    """The picture with the marks on top and a line under it that says what they mean."""
    x, y, r, b = pic.view
    size = f'viewBox="{svgkit.num(x)} {svgkit.num(y)} {svgkit.num(r - x)} {svgkit.num(b - y + 50)}"'
    head = re.search(r"<svg\b[^>]*>", source)
    tag = re.sub(r'\sviewBox="[^"]*"', " " + size, head[0])
    tag = re.sub(r'\sheight="[^"]*"', f' height="{svgkit.num(b - y + 50)}"', tag)
    page = f'<rect x="{svgkit.num(x)}" y="{svgkit.num(b)}" width="{svgkit.num(r - x)}" height="50" fill="#FFFFFF"/>'
    legend = (f'<text x="{svgkit.num(x + 40)}" y="{svgkit.num(b + 24)}" font-size="20" font-weight="700" '
              f'fill="{ORANGE}">{LEGEND}</text>')
    end = source.rindex("</svg>")
    return source[:head.start()] + tag + source[head.end():end] + "\n".join([page, legend, *body]) + "\n" + source[end:]


def compare(svg: Path, before: bytes, out: Path) -> List[str]:
    """Write the marked copy when there is something to mark; the lines to print."""
    now = cd.read(svg)
    with tempfile.TemporaryDirectory() as tmp:
        old = Path(tmp) / svg.name
        old.write_bytes(before)
        was = cd.read(old)
    if now.view is None:
        return [f"{svg.name}: не читается: " + "; ".join(now.errors[:3])]
    new_parts, old_parts = parts(now), parts(was)
    boxes, links, labels = (fresh(a, b) for a, b in zip(new_parts, old_parts))
    lost = [fresh(a, b) for a, b in zip(old_parts, new_parts)]
    # a line of a new card, or of one that is gone, says nothing the card has not said
    links = [(words, x) for words, x in links if not {x.a, x.b} & {box.id for _, box in boxes}]
    lost[1] = [(words, x) for words, x in lost[1] if not {x.a, x.b} & {box.id for _, box in lost[0]}]
    gone = [words for entries in lost for words, _ in entries]
    names = [words for words, _ in boxes + links + labels]
    if not names and not gone:
        return [f"{svg.name}: по смыслу ничего не изменилось"]
    lines = []
    if names:
        body = [trace(x) for _, x in links] + [frame(x.shape.box) for _, x in boxes] + [frame(t.box, 4) for _, t in labels]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(marked(svg.read_text(encoding="utf-8"), now, body), encoding="utf-8")
        lines += [f"{svg.name}: новое и изменённое: " + "; ".join(names), f"{svg.name}: копия для показа {out}"]
    if gone:
        lines.append(f"{svg.name}: убрано: " + "; ".join(gone))
    return lines


def main() -> int:
    svgkit.utf8_output()
    parser = argparse.ArgumentParser(description="Что изменилось на схеме: копия с пометками для показа.")
    parser.add_argument("svg", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--before", type=Path)
    args = parser.parse_args()
    if not args.svg.is_file() or (args.before and not args.before.is_file()):
        print("нет такого файла", file=sys.stderr)
        return 2
    if args.out.resolve() == args.svg.resolve():
        print("--out — это сама схема: копия пишется в другой файл", file=sys.stderr)
        return 2
    before = args.before.read_bytes() if args.before else committed(args.svg)
    if before is None:
        print(f"{args.svg.name}: новая картинка, сравнивать не с чем — показывайте её саму")
        return 0
    print("\n".join(compare(args.svg, before, args.out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
