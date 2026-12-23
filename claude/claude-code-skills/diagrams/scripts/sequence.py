# -*- coding: utf-8 -*-
"""Draws a sequence diagram from a list of steps; every coordinate is computed here.

    python3 sequence.py <file.steps>… [--project "<name>"]              # writes <file>.svg beside each
    python3 sequence.py --from-puml <file.puml>… [--project "<name>"]   # writes <file>.steps and <file>.svg beside each

Without --project the name is taken from the picture that already stands there. Exit 1 — a file that cannot be read
(nothing is written for it) or errors of check_diagram.py on a written picture. Standard library only.

The language of .steps: `title …`; `participant|actor|database "<name>" as <id>` or `participant <id>`;
`a -> b : text`, `a --> b : text`; `alt|opt|loop|par|group|break … else … end`;
`note left of|right of|over a[, b…] : text`, or without the text, the lines and `end note`. Empty lines and lines that
start with `'` are skipped; `\\n` in a text breaks the line.
"""
from __future__ import annotations

import argparse
import re
import sys
from html import escape
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgkit  # noqa: E402
from svgkit import KIND, num, text, width, wrap  # noqa: E402

NAME = r"[\w.]+"
FRAMES = ("alt", "opt", "loop", "par", "group", "break")
DECL = re.compile(rf'^(participant|actor|database)\s+(?:"([^"]*)"\s+as\s+({NAME})|({NAME}))$')
MESSAGE = re.compile(rf"^({NAME})\s*(-->|->)\s*({NAME})\s*(?::\s*(.*))?$")
NOTE = re.compile(rf"^note\s+(left of|right of|over)\s+({NAME}(?:\s*,\s*{NAME})*)\s*(?::\s*(.*))?$")
OPEN = re.compile(rf"^({'|'.join(FRAMES)})(?:\s+(.*))?$")

FS, NAME_SIZE, NOTE_SIZE, GUARD = 15.5, 17, 14.5, 14.5
LABEL_CAP = 300                       # a message label longer than this is wrapped rather than the lifelines spread


def breaks(line: str) -> str:
    return line.replace("\\n", "\n").strip()


def parse(source: str):
    """(title, participants, items, errors): items — messages, notes and frames with their branches."""
    title, people, errors, unknown = "", {}, [], []
    root: list = []
    stack: list = []                  # open frames: (frame, line number)
    items = root
    note = None                       # a note of several lines: (item, line number, lines)
    for number, raw in enumerate(source.lstrip("\ufeff").split("\n"), 1):
        line = raw.strip()
        if note:
            if line == "end note":
                note[0]["text"] = "\n".join(breaks(s) for s in note[2]).strip("\n")
                note = None
            else:
                note[2].append(line)
            continue
        if not line or line.startswith("'"):
            continue
        decl, message, noted, opened = DECL.match(line), MESSAGE.match(line), NOTE.match(line), OPEN.match(line)
        names: list = []
        if line.startswith("title "):
            title = " ".join(breaks(line[6:]).split())
        elif decl:
            kind, shown, alias = decl[1], decl[2], decl[3] or decl[4]
            if alias in people:
                errors.append(f"строка {number}: участник «{alias}» объявлен второй раз")
            else:
                people[alias] = {"id": alias, "name": breaks(shown) if shown is not None else alias, "kind": kind}
        elif message:
            names = [message[1], message[3]]
            items.append({"t": "msg", "a": message[1], "b": message[3], "back": message[2] == "-->",
                          "text": breaks(message[4] or "")})
        elif noted:
            where, names = noted[1], [n.strip() for n in noted[2].split(",")]
            if where != "over" and len(names) > 1:
                errors.append(f"строка {number}: `note {where}` — про одного участника")
            item = {"t": "note", "where": where, "ids": names, "text": breaks(noted[3] or "")}
            items.append(item)
            if noted[3] is None:
                note = (item, number, [])
        elif opened:
            frame = {"t": "frame", "kind": opened[1], "branches": [(breaks(opened[2] or ""), [])]}
            items.append(frame)
            stack.append((frame, number, items))
            items = frame["branches"][0][1]
        elif re.match(r"^else(\s|$)", line):
            if not stack:
                errors.append(f"строка {number}: `else` вне рамки")
                continue
            stack[-1][0]["branches"].append((breaks(line[4:]), []))
            items = stack[-1][0]["branches"][-1][1]
        elif line == "end":
            if not stack:
                errors.append(f"строка {number}: лишний `end` — открытой рамки нет")
                continue
            items = stack.pop()[2]
        else:
            errors.append(f"строка {number}: не из языка шагов: {line}")
        unknown += [(number, n) for n in names if n not in people]
    if note:
        errors.append(f"строка {note[1]}: у заметки нет `end note`")
    for frame, number, _ in stack:
        errors.append(f"строка {number}: у рамки `{frame['kind']}` нет `end`")
    for number, name in unknown:
        why = "назван до объявления" if name in people else "не объявлен"
        errors.append(f"строка {number}: участник «{name}» {why}")
    if not people and not errors:
        errors.append("нет ни одного участника")
    errors.sort(key=lambda e: int(re.match(r"строка (\d+)", e)[1]) if e.startswith("строка ") else 0)
    return title, list(people.values()), root, errors


def walk(items):
    for item in items:
        yield item
        if item["t"] == "frame":
            for _, inner in item["branches"]:
                yield from walk(inner)


def counts(people, items):
    found = [i["t"] for i in walk(items)]
    return len(people), found.count("msg"), found.count("frame")


# ---- drawing ------------------------------------------------------------------------------------------------------

def name_lines(name: str, limit: float = 190) -> list:
    """The name on the card; a long identifier breaks before a capital or after a separator."""
    out = []
    for part in name.split("\n"):
        line = ""
        for piece in re.findall(r".+?(?:[\s_./-]+|(?<=[a-zа-яё0-9])(?=[A-ZА-ЯЁ])|$)", part):
            if line and width((line + piece).strip(), NAME_SIZE, 700) > limit:
                out.append(line.strip())
                line = piece
            else:
                line += piece
        out.append(line.strip())
    return out


def card(person: dict) -> dict:
    name, kind = person["name"], {"actor": "person", "database": "database"}.get(person["kind"], "component")
    if re.search(r"\([^)]*внешн", name, re.I):
        name = re.sub(r"\s*\([^)]*внешн[^)]*\)", "", name, flags=re.I).strip() or name
        kind = "external"
    lines = name_lines(name)
    return {"id": person["id"], "kind": kind, "lines": lines,
            "w": max(130, 56 + max(width(s, NAME_SIZE, 700) for s in lines) + 18)}


def natural(item: dict) -> float:
    """The width of a message label with no line broken for it."""
    weight = 400 if item["back"] else 600
    return max(width(s, FS, weight) for s in item["text"].split("\n")) if item["text"] else 0


def lifelines(cards: list, items: list) -> list:
    """x of every lifeline: cards do not touch, and a label has its room between the two ends."""
    index = {c["id"]: i for i, c in enumerate(cards)}
    steps = [(a["w"] + b["w"]) / 2 + 24 for a, b in zip(cards, cards[1:])]
    needs = []
    for item in walk(items):
        if item["t"] != "msg" or not item["text"]:
            continue
        i, j = sorted((index[item["a"]], index[item["b"]]))
        if i != j:
            needs.append((i, j, min(natural(item), LABEL_CAP) + 36))
        elif i < len(steps):
            needs.append((i, i + 1, min(natural(item), 290) + 74))
    for i, j, need in sorted(needs, key=lambda n: n[1] - n[0]):
        short = need - sum(steps[i:j])
        if short > 0:
            for k in range(i, j):
                steps[k] += short / (j - i)
    xs = [cards[0]["w"] / 2]
    for step in steps:
        xs.append(xs[-1] + step)
    return xs


def measure(items: list, index: dict, xs: list):
    """Lines of every text and the horizontal extent of every item; returns the extent of the whole list."""
    for item in items:
        if item["t"] == "msg":
            i, j = index[item["a"]], index[item["b"]]
            weight = 400 if item["back"] else 600
            if i == j:
                room = xs[i + 1] - xs[i] - 70 if i + 1 < len(xs) else 320
                limit = max(room, 170)
            else:
                limit = max(abs(xs[j] - xs[i]) - 24, 120)
            item["lines"] = wrap(item["text"], FS, limit, weight) if item["text"] else []
            wide = max((width(s, FS, weight) for s in item["lines"]), default=0)
            if i == j:
                item["box"] = (xs[i] - 40, max(xs[i] + 46, xs[i] + 53 + wide))
            else:
                middle = (xs[i] + xs[j]) / 2
                item["box"] = (min(min(xs[i], xs[j]) - 40, middle - wide / 2 - 6),
                               max(max(xs[i], xs[j]) + 40, middle + wide / 2 + 6))
        elif item["t"] == "note":
            at = sorted(index[n] for n in item["ids"])
            lo, hi = xs[at[0]], xs[at[-1]]
            several = at[0] != at[-1]
            item["lines"] = wrap(item["text"], NOTE_SIZE, hi - lo + 76 if several else 360)
            wide = max(width(s, NOTE_SIZE) for s in item["lines"]) + 24
            if several:
                wide = max(wide, hi - lo + 100)
                x0 = (lo + hi) / 2 - wide / 2
            elif item["where"] == "over":
                x0 = lo - wide / 2
            else:
                x0 = lo - 14 - wide if item["where"] == "left of" else lo + 14
            item["box"] = (x0, x0 + wide)
        else:
            boxes = [measure(inner, index, xs) for _, inner in item["branches"]]
            boxes = [b for b in boxes if b] or [(xs[0] - 40, xs[-1] + 40)]
            x0, x1 = min(b[0] for b in boxes) - 12, max(b[1] for b in boxes) + 12
            label = "группа" if item["kind"] == "group" else item["kind"]
            tab = width(label, 15, 700) + 30
            first = width(item["branches"][0][0], GUARD, 700) + 16 if item["branches"][0][0] else 0
            rest = max((width(g, GUARD, 700) + 16 for g, _ in item["branches"][1:] if g), default=0)
            x1 = max(x1, x0 + 110, x0 + tab + 14 + min(first, 360) + 12, x0 + 12 + min(rest, 420) + 12)
            for x in xs:              # a border does not run along a lifeline
                if abs(x0 - x) < 8:
                    x0 = x - 8
                if abs(x1 - x) < 8:
                    x1 = x + 8
            item.update(box=(x0, x1), label=label, tab=tab)
    if not items:
        return None
    return min(i["box"][0] for i in items), max(i["box"][1] for i in items)


class Sheet:
    def __init__(self, index: dict, xs: list, y: float):
        self.index, self.xs, self.y = index, xs, y
        self.frames: list = []
        self.front: list = []

    def label(self, x: float, baseline: float, line: str, fill: str, weight: int, anchor: str) -> None:
        """A text on a white backing, so a lifeline does not cross it out."""
        if not line:
            return
        wide = width(line, FS, weight) + 8
        left = x - wide / 2 if anchor == "middle" else x - 4
        self.front.append(f'<rect x="{num(left)}" y="{num(baseline - 14)}" width="{num(wide)}" height="19" '
                          'fill="#FFFFFF" opacity="0.92"/>' + text(x, baseline, line, FS, fill, weight, anchor))

    def message(self, item: dict) -> None:
        i, j = self.index[item["a"]], self.index[item["b"]]
        back, lines = item["back"], item["lines"]
        stroke, fill, weight = ("#476989", "#264668", 400) if back else ("#145FC6", "#1856AF", 600)
        look = (f'fill="none" stroke="{stroke}" stroke-width="{2 if back else 2.4}"'
                + (' stroke-dasharray="8 6"' if back else "") + f' marker-end="url(#{"a" if back else "m"})"')
        key = escape(f'{item["a"]}>{item["b"]}')
        n, x = len(lines), self.xs[i]
        if i == j:
            y = self.y + max(10, n * 10 - 7)
            right, bend = num(x + 42), num(x + 34)
            self.front.append(f'<path d="M{num(x)} {num(y)}H{bend}Q{right} {num(y)} {right} {num(y + 8)}'
                              f'V{num(y + 18)}Q{right} {num(y + 26)} {bend} {num(y + 26)}H{num(x)}" '
                              f'data-message="{key}" {look}/>')
            for k, line in enumerate(lines):
                self.label(x + 53, y + 18 - (n - 1) * 10 + k * 20, line, fill, weight, "start")
            self.y = y + max(26, n * 10 + 13) + 18
        else:
            y = self.y + (n * 20 + 6 if n else 16)
            self.front.append(f'<path d="M{num(x)} {num(y)}H{num(self.xs[j])}" data-message="{key}" {look}/>')
            for k, line in enumerate(lines):
                self.label((x + self.xs[j]) / 2, y - 9 - (n - 1 - k) * 20, line, fill, weight, "middle")
            self.y = y + 18

    def note(self, item: dict) -> None:
        x0, x1 = item["box"]
        high = len(item["lines"]) * 20 + 14
        self.y += 4
        out = [f'<rect x="{num(x0)}" y="{num(self.y)}" width="{num(x1 - x0)}" height="{num(high)}" rx="6" '
               'fill="#F1F4F8" stroke="#CED9E6"/>']
        # a note over participants is read from the middle, one at a side — from its left edge
        x, anchor = ((x0 + x1) / 2, "middle") if item["where"] == "over" else (x0 + 12, "start")
        out += [text(x, self.y + 21 + k * 20, line, NOTE_SIZE, "#304964", 400, anchor)
                for k, line in enumerate(item["lines"]) if line]
        self.front.append("".join(out))
        self.y += high + 14

    def guard(self, x: float, top: float, value: str, limit: float) -> int:
        """The condition of a branch in square brackets; returns the number of its lines."""
        if not value:
            return 1
        lines = wrap(f"[{value}]", GUARD, max(limit, 120), 700)
        for k, line in enumerate(lines):
            back = num(width(line, GUARD, 700) + 8)
            self.front.append(f'<rect x="{num(x - 4)}" y="{num(top + 4 + k * 20)}" width="{back}" '
                              'height="20" fill="#FFFFFF" opacity="0.95"/>'
                              + text(x, top + 19 + k * 20, line, GUARD, "#112C50", 700))
        return len(lines)

    def frame(self, item: dict) -> None:
        x0, x1 = item["box"]
        tab, top = item["tab"], self.y + 4
        first, rest = item["branches"][0], item["branches"][1:]
        lines = self.guard(x0 + tab + 14, top, first[0], x1 - x0 - tab - 24)
        self.y = top + max(27, lines * 20 + 8) + 10
        self.run(first[1])
        for value, inner in rest:
            self.y += 4
            sep = self.y
            self.frames.append(f'<path d="M{num(x0)} {num(sep)}H{num(x1)}" stroke="#7FA3CF" stroke-width="1.4" '
                               'stroke-dasharray="7 6"/>')
            lines = self.guard(x0 + 12, sep, value, x1 - x0 - 24)
            self.y = sep + (lines * 20 + 8 if value else 10) + 6
            self.run(inner)
        self.y += 4
        self.frames.append(
            f'<rect x="{num(x0)}" y="{num(top)}" width="{num(x1 - x0)}" height="{num(self.y - top)}" rx="6" '
            'fill="none" stroke="#7FA3CF" stroke-width="1.5"/>'
            f'<path d="M{num(x0)} {num(top)}H{num(x0 + tab)}V{num(top + 16)}'
            f'L{num(x0 + tab - 10)} {num(top + 27)}H{num(x0)}Z" fill="#E8F1FF" stroke="#7FA3CF" stroke-width="1.5"/>'
            + text(x0 + 11, top + 19, item["label"], 15, "#112C50", 700))
        self.y += 14

    def run(self, items: list) -> None:
        for item in items:
            {"msg": self.message, "note": self.note, "frame": self.frame}[item["t"]](item)


def draw(title: str, project: str, people: list, items: list) -> str:
    cards = [card(p) for p in people]
    index = {c["id"]: i for i, c in enumerate(cards)}
    head = f"Последовательность: {title}"
    xs = lifelines(cards, items)
    box = measure(items, index, xs) or (xs[0], xs[-1])
    left = min(box[0], xs[0] - cards[0]["w"] / 2)
    right = max(box[1], xs[-1] + cards[-1]["w"] / 2)
    page_width = max(right - left + 80, svgkit.head_width(head, project))
    shift = (page_width - (right - left)) / 2 - left
    xs = [x + shift for x in xs]
    measure(items, index, xs)

    top, high = 118, max(58, 26 + max(len(c["lines"]) for c in cards) * 21)
    sheet = Sheet(index, xs, top + high + 18)
    sheet.run(items)
    end = sheet.y + 6
    back = [f'<path d="M{num(x)} {num(top + high)}V{num(end)}" stroke="#99B4D2" stroke-width="1.6" '
            'stroke-dasharray="6 6"/>' for x in xs]
    nodes = []
    for c, x in zip(cards, xs):
        fill, border, ink, _, _, plate, mark, _ = KIND[c["kind"]]
        x0, middle = x - c["w"] / 2, top + high / 2
        out = [f'<g data-node="{escape(c["id"])}" data-type="participant">',
               f'<rect x="{num(x0)}" y="{num(top)}" width="{num(c["w"])}" height="{num(high)}" rx="9" fill="{fill}" '
               f'stroke="{border}" stroke-width="1.7"/>',
               f'<rect x="{num(x0 + 12)}" y="{num(middle - 17)}" width="34" height="34" rx="7" fill="{plate}"/>',
               svgkit.icon(c["kind"], x0 + 19, middle - 10, 20, mark)]
        out += [text(x0 + 56, middle + 6 - (len(c["lines"]) - 1) * 10.5 + k * 21, line, NAME_SIZE, ink, 700)
                for k, line in enumerate(c["lines"])]
        nodes.append("".join(out) + "</g>")
    return svgkit.page("sequence", head, project, page_width, end + 34, back + sheet.frames + sheet.front + nodes)


# ---- PlantUML -----------------------------------------------------------------------------------------------------

END_POINT = r'(?:"[^"]*"|[\w.]+)'
ARROW = re.compile(
    rf"^(?P<a>{END_POINT})?\s*(?P<left><<|<|\\\\|\\|//|/|(?<![\w.])[ox](?=[-<\\/]))?"
    r"(?P<body>-+(?:\[[^\]]*\])?(?:(?:up|down|left|right)-)?-*)"
    r"(?P<right>(?:>>|>|\\\\|\\|//|/)?(?:[ox](?=\s))?)"
    rf"\s*(?P<b>{END_POINT})?"
    r"(?P<act>(?:\s*(?:\+\+|--|\*\*|!!)(?:\s*#\w+)?)*)\s*(?::\s*(?P<text>.*))?$")
# «queue --> uc : …» is a message of a participant called queue, not a declaration
PUML_DECL = re.compile(r"^(?:create\s+)?(participant|actor|database|boundary|control|entity|collections|queue)"
                       r"\s+(?![\s<\\/]*-)(.+)$")
COLOUR = r"#(?:[0-9A-Fa-f]{6}\b|[A-Za-z]{3,}\b)"
PUML_NOTE = re.compile(
    rf"^(?:/\s*)?[rh]?note\s+(left|right|over|across)(\s+of)?"
    rf"(?:\s+(?!{COLOUR})({END_POINT}(?:\s*,\s*{END_POINT})*))?(?:\s*{COLOUR})?\s*(?::\s*(.*))?$")
PUML_FRAME = re.compile(rf"^(alt|opt|loop|par|group|break|critical)(?![\w-])(?:\s*{COLOUR})*\s*(.*)$")
DROPPED = re.compile(r"^(hide|show|skinparam|autonumber|scale|!include|!includeurl|!theme|!pragma)(\s|$)")


def convert(source: str):
    """PlantUML → (steps, errors). A line that the steps cannot say is named with its number."""
    errors, body, stack = [], [], []
    people: dict = {}                 # id → declaration line, in the order PlantUML places the columns
    shown: dict = {}                  # display name → id
    title, last, starts = "", None, 0
    block = None                      # (kind, line number, indent, lines) of a comment, a style, a note, a title

    def known(token: str) -> str:
        token = token.strip()
        quoted = token.startswith('"')
        name = token.strip('"')
        if name in shown:
            return shown[name]
        if name in people:
            return name
        if not quoted or re.fullmatch(NAME, name):
            alias, line = name, f"participant {name}"
        else:
            alias = next(f"p{k}" for k in range(1, len(people) + 2) if f"p{k}" not in people)
            line = f'participant "{name}" as {alias}'
            shown[name] = alias
        people[alias] = line
        return alias

    def over_all(value: str, indent: str) -> None:
        if not people:
            errors.append(f"строка {number}: раздел стоит раньше первого участника")
            return
        ids = list(people)
        span = ids[0] if len(ids) == 1 else f"{ids[0]}, {ids[-1]}"
        body.append(f"{indent}note over {span} : {value}")

    for number, raw in enumerate(source.lstrip("\ufeff").split("\n"), 1):
        line = raw.strip()
        indent = raw[: len(raw) - len(raw.lstrip())]
        if block:
            kind, _, start, lines = block
            if kind == "comment" and "'/" in line or kind == "style" and line == "</style>":
                block = None
            elif kind == "skin":
                block[3].extend("{" * line.count("{"))
                del block[3][: line.count("}")]
                if not block[3]:
                    block = None
            elif kind == "note" and re.match(r"^end\s*[rh]?note$", line):
                body.extend([f"{start}{s}" if s else "" for s in lines] + [f"{start}end note"])
                block = None
            elif kind == "title" and re.match(r"^end\s*title$", line):
                title = "title " + " ".join(s for s in lines if s)
                block = None
            elif kind in ("note", "title"):
                lines.append(line)
            continue
        if not line or line.startswith("'"):
            body.append(raw.rstrip())
            continue
        noted, decl, frame = PUML_NOTE.match(line), PUML_DECL.match(line), PUML_FRAME.match(line)
        arrow = ARROW.match(line)
        if line.startswith("/'"):
            if "'/" not in line[2:]:
                block = ("comment", number, indent, [])
        elif line.startswith("<style"):
            block = ("style", number, indent, [])
        elif re.match(r"^skinparam\b.*\{$", line):
            block = ("skin", number, indent, ["{"])
        elif line.startswith("@startuml"):
            starts += 1
            if starts > 1:
                errors.append(f"строка {number}: в файле несколько схем — разделите их по файлам")
        elif line.startswith("@enduml") or DROPPED.match(line):
            continue
        elif line == "title":
            block = ("title", number, indent, [])
        elif line.startswith("title "):
            title = line
        elif noted:
            side, of, targets, value = noted[1], noted[2], noted[3], noted[4]
            if side == "across":
                ids = list(people)
                where, ids = "over", ids[:1] + ids[1:][-1:]
            elif targets:
                ids = [known(t) for t in targets.split(",")]
                where = "over" if side == "over" else f"{side} of"
            elif side in ("left", "right") and last and not of:
                order = list(people)
                ids = [(min if side == "left" else max)(last, key=order.index)]
                where = f"{side} of"
            else:
                ids = []
            if not ids:
                errors.append(f"строка {number}: заметка без участника: {line}")
                continue
            head = f"{indent}note {where} {', '.join(ids)}"
            if value is None:
                body.append(head)
                block = ("note", number, indent, [])
            else:
                body.append(f"{head} : {value}")
        elif decl:
            kind = {"actor": "actor", "database": "database"}.get(decl[1], "participant")
            rest = re.sub(rf"(\s+{COLOUR}|\s+order\s+-?\d+)+$", "", decl[2].strip())
            stereo = re.search(r"\s*<<(.*?)>>", rest)
            if stereo:
                rest = (rest[: stereo.start()] + rest[stereo.end():]).strip()
            form = (re.match(rf'^"(?P<name>[^"]*)"\s+as\s+(?P<id>{NAME})$', rest)
                    or re.match(rf'^(?P<id>{NAME})\s+as\s+"(?P<name>[^"]*)"$', rest)
                    or re.match(rf"^(?P<name>{NAME})\s+as\s+(?P<id>{NAME})$", rest)
                    or re.match(rf'^"(?P<name>[^"]*)"$', rest) or re.match(rf"^(?P<id>{NAME})$", rest))
            external = bool(stereo) and bool(re.search(r"внеш|extern", stereo[1], re.I))
            if not form or stereo and not external:
                errors.append(f"строка {number}: объявление участника не переводится: {line}")
                continue
            parts = form.groupdict()
            name, alias = parts.get("name"), parts.get("id")
            if external and not re.search("внешн", name or alias, re.I):
                name = f"{name or alias} (внешняя)"
            if not alias:
                alias = name if re.fullmatch(NAME, name) else f"p{len(people) + 1}"
            if name and name != alias:
                shown[name] = alias
                if form.groupdict().get("name"):
                    shown[form["name"]] = alias
                people[alias] = f'{kind} "{name}" as {alias}'
            else:
                people[alias] = f"{kind} {alias}"
        elif frame:
            word, value = frame[1], frame[2].strip()
            if word == "critical":
                word, value = "group", f"critical: {value}".rstrip(": ")
            body.append(f"{indent}{word} {value}".rstrip())
        elif re.match(rf"^else(?![\w-])", line) and not (arrow and arrow["right"]):
            value = re.sub(rf"^(\s*{COLOUR})+", "", line[4:]).strip()
            body.append(f"{indent}else {value}".rstrip())
        elif re.match(r"^end(\s+(alt|opt|loop|par|group|break|critical))?$", line):
            body.append(f"{indent}end")
        elif re.match(r"^(activate|deactivate|destroy|create)\s+", line):
            word, name = line.split(None, 1)
            alias = known(re.sub(rf"(\s+{COLOUR})+$", "", name))
            if word == "activate":
                caller = last[0] if last and last[1] == alias else None
                stack.append((caller, alias))
            elif word == "deactivate":
                for k in range(len(stack) - 1, -1, -1):
                    if stack[k][1] == alias:
                        del stack[k]
                        break
        elif re.match(r"^return(\s|$)", line):
            if not stack or not stack[-1][0]:
                errors.append(f"строка {number}: `return` без вызова, на который он отвечает")
                continue
            caller, callee = stack.pop()
            last = (callee, caller)
            body.append(f"{indent}{callee} --> {caller} : {line[6:].strip()}".rstrip(" :"))
        elif re.match(r"^==.*==$", line):
            over_all(line.strip("= "), indent)
        elif re.match(r"^\.\.\..+\.\.\.$", line):
            over_all(line.strip(". "), indent)
        elif line in ("...", "|||") or re.match(r"^\|\|\d+\|\|$", line):
            continue
        elif arrow and arrow["a"] and arrow["b"]:
            back_head, head = arrow["left"] or "", arrow["right"]
            if back_head in ("o", "x"):
                back_head = ""
            if not head.strip("o") and not back_head or head.strip("ox") and back_head or "hidden" in arrow["body"]:
                errors.append(f"строка {number}: стрелка без одного направления: {line}")
                continue
            a, b = known(arrow["a"]), known(arrow["b"])
            if back_head:
                a, b = b, a
            dashes = re.sub(r"\[[^\]]*\]|up|down|left|right", "", arrow["body"]).count("-")
            value = arrow["text"]
            body.append(f"{indent}{a} {'-->' if dashes > 1 else '->'} {b}" + (f" : {value}" if value else ""))
            last = (a, b)
            for mark in re.findall(r"\+\+|--", arrow["act"]):
                if mark == "++":
                    stack.append((a, b))
                elif stack:
                    stack.pop()
        else:
            errors.append(f"строка {number}: не переводится в шаги: {line}")
    if block and block[0] in ("note", "title", "comment", "skin"):
        errors.append(f"строка {block[1]}: блок не закрыт")
    head = ([title] if title else []) + list(people.values())
    while body and not body[0]:
        body.pop(0)
    steps = re.sub(r"\n{3,}", "\n\n", "\n".join(head + [""] + body)).strip("\n") + "\n"
    return steps, errors


def puml_counts(source: str):
    """Participants, messages and frames counted in the PlantUML text itself, apart from the conversion."""
    body = re.sub(r"/'.*?'/|<style>.*?</style>|^\s*skinparam[^\n]*\{.*?^\s*\}", "", source, flags=re.S | re.M)
    body = re.sub(r"^\s*(?:/\s*)?[rh]?note(?![^\n]*:)[^\n]*\n.*?^\s*end\s*[rh]?note", "", body, flags=re.S | re.M)
    body = re.sub(r"^\s*title\s*\n.*?^\s*end\s*title", "", body, flags=re.S | re.M)
    names: dict = {}                  # every way to call a participant → the participant
    messages = frames = 0
    words = (r"(title|note|rnote|hnote|alt|else|opt|loop|par|group|break|critical|end|==|\.\."
             r"|participant|actor|database)\b")
    for line in (s.strip() for s in body.split("\n")):
        decl = PUML_DECL.match(line)
        if decl:
            found = re.findall(r'"([^"]*)"|([\w.]+)', re.split(r"<<|#|\border\b", decl[2])[0])
            said = [a or b for a, b in found if (a or b) != "as"]
            key = next((names[s] for s in said if s in names), said[0] if said else line)
            names.update({s: key for s in said})
        elif re.match(r"(alt|opt|loop|par|group|break|critical)(?![\w-])(?!\s*-)", line):
            frames += 1
        elif re.match(r"return(\s|$)", line):
            messages += 1
        elif not line.startswith("'") and not re.match(words + r"(?!\s*[-<])", line):
            head = line.split(":")[0]
            if re.search(r"-(\[[^\]]*\])?[->\\/x]|[<\\/]-", head) and not DROPPED.match(line):
                messages += 1
                for quoted, plain in re.findall(r'"([^"]*)"|([\w.]+)', re.sub(r"\[[^\]]*\]", " ", head)):
                    said = quoted or plain
                    if said not in ("o", "x", "up", "down", "left", "right"):
                        names.setdefault(said, said)
    return len(set(names.values())), messages, frames


# ---- running ------------------------------------------------------------------------------------------------------

def one(path: Path, project: str, from_puml: bool) -> int:
    svg = path.with_suffix(".svg")
    steps_file = path.with_suffix(".steps")
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print(f"✗ {path}: не читается: {e}")
        return 1
    if from_puml:
        steps, errors = convert(source)
    else:
        steps, errors = source, []
    title, people, items, found = parse(steps)
    if from_puml and not errors:
        # a line number of the steps would mislead: the line itself is named
        errors = [re.sub(r"^строка (\d+): ", lambda m: f"в шагах «{steps.splitlines()[int(m[1]) - 1].strip()}»: ", e)
                  for e in found]
        if not errors:
            before, after = puml_counts(source), counts(people, items)
            for what, was, now in zip(("участников", "сообщений", "рамок"), before, after):
                if was != now:
                    errors.append(f"не сошлось: {what} в .puml {was}, в шагах {now}")
    else:
        errors = errors or found
    project = project or svgkit.previous_project(svg)
    if not errors and not project:
        errors = ['не назван проект: добавьте --project "<название>"']
    if errors:
        for line in errors:
            print(f"✗ {path}: {line}")
        return 1
    if from_puml:
        steps_file.write_text(steps, encoding="utf-8")
    svg.write_text(draw(title or path.stem, project, people, items), encoding="utf-8")
    n_people, n_messages, n_frames = counts(people, items)
    print(f"{svg}: участников {n_people}, сообщений {n_messages}, рамок {n_frames}")
    return svgkit.report(svg)


def main() -> None:
    svgkit.utf8_output()
    parser = argparse.ArgumentParser(description="Sequence diagrams from lists of steps.")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--project", default="")
    parser.add_argument("--from-puml", action="store_true")
    args = parser.parse_args()
    wanted = ".puml" if args.from_puml else ".steps"
    code = 0
    for path in args.files:
        if path.suffix.lower() != wanted:
            print(f"✗ {path}: нужен файл {wanted}")
            code = 1
            continue
        code |= one(path, args.project, args.from_puml)
    sys.exit(code)


if __name__ == "__main__":
    main()
