#!/usr/bin/env python3
"""Write scan/summary.txt of a kit in the registry's form, from the reports trivy_images.py wrote.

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

The database date is VulnerabilityDB.UpdatedAt of `trivy version --format json`, and the packages are one more
call per image (`trivy image … --list-all-pkgs --skip-db-update`) — both through trivy_images.TRIVY, the same
image and cache the scan used; without trivy_images.py beside it both are unknown — the version lives there
only. The newer version is trivy_images.newer_release(): none, or no network — no line; the summary never switches.
The OS is the report's Metadata.OS. «без уровня N» is added only when N > 0.
Exit 1 when the folder has no report or a report is not JSON. Standard library only.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

LEVELS = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
LANGUAGES = {"python-pkg": "Python", "node-pkg": "Node.js", "gobinary": "Go", "jar": "Java", "rustbinary": "Rust"}


sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import trivy_images  # the same image and cache as the scan
except ImportError:
    trivy_images = None


def newer_scanner():
    """The newer scanner version, or None — also without network or with an older trivy_images.py."""
    lookup = getattr(trivy_images, "newer_release", None)
    return lookup() if lookup else None


def trivy_json(*args):
    if trivy_images is None:
        return None
    try:
        res = subprocess.run([*trivy_images.TRIVY, *args], capture_output=True, text=True)
        return json.loads(res.stdout)
    except (OSError, ValueError):
        return None


def database_date():
    """VulnerabilityDB.UpdatedAt as «YYYY-MM-DD HH:MM UTC», or «неизвестна»."""
    try:
        raw = trivy_json("version", "--format", "json")["VulnerabilityDB"]["UpdatedAt"]
        stamp = datetime.fromisoformat(re.sub(r"(\.\d{6})\d*", r"\1", raw).replace("Z", "+00:00"))
    except (KeyError, TypeError, ValueError):
        return "неизвестна"
    return stamp.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def packages(image):
    """[(kind, count)] — the OS first, then each language — or [] when the listing failed."""
    report = trivy_json("image", image, "--scanners", "vuln", "--list-all-pkgs", "--skip-db-update",
                        "--quiet", "--format", "json")
    found = []
    for result in (report or {}).get("Results") or []:
        count = len(result.get("Packages") or [])
        if result.get("Class") == "os-pkgs":
            found.insert(0, ("ОС", count))
        elif count:
            found.append((LANGUAGES.get(result.get("Type"), result.get("Type") or "?"), count))
    return found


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


def image_line(report, listed, width):
    name = report.get("ArtifactName") or "?"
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


def render(version, day, db_date, reports, listed, newer=None):
    """reports: [(file name, report dict)]; listed: {image name: [(kind, count)]}; newer: a scanner
    version. Returns the summary's text."""
    width = max(len(r.get("ArtifactName") or "?") for _f, r in reports)
    versions = sorted({(r.get("Trivy") or {}).get("Version") or "неизвестна" for _f, r in reports})
    languages = sorted({kind for _f, r in reports for kind, _n in listed.get(r.get("ArtifactName"), []) if kind != "ОС"})
    checked = "пакеты ОС" + "".join(f" и {lang}" for lang in languages)
    lines = [
        f"Проверка образов комплекта {version} — {day}",
        f"Сканер: Trivy {', '.join(versions)}, база уязвимостей от {db_date}; "
        f"проверки: уязвимости ({checked}) и секреты.",
        *([f"Вышла новая версия сканера — {newer}; комплект проверен версией {', '.join(versions)}. "
           "Новая придёт с обновлением плагина dev-pipeline."] if newer else []),
        "",
    ]
    for _f, report in reports:
        lines += [image_line(report, listed.get(report.get("ArtifactName"), []), width), found_line(counts(report))]
    lines += ["", f"Полные отчёты: {', '.join(f for f, _r in reports)}."]
    return "\n".join(lines) + "\n"


def summarize(scan_dir, version, *, day=None, db_date=None, list_packages=packages, newer=newer_scanner):
    """Write <scan dir>/summary.txt; return its text, or raise ValueError naming what is wrong."""
    scan_dir = Path(scan_dir)
    files = sorted(scan_dir.glob("trivy-*.json"))
    if not files:
        raise ValueError(f"в {scan_dir} нет отчётов trivy-*.json")
    reports = []
    for path in files:
        try:
            reports.append((path.name, json.loads(path.read_text(encoding="utf-8"))))
        except ValueError:
            raise ValueError(f"{path} — не JSON") from None
    listed = {r.get("ArtifactName"): list_packages(r.get("ArtifactName") or "") for _f, r in reports}
    text = render(version, day or f"{datetime.now(timezone.utc):%Y-%m-%d}", db_date or database_date(), reports, listed,
                  newer())
    (scan_dir / "summary.txt").write_text(text, encoding="utf-8")
    return text


def main(argv):
    if len(argv) != 2:
        print("Использование: scan_summary.py <папка scan> <версия>", file=sys.stderr)
        return 1
    try:
        summarize(argv[0], argv[1])
    except ValueError as err:
        print(f"scan_summary: {err}", file=sys.stderr)
        return 1
    print(f"scan_summary: {Path(argv[0]) / 'summary.txt'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
