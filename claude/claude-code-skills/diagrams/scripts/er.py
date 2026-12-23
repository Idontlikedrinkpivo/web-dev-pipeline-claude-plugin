# -*- coding: utf-8 -*-
"""Draws the picture of a database from the DBML of its schema document; a layout says only which column a table is in.

    python3 er.py <schema.md> [--layout <er.layout.json>]… [--project "<name>"]

Without --layout every diagrams/er*.layout.json beside the document is drawn: er.layout.json → er.svg (all tables; with
more than 15 of them only their keys), er-<group>.layout.json → er-<group>.svg (its tables with every field). A layout
is {"columns": [["a"], ["b", "c"]]}: columns from left to right, in each the tables from top to bottom; a group's may
hold "title", its name in words. Tables, fields, keys and relations come from every ```dbml block of the document.
Exit 1 — a picture could not be drawn or check_diagram.py found errors on it. Standard library only.
"""
from __future__ import annotations

import argparse
import collections
import itertools
import json
import re
import sys
from html import escape
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "db-schema-design" / "scripts"))
import svgkit  # noqa: E402
import table_docs  # noqa: E402
from svgkit import num, text, width  # noqa: E402

FULL_UP_TO = 15                       # more tables than this — the common picture shows the keys only
ROW, HEAD, SPACE, TOP = 27, 40, 52, 130
INNER_GAP, STUB, LANE, MARGIN = 128, 46, 20, 40
QUOTED = r"""'''.*?'''|'(?:\\.|[^'\\\n])*'|"[^"\n]*"|`[^`]*`"""
END = r'([\w."]+?)\.(\([^)]*\)|"[^"]*"|\w+)(?![\w."(])'
RELATION = rf"{END}\s*(<>|[<>-])\s*{END}"
REF = r'^\s*Ref(?:\s+(?:"[^"\n]*"|\w+))?\s*'


# ---- the document -------------------------------------------------------------------------------------------------

def columns_of(side: str) -> tuple:
    return tuple(c.strip().strip('"') for c in side.strip("()").split(",") if c.strip())


def one_line(block: str) -> str:
    """The block without comments, each string and each `[settings]` on one line: table_docs reads line by line."""
    block = re.sub(rf"({QUOTED})|//[^\n]*|/\*.*?\*/", lambda m: " ".join((m[1] or "").split("\n")), block, flags=re.S)
    block = re.sub(rf"\[(?:{QUOTED}|[^\]'\"`])*\]", lambda m: " ".join(m[0].split("\n")), block, flags=re.S)
    block = re.sub(r"^([ \t]*(?:indexes|checks)\s*\{)[ \t]*(\S.*?)[ \t]*\}[ \t]*$", r"\1\n\2\n}", block, flags=re.M | re.I)
    return re.sub(r"^([ \t]*Table\b[^\n{]*)\n\s*\{", r"\1 {", block, flags=re.M | re.I)


def unread(blocks: list, tables: dict, relations: int) -> list:
    """What the document holds and the reader did not take: a picture that lost a table looks finished."""
    bare = "\n".join(re.sub(r"'''.*?'''|'(?:\\.|[^'\\\n])*'|`[^`]*`", "''", b, flags=re.S) for b in blocks)
    said = [m[1].strip() for m in re.finditer(r"^[ \t]*Table[ \t]+([^\n{\[]+)", bare, re.M | re.I)]
    names = [re.sub(r"\s+as\s+\w+$", "", s, flags=re.I).strip() for s in said]
    errors = [f"таблица {name} не прочитана: имя без пробелов, после «{{» новая строка" for name in names
              if table_docs.short(name) not in tables]
    short = [table_docs.short(name) for name in names]
    errors += [f"таблица {name} описана {short.count(name)} раза: на картинке имя таблицы одно"
               for name in dict.fromkeys(short) if short.count(name) > 1]
    for name, table in tables.items():
        errors += [f"поле {name}.{c['name']} не прочитано: «{c['type']}»" for c in table["cols"]
                   if not re.fullmatch(r"\w+", c["name"]) or re.search(r'["\[{}]', re.sub(r"\[\d*\]", "", c["type"]))]
    refs = len(re.findall(r"[\[,]\s*ref\s*:", bare, re.I)) + len(re.findall(REF + ":", bare, re.M | re.I))
    refs += sum(len([x for x in body.split("\n") if x.strip()])
                for body in re.findall(REF + r"\{(.*?)^\s*\}", bare, re.M | re.S | re.I))
    if refs != relations:
        errors.append(f"связей в DBML {refs}, прочитано {relations}: у поля одна ref, у связи обе стороны «таблица.поле»")
    return errors


def read_schema(source: str):
    """(tables, relations, errors): the tables as table_docs reads them, the relations in all their forms."""
    raw: dict = {}
    other: list = []                  # (left table, left columns, operator, right table, right columns)
    aliases: dict = {}
    blocks = [one_line(block) for block in table_docs.blocks(source.replace("\r\n", "\n"))]
    for block in blocks:
        for name, alias in re.findall(r'^\s*Table\s+([\w."]+)\s+as\s+(\w+)', block, re.M | re.I):
            aliases[alias] = table_docs.short(name)
        table_docs.parse(block, raw, [])
        found = [m.groups() for m in re.finditer(rf"{REF}:\s*{RELATION}", block, re.M | re.I)]
        for body in re.findall(REF + r"\{(.*?)^\s*\}", block, re.M | re.S | re.I):
            found += [m.groups() for m in re.finditer(rf"^\s*{RELATION}", body, re.M)]
        other += [(table_docs.short(a), columns_of(ac), op, table_docs.short(b), columns_of(bc))
                  for a, ac, op, b, bc in found]

    tables, inline = {}, []
    for name, t in raw.items():
        names = [c["name"] for c in t["cols"]]
        primary, single, groups = set(), set(), []
        for head, sets in t["indexes"]:
            st = table_docs.settings(sets)
            inner = head.strip()[1:-1].strip() if head.strip().startswith("(") else head.strip()
            used = [c for c in dict.fromkeys(re.findall(r"\b\w+\b", inner)) if c in names]
            if st.get("pk"):
                primary.update(used)
                groups.append(set(used))
            elif st.get("unique"):
                if len(used) == 1 and "," not in inner:
                    single.add(used[0])
                elif all(part.strip() in names for part in inner.split(",")):
                    groups.append(set(used))
        cols = []
        for c in t["cols"]:
            s = c["set"]
            pk = bool(s.get("pk") or s.get("primary key")) or c["name"] in primary
            note = s.get("note")
            cols.append({"name": c["name"], "type": c["type"], "pk": pk,
                         "uq": bool(s.get("unique")) or c["name"] in single,
                         "nn": pk or bool(s.get("not null")),
                         "note": table_docs.unquote(note) if isinstance(note, str) else ""})
            ref = re.match(r"^(<>|[<>-])\s*([\w.\"]+)$", str(s.get("ref", "")).strip())
            if ref and "." in ref[2]:
                target, column = ref[2].rsplit(".", 1)
                inline.append((name, (c["name"],), ref[1], table_docs.short(target), (column.strip('"'),)))
        whole = {c["name"] for c in cols if c["pk"]}
        groups += [{c["name"]} for c in cols if c["uq"]] + ([whole] if whole else [])
        tables[name] = {"cols": cols, "unique": groups}

    relations: dict = {}
    errors = unread(blocks, tables, len(other) + len(inline))
    for a, ac, op, b, bc in other + inline:
        a, b = aliases.get(a, a), aliases.get(b, b)
        missing = [t for t in (a, b) if t not in tables]
        missing += [f"{t}.{c}" for t, cs in ((a, ac), (b, bc)) if t in tables
                    for c in cs if c not in [x["name"] for x in tables[t]["cols"]]]
        if missing:
            errors.append(f"связь {a}.{', '.join(ac)} — {b}.{', '.join(bc)}: в DBML нет {', '.join(missing)}")
            continue
        if op == "<":
            a, ac, b, bc = b, bc, a, ac
        elif op == "-":
            key = lambda t, cs: all(c["pk"] for c in tables[t]["cols"] if c["name"] in cs)
            if key(a, ac) and not key(b, bc):
                a, ac, b, bc = b, bc, a, ac
        cols = {c["name"]: c for c in tables[a]["cols"]}
        if op == "<>":
            cards = ("0..*", "0..*")
        else:
            one = op == "-" or set(ac) in tables[a]["unique"]
            cards = ("0..1" if one else "0..*", "1" if all(cols[c]["nn"] for c in ac) else "0..1")
        relations.setdefault((a, ac, b, bc), {"child": a, "ccols": ac, "parent": b, "pcols": bc, "cards": cards,
                                              "many": op == "<>"})
    return tables, list(relations.values()), errors


# ---- the layout ---------------------------------------------------------------------------------------------------

def read_layout(path: Path):
    """(columns, error, the title of the group in words)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return None, f"не читается: {e}", ""
    columns = data.get("columns") if isinstance(data, dict) else None
    if (not isinstance(columns, list) or not columns or not set(data) <= {"columns", "title"}
            or not isinstance(data.get("title", ""), str)
            or not all(isinstance(c, list) and c and all(isinstance(t, str) for t in c) for c in columns)):
        return None, ('нужно {"columns": [["таблица"], ["таблица", "таблица"]]}, '
                      'для группы ещё "title": "название"'), ""
    flat = [t for c in columns for t in c]
    twice = [t for t in dict.fromkeys(flat) if flat.count(t) > 1]
    if twice:
        return None, f"таблица названа дважды: {', '.join(twice)}", ""
    return columns, "", data.get("title", "").strip()


def suggest(tables: dict, relations: list) -> str:
    """A plain layout: a table stands one column to the right of its farthest parent."""
    up = {t: [r["parent"] for r in relations if r["child"] == t and r["parent"] != t] for t in tables}
    depth: dict = {}

    def walk(t: str, path: tuple) -> int:
        if t not in depth:            # a parent already on the path closes a circle and is left out
            depth[t] = max([walk(p, path + (t,)) + 1 for p in up[t] if p != t and p not in path], default=0)
        return depth[t]

    for t in tables:
        walk(t, ())
    tied = {r[end] for r in relations for end in ("child", "parent")}
    columns = [[t for t in tables if t in tied and depth[t] == d] for d in sorted(set(depth.values()))]
    columns = [c for c in columns + [[t for t in tables if t not in tied]] if c]
    return json.dumps({"columns": columns}, ensure_ascii=False)


# ---- the picture --------------------------------------------------------------------------------------------------

def cut(value: str, size: float, limit: float, weight: int = 400) -> str:
    if width(value, size, weight) <= limit:
        return value
    while value and width(value + "…", size, weight) > limit:
        value = value.rsplit(" ", 1)[0] if " " in value else value[:-1]
    return value.rstrip(" ,;:—-") + "…"


def brief(note: str) -> str:
    """The short caption of a field: the first clause of its note."""
    note = " ".join(note.split())
    first = re.split(r";|\.(?:\s|$)| \(| — ", note)[0].strip() or note
    head = re.split(r"[:,]", first)[0].strip()
    if width(first, 14) > 235 and len(head) >= 12:
        first = head
    return cut(first, 14, 235)


def measure(tables: dict, relations: list, columns: list, full: bool) -> dict:
    """The boxes of the tables, without their x."""
    shown = {t for c in columns for t in c}
    foreign, targets, outside = set(), set(), {}
    for r in relations:
        foreign |= {(r["child"], c) for c in r["ccols"]}
        targets |= {(r["parent"], c) for c in r["pcols"]}
        for own, cols, far in ((r["child"], r["ccols"], r["parent"]), (r["parent"], r["pcols"], r["child"])):
            if own in shown and far not in shown and (own == r["child"] or r["many"]):
                outside.setdefault((own, cols[0]), {})[far] = None
    boxes: dict = {}
    for ci, column in enumerate(columns):
        for t in column:
            rows = []
            for c in tables[t]["cols"]:
                marks = [m for m, on in (("PK", c["pk"]), ("FK", (t, c["name"]) in foreign), ("UQ", c["uq"])) if on]
                if not full and not marks and (t, c["name"]) not in targets:
                    continue
                far = ", ".join(outside.get((t, c["name"]), {}))
                rows.append({"name": c["name"], "type": cut(c["type"], 14, 210), "marks": " ".join(marks),
                             "note": brief(c["note"]) if full else "", "far": f"→ {far}" if far else ""})
            boxes[t] = {"col": ci, "rows": rows, "h": HEAD + ROW * len(rows) + (0 if rows else 4)}
        rows = [r for t in column for r in boxes[t]["rows"]]
        marks = max([width(r["marks"], 11.5, 700) + 12 for r in rows if r["marks"]] or [30])
        key = max(56.0, marks + 12)
        type_x = key + 6 + max([width(r["name"], 15, 700) for r in rows] or [40]) + 18
        note_x = type_x + max([width(r["type"], 14) for r in rows] or [40]) + 18
        notes = [(width(r["note"], 14) if r["note"] else 0) + (width(r["far"], 14, 700) if r["far"] else 0)
                 + (10 if r["note"] and r["far"] else 0) for r in rows]
        last = max(notes or [0])
        wide = max([note_x + last + 14 if last else note_x - 4] + [width(t, 18, 700) + 32 for t in column])
        for t in column:
            boxes[t].update(w=wide, key=key, type_x=type_x, note_x=note_x)
    total = max(sum(boxes[t]["h"] for t in c) + SPACE * (len(c) - 1) for c in columns)
    for column in columns:
        y = TOP + (total - sum(boxes[t]["h"] for t in column) - SPACE * (len(column) - 1)) / 2
        for place, t in enumerate(column):
            boxes[t].update(y=y, place=place)
            y += boxes[t]["h"] + SPACE
    return boxes


def row_of(box: dict, column: str) -> int:
    return next((i for i, r in enumerate(box["rows"]) if r["name"] == column), -1)


def row_y(box: dict, row: int) -> float:
    return box["y"] + (HEAD / 2 if row < 0 else HEAD + ROW * (row + 0.5))


class Routes:
    """Which way every line goes: sides of the tables, the lanes in the gaps between columns, the corridors across."""

    def __init__(self, boxes: dict, relations: list, columns: list):
        self.boxes, self.columns = boxes, columns
        self.ports: list = []
        self.gaps: list = [{} for _ in range(len(columns) + 1)]   # bundle → {"L": [stubs], "R": [stubs]}
        self.corridors: list = []                                 # [y, first column, last column, bundle]
        self.links: list = []
        here = [r for r in relations if r["child"] in boxes and r["parent"] in boxes]
        aside, far = [], []
        self.joined: list = []        # (column, top, bottom) between two tables that a straight line joins
        pairs = collections.Counter(frozenset((r["child"], r["parent"])) for r in here)
        for r in here:
            a, b = boxes[r["child"]], boxes[r["parent"]]
            # neighbours in a column are joined straight down, while the lines between the two fit side by side
            if (a["col"] == b["col"] and r["child"] != r["parent"] and abs(a["place"] - b["place"]) == 1
                    and pairs[frozenset((r["child"], r["parent"]))] * 60 < a["w"]):
                self.links.append({"rel": r, "kind": "straight"})
                upper, lower = sorted((a, b), key=lambda box: box["y"])
                self.joined.append((a["col"], upper["y"] + upper["h"], lower["y"]))
            elif a["col"] == b["col"]:
                aside.append(r)
            else:
                far.append(r)
        for r in far:
            self.across(r, boxes[r["child"]]["col"], boxes[r["parent"]]["col"])
        for r in aside:
            self.beside(r, boxes[r["child"]]["col"])
        self.spread()

    def port(self, r: dict, end: str, side: str) -> dict:
        table = r["child"] if end == "c" else r["parent"]
        box = self.boxes[table]
        row = row_of(box, (r["ccols"] if end == "c" else r["pcols"])[0])
        if r["child"] == r["parent"] and end == "p" and row == row_of(box, r["ccols"][0]):
            row = -1
        bundle = (r["parent"], r["pcols"], r["cards"][1])
        port = {"table": table, "row": row, "side": side, "y": row_y(box, row), "off": 0.0, "bundle": bundle,
                "who": (end, bundle), "card": r["cards"][0 if end == "c" else 1]}
        self.ports.append(port)
        return port

    def stub(self, gap: int, bundle: tuple, side: str, end) -> None:
        self.gaps[gap].setdefault(bundle, {"L": [], "R": []})[side].append(end)

    def across(self, r: dict, a: int, b: int) -> None:
        right = a < b
        child, parent = self.port(r, "c", "R" if right else "L"), self.port(r, "p", "L" if right else "R")
        bundle = child["bundle"]
        near, far = (a + 1 if right else a), (b if right else b + 1)
        # in a gap "L" is a stub from its left edge to the lane, "R" one from the lane to its right edge
        self.stub(near, bundle, "L" if right else "R", child)
        self.stub(far, bundle, "R" if right else "L", parent)
        link = {"rel": r, "child": child, "parent": parent, "kind": "gap", "gaps": (near,)}
        if abs(a - b) > 1:
            corridor = self.corridor(min(a, b) + 1, max(a, b) - 1, bundle, child["y"], parent["y"])
            self.stub(near, bundle, "R" if right else "L", corridor)
            self.stub(far, bundle, "L" if right else "R", corridor)
            link.update(kind="long", gaps=(near, far), corridor=corridor)
        self.links.append(link)

    def beside(self, r: dict, col: int) -> None:
        """Both ends in one column: out to a gap beside it and back."""
        bundle = (r["parent"], r["pcols"], r["cards"][1])
        near, far = col, col + 1          # the gap on the left of the column and on its right
        if bundle in self.gaps[near] and bundle not in self.gaps[far]:
            gap = near
        elif bundle in self.gaps[far]:
            gap = far
        else:
            gap = far if len(self.gaps[far]) <= len(self.gaps[near]) else near
        side = "L" if gap == near else "R"
        child, parent = self.port(r, "c", side), self.port(r, "p", side)
        for end in (child, parent):
            self.stub(gap, bundle, "R" if side == "L" else "L", end)
        self.links.append({"rel": r, "child": child, "parent": parent, "kind": "gap", "gaps": (gap,)})

    def corridor(self, first: int, last: int, bundle: tuple, start: float, stop: float) -> dict:
        """A height at which a line passes the columns in between without touching a table or another corridor."""
        busy = [(self.boxes[t]["y"] - 14, self.boxes[t]["y"] + self.boxes[t]["h"] + 14)
                for column in self.columns[first:last + 1] for t in column]
        busy += [(top - 2, bottom + 2) for col, top, bottom in self.joined if first <= col <= last]
        for c in self.corridors:
            if c["bundle"] == bundle and not any(lo < c["y"] < hi for lo, hi in busy):
                c["first"], c["last"] = min(c["first"], first), max(c["last"], last)
                return c
        busy += [(c["y"] - 13, c["y"] + 13) for c in self.corridors
                 if c["first"] <= last + 1 and first <= c["last"] + 1]
        low = max(b["y"] + b["h"] for b in self.boxes.values()) + 600
        wanted = [start, stop, (start + stop) / 2, 110] + [edge for span in busy for edge in span]
        free = [y for y in wanted if 104 <= y <= low and not any(lo < y < hi for lo, hi in busy)]
        best = min(free, key=lambda y: (abs(start - y) + abs(stop - y), abs(y - (start + stop) / 2), y))
        corridor = {"y": best, "off": 0.0, "first": first, "last": last, "bundle": bundle}
        self.corridors.append(corridor)
        return corridor

    def spread(self) -> None:
        """Lines of different meaning do not leave one row from one point."""
        rows: dict = {}
        for p in self.ports:
            rows.setdefault((p["table"], p["row"], p["side"]), {}).setdefault(p["who"], []).append(p)
        for users in rows.values():
            step = 14 if len(users) == 2 else 18 / max(len(users) - 1, 1)
            for k, ports in enumerate(users.values()):
                for p in ports:
                    p["off"] = (k - (len(users) - 1) / 2) * step

    @staticmethod
    def cost(order: list):
        """(overlaps, crossings) of the lanes of one gap taken from left to right."""
        over, crossed, clash = 0, 0, None
        for (_, a), (_, b) in itertools.combinations(order, 2):
            ay, by = [p["y"] + p["off"] for p in a["L"] + a["R"]], [p["y"] + p["off"] for p in b["L"] + b["R"]]
            crossed += sum(min(by) - 1 <= p["y"] + p["off"] <= max(by) + 1 for p in a["R"])
            crossed += sum(min(ay) - 1 <= p["y"] + p["off"] <= max(ay) + 1 for p in b["L"])
            for one, two in ((a["R"], b["L"]), (a["R"], b["R"]), (a["L"], b["L"])):
                for p, q in itertools.product(one, two):
                    if abs(p["y"] + p["off"] - q["y"] - q["off"]) < 4:
                        over, clash = over + 1, (p, q)
        return over, crossed, clash

    def best(self, gap: dict) -> list:
        items = list(gap.items())
        score = lambda order: self.cost(order)[:2]
        if len(items) <= 7:
            return list(min(itertools.permutations(items), key=score))
        order: list = []
        for item in items:
            order = min((order[:i] + [item] + order[i:] for i in range(len(order) + 1)), key=score)
        return order

    def lanes(self) -> list:
        """The bundles of every gap from left to right; a line that would lie on another is moved by a few units."""
        for _ in range(8):
            orders, moved = [], False
            for gap in self.gaps:
                order = self.best(gap)
                clash = self.cost(order)[2]
                if clash:
                    end = clash[1]
                    end["off"] += 7 if end["off"] <= 0 else -14
                    moved = True
                orders.append([bundle for bundle, _ in order])
            if not moved:
                break
        return orders


class Labels:
    """The cardinalities, placed after every line is known: a label lies on no line and on no other label."""

    def __init__(self, segments: list) -> None:
        self.taken = segments          # boxes of the lines, then of the labels already placed
        self.out: list = []
        self.done: set = set()

    def put(self, key: tuple, value: str, places: list) -> None:
        if key in self.done:
            return
        self.done.add(key)
        wide = width(value, 14, 700)

        def box(x: float, y: float, anchor: str) -> tuple:
            left = x - wide if anchor == "end" else x
            return left, y - 11, left + wide, y + 3

        def free(b: tuple) -> bool:
            return not any(b[0] < t[2] + 2 and t[0] < b[2] + 2 and b[1] < t[3] + 1 and t[1] < b[3] + 1
                           for t in self.taken)

        x, y, anchor = next((place for place in places if free(box(*place))), places[0])
        self.taken.append(box(x, y, anchor))
        self.out.append(text(x, y, value, 14, "#1856AF", 700, anchor))


def segments_of(path: str) -> list:
    """The boxes of the straight pieces of a path made of M, H and V."""
    x = y = 0.0
    out = []
    for command, first, second in re.findall(r"([MHV])([\d.\-]+)(?: ([\d.\-]+))?", path):
        nx, ny = (float(first), float(second)) if command == "M" else (
            (float(first), y) if command == "H" else (x, float(first)))
        if command != "M":
            out.append((min(x, nx), min(y, ny), max(x, nx), max(y, ny)))
        x, y = nx, ny
    return out


def draw(tables: dict, relations: list, columns: list, full: bool, title: str, project: str) -> str:
    boxes = measure(tables, relations, columns, full)
    routes = Routes(boxes, relations, columns)
    orders = routes.lanes()

    count = [len(o) for o in orders]
    wide = [max(INNER_GAP, 2 * STUB + LANE * (n - 1)) for n in count]
    wide[0] = STUB + LANE * count[0] if count[0] else 0
    wide[-1] = STUB + LANE * count[-1] if count[-1] else 0
    column_w = [boxes[c[0]]["w"] for c in columns]
    content = sum(column_w) + sum(wide)
    page_width = max(content + 2 * MARGIN, svgkit.head_width(title, project))
    x = (page_width - content) / 2
    lane: dict = {}
    for g, order in enumerate(orders):
        n = len(order)
        for k, bundle in enumerate(order):
            if g == 0:
                lane[g, bundle] = x + wide[g] - STUB - LANE * (n - 1 - k)
            elif g == len(orders) - 1:
                lane[g, bundle] = x + STUB + LANE * k
            else:
                lane[g, bundle] = x + (wide[g] - LANE * (n - 1)) / 2 + LANE * k
        x += wide[g]
        if g < len(columns):
            for t in columns[g]:
                boxes[t]["x"] = x
            x += column_w[g]

    lines: list = []
    segments: list = []
    wanted: list = []                 # the labels: (key, value, places), put once every line is drawn

    def line(rel: dict, path: str) -> None:
        segments.extend(segments_of(path))
        lines.append(f'<path d="{path}" data-from="{escape(rel["child"])}" data-to="{escape(rel["parent"])}" '
                     'fill="none" stroke="#476989" stroke-width="2" stroke-linejoin="round"/>')

    def edge(port: dict) -> float:
        box = boxes[port["table"]]
        return box["x"] + (box["w"] if port["side"] == "R" else 0)

    def end_label(port: dict) -> None:
        px, py = edge(port), port["y"] + port["off"]
        way, anchor = (1, "start") if port["side"] == "R" else (-1, "end")
        above, below = py - 6, py + 15
        first, second = (below, above) if port["off"] > 0 else (above, below)
        heights = (first, second) + tuple(y for far in (13, 26, 39, 52) for y in (above - far, below + far))
        wanted.append(((port["table"], port["side"], round(py), port["card"]), port["card"],
                       [(px + way * step, y, anchor) for y in heights for step in (8, 4, 15)]))

    pairs: dict = {}
    for link in routes.links:
        if link["kind"] == "straight":
            pairs.setdefault(frozenset((link["rel"]["child"], link["rel"]["parent"])), []).append(link["rel"])
    for rels in pairs.values():
        for k, r in enumerate(rels):
            a, b = boxes[r["child"]], boxes[r["parent"]]
            upper = a if a["y"] < b["y"] else b
            lower = b if upper is a else a
            px = a["x"] + a["w"] / 2 + (k - (len(rels) - 1) / 2) * 60
            y1, y2 = upper["y"] + upper["h"], lower["y"]
            line(r, f"M{num(px)} {num(y1 if upper is a else y2)}V{num(y2 if upper is a else y1)}")
            top, low = r["cards"] if upper is a else r["cards"][::-1]
            for card, y in ((top, y1 + 17), (low, y2 - 7)):
                wanted.append(((px, y, card), card, [(px + 8, y, "start"), (px - 8, y, "end")]))

    for link in routes.links:
        if link["kind"] == "straight":
            continue
        child, parent = link["child"], link["parent"]
        cy, py = child["y"] + child["off"], parent["y"] + parent["off"]
        first = lane[link["gaps"][0], child["bundle"]]
        path = f"M{num(edge(child))} {num(cy)}H{num(first)}"
        if link["kind"] == "long":
            corridor = link["corridor"]
            path += f'V{num(corridor["y"] + corridor["off"])}H{num(lane[link["gaps"][1], child["bundle"]])}'
        line(link["rel"], path + f"V{num(py)}H{num(edge(parent))}")
        end_label(child)
        end_label(parent)

    labels = Labels(segments)
    for key, value, places in wanted:
        labels.put(key, value, places)

    children = {r["child"] for r in relations}
    nodes = []
    for column in columns:
        for t in column:
            nodes.append(table_box(t, boxes[t], "#1856AF" if t in children else "#102F5B"))

    bottom = max([b["y"] + b["h"] for b in boxes.values()] + [c["y"] + 14 for c in routes.corridors])
    below = any(r["child"] == r["parent"] for r in relations)
    keys = legend_of([r["marks"] for b in boxes.values() for r in b["rows"]])
    if any(r["far"] for b in boxes.values() for r in b["rows"]):
        keys = " · ".join(filter(None, [keys, "→ — связь с таблицей не из этой картинки"]))
    cards = {c for link in routes.links for c in link["rel"]["cards"]}
    many = " · ".join(f"{c} — {words}" for c, words in (("1", "ровно одна"), ("0..1", "не более одной"),
                                                        ("0..*", "любое число")) if c in cards)
    y = bottom + (50 if below else 36)
    foot = [f'<path d="M{MARGIN} {num(y)}H{num(page_width - MARGIN)}" stroke="#D3E0F2" stroke-width="1.4"/>']
    y += 28
    if keys:
        foot.append(text(MARGIN, y, keys, 15, "#264668"))
    if many:
        if width(keys, 15) + width(many, 15) + 40 > page_width - 2 * MARGIN:
            y += 24 if keys else 0
            foot.append(text(MARGIN, y, many, 15, "#264668"))
        else:
            foot.append(text(page_width - MARGIN, y, many, 15, "#264668", 400, "end"))
    foot_width = max(width(keys, 15), width(many, 15)) + 2 * MARGIN
    return svgkit.page("er", title, project, max(page_width, foot_width), y + 22,
                       lines + nodes + labels.out + foot)


def legend_of(marks: list) -> str:
    used = {m for value in marks for m in value.split()}
    return " · ".join(f"{m} — {words}" for m, words in (("PK", "первичный ключ"), ("FK", "внешний ключ"),
                                                        ("UQ", "уникальное значение")) if m in used)


def table_box(name: str, box: dict, head: str) -> str:
    x, y, w, h = box["x"], box["y"], box["w"], box["h"]
    out = [f'<g data-node="{escape(name)}" data-type="table" data-doc="{escape(name)}">',
           f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="9" fill="#FFFFFF"/>',
           f'<path d="M{num(x)} {num(y + HEAD)}V{num(y + 9)}Q{num(x)} {num(y)} {num(x + 9)} {num(y)}H{num(x + w - 9)}'
           f'Q{num(x + w)} {num(y)} {num(x + w)} {num(y + 9)}V{num(y + HEAD)}Z" fill="{head}"/>',
           text(x + 16, y + 27, name, 18, "#FFFFFF", 700)]
    for i, r in enumerate(box["rows"]):
        top = y + HEAD + ROW * i
        if i % 2 == 0:
            out.append(f'<rect x="{num(x)}" y="{num(top)}" width="{num(w)}" height="{ROW}" fill="#F2F6FC"/>')
        if r["marks"]:
            badge = width(r["marks"], 11.5, 700) + 12
            key = "PK" in r["marks"]
            middle = x + box["key"] / 2 + 2
            out.append(f'<rect x="{num(middle - badge / 2)}" y="{num(top + 5)}" width="{num(badge)}" height="17" '
                       f'rx="4" fill="{"#DCE9FB" if key else "#E3E9F0"}"/>'
                       + text(middle, top + 17.5, r["marks"], 11.5, "#1856AF" if key else "#4C617B", 700, "middle"))
        out.append(text(x + box["key"] + 6, top + 18.5, r["name"], 15, "#103967", 700))
        out.append(text(x + box["type_x"], top + 18.5, r["type"], 14, "#506785"))
        at = x + box["note_x"]
        if r["note"]:
            out.append(text(at, top + 18.5, r["note"], 14, "#28435F"))
            at += width(r["note"], 14) + 10
        if r["far"]:
            out.append(text(at, top + 18.5, r["far"], 14, "#145FC6", 700))
    out.append(f'<path d="M{num(x + box["key"])} {num(y + HEAD)}V{num(y + h)}" stroke="#D3E0F2" stroke-width="1.2"/>'
               f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="9" fill="none" '
               'stroke="#A7C5EC" stroke-width="1.6"/>')
    return "".join(out) + "</g>"


# ---- running ------------------------------------------------------------------------------------------------------

def hint(document: Path, tables: dict, relations: list) -> str:
    lines = [f"✗ раскладки нет: {document.parent / 'diagrams' / 'er.layout.json'}",
             f"таблицы ({len(tables)}): {', '.join(tables)}", f"связи ({len(relations)}):"]
    lines += [f"  {r['child']}.{', '.join(r['ccols'])} → {r['parent']}.{', '.join(r['pcols'])}" for r in relations]
    lines += ["предложенная раскладка — поправьте и сохраните в этот файл:", suggest(tables, relations)]
    return "\n".join(lines)


def main() -> None:
    svgkit.utf8_output()
    parser = argparse.ArgumentParser(description="The picture of a database from the DBML of its document.")
    parser.add_argument("document", type=Path)
    parser.add_argument("--layout", type=Path, action="append", default=[])
    parser.add_argument("--project", default="")
    args = parser.parse_args()
    try:
        source = args.document.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"✗ {args.document}: не читается: {e}")
    tables, relations, errors = read_schema(source)
    if not tables:
        errors.append("нет ни одной таблицы в блоках ```dbml")
    if errors:
        sys.exit("\n".join(f"✗ {args.document}: {e}" for e in errors))
    beside = sorted((args.document.parent / "diagrams").glob("er*.layout.json"))
    beside = [p for p in beside if re.fullmatch(r"er(-.+)?\.layout\.json", p.name)]
    layouts = args.layout or beside
    if not layouts:
        sys.exit(hint(args.document, tables, relations))

    code = 0
    for path in layouts:
        found = re.fullmatch(r"er(?:-(.+))?\.layout\.json", path.name)
        wrong = "имя раскладки: er.layout.json или er-<группа>.layout.json"
        columns, error, words = read_layout(path) if found else (None, wrong, "")
        if not error:
            listed = [t for c in columns for t in c]
            extra = [t for t in listed if t not in tables]
            missing = [] if found[1] else [t for t in tables if t not in listed]
            error = "; ".join(filter(None, [
                f"нет таблиц документа: {', '.join(missing)}" if missing else "",
                f"есть таблицы, которых нет в документе: {', '.join(extra)}" if extra else ""]))
        if error:
            print(f"✗ {path}: {error}")
            code = 1
            continue
        group = found[1]
        svg = path.with_name(f"er-{group}.svg" if group else "er.svg")
        project = args.project or svgkit.previous_project(svg)
        if not project:
            print(f'✗ {svg}: не назван проект: добавьте --project "<название>"')
            code = 1
            continue
        full = bool(group) or len(tables) <= FULL_UP_TO
        title = "Схема базы данных" + (f": {words or group}" if group else "")
        svg.write_text(draw(tables, relations, columns, full, title, project), encoding="utf-8")
        inside = sum(r["child"] in listed and r["parent"] in listed for r in relations)
        print(f"{svg}: таблиц {len(listed)}, связей {inside}" + ("" if full else ", показаны только ключи"))
        code |= svgkit.report(svg, docs=(args.document,), names=listed)

    if len(tables) > FULL_UP_TO:
        grouped: dict = {}
        for path in beside + args.layout:
            if path.name != "er.layout.json":
                for column in read_layout(path)[0] or []:
                    grouped.update(dict.fromkeys(column))
        left = [t for t in tables if t not in grouped]
        if left:
            print(f"! таблицы не вошли ни в одну группу er-<группа>.layout.json: {', '.join(left)}")
    sys.exit(code)


if __name__ == "__main__":
    main()
