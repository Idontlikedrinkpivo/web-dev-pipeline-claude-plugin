#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Where an iteration's close stands, step by step, in the order pipeline → End of the pipeline sets — so no step is
skipped and none runs out of order (a tag before the last stamp, a risk recorded after the tag).

    python3 close_iteration.py [<project dir>] [--version <v>] [--new]

A closed version stays closed: once its tag stands, or the mark of a branch that was not sent, steps 0, 3 and 4 read the
version's folder and documentation/ from that commit and compare the code with it (as_closed) — the working files may be removed
and the next version started. The version's own files that lie here win over the commit's, for that is where a missing line is
still written; but where the open branch does not have that commit they may be older than the version, so only summary.md does,
and the last lines say which branch to open (elsewhere). A version left without a tag (the user's no) is read the same way from the last commit that wrote into
its folder. The site, the servers, the stands, the lessons and release/ are this machine's; once the next work has started
(moved_on) what is uncommitted or unstamped, running or open there is its own and holds the old version no longer.

One line per step, ✅ done or ✗ what is missing, in order:
  0 files     only when an earlier plugin's service files are left in a version not closed yet (older_files.py): they are brought up
              to date first, by the command the step prints
  0 patch     only when an older version came out after this one was opened (patches): a fix its users already have would be missing
              from the next release. Its tag, or its content by another way (plan_state.came_in), is in this branch, or the summary says «Патч
              <v> перенесён: <коммит>». Asked until this version is closed
  0 changes   a small iteration only: no plan.md, on disk or ever in git, so no final review looks at the version as
              a whole. Each of its commits that changes code (after_work.is_code; documentation/ goes by the user's word) is answered for
              by a line of run-report.md, «chat-1 · база <sha> · файлы: … · ревью: COMMIT (review-medium) · тесты: …»: the commit's
              mark, its files, the verdict — a line that was not there before the commit: a file changed once more after its review
              needs a new one. A commit with no mark — a colleague's, say — is reviewed and named by its number. Taken
              without a line: a fix branch merged in with «Reviewed:», and the stand's and the kit's own files in their stage's commits
              (unreviewed). A version already closed with no such line was closed before this rule and is not asked
  0 stands    an iteration with a plan only: the test stand is built and proven, CI is done (where_am_i.py: stands_lack, ci_ready), or the
              user's no with its reason stands in "declined" or in the summary's row («не собирались — …», «не подключался — …»); no
              stand — no CI either. What changed since the proof is said on the passed step. A closed version is not asked
  0 checks    one rule for the acceptance and the audit (checked): it ended, what it found is fixed or left
              with a reason, and the code it looked at is the code that goes out — by the files' contents (after_work.stale),
              nothing of it left uncommitted, until the tag stands; the user's exceptions are said in the check's own row of the
              summary, with a reason: «пропущен — …», «без перепроверки — …». A refusal written only in "declined" is not carried
              over yet; a PASS written only in the summary shows no code. The acceptance needs no report when there are no
              screens to look at or a small iteration touched none (unshown)
  0 audit     security-audit.md says PASS, or FIX with every P0 and P1 answered for (undecided), or the summary's «Безопасность» row
              says «пропущен» (the user's skip): the audit ran or was declined, not forgotten. A version closed before the
              stands had a stage of their own (older_files.closed_before) is asked for PASS alone, from the row too (ai-initiatives 2.2.0 went to the release
              without it; the owner's question found a P1)
  0 release   in every version (in one closed before that, as above: with scripts/build-images.sh in the project) release/<version>/ holds its tar and scan/ its trivy
              reports, or the summary's «Релиз» row is filled: every version gets its kit (ai-initiatives 2.3.0–2.3.3 closed with none — the stage list dropped deploy-topology as done).
              Until the version is closed, the kit here counts only when scan/images.json vouches for every image of its
              archive (deploy_check.kit_scan_problems: a stopped, missing, foreign or older report does not) and the scan stops nothing: a
              secret always does, a CRITICAL until the row permits it by number — «принятый риск — <CVE>, до <дата>, сборка <тег>: <причина>»
              (summary.md): the date not past, the build this kit's. A closed version: by scan/summary.txt, where the words
              «принятый риск» are enough; but a permission that has a date and a build is held to them, on the day the version was closed
              And it is the build the two checks went on: the line «Сборка: <tag>» of their reports names the kit's tag, or the row says
              «проверки шли на другой сборке — <причина>» (other_build)
              With no kit folder here the row is all that is left (release/ is out of git), so until the version is
              closed, it counts only as «не собирался — <причина>», the user's no, or as release/<version>/ with the image tag; a permission in it is
              held to the same rule
  1 stamp     no contract document differs from its last stamp (doc-versioning/scripts/doc_state.py dirty — the comparison
              the stamp itself makes; the commits' subjects alone missed ten changed documents)
  2 site      documentation/ (the site included) has nothing uncommitted
  3 summary   documentation/plans/<version>/summary.md exists; with no plan.md — beside it or ever in git, for the cleanup
              removes it — it has a «| Малая итерация |» row with a filled value — a small iteration says what it skipped, or the plan is missing (ai-initiatives
              2.2.1 closed with no plan and nothing said whether that was allowed); the open questions still left, by
              addressee (doc-versioning/scripts/open_questions.py), as a note on a passed step — never a ✗. When the last
              closed version promised something («Обещано следующей версии») or rows of after-release.md were taken into
              this one: a filled «| Прошлый итог |» row, and no row left «взято в <version>» in that file (the done ones
              stand in its «Сделано»); each numbered promise («О-2») is named in that row, or stands among this version's own
              as «О-2 из <that version>» (pipeline → references/project-memory.md, summary.md)
  4 tag       v<version> exists, or the user said the version stays without one — and points at a commit that has steps 1–3 in it
              (but for a document added to the released version, forgot); when the iteration has a
              test-run.md, it holds «## Полный набор перед меткой» finished («· завершён» ends the heading) or with a
              line «Пропущен — <причина>» — the close's full set ran, or was declined on the record, never left out
              (ai-initiatives 2.3.0: the tag went on with only the last fixes' cases, visible in test-run.md alone). In the new
              order a finished section is not enough: every case has passed on the code that goes out in every browser the user
              chose (affected_cases.py --rest says 0; with 0 the section itself is not asked for); a small iteration has none —
              only the cases it ran must have each of those browsers — nor one whose acceptance the summary says was refused (full_set)
  3 lessons   documentation/plans/lessons.md names <version> in «Последний разбор» and is committed: written from the version's
              reports before the tag, so the release carries what it taught
  5 reflect   for the plugin's author alone (project_memory.plugin_author): <project>-<number>.md in the folder of reports
              (project_memory.kept) has sections of <version> that read it without a gap from its opening to the iteration's
              last commit (the tag's, else the one a waiting tag belongs on, else HEAD's; by its author date) — a part of it does not
              count (project_memory.covered). Logs that could not be read whole are said, never a ✗: they cannot be mended
  6 servers   leftovers.py --close finds nothing of the plugin's own left: no progress or documentation-site server, no test stand or
              its data, no container, volume, worktree, old image, no working files of the version. What it only shows is named with
              ⚠ and holds nothing; Docker silent, with compose files in the project, does. Once the next work has started, only this
              version's progress server is looked at: the rest serves that work

The first ✗ is the next thing to do; a later step that is ✅ while an earlier one is ✗ is reported as out of order.
Exit 0 — every step done; 2 — something left (the first ✗ says what), or nothing checked: several projects here, and project_scope.py asks which. The version: --version, else the iteration branch.
Standard library only.
"""
from __future__ import annotations

import contextlib
import json
from collections import Counter
import re
import shlex
import shutil
from datetime import date, datetime, timezone
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import after_work  # noqa: E402
import leftovers  # noqa: E402
import older_files  # noqa: E402 — a version closed by an earlier plugin
import project_memory as memory  # noqa: E402
import project_scope  # noqa: E402
import where_am_i as w  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "work" / "scripts"))
import plan_state  # noqa: E402 — the main branch and its name: one answer for a fix, an iteration and its close
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "doc-versioning" / "scripts"))
import doc_state  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "deploy-topology" / "scripts"))
import candidate  # noqa: E402 — how a report names the build it speaks of
import deploy_check  # noqa: E402 — the kit against its scan: one comparison for the build and the close
import scan_summary  # noqa: E402


def git(root: Path, *args: str) -> tuple[int, str]:
    # a caller's GIT_LITERAL_PATHSPECS would read «:!documentation/plans» as a file's name
    p = subprocess.run(["git", "-C", str(root), "--no-literal-pathspecs", *args], capture_output=True, text=True)
    return p.returncode, p.stdout.strip()


def stopped_by_scan(scan: Path) -> tuple[int, int]:
    """(CRITICAL, secrets) by the summary the build itself writes (scan_summary.py) — also when the scan stopped it. A kit of an
    older plugin has no summary: nothing is known, nothing is claimed."""
    text = (scan / "summary.txt").read_text(encoding="utf-8", errors="replace") if (scan / "summary.txt").is_file() else ""
    return sum(map(int, re.findall(r"\(CRITICAL (\d+)", text))), sum(map(int, re.findall(r"секретов: (\d+)", text)))


def excused(cell: str, words: str) -> bool | None:
    """Whether the summary's cell has the user's exception with its reason; None — it has no such words. «<причина>» left from the
    pattern is no reason."""
    said = re.search(words + r"([^·]*)", cell, re.I)
    return bool(re.search(r"[^\W\d_]{2}", re.sub(r"<[^>]*>", "", said.group(1)))) if said else None


def release_row(folder: Path, version: str) -> dict:
    """What the summary's «Релиз» row says about the version's kit, read apart; a new thing the row has to say is read here."""
    cell = stage_cell(folder, "Релиз")
    low, v = cell.lower(), re.escape(version)
    return {"filled": cell not in ("", "—", "-"),
            "refused": low.startswith("не собирался"),                 # the user's no, whatever follows
            "reason": bool(excused(cell, "^не собирался")),            # … and why
            # the trace of a kit: its folder and the image tag, nothing left of the pattern
            "built": bool(re.search(rf"release/{v}(?![\w.-])", cell) and re.search(rf"(?<![\d.]){v}-\d{{8}}-\d{{4}}(?!\d)", cell)
                          and not re.search(r"<[^>]*>", cell)),
            "risk": "принятый риск" in low}


RISK = re.compile(r"принятый риск([^·]*)", re.I)   # each permission of the «Релиз» row, up to the next «·»
DAY = re.compile(r"(?<!\w)до\s+(?:(\d{4})-(\d\d)-(\d\d)|(\d{1,2})\.(\d{1,2})\.(\d{4}))(?!\d)")
BUILD = re.compile(r"(?<![\w.-])\d+(?:\.\d+)*-\d{8}-\d{4}(?!\d)")
NUMBER = re.compile(r"(?<![\w-])[A-Za-z][A-Za-z0-9]*-[\w-]*\d[\w-]*|(?<![\w-])GHSA(?:-\w+)+", re.I)


def permissions(cell: str) -> list[dict]:
    """The row's «принятый риск — <номера>, до <дата>, сборка <тег>: <причина>» (pipeline → references/summary.md), read apart; what
    is left of the pattern in <…> says nothing. The reason is what stands after a colon behind the date and the build: the
    words around them («тег сборки», a package, a size) are none."""
    out = []
    for said in RISK.findall(re.sub(r"<[^>]*>|[*`]", "", cell)):
        if re.fullmatch(r"\W*нет\W*", said, re.I):
            continue
        day = DAY.search(said)
        until = None
        if day:
            y, m, d, d2, m2, y2 = day.groups()
            with contextlib.suppress(ValueError):   # 31 февраля
                until = date(int(y or y2), int(m or m2), int(d or d2))
        ends = [m.end() for m in (day, BUILD.search(said)) if m]
        _, _, why = said[max(ends, default=0):].partition(":")
        out.append({"about": said[:day.start()] if day else said, "until": until, "said": said,
                    "builds": BUILD.findall(said), "reason": bool(re.search(r"[^\W\d_]{2}", why)),
                    "day": day.group(0) if day else ""})
    return out


def lacks(one: dict, tags: set, day: date) -> list[str]:
    """What keeps a permission from covering the kit with these image tags on this day."""
    out = [] if one["until"] else [f"такой даты нет: {one['day'][2:].strip()}" if one["day"] else "не сказано, до какой даты"]
    if one["until"] and one["until"] < day:
        out.append(f"срок прошёл {one['until']}")
    if not any(re.search(rf"(?<![\w.-]){re.escape(tag)}(?![\w-])", one["said"]) for tag in tags):
        kit = ", ".join(sorted(tags)) or "неизвестна"
        out.append(f"разрешена сборка {', '.join(one['builds'])}, а в комплекте {kit} — после пересборки разрешение подтверждают снова"
                   if one["builds"] else f"не названа сборка {kit}")
    return out + ([] if one["reason"] else ["нет причины — она стоит после срока и сборки, через двоеточие"])


def unaccepted(cell: str, critical: dict | None, tags: set, day: date) -> list[str]:
    """Each critical vulnerability the row does not permit, with what is missing; critical None — the kit is not here, so the
    permissions themselves are looked at."""
    given = permissions(cell)
    if critical is None:
        return [f"{name.group(0) if name else 'разрешение без номера уязвимости'}: {'; '.join(short) or 'нужен номер CVE-…'}" for one in given
                for name in [NUMBER.search(one["about"])] if (short := lacks(one, tags, day)) or not name]
    out = []
    for number, label in critical.items():
        mine = [lacks(one, tags, day) for one in given if re.search(rf"(?<![\w-]){re.escape(number)}(?![\w-])", one["about"], re.I)]
        if not mine or min(mine, key=len):
            out.append(f"{label}: {'; '.join(min(mine, key=len)) if mine else 'в строке не названа'}")
    return out


def scanned(scan: Path) -> tuple[dict, int, set]:
    """({number: how to name it} of the CRITICALs, secrets, image tags) by the reports the scan's list vouches for."""
    critical, secrets, tags = {}, 0, set()
    for image in scan_summary.read_listing(scan)["images"]:
        tags.add(image["name"].rsplit(":", 1)[-1])
        for result in (scan_summary.checked_report(scan, image)[0] or {}).get("Results") or []:
            secrets += len(result.get("Secrets") or [])
            for found in result.get("Vulnerabilities") or []:
                if found.get("Severity") == "CRITICAL":
                    package = found.get("PkgName") or "неизвестный"
                    number = found.get("VulnerabilityID")
                    critical[number or package] = number or f"{package} (в отчёте без номера, назвать по пакету)"
    return critical, secrets, tags


def refusal(version: str, short: list, tags: set) -> str:
    return (f"критическая уязвимость в комплекте release/{version}/ не разрешена — {' · '.join(short)}. Исправьте и пересоберите (deploy-topology → "
            "references/images.md → What stops the hand-over), а если пользователь решил отдать как есть, спросите, до какой даты и почему, и допишите в строку "
            f"«Релиз» итога «принятый риск — <номера через запятую>, до <ГГГГ-ММ-ДД>, сборка {next(iter(sorted(tags)), '<тег образов>')}: <причина>»")


def kit_unfit(home: Path, version: str, cell: str, day: date) -> str:
    """Why the kit on the disk does not count, "" — it does: every image of the archive was checked, from this very build, the summary
    is the one the reports give, there is no secret, and every CRITICAL is permitted."""
    where, scan = f"release/{version}", home / "scan"
    tar = next(iter(sorted(home.glob("*.tar"))), None)
    again = (f"python3 scripts/trivy_images.py {where}/{tar.name} {where}/scan; python3 scripts/scan_summary.py {where}/scan {version}" if tar else
             "архива нет, соберите комплект заново")
    try:
        wrong = deploy_check.kit_scan_problems(home, version)
        critical, secrets, tags = scanned(scan)
    except ValueError:   # a kit of an earlier plugin, or one built without the scan
        return (f"в {where}/scan нет images.json — перечня, по которому видно, какие образы проверены. Образы не пересобирайте: скопируйте "
                f"trivy_images.py и scan_summary.py из deploy-topology/scripts/ в scripts/ проекта и повторите скан того же архива: {again}")
    if not (scan / "summary.txt").is_file():
        wrong.append(f"{where}/scan: нет summary.txt")
    if wrong:
        return f"комплект не засчитан — {'; '.join(wrong)}. Повторить скан того же архива: {again}"
    if secrets:
        return (f"сканер нашёл в образах секреты ({secrets}, {where}/scan) — уберите их, замените на новые и пересоберите; отдать как есть "
                "нельзя (deploy-topology → references/images.md → What stops the hand-over)")
    short = unaccepted(cell, critical, tags, day)
    return refusal(version, short, tags) if short else ""


def stopped_scan(home: Path, version: str) -> str:
    """What the scan's list says was not checked, "" — nothing, or there is no list: a kit of an earlier plugin."""
    try:
        stopped = scan_summary.build_summary(home / "scan", version)[1]
    except ValueError:
        return ""
    where, tar = f"release/{version}", next((p.name for p in sorted(home.glob("*.tar"))), "<архив>.tar")
    return stopped and (f"комплект не засчитан, проверка образов остановлена — {'; '.join(stopped)}. Повторить скан того же архива: python3 "
                        f"scripts/trivy_images.py {where}/{tar} {where}/scan; python3 scripts/scan_summary.py {where}/scan {version}") or ""


def other_build(folder: Path, cell: str, tags: set) -> str:
    """Why the kit is not the build that was checked, "" — it is: the line «Сборка: <tag> · …» of both reports names the kit's tag, or the
    user gave it out as it is, with the reason in the row. A report without the line is one of a project with no candidate, unless
    candidate.py wrote this version's down here."""
    if excused(cell, "проверки шли на другой сборке"):
        return ""
    common = w.git(folder, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    home = w.git(folder, "rev-parse", "--show-prefix").strip().rstrip("/").rpartition("documentation/plans/")[0].rstrip("/")
    records = (Path(common) / "pipeline-work" / folder.name / "candidate").glob("*/candidate.json") if common else ()
    kept = any(f'"project": "{home}"' in w.read(p) for p in records)   # another project of this repository may have the same version
    other = []
    for what, name in (("приёмка", "test-run.md"), ("аудит", "security-audit.md")):
        report = w.read(folder / name)
        line = re.search(candidate.SAID, report, re.M)
        if kept and tags and report.strip() and not line:
            other.append(f"{what} — в отчёте нет строки «Сборка:»")
        if line and tags and not tags & set(BUILD.findall(line.group(1))):
            other.append(f"{what} — {line.group(1).split(' · ')[0].strip()}")
    return other and (f"проверки шли не на той сборке, что в комплекте ({', '.join(sorted(tags))}): {'; '.join(other)}. Проверьте сборку комплекта "
                      "(deploy-topology → references/images.md → The candidate), а если пользователь решил отдать как есть, допишите в строку "
                      "«Релиз» итога «проверки шли на другой сборке — <причина>»") or ""


def kit_step(root: Path, version: str, folder: Path, strict: bool, closed: bool, day: date) -> tuple[bool, str]:
    """Step «0 релиз»: (done, what is missing). strict — an iteration not closed yet; closed — the version is, in
    either order; day — the one a permission must reach: today, or the day the version was closed."""
    home = root / "release" / version
    kit = list(home.glob("*.tar")) and list((home / "scan").glob("trivy-*.json"))   # a kit is scanned, or not finished
    row = release_row(folder, version)
    cell = stage_cell(folder, "Релиз")
    if strict:
        if not (row["refused"] and row["reason"]) and (list(home.glob("*.tar")) or (home / "scan").is_dir()):
            if why := kit_unfit(home, version, cell, day) or other_build(folder, cell, scanned(home / "scan")[2]):
                return False, why
    else:   # by the rules the version was closed with: a permission had no date or build then, and one that has them is held to them
        if not closed and not row["refused"] and (why := stopped_scan(home, version)):
            return False, why
        critical, secrets = stopped_by_scan(home / "scan")
        if not row["refused"] and (secrets or critical and not row["risk"]):
            return False, (f"сканер остановил комплект release/{version}/: CRITICAL {critical}, секретов {secrets} (scan/summary.txt) — исправьте и "
                           "пересоберите (deploy-topology → references/images.md → What stops the hand-over)" + ("" if secrets else
                           ", а если пользователь решил отдать как есть, допишите в строку «Релиз» итога «принятый риск — <CVE>, <причина>»"))
        if critical and not row["refused"] and any(one["until"] and one["builds"] for one in permissions(cell)):
            with contextlib.suppress(ValueError):   # no list of the scan: a kit of an earlier plugin
                named, _, tags = scanned(home / "scan")
                if short := unaccepted(cell, named, tags, day):
                    return False, refusal(version, short, tags)
    if kit:
        return True, ""
    if row["filled"] and not strict:   # strict: a folder without the archive is no kit, whatever else lies in it, so the row answers
        return True, ""
    if row["filled"]:
        if row["built"] and row["risk"] and not row["refused"]:   # built on another machine: its reports are not here, the row is
            tags = set(BUILD.findall(re.split("принятый риск", cell, flags=re.I)[0]))
            if short := unaccepted(cell, None, tags, day):
                return False, refusal(version, short, tags)
        if row["built"] and not row["refused"] and (why := other_build(folder, cell, set(BUILD.findall(cell)[:1]))):
            return False, why
        if row["refused"] and row["reason"] or row["built"]:
            return True, ""
        if row["refused"]:
            return False, "отказ от комплекта записан без причины — допишите в строку «Релиз» итога «не собирался — <причина>»"
        return False, (f"строка «Релиз» итога не говорит, что стало с комплектом, а его архива в release/{version}/ здесь нет — если от него "
                       f"отказались, запишите «не собирался — <причина>», а если собирали на другой машине — «release/{version}/ · <тег образов "
                       f"{version}-ГГГГММДД-ЧЧММ>» (тег взять из DEPLOY.md комплекта, не придумывать)")
    return False, (f"нет комплекта release/{version}/ с отчётами сканера в scan/ — спросите о комплекте и соберите его (deploy-topology, MODE kit), "
                   "а если пользователь отказался, запишите в итоге строку «| Релиз | … | не собирался — <причина> |»")


def small_row(folder: Path) -> str:
    """What the summary's «Малая итерация» row says; "" — there is none, or nothing is filled in."""
    row = re.search(r"^\| Малая итерация \|[^|]*\|([^|]*)\|", w.read(folder / "summary.md"), re.M)
    said = re.sub(r"<[^>]*>", "", row.group(1)).strip() if row else ""
    return said if re.search(r"[^\W\d_]{2}", said) and not re.match(r"нет\b", said, re.I) else ""


def unshown(root: Path, version: str, folder: Path, cell: str) -> tuple[bool, str]:
    """Whether the acceptance may have no report: (yes, a note) — there is nothing to look at; (no, why not) — a record says there
    are no screens and the project shows them; (no, "") — the report is missing."""
    if re.search(r"UI-тесты\W+(?:экран\w*\s+)?«?не затронут", small_row(folder), re.I):
        return True, ""
    there = w.drawn(root / "documentation")
    none = bool(re.match(r"нет экранов", cell, re.I))
    if not there and (none or not any((root / "documentation").glob("ui/**/frames-register.md"))):
        return True, "" if none or not w.product_screens(root, folder, version) else (
            "экраны у продукта есть, а ни тест-кейсов, ни макетов в documentation/ui нет — приложение не проверяли, назовите это в итоге")
    record = (w.answers(root) or {}).get("capabilities")
    said = "строка «UI-тесты» итога говорит «нет экранов»" if none else \
        '"screens": false в "capabilities" (documentation/.dev-pipeline.json) говорит «нет экранов»' \
        if there and isinstance(record, dict) and record.get("screens") is False else ""
    return False, (f"проверка приложения: запись устарела — {said}, а {there} есть: уберите её и проведите проверку (ui-test-cases run), "
                   "а если пользователь от неё отказался, запишите в итоге строку «| UI-тесты | … | пропущены — <причина> |»") if said else ""


def undecided(root: Path, folder: Path, key: str, late: list | None, again: bool | None) -> str:
    """What the check found and nobody has answered for: not asked about, left without a reason, or chosen to fix while nothing has
    changed since. «Без перепроверки» answers for none of it: it is about the check, not about what the check found."""
    file, name, _, _ = after_work.CHECKS[key]
    state, rows, _ = after_work.report(folder, key)
    text = w.read(folder / file)
    leave = "«Исправить: нет — <причина>»"
    if state == "оставлена":
        said = re.search(r"^Исправить:\s*(.+)$", text, re.M).group(1)
        if not excused(said, "^нет"):
            return f"{name}: найденное оставили без причины — допишите её в {file}: {leave}"
        # an open P0 keeps the release until the user takes the risk: put off is not that (security-audit → An open P0)
        if "релиз заблокирован" not in text.partition("\n")[0] or re.search(r"риск|собирать вс[её] равно", said, re.I):
            return ""
        risks = re.search(r"^## Принятый риск[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
        if risks and re.search(r"^\|\s*F\d|собирать вс[её] равно", risks.group(1), re.M | re.I):
            return ""
        return (f"{name}: открыта находка P0, она блокирует выпуск — исправьте её, а если пользователь решил выпускать с ней, запишите его "
                f"решение и дату в {file}, раздел «Принятый риск»: «собирать всё равно — <причина>»")
    if state == "ждёт выбора" and (again or late == []):
        verdict = re.search(r"^Verdict:\W*(\w*)", text, re.M).group(1)
        return (f"{name}: итог {verdict}, а что исправлять, не решено — спросите пользователя и запишите в {file} под вердиктом "
                f"«Исправить: {'TC-3, TC-12' if key == 'ui' else 'F2, F5'}» или {leave}")
    if late != []:
        return ""
    if state == "не прочитано":
        return f"{name}: в строке «Исправить» ({file}) нет номеров строк — запишите их или {leave}"
    if state == "исправить":
        return (f"{name}: выбрано исправить {', '.join(rows)}, а после проверки в версии ничего не изменилось — исправьте (plan, MODE fix), "
                f"закоммитьте и перепроверьте, а если пользователь решил оставить как есть, запишите в {file} {leave}")
    return ""


def stage_cell(folder: Path, stage: str) -> str:
    """What the summary's row of a stage says; "" — there is none."""
    cell = re.search(rf"^\| {stage} \|[^|]*\|([^|]*)\|", w.read(folder / "summary.md"), re.M)
    return cell.group(1).strip() if cell else ""


def moved_on(root: Path, version: str, since: str) -> bool:
    """Whether work after this closed version has started: a later version's folder, branch or tag, a hotfix's commit after
    <since>, or another iteration's or a fix branch open here. What lies in documentation/ is that work's from then on."""
    plans = root / "documentation" / "plans"
    names = [p.name for p in plans.iterdir()] if plans.is_dir() else []
    names += [r.rsplit("/", 1)[-1] for r in git(root, "for-each-ref", "--format=%(refname)",
                                                 "refs/heads/iteration/", "refs/remotes/origin/iteration/")[1].split()]
    names += [t[1:] for t in git(root, "tag", "--list", "v*")[1].split()]
    if any(memory.VERSION.fullmatch(n) and memory.vkey(n) > memory.vkey(version) for n in names):
        return True
    here = git(root, "symbolic-ref", "-q", "--short", "HEAD")[1]
    if here.startswith("fix/") or here.startswith("iteration/") and here != f"iteration/{version}":
        return True
    return bool(git(root, "log", "-1", "--format=%h", "-E", "--grep=^Plan-Unit:[[:space:]]*fix/", f"{since}..HEAD")[1])


def cleaned(root: Path, version: str, later: bool) -> tuple[bool, str]:
    """Whether the close left nothing of the plugin's own behind: leftovers.py's own answer, which removes by the same one. What it
    only shows — another version's, somebody else's, not proven — is named and holds nothing."""
    if later:   # the stand, the site's server and the folders serve the next work now
        pages = [f for _, f, _, _ in leftovers.servers(root, version, [], set()) if f == root / leftovers.PLANS / version]
        return not pages, f"работает сервер: {pages[0].relative_to(root)}" if pages else ""
    found = leftovers.look(root, version=version, close=True)
    own = leftovers.lines(found["own"])
    shown = leftovers.lines(found["shown"]) + [x.partition("\n")[0].rstrip(":") for x in found["words"] if not x.startswith("docker не отвечает")]
    silent = bool(found["unread"]) and bool(leftovers.compose_files(root))
    some = lambda x: "; ".join(x[:4]) + (f" и ещё {len(x) - 4}" if len(x) > 4 else "")
    why = [f"осталось: {some(own)} — убрать: python3 {shlex.quote(str(Path(leftovers.__file__)))} {shlex.quote(str(root))} --close --version={version} --remove"] if own else []
    why += [f"docker не отвечает — не проверены: {', '.join(dict.fromkeys(found['unread']))}"] if found["unread"] else []
    why += [f"⚠ не тронуто: {some(shown)}"] if shown else []
    return not own and not silent, "; ".join(why)


def elsewhere(root: Path, version: str, name: str) -> str:
    """The commands that open the closed version's own files, when the branch open here does not have its commit <name> (the tag or
    the mark); "" — the files here are the version's: the commit is in the branch, or this is its own branch moved since."""
    within = lambda a, b: git(root, "merge-base", "--is-ancestor", a, b)[0] == 0
    branch, here = f"iteration/{version}", git(root, "symbolic-ref", "-q", "--short", "HEAD")[1]
    if within(name, "HEAD") or here == branch and not within("HEAD", name):
        return ""
    catch_up = f"git merge --ff-only {name}"
    if here == branch:
        return catch_up
    if git(root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}")[0] == 0:
        return f"git switch {branch}" + (f" && {catch_up}" if within(branch, name) and not within(name, branch) else "")
    main = next((r for r in plan_state.main_refs(root) if not r.startswith("origin/") and within(name, r)), "")
    return f"git switch {main}" if main else f"git switch -c {branch} {name}"


@contextlib.contextmanager
def as_closed(root: Path, version: str, commit: str, wins: bool, documents: bool):
    """(the folder to read documentation/ under, the version's folder) as the close left them, in a temporary folder removed
    afterwards; commit "" — the disk as it is. The version's folder: this machine's, and the commit's files only bring back what
    is gone — or, wins (elsewhere), are laid over it, but for summary.md, where a missing row is written from any branch.
    documents: the rest of documentation/ comes from the commit too."""
    where = f"documentation/plans/{version}/"
    if not commit:
        yield root, root / where
        return
    with tempfile.TemporaryDirectory(prefix="dev-pipeline-close-") as t:
        copy = Path(t).resolve()
        if (root / where).is_dir():
            shutil.copytree(root / where, copy / where, ignore_dangling_symlinks=True)
        want = []
        for row in (after_work.raw(root, "ls-tree", "-r", "-z", commit, "--", "documentation") or "").split("\0"):
            meta, _, name = row.partition("\t")
            if not meta.startswith("100"):
                continue
            if name.startswith(where):
                if wins and name != where + "summary.md" or not (copy / name).exists():
                    want.append((meta.split()[2], name))
            elif documents and not name.startswith(("documentation/plans/", "documentation/_web-docs/")):
                want.append((meta.split()[2], name))
        # by hand rather than git archive: a project's export-ignore would leave documents out of it
        data = subprocess.run(["git", "-C", str(root), "cat-file", "--batch"], capture_output=True, check=True,
                              input="".join(sha + "\n" for sha, _ in want).encode()).stdout
        at = 0
        for _, name in want:   # «<sha> blob <size>\n<content>\n», one after another
            start = data.index(b"\n", at) + 1
            at = start + int(data[at:start].split()[2]) + 1
            path = copy / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data[start:at - 1])
        yield copy if documents else root, copy / where


def todays(root: Path, docs: Path, version: str) -> bool:
    """Whether today's records are asked of this version: all but one closed before them, which answers as it did then."""
    return not older_files.closed_before(root, docs, version)


def todays_look(root: Path, docs: Path, version: str) -> bool:
    """Nothing of an earlier plugin is left in the version's files, or it was closed by one."""
    return older_files.closed_before(root, docs, version) or not older_files.left(root, version)


def checked(root: Path, version: str, folder: Path, key: str, ref: str, docs: Path | None = None) -> tuple[bool, str] | None:
    """Step 0 for one of the two checks: (passed, what is wrong and what to write); None — nothing to ask of it. Both go by one rule.
    ref — the code that goes out: HEAD, the iteration's branch when another one is checked out here, its tag once it stands.
    docs — where documentation/ is read from: the project, or the closed version's copy (as_closed); git is asked in root."""
    docs = docs or root
    file, name, skill, number = after_work.CHECKS[key]
    stage, skip = ("UI-тесты", "пропущены") if key == "ui" else ("Безопасность", "пропущен")
    cell = stage_cell(folder, stage)
    verdict = w.read(folder / file).partition("\n")[0].strip()
    state, _, sha = after_work.report(folder, key)
    new = todays(root, docs, version)   # a version closed before today's records goes by its own
    if key == "ui" and not new:
        return None
    skipped, again = excused(cell, "^пропущен[а-я]*"), excused(cell, "без перепроверки")
    if skipped or skipped is False and not new:
        return True, ""
    row = f"допишите в строку «{stage}» итога"
    if skipped is False:
        return False, f"{name}: отказ записан без причины — {row} «{skip} — <причина>»"
    if key == "ui" and state == "нет" and not again:
        fine, why = unshown(docs, version, folder, cell)
        if fine or why:
            return fine, why
    # stopped or still running, it closes nothing, whatever an earlier verdict or the summary says
    ended = state not in ("нет", "остановлена", "идёт")
    refused = w.declined(docs / "documentation", version).get(number)
    if new and refused and not ended and not again:
        return False, f"{name}: от этапа отказались, а в итоге этого не видно — запишите там строку «| {stage} | … | {skip} — {refused} |»"
    if new and (state == "остановлена" or state == "идёт" and not again):
        return False, (f"{name}: {'остановлена и не начата заново' if state == 'остановлена' else 'отчёт говорит «идёт»'} — закончите её, "
                       f"а если пользователь отказался, запишите в итоге строку «| {stage} | … | {skip} — <причина> |»")
    # what the audit found is answered for like the acceptance's (undecided); left here: it has not ended, or its
    # line says PASS and «релиз заблокирован», the mark of an open P0, at once
    unsure = not new or not ended or state == "пройдена"
    if key == "audit" and unsure and not ("PASS" in verdict and "заблокирован" not in verdict or "PASS" in cell):
        return False, (f"аудит безопасности: {verdict or 'отчёта нет'} — проведите security-audit (или исправьте находки), а если "
                       "пользователь от него отказался, запишите в итоге строку «| Безопасность | … | пропущен — <причина> |»")
    if not new:
        return True, ""
    late = after_work.stale(root, version, folder, key, ref) if ended else None
    if ended and (left := undecided(root, folder, key, late, again)):
        return False, left
    if again:
        return True, ""
    if again is False:
        return False, f"{name}: отказ от повторной проверки записан без причины — {row} «без перепроверки — <причина>»"
    left = f"; если пользователь от этого отказался, {row} «без перепроверки — <причина>»"
    names = lambda found: ", ".join(found[:6]) + (" …" if len(found) > 6 else "")
    if state == "нет" and key == "ui":
        return False, (f"{name}: у продукта есть экраны, а отчёта {file} с вердиктом нет — проведите её ({skill}), а если пользователь отказался, "
                       f"запишите в итоге строку «| {stage} | … | {skip} — <причина> |»" +
                       ("; правка не задела экраны — допишите в строку «Малая итерация» «UI-тесты: не затронуты»" if small_row(folder) else ""))
    if state == "нет":
        return False, (f"{name}: в итоге стоит PASS, а отчёта {file} с вердиктом нет, и не видно, какой код проверяли — верните отчёт из git "
                       f"или проверьте заново ({skill}){left}")
    if late is None:
        return False, f"{name}: {after_work.unseen(sha)}; не нашёлся — проверьте заново ({skill}){left}"
    if late:
        return False, (f"{'после аудита' if key == 'audit' else 'после проверки приложения'} код менялся ({names(late)}) — перепроверьте "
                       f"затронутое ({skill}){left}")
    # a check looks at the files as they lie here, a version takes only what is committed
    if ref == "HEAD" and (lying := after_work.changed(root, "HEAD", None, key)):
        return False, (f"{name}: в коде есть незакоммиченные правки ({names(lying)}), в версию они не войдут — нужные закоммитьте и "
                       f"перепроверьте затронутое, ненужные уберите, о чужих спросите{left}")
    return True, after_work.moved(root, version, key, sha, ref)


def proving(root: Path, version: str, folder: Path) -> tuple[bool, str]:
    """Step 0 for the stands and CI: (done or refused, what is missing; on a passed step — what to prove again)."""
    refused = w.declined(root / "documentation", version)
    no_stand = w.STANDS in refused or excused(stage_cell(folder, "Стенды"), r"^не собирал\w*")
    # the stands are not needed at all: CI has its checks to run without one
    no_ci = no_stand and not w.no_services({w.STANDS: refused.get(w.STANDS) or stage_cell(folder, "Стенды")}) or w.CI in refused or excused(stage_cell(folder, "CI"), r"^не подключал\w*")
    left, notes, names = [], [], []
    if not no_stand:
        lying = list(w.uncommitted(root).get(w.STANDS, {}))
        if why := w.stands_lack(root, folder) or (f"не закоммичено: {w.few(lying)}" if lying else ""):
            left.append(f"тестовый стенд: {why} (deploy-topology, MODE stands)")
            names.append("стенды")
        notes.append(w.stands_moved(root))
    if not no_ci:
        ready, note = w.ci_ready(root, folder)
        if ready:
            notes.append(note)
        else:
            left.append(f"CI: {note or 'проверок нет, или этап не закончен'} (ci-pipeline)")
            names.append("CI")
    if not left:
        return True, "; ".join(filter(None, notes))
    lines = ", ".join(f"«{version} · {x} · <причина>»" for x in names)
    return False, "; ".join(left) + f". Доделайте этап, а если пользователь отказался, запишите в \"declined\" (documentation/.dev-pipeline.json) {lines}"


DONE = re.compile(r"·\s*заверш[её]н(?:[\s·,(\d.:+–)-]|обновлено|в\b|UTC|МСК)*$")   # the time may follow, another word may not


def cases_left(root: Path, folder: Path, ref: str) -> subprocess.CompletedProcess:
    tool = Path(__file__).resolve().parents[2] / "ui-test-cases" / "scripts" / "affected_cases.py"
    return subprocess.run([sys.executable, str(tool), str(root), "--rest", str(folder / "test-run.md"), "--until", ref], capture_output=True, text=True)


def only_stale(why: str) -> bool:
    """Whether a case is named only because the code changed after it passed: that is what «без перепроверки» takes off, not a run it never had."""
    return all(re.match("после прогона на |не видно, ", x) for x in why.split("; "))


def one_browser(root: Path, folder: Path, ref: str) -> str:
    """A small iteration owes no full set, but a case it did run counts only when every browser the user chose has it, on the code
    that goes out; "" — each has. What no browser has is the verdict's matter, as with one browser."""
    out = cases_left(root, folder, ref).stdout
    part = re.search(r"^не во всех выбранных браузерах: (.*)$", out, re.M)
    some = set(re.findall(r"TC-\d+", part.group(1))) if part else set()
    again = excused(stage_cell(folder, "UI-тесты"), "без перепроверки")
    gaps = [f"{tc} ({why})" for tc, why in (x.split("\t", 1) for x in out.splitlines() if "\t" in x) if tc in some and not (again and only_stale(why))]
    return gaps and ("полный набор здесь не нужен («Полный набор» — для обычной итерации), но прогнанные кейсы есть не во всех выбранных браузерах: "
                     + ", ".join(gaps[:12]) + (f" и ещё {len(gaps) - 12}" if len(gaps) > 12 else "") + " — прогоните их там, а если пользователь "
                     "отказался от браузера, исправьте строку «Браузеры:» в test-run.md") or ""


def unproven(root: Path, folder: Path, ref: str, docs: Path) -> str | None:
    """The cases that have not passed on the code that goes out and what to do; "" — each has; None — the project has no cases."""
    p = cases_left(root, folder, ref)
    total = re.search(r"^всего: \d+ из (\d+)$", p.stdout, re.M)
    if "нет папки" in p.stdout or total and total.group(1) == "0":
        lying = any(re.search(r"^## TC-\d", w.read(f), re.M) for f in (docs / "documentation").glob("ui/**/*.md") if "test-cases" in f.as_posix())
        return "тест-кейсы лежат в documentation/ui, но не закоммичены, и в версию они не войдут — закоммитьте их" if lying else None
    if not total:
        return "не посчитать, какие кейсы прошли на итоговом коде: " + ((p.stdout + p.stderr).strip().splitlines() or ["affected_cases.py не ответил"])[-1]
    rows = [x.split("\t", 1) for x in p.stdout.splitlines() if "\t" in x]
    if excused(stage_cell(folder, "UI-тесты"), "без перепроверки"):   # the user's no to a second look at what has passed; what never ran stays
        rows = [r for r in rows if not only_stale(r[1])]
    if not rows:
        return ""
    blind = [x.partition(": ")[2] for x in p.stdout.splitlines() if x.startswith("не видно: ")]
    return (f"на итоговом коде ещё не прошли кейсы ({len(rows)} из {total.group(1)}): {', '.join(r[0] for r in rows[:12])}"
            + (f" и ещё {len(rows) - 12}" if len(rows) > 12 else "") + "; почему каждый — affected_cases.py --rest" + "".join(f"; {x}" for x in blind)
            + " — прогоните их новым разделом «Полный набор перед меткой» (ui-test-cases run), а если пользователь отказался, запишите под его "
            "заголовком «Пропущен — <причина>»"
            + ("; упавшие, которые решили не исправлять, снимает «Исправить: нет — <причина>» под вердиктом" if any("не прошёл — " in r[1] for r in rows) else ""))


def full_set(folder: Path, new: bool, root: Path | None = None, ref: str = "HEAD", docs: Path | None = None) -> str:
    """Why the full set before the tag does not count, by the report of this version's folder; "" — it does, or none is asked: no
    acceptance ran, the user refused it, or the iteration is a small one (one_browser alone holds it). The last section answers: after fixes the set is run once
    more. Each answer has the words «Полный набор» — tag_iteration.py holds the tag by them. root — the project, when the folder
    is not its own but a copy; ref — the code that goes out; docs — as in checked."""
    root, cell = root or folder.parents[2], stage_cell(folder, "UI-тесты")
    docs = docs or root
    if not (folder / "test-run.md").is_file() or new and (small_row(folder) or excused(cell, "^пропущен[а-я]*") or
                                                          re.match("нет экранов", cell, re.I) and not w.drawn(docs / "documentation")):
        if new and (folder / "test-run.md").is_file() and small_row(folder) and not excused(cell, "^пропущен[а-я]*"):
            return one_browser(root, folder, ref)
        return ""
    parts = [x for x in re.split(r"^(?=## )", w.read(folder / "test-run.md"), flags=re.M) if x.startswith("## Полный набор перед меткой")]
    parts = [x for x in parts if not re.match(r"[^·\n]*· (?:разбор|повтор)", x)] if new else parts[:1]
    if new and not parts and (left := unproven(root, folder, ref, docs)) is not None:   # every case ran and nothing changed since: nothing to add
        return left and f"в test-run.md нет раздела «Полный набор перед меткой»: {left}"
    if not parts:
        return ("в test-run.md нет раздела «Полный набор перед меткой» — прогоните кейсы вне последнего прогона "
                "(affected_cases.py --rest) или запишите там «Пропущен — <причина>» (pipeline → End, шаг 4)")
    head, _, body = parts[-1].partition("\n")
    skip = re.search(r"^\W*Пропущен\W* —(.*)", body, re.M | re.I)
    if not new:   # as it always was read
        return "" if "завершён" in head or skip else "раздел «Полный набор перед меткой» в test-run.md не завершён"
    if skip and excused(re.sub(r"\(решил[^)]*\)", "", skip.group(1)), "^"):   # who decided is no reason
        return ""
    if DONE.search(head.rstrip()):
        left = unproven(root, folder, ref, docs)
        return f"«Полный набор перед меткой» в test-run.md не полный: {left}" if left else ""
    return ("«Полный набор перед меткой» в test-run.md пропущен без причины — допишите её: «Пропущен — <причина>»" if skip else
            "раздел «Полный набор перед меткой» в test-run.md не завершён — закончите прогон и допишите в конец заголовка «· завершён», а если "
            "пользователь отказался, запишите под ним «Пропущен — <причина>»")


# a line of run-report.md about one change: its mark — or the commit's number — first, the fields between «·»
SAID = re.compile(r"^[\s>*`-]*(?:[Кк]оммит\s+[`*]*)?(chat-\d+|fix/[^\s`*·]+|[0-9a-f]{7,40})[`*]*\s*·", re.M)
# what deploy-topology itself writes and checks, in its own commit; the config schema in the program's code is not among it
STAND = re.compile(r"(?:.*/)?(?:Dockerfile[^/]*|[^/]*\.Dockerfile|(?:docker-)?compose[^/]*\.ya?ml)|(?:(?!(?:src|app|lib|internal|pkg)/)[^/]+/)?(?:docker|nginx|deploy)/.*")


def commits_of(root: Path, version: str, ref: str, closed: bool) -> list[str] | None:
    """The version's own commits, oldest first: what neither the main branch nor a version before it has. None — nothing tells where
    it began. A branch merged before its close has lost some or all of them by that rule: then those on the branch itself since the
    commit that opened it are its own too."""
    older = lambda name: memory.VERSION.fullmatch(name) and memory.vkey(name) < memory.vkey(version)
    known = plan_state.main_refs(root) + [
        r for r in git(root, "for-each-ref", "--format=%(refname)", "refs/tags/v*", "refs/heads/iteration/", "refs/remotes/origin/iteration/")[1].split()
        if older(r.rsplit("/", 1)[-1].removeprefix("v") if r.startswith("refs/tags/") else r.rsplit("/", 1)[-1])]
    found = git(root, "rev-list", "--reverse", "--topo-order", ref, "--not", *known)[1].split() if known else []
    if closed:
        return found
    opened = git(root, "log", "--reverse", "--format=%H", f"-S(^|[^0-9.]){re.escape(version)} · ", "--pickaxe-regex", ref, "--",
                 "documentation/.dev-pipeline.json")[1].split()[:1]
    if not opened or found and not any(git(root, "merge-base", "--is-ancestor", opened[0], r)[0] == 0 for r in plan_state.main_refs(root)):
        return found or None
    # --first-parent: once main is merged back, the colleagues' commits there come after the opening one as well
    since = lambda *how: git(root, "rev-list", "--reverse", "--topo-order", *how, ref, "--not", f"{opened[0]}^@")[1].split()
    own = {*found, *since("--first-parent")}
    return [sha for sha in since() if sha in own]


def patches(root: Path, version: str, folder: Path, ref: str) -> tuple[bool, str] | None:
    """Step «0 патч»: (whether the older versions released while this one was open are in it, what to do); None — there were none.
    Released after the opening is told by the dates the commits were written on, which sending a branch keeps: the tagged commit against this
    version's first. Tags from before it are not asked about, though a squash merge leaves them out of every later history."""
    line = set(git(root, "rev-list", "--first-parent", ref)[1].split())   # a fix branch merged in may be older than the version
    first = next((sha for sha in commits_of(root, version, ref, False) or [] if sha in line), "")
    written = lambda commit: int(git(root, "log", "-1", "--format=%at", commit)[1] or 0)
    since = written(first) if first else 0
    out = [v for t in git(root, "tag", "--list", "v*")[1].split() if memory.VERSION.fullmatch(v := t[1:]) and memory.vkey(v) < memory.vkey(version)
           and first and written(f"refs/tags/{t}") > since]
    within = lambda sha: git(root, "merge-base", "--is-ancestor", sha, ref)[0] == 0
    said = lambda v: re.search(rf"Патч\W+{re.escape(v)}\W+перенес[её]н\W+([0-9a-f]{{7,40}})\b", w.read(folder / "summary.md"), re.I)
    left = [v for v in sorted(out, key=memory.vkey) if not (plan_state.came_in(root, f"refs/tags/v{v}", v, ref) or (m := said(v)) and within(m.group(1)))]
    if not left:
        return (True, "") if out else None
    v = left[-1]
    return False, (f"{', '.join(left)}: выпущено, пока {version} была в работе, а исправления здесь нет — на ветке iteration/{version}: git merge v{v}, потом "
                   "повторите тест той ошибки (work → references/chat-change.md → A defect in the released version); перенесено иначе — строка в "
                   f"итоге «Патч {v} перенесён: <коммит в этой ветке>»")


def brought(root: Path, sha: str) -> list[str]:
    """The files of the program one commit changes. A merge changes what differs from both its sides and from what git makes of them
    itself: a conflict solved by hand."""
    parents = git(root, "rev-list", "--parents", "-n", "1", sha)[1].split()[1:]
    sides = [after_work.changed(root, p, sha) or [] for p in parents or ["4b825dc642cb6eb9a060e54bf8d69288fbee4904"]]   # git's empty tree
    files = [f for f in sides[0] if all(f in s for s in sides[1:]) and not f.startswith("documentation/")]
    if files and len(parents) > 1:   # git before 2.35 does not know the option: then all of them are asked about
        own = after_work.raw(root, "show", "--remerge-diff", "--no-relative", "--name-only", "--format=", "-z", sha)
        kept = set(files if own is None else map(project_scope.seen_from(root), own.split("\0")))
        files = [f for f in files if f in kept]
    return files


def review_lines(text: str) -> dict[str, list[str]]:
    """The lines about changes in a run report, by the mark or the commit's number each begins with."""
    at = [m.start() for m in SAID.finditer(text)]
    lines: dict[str, list[str]] = {}
    for a, b in zip(at, at[1:] + [len(text)]):   # to the next one or an empty line: a long list of files may be wrapped
        block = re.split(r"\n\s*\n|\n#", text[a:b])[0]
        lines.setdefault(SAID.match(block).group(1), []).append(" ".join(block.split()))
    return lines


def unreviewed(root: Path, version: str, folder: Path, ref: str, closed: bool) -> tuple[bool, str] | None:
    """Step «0 правки»: (whether a review read every change of code in a version with no plan, what is wrong). None — not asked."""
    lines = review_lines(w.read(folder / "run-report.md"))
    if closed and not lines:
        return None
    shas = commits_of(root, version, ref, closed)
    if shas is None:
        return True, "не видно, с какого коммита началась версия, — кто смотрел её правки, не сверено"
    said = {sha: git(root, "log", "-1", "--format=%B", sha)[1] for sha in shas}
    marks = {sha: re.findall(r"^Plan-Unit:\s*(\S+)\s*$", said[sha], re.M) for sha in shas}
    if not small_row(folder) and not lines and not any(m.startswith(f"{version}/chat-") for ms in marks.values() for m in ms):
        return None   # nothing says it is a small one: step 3 asks for the plan
    prefix = git(root, "rev-parse", "--show-prefix")[1]
    field = lambda line, name: next((x.partition(":")[2] for x in line.split("·") if x.strip(" *`").lower().startswith(name)), "")
    passed = lambda line: re.match(r"\W*COMMIT\b", field(line, "ревью"))
    names = lambda line, f: re.search(rf"(?<![\w./-])(?:(?:\.\.?/)+|{re.escape(prefix)})?{re.escape(f.rpartition('../')[2])}(?![\w/-]|\.\w)", field(line, "файлы"))
    def newer(sha: str, key: str) -> list[str]:
        """The lines of this mark that were not there before the commit, whoever added them since: a line already there is about the
        code as it was. The report as it is now is compared, so one not committed yet counts and a removed report does not."""
        seen: Counter = Counter()
        for p in git(root, "rev-list", "--parents", "-n", "1", sha)[1].split()[1:]:
            was = after_work.raw(root, "show", f"{p}:./documentation/plans/{version}/run-report.md") or ""
            seen |= Counter(review_lines(was).get(key, []))
        return list((Counter(lines[key]) - seen).elements())
    wrong: dict[str, list[str]] = {}   # what is wrong → the files
    for n, sha in enumerate(shas):
        ids = [m.removeprefix(f"{version}/") for m in marks[sha]]
        if ids and all(re.match(r"\d+(?:\.\d+)+/", m) for m in ids):
            continue   # another version's, under this one or merged into it: its own close asked
        files = brought(root, sha)
        subject = said[sha].partition("\n")[0]
        if re.match(r"build\(deploy\)", subject) or "stand" in ids:
            files = [f for f in files if not STAND.fullmatch(f.rpartition("../")[2])]
        # made on its own branch: its last commit says what the reviewer read there (plan_state.py)
        if not files or any(m.startswith("fix/") and m in marks[s] and plan_state.REVIEWED.search(said[s]) for m in ids for s in shas[n:]):
            continue
        keys = [k for k in lines if k in ids or re.fullmatch(r"[0-9a-f]{7,40}", k) and sha.startswith(k)]
        name = ", ".join(i for i in ids if i.startswith(("chat-", "fix/"))) or f"коммит {sha[:8]} «{subject}»"
        if not keys:
            wrong.setdefault(f"{name}: в run-report.md нет строки о ревью", []).extend(files)
        elif not all(passed(lines[k][-1]) for k in keys):
            wrong.setdefault(f"{name}: последняя строка о ревью — не COMMIT", []).extend(files)
        else:
            said_of = lambda rows: [f for f in files if any(names(x, f) for x in rows)]
            known, fresh = said_of([x for k in keys for x in lines[k]]), said_of([x for k in keys for x in newer(sha, k)])
            if miss := [f for f in files if f not in known]:
                wrong.setdefault(f"{name}: изменено больше, чем в строке о ревью", []).extend(miss)
            if again := [f for f in known if f not in fresh]:
                wrong.setdefault(f"{name}: после записи о ревью код менялся ещё раз", []).extend(again)
    if not wrong:
        return True, ""
    parts = [f"{what} ({', '.join(list(dict.fromkeys(f))[:6])}{' …' if len(set(f)) > 6 else ''})" for what, f in wrong.items()]
    return False, ("; ".join(parts[:4]) + (f"; и ещё {len(parts) - 4}" if len(parts) > 4 else "") + " — покажите эти правки ревьюеру "
                   f"(code-review-unit) и запишите в documentation/plans/{version}/run-report.md новой строкой «chat-1 · база <коммит> · файлы: … · ревью: COMMIT "
                   "(review-medium) · тесты: …»; у коммита без Plan-Unit первым в строке — его номер")


def only_planned(root: Path) -> bool:
    """Whether documentation/.dev-pipeline.json differs from its commit by the changes chosen for a plan alone — and by the
    project's number, which is written along with them the first time."""
    rest = lambda text: {k: v for k, v in json.loads(text or "{}").items() if k not in ("planned", "id")}
    try:
        return rest(memory.read(root / "documentation/.dev-pipeline.json")) == rest(
            git(root, "show", "HEAD:./documentation/.dev-pipeline.json")[1])
    except (ValueError, AttributeError):
        return False


def forgot(root: Path, version: str) -> list[str]:
    """The commits after the tag that change documents the tag should have carried. A document added to the released version
    is none of them: its commit's last block of lines holds «Kit-Document: <version>» (the session's attribution may stand
    there too, or in a block of its own below) and it changes documents alone — anything of the program (after_work.is_code, or outside documentation/) is a new
    version's."""
    def added(sha: str) -> bool:
        parents, _, said = git(root, "log", "-1", "--format=%P%x00%B", sha)[1].partition("\0")
        blocks = [block.splitlines() for block in re.split(r"\n\s*\n", said.strip())]
        while len(blocks) > 1 and f"Kit-Document: {version}" not in blocks[-1] and all(re.match(r"[A-Za-z][\w-]*: \S", x) for x in blocks[-1]):
            blocks.pop()
        if " " in parents or f"Kit-Document: {version}" not in blocks[-1]:
            return False
        files = after_work.raw(root, "show", "--relative", "--no-renames", "--name-only", "--format=", "-z", sha)
        return files is not None and all(f.startswith("documentation/") and not after_work.is_code(f)
                                         for f in (x.strip("\n") for x in files.split("\0")) if f)
    found = git(root, "log", "--format=%H", f"v{version}..HEAD", "--", "documentation", ":!documentation/plans")[1].split()
    return [sha for sha in found if not added(sha)]


def carried(row: list, old: str) -> str:
    """The whole table row that promises once more what <old>, the last version, did: a new number in the first column, the old
    name in words. A second carrying replaces the note of the first."""
    what = re.sub(r"\s*[—–-]\s*перенесено,.*$", "", row[1] if len(row) > 1 else "") or "<что обещали>"
    where = row[2] if len(row) > 2 and row[2] else "<где записано>"
    return f"«| О-<новый номер> | {what} — перенесено, {memory.name(row, old)} | {where} |»"


def main() -> None:
    args = sys.argv[1:]
    version = args[args.index("--version") + 1] if "--version" in args else None
    root = project_scope.resolve(next((a for a in args if not a.startswith("--") and not re.fullmatch(r"\d+(\.\d+)+", a)), "."), "--new" in args)
    if not version:
        _, branch = git(root, "rev-parse", "--abbrev-ref", "HEAD")
        m = re.fullmatch(r"iteration/(\d+(?:\.\d+)*)", branch)
        version = m.group(1) if m else None
    if not version:
        print("close: версия не найдена — запустите на ветке iteration/<версия> или с --version")
        sys.exit(1)
    steps: list[tuple[str, bool, str]] = []

    code, tag_sha = git(root, "rev-list", "-n", "1", f"v{version}")
    tagged = code == 0 and bool(tag_sha)
    # the code that goes out: the tag's, for what came later is another version's; before it the iteration's branch, whichever is open here
    branch = f"iteration/{version}"
    local = git(root, "rev-parse", "-q", "--verify", f"refs/heads/{branch}")[0] == 0
    away = local and git(root, "symbolic-ref", "-q", "--short", "HEAD")[1] != branch
    mark = f"refs/pipeline/untagged/{version}/commit"   # the branch was not sent: the commit that was checked and closed
    waits = git(root, "rev-parse", "-q", "--verify", mark)[0] == 0
    untagged = ""   # the user's no to a tag, with its reason
    if not tagged and w.no_tag(root, version, f"refs/heads/{branch}" if local else ""):
        untagged = w.refusals(root / "documentation", version)[0].get(w.TAG) or "пользователь отказался"
    sealed = f"refs/tags/v{version}" if tagged else mark if waits else ""
    ref = sealed or (f"refs/heads/{branch}" if away else "HEAD")
    kept = sealed or (git(root, "log", "-1", "--diff-filter=AM", "--format=%H", ref, "--", f"documentation/plans/{version}")[1]
                      if untagged else "")   # the commit that holds the closed version
    later = bool(kept) and moved_on(root, version, kept)
    if untagged and later and not local:   # no tag and no branch: HEAD is the next work's code
        ref = kept
    way = elsewhere(root, version, sealed.removeprefix("refs/tags/")) if sealed else ""
    with as_closed(root, version, kept, bool(way), bool(sealed) or later) as (docs, folder):
        # the cleanup removes plan.md: it was there when git has ever held it
        planned = (folder / "plan.md").exists() or bool(git(root, "log", "-1", "--format=%h", ref, "--",
                                                            f"documentation/plans/{version}/plan.md")[1])
        if not (tagged or kept) and w.answers(docs) is None:
            steps.append(("0 служебные файлы", False, "documentation/.dev-pipeline.json испорчен — сначала поправить его: ответы, данные в этой версии, не читаются"))
        elif not (tagged or kept) and not todays_look(root, docs, version):
            steps.append(("0 служебные файлы", False, older_files.line(root, version)))
        if not kept and (step := patches(root, version, folder, ref)):
            steps.append(("0 патч", *step))
        if not planned and todays(root, docs, version) and (step := unreviewed(root, version, folder, ref, bool(sealed) or later)):
            steps.append(("0 правки", *step))
        if planned and todays(root, docs, version) and not (sealed or later):   # a small iteration builds neither
            steps.append(("0 стенды и CI", *proving(root, version, folder)))
        for key, name in (("ui", "0 UI-тесты"), ("audit", "0 аудит")):
            if step := checked(root, version, folder, key, ref, docs):
                steps.append((name, *step))

        # the kit is asked in every version. That the build script is not there says nothing: waiting for it
        # would let the first version close unasked. Only a version closed before that is asked by its script
        script = git(root, "cat-file", "-e", f"{kept}:./scripts/build-images.sh")[0] == 0 if kept else \
            (root / "scripts" / "build-images.sh").exists()
        new = todays(root, docs, version)
        if new or script:
            # a version already closed is not opened again over what its row says, nor when a permission runs out later
            shut = git(root, "for-each-ref", "--format=%(creatordate:short)", sealed)[1] if sealed else \
                git(root, "log", "-1", "--format=%cs", kept)[1] if kept else ""
            steps.append(("0 релиз", *kit_step(root, version, folder, new and not sealed and not later, bool(sealed) or later,
                                               date.fromisoformat(shut) if shut else date.today())))

        open_docs = [d[0].label for d in doc_state.differing(root, [])[0]]
        theirs = "отличия в documentation/ — уже следующей работы, эту версию сверили при закрытии"
        steps.append(("1 штамп", later or not open_docs, "" if not open_docs else theirs if later else
                      "отличаются от последнего штампа: " + ", ".join(open_docs) + " (doc_state.py dirty)"))
        # the refusal of a tag is left uncommitted on main for the next iteration's branch (tag_iteration.py)
        # so is a plugin change put into the next plan while no version is open (upgrade-code, step 2)
        _, dirty = git(root, "status", "--porcelain", "--", "documentation", ":!documentation/plans",
                       *([":!documentation/.dev-pipeline.json"] if untagged or only_planned(root) else []))
        steps.append(("2 сайт", later or not dirty, "" if not dirty else theirs if later else
                      f"не закоммичено в documentation/: {len(dirty.splitlines())} файл(ов) — пересоберите сайт и закоммитьте"))
        summary = folder / "summary.md"
        unplanned = summary.exists() and not planned and not small_row(folder)
        steps.append(("3 итог", summary.exists() and not unplanned,
                      f"нет documentation/plans/{version}/summary.md (pipeline → references/summary.md)" if not summary.exists() else
                      "нет плана и нет строки «| Малая итерация | … |» в итоге — либо это малая итерация (запишите строку: "
                      "что пропущено и почему, pipeline → references/summary.md), либо плана не хватает (plan)"
                      if unplanned else ""))
        if steps[-1][1]:   # what the last version left to this one is answered for, or it is put off silently once more
            _, taken, odd = memory.after_release(root, version)
            odd = [] if later else odd   # rows written after the next work started are not this version's to read
            last = memory.last_closed(root, version, ref)
            owed = memory.promised(last)
            if taken:
                steps[-1] = ("3 итог", False, f"в {memory.AFTER} ещё стоит «взято в {version}»: {memory.named(taken)} — сделанное перенесите в "
                             "раздел «## Сделано» этого файла (№ · что было · версия · чем закрыто), несделанное верните в «ждёт», "
                             "и скажите о нём в строке «Прошлый итог»")
            elif odd:
                steps[-1] = ("3 итог", False, memory.unread(odd))
            elif owed and not memory.past_row(summary):
                steps[-1] = ("3 итог", False, f"прошлая версия обещала: {'; '.join(map(memory.shown, owed[:4]))}{' …' if len(owed) > 4 else ''} — "
                             "запишите строку «| Прошлый итог | … |»: " + ("по каждому номеру — сделано, нет и почему или больше не нужно"
                             if any(map(memory.promise, owed)) else "что сделано и что нет") + " (pipeline → references/summary.md)")
            # one by one — until the next work starts: a row added to the old summary later does not reopen this version
            elif not later and owed and (silent := memory.unanswered(last, summary)):
                old = last.parent.name
                steps[-1] = ("3 итог", False, f"версия {old} обещала, а в итоге об этом ни слова: {'; '.join(map(memory.shown, silent[:4]))}"
                             f"{' …' if len(silent) > 4 else ''} — назовите каждый номер в строке «| Прошлый итог | … |» (сделано; нет и "
                             "почему; больше не нужно — по слову пользователя) или, если обещано снова, добавьте в таблицу «Обещано следующей версии» "
                             f"строку с новым номером, прежний остаётся словами «{memory.name(silent[0], old)}»: {carried(silent[0], old)}")
        if steps[-1][1] and w.oq is not None and not later:   # a note, not a ✗: open questions outlive the iteration, the summary names them
            try:
                left = w.oq.pending(w.oq.collect(root))
            except Exception:
                left = []
            if left:
                steps[-1] = ("3 итог", True, "открытые вопросы (назвать в итоге): " + "; ".join(left))
        seen = memory.reviewed(root)
        newer = later and bool(seen) and memory.vkey(seen) > memory.vkey(version)   # a later version's lessons have taken its place
        why = "" if newer else f"в {memory.LESSONS} нет строки «Последний разбор: версия {version}» — запишите уроки версии " \
            "(reflect → The project's lessons); новых нет — только эту строку" if seen != version else \
            f"{memory.LESSONS} не закоммичен" if git(root, "status", "--porcelain", "--", memory.LESSONS)[1] else ""
        steps.append(("3 уроки", not why, why))
        late = ""
        if tagged and not later:   # until the next work starts, a commit here is one the close forgot
            if after := forgot(root, version):
                late = f"после метки ещё коммиты в документах ({len(after)}) — метка не несёт их"
        full = full_set(folder, todays(root, docs, version), root, ref, docs)
        steps.append(("4 метка", (tagged or bool(untagged)) and not late and not full,
                      full or late or (f"без метки: {untagged}" if untagged else "" if tagged else
                                       f"нет метки v{version} — её ставит tag_iteration.py, отправив ветку")))
        # the author date, not the committer's: sending the branch later may rewrite the tagged commit and would move the
        # committer date past a finished reflect; with the tag still waiting for the branch, the commit it belongs on
        _, last = git(root, "log", "-1", "--format=%at", kept or "HEAD")
        last_utc = datetime.fromtimestamp(int(last), timezone.utc).strftime("%Y-%m-%d %H:%M") if last else ""
        why = ""
        if memory.plugin_author(root):   # for the others the plugin's own faults are reviewed only when asked
            text = memory.read(memory.kept(memory.reports(), root, ".md", also=version))
            until, gap = memory.covered(text, version, memory.opened(root, version)[0])
            reflected = until >= last_utc[:15]   # ten-minute slack; a run after the tag ends later anyway
            why = ("в разборе сессий нет раздела этой версии — запустите reflect" if not memory.sections(text, version) else
                   "" if reflected else
                   f"разбор этой версии пропустил время с {until} до {gap} UTC — запустите reflect, он начнёт с этого места" if gap else
                   f"разбор этой версии кончается {until} UTC, а итерация шла до {last_utc} — запустите reflect с этого места")
        lost = "" if why or not memory.plugin_author(root) else next(
            (m.group(1) for x in memory.sections(text, version) for m in re.finditer(r"^Прочитано: .*(журналы неполные.*)$", x, re.M)), "")
        if memory.ask_standing(root):   # a report alone used to keep the review going; now the user's word does
            lost = "прежние отчёты есть, а о постоянном разборе не спрашивали — задайте этот вопрос один раз (reflect → The standing review)"
        steps.append(("5 reflect", not why, why or lost))
        steps.append(("6 серверы и стенд", *cleaned(root, version, later)))

    first = next((i for i, (_, ok, _) in enumerate(steps) if not ok), None)
    for i, (name, ok, why) in enumerate(steps):
        mark = "✅" if ok else "✗"
        note = f" — {why}" if why else ""
        if ok and first is not None and i > first and name.startswith("4"):   # a reflect part may come early
            note = " — сделано раньше шага, который ещё не закрыт (порядок нарушен)"
        print(f"{mark} {name}{note}")
    for line in w.refusal_lines(root / "documentation", version):
        print(line)
    if way and any(not ok for name, ok, _ in steps if name in ("0 правки", "0 UI-тесты", "0 аудит") or name == "4 метка" and full):
        print(f"close: отчёты версии {version} взяты из {f'метки v{version}' if tagged else 'коммита, на котором её закрыли'}: в открытой ветке этого коммита "
              f"нет, и дописанное здесь в отчёт не засчитается (строка в summary.md — засчитается). Сначала {way}, потом дописать и запустить проверку снова")
    if first is None:
        print(f"close: итерация {version} закрыта")
        sys.exit(0)
    print(f"close: дальше — шаг «{steps[first][0]}»" + (" — метку ставить только после шагов 0–3"
                                                         if steps[first][0][0] < "4" else ""))
    sys.exit(2)


if __name__ == "__main__":
    main()
