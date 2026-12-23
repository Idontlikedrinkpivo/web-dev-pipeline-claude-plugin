#!/usr/bin/env python3
"""Write scan/summary.txt of a kit in the registry's form, from what trivy_images.py wrote.

Usage: scan_summary.py <scan dir> <version>

Copied into the project's scripts/ beside trivy_images.py, as it is (Python and TypeScript projects alike);
scripts/build-images.sh runs it after the scan — also when the scan stopped the build, so the operators and
the owner see what stopped it. The summary:

    Проверка образов комплекта <версия> — <YYYY-MM-DD>
    Сканер: Trivy <версия>, база уязвимостей от <YYYY-MM-DD HH:MM> UTC; проверки: уязвимости (пакеты ОС и <язык>) и секреты.
    Вышла новая версия сканера — <новая>; комплект проверен версией <версия>. Новая придёт с обновлением плагина dev-pipeline.

    <образ:тег, выровнено по самому длинному> (<ОС версия>, <N> пакетов ОС, <M> пакетов <язык>)
      уязвимостей: <всего> (CRITICAL a, HIGH b, MEDIUM c, LOW d); секретов: s
    …
    Полные отчёты: trivy-backend.json, trivy-frontend.json.

Everything comes from images.json (trivy_images.py describes it) and the reports it lists — no Docker, no network,
no clock: the same folder gives the same bytes on another day and another machine, so deploy_check.py can build
the text again and compare. The OS is the report's Metadata.OS. «без уровня N» is added only when N > 0.

An image that was not checked — its scan failed, or its report is absent, not JSON, changed since the scan or of
another image — has «проверка остановлена: <причина>» instead of counts, and the second line of the summary says
«КОМПЛЕКТ НЕ ПРОВЕРЕН»: a skipped check must never read as «0 уязвимостей».
Exit 0: every image checked; 1: something was not (the summary is written all the same), or there is no images.json
(then nothing is written). Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

LEVELS = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
LISTING = "images.json"   # as in trivy_images.py, which writes it
FORMAT = 1
UNCHECKED = "КОМПЛЕКТ НЕ ПРОВЕРЕН"
STOPPED = "проверка остановлена"


def one_line(why) -> str:
    return " ".join(str(why).split())


def read_listing(scan_dir) -> dict:
    """trivy_images.py's images.json; ValueError when there is none. One that cannot be read is a failed scan."""
    path = Path(scan_dir) / LISTING
    if not path.is_file():
        raise ValueError(f"в {scan_dir} нет {LISTING} — перечня проверенных образов. Скопируйте заново trivy_images.py "
                         "и scan_summary.py из deploy-topology/scripts/ в scripts/ проекта и повторите скан")
    try:
        listing = json.loads(path.read_text(encoding="utf-8"))
        if listing["format"] != FORMAT:
            why = f"{LISTING} другого формата — скопируйте заново trivy_images.py и scan_summary.py"
        else:
            for key in ("day", "scanner", "newer", "database", "failed"):
                listing[key]
            for image in listing["images"]:
                for key in ("name", "id", "report", "sha256", "packages", "failed"):
                    image[key]
            return listing
    except (ValueError, KeyError, TypeError):
        why = f"перечень {LISTING} не читается"
    return {"format": FORMAT, "day": "дата неизвестна", "scanner": "неизвестна", "newer": None, "database": None,
            "failed": why, "images": []}


def checked_report(scan_dir, image: dict) -> tuple:
    """(the image's report, None), or (None, why it does not count)."""
    if image["failed"]:
        return None, image["failed"]
    name = image["report"]
    path = Path(scan_dir) / name
    if not path.is_file():
        return None, f"отчёта {name} нет в папке"
    data = path.read_bytes()
    try:
        report = json.loads(data.decode("utf-8"))
    except ValueError:
        report = None
    if not isinstance(report, dict):
        return None, f"отчёт {name} — не JSON"
    if hashlib.sha256(data).hexdigest() != image["sha256"]:
        return None, f"отчёт {name} изменён после скана или от другого прогона"
    if report.get("ArtifactName") != image["name"]:
        return None, f"отчёт {name} — о другом образе"
    return report, None


def plural(n, one, few, many):
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def counts(report):
    found = dict.fromkeys((*LEVELS, "UNKNOWN", "SECRET"), 0)
    for result in report.get("Results") or []:
        for vuln in result.get("Vulnerabilities") or []:
            found[vuln.get("Severity") if vuln.get("Severity") in LEVELS else "UNKNOWN"] += 1
        found["SECRET"] += len(result.get("Secrets") or [])
    return found


def image_line(name, report, listed, width):
    os_info = (report.get("Metadata") or {}).get("OS") or {}
    parts = [f"{os_info['Family']} {os_info.get('Name', '')}".strip()] if os_info.get("Family") else []
    parts += [f"{n} {plural(n, 'пакет', 'пакета', 'пакетов')} {kind}" for kind, n in listed]
    return name.ljust(width) + (f" ({', '.join(parts)})" if parts else "")


def found_line(found):
    total = sum(found[k] for k in (*LEVELS, "UNKNOWN"))
    levels = ", ".join(f"{k} {found[k]}" for k in LEVELS)
    if found["UNKNOWN"]:
        levels += f", без уровня {found['UNKNOWN']}"
    return f"  уязвимостей: {total} ({levels}); секретов: {found['SECRET']}"


def render(version: str, listing: dict, checked: list, stopped: list) -> str:
    """The text. checked: [(image of the listing, its report or None, why not)], in the order of the lines."""
    width = max((len(image["name"]) for image, _r, _w in checked), default=0)
    good = [(image, report) for image, report, _w in checked if report is not None]
    languages = sorted({kind for image, _r in good for kind, _n in image["packages"] if kind != "ОС"})
    kinds = "пакеты ОС" + "".join(f" и {lang}" for lang in languages)
    scanner, newer = listing["scanner"], listing["newer"]
    lines = [f"Проверка образов комплекта {version} — {listing['day']}"]
    if stopped:
        lines.append(f"{UNCHECKED}: {STOPPED} — комплект не передаётся, пока сканирование не пройдёт целиком.")
    lines.append(f"Сканер: Trivy {scanner}, база уязвимостей от {listing['database'] or 'неизвестна'}"
                 + (f"; проверки: уязвимости ({kinds}) и секреты." if good else "."))
    if newer:
        lines.append(f"Вышла новая версия сканера — {newer}; комплект проверен версией {scanner}. "
                     "Новая придёт с обновлением плагина dev-pipeline.")
    lines.append("")
    if listing["failed"]:
        lines.append(f"{STOPPED}: {one_line(listing['failed'])}")
    for image, report, why in checked:
        if report is None:
            lines += [image["name"], f"  {STOPPED}: {one_line(why)}"]
        else:
            lines += [image_line(image["name"], report, image["packages"], width), found_line(counts(report))]
    if good:
        lines += ["", f"Полные отчёты: {', '.join(image['report'] for image, _r in good)}."]
    return "\n".join(lines) + "\n"


def build_summary(scan_dir, version: str) -> tuple:
    """(summary.txt's text, [what is not checked]) — writes nothing. ValueError without an images.json."""
    listing = read_listing(scan_dir)
    checked = [(image, *checked_report(scan_dir, image))
               for image in sorted(listing["images"], key=lambda image: image["report"])]
    stopped = [f"{image['name']}: {one_line(why)}" for image, report, why in checked if report is None]
    if listing["failed"]:
        stopped.insert(0, one_line(listing["failed"]))
    elif not checked:
        stopped.append(f"в {LISTING} нет ни одного образа")
    return render(version, listing, checked, stopped), stopped


def summarize(scan_dir, version: str) -> tuple:
    """build_summary(), written to <scan dir>/summary.txt — readable by its owner alone, as the reports beside it."""
    text, stopped = build_summary(scan_dir, version)
    path = Path(scan_dir) / "summary.txt"
    if path.exists():
        path.unlink()
    with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
        out.write(text.encode("utf-8"))
    return text, stopped


def main(argv):
    if len(argv) != 2:
        print("Использование: scan_summary.py <папка scan> <версия>", file=sys.stderr)
        return 1
    try:
        _text, stopped = summarize(argv[0], argv[1])
    except (OSError, ValueError) as err:
        print(f"scan_summary: {err}", file=sys.stderr)
        return 1
    print(f"scan_summary: {Path(argv[0]) / 'summary.txt'}")
    if stopped:
        print(f"scan_summary: {UNCHECKED} — {'; '.join(stopped)}", file=sys.stderr)
    return 1 if stopped else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
