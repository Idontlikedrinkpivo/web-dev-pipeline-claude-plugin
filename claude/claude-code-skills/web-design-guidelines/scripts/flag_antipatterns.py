#!/usr/bin/env python3
"""Flag the UI-code anti-patterns of web-design-guidelines that a text search can find.

usage: python3 flag_antipatterns.py <file or folder> [...]
Exit 0 — nothing flagged; 1 — candidates printed in the skill's report format (grouped by file,
`file:line — UX-n — суть`). Standard library only.

Every line is a candidate, not a finding: the reviewer opens it and keeps it only when the rule
holds there (an `autoFocus` on the one main field of a desktop form is allowed). Patterns that need
judgement — a long list without virtualization, an icon button's name, a form field's label, a
gesture-only action — are not searched; they are read.
Folders are walked for .tsx .jsx .ts .js .vue .svelte .html .css .scss, skipping node_modules,
dist, build, .next, coverage, test and story files.
"""
from __future__ import annotations
import re, sys
from pathlib import Path

EXT = {".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte", ".html", ".css", ".scss"}
SKIP_DIRS = {"node_modules", "dist", "build", ".next", "coverage", ".git", "playwright-report", "test-results"}
SKIP_FILE = re.compile(r"\.(test|spec|stories)\.\w+$")

# (rule, what to say, pattern); a pattern may span lines — the line of its start is reported.
PATTERNS = [
    ("UX-55", "масштабирование запрещено (user-scalable / maximum-scale)",
     re.compile(r"user-scalable\s*=\s*['\"]?(?:no|0)\b|maximum-scale\s*=\s*['\"]?1(?:\.0)?\b")),
    ("UX-19", "вставка заблокирована (onPaste + preventDefault)",
     re.compile(r"onPaste\s*=\s*\{[^}]{0,300}?preventDefault|['\"]paste['\"][^;]{0,300}?preventDefault", re.S)),
    ("UX-19", "type=\"number\" — нужен type=\"text\" с inputmode",
     re.compile(r"type\s*=\s*\{?\s*['\"]number['\"]")),
    ("UX-61", "transition: all — перечислить свойства",
     re.compile(r"transition\s*:\s*all\b|['\"`\s]transition-all\b|transition\s*:\s*['\"]all\b")),
    # A shadow, a ring or a focus-visible rule beside it does not clear the line: forced colours paint none of the
    # shadows, so only the reviewer can say whether the replacement is still seen. `outline-hidden` keeps the outline.
    ("UX-63", "outline снят — проверьте замену, и в высокой контрастности (forced-colors)",
     re.compile(r"(?<![\w-])(?:outline-(?:none|0)(?![\w.-])|outline\s*:\s*['\"`]?(?:none|0(?:px|rem|em)?)(?![\w.%-]))")),
    ("UX-64", "переход по onClick — нужна ссылка <a> / <Link>",
     re.compile(r"onClick\s*=\s*\{[^}]{0,200}?\b(?:navigate\(|router\.push\(|window\.location)", re.S)),
    ("UX-75", "анимированный GIF — видео или статичное изображение",
     re.compile(r"['\"(][^'\"()\s]+\.gif\b", re.I)),
    ("UX-76", "autoFocus — только на десктопе и только на одном главном поле",
     re.compile(r"\bautoFocus\b|\sautofocus\b")),
    ("UX-77", "дата собрана вручную — Intl.DateTimeFormat",
     re.compile(r"getMonth\(\)\s*\+\s*1")),
    ("UX-77", "календарная дата прочитана как полночь UTC — на западе от Гринвича станет вчерашней",
     re.compile(r"new Date\(\s*['\"`]\d{4}-\d{2}-\d{2}['\"`]\s*\)|T00:00:00(?:\.000)?Z")),
    ("UX-77", "часовой пояс сдвигом — нужно имя IANA (Europe/Moscow)",
     re.compile(r"['\"`](?:UTC|GMT)\s?[+−-]\s?\d{1,2}(?::\d{2})?['\"`]")),
]

# Rules about one tag's own attributes: matched against each tag as `tags` reads it, not against the whole text, where
# `[^>]*` would stop at the `>` of an arrow handler. The type may be chosen in place (a «show password» button).
TAG_PATTERNS = [
    ("UX-19", "поле пароля без autocomplete — current-password или new-password",
     re.compile(r"<\w+\b(?=[^>]*\btype\s*=\s*(?:\{?\s*['\"]password['\"]|\{[^{}]*?['\"`]password['\"`]"
                r"|\"[^\"]*'password'))(?![^>]*\bauto[Cc]omplete\b)[^>]*>", re.S)),
    ("UX-64", "<div>/<span> с onClick — нужен <button> или <a>",
     re.compile(r"<(?:div|span)\b[^>]*?\bonClick\s*=", re.S)),
    ("UX-75", "<img> без width и height",
     re.compile(r"<img\b(?![^>]*\bwidth\b[^>]*\bheight\b)(?![^>]*\bheight\b[^>]*\bwidth\b)[^>]*>", re.S)),
]

# One step through a tag. Between attributes a quoted value runs to its quote, over lines; inside braces it is code,
# where a quote with no pair on its line is an apostrophe in text, and a regular expression may hold quotes and braces.
IN_TAG = re.compile(r""""[^"]*"|'[^']*'|(?<=\s)//[^\n]*|(?<=\s)/\*.*?\*/|.""", re.S)
CODE_STRING = r""""(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`"""
CODE_COMMENT = r"(?<![:\w])//[^\n]*|/\*.*?\*/"
CODE_REGEX = r"(?<=[(,=:])/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/"
IN_BRACES = re.compile("|".join((CODE_STRING, CODE_COMMENT, CODE_REGEX, ".")), re.S)


def files(args: list[str]):
    for a in args:
        p = Path(a)
        if p.is_file():
            yield p
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if (f.suffix in EXT and f.is_file() and not SKIP_FILE.search(f.name)
                        and not SKIP_DIRS & set(f.relative_to(p).parts)):
                    yield f


def read_tag(text: str, start: int) -> str | None:
    """The tag that opens at `start`, up to its own `>`; None when what stands there does not read as a tag (a `<`
    of a comparison in code). Every `>` before the end is blanked, and so are braces that hold another tag:
    that tag is read on its own."""
    parts: list[str] = []
    depth, opened, i = 0, 0, start + 1
    while i < len(text):
        m = (IN_BRACES if depth else IN_TAG).match(text, i)
        piece, i = m.group(), m.end()
        if piece == "{":
            if not depth:
                opened = len(parts)
            depth += 1
        elif piece == "}":
            if not depth:
                return None
            depth -= 1
            if not depth and re.search(r"<[A-Za-z]", "".join(parts[opened:])):
                del parts[opened + 1:]
        elif not depth:
            if piece == ">":
                return "<" + "".join(parts).replace(">", " ") + ">"
            if piece in ("<", ";", "(", ")"):   # none of these stands between attributes
                return None
        parts.append(piece)
    return None


def tags(text: str):
    """(start, tag) of every `<name …>`. Where the careful reading fails, the tag ends at the first `>`, unless
    another `<` stands before it."""
    for m in re.finditer(r"<(?=\w)", text):
        tag = read_tag(text, m.start())
        if tag is None:
            short = re.compile(r"<[^<>]*>").match(text, m.start())
            tag = short.group() if short else None
        if tag:
            yield m.start(), tag


def scan(f: Path) -> list[tuple[int, str, str]]:
    text = f.read_text(errors="replace")
    hits = set()
    for rule, what, rx in PATTERNS:
        for m in rx.finditer(text):
            hits.add((text.count("\n", 0, m.start()) + 1, rule, what))
    for start, tag in tags(text):
        for rule, what, rx in TAG_PATTERNS:
            if rx.match(tag):
                hits.add((text.count("\n", 0, start) + 1, rule, what))
    return sorted(hits)


def main():
    if len(sys.argv) < 2:
        print(__doc__.split("\n\n")[0])
        print("usage: python3 flag_antipatterns.py <file or folder> [...]")
        sys.exit(2)
    total = 0
    for f in files(sys.argv[1:]):
        hits = scan(f)
        if not hits:
            continue
        print(f"## {f}\n")
        for line, rule, what in hits:
            print(f"{f}:{line} — {rule} — {what}")
        print()
        total += len(hits)
    print(f"flag-antipatterns: кандидатов {total}")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
