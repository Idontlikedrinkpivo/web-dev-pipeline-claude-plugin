# -*- coding: utf-8 -*-
"""What every drawing program of the skill shares: the width of a text without a browser, line breaks, the palette, the icons,
the page frame, and the picture of an SVG through Playwright's Chromium when the machine has one.

Not run by itself. Used by check_diagram.py, sequence.py, er.py. Standard library only.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from functools import lru_cache
from html import escape, unescape
from pathlib import Path
from typing import Dict, List, Optional

FONT = '"Helvetica Neue",Arial,"Liberation Sans",sans-serif'
ICONS = Path(__file__).resolve().parents[1] / "assets" / "icons"

# Width of a letter in thousandths of the font size: the wider of Helvetica Neue and Arial (Liberation Sans on Linux has
# Arial's widths), so a text that fits by this table fits on a Mac, Windows and Linux alike.


def _table(by_width: Dict[int, str]) -> Dict[str, int]:
    return {c: w for w, chars in by_width.items() for c in chars}


REGULAR = _table({
    222: 'ijl', 260: '|', 278: " !',.:;I[]\xa0’‘", 296: 'f', 315: 't', 333: '()/\\`r·', 334: '{}', 350: '•',
    389: '*-', 400: '°', 424: 'г', 426: '"“”„', 463: 'т', 500: 'svyzу', 506: 'з', 518: 'xх', 519: 'Jk', 523: 'ч',
    526: 'к', 534: 'ь', 537: 'cсэ', 540: 'в', 542: 'я', 550: 'Гп', 556: '#$0123456789?L_aehnuаеё«»–€§', 560: 'н',
    566: 'ий', 573: 'бц', 574: 'goо', 584: 'л', 589: 'д', 593: 'bdpqр', 600: '+<=>^~×≥≤≠≈±÷', 611: 'FTZТ', 625: 'ъ',
    635: 'У', 654: 'З', 656: 'Ь', 667: '&AEKPSVXYАЕКРХЧЁ', 675: 'Б', 685: 'BВ', 688: 'м', 703: 'Л', 719: 'ПЭы',
    722: 'CDHNRUНСЯ', 729: 'Д', 730: 'ИЙ', 740: 'Ц', 750: '₽', 758: 'w', 774: 'ю', 778: 'GOQО', 783: 'ж', 792: 'Ъ',
    802: 'ш', 823: 'ф', 831: 'щ', 853: 'm', 861: 'Ф', 871: 'MМ', 885: 'Ы', 944: 'W', 1000: '%—…→←↔', 1011: 'ЖШ',
    1015: '@', 1020: 'Ю', 1032: 'Щ', 1073: '№',
})
BOLD = _table({
    278: " ',.ijl\xa0’‘", 280: '|', 295: 'I', 333: '!():;[]`f·', 350: '•', 352: 't', 371: '/\\', 389: 'r{}',
    400: '°', 407: '*-', 453: 'г', 474: '"', 500: '“”„', 502: 'т', 519: 'z', 542: 'з',
    556: '#$0123456789J_svxyух«»–€§', 574: 'acekГаексё', 576: 'э', 581: 'ч', 584: 'я', 600: '+<=>^~×≥≤≠≈±÷',
    604: 'нп', 611: '?FLTbdghnopquТор', 615: 'вийць', 618: 'б', 635: 'дл', 647: 'ЗУ', 648: 'Z', 667: 'EPSVXYЕРХЁ',
    703: 'Ч', 719: 'БЬ', 722: '&ABKRАВК', 725: 'Я', 729: 'ъ', 732: 'П', 738: 'Э', 740: 'м', 741: 'CDHNUНС',
    743: 'Л', 745: 'ИЙ', 750: '₽', 752: 'Ц', 772: 'Д', 778: 'GOQО', 812: 'ж', 814: 'w', 834: 'ш', 844: 'щ',
    854: 'ыю', 870: 'Ъ', 875: 'ф', 906: 'm', 907: 'MМ', 923: 'Ф', 944: 'W', 975: '@', 979: 'Ы', 1000: '%—…→←↔',
    1031: 'Ю', 1041: 'Ш', 1061: 'ЖЩ', 1115: '№',
})

SPARE = 1.02   # rounding and sub-pixel placement of the renderer


def width(text: str, size: float, weight: int = 400, spacing: float = 0) -> float:
    """Width of one line. Weight 500 and up counts as bold: without a medium face the browser takes the bold one."""
    table = BOLD if weight >= 500 else REGULAR
    return sum(table.get(c, 1000) for c in text) * size / 1000 * SPARE + spacing * len(text)


def wrap(text: str, size: float, limit: float, weight: int = 400) -> List[str]:
    """Lines no wider than limit, broken at spaces; a word longer than the line stays whole — the caller widens the box."""
    out: List[str] = []
    for part in text.split("\n"):
        line = ""
        for word in part.split():
            longer = f"{line} {word}".strip()
            if line and width(longer, size, weight) > limit:
                out.append(line)
                line = word
            else:
                line = longer
        out.append(line)
    return out


# fill, border, name, type, text, icon plate, icon, divider — style.md → Colours
KIND = {
    "person": ("#102F5B", "#102F5B", "#FFFFFF", "#D7E8FF", "#FFFFFF", "#2B5186", "#D7E8FF", "#4A6C9B"),
    "container": ("#1856AF", "#1856AF", "#FFFFFF", "#E4F0FF", "#FFFFFF", "#326CC7", "#F0F7FF", "#6F9BDB"),
    "database": ("#1856AF", "#1856AF", "#FFFFFF", "#E4F0FF", "#FFFFFF", "#326CC7", "#F0F7FF", "#6F9BDB"),
    "external": ("#F1F4F8", "#CED9E6", "#1F3550", "#4C617B", "#304964", "#DFE6EE", "#4C617B", "#CED9E6"),
    "component": ("#FFFFFF", "#A7C5EC", "#103967", "#155EC3", "#28435F", "#E8F1FF", "#155EC3", "#DCE6F5"),
}


# every colour a drawing may use, upper case (check_diagram.py compares without case)
PALETTE = frozenset(c.upper() for kind in KIND.values() for c in kind) | frozenset((
    "#FFFFFF #FFF #112C50 #A1BADF #F1F6FF #F2F6FC #476989 #264668 #145FC6 #1856AF #506785 #99B4D2 #7FA3CF #7FA9E3 "
    "#6487AF #E6F0FF #D3E0F2 #DCE9FB #E3E9F0 #5A708A #CFE1FF NONE CURRENTCOLOR").split())


def num(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def text(x: float, y: float, line: str, size: float, fill: str, weight: int = 400, anchor: str = "start",
         spacing: float = 0, extra: str = "") -> str:
    return (f'<text x="{num(x)}" y="{num(y)}" font-size="{num(size)}" fill="{fill}"'
            + (f' font-weight="{weight}"' if weight != 400 else "") + (f' text-anchor="{anchor}"' if anchor != "start" else "")
            + (f' letter-spacing="{num(spacing)}"' if spacing else "") + (f" {extra}" if extra else "")
            + f">{escape(line, quote=False)}</text>")


@lru_cache(maxsize=None)
def icon_path(name: str) -> str:
    return re.search(r"<path[^>]*/>", (ICONS / f"{name}.svg").read_text(encoding="utf-8"))[0]


def icon(name: str, x: float, y: float, size: float, color: str) -> str:
    return (f'<g transform="translate({num(x)} {num(y)}) scale({size / 24:.3f})" fill="none" stroke="{color}" '
            f'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">{icon_path(name)}</g>')


MARKERS = (
    '<marker id="a" markerWidth="13" markerHeight="12" refX="12.5" refY="6" orient="auto" markerUnits="userSpaceOnUse">'
    '<path d="M0 0L13 6L0 12Z" fill="#476989"/></marker>'
    '<marker id="m" markerWidth="13" markerHeight="12" refX="12.5" refY="6" orient="auto" markerUnits="userSpaceOnUse">'
    '<path d="M0 0L13 6L0 12Z" fill="#145FC6"/></marker>')

TITLE, PROJECT = 36, 22   # sizes in the page head


def head_width(title: str, project: str) -> float:
    """The narrowest page whose head does not run into itself."""
    return 80 + width(title, TITLE, 700, -0.9) + 60 + width(project, PROJECT, 700, -0.4)


def page(kind: str, title: str, project: str, w: float, h: float, body: List[str]) -> str:
    """A whole SVG: the head (title on the left, project on the right), the line under it, the body from y = 120."""
    w = max(w, head_width(title, project))
    head = [text(40, 62, title, TITLE, "#112C50", 700, spacing=-0.9),
            text(w - 40, 58, project, PROJECT, "#145FC6", 700, "end", -0.4)]
    head.append(f'<path d="M40 90H{num(w - 40)}" stroke="#A1BADF" stroke-width="1.4"/>')
    size = f"{num(w)} {num(h)}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size}" width="{num(w)}" height="{num(h)}" role="img" '
            f'data-kind="{kind}">\n<title>{escape(project)} · {escape(title)}</title>\n<desc>{escape(title)}</desc>\n'
            f"<style>text{{font-family:{FONT}}}</style>\n<defs>{MARKERS}</defs>\n"
            f'<rect width="{num(w)}" height="{num(h)}" fill="#FFFFFF"/>\n' + "\n".join(head + body) + "\n</svg>\n")


def chromium() -> Optional[str]:
    """The newest Chromium Playwright has put on this machine; "" elsewhere — nothing is installed for a picture."""
    roots = [os.environ.get("PLAYWRIGHT_BROWSERS_PATH"), "~/Library/Caches/ms-playwright", "~/.cache/ms-playwright",
             "~/AppData/Local/ms-playwright", "/ms-playwright"]
    names = {"chrome-headless-shell", "headless_shell", "chrome-headless-shell.exe", "chrome", "chrome.exe", "Chromium",
             "Google Chrome for Testing"}
    found = []
    for root in filter(None, roots):
        base = Path(root).expanduser()
        if not base.is_dir():
            continue
        for folder in base.glob("chromium*-*"):
            build = re.search(r"-(\d+)$", folder.name)
            if not build:
                continue
            for depth in ("*/*", "*/*/Contents/MacOS/*"):
                found += [(int(build[1]), "headless" in folder.name, str(p)) for p in folder.glob(depth)
                          if p.name in names and p.is_file() and os.access(p, os.X_OK)]
    return max(found)[2] if found else None


def shoot(svg: Path, png: Path, longest: int = 2600) -> str:
    """Draw the SVG into a PNG; "" — done, else why there is no picture."""
    browser = chromium()
    if not browser:
        return "Chromium от Playwright на машине нет"
    source = svg.read_text(encoding="utf-8")
    box = re.search(r'viewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', source)
    if not box:
        return "у SVG нет viewBox"
    w, h = float(box[1]), float(box[2])
    scale = min(1.5, longest / max(w, h))
    with tempfile.TemporaryDirectory() as tmp:
        page_file = Path(tmp) / "page.html"
        page_file.write_text('<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#fff}svg{display:block;'
                             f"width:{w * scale:.0f}px;height:{h * scale:.0f}px}}</style>{source}", encoding="utf-8")
        out = Path(tmp) / "out.png"
        try:
            r = subprocess.run([browser, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                                f"--user-data-dir={tmp}/profile", f"--screenshot={out}",
                                f"--window-size={w * scale:.0f},{h * scale:.0f}", page_file.as_uri()],
                               capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired) as e:
            return f"Chromium не нарисовал картинку: {e}"
        if not out.is_file():
            return f"Chromium не нарисовал картинку: {(r.stderr or '').strip()[-200:]}"
        png.parent.mkdir(parents=True, exist_ok=True)
        png.write_bytes(out.read_bytes())
    return ""


def previous_project(svg: Path) -> str:
    """The project name in the head of a picture drawn earlier («Проект · Заголовок» in its title), "" without one."""
    if not svg.is_file():
        return ""
    found = re.search(r"<title>(.*?) · .*?</title>", svg.read_text(encoding="utf-8", errors="replace"), re.S)
    return unescape(found[1]) if found else ""


def report(svg: Path, docs=(), names=()) -> int:
    """Run check_diagram over a picture just drawn and print its remarks; 1 — errors, 0 — none."""
    import check_diagram   # here, not above: check_diagram imports this module
    errors, warnings = check_diagram.check(svg, docs=docs, names=names)
    for line in errors:
        print(f"✗ {svg.name}: {line}")
    for line in warnings:
        print(f"! {svg.name}: {line}")
    return 1 if errors else 0


def utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
