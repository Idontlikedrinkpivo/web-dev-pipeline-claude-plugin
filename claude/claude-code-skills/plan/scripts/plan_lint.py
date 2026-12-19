#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check a plan's mechanics before plan-review reads it — what code can decide, so no reviewer round is spent on it.

    python3 plan_lint.py documentation/plans/<version>/plan.md [--repo <dir>]

Errors (exit 1), one line each with the unit and what to fix:
  - a U-id used twice; a unit without one of the fields Документы, Файлы, Образец, Зависит от, Параллельно,
    Сложность, Почему, Исполнитель, Вложенный, or with an empty or missing «Тестовые сценарии» or «Проверка»
    paragraph (`work` refuses such a unit at its readiness gate, so the plan must not pass here);
  - Сложность other than 0 / Low / Mid / High; Исполнитель not in executor-catalog → assignable-implementers.md
    (impl-critical is never written); Вложенный other than `—` or mechanical-worker; impl-ui with a Вложенный;
  - Файлы under `.claude/` with an Исполнитель other than «родительская сессия», or together with files outside it; that
    name on any other unit (plan → references/writer.md → Step 6);
  - a unit citing a row of security-audit.md graded below Mid (executor-catalog → references/plan-complexity.md);
  - Зависит от naming a unit the plan does not have, or a cycle;
  - two units with Параллельно yes, neither depending on the other, that list the same file;
  - Образец naming a path that is neither in the repository nor in any unit's Файлы;
  - a model name (opus, sonnet, haiku, gpt-…) anywhere in a unit;
  - Документы citing an FR / BR / NFR / UC id the requirements do not have, or an operationId the API lacks;
  - no unit «Обновление поверх v<prev>» while the branch adds a migration since the last tag v<prev>
    (plan → references/writer.md → Step 2, «Upgrade over the last release»).
Warnings (exit 0 when only these):
  - an acceptance criterion of a use case the plan cites that no unit names in Документы or Тестовые сценарии;
  - two or more grade-0/Low units whose Файлы is the same single file — merge them (the orchestrator's cost per
    unit is fixed; plan → references/writer.md → Step 2);
  - the three largest units, when their Файлы list more than 8 existing files over 4,000 lines — a look at whether each
    is one commit (same step). One line, not one per unit: a warning on 60 units of 70 pointed at none;
  - a screen the plan builds whose spec has rows of «Ошибки ответов» (those the screen answers itself) or «Фокус» that no
    scenario names; a spec that existed at the last release tag is checked by its new and changed rows only;
  - no unit has the row «Мутации» — a plan from before 1.2.310: `work` then picks the places itself.
Мутации other than `—` or one of the four kinds (plan → references/writer.md → Step 4) is an error.

Those two rules skip a unit already committed (its `Plan-Unit:` trailer is in the branch): a plan from before them runs on.

The repository is read at its current state (--repo, default the plan's repository): run it before work starts.
Standard library only; the plan format is plan → references/plan-template.md.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

UNIT = re.compile(r"^###\s+U(\d+)\.\s*(.*)$", re.M)
ROW = re.compile(r"^\|\s*\*\*([^*|]+)\*\*\s*\|(.*)\|\s*$", re.M)
REQUIRED = ["Документы", "Файлы", "Образец", "Зависит от", "Параллельно", "Сложность", "Почему", "Исполнитель",
            "Вложенный"]
# The unit's body paragraphs `work` needs besides the table: «**Тестовые сценарии**» and «**Проверка**», each with text
# after it («none — <reason>» counts) before the next bold paragraph or heading.
BODY_REQUIRED = ["Тестовые сценарии", "Проверка"]
PARA = re.compile(r"^\*\*([^*\n]+)\*\*[ \t]*[—–:-]?[ \t]*", re.M)
GRADES = {"0", "Low", "Mid", "High"}
PARENT = "родительская сессия"     # writes `.claude/`: the host refuses a nested session and its agents there
SILENT = r"(?:разбор внешних данных|важн\w+ расч[её]т\w*|права доступа|переход\w* статус\w*)"   # where a mutation run pays
PATH = re.compile(r"`([\w./@+-]+/[\w./@*+-]+|[\w-]+\.[\w.]+)`")
MODEL = re.compile(r"\b(?:opus|sonnet|haiku|fable|gpt-\d[\w.-]*)\b", re.I)
REQ_ID = re.compile(r"\b(FR|BR|NFR|UC)-(\d+)(?:\.\d+)?\b")
OPID = re.compile(r"\bapi\s+`([A-Za-z_]\w*)`")


def units(text: str) -> list[dict]:
    out = []
    marks = list(UNIT.finditer(text))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        nxt = re.search(r"^#{1,3}\s", text[m.end():end], re.M)
        block = text[m.end(): m.end() + nxt.start()] if nxt else text[m.end():end]
        fields = {k.strip(): v.strip() for k, v in ROW.findall(block)}
        out.append({"id": int(m.group(1)), "title": m.group(2), "block": block, "f": fields, "p": paragraphs(block),
                    "line": text[: m.start()].count("\n") + 1})
    return out


def paragraphs(block: str) -> dict[str, str]:
    """{name: text} of the bold-led paragraphs below the unit's table («**Цель** — …», «**Тестовые сценарии**\n- …»)."""
    marks = list(PARA.finditer(block))
    out = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(block)
        out[m.group(1).strip()] = block[m.end():end].strip()
    return out


def deps_of(u: dict) -> set[int]:
    return {int(x) for x in re.findall(r"\bU(\d+)\b", u["f"].get("Зависит от", ""))}


def closure(by_id: dict, n: int) -> set[int]:
    """Every unit n depends on, directly or through others."""
    seen, stack = set(), list(deps_of(by_id[n])) if n in by_id else []
    while stack:
        d = stack.pop()
        if d in seen or d not in by_id:
            continue
        seen.add(d)
        stack.extend(deps_of(by_id[d]))
    return seen


def files_of(u: dict) -> set[str]:
    return {p.rstrip("/") for p in PATH.findall(u["f"].get("Файлы", ""))}


def covers(listed: set[str], path: str) -> bool:
    return any(path == p or path.startswith(p + "/") or (("*" in p) and Path(path).match(p)) for p in listed)


def known_path(repo: Path, p: str, planned: set[str]) -> bool:
    """A path in the repository, a file some unit of the plan lists (it will exist), or — written as a bare file
    name — any tracked or planned file of that name."""
    if (repo / p).exists() or covers(planned, p.rstrip("/")) or any(q.startswith(p.rstrip("/") + "/") for q in planned):
        return True
    if Path(p).name in planned:  # «`dir/a.ts`, `b.ts`» — a sibling written by its name alone
        return True
    if "/" not in p:
        if any(Path(q).name == p for q in planned):
            return True
        r = subprocess.run(["git", "-C", str(repo), "ls-files", f"*/{p}", p], capture_output=True, text=True)
        return bool(r.stdout.strip())
    return False


def assignable(skills: Path) -> set[str]:
    f = skills / "executor-catalog" / "references" / "assignable-implementers.md"
    text = f.read_text(encoding="utf-8") if f.exists() else ""
    part = text.split("## Implementer", 1)[-1].split("## Nested", 1)[0]
    return set(re.findall(r"^\|\s*`([\w-]+)`", part, re.M)) or {"mechanical-worker", "impl-lite", "impl-medium",
                                                                 "impl-hard", "impl-ui"}


def requirement_ids(docs: Path) -> set[str]:
    ids: set[str] = set()
    for f in (docs / "requirements").rglob("*.md") if (docs / "requirements").is_dir() else []:
        ids.update(f"{a}-{b}" for a, b in REQ_ID.findall(f.read_text(encoding="utf-8", errors="replace")))
    return ids


def operation_ids(docs: Path) -> set[str]:
    out: set[str] = set()
    for f in (docs / "api").rglob("*.y*ml") if (docs / "api").is_dir() else []:
        out.update(re.findall(r"operationId:\s*['\"]?(\w+)", f.read_text(encoding="utf-8", errors="replace")))
    return out


def upgrade_needed(repo: Path) -> str:
    """The last release tag when this branch adds a file under documentation/db/migrations/ since it, else ""."""
    run = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True).stdout.strip()
    tag = run("describe", "--tags", "--abbrev=0", "--match", "v[0-9]*")
    if not tag:
        return ""
    added = run("diff", "--name-only", "--diff-filter=A", f"{tag}...HEAD", "--", "documentation/db/migrations")
    return tag if added else ""


SCREEN = re.compile(r"\bS-(\d+)\b")
SCREEN_RANGE = re.compile(r"\bS-(\d+)\s*(?:…|\.\.\.?|–|—)\s*S-(\d+)\b")
# Words of a «Когда» cell that say nothing about which row it is.
COMMON_WORDS = ("посл", "экра", "пане", "откр", "закр", "оста", "кноп", "фоку", "стро", "отве", "пока")


def screens_of(u: dict) -> set[int]:
    cited = u["f"].get("Документы", "")
    out = {int(n) for n in SCREEN.findall(cited)}
    for a, b in SCREEN_RANGE.findall(cited):
        out.update(range(int(a), int(b) + 1))
    return out


def table_rows(text: str, start: str) -> list[list[str]]:
    """The body rows of the first table after the line that starts with `start`; [] when there is none."""
    rows, on, seen = [], False, False
    for line in text.splitlines():
        if not on:
            on = line.startswith(start)
        elif line.lstrip().startswith("|"):
            seen = True
            rows.append([c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))])
        elif seen or line.startswith("## "):
            break
    return [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]


def error_rows(text: str) -> list[list[str]]:
    return [r for r in table_rows(text, "## Ошибки ответов")
            if len(r) >= 3 and "`" in r[0] and not r[2].lower().startswith("общий обработчик")]


def missing_rows(now: str, before: str, us: list[dict]) -> list[str]:
    """The rows of «Ошибки ответов» and «Фокус» of one spec that no scenario line of these units names; rows the last
    release already had word for word are left out. A line may leave the operation out («ответ 409 BOOKING_OVERLAP →
    …») when its unit names it and the line's condition names no other."""
    said = [(s, u["block"]) for u in us for s in u["p"].get("Тестовые сценарии", "").splitlines()]
    lines = [s for s, _ in said]
    out = []
    old = error_rows(before)
    rows = error_rows(now)
    operation = lambda row: re.sub(r"[`\s]", "", row[0]).split(",")[0]
    other = lambda s: re.search(r"`[a-z]+[A-Z]\w*`", s.split("→")[0])   # an operation in the condition, not the outcome
    for r in rows:
        if r in old:
            continue
        op = operation(r)
        num = re.search(r"\b[1-5]\d\d\b", r[1])
        name = re.search(r"\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b", r[1])
        twins = [x for x in rows if x[0] == r[0] and num and re.search(rf"\b{num.group()}\b", x[1])]
        if num and num.group().startswith("2"):      # a good answer that carries a failure: named by its field's value
            words = re.findall(r"\b[a-z]+_[a-z_]+\b", r[1])
            shared = " ".join(x[1] for x in twins if x is not r)
            keys = [w for w in words if not re.search(rf"\b{w}\b", shared)] or words or [num.group()]
        elif name and len(twins) > 1:
            keys = [name.group()]
        elif num:
            keys = [num.group()] + ([name.group()] if name else [])
        else:
            keys = ["сет", "нет ответ", "без ответ"]
        if not any((op in s or (op in block and not other(s))) and any(k in s.lower() or k in s for k in keys)
                   for s, block in said):
            label = keys[0] if num or name else "нет ответа"
            out.append(f"{op} {label}")
    old = table_rows(before, "**Фокус**")
    focus = [s.lower() for s in lines if "фокус" in s.lower()]
    for r in table_rows(now, "**Фокус**"):
        if r in old or len(r) < 2:
            continue
        when = r[0].lower()
        marks = re.findall(r"\bm\d+\b|эл\. \d+", when)
        stems = {w[:4] for w in re.findall(r"[а-яёa-z]{4,}", when)} - set(COMMON_WORDS)
        if not any(any(re.search(re.escape(m) + r"\b", s) for m in marks) or any(re.search(r"\b" + re.escape(x), s) for x in stems)
                   for s in focus):
            out.append("фокус «" + (r[0] if len(r[0]) <= 50 else r[0][:49] + "…") + "»")
    return out


def screen_rows(repo: Path, docs: Path, us: list[dict]) -> list[str]:
    """One warning per screen of the plan whose spec has rows no scenario names (plan → references/writer.md → Step 4)."""
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)
    tag = git("describe", "--tags", "--abbrev=0", "--match", "v[0-9]*").stdout.strip()
    out = []
    for spec in sorted((docs / "ui").rglob("screen-specs/**/S-*.md")) if (docs / "ui").is_dir() else []:
        n = re.match(r"S-(\d+)\b", spec.name)
        mine = [u for u in us if n and int(n.group(1)) in screens_of(u)]
        if not any(u["f"].get("Исполнитель", "").strip("` ") == "impl-ui" for u in mine):
            continue
        before = git("show", f"{tag}:./{spec.relative_to(repo).as_posix()}").stdout if tag else ""
        missing = missing_rows(spec.read_text(encoding="utf-8", errors="replace"), before, mine)
        if missing:
            more = f" и ещё {len(missing) - 12}" if len(missing) > 12 else ""
            out.append(f"S-{n.group(1)}: в сценариях нет строк ТЗ на экран ({len(missing)}) — {'; '.join(missing[:12])}{more}: "
                       "сценарий называет операцию с кодом или «фокус» со словами строки (plan → references/writer.md → Step 4)")
    return out


def main() -> None:
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    plan = Path(args[0]).resolve()
    text = plan.read_text(encoding="utf-8")
    repo = Path(args[args.index("--repo") + 1]).resolve() if "--repo" in args else Path(
        subprocess.run(["git", "-C", str(plan.parent), "rev-parse", "--show-toplevel"], capture_output=True,
                       text=True).stdout.strip() or plan.parents[3])
    docs = repo / "documentation" if (repo / "documentation").is_dir() else plan.parents[2]
    skills = Path(__file__).resolve().parents[2]
    us = units(text)
    by_id = {u["id"]: u for u in us}
    errors: list[str] = []
    warnings: list[str] = []
    err = lambda u, msg: errors.append(f"U{u['id']} (строка {u['line']}): {msg}")

    prev = upgrade_needed(repo)
    if prev and us and not any(re.search(r"поверх\s+v?\d", u.get("title", ""), re.I) for u in us):
        errors.append(f"нет задачи «Обновление поверх {prev}»: в итерации новые миграции, а релиз {prev} уже есть — "
                      "последней перед подъёмом версии поставьте установку поверх него с проверкой, что данные "
                      "сохранились (plan → references/writer.md → Step 2)")
    seen: set[int] = set()
    for u in us:
        if u["id"] in seen:
            err(u, "этот номер уже есть у другой задачи")
        seen.add(u["id"])
    names = assignable(skills)
    planned = set().union(*(files_of(u) for u in us)) if us else set()
    done = set(re.findall(rf"^Plan-Unit:\s*{re.escape(plan.parent.name)}/U(\d+)\s*$", subprocess.run(
        ["git", "-C", str(repo), "log", "--format=%B", "--grep=^Plan-Unit:"], capture_output=True, text=True).stdout, re.M))
    for u in us:
        f = u["f"]
        missing = [k for k in REQUIRED if k not in f]
        if missing:
            err(u, "нет полей: " + ", ".join(missing))
        if "Образец" in f and not f["Образец"].strip(" `"):
            err(u, "Образец пуст — путь образца или «— first of its kind»")
        for k in BODY_REQUIRED:
            if k not in u["p"]:
                err(u, f"нет абзаца «{k}»")
            elif not u["p"][k]:
                err(u, f"абзац «{k}» пуст" + (" — для задачи без поведения «none — <причина>»"
                                               if k == "Тестовые сценарии" else ""))
        g = f.get("Сложность", "").split()[0] if f.get("Сложность") else ""
        if "Сложность" in f and g not in GRADES:
            err(u, f"Сложность «{f['Сложность']}» — допустимо 0, Low, Mid, High")
        ex = f.get("Исполнитель", "").strip("` ")
        own = {p for p in files_of(u) if p.startswith(".claude/") and not p.startswith(".claude/worktrees")}
        if str(u["id"]) not in done:
            if own and ex != PARENT:
                err(u, f"«Файлы» в `.claude/` ({sorted(own)[0]}) — Исполнитель «{PARENT}»: подсессии и её исполнителям "
                       "приложение туда писать не даёт (plan → references/writer.md → Step 6)")
            if own and own != files_of(u):
                err(u, "файлы из `.claude/` и остальные — в разных задачах: их пишут разные сессии")
            if "security-audit.md" in f.get("Документы", "") and g in ("0", "Low"):
                err(u, f"исправление по аудиту безопасности — не ниже Mid, а стоит {g} (executor-catalog → plan-complexity.md "
                       "→ Grading a fix plan)")
        if ex == PARENT and not own:
            err(u, f"Исполнитель «{PARENT}» — только для файлов в `.claude/`")
        if "Исполнитель" in f and ex not in names and ex != PARENT:
            err(u, f"Исполнитель «{ex}» не из executor-catalog → assignable-implementers.md ({', '.join(sorted(names))})")
        silent = f.get("Мутации", "").strip("` ")
        if silent not in ("", "—", "-") and not re.match(SILENT, silent, re.I):
            err(u, f"Мутации «{silent[:60]}» — допустимо «—» или: разбор внешних данных, важный расчёт, права доступа, "
                   "переходы статусов — и файл")
        nested = f.get("Вложенный", "").strip("` ")
        if "Вложенный" in f and nested not in ("—", "-", "", "mechanical-worker"):
            err(u, f"Вложенный «{nested}» — допустимо «—» или mechanical-worker")
        if ex in ("impl-ui", PARENT) and nested == "mechanical-worker":
            err(u, f"у {ex} Вложенный — «—»")
        for d in sorted(deps_of(u)):
            if d not in by_id:
                err(u, f"Зависит от U{d}, а такой задачи в плане нет")
        if u["id"] in closure(by_id, u["id"]):
            err(u, "зависимости замкнуты в цикл")
        m = MODEL.search(u["block"])
        if m:
            err(u, f"в задаче названа модель «{m.group(0)}» — план называет исполнителей, не модели")
        for p in PATH.findall(f.get("Образец", "")):
            if not known_path(repo, p, planned):
                err(u, f"Образец `{p}` — такого файла нет ни в репозитории, ни в «Файлах» какой-либо задачи плана")

    for i, a in enumerate(us):
        for b in us[i + 1:]:
            if not (a["f"].get("Параллельно", "").lower().startswith("yes")
                    and b["f"].get("Параллельно", "").lower().startswith("yes")):
                continue
            if a["id"] in closure(by_id, b["id"]) or b["id"] in closure(by_id, a["id"]):
                continue
            common = files_of(a) & files_of(b)
            if common:
                errors.append(f"U{a['id']} и U{b['id']}: обе «Параллельно: yes», не зависят друг от друга и правят "
                              f"один файл — {', '.join(sorted(common))}")

    # Unit size (plan → references/writer.md → Step 2): small units of one file cost a fixed orchestrator share each;
    # a unit over the executor's context degrades it. Warnings: `work` must still run on the plan.
    by_file: dict[str, list[int]] = {}
    for u in us:
        g = (u["f"].get("Сложность", "").split() or [""])[0]
        fs = files_of(u)
        if g in ("0", "Low") and len(fs) == 1:
            by_file.setdefault(next(iter(fs)), []).append(u["id"])
    for path, ids in sorted(by_file.items()):
        if len(ids) > 1:
            warnings.append(f"задачи {', '.join(f'U{i}' for i in ids)} — сложности 0/Low с одним и тем же файлом "
                            f"{path}: слейте их в одну (plan → references/writer.md → Step 2)")
    big = []
    for u in us:
        existing = [repo / p for p in files_of(u) if "*" not in p and (repo / p).is_file()]
        lines = sum(len(f.read_bytes().splitlines()) for f in existing)
        if len(existing) > 8 and lines > 4000:
            big.append((lines, len(existing), u["id"]))
    if big:
        warnings.append("самые большие задачи: " + ", ".join(f"U{i} — {n} файлов, {x} строк" for x, n, i in
                                                             sorted(big, reverse=True)[:3])
                        + " — проверьте, что каждая это один коммит (plan → references/writer.md → Step 2)")
    if us and not any("Мутации" in u["f"] for u in us):
        warnings.append("ни у одной задачи нет строки «Мутации» (plan → references/writer.md → Step 4)")

    try:
        warnings.extend(screen_rows(repo, docs, us))
    except (OSError, ValueError) as e:  # a hint; never let it hide the errors above
        warnings.append(f"строки ТЗ на экраны не сверены: {e}")

    req, ops = requirement_ids(docs), operation_ids(docs)
    for u in us:
        cited = u["f"].get("Документы", "")
        if req:
            for a, b in REQ_ID.findall(cited):
                if f"{a}-{b}" not in req:
                    err(u, f"Документы: {a}-{b} — такого номера в требованиях нет")
        if ops:
            for op in OPID.findall(cited):
                if op not in ops:
                    err(u, f"Документы: операции `{op}` в API нет")

    srs = docs / "requirements" / "srs" / "srs.md"
    if srs.exists():
        sys.path.insert(0, str(skills / "ui-test-cases" / "scripts"))
        try:
            from check_coverage import srs_criteria
            named = "\n".join(u["f"].get("Документы", "") + "\n" + u["block"].split("**Тестовые сценарии**")[-1]
                              for u in us)
            cited_ucs = {f"UC-{n}" for n in re.findall(r"\bUC-(\d+)\b", text)}
            for key in srs_criteria(srs):
                uc, ac = key.split(" ", 1)
                if uc in cited_ucs and not re.search(rf"{uc}\b[^\n]*{re.escape(ac)}(?![\w-])|(?<![\w-]){re.escape(ac)}(?![\w-])[^\n]*{uc}\b", named):
                    warnings.append(f"{key}: сценарий есть в плане, а этот критерий не назван ни одной задачей")
        except Exception as e:  # coverage is a hint; never let it hide the errors above
            warnings.append(f"покрытие критериев не проверено: {e}")

    for e in errors:
        print("✗", e)
    for w in warnings:
        print("⚠", w)
    print(f"plan_lint: задач {len(us)}, ошибок {len(errors)}, предупреждений {len(warnings)}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
