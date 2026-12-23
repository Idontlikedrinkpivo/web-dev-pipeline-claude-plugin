#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The open questions of every document, grouped by the stage they are addressed to — so a stage sees the questions
another document's writer left for it, while each question stays in its own document's file.

    python3 open_questions.py <project dir> [--for <этап>] [--pending]

Reads every `documentation/**/open-questions.md` (not `_web-docs/`; `plans/<version>/` included): every
«| Вопрос | Класс |» table of a file, the columns found by their headers (beside «Класс», a header that only starts
with «Вопрос» counts too), and every question block of the business
requirements (`<!-- ce-question: OQ-n; class: …; source: … -->`, the fields by name in any order;
the question is the first non-empty line after the marker). Lines inside ``` and ~~~ blocks are examples and are not
read; «\\|» does not split a cell. The class is the addressee (doc-versioning → Открытые вопросы): «Блокирует старт»
(with or without «· решает: <этап>» — a block for every stage either way); «Решить при: <этап>» — схема БД, API,
архитектура, макеты, ТЗ на экраны, тест-кейсы, план, разработка, релиз, эксплуатация, in any case, a final dot
allowed; «Отложено»; «Решено: <где>» — kept for history, never printed; a row whose other cell («Сейчас») starts with
«Решено» is settled too, whatever its Класс says. The legacy «Можно решить при архитектуре» reads as
«Решить при: архитектура».

Anything else reaches no stage, so it is never dropped: the group «класс не распознан», first in every mode, holds
`<file>:<line>\t<question> — <what is wrong>` — an unknown class or stage, an empty class, «Решено» with no place, a row
shorter than the Класс column, a marker without class, source, OQ-id or text, a ``` block never closed.

  no flag     every open row grouped by addressee: the addressee on a line of its own, then `<file>\t<question>`
              lines; «класс не распознан», then blocks, then the stages in chain order, then «Отложено».
  --for X     the rows for stage X: «класс не распознан»; then «спросить пользователя» — the rows of the next two groups
              that the user put off, `<file>\t<question> — <class>`, blocks first; then «Блокирует старт» (they block
              every stage) and «Решить при: X» without those rows. `нераспознанных строк: M` when there are any; the
              last line `вопросов для «X»: N` counts the last three groups — an unrecognized row is in N only when it
              also stands in one of them.
  --pending   one line per addressee: `Решить при: архитектура — 3 (requirements/srs/open-questions.md, …)`.

Who put a question off is its source: in brackets in a table's question — «(допрос, …)», «(ревью …)», «(отложил
пользователь, …)», «(спросить пользователя, …)», also after another source and a «;» — and the same words in a marker's
`source:`, where the older `discussion` means the user too. «(просьба пользователя, …)» is a wish already stated, not a
question put off.

<file> is relative to documentation/. No question files — nothing printed. A «Вопрос» table without a Класс column
is one line on stderr and is skipped (doc_check.py reports it as a problem). Exit 0 whatever is found — the caller
decides; 2 for a stage name outside the list. Importable: `parse(text, rel)` (doc_check.py), `collect(root)`,
`pending(rows)`, `STAGE_NO` (where_am_i.py, close_iteration.py). Python 3.9+, standard library only.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import NamedTuple

BLOCKS = "Блокирует старт"
LATER = "Отложено"
SOLVED = "Решено"
AT = "Решить при:"
UNKNOWN = "класс не распознан"
ASK = "спросить пользователя"
LEGACY_ARCH = "Можно решить при архитектуре"
# addressee stage -> its id: only the order is used, and it is the same in every order of the chain; where_am_i.py turns an
# id into the number a person sees (place)
STAGE_NO = {"схема БД": 3, "API": 4, "архитектура": 5, "макеты": 7, "ТЗ на экраны": 8, "тест-кейсы": 9,
            "план": 11, "разработка": 12, "релиз": 15, "эксплуатация": 16}
MARKER = re.compile(r"<!--\s*ce-question:")
MARKER_FIELD = re.compile(r"\s*([a-z][a-z_-]*)\s*:(.*)", re.S)
MARKER_ID = re.compile(r"\s*OQ-[\w.-]+\s*$")
BY_USER = r"(?:допрос|ревью|отложил\s+пользователь|спросить\s+пользователя)\b"   # the source of a row the user put off
ASK_CELL = re.compile(r"[(;]\s*" + BY_USER, re.I)   # «(UC-3 (основной); допрос, …)» too
ASK_SOURCE = re.compile(r"(?:^|;)\s*(?:" + BY_USER + r"|discussion\b)", re.I)
FENCE = re.compile(r" {0,3}(`{3,}(?=[^`]*$)|~{3,})")
TABLE_LINE = re.compile(r" {0,3}\|")


class Row(NamedTuple):
    file: str        # relative to documentation/
    question: str
    addressee: str | None  # «Блокирует старт», a stage of STAGE_NO, «Отложено», UNKNOWN; None for a settled row
    stage: int | None  # the addressee's id; 0 for «Блокирует старт»; None for the rest
    line: int = 0    # of the table row or the marker
    cls: str = ""    # the class as written
    error: str = ""  # what is wrong with the row, "" when nothing is
    ask: bool = False  # the user put it off: the stage asks them instead of settling it


class Parsed(NamedTuple):
    rows: list[Row]      # every question row and marker, settled and broken ones included
    text: str            # the file with the lines of ``` and ~~~ blocks emptied
    markers: bool        # the file has ce-question markers
    tables: bool         # the file has a table of any kind
    no_class: list[int]  # header lines of «Вопрос» tables without a Класс column


def stage_name(text: str) -> str | None:
    """A stage of STAGE_NO named in text, matched without case: «api.» → «API»."""
    t = text.strip().rstrip(". ").lower()
    return next((s for s in STAGE_NO if s.lower() == t), None)


def classify(cls: str) -> tuple[str | None, int | None, str]:
    """(addressee, stage id, what is wrong) of a class; the addressee is None for a settled one."""
    c = cls.strip()
    low = c.lower()
    short = c if len(c) <= 60 else c[:59] + "…"
    if not c:
        return UNKNOWN, None, "пустой класс"
    if low.startswith(SOLVED.lower()):
        if re.match(r"решено\s*[:,;(—–-].*\w", low):
            return None, None, ""
        return UNKNOWN, None, f"«{short}» без места: где записан ответ"
    if low.startswith(BLOCKS.lower()):   # the block holds whatever follows it
        tail = re.search(r"·\s*решает\s*:([^·]*)", c, re.I)
        if tail and not stage_name(tail.group(1)):
            return BLOCKS, 0, f"этап «{tail.group(1).strip()[:40]}» в «· решает:» не из списка"
        return BLOCKS, 0, ""
    if low.startswith(LEGACY_ARCH.lower()):
        return "архитектура", STAGE_NO["архитектура"], ""
    if low.startswith(AT.lower()):
        given = c[len(AT):].strip()
        s = stage_name(given)
        if s:
            return s, STAGE_NO[s], ""
        return UNKNOWN, None, f"этап «{given[:40]}» не из списка" if given else f"«{AT}» без этапа"
    if low.rstrip(". ") == LATER.lower():
        return LATER, None, ""
    return UNKNOWN, None, f"класс «{short}» не из списка"


def cells(line: str) -> list[str]:
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    return [x.strip() for x in re.split(r"(?<!\\)\|", s)]


def unfenced(lines: list[str]) -> tuple[list[str], int]:
    """The lines with the ``` and ~~~ blocks emptied; the line of a block never closed, else 0."""
    out, fence, at = [], "", 0
    for n, line in enumerate(lines, 1):
        m = FENCE.match(line)
        if fence:
            if m and m.group(1).startswith(fence) and not line[m.end():].strip():
                fence = ""
            out.append("")
        elif m:
            fence, at = m.group(1), n
            out.append("")
        else:
            out.append(line)
    return out, at if fence else 0


def columns(head: list[str]) -> tuple[int, int | None] | None:
    """(the question column, the Класс column) of a header of a question table; None for any other row."""
    names = [h.strip("*_ ") for h in head]
    k = names.index("Класс") if "Класс" in names else None
    if "Вопрос" in names:
        return names.index("Вопрос"), k
    q = next((i for i, h in enumerate(names) if h.startswith("Вопрос")), None)
    return None if q is None or k is None else (q, k)


def is_rule(row: list[str]) -> bool:
    return any("-" in c for c in row) and all(re.fullmatch(r"[:\- ]*", c) for c in row)


def table_rows(lines: list[str], rel: str, out: list, no_class: list) -> None:
    cols, inside = None, False
    for i, line in enumerate(lines):
        if not TABLE_LINE.match(line):
            cols, inside = None, False
            continue
        row = cells(line)
        if is_rule(row):
            continue
        head = columns(row)
        # a header opens a block of table lines, or stands above its own «|---|» when two tables touch
        if head and (not inside or (i + 1 < len(lines) and is_rule(cells(lines[i + 1])))):
            cols, inside = head, True
            if head[1] is None:
                no_class.append(i + 1)
                cols = None
            continue
        inside = True
        if not cols or not any(row):
            continue
        q, k = cols
        question = row[q] if len(row) > q else ""
        cls = row[k] if len(row) > k else ""
        if any(x.startswith(SOLVED) for j, x in enumerate(row) if j not in (q, k)):   # «Решено: …» in «Сейчас»
            who = None, None, ""
        elif len(row) <= k:
            who = UNKNOWN, None, "строка короче столбца «Класс»"
        else:
            who = classify(cls)
        out.append(Row(rel, question, who[0], who[1], i + 1, cls, who[2],
                       bool(ASK_CELL.search(question))))


def marker_fields(body: str) -> tuple[str, dict]:
    """(the OQ-id, the fields by name) of a ce-question marker, in whatever order they are written."""
    qid, fields, last = "", {}, ""
    for part in body.split(";"):
        m = MARKER_FIELD.match(part)
        if m:
            last = m.group(1)
            fields[last] = m.group(2).strip()
        elif MARKER_ID.match(part):
            qid, last = part.strip(), ""
        elif last:   # a «;» inside a value: «Решено: a.md; b.md»
            fields[last] += ";" + part.rstrip()
    return qid, fields


def after_marker(text: str) -> str:
    """The question under a marker: the first non-empty line, a heading or plain text, before the next marker."""
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("<!--"):
            if MARKER.match(s):
                break
        elif s.startswith("|"):
            break
        elif s and not re.fullmatch(r"[-*_]{3,}", s):
            return s.lstrip("#").strip()
    return ""


def marker_rows(text: str, rel: str, out: list) -> bool:
    """The business requirements' question blocks (brainstorm → business-audience.md)."""
    found = False
    for m in MARKER.finditer(text):
        if text[text.rfind("\n", 0, m.start()) + 1:m.start()].count("`") % 2:
            continue   # the marker's form quoted in a sentence
        found = True
        line = text.count("\n", 0, m.start()) + 1
        end, nxt = text.find("-->", m.end()), text.find("<!--", m.end())
        closed = end >= 0 and not 0 <= nxt < end
        if not closed:
            end = text.find("\n", m.end())
            end = len(text) if end < 0 else end
        qid, fields = marker_fields(text[m.end():end])
        title = after_marker(text[end + 3 if closed else end:])
        cls = fields.get("class", "")
        who = classify(cls) if cls else (UNKNOWN, None, "в метке нет class")
        wrong = [who[2], "" if fields.get("source") else "в метке нет source", "" if qid else "в метке нет OQ-id",
                 "" if title else "после метки нет текста вопроса", "" if closed else "метка не закрыта «-->»"]
        out.append(Row(rel, ". ".join(x for x in (qid, title) if x), who[0], who[1], line, cls,
                       "; ".join(x for x in wrong if x), bool(ASK_SOURCE.search(fields.get("source", "")))))
    return found


def parse(text: str, rel: str) -> Parsed:
    """The one reading of a question file: the lists and doc_check.py see the same rows."""
    raw = text.splitlines()
    lines, unclosed = unfenced(raw)
    masked = "\n".join(lines)
    rows: list[Row] = []
    no_class: list[int] = []
    markers = marker_rows(masked, rel, rows)
    table_rows(lines, rel, rows, no_class)
    if unclosed and any(TABLE_LINE.match(x) or MARKER.search(x) for x in raw[unclosed:]):
        rows.append(Row(rel, raw[unclosed - 1].strip(), UNKNOWN, None, unclosed, "",
                        "блок кода не закрыт, вопросы ниже не читаются"))
    return Parsed(sorted(rows, key=lambda r: r.line), masked, markers,
                  any(TABLE_LINE.match(x) for x in (raw if unclosed else lines)), no_class)   # hidden is not absent


def collect(root: Path) -> list[Row]:
    """Every open row of the project's question files, in file order, the unrecognized ones included."""
    doc = root / "documentation"
    out: list[Row] = []
    if not doc.is_dir():
        return out
    for f in sorted(doc.rglob("open-questions.md")):
        if "_web-docs" in f.relative_to(doc).parts:
            continue
        rel = f.relative_to(doc).as_posix()
        parsed = parse(f.read_text(encoding="utf-8", errors="replace"), rel)
        for n in parsed.no_class:
            print(f"open_questions: {rel}:{n}: в таблице вопросов нет столбца «Класс» — пропущена", file=sys.stderr)
        out += [r for r in parsed.rows if r.addressee and (r.question or r.error)]
    return out


def label(name: str) -> str:
    return name if name in (BLOCKS, LATER) or name not in STAGE_NO else f"{AT} {name}"


def order(name: str, stage: int | None) -> tuple:
    if name == UNKNOWN:
        return (0, 0)
    return (1, stage) if stage is not None else (2, 0)


def grouped(rows: list[Row]) -> list[tuple[str, list[Row]]]:
    groups: dict = {}
    for r in rows:
        if r.error:
            groups.setdefault(UNKNOWN, []).append(r)
        if r.addressee != UNKNOWN:   # a broken row with a readable class also stays with its addressee
            groups.setdefault(r.addressee, []).append(r)
    return sorted(groups.items(), key=lambda kv: order(kv[0], kv[1][0].stage))


def pending(rows: list[Row]) -> list[str]:
    """One line per addressee, the unrecognized and then the blocks first: «Решить при: архитектура — 3 (a.md, b.md)»."""
    return [f"{label(name)} — {len(rs)} ({', '.join(dict.fromkeys(r.file for r in rs))})" for name, rs in grouped(rows)]


def show(name: str, rows: list[Row]) -> None:
    if rows:
        print(label(name))
    for r in rows:
        print(f"{r.file}:{r.line}\t{r.question or '(без текста)'} — {r.error}" if name == UNKNOWN
              else f"{r.file}\t{r.question} — {r.cls}" if name == ASK else f"{r.file}\t{r.question}")


def main() -> None:
    args = sys.argv[1:]
    for_stage = None
    if "--for" in args:
        i = args.index("--for")
        given = " ".join(args[i + 1:i + 2])
        for_stage = stage_name(given)
        if not for_stage:
            print(f"open_questions: этап «{given}» не из списка: {', '.join(STAGE_NO)}", file=sys.stderr)
            sys.exit(2)
        del args[i:i + 2]
    root = Path(next((a for a in args if not a.startswith("--")), ".")).resolve()
    rows = collect(root)
    if "--pending" in args:
        for line in pending(rows):
            print(line)
        return
    if for_stage:
        mine = [r for r in rows if r.stage == 0 or r.addressee == for_stage]
        broken = [r for r in rows if r.error]
        show(UNKNOWN, broken)
        show(ASK, sorted((r for r in mine if r.ask), key=lambda r: r.addressee != BLOCKS))
        for name in (BLOCKS, for_stage):
            show(name, [r for r in mine if r.addressee == name and not r.ask])
        if broken:
            print(f"нераспознанных строк: {len(broken)}")
        print(f"вопросов для «{for_stage}»: {len(mine)}")
        return
    for name, rs in grouped(rows):
        show(name, rs)


if __name__ == "__main__":
    main()
