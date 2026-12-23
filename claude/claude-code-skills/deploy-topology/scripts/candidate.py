#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The candidate: the images of one version, built once before the checks, checked, and handed over. Copied into a project's scripts/.

    python3 scripts/candidate.py fresh [--version V] [--platform P]   # are they built from the files that are here, and still in Docker
    python3 scripts/candidate.py tag | commit | folder                # for scripts: the value alone; `tag` takes --version, --platform
    python3 scripts/candidate.py line                                 # «Сборка: …» for the reports of the acceptance and the audit
    python3 scripts/candidate.py running [<compose project> …]        # do the test stand and the named copies run exactly these images
    python3 scripts/candidate.py checked                              # do the two reports speak of this build
    scripts/build-images.sh calls the rest:
    python3 scripts/candidate.py clean                                # nothing uncommitted goes into the images
    python3 scripts/candidate.py record <tag> --version V --platform P --commit C <image:tag> …
    python3 scripts/candidate.py pack <tar>                           # the archive holds these very images and no other

Built again after the checks, the images are other ones, and the customer gets what nobody has opened. So the build is written
down — <git dir>/pipeline-work/<version>/candidate/<tag>/candidate.json, one for all worktrees, out of git and of the build's own context —
and everything that comes later looks it up by the stamp of the source files (image_source.py): the record of other files is another
build, and a patch built beside an open version does not hide the version's candidate. The same files may be built twice, for
another version or platform: then the script says so and asks for CANDIDATE=<tag> in the environment. Commits are not compared: the reports of the
checks and a rebase move them, the files stay. An image is its `.Id`: the same number in Docker, in a container and in the archive
(blobs/sha256/<number>); `Config` in the archive's manifest.json is another one.

Exit 0: yes; 1: no, the line says why and what to do; 2: could not look (no Docker, no compose file, wrong call).
Standard library only; writes nothing but its record.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import image_source as source  # noqa: E402

FILE = "docker-compose.test.yml"
BUILD = "соберите: make build-candidate"
REPORTS = (("приёмка", "test-run.md"), ("аудит безопасности", "security-audit.md"))
FORMAT = 1
SAID = r"^[ \t]*(?:[-*][ \t]+)?\**Сборка:\**[ \t]*(.+)$"   # the line `line` prints, as a report may set it out


class Unknown(Exception):
    """Could not look: exit 2."""


class No(Exception):
    """The answer is no: exit 1."""


def git(root: Path, *args: str) -> str:
    out = source.run(["git", *args], root)
    if out.returncode:
        raise Unknown(f"git не ответил: {' '.join((out.stderr or 'нет сообщения').split())[-200:]}")
    return out.stdout


def docker(root: Path, *args: str) -> str | None:
    """docker's answer, None — it knows no such thing; Unknown — Docker itself is not there."""
    out = source.run(["docker", *args], root)
    if out.returncode == 0:
        return out.stdout.strip()
    if out.returncode == 127:
        raise Unknown(out.stderr)
    if re.search(r"cannot connect|docker daemon|failed to connect|permission denied", out.stderr, re.I):
        raise Unknown("Docker не отвечает — запустите его и повторите")
    return None


def compose_config(root: Path) -> dict:
    if not (root / FILE).is_file():
        raise Unknown(f"{FILE} здесь нет — запускать из корня проекта")
    read = source.compose(root, FILE, "config", "--format", "json")
    if read.returncode == 127:
        raise Unknown(read.stderr)
    if read.returncode:
        raise Unknown(f"{FILE} не читается: {' '.join(read.stderr.split())[-300:]}")
    return json.loads(read.stdout)


def stamp(root: Path, config: dict | None = None) -> str:
    now = source.stamp(root, config or compose_config(root))
    if not now:
        raise Unknown(f"в {FILE} нет сервисов с build")
    return now


def home(root: Path) -> Path:
    return Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()) / "pipeline-work"


def folder_of(root: Path, found: dict) -> Path:
    return home(root) / found["version"] / "candidate" / found["tag"]


def project(root: Path) -> str:
    """The project's folder in the repository: several projects keep their records in one place."""
    return git(root, "rev-parse", "--show-prefix").strip().rstrip("/")


def records(root: Path) -> list[dict]:
    """Every record of this project that reads, the last built last; a broken file is no record."""
    found, mine = [], project(root)
    for path in home(root).glob("*/candidate/*/candidate.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["format"] == FORMAT and data["tag"] == path.parent.name and all(i["name"] and i["id"] for i in data["images"].values()) and data["images"] and data["project"] == mine:
                found.append({k: data[k] for k in ("tag", "version", "platform", "commit", "source", "built", "images", "subject", "authored")})
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return sorted(found, key=lambda r: (r["built"], r["tag"]))


def current(root: Path, version: str = "", platform: str = "") -> dict:
    """The candidate built from the files that are here. The stamp knows neither the version nor the platform: several builds of the
    same files are told apart by them or by the tag in CANDIDATE, never guessed."""
    known, now, named = records(root), stamp(root), os.environ.get("CANDIDATE", "")
    if not known:
        raise No(f"кандидата нет — {BUILD}")
    if named and not any(r["tag"] == named for r in known):
        raise No(f"кандидата {named} нет: есть {', '.join(r['tag'] for r in known)}")
    same = [r for r in known if r["source"] == now and named in ("", r["tag"])]
    if not same:
        raise No(f"кандидат {named or known[-1]['tag']} собран из других файлов: программа с тех пор изменилась — {BUILD}")
    for key, want, what in (("version", version, "версии"), ("platform", platform, "архитектуры")):
        if want and not any(r[key] == want for r in same):
            raise No(f"кандидат {same[-1]['tag']} другой {what}: {same[-1][key]}, а нужна {want} — {BUILD}")
        same = [r for r in same if not want or r[key] == want]
    if len({(r["version"], r["platform"]) for r in same}) > 1:
        raise No(f"из этих файлов собрано несколько кандидатов: {', '.join(r['tag'] + ' (' + r['platform'] + ')' for r in same)} — назовите "
                 "нужный перед командой: CANDIDATE=<тег>")
    return same[-1]


def fresh(root: Path, version: str = "", platform: str = "") -> dict:
    """current(), and Docker still has its images under their names."""
    found = current(root, version, platform)
    for image in found["images"].values():
        have = docker(root, "image", "inspect", "--format", "{{.Id}}", image["name"])
        if have is None:
            raise No(f"образа {image['name']} на этой машине нет — {BUILD}")
        if have != image["id"]:
            raise No(f"под именем {image['name']} лежит другой образ, не тот, что записан, — {BUILD}")
    return found


def dirty(root: Path) -> list[str]:
    """The uncommitted files the images would be built with, deleted ones too."""
    top = Path(git(root, "rev-parse", "--show-toplevel").strip())
    rows, paths = iter(git(root, "status", "--porcelain", "-z", "--untracked-files=all").split("\0")), []
    for row in rows:
        if row:
            paths.append(top / row[3:])
            if row[0] in "RC":   # a rename has the old name in the next field
                paths.append(top / next(rows, ""))
    found = set()
    for _, _, context, dockerfile in source.sources(root, compose_config(root)):
        rules, named = source.ignore_rules(context, dockerfile), source.copied(root, context, dockerfile)
        for path in paths:
            own = os.path.relpath(path, root.resolve())
            inside = os.path.relpath(path, context)
            if path == dockerfile or (source.is_code(own) or any(rx.fullmatch(own) for rx in named)) and not inside.startswith("..") and not source.hidden(inside, rules):
                found.add(own)
    return sorted(found)


def unseen(root: Path) -> list[str]:
    """What git ignores and the build context still holds: such a file gets into the images, and its change is not noticed."""
    found = set()
    for _, _, context, dockerfile in source.sources(root, compose_config(root)):
        rules = source.ignore_rules(context, dockerfile)
        out = source.run(["git", "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory"], context)
        found.update(os.path.relpath(context / name, root.resolve()) for name in out.stdout.split("\0")
                     if name and not source.hidden(name.rstrip("/"), rules))
    return sorted(found)


def record(root: Path, tag: str, version: str, platform: str, commit: str, names: list[str]) -> dict:
    now, images = stamp(root), {}
    for name in names:
        got = docker(root, "image", "inspect", "--format", "{{json .}}", name)
        if got is None:
            raise No(f"образа {name} в Docker нет — сборка не дошла до него")
        image = json.loads(got)
        if name.rpartition(":")[2] != tag:
            raise No(f"у образа {name} другой тег, а кандидат — {tag}")
        have = "/".join(filter(None, (image.get("Os"), image.get("Architecture"), image.get("Variant") if platform.count("/") == 2 else "")))
        if have != platform:
            raise No(f"образ {name} собран для {have}, а нужен {platform}")
        label = ((image.get("Config") or {}).get("Labels") or {}).get(source.LABEL)
        if label != now:
            raise No(f"образ {name} собран не из этих файлов: " + ("они изменились, пока шла сборка, — соберите ещё раз" if label else
                                                                   f"в нём нет метки {source.LABEL} (images.md → Hand-over, пункт 2)"))
        images[name.rpartition(":")[0].rpartition("-")[2]] = {"name": name, "id": image["Id"]}
    if len(images) != len(names) or not names:
        raise No("у двух образов одно имя контейнера, или не назван ни один")
    authored, _, subject = git(root, "log", "-1", "--format=%at%x09%s", commit).strip().partition("\t")
    data = {"format": FORMAT, "project": project(root), "tag": tag, "version": version, "platform": platform, "commit": git(root, "rev-parse", commit).strip(),
            "authored": authored, "subject": subject, "source": now, "built": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "images": images}
    folder = folder_of(root, data)
    folder.mkdir(parents=True, exist_ok=True)
    fresh_file = folder / "candidate.json.new"
    fresh_file.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    fresh_file.replace(folder / "candidate.json")
    return data


def commit_of(root: Path, found: dict) -> str:
    """The commit to name in DEPLOY.md: the build's own; its copy when a rebase moved the branch; else HEAD, whose files are the same."""
    if source.run(["git", "merge-base", "--is-ancestor", found["commit"], "HEAD"], root).returncode == 0:
        return found["commit"]
    for row in git(root, "log", "--format=%H%x09%at%x09%s").splitlines():
        sha, authored, subject = row.split("\t", 2)
        if (authored, subject) == (found["authored"], found["subject"]):
            return sha
    return git(root, "rev-parse", "HEAD").strip()


def short(image: dict) -> str:
    return "sha256:" + image["id"].rpartition(":")[2][:12]


def line(found: dict) -> str:
    return " · ".join([f"Сборка: {found['tag']}", found["platform"], *(f"{part} {short(image)}" for part, image in sorted(found["images"].items()))])


def running(root: Path, found: dict, projects: list[str]) -> str:
    services = compose_config(root)["services"]
    built = [name for name, service in services.items() if service.get("build")]
    waited = {name for s in services.values() for name, how in (s.get("depends_on") or {}).items() if how.get("condition") == "service_completed_successfully"}
    once = waited | {name for name, service in services.items() if service.get("restart") == "no"}   # done, and its container removed
    ids, wrong = {i["id"] for i in found["images"].values()}, []
    for project in projects or [""]:
        where, seen = project or "тестовый стенд", set()
        for service in built:
            for cid in source.compose(root, FILE, *(["-p", project] if project else []), "ps", "-q", service).stdout.split():
                have = docker(root, "inspect", "--format", "{{.Image}}\t{{.Config.Image}}", cid)
                if have is None:
                    continue
                seen.add(service)
                number, _, name = have.partition("\t")
                if number not in ids:
                    wrong.append(f"{where}: {service} работает на {name}")
        if not seen:
            wrong.append(f"{where}: не поднят")
        elif gone := [name for name in built if name not in seen | once]:
            wrong.append(f"{where}: не работает {', '.join(gone)}")
    if wrong:
        raise No(f"{'; '.join(wrong)} — а кандидат {found['tag']}; поднимите на нём: make up-candidate, копии — IMAGE_TAG={found['tag']} scripts/e2e-stands.sh up N")
    return f"{', '.join(projects) or 'тестовый стенд'}: работает на кандидате {found['tag']}"


def pack(found: dict, tar_path: str) -> str:
    try:
        with tarfile.open(tar_path) as tar:
            members = set(tar.getnames())
            names = {n for entry in json.load(tar.extractfile("manifest.json")) for n in entry.get("RepoTags") or []}
    except (OSError, KeyError, ValueError, TypeError, AttributeError, tarfile.TarError) as err:
        raise Unknown(f"архив {Path(tar_path).name} не читается ({type(err).__name__})")
    for image in found["images"].values():
        number = image["id"].rpartition(":")[2]
        if not members & {f"blobs/sha256/{number}", f"{number}.json"}:
            raise No(f"в архиве {Path(tar_path).name} нет образа {image['name']} с номером {short(image)} — упакован другой")
    extra = names ^ {i["name"] for i in found["images"].values()}
    if extra:
        raise No(f"в архиве {Path(tar_path).name} не те образы, что в кандидате: {', '.join(sorted(extra))}")
    return f"в архиве те же образы, что и в кандидате {found['tag']}"


def checked(root: Path, found: dict) -> str:
    """Compares the build the reports name with the candidate; a report that is not there is no answer to give here."""
    seen, other = [], []
    for what, name in REPORTS:
        path = root / "documentation" / "plans" / found["version"] / name
        if not path.is_file():
            continue
        said = re.search(SAID, path.read_text(encoding="utf-8", errors="replace"), re.M)
        if not said:
            other.append(f"{what} — в отчёте нет строки «Сборка:»")
        elif found["tag"] in re.split(r"[\s·]+", said.group(1)) and all(short(i) in said.group(1) for i in found["images"].values()):
            seen.append(what)
        else:
            other.append(f"{what} — {said.group(1).split(' · ')[0].strip()}")
    if other:
        raise No(f"ПРОВЕРКИ ШЛИ НЕ НА ЭТОЙ СБОРКЕ ({found['tag']}): {'; '.join(other)}")
    return f"проверки шли на этой сборке: {', '.join(seen)}" if seen else "отчётов приёмки и аудита нет — сверять сборку не с чем"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="candidate.py", description="Кандидат: одна сборка — для проверок и для комплекта.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("fresh", "tag", "record"):
        p = sub.add_parser(name)
        if name == "record":
            p.add_argument("tag")
        p.add_argument("--version", default="", required=name == "record")
        p.add_argument("--platform", default="", required=name == "record")
        if name == "record":
            p.add_argument("--commit", required=True)
            p.add_argument("images", nargs="+")
    for name in ("commit", "folder", "line", "checked", "clean"):
        sub.add_parser(name)
    sub.add_parser("running").add_argument("projects", nargs="*")
    sub.add_parser("pack").add_argument("tar")
    args, root = parser.parse_args(argv), Path.cwd()
    try:
        if args.command == "clean":
            left = dirty(root)
            if left:
                raise No(f"не закоммичено: {', '.join(left[:10])}{' и другие' if len(left) > 10 else ''} — закоммитьте или уберите: "
                         "иначе образ не собрать заново из того, что в git")
            print("файлы сборки закоммичены")
            if extra := unseen(root):
                print(f"внимание: {', '.join(extra[:5])}{' и другие' if len(extra) > 5 else ''} — файлы вне git, которые .dockerignore не скрывает: "
                      "они попадут в образ, а их правка не замечается. Ненужные допишите в .dockerignore")
        elif args.command == "record":
            print(line(record(root, args.tag, args.version, args.platform, args.commit, args.images)))
        elif args.command == "fresh":
            print(f"кандидат {fresh(root, args.version, args.platform)['tag']} собран из этих файлов")
        else:
            found = current(root, getattr(args, "version", ""), getattr(args, "platform", ""))
            print({"tag": lambda: found["tag"], "commit": lambda: git(root, "rev-parse", "--short", commit_of(root, found)).strip(),
                   "folder": lambda: str(folder_of(root, found)), "line": lambda: line(found), "checked": lambda: checked(root, found),
                   "running": lambda: running(root, found, args.projects), "pack": lambda: pack(found, args.tar)}[args.command]())
        return 0
    except No as err:
        print(err, file=sys.stderr if args.command in ("tag", "commit", "folder", "line") else sys.stdout)
        return 1
    except Unknown as err:
        print(f"candidate: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
