#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Where an iteration's close stands, step by step, in the order pipeline → End of the pipeline sets — so no step is
skipped and none runs out of order (a tag before the last stamp, a risk recorded after the tag).

    python3 close_iteration.py [<project dir>] [--version <v>]

One line per step, ✅ done or ✗ what is missing, in order:
  0 audit     security-audit.md says PASS (in the new order no unit came into the code after its commit), or the summary's «Безопасность» row has a verdict or «пропущен — <причина>»
              (the user's skip): the audit ran or was declined, not forgotten (ai-initiatives 2.2.0 went to the release
              without it; the owner's question found a P1)
  0 release   in every version (in an iteration of the old order: with scripts/build-images.sh in the project) release/<version>/ holds its tar and scan/ its trivy
              reports, or the summary's «Релиз» row is filled (the kit's folder and tags, or «не собирался —
              <причина>», the user's no): a kit whose scan/summary.txt names a CRITICAL or a secret — what stops the build itself —
              needs «принятый риск — …» in the row (a secret: never): every version gets its kit (ai-initiatives 2.3.0–2.3.3 closed with none — the stage list dropped deploy-topology as done)
  1 stamp     no contract document differs from its last stamp (doc-versioning/scripts/doc_state.py dirty — the comparison
              the stamp itself makes; the commits' subjects alone missed ten changed documents)
  2 site      documentation/ (the site included) has nothing uncommitted
  3 summary   documentation/plans/<version>/summary.md exists; with no plan.md beside it, it has a «| Малая итерация |»
              row with a filled value — a small iteration says what it skipped, or the plan is missing (ai-initiatives
              2.2.1 closed with no plan and nothing said whether that was allowed); the open questions still left, by
              addressee (doc-versioning/scripts/open_questions.py), as a note on a passed step — never a ✗. When the last
              closed version promised something («Обещано следующей версии») or rows of after-release.md were taken into
              this one: a filled «| Прошлый итог |» row, and no row left «взято в <version>» in that file
              (pipeline → references/project-memory.md)
  4 tag       v<version> exists — and points at a commit that has steps 1–3 in it; when the iteration has a
              test-run.md, it holds «## Полный набор перед меткой» finished («· завершён» in the heading) or with a
              line «Пропущен — <причина>» — the close's full set ran, or was declined on the record, never left out
              (ai-initiatives 2.3.0: the tag went on with only the last fixes' cases, visible in test-run.md alone)
  5 reflect   for everyone: documentation/plans/lessons.md names <version> in «Последний разбор» and is committed. For the plugin's
              author (project_memory.plugin_author) also:
              <project>.md in the folder of reports (project_memory.reports) has a section of <version> whose «Окно»
              ends at or after the iteration's last commit (the tag's, else the one a waiting tag belongs on, else
              HEAD's; by its author date) — a part of it does not count
  6 servers   no progress or documentation-site server of this project still running; with docker up, neither the main test
              stand nor a container a stage left (leftovers.py --close; the user's own dev / live stand stays)

The first ✗ is the next thing to do; a later step that is ✅ while an earlier one is ✗ is reported as out of order.
Exit 0 — every step done; 2 — something left (the first ✗ says what). The version: --version, else the iteration branch.
Standard library only.
"""
from __future__ import annotations

import os
import re
from datetime import datetime, timezone
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import after_work  # noqa: E402
import leftovers  # noqa: E402
import project_memory as memory  # noqa: E402
import where_am_i as w  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "doc-versioning" / "scripts"))
import doc_state  # noqa: E402


def git(root: Path, *args: str) -> tuple[int, str]:
    p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return p.returncode, p.stdout.strip()


def alive(marker: Path) -> bool:
    try:
        pid = int(marker.read_text().split()[0])
        os.kill(pid, 0)
        return True
    except (OSError, ValueError, IndexError):
        return False


def stopped_by_scan(scan: Path) -> tuple[int, int]:
    """(CRITICAL, secrets) by the summary the build itself writes (scan_summary.py) — also when the scan stopped it. A kit of an
    older plugin has no summary: nothing is known, nothing is claimed."""
    text = (scan / "summary.txt").read_text(encoding="utf-8", errors="replace") if (scan / "summary.txt").is_file() else ""
    return sum(map(int, re.findall(r"\(CRITICAL (\d+)", text))), sum(map(int, re.findall(r"секретов: (\d+)", text)))


def main() -> None:
    args = sys.argv[1:]
    root = Path(next((a for a in args if not a.startswith("--") and Path(a).is_dir()), ".")).resolve()
    version = args[args.index("--version") + 1] if "--version" in args else None
    if not version:
        _, branch = git(root, "rev-parse", "--abbrev-ref", "HEAD")
        m = re.fullmatch(r"iteration/(\d+(?:\.\d+)*)", branch)
        version = m.group(1) if m else None
    if not version:
        print("close: версия не найдена — запустите на ветке iteration/<версия> или с --version")
        sys.exit(1)
    folder = root / "documentation" / "plans" / version
    steps: list[tuple[str, bool, str]] = []

    audit = folder / "security-audit.md"
    first = audit.read_text(encoding="utf-8", errors="replace").splitlines()[:1] if audit.exists() else []
    verdict = first[0] if first else ""
    row = re.search(r"^\| Безопасность \|[^|]*\|([^|]*)\|", (folder / "summary.md").read_text(encoding="utf-8")
                    if (folder / "summary.md").exists() else "", re.M)
    said = row.group(1).strip() if row else ""
    audited = ("PASS" in verdict and "заблокирован" not in verdict) or \
              bool(said) and ("PASS" in said or said.lower().startswith("пропущен"))
    # in the new order the audit reads the code before the fixes of both checks: its report says nothing of them, and the
    # summary's «FIX → PASS» with no second audit even less
    late = after_work.stale(root, version, folder, "audit") if audited and verdict and not said.lower().startswith("пропущен") \
        and after_work.applies(root, folder, version) else []
    late = [] if "без перепроверки" in said else late
    # a check stopped or still running closes nothing, whatever an earlier verdict or the summary's row says
    open_ = {}
    if after_work.applies(root, folder, version):
        for key, stage in (("ui", "UI-тесты"), ("audit", "Безопасность")):
            cell = re.search(rf"^\| {stage} \|[^|]*\|([^|]*)\|", (folder / "summary.md").read_text(encoding="utf-8")
                             if (folder / "summary.md").exists() else "", re.M)
            cell = cell.group(1).strip().lower() if cell else ""
            state = after_work.report(folder, key)[0]
            if state in ("остановлена", "идёт") and not re.match(r"пропущен", cell) and not (state == "идёт" and "без перепроверки" in cell) \
                    and after_work.CHECKS[key][3] not in w.declined(root / "documentation", version):
                open_[key] = (f"{after_work.CHECKS[key][1]}: {'остановлена и не начата заново' if state == 'остановлена' else 'отчёт говорит «идёт»'}"
                              f" — закончите её, а если пользователь отказался, запишите в итоге строку «| {stage} | … | "
                              f"{'пропущены' if key == 'ui' else 'пропущен'} — <причина> |»")
    if "ui" in open_:
        steps.append(("0 UI-тесты", False, open_["ui"]))
    steps.append(("0 аудит", audited and not late and "audit" not in open_, open_["audit"] if "audit" in open_ else f"после аудита код менялся ({', '.join(late[:6])}{' …' if len(late) > 6 else ''}) — "
                  "перепроверьте затронутое (security-audit), а если пользователь от этого отказался, допишите в строку "
                  "«Безопасность» итога «без перепроверки — <причина>»" if late else "" if audited else
                  f"аудит безопасности: {verdict.strip() or 'отчёта нет'} — проведите security-audit (или исправьте "
                  "находки), а если пользователь от него отказался, запишите в итоге строку «| Безопасность | … | "
                  "пропущен — <причина> |»"))

    # the kit is asked in every version. In the old order the build script came with the stands and told that a kit is
    # possible; now it comes with the first kit, so waiting for it would let the first version close unasked
    if w.stands_first(root, version) or (root / "scripts" / "build-images.sh").exists():
        kit = list((root / "release" / version).glob("*.tar")) and \
            list((root / "release" / version / "scan").glob("trivy-*.json"))   # a kit is scanned, or not finished
        rel = re.search(r"^\| Релиз \|[^|]*\|([^|]*)\|", (folder / "summary.md").read_text(encoding="utf-8")
                        if (folder / "summary.md").exists() else "", re.M)
        cell = rel.group(1).strip() if rel else ""
        noted = cell not in ("", "—", "-")
        critical, secrets = stopped_by_scan(root / "release" / version / "scan")
        refused = cell.lower().startswith("не собирался")
        halted = not refused and (secrets or critical and "принятый риск" not in cell.lower())
        steps.append(("0 релиз", (bool(kit) or noted) and not halted,
                      f"сканер остановил комплект release/{version}/: CRITICAL {critical}, секретов {secrets} (scan/summary.txt) — исправьте и "
                      "пересоберите (deploy-topology → references/images.md → What stops the hand-over)" + ("" if secrets else
                      ", а если пользователь решил отдать как есть, допишите в строку «Релиз» итога «принятый риск — <CVE>, <причина>»")
                      if halted else "" if kit or noted else
                      f"нет комплекта release/{version}/ с отчётами сканера в scan/ — спросите о комплекте и соберите его (deploy-topology, MODE kit), а если "
                      "пользователь отказался, запишите в итоге строку «| Релиз | … | не собирался — <причина> |»"))

    open_docs = [d[0].label for d in doc_state.differing(root, [])[0]]
    steps.append(("1 штамп", not open_docs, "отличаются от последнего штампа: " + ", ".join(open_docs) +
                  " (doc_state.py dirty)" if open_docs else ""))
    _, dirty = git(root, "status", "--porcelain", "--", "documentation", ":!documentation/plans")
    steps.append(("2 сайт", not dirty, f"не закоммичено в documentation/: {len(dirty.splitlines())} файл(ов) — "
                  "пересоберите сайт и закоммитьте" if dirty else ""))
    summary = folder / "summary.md"
    small = re.search(r"^\| Малая итерация \|[^|]*\|([^|]*)\|", summary.read_text(encoding="utf-8")
                      if summary.exists() else "", re.M)
    unplanned = summary.exists() and not (folder / "plan.md").exists() and not (small and small.group(1).strip())
    steps.append(("3 итог", summary.exists() and not unplanned,
                  f"нет {summary.relative_to(root)} (pipeline → references/summary.md)" if not summary.exists() else
                  "нет плана и нет строки «| Малая итерация | … |» в итоге — либо это малая итерация (запишите строку: "
                  "что пропущено и почему, pipeline → references/summary.md), либо плана не хватает (plan)"
                  if unplanned else ""))
    if steps[-1][1]:   # what the last version left to this one is answered for, or it is put off silently once more
        _, taken, odd = memory.after_release(root, version)
        owed = memory.promised(memory.last_closed(root, version))
        past = re.search(r"^\| Прошлый итог \|[^|]*\|([^|]*)\|", summary.read_text(encoding="utf-8"), re.M)
        if taken:
            steps[-1] = ("3 итог", False, f"в {memory.AFTER} ещё стоит «взято в {version}»: {memory.named(taken)} — сделанное уберите из "
                         "списка, несделанное верните в «ждёт», и скажите о нём в строке «Прошлый итог»")
        elif odd:
            steps[-1] = ("3 итог", False, memory.unread(odd))
        elif owed and not (past and past.group(1).strip() not in ("", "—", "-")):
            steps[-1] = ("3 итог", False, f"прошлая версия обещала: {'; '.join(r[0] for r in owed[:4])}{' …' if len(owed) > 4 else ''} — "
                         "запишите строку «| Прошлый итог | … |»: что сделано и что нет (pipeline → references/summary.md)")
    if steps[-1][1] and w.oq is not None:   # a note, not a ✗: open questions outlive the iteration, the summary names them
        try:
            left = w.oq.pending(w.oq.collect(root))
        except Exception:
            left = []
        if left:
            steps[-1] = ("3 итог", True, "открытые вопросы (назвать в итоге): " + "; ".join(left))
    code, tag_sha = git(root, "rev-list", "-n", "1", f"v{version}")
    tagged = code == 0 and bool(tag_sha)
    late = ""
    if tagged:
        _, after = git(root, "log", "--format=%s", f"v{version}..HEAD", "--", "documentation", ":!documentation/plans")
        if after:
            late = f"после метки ещё коммиты в документах ({len(after.splitlines())}) — метка не несёт их"
    full = ""
    run = folder / "test-run.md"
    if run.exists():
        text = run.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"^## Полный набор перед меткой.*$", text, re.M)
        nxt = re.search(r"^## ", text[m.end():], re.M) if m else None
        body = (text[m.end(): m.end() + nxt.start()] if nxt else text[m.end():]) if m else ""
        if not m:
            full = ("в test-run.md нет раздела «Полный набор перед меткой» — прогоните кейсы вне последнего прогона "
                    "(affected_cases.py --rest) или запишите там «Пропущен — <причина>» (pipeline → End, шаг 4)")
        elif "завершён" not in m.group(0) and not re.search(r"^\W*Пропущен\W* —", body, re.M | re.I):
            full = "раздел «Полный набор перед меткой» в test-run.md не завершён"
    steps.append(("4 метка", tagged and not late and not full,
                  full or late or (f"нет метки v{version} — её ставит tag_iteration.py, отправив ветку"
                                   if not tagged else "")))
    report = memory.reports() / f"{root.name}.md"
    # a section of this version whose window («Окно: <start> — <end>», UTC) reaches the iteration's last commit:
    # a part written mid-iteration («часть 1, до перезапуска») does not cover the rest — it once passed this step,
    # and the close went on without reflect (ai-initiatives 2.2.0, 2026-10-31)
    head = re.compile(rf"^## .*(?<![\d.]){re.escape(version)}(?![\d.]).*$", re.M)
    # the author date, not the committer's: sending the branch later may rewrite the tagged commit and would move the
    # committer date past a finished reflect; with the tag still waiting for the branch, the commit it belongs on
    mark = f"refs/pipeline/untagged/{version}/commit"
    waits = git(root, "rev-parse", "-q", "--verify", mark)[0] == 0
    _, last = git(root, "log", "-1", "--format=%at", f"v{version}" if tagged else mark if waits else "HEAD")
    last_utc = datetime.fromtimestamp(int(last), timezone.utc).strftime("%Y-%m-%d %H:%M") if last else ""
    ends = []
    text = memory.read(report)
    for m in head.finditer(text):
        nxt = re.search(r"^## ", text[m.end():], re.M)
        body = text[m.end(): m.end() + nxt.start()] if nxt else text[m.end():]
        ends += re.findall(r"Окно: [\d\- :T]+ — (\d{4}-\d\d-\d\d[ T]\d\d:\d\d)", body)
    newest = max((e.replace("T", " ") for e in ends), default="")
    reflected = bool(newest) and newest >= last_utc[:15]   # ten-minute slack; a run after the tag ends later anyway
    why = ("в разборе сессий нет раздела этой версии — запустите reflect" if not ends else
           f"разбор этой версии кончается {newest} UTC, а итерация шла до {last_utc} — запустите reflect с этого места"
           if not reflected else "")
    if not memory.plugin_author():   # the plugin's own faults are reviewed here only when asked
        reflected, why = True, ""
    if memory.reviewed(root) != version:
        reflected, why = False, "; ".join(x for x in (why, f"в {memory.LESSONS} нет строки «Последний разбор: версия {version}» — "
                                                      "запустите reflect: он пишет уроки проекта") if x)
    elif git(root, "status", "--porcelain", "--", memory.LESSONS)[1]:
        reflected, why = False, "; ".join(x for x in (why, f"{memory.LESSONS} не закоммичен") if x)
    steps.append(("5 reflect", reflected, why))
    running = [m for m in (folder / ".progress-server", root / "documentation" / "_web-docs" / ".site-server")
               if m.exists() and alive(m)]
    mine, _ = leftovers.containers(root)
    stand = leftovers.left_containers(mine or [])
    why = [f"работают: {', '.join(str(m.parent.relative_to(root)) for m in running)}"] if running else []
    why += ["осталось в docker: " + "; ".join(stand[:4]) + (f" и ещё {len(stand) - 4}" if len(stand) > 4 else "")] if stand else []
    why += ["docker не отвечает — контейнеры не проверены"] if mine is None else []
    steps.append(("6 серверы и стенд", not running and not stand, "; ".join(why)))

    first = next((i for i, (_, ok, _) in enumerate(steps) if not ok), None)
    for i, (name, ok, why) in enumerate(steps):
        mark = "✅" if ok else "✗"
        note = f" — {why}" if why else ""
        if ok and first is not None and i > first and name.startswith("4"):   # a reflect part may come early
            note = " — сделано раньше шага, который ещё не закрыт (порядок нарушен)"
        print(f"{mark} {name}{note}")
    for line in w.refusal_lines(root / "documentation", version):
        print(line)
    if first is None:
        print(f"close: итерация {version} закрыта")
        sys.exit(0)
    print(f"close: дальше — шаг «{steps[first][0]}»" + (" — метку ставить только после шагов 0–3"
                                                         if steps[first][0][0] < "4" else ""))
    sys.exit(2)


if __name__ == "__main__":
    main()
