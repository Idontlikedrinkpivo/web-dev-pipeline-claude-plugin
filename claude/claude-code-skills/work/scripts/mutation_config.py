#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write each share of a mutation run its own Stryker config, the progress page's parts.json and the commands to run —
so the details that broke real runs are decided here, not remembered (work → references/health.md → Mutation runs).

    python3 mutation_config.py <spec.json>

spec.json (the session writes it after planning the streams):

    {"version": "2.3.0", "since": "<BASE of the run>", "budget": "8 потоков из 10 ядер",
     "parts": [
       {"name": "Разбор ответа платёжного сервиса", "dir": "backend", "base": "backend/stryker.config.mjs",
        "mutate": ["src/payments/parse-answer.ts", "src/domain/slot.ts:10-31"], "concurrency": 4,
        "mutants": 412},
       {"name": "Права · доля 1", "dir": "backend", "base": "backend/stryker.config.mjs",
        "mutate": ["src/access/rights.ts"], "concurrency": 1,
        "env": {"TEST_DATABASE_URL": "postgresql://…/app_test_mut_1", "S3_BUCKET": "app-test-mut-1"}},
       {"name": "Извлечение текста", "skip": "отдельный процесс — Stryker его не запускает"}]}

`mutate` names files of the units the plan marks «Мутации», relative to `dir`; a range after the name narrows one. From
each only the lines added or changed since `since` are mutated — git says which — so old code never enters the run; a
file with no changed line is dropped, with a line saying so. A test, a screen (.tsx, .jsx, .vue, .svelte) or a style is
refused: mutants there find nothing (work → references/health.md → Where).

For each share it writes, under <git dir>/pipeline-work/<version>/mutation/:
  <slug>.stryker.mjs  the project's own config (`base`, imported) with: one `mutate` list (a repeated --mutate keeps
                      only the last), `inPlace: false` (an interrupted in-place run leaves instrumented files in src),
                      its own `tempDirName` and `incrementalFile` (two processes sharing them remove each other's
                      sandbox and overwrite each other's results), the reporters progress-append-only, clear-text and
                      json with the report in this folder, and its concurrency;
  parts.json          for pipeline/scripts/progress_mutation.py — names, ranges, workers, logs, dry-run counts;
and prints one command per share — its environment, `npx stryker run <config>`, the output to its log — to start in
the background, then the progress command. It refuses a share whose database is shared with another share — also
under another login or spelling of the server — or whose database name has no «test»: every share is checked before the
first file is written. `dir` and `base` count from the repository's root; the progress page is the
project's, found from the folder the command runs in (pipeline/scripts/project_scope.py: several projects — exit 2 with
the question). Standard library only.
"""
from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

from run_check import db_name, db_place

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline" / "scripts"))
import project_scope  # noqa: E402

NOT_HERE = re.compile(r"(?:^|/)(?:tests?|__tests__|e2e)/|\.(?:test|spec)\.[^/]+$|(?:^|/)test_[^/]*\.py$|\.(?:tsx|jsx|vue|svelte|s?css|less)$")


def changed_lines(root: Path, since: str, path: Path) -> list[tuple[int, int]]:
    """The line ranges of the file as it is now that were added or changed since the commit."""
    r = subprocess.run(["git", "-C", str(root), "diff", "-U0", "--no-color", f"{since}...HEAD", "--", str(path)],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"mutation_config: git diff {since}...HEAD — {r.stderr.strip()}")
    out = []
    for m in re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", r.stdout, re.M):
        n = int(m.group(2) or 1)
        if n:
            out.append((int(m.group(1)), int(m.group(1)) + n - 1))
    return out


def scope(root: Path, work: Path, since: str, asked: list[str]) -> tuple[list[str], list[str]]:
    """(the ranges to mutate, the files that changed nothing) — what was asked, cut to the changed lines."""
    ranges, empty = [], []
    for item in asked:
        name, lo, hi = item, 1, 10 ** 9
        m = re.match(r"(.+?):(\d+)-(\d+)$", item)
        if m:
            name, lo, hi = m.group(1), int(m.group(2)), int(m.group(3))
        if NOT_HERE.search(name):
            sys.exit(f"mutation_config: {name} — тест, экран или стиль: мутации только там, где ошибка тихая "
                     "(health.md → Mutation runs → Where)")
        if not (work / name).is_file():
            sys.exit(f"mutation_config: файла {name} нет в {work}")
        cut = [(max(a, lo), min(b, hi)) for a, b in changed_lines(root, since, work / name) if max(a, lo) <= min(b, hi)]
        ranges += [f"{name}:{a}-{b}" for a, b in cut]
        if not cut:
            empty.append(name)
    return ranges, empty


def slug(name: str, i: int) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower().encode("ascii", "ignore").decode()).strip("-")
    return f"{i:02d}-{s}" if s else f"{i:02d}-part"


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    root = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip() or ".")
    home = project_scope.resolve()
    gitdir = Path(subprocess.run(["git", "rev-parse", "--absolute-git-dir"], capture_output=True, text=True).stdout.strip() or ".git")
    version = spec["version"]
    since = spec.get("since", "")
    if not since:
        sys.exit("mutation_config: в spec нет «since» — коммита, с которого начат прогон (BASE): мутируются только "
                 "строки, изменённые после него")
    out = gitdir / "pipeline-work" / version / "mutation"
    dbs: dict[tuple, str] = {}
    scopes: dict[int, tuple[list[str], list[str]]] = {}
    for i, p in enumerate(spec["parts"], 1):   # all of them first: a refusal leaves no half of a run behind
        if p.get("skip"):
            continue
        url = (p.get("env") or {}).get("TEST_DATABASE_URL", "")
        if url:
            if "test" not in db_name(url).lower():
                sys.exit(f"mutation_config: «{p['name']}» — в имени базы «{db_name(url)}» нет «test»")
            if db_place(url) in dbs:
                sys.exit(f"mutation_config: «{p['name']}» и «{dbs[db_place(url)]}» на одной базе — у каждой доли своя "
                         "(health.md → In parallel, each stream with its own data)")
            dbs[db_place(url)] = p["name"]
        if not p.get("mutate"):
            sys.exit(f"mutation_config: у «{p['name']}» нет файлов mutate")
        scopes[i] = scope(root, root / p.get("dir", "."), since, p["mutate"])
    out.mkdir(parents=True, exist_ok=True)
    head_commit = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    parts, commands = [], []
    for i, p in enumerate(spec["parts"], 1):
        if p.get("skip"):
            parts.append({"name": p["name"], "skip": p["skip"]})
            continue
        url = (p.get("env") or {}).get("TEST_DATABASE_URL", "")
        s = slug(p["name"], i)
        work = root / p.get("dir", ".")
        p["mutate"], empty = scopes[i]
        for name in empty:
            print(f"mutation_config: {name} — строки не менялись, в прогон не входит")
        if not p["mutate"]:
            parts.append({"name": p["name"], "skip": "строки не менялись в этом прогоне"})
            continue
        base = (root / p["base"]).resolve() if p.get("base") else None
        cfg = out / f"{s}.stryker.mjs"
        overrides = {
            "mutate": p["mutate"], "inPlace": False, "concurrency": int(p.get("concurrency", 1)),
            "tempDirName": str(out / f"{s}.tmp"), "incremental": True, "incrementalFile": str(out / f"{s}.incremental.json"),
            "reporters": ["progress-append-only", "clear-text", "json"],
            "jsonReporter": {"fileName": str(out / f"{s}.report.json")},
        }
        head = f"import base from {json.dumps(str(base))};\n" if base else "const base = {};\n"
        cfg.write_text("// generated by work/scripts/mutation_config.py — one share of a mutation run; do not edit\n"
                       + head + f"export default {{ ...base, ...{json.dumps(overrides, ensure_ascii=False, indent=2)} }};\n",
                       encoding="utf-8")
        log = out / f"{s}.log"
        env = " ".join(f"{k}={shlex.quote(v)}" for k, v in (p.get("env") or {}).items())
        commands.append(f"cd {shlex.quote(str(work))} && {env + ' ' if env else ''}npx stryker run "
                        f"{shlex.quote(str(cfg))} > {shlex.quote(str(log))} 2>&1")
        workers = f"{overrides['concurrency']} поток" + ("" if overrides["concurrency"] == 1 else "а" if overrides["concurrency"] < 5 else "ов")
        db = f" · база {db_name(url)}" if url else ""
        parts.append({"name": p["name"], "scope": ", ".join(p["mutate"]), "workers": workers + db, "tool": "stryker",
                      "log": str(log), **({"mutants": p["mutants"]} if p.get("mutants") else {})})
    (out / "parts.json").write_text(json.dumps({"budget": spec.get("budget", ""), "commit": head_commit, "parts": parts},
                                               ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"mutation_config: долей {len(commands)}, конфиги и parts.json — в {out}")
    print("Запустить каждую в фоне (run_in_background), все сразу:")
    for c in commands:
        print("  " + c)
    progress = Path(__file__).resolve().parents[2] / "pipeline" / "scripts" / "progress_mutation.py"
    page = home / "documentation" / "plans" / version / "progress-mutation.md"
    if page.parent.is_dir():   # the page exists before the first share starts
        subprocess.run([sys.executable, str(progress), str(page), str(out / "parts.json")], capture_output=True)
        print(f"Страница прогресса создана: {page.relative_to(home)} (ссылку в чат — progress_link.py)")
    print("Следить за прогоном — одна команда под Monitor, она сама обновляет страницу и заканчивается с последней долей:")
    print(f"  python3 {shlex.quote(str(progress))} {shlex.quote(str(page))} {shlex.quote(str(out / 'parts.json'))} --watch 120")


if __name__ == "__main__":
    main()
