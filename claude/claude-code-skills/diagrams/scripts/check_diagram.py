#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Find the mistakes of a hand-written SVG diagram without a browser: markup, texts, lines, boxes, document names.

    python3 check_diagram.py <svg>… [--doc <file or folder of .md>]… [--names "A; B"] [--png <file or folder>] [--ours]

Exit 0 — no errors, 1 — there are errors, 2 — bad call. One line per error, with the element and the numbers to move it
by; lines «посмотреть глазами» are warnings and do not change the exit code. --ours passes over a picture without data-kind:
one an older plugin drew, or the project's own. Standard library only.
"""
from __future__ import annotations

import argparse
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import svgkit

Point = Tuple[float, float]
Box = Tuple[float, float, float, float]   # left, top, right, bottom
Matrix = Tuple[float, float, float, float, float, float]

ALLOWED = {"svg", "title", "desc", "style", "defs", "marker", "g", "rect", "circle", "ellipse", "path", "line",
           "polyline", "polygon", "text", "use"}
SHAPES = {"rect", "circle", "ellipse", "path", "polygon"}
LINES = {"path", "line", "polyline"}
INHERITED = ("fill", "font-size", "font-weight", "letter-spacing", "text-anchor", "dominant-baseline", "marker-end",
             "marker-start")
NEEDS_DOC = {"person", "system", "container", "database", "external", "component", "actor", "usecase", "state"}
OUTSIDE_LABEL = {"event", "gateway", "start", "end"}   # their caption may stand outside the node
IDENTITY: Matrix = (1, 0, 0, 1, 0, 0)

CANVAS_GAP = 8      # a text keeps this far from the edge of the page
SIDE_GAP = 8        # …and from the sides of its rectangle
TOP_GAP = 4         # …and from its top and bottom
TEXT_TOUCH = 2      # two texts may share this much
LINE_GAP = 1        # a line keeps this far from a text
END_GAP = 4         # a line's end is this close to the border of its node
OWN_DEPTH = 6       # a line may go this deep into its own node
DEPTH = 2           # deeper than this is «through» or «overlaps»
SHARED = 12         # two unrelated lines may run together this long


# ---- geometry ------------------------------------------------------------------------------------------------------
def mul(a: Matrix, b: Matrix) -> Matrix:
    return (a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1], a[0] * b[2] + a[2] * b[3],
            a[1] * b[2] + a[3] * b[3], a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5])


def move(m: Matrix, points: Sequence[Point]) -> List[Point]:
    return [(m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]) for x, y in points]


def numbers(s: str) -> List[float]:
    return [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", s or "")]


def number(s: Optional[str], default: float = 0.0) -> float:
    found = numbers(s or "")
    return found[0] if found else default


def transform(s: str) -> Optional[Matrix]:
    """The matrix of a transform attribute; None — something else than translate, scale, rotate, matrix."""
    out = IDENTITY
    if re.sub(r"(translate|scale|rotate|matrix)\s*\([^)]*\)|[\s,]", "", s or ""):
        return None
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s or ""):
        v = numbers(args)
        if not v or (name == "matrix" and len(v) != 6):
            return None
        if name == "translate":
            m = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            m = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            c, s_ = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            cx, cy = v[1:3] if len(v) == 3 else (0, 0)
            m = (c, s_, -s_, c, cx - c * cx + s_ * cy, cy - s_ * cx - c * cy)
        else:
            m = tuple(v)
        out = mul(out, m)
    return out


def bezier(points: Sequence[Point]) -> List[Point]:
    """A Bezier curve of any degree as points about 3 apart (without its first point)."""
    steps = max(4, int(sum(math.dist(a, b) for a, b in zip(points, points[1:])) / 3))
    out = []
    for i in range(1, steps + 1):
        t, level = i / steps, list(points)
        while len(level) > 1:
            level = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(level, level[1:])]
        out.append(level[0])
    return out


def arc(p: Point, rx: float, ry: float, turn: float, large: int, sweep: int, q: Point) -> List[Point]:
    """An elliptic arc of a path as points (SVG 1.1, F.6), without its first point."""
    rx, ry = abs(rx), abs(ry)
    if not rx or not ry or p == q:
        return [q]
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    dx, dy = (p[0] - q[0]) / 2, (p[1] - q[1]) / 2
    x, y = c * dx + s * dy, -s * dx + c * dy
    grow = max(1.0, math.sqrt((x / rx) ** 2 + (y / ry) ** 2))
    rx, ry = rx * grow, ry * grow
    den = (rx * y) ** 2 + (ry * x) ** 2
    k = math.sqrt(max(0.0, (rx * ry) ** 2 - den) / den) if den else 0.0
    k = -k if large == sweep else k
    cx, cy = k * rx * y / ry, -k * ry * x / rx
    start = math.atan2((y - cy) / ry, (x - cx) / rx)
    span = math.atan2((-y - cy) / ry, (-x - cx) / rx) - start
    if sweep and span < 0:
        span += 2 * math.pi
    if not sweep and span > 0:
        span -= 2 * math.pi
    ox, oy = c * cx - s * cy + (p[0] + q[0]) / 2, s * cx + c * cy + (p[1] + q[1]) / 2
    steps = max(4, int(abs(span) * max(rx, ry) / 3))
    out = []
    for i in range(1, steps):
        a = start + span * i / steps
        out.append((ox + c * rx * math.cos(a) - s * ry * math.sin(a), oy + s * rx * math.cos(a) + c * ry * math.sin(a)))
    return out + [q]


def path_points(d: str) -> List[List[Point]]:
    """The subpaths of a path as lists of points; curves become short straight pieces."""
    pos = 0
    number_re = re.compile(r"[\s,]*([-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?)")
    flag_re = re.compile(r"[\s,]*([01])")

    def read(rx=number_re) -> Optional[float]:
        nonlocal pos
        m = rx.match(d, pos)
        if not m:
            return None
        pos = m.end()
        return float(m[1])

    out: List[List[Point]] = []
    cur = start = (0.0, 0.0)
    command, last_control, last_kind = "", None, ""
    while True:
        m = re.compile(r"[\s,]*([MmLlHhVvCcSsQqTtAaZz])").match(d, pos)
        if m:
            command, pos = m[1], m.end()
        elif not command or command in "Zz" or not number_re.match(d, pos):
            break
        up, rel = command.upper(), command.islower()
        if up == "Z":
            if out and out[-1]:
                out[-1].append(start)
            cur, last_kind = start, ""
            continue
        need = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}[up]
        args = [read(flag_re if up == "A" and i in (3, 4) else number_re) for i in range(need)]
        if any(a is None for a in args):
            break
        base = cur if rel else (0.0, 0.0)
        if up in "HV":
            end = (args[0] + base[0], cur[1]) if up == "H" else (cur[0], args[0] + base[1])
        else:
            end = (args[-2] + base[0], args[-1] + base[1])
        if up == "M":
            out.append([end])
            start, command = end, "l" if rel else "L"
        else:
            if not out or cur != out[-1][-1]:
                out.append([cur])
            if up in "LHV":
                out[-1].append(end)
            elif up == "A":
                out[-1] += arc(cur, args[0], args[1], args[2], int(args[3]), int(args[4]), end)
            else:
                pairs = [(args[i] + base[0], args[i + 1] + base[1]) for i in range(0, len(args), 2)]
                if up in "ST":
                    same = last_control and last_kind == ("C" if up == "S" else "Q")
                    mirror = (2 * cur[0] - last_control[0], 2 * cur[1] - last_control[1]) if same else cur
                    pairs = [mirror] + pairs
                out[-1] += bezier([cur] + pairs)
                last_control, last_kind = pairs[-2], "C" if up in "CS" else "Q"
        if up not in "CSQT":
            last_kind = ""
        cur = end
    return out


def outline(tag: str, a: Dict[str, str]) -> List[List[Point]]:
    """The points of a shape in its own coordinates."""
    if tag == "path":
        return path_points(a.get("d", ""))
    if tag in ("polygon", "polyline"):
        v = numbers(a.get("points", ""))
        points = list(zip(v[::2], v[1::2]))
        return [points + points[:1] if tag == "polygon" else points]
    if tag == "line":
        return [[(number(a.get("x1")), number(a.get("y1"))), (number(a.get("x2")), number(a.get("y2")))]]
    if tag == "rect":
        x, y, w, h = (number(a.get(k)) for k in ("x", "y", "width", "height"))
        r = min(number(a.get("rx", a.get("ry"))), w / 2, h / 2)
        if r <= 0:
            return [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)]]
        out = []
        for cx, cy, first in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90),
                              (x + r, y + r, 180)):
            angles = [math.radians(first + 90 * i / 8) for i in range(9)]
            out += [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in angles]
        return [out]
    cx, cy = number(a.get("cx")), number(a.get("cy"))
    rx = number(a.get("r")) if tag == "circle" else number(a.get("rx"))
    ry = rx if tag == "circle" else number(a.get("ry"))
    return [[(cx + rx * math.cos(i * math.pi / 60), cy + ry * math.sin(i * math.pi / 60)) for i in range(120)]]


def area(poly: Sequence[Point]) -> float:
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, list(poly[1:]) + list(poly[:1])))) / 2


def bbox(points: Sequence[Point]) -> Box:
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def edges(poly: Sequence[Point]):
    return zip(poly, list(poly[1:]) + [poly[0]])


def inside(p: Point, poly: Sequence[Point]) -> bool:
    hit = False
    for (ax, ay), (bx, by) in edges(poly):
        if (ay > p[1]) != (by > p[1]) and p[0] < ax + (p[1] - ay) / (by - ay) * (bx - ax):
            hit = not hit
    return hit


def nearest(p: Point, poly: Sequence[Point]) -> Tuple[float, Point]:
    """The distance from a point to a border and the closest point of that border."""
    best, at = math.inf, p
    for a, b in edges(poly):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length)) if length else 0.0
        q = (a[0] + t * dx, a[1] + t * dy)
        d = math.dist(p, q)
        if d < best:
            best, at = d, q
    return best, at


def dense(points: Sequence[Point], step: float) -> List[Point]:
    """The points of a polyline plus points every `step` between them."""
    out = list(points[:1])
    for a, b in zip(points, points[1:]):
        n = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return out


def segment_in_box(a: Point, b: Point, box: Box) -> Optional[Point]:
    """A point of the segment inside the box, else None (Liang–Barsky)."""
    lo, hi = 0.0, 1.0
    for start, delta, low, high in ((a[0], b[0] - a[0], box[0], box[2]), (a[1], b[1] - a[1], box[1], box[3])):
        if not delta:
            if not low < start < high:
                return None
            continue
        t1, t2 = sorted(((low - start) / delta, (high - start) / delta))
        lo, hi = max(lo, t1), min(hi, t2)
    if lo >= hi:
        return None
    t = (lo + hi) / 2
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def crossing(a: Point, b: Point, c: Point, d: Point) -> Optional[Point]:
    den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
    if abs(den) < 1e-9:
        return None
    t = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
    u = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
    return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])) if 0 < t < 1 and 0 < u < 1 else None


def together(a: Point, b: Point, c: Point, d: Point) -> float:
    """How long two segments run along each other."""
    length, other = math.dist(a, b), math.dist(c, d)
    if not length or not other:
        return 0.0
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    if abs(ux * (d[1] - c[1]) - uy * (d[0] - c[0])) / other > 0.05:
        return 0.0
    if any(abs(ux * (p[1] - a[1]) - uy * (p[0] - a[0])) > 2.5 for p in (c, d)):
        return 0.0
    s, e = sorted(ux * (p[0] - a[0]) + uy * (p[1] - a[1]) for p in (c, d))
    return max(0.0, min(e, length) - max(s, 0.0))


def overlap(a: Box, b: Box) -> Tuple[float, float]:
    return min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])


def n(v: float) -> str:
    return str(int(math.floor(v + 0.5)))


def span(box: Box) -> str:
    return f"x {n(box[0])}–{n(box[2])}, y {n(box[1])}–{n(box[3])}"


def apart(a: Box, b: Box) -> str:
    """The shortest way to move box a off box b."""
    ways = (("влево", a[2] - b[0]), ("вправо", b[2] - a[0]), ("вверх", a[3] - b[1]), ("вниз", b[3] - a[1]))
    way, by = min(ways, key=lambda w: w[1])
    return f"сдвинуть {way} на {n(by + 1)}"


def quote(s: str) -> str:
    return f"«{s if len(s) <= 50 else s[:49] + '…'}»"


# ---- reading the picture -------------------------------------------------------------------------------------------
class Shape:
    def __init__(self, tag: str, points: List[Point]):
        self.points = points[:-1] if len(points) > 1 and math.dist(points[0], points[-1]) < 0.01 else points
        self.box = bbox(self.points)
        area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in edges(self.points))) / 2
        full = (self.box[2] - self.box[0]) * (self.box[3] - self.box[1])
        self.kind = "ellipse" if tag in ("circle", "ellipse") else "rect" if area >= 0.9 * full else "poly"

    def depth(self, p: Point) -> float:
        """How deep inside the point is; negative — how far outside."""
        d = nearest(p, self.points)[0]
        return d if inside(p, self.points) else -d


class Item:
    """A node or a group: its border and the lines of text written inside its <g>."""
    def __init__(self, ident: str, kind: str, doc: Optional[str]):
        self.id, self.type, self.doc = ident, kind, doc
        self.shape: Optional[Shape] = None
        self.texts: List[str] = []


class Text:
    def __init__(self, line: str, box: Box, size: float, node: Optional[Item], groups: List[Item]):
        self.line, self.box, self.size, self.node, self.groups = line, box, size, node, groups


class Link:
    def __init__(self, parts: List[List[Point]], a: Optional[str], b: Optional[str], message: bool, start: bool,
                 end: bool):
        self.parts, self.a, self.b, self.message, self.start, self.end = parts, a, b, message, start, end
        self.name = f"«{a}» → «{b}»"

    def segments(self):
        for part in self.parts:
            yield from zip(part, part[1:])


class Picture:
    def __init__(self):
        self.errors: List[str] = []
        self.kind = ""
        self.view: Optional[Box] = None
        self.nodes: List[Item] = []
        self.groups: List[Item] = []
        self.texts: List[Text] = []
        self.links: List[Link] = []


def declarations(s: str) -> Dict[str, str]:
    out = {}
    for part in (s or "").split(";"):
        if ":" in part:
            key, value = part.split(":", 1)
            out[key.strip().lower()] = value.replace("!important", "").strip()
    return out


def stylesheet(root: ET.Element, errors: List[str]) -> Dict[str, Dict[str, str]]:
    rules: Dict[str, Dict[str, str]] = {}
    for el in root.iter():
        if el.tag.split("}")[-1] != "style":
            continue
        css = re.sub(r"/\*.*?\*/", "", el.text or "", flags=re.S)
        if "@import" in css:
            errors.append("внешняя ссылка: @import в <style>")
        for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            for selector in selectors.split(","):
                selector = selector.strip()
                if selector != "text" and not re.fullmatch(r"\.[\w-]+", selector):
                    errors.append(f"в <style> правило {quote(selector)}: можно только text{{…}} и .класс{{…}}")
                rules.setdefault(selector, {}).update(declarations(body))
    return rules


def colour(value: str) -> str:
    """A colour as #RRGGBB (without transparency) or the word it is, upper case."""
    v = value.strip().upper()
    v = {"WHITE": "#FFFFFF", "TRANSPARENT": "NONE", "INHERIT": "NONE", "CONTEXT-STROKE": "NONE",
         "CONTEXT-FILL": "NONE"}.get(v, v)
    if v.startswith("RGB"):
        parts = numbers(v)[:3]
        if len(parts) == 3:
            return "#" + "".join(f"{round(p * 2.55 if '%' in v else p):02X}" for p in parts)
    if re.fullmatch(r"#[0-9A-F]{3,4}", v):
        return "#" + "".join(c * 2 for c in v[1:4])
    if re.fullmatch(r"#[0-9A-F]{8}", v):
        return v[:7]
    return v


PALETTE = {colour(c) for c in svgkit.PALETTE}


def check_values(where: str, values: Dict[str, str], bad: Dict[str, int], errors: List[str]) -> None:
    """Colours and links in one set of attributes or CSS declarations."""
    for key, value in values.items():
        if key == "href" and not value.startswith("#"):
            errors.append(f"внешняя ссылка в <{where}>: {quote(value)} — можно только #id")
        for target in re.findall(r"url\(\s*['\"]?([^)'\"]*)", value):
            if not target.startswith("#"):
                errors.append(f"внешняя ссылка в <{where}>: url({target[:40]}) — можно только url(#id)")
        if key in ("fill", "stroke", "color", "stop-color") and not value.startswith("url("):
            if colour(value) not in PALETTE:
                bad[value] = bad.get(value, 0) + 1


def read(path: Path) -> Picture:
    pic = Picture()
    try:
        root = ET.fromstring(path.read_bytes())
    except (ET.ParseError, ValueError, LookupError) as e:
        pic.errors.append(f"не читается XML: {e}")
        return pic
    errors = pic.errors
    rules = stylesheet(root, errors)
    bad: Dict[str, int] = {}
    black: Dict[str, int] = {}   # elements the browser paints black: nobody said their fill
    for selector, values in rules.items():
        check_values("style", values, bad, errors)
    ids = {el.get("id") for el in root.iter() if el.get("id")}
    seen: Dict[str, int] = {}
    tags = set()

    def walk(el: ET.Element, m: Matrix, style: Dict[str, str], node: Optional[Item], groups: List[Item],
             hidden: bool) -> None:
        tag = el.tag.split("}")[-1]
        tags.add(tag)
        a = {k.split("}")[-1]: v for k, v in el.attrib.items()}
        if tag not in ALLOWED:
            errors.append(f"запрещённый элемент <{tag}>")
            return
        inline = declarations(a.get("style", ""))
        check_values(tag, a, bad, errors)
        check_values(tag, inline, bad, errors)
        if tag == "use" and a.get("href", "").startswith("#") and a["href"][1:] not in ids:
            errors.append(f"<use> ссылается на {a['href']}, а такого id нет")
        own = dict(a)
        if tag == "text":
            own.update(rules.get("text", {}))
        for cls in a.get("class", "").split():
            own.update(rules.get("." + cls, {}))
        own.update(inline)
        style = dict(style)
        style.update({k: own[k] for k in INHERITED if k in own and own[k] != "inherit"})
        if "marker" in own:
            style["marker-end"] = style["marker-start"] = own["marker"]
        if "transform" in a:
            t = transform(a["transform"])
            if t is None:
                errors.append(f"transform {quote(a['transform'])}: можно только translate, scale, rotate, matrix")
            else:
                m = mul(m, t)
        hidden = hidden or tag in ("defs", "marker", "title", "desc", "style")
        if tag == "g" and not hidden:
            for key, found, default in (("data-node", pic.nodes, ""), ("data-group", pic.groups, "group")):
                if key in a:
                    box = Item(a[key], a.get("data-type", default), a.get("data-doc"))
                    found.append(box)
                    seen[box.id] = seen.get(box.id, 0) + 1
                    if key == "data-node":
                        node = box
                    else:
                        groups = groups + [box]
        if not hidden and "fill" not in style and (
                tag == "text" or tag in SHAPES | LINES and any(area(p) > 1 for p in outline(tag, a))):
            black[tag] = black.get(tag, 0) + 1
        if not hidden:
            holder = node if node is not None else groups[-1] if groups else None
            if tag in SHAPES and holder is not None and holder.shape is None:
                parts = [move(m, p) for p in outline(tag, a) if p]
                if parts:
                    biggest = max(parts, key=lambda p: (bbox(p)[2] - bbox(p)[0]) * (bbox(p)[3] - bbox(p)[1]))
                    holder.shape = Shape(tag, biggest)
            if tag in LINES:
                add_link(tag, a, style, m)
            if tag == "text":
                add_text(el, a, style, m, node, groups)
                return
        for child in el:
            walk(child, m, style, node, groups, hidden)

    def add_link(tag: str, a: Dict[str, str], style: Dict[str, str], m: Matrix) -> None:
        start, end = (style.get(k, "none") != "none" for k in ("marker-start", "marker-end"))
        source, target = a.get("data-from"), a.get("data-to")
        message = "data-message" in a
        if message:
            source, _, target = a["data-message"].partition(">")
        if source is None and target is None and not (start or end):
            return
        parts = [move(m, p) for p in outline(tag, a) if len(p) > 1]
        if not parts:
            if source is not None or target is not None:
                errors.append(f"линия «{source}» → «{target}» не читается: проверить её d или points")
            return
        if not message and (source is None or target is None):
            first, last = parts[0][0], parts[-1][-1]
            what = "линия со стрелкой без data-from/data-to" if source is None and target is None else (
                f"у линии нет {'data-from' if source is None else 'data-to'}")
            errors.append(f"{what}: от x={n(first[0])}, y={n(first[1])} до x={n(last[0])}, y={n(last[1])}")
            return
        pic.links.append(Link(parts, source, target, message, start, end))

    def add_text(el: ET.Element, a: Dict[str, str], style: Dict[str, str], m: Matrix, node: Optional[Item],
                 groups: List[Item]) -> None:
        for child in el:
            errors.append(f"запрещённый элемент <{child.tag.split('}')[-1]}> внутри <text>")
        line = " ".join("".join(el.itertext()).split())
        if not line:
            return
        size = number(style.get("font-size"), 16)
        if style.get("font-size", "").endswith("em"):
            size *= 16
        weight = style.get("font-weight", "400")
        weight = {"bold": 700, "bolder": 700, "normal": 400, "lighter": 300}.get(weight, int(number(weight, 400)))
        w = svgkit.width(line, size, weight, number(style.get("letter-spacing")))
        x = number(a.get("x")) + number(a.get("dx"))
        y = number(a.get("y")) + number(a.get("dy"))
        x -= {"middle": w / 2, "end": w}.get(style.get("text-anchor", ""), 0)
        rise = {"middle": 0.5, "central": 0.5, "hanging": 0.0}.get(style.get("dominant-baseline", ""), 0.76)
        corners = [(x, y - rise * size), (x + w, y - rise * size), (x + w, y - rise * size + size),
                   (x, y - rise * size + size)]
        scale = math.sqrt(abs(m[0] * m[3] - m[1] * m[2]))
        pic.texts.append(Text(line, bbox(move(m, corners)), size * scale, node, groups))
        for holder in ([node] if node is not None else groups[-1:]):
            holder.texts.append(line)

    if root.tag.split("}")[-1] != "svg":
        errors.append("не читается XML: корневой элемент не <svg>")
        return pic
    walk(root, IDENTITY, {}, None, [], False)
    view = numbers(root.get("viewBox", ""))
    if len(view) == 4:
        pic.view = (view[0], view[1], view[0] + view[2], view[1] + view[3])
    else:
        errors.append("у <svg> нет viewBox")
    for tag in ("title", "desc"):
        if tag not in tags:
            errors.append(f"нет <{tag}>")
    check_kind(path, root.get("data-kind", ""), pic)
    for ident, times in seen.items():
        if times > 1:
            errors.append(f"data-node/data-group «{ident}» повторяется {times} раза")
    for node in pic.nodes:
        if node.shape is None:
            errors.append(f"у узла «{node.id}» нет фигуры-границы (rect, circle, ellipse, path, polygon)")
        if not node.type:
            errors.append(f"у узла «{node.id}» нет data-type")
    for link in pic.links:
        for key, ident in (("data-from", link.a), ("data-to", link.b)):
            if not link.message and ident not in seen:
                errors.append(f"линия {link.name}: {key}=«{ident}» — такого узла или группы нет")
    least = 11 if pic.kind == "er" else 14
    for t in pic.texts:
        if t.size < least - 0.05:
            errors.append(f"текст {quote(t.line)}: шрифт {t.size:g}, меньше {least}")
    for tag, times in black.items():
        errors.append(f"у <{tag}> не задан fill (раз: {times}) — браузер зальёт чёрным; у линии нужен fill=\"none\"")
    for value, times in bad.items():
        errors.append(f"цвет {value} не из палитры (раз: {times})")
    return pic


def check_kind(path: Path, kind: str, pic: Picture) -> None:
    m = re.fullmatch(r"(context|containers|modules|infrastructure|use-cases)\.svg|(use-cases|process|states)-.*\.svg|"
                     r"(er)(-.*)?\.svg", path.name)
    expected = next(filter(None, m.groups()[:3]), "") if m else ""
    if not expected and path.with_suffix(".steps").is_file():
        expected = "sequence"
    pic.kind = expected or kind
    if not kind:
        pic.errors.append("у <svg> нет data-kind")
    elif expected and kind != expected:
        pic.errors.append(f"data-kind=«{kind}», а по имени файла должен быть «{expected}»")


# ---- geometry checks -----------------------------------------------------------------------------------------------
def check_texts(pic: Picture, errors: List[str]) -> None:
    nodes = [x for x in pic.nodes if x.shape]
    for i, t in enumerate(pic.texts):
        name = f"текст {quote(t.line)}"
        left, top, right, bottom = t.box
        if pic.view:
            v = pic.view
            for way, by in (("слева", v[0] + CANVAS_GAP - left), ("сверху", v[1] + CANVAS_GAP - top),
                            ("справа", right - v[2] + CANVAS_GAP), ("снизу", bottom - v[3] + CANVAS_GAP)):
                if by > 0.5:
                    errors.append(f"{name} за краем холста {way}: нужно убрать внутрь на {n(by)}")
        if t.node is not None and t.node.shape:
            check_fit(t, t.node, errors)
        if t.node is None:
            for node in nodes:
                dx, dy = overlap(t.box, node.shape.box)
                if dx > 1 and dy > 1 and covers(node.shape, (left + 1, top + 1, right - 1, bottom - 1)):
                    errors.append(f"свободный {name} лёг на узел «{node.id}» ({span(node.shape.box)}): "
                                  f"{apart(t.box, node.shape.box)}")
            for group in pic.groups:
                if group in t.groups or not group.shape:
                    continue
                inner = (left + 1, top + 1, right - 1, bottom - 1)
                for a, b in edges(group.shape.points):
                    if segment_in_box(a, b, inner):
                        errors.append(f"свободный {name} ({span(t.box)}) пересекает границу группы «{group.id}» "
                                      f"({span(group.shape.box)}): убрать целиком внутрь или наружу")
                        break
        for u in pic.texts[i + 1:]:
            dx, dy = overlap(t.box, u.box)
            if dx > TEXT_TOUCH and dy > TEXT_TOUCH:
                errors.append(f"тексты {quote(t.line)} и {quote(u.line)} налезают на {n(dx)}×{n(dy)}: "
                              f"второй {apart(u.box, t.box)}")


def covers(shape: Shape, box: Box) -> bool:
    """Does the shape share any area with the box."""
    corners = [(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])]
    return (any(inside(c, shape.points) for c in corners)
            or any(box[0] < x < box[2] and box[1] < y < box[3] for x, y in shape.points)
            or any(segment_in_box(a, b, box) for a, b in edges(shape.points)))


def check_fit(t: Text, node: Item, errors: List[str]) -> None:
    """A node's own text stays inside its border."""
    shape = node.shape
    left, top, right, bottom = t.box
    x0, y0, x1, y1 = shape.box
    over: Dict[str, float] = {}
    note = ""
    if shape.kind == "rect":
        over = {"влево": x0 + SIDE_GAP - left, "вправо": right - (x1 - SIDE_GAP),
                "вверх": y0 + TOP_GAP - top, "вниз": bottom - (y1 - TOP_GAP)}
        room = x1 - x0 - 2 * SIDE_GAP
        if right - left > room + 0.5:
            note = f"; строка шириной {n(right - left)}, а места {n(room)} — перенести или расширить узел"
    else:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for x, y in ((left, top), (right, top), (right, bottom), (left, bottom)):
            if shape.depth((x, y)) >= -1:
                continue
            # the widest part of the border at this height
            cuts = [a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) for a, b in edges(shape.points)
                    if (a[1] > y) != (b[1] > y)]
            if cuts:
                way = "вправо" if x > cx else "влево"
                over[way] = max(over.get(way, 0), x - max(cuts) if x > cx else min(cuts) - x)
            else:
                way = "вниз" if y > cy else "вверх"
                over[way] = max(over.get(way, 0), y - y1 if y > cy else y0 - y)
    found = [f"{way} на {n(by)}" for way, by in over.items() if by > 0.5]
    if found:
        errors.append(f"текст {quote(t.line)} вылез из «{node.id}» {', '.join(found)}{note}")


def check_links(pic: Picture, errors: List[str], warnings: List[str]) -> None:
    by_id = {x.id: x for x in pic.groups + pic.nodes if x.shape}
    for link in pic.links:
        ends = () if link.message else (link.a, link.b)
        loose = check_ends(link, by_id, errors) if not link.message else set()
        samples = [p for part in link.parts for p in dense(part, 2)]
        crossed = []
        for node in pic.nodes:
            if not node.shape or node.id in loose:
                continue
            own = node.id in ends
            if own and node.type == "actor":
                continue
            x0, y0, x1, y1 = node.shape.box
            deep = max((nearest(p, node.shape.points)[0] for p in samples
                        if x0 < p[0] < x1 and y0 < p[1] < y1 and inside(p, node.shape.points)), default=0)
            if deep > (OWN_DEPTH if own else DEPTH):
                crossed.append(node)
                how = f"заходит внутрь своего узла «{node.id}»" if own else f"проходит через узел «{node.id}»"
                errors.append(f"линия {link.name} {how} на {n(deep)} (узел занимает {span(node.shape.box)})")
        for t in pic.texts:
            if t.node is not None and t.node in crossed:
                continue
            grown = (t.box[0] - LINE_GAP, t.box[1] - LINE_GAP, t.box[2] + LINE_GAP, t.box[3] + LINE_GAP)
            for a, b in link.segments():
                at = segment_in_box(a, b, grown)
                if at:
                    errors.append(f"линия {link.name} идёт через текст {quote(t.line)} у x={n(at[0])}, y={n(at[1])} "
                                  f"(текст занимает {span(t.box)})")
                    break
    for i, one in enumerate(pic.links):
        for two in pic.links[i + 1:]:
            if one.a != two.a and one.b != two.b:
                shared = sum(together(a, b, c, d) for a, b in one.segments() for c, d in two.segments())
                if shared > SHARED:
                    errors.append(f"линии {one.name} и {two.name} идут одна по другой на {n(shared)}: развести")
            tips = [p for link in (one, two) for p in (link.parts[0][0], link.parts[-1][-1])]
            at = next((p for a, b in one.segments() for c, d in two.segments()
                       for p in [crossing(a, b, c, d)] if p and all(math.dist(p, t) > 3 for t in tips)
                       and not together(a, b, c, d)), None)
            if at:
                warnings.append(f"линии {one.name} и {two.name} пересекаются у x={n(at[0])}, y={n(at[1])}")


def check_ends(link: Link, by_id: Dict[str, Item], errors: List[str]) -> set:
    """Both ends of a line lie on the borders of its nodes; returns the nodes whose end does not.

    An actor's border is invisible: its lines start at the figure's hand, anywhere inside it.
    """
    first, last = link.parts[0][0], link.parts[-1][-1]
    a, b = by_id.get(link.a), by_id.get(link.b)

    def touches(p: Point, box: Optional[Item]) -> bool:
        return (box is None or nearest(p, box.shape.points)[0] <= END_GAP
                or box.type == "actor" and inside(p, box.shape.points))

    if touches(first, a) and touches(last, b):
        return set()
    if a is not b and touches(first, b) and touches(last, a):
        if link.start != link.end:
            errors.append(f"линия {link.name} нарисована наоборот: начало должно быть у «{link.a}», "
                          f"конец — у «{link.b}», иначе стрелка смотрит не туда")
        return set()
    loose = set()
    for word, p, box in (("начало", first, a), ("конец", last, b)):
        if not touches(p, box):
            d, q = nearest(p, box.shape.points)
            where = "внутри, до границы" if inside(p, box.shape.points) else "не доходит на"
            errors.append(f"{word} линии {link.name} не на границе «{box.id}»: {where} {n(d)} — точка "
                          f"x={n(p[0])}, y={n(p[1])}, ближайшая на границе x={n(q[0])}, y={n(q[1])}")
            loose.add(box.id)
    return loose


def check_page(pic: Picture, errors: List[str]) -> None:
    """Nothing stands off the page: a browser cuts it away silently."""
    if not pic.view:
        return
    things = [(f"узел «{x.id}»", x.shape.box) for x in pic.nodes if x.shape]
    things += [(f"группа «{x.id}»", x.shape.box) for x in pic.groups if x.shape]
    for link in pic.links:
        points = [p for part in link.parts for p in part]
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        things.append((f"линия {link.name}", (min(xs), min(ys), max(xs), max(ys))))
    left, top, right, bottom = pic.view
    for name, box in things:
        for way, by in (("слева", left - box[0]), ("сверху", top - box[1]), ("справа", box[2] - right),
                        ("снизу", box[3] - bottom)):
            if by > 0.5:
                errors.append(f"{name} за краем холста {way} на {n(by)}")


def check_boxes(pic: Picture, errors: List[str]) -> None:
    nodes = [(x, dense(x.shape.points + x.shape.points[:1], 4)) for x in pic.nodes if x.shape]
    for i, (one, border) in enumerate(nodes):
        for two, other in nodes[i + 1:]:
            dx, dy = overlap(one.shape.box, two.shape.box)
            if dx <= DEPTH or dy <= DEPTH:
                continue
            centre = lambda s: ((s.box[0] + s.box[2]) / 2, (s.box[1] + s.box[3]) / 2)
            if (inside(centre(one.shape), two.shape.points) or inside(centre(two.shape), one.shape.points)
                    or any(two.shape.depth(p) > DEPTH for p in border)
                    or any(one.shape.depth(p) > DEPTH for p in other)):
                errors.append(f"узлы «{one.id}» и «{two.id}» перекрываются на {n(dx)}×{n(dy)}: "
                              f"второй {apart(two.shape.box, one.shape.box)}")
        for group in pic.groups:
            if not group.shape:
                continue
            depths = [group.shape.depth(p) for p in border]
            if max(depths) > DEPTH and min(depths) < -DEPTH:
                a, g = one.shape.box, group.shape.box
                out = [f"{way} на {n(by)}" for way, by in (("влево", g[0] - a[0]), ("вверх", g[1] - a[1]),
                                                           ("вправо", a[2] - g[2]), ("вниз", a[3] - g[3])) if by > 0]
                errors.append(f"узел «{one.id}» наполовину в группе «{group.id}»"
                              + (f": выступает {', '.join(out)}" if out else "") + f" (группа {span(g)})")


# ---- the document --------------------------------------------------------------------------------------------------
def plain(s: str) -> str:
    """A string as it is compared: no markdown marks, one kind of space, «е» for «ё»."""
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s).replace("\\|", "|")
    return " ".join(re.sub(r"[`*_]", "", s).replace("ё", "е").replace("Ё", "Е").replace("\xad", "").split())


def has(hay: str, needle: str, whole: bool = False) -> bool:
    """needle (already plain) is in hay (already plain), whatever the case of its first letter."""
    if not needle:
        return False
    first = "(?:%s|%s)" % (re.escape(needle[0].lower()), re.escape(needle[0].upper()))
    pattern = first + re.escape(needle[1:])
    if whole:
        pattern = r"(?<!\w)" + pattern + r"(?!\w)"
    return re.search(pattern, hay) is not None


def visible(lines: Sequence[str]) -> str:
    """The lines of a box as one string; a word broken after a hyphen is read both ways."""
    return plain(" ".join(lines)) + " \n " + plain(re.sub(r"(?<=\w)-\n", "-", "\n".join(lines)))


def section(doc: str, heading: str) -> Optional[str]:
    """The text under the first heading that starts so, up to the next heading of its level or above."""
    doc = without_code(doc)
    m = re.search(r"(?m)^(#{1,6})[ \t]+" + heading + r".*$", doc)
    if not m:
        return None
    rest = doc[m.end():]
    end = re.search(r"(?m)^#{1,%d}[ \t]" % len(m[1]), rest)
    return rest[:end.start()] if end else rest


def without_code(doc: str) -> str:
    """The document without its code blocks: a «# comment» there is not a heading."""
    return re.sub(r"(?ms)^[ \t]*(```+|~~~+).*?(?:^[ \t]*\1[ \t]*$|\Z)", "", doc)


def tables(text: str) -> List[Tuple[str, List[str], List[List[str]]]]:
    """(heading or caption above, header cells, rows) of every markdown table."""
    out, heading, caption, block = [], "", "", []
    for line in text.split("\n") + [""]:
        if line.lstrip().startswith("|"):
            block.append([c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))])
            continue
        if block:
            rows = [r for r in block[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r if c)]
            out.append((heading + "\n" + caption, block[0], rows))
            block, caption = [], ""
        if line.startswith("#"):
            heading, caption = line.lstrip("# "), ""
        elif line.strip():
            caption = line.strip().lstrip("*_> ")
    return out


def names_of(cell: str) -> List[str]:
    """The ways a table cell may be written on the picture: whole, or its main part. Empty — «нет»."""
    full = plain(cell)
    main = re.split(r"\s\(|\s[—–]\s|,\s", full)[0].strip()
    if main.lower() in ("", "нет", "-", "—", "–"):
        return []
    short = re.sub(r"^A-\d+(\.\d+)*\s+", "", main)
    return [full, main, short]


def on_picture(pic: Picture, variants: Sequence[str]) -> bool:
    shown = [visible(x.texts) for x in pic.nodes + pic.groups]
    return any(has(s, v, whole=True) for s in shown for v in variants)


def check_doc_strings(pic: Picture, doc: str, errors: List[str]) -> None:
    hay = plain(doc)
    everything = visible([t.line for t in pic.texts])
    for box in pic.nodes + pic.groups:
        is_node = box in pic.nodes
        if box.doc is None:
            if (is_node and box.type in NEEDS_DOC) or (not is_node and box.type == "lane"):
                errors.append(f"у «{box.id}» ({box.type}) нет data-doc — строки из документа")
            continue
        needle = plain(box.doc)
        if not has(hay, needle):
            errors.append(f"data-doc {quote(box.doc)} у «{box.id}»: такой строки в документе нет")
        if not has(everything if box.type in OUTSIDE_LABEL else visible(box.texts), needle):
            errors.append(f"data-doc {quote(box.doc)} у «{box.id}»: этой строки не видно в его тексте")


def check_modules(pic: Picture, doc: str, errors: List[str]) -> None:
    part = section(doc, r"2\.\s*Модули")
    table = next((t for t in tables(part or "") if any("Область" in c for c in t[1])), None)
    if not table:
        errors.append("в документе не найдено: таблица раздела «## 2. Модули…» со столбцом «Область»")
        return
    header = table[1]
    area_at = next(i for i, c in enumerate(header) if "Область" in c)
    takes_at = next((i for i, c in enumerate(header) if plain(c).startswith("Берет у")), None)
    if takes_at is None:
        errors.append("в документе не найдено: столбец «Берёт у других областей»")
    rows = {}
    for row in table[2]:
        if len(row) > area_at and names_of(row[area_at]):
            rows[names_of(row[area_at])[1]] = row[takes_at] if takes_at is not None and len(row) > takes_at else ""
    ids = {x.id for x in pic.nodes}
    for area in rows:
        if area not in ids:
            errors.append(f"в документе есть область «{area}», а узла data-node=\"{area}\" на картинке нет")
    if takes_at is None:
        return
    takes = {(a, b) for a, cell in rows.items() for b in rows
             if a != b and re.search(r"(?<![\w/.\-])" + re.escape(b) + r"(?![\w\-])", cell)}
    drawn = set()
    for link in pic.links:
        if link.a not in rows or link.b not in rows:
            continue
        both = link.start and link.end
        for a, b in [(link.a, link.b)] + ([(link.b, link.a)] if both else []):
            drawn.add((a, b))
            if (a, b) in takes:
                continue
            if (b, a) in takes and not both:
                errors.append(f"связь «{a}» → «{b}» направлена наоборот: по документу «{b}» берёт у «{a}», "
                              f"стрелка идёт от берущей области")
            else:
                errors.append(f"связи «{a}» → «{b}» в документе нет: в строке «{a}» область «{b}» не названа")
    for a, b in sorted(takes - drawn):
        reported = (b, a) in drawn and (b, a) not in takes
        if not reported and a in ids and b in ids:
            errors.append(f"нет связи «{a}» → «{b}»: по документу «{a}» берёт у «{b}»")


def check_composition(pic: Picture, doc: str, errors: List[str], warnings: List[str]) -> None:
    """context and containers: actors, external systems, stores from the architecture's section 1."""
    part = section(doc, r"1\.\s*Состав системы")
    if part is None:
        errors.append("в документе не найдено: раздел «## 1. Состав системы…»")
        return
    wanted = ["Акторы", "Внешние системы"] + (["Хранилища"] if pic.kind == "containers" else [])
    for title in wanted:
        found = [t for t in tables(part) if any(line.startswith(title) for line in t[0].split("\n"))]
        if not found and not re.search(rf"(?mi)^[#* \t]*{title}\b[^\n]*(?:\n\s*|[ \t])нет\b", part):
            errors.append(f"в документе не найдено: таблица «{title}» в разделе «Состав системы»")
        for row in found[0][2] if found else []:
            variants = names_of(row[0]) if row else []
            if variants and not on_picture(pic, variants):
                if title == "Акторы" and pic.kind == "containers":
                    warnings.append(f"актора «{variants[1]}» из документа на картинке нет")
                else:
                    errors.append(f"на картинке нет «{variants[1]}» (таблица «{title}»)")


def check_infrastructure(pic: Picture, doc: str, errors: List[str]) -> None:
    part = section(doc, r"Контейнеры")
    found = tables(part or "")
    if not found:
        errors.append("в документе не найдено: таблица раздела «## Контейнеры»")
        return
    for row in found[0][2]:
        variants = names_of(row[0]) if row else []
        if variants and not on_picture(pic, variants):
            errors.append(f"на картинке нет контейнера «{variants[1]}»")


RETIRED = re.compile(r"~~|\bdeprecated\b|[\[(]\s*(снят[аоы]?\b|удал[её]н|устарел)", re.I)
RETIRED_NOTE = re.compile(r"(\*\*)?[\[(]?(deprecated|(сценарий )?(снят[аоы]?\b|удал[её]н|устарел))", re.I)


def scenarios(docs: Sequence[str]) -> Dict[str, Tuple[str, List[str]]]:
    """UC id → (title, actor ids) of every scenario still in force."""
    found: Dict[str, Tuple[str, List[str]]] = {}
    retired = set()
    for doc in map(without_code, docs):
        for row in re.findall(r"(?m)^\|\s*~*(UC-\d+(?:\.\d+)*)~*\s*\|(.*)$", doc):
            if RETIRED.search(row[1]):
                retired.add(row[0])
        parts = re.split(r"(?m)^(#{1,6}[ \t].*)$", doc)
        for heading, body in zip(parts[1::2], parts[2::2]):
            m = re.match(r"#+\s+~*\s*(UC-\d+(?:\.\d+)*)\.?\s*(.*)", heading)
            if not m:
                continue
            first = body.strip().split("\n")[0]
            if RETIRED.search(heading) or RETIRED_NOTE.match(first):
                retired.add(m[1])
            who = re.search(r"(?m)^\|\s*\*\*Кто\*\*\s*\|(.*)$", body)
            if who:   # other documents head their parts with a UC id too — only the requirements say who
                found[m[1]] = (plain(m[2]), re.findall(r"A-\d+(?:\.\d+)*", who[1]))
    return {k: v for k, v in found.items() if k not in retired}


def actions(docs: Sequence[str]) -> Dict[str, List[str]]:
    """Role → what it can do, from the table «Кто · Что может» of the business requirements or their outline."""
    found: Dict[str, List[str]] = {}
    for doc in map(without_code, docs):
        for _, head, rows in tables(re.sub(r"(?s)<!--.*?-->", "", doc)):
            if [plain(c).lower() for c in head[:2]] != ["кто", "что может"]:
                continue
            for row in rows:
                if len(row) > 1 and plain(row[0]):
                    found.setdefault(plain(row[0]), []).extend(filter(None, map(plain, re.split(r";|<br\s*/?>", row[1]))))
    return found


def check_actions(pic: Picture, docs: Sequence[str], errors: List[str]) -> None:
    """The Use Case of the whole product, use-cases.svg: every role, everything it can do, and nothing more."""
    known = actions(docs)
    if not known:
        errors.append("в документе не найдена таблица «Кто · Что может»")
        return
    low = lambda s: s[:1].lower() + s[1:]
    said = {x.id: low(plain(x.doc or " ".join(x.texts))) for x in pic.nodes}
    kinds = {x.id: x.type for x in pic.nodes}
    here = {kind: {said[i] for i in said if kinds[i] == kind} for kind in ("actor", "usecase")}
    want = {(low(role), low(act)) for role, acts in known.items() for act in acts}
    drawn = {(said[a], said[b]) for x in pic.links for a, b in ((x.a, x.b), (x.b, x.a))
             if kinds.get(a) == "actor" and kinds.get(b) == "usecase"}
    for word, kind, names in (("роли", "actor", {low(r) for r in known}), ("действия", "usecase", {a for _, a in want})):
        errors += [f"{word} {quote(x)} из таблицы «Кто · Что может» на картинке нет" for x in sorted(names - here[kind])]
        errors += [f"{word} {quote(x)} нет в таблице «Кто · Что может»" for x in sorted(here[kind] - names)]
    errors += [f"{quote(r)} не связан с действием {quote(a)}, а в таблице это его действие" for r, a in sorted(want - drawn)
               if r in here["actor"] and a in here["usecase"]]
    errors += [f"связи {quote(r)} — {quote(a)} в таблице «Кто · Что может» нет" for r, a in sorted(drawn - want)
               if r in {low(x) for x in known}]


def check_use_cases(pic: Picture, path: Path, docs: Sequence[str], errors: List[str]) -> None:
    if path.name == "use-cases.svg":
        check_actions(pic, docs, errors)
        return
    known = scenarios(docs)
    if not known:
        errors.append("в документе не найдено: сценарии «### UC-<n>. <Название>»")
        return
    here = {x.id for x in pic.nodes}
    near = set(here)
    for other in path.parent.glob("use-cases-*.svg"):
        near.update(x.id for x in read(other).nodes)
    linked = {(x.a, x.b) for x in pic.links} | {(x.b, x.a) for x in pic.links}
    for case in (x for x in pic.nodes if x.type == "usecase"):
        if case.id not in known:
            errors.append(f"сценария «{case.id}» в документе нет, или он снят")
        elif not any(has(visible(case.texts), v) for v in {known[case.id][0], known[case.id][0].split(" (")[0]}):
            errors.append(f"у «{case.id}» другое название: в документе {quote(known[case.id][0])}")
    for actor in sorted(x.id for x in pic.nodes if x.type == "actor"):
        if not any(actor in actors for _, actors in known.values()):
            errors.append(f"актора «{actor}» нет ни в одной строке «Кто»: data-node — его номер в документе, A-<n>")
            continue
        for uc in sorted(here & set(known)):
            if (actor, uc) in linked and actor not in known[uc][1]:
                errors.append(f"связи «{actor}» — «{uc}» в документе нет: в строке «Кто» его нет")
        for uc, (title, actors) in known.items():
            if actor not in actors:
                continue
            if uc not in near:
                errors.append(f"сценария {uc} {quote(title)} актора «{actor}» нет ни на этой картинке, "
                              "ни на соседних use-cases-*.svg")
            elif uc in here and (actor, uc) not in linked:
                errors.append(f"актор «{actor}» не связан со своим сценарием «{uc}» {quote(title)}")


def check_er(pic: Picture, path: Path, texts: Sequence[str], errors: List[str]) -> None:
    """The common picture holds every table of the schema; a group's picture is a part by design."""
    if path.stem != "er":
        return
    import er  # noqa: PLC0415 — it draws through svgkit, which calls this module
    known, _, _ = er.read_schema("\n\n".join(texts))
    here = {x.id for x in pic.nodes}
    errors += [f"таблицы «{name}» из документа на картинке нет" for name in known if name not in here]


def doc_texts(docs: Sequence[object]) -> List[str]:
    files: List[Path] = []
    for d in map(Path, map(str, docs)):
        files += sorted(d.rglob("*.md")) if d.is_dir() else [d]
    return [f.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n") for f in files]


# ---- the program ---------------------------------------------------------------------------------------------------
def check(svg_path: object, docs: Sequence[object] = (), names: Sequence[str] = ()) -> Tuple[List[str], List[str]]:
    """(errors, warnings) of one picture; docs — files or folders of .md the picture is drawn from."""
    path = Path(str(svg_path))
    pic = read(path)
    errors, warnings = list(pic.errors), []
    check_texts(pic, errors)
    check_links(pic, errors, warnings)
    check_page(pic, errors)
    check_boxes(pic, errors)
    texts = doc_texts(docs)
    if docs:
        doc = "\n\n".join(texts)
        check_doc_strings(pic, doc, errors)
        if pic.kind == "modules":
            check_modules(pic, doc, errors)
        elif pic.kind in ("context", "containers"):
            check_composition(pic, doc, errors, warnings)
        elif pic.kind == "infrastructure":
            check_infrastructure(pic, doc, errors)
        elif pic.kind == "use-cases":
            check_use_cases(pic, path, texts, errors)
        elif pic.kind == "er":
            check_er(pic, path, texts, errors)
    everything = [visible(x.texts) for x in pic.nodes + pic.groups] + [visible([t.line for t in pic.texts])]
    for name in filter(None, map(plain, names)):
        if not any(has(s, name, whole=True) for s in everything):
            errors.append(f"на картинке нет обязательного названия «{name}»")
    return list(dict.fromkeys(errors)), list(dict.fromkeys(warnings))


def main(argv: Optional[Sequence[str]] = None) -> int:
    svgkit.utf8_output()
    parser = argparse.ArgumentParser(description="Проверка SVG-схемы без браузера.")
    parser.add_argument("svg", nargs="+", type=Path)
    parser.add_argument("--doc", action="append", default=[], type=Path, help="файл или папка .md")
    parser.add_argument("--names", default="", help="обязательные названия через «;»")
    parser.add_argument("--png", type=Path, help="нарисовать картинку в этот файл .png или в папку")
    parser.add_argument("--ours", action="store_true", help="картинки без data-kind (не этого навыка) не проверять")
    args = parser.parse_args(argv)
    missing = [p for p in args.svg if not p.is_file()] + [p for p in args.doc if not p.exists()]
    if missing:
        print("нет такого файла: " + ", ".join(map(str, missing)), file=sys.stderr)
        return 2
    one_file = args.png is not None and args.png.suffix.lower() == ".png"
    if one_file and len(args.svg) > 1:
        print("--png с несколькими схемами — это папка, а не один файл", file=sys.stderr)
        return 2
    total = looks = checked = 0
    for svg in args.svg:
        if args.ours and not re.search(r"<svg\b[^>]*\bdata-kind=", svg.read_text(encoding="utf-8", errors="replace")):
            print(f"{svg.name}: нарисована не этим навыком, не проверялась")
            continue
        checked += 1
        errors, warnings = check(svg, args.doc, args.names.split(";"))
        total, looks = total + len(errors), looks + len(warnings)
        for line in errors:
            print(f"{svg.name}: {line}")
        for line in warnings:
            print(f"{svg.name}: посмотреть глазами: {line}")
        if args.png is not None:
            png = args.png if one_file else args.png / f"{svg.stem}.png"
            why = svgkit.shoot(svg, png)
            print(f"{svg.name}: картинку глазами не смотрели: {why}" if why else f"{svg.name}: картинка {png}")
    print(f"Итог: схем {checked}, ошибок {total}, посмотреть глазами {looks}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
