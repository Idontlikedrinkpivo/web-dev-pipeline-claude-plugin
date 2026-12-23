#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Were the running stand's images built from the files that are here now? Copied into a project's scripts/.

    python3 scripts/image_source.py stamp [--file docker-compose.test.yml]   # prints the stamp; up-test puts it into the images
    python3 scripts/image_source.py check [--file docker-compose.test.yml]   # compares; the verify skill's doctor runs it

The stamp is a hash of what Docker builds the images from. Which files those are is read from where Docker reads it: the
`build:` of each service (docker compose config), its Dockerfile, its context without what .dockerignore hides. So a
commit that touches only documents changes nothing, an uncommitted edit of the code does, and committing what was built
does not ask for a rebuild. Dates and commits are not compared: a rebuild from the cache keeps the image's old date, and
an image from another machine may name a commit this history lacks.

Of those files only the ones that change the program count (is_code, bare): the stages write into the project after the images are
built and checked — e2e tests, the kit's scripts, the version, the contract's stamp — and an image is not another one for that.
This list is the only one: the plugin's scripts that ask «must the checks look again» (pipeline/scripts/after_work.py) take it from here.

One exception: a file a Dockerfile names in COPY or ADD itself — a help page of documentation/, the Makefile it builds with — is
part of the program whatever the list says (copied).

Files git ignores are left out (build output, test caches: they change at every run), so a git-ignored file that an image
does copy is not noticed; candidate.py clean names such files. Build arguments count, those of the compose file and those
scripts/build-images.sh adds on its own (arguments); the version and the commit, which every build passes, do not. The stamp travels as the label LABEL, filled from IMAGE_SOURCE by the compose file.

check reads the label of the running containers. Exit 0: every image matches; 1: the line says why not and what to do;
2: it could not run (no Docker, no compose file, no `build:`). Standard library only, changes nothing.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

LABEL = "stand.source"
REBUILD = "пересоберите: make up-test (стенд на кандидате — make build-candidate и make up-candidate)"
CONTRACTS = ("documentation/api/", "documentation/db/migrations/")   # in documentation/, yet the code is built from them
OPENAPI = "documentation/api/openapi.yaml"
# What the stages commit themselves, most of it after the checks: the browser suite, the kit's scripts, tests and variables file,
# the workflow, the stand's skill; and what no program is made of — the licence, the change log, the editors' and git's own files.
# Counted as code it would hold back every close. A version or a source of dependencies (.nvmrc, .npmrc) is code. The places are exact: src/deploy/ and src/e2e-encryption/ are code. So are a Dockerfile, nginx, the compose files, docker/db-init and the config
# schema, though the same stage writes them: the image, the rights in the database and the settings come from there.
OWN = re.compile(r"""
      (?:(?!(?:src|app|lib|internal|pkg)/)[^/]+/)*?e2e/.*          # the suite's folder; one inside the code is the code's
    | (?:.*/)?playwright[\w.-]*\.config\.\w+
    | (?:[^/]+/)?tests?/deploy/.*                                  # what holds the kit and the operations document to the facts
    | (?:[^/]+/)?(?:scripts/env[-_]doc\.\w+|cmd/envdoc/.*)         # renders the variables files, never runs in the image
    | scripts/(?:build-images|fill-kit-env|image-smoke|e2e-stands)\.sh
    | scripts/(?:trivy_images|scan_summary|image_source|candidate)\.py
    | (?:deploy/prod)?\.env\.example | (?:.*/)?[^/]*\.dockerignore | (?:.*/)?\.gitignore
    | Makefile | Taskfile\.ya?ml | justfile | VERSION              # VERSION: the service's number, no more
    | \.github/.* | \.gitlab-ci\.yml | \.circleci/.* | \.gitleaks(?:\.toml|ignore)
    | (?:[^/]+/)?\.claude/.* | \.context/.*                       # the stand's skill; the sessions' notes
    | (?:LICENSE|CHANGELOG)(?:-[A-Z\d.-]+)?(?:\.(?:md|txt|rst))? | (?:.*/)?\.(?:editorconfig|gitattributes)
    | (?:[^/]+/)?(?:\.(?:vscode|idea|husky)/.*|\.mcp\.json)""", re.X)
WRITTEN = re.compile(r"""documentation/api/openapi\.yaml | (?:.*/)?(?:package(?:-lock)?\.json|pnpm-lock\.yaml|pyproject\.toml|uv\.lock)
    | (?:.*/)?(?:Dockerfile[^/]*|[^/]*\.Dockerfile) | (?:.*/)?nginx/(?:.*/)?[^/]*\.(?:conf|template)""", re.X)   # see bare
LATE = re.compile(r"[^/]+\.md|(?:.*/)?README\.md|VERSION|LICENSE.*|CHANGELOG.*|(?:deploy/prod)?\.env\.example")   # see copied
COMMANDS = re.compile(r"(?:test|e2e|audit|build-images)\b")   # commands of package.json that run a check or the kit, never the program
BROWSERS = re.compile(r"(?:^|.*/)node_modules/(?:@playwright/|playwright|fsevents$)")   # fsevents: Playwright brings it on a Mac
COMMENT = re.compile(r"^[ \t]*#(?!!|[ \t]*(?:syntax|escape|check)[ \t]*=).*\n?", re.M | re.I)   # not a script's first line, nor an order to the builder
PNPM = re.compile(r"'?(?:@playwright/[\w-]+|playwright(?:-core)?|fsevents)(?:@|'?:)")   # the same in pnpm-lock.yaml


def is_code(path: str) -> bool:
    """Whether a file can change the program. The path is from the project's folder. Documents are documentation/ without what the
    program is built from, and the notes for people: *.md at the root, README.md; any other *.md may be part of it, a prompt for a model say."""
    path = path.strip().strip('"')
    if path.startswith("documentation/"):
        return path.startswith(CONTRACTS) and not path.endswith(".md")
    return bool(path) and not OWN.fullmatch(path) and not (path.endswith(".md") and ("/" not in path or path.endswith("/README.md")))


def bare_pnpm(text: str) -> str:
    """pnpm-lock.yaml without Playwright's own blocks. Whoever else needs it still names it with its exact version, and a program's
    own dependency on it stays, so nothing of the program is hidden. yarn.lock has neither the exact version there nor what is
    for development only: compared as it is."""
    kept, top, group, skip = [], "", "", None
    for line in filter(str.strip, text.split("\n")):
        key, deep = line.strip(), len(line) - len(line.lstrip())
        if skip is not None and deep > skip:
            continue
        skip = None
        top, group = key if deep == 0 else top, key if deep == 4 else group
        if PNPM.match(key) and (top in ("packages:", "snapshots:") and deep == 2 or (top, group, deep) == ("importers:", "devDependencies:", 6)):
            skip = deep
        else:
            kept.append(line)
    return re.sub(r"^    devDependencies:\n(?!      )", "", "\n".join(kept) + "\n", flags=re.M)   # Playwright was all there was


def bare(path: str, text: str) -> str:
    """A file that is code, without the lines the stages write into it after the checks: the stamp of the API contract, the
    service's number, Playwright and the commands that run it; and without the comments of a Dockerfile or an nginx config."""
    def own(d: dict) -> dict:   # one package's own description
        keep = lambda name, drop: {k: v for k, v in (d.get(name) or {}).items() if not drop(k)}
        return {**d, "version": "", "devDependencies": keep("devDependencies", lambda k: "playwright" in k), "scripts": keep("scripts", COMMANDS.match)}
    name = path.rpartition("/")[2]
    if path == OPENAPI:
        return re.sub(r"^info:\n(?:[ \t]+.*\n?|\n)*", "", text, flags=re.M)
    if name == "pyproject.toml":
        return re.sub(r"^version\s*=.*$", "", text, count=1, flags=re.M)
    if name == "uv.lock":   # the project's own entry, not a dependency's
        return re.sub(r"^version = .*\n(?=source = \{ (?:virtual|editable) )", "", text, flags=re.M)
    if name == "pnpm-lock.yaml":
        return bare_pnpm(text)
    if "ockerfile" in name or name.endswith((".conf", ".template")):
        return COMMENT.sub("", text)
    if name in ("package.json", "package-lock.json"):
        try:
            data = own(json.loads(text))
            if name == "package-lock.json":
                data["packages"] = {k: v if "node_modules/" in k else own(v) for k, v in data["packages"].items()
                                    if not (BROWSERS.match(k) and v.get("dev"))}
            return json.dumps(data, sort_keys=True)
        except (ValueError, KeyError, TypeError, AttributeError):   # not the shape npm writes: compared as it is
            return text
    return text


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        return subprocess.CompletedProcess(cmd, 127, "", f"{'Docker' if cmd[0] == 'docker' else cmd[0]} на этой машине не найден")
    except (OSError, subprocess.TimeoutExpired) as err:
        return subprocess.CompletedProcess(cmd, 127, "", f"{cmd[0]}: {err}")


def compose(root: Path, file: str, *args: str) -> subprocess.CompletedProcess:
    cmd = ["docker", "compose"]
    stand = re.match(r"docker-compose\.([a-z]+)\.ya?ml$", Path(file).name)
    if stand and (root / f".env.{stand.group(1)}.local").is_file():   # the same file make up-<stand> passes
        cmd += ["--env-file", f".env.{stand.group(1)}.local"]
    return run([*cmd, "-f", file, *args], root)


def pattern(text: str) -> re.Pattern:
    """One .dockerignore pattern as a regular expression over a path relative to the context."""
    out, i = "", 0
    while i < len(text):
        if text.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif text.startswith("**", i):
            out, i = out + ".*", i + 2
        elif text[i] == "[" and "]" in text[i + 1:]:
            end = text.index("]", i + 1)
            out, i = out + text[i:end + 1], end + 1
        else:
            out += {"*": "[^/]*", "?": "[^/]"}.get(text[i], re.escape(text[i]))
            i += 1
    return re.compile(out)


def ignore_rules(context: Path, dockerfile: Path) -> list[tuple[bool, re.Pattern]]:
    """(hides?, pattern) in order; <Dockerfile>.dockerignore beside the Dockerfile wins over the context's, as in Docker."""
    own = dockerfile.with_name(dockerfile.name + ".dockerignore")
    source = own if own.is_file() else context / ".dockerignore"
    rules = []
    for line in source.read_text(encoding="utf-8").splitlines() if source.is_file() else []:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        text = os.path.normpath(line.lstrip("!").strip()).lstrip("/")
        if text not in ("", "."):
            rules.append((not line.startswith("!"), pattern(text)))
    return rules


def hidden(path: str, rules: list[tuple[bool, re.Pattern]]) -> bool:
    """The last rule that matches the path or a folder above it decides."""
    parts = path.split("/")
    names = ["/".join(parts[:n]) for n in range(1, len(parts) + 1)]
    result = False
    for hides, rx in rules:
        if hides != result and any(rx.fullmatch(name) for name in names):
            result = hides
    return result


def context_files(context: Path, dockerfile: Path) -> list[str]:
    listed = run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], context)
    if listed.returncode == 0:
        names = {n for n in listed.stdout.split("\0") if n}
    else:   # not a git checkout: all that Docker would send
        names = {p.relative_to(context).as_posix() for p in context.rglob("*") if p.is_symlink() or p.is_file()}
    rules = ignore_rules(context, dockerfile)
    return sorted(n for n in names if not hidden(n, rules) and ((context / n).is_symlink() or (context / n).is_file()))


def content(path: Path, name: str) -> bytes:
    """name — the path from the project's folder: by it bare() knows the file."""
    if path.is_symlink():
        return b"link " + os.readlink(path).encode()
    data = path.read_bytes()
    if WRITTEN.fullmatch(name):
        data = bare(name, data.decode("utf-8", "surrogateescape")).encode("utf-8", "surrogateescape")
    return (b"x " if os.access(path, os.X_OK) else b"- ") + hashlib.sha256(data).digest()


def copied(root: Path, context: Path, dockerfile: Path) -> list[re.Pattern]:
    """What a Dockerfile takes by name though no program is made of it: `COPY documentation/help ./help`, `COPY Makefile ./`. Not a
    folder of the code with such files inside, and not what the stages write after the checks: the plans, *.md and the licence of
    the root, the version's number, the example of the variables."""
    text = COMMENT.sub("", dockerfile.read_text(encoding="utf-8", errors="replace")) if dockerfile.is_file() else ""
    found = []
    for words in re.findall(r"^[ \t]*(?:COPY|ADD)[ \t]+(.+)$", re.sub(r"\\[ \t]*\n", " ", text), re.M | re.I):
        options = re.match(r"(?:--\S+[ \t]+)*", words).group()
        rest = words[len(options):].strip()
        if "--from=" in options or rest.startswith("<<"):
            continue
        try:
            names = json.loads(rest) if rest.startswith("[") else rest.split()
        except ValueError:
            continue
        for name in names[:-1]:
            own = os.path.relpath(context / str(name).lstrip("/"), root.resolve())
            if own in (".", "documentation") or own.startswith("documentation/plans") or LATE.fullmatch(own):
                continue
            if not (is_code(own) and is_code(own + "/x")):
                found.append(re.compile(pattern(own).pattern + "(?:/.*)?"))
    return found


def program_files(root: Path, context: Path, dockerfile: Path) -> list[tuple[str, str]]:
    """(name in the context, name from the project's folder) of the context's files that change the program."""
    names = ((n, os.path.relpath(context / n, root.resolve())) for n in context_files(context, dockerfile))
    named = copied(root, context, dockerfile)
    return [(n, own) for n, own in names if is_code(own) or any(rx.fullmatch(own) for rx in named)]


def sources(root: Path, config: dict) -> list[tuple[str, str, Path, Path]]:
    """(context's name, the other build keys, context, Dockerfile) of each different build in the compose file."""
    builds = {}
    for service in config.get("services", {}).values():
        build = service.get("build")
        if build:
            build = {k: v for k, v in ({"context": build} if isinstance(build, str) else build).items() if k != "labels"}
            context = (root / build.pop("context", ".")).resolve()
            rest = json.dumps(build, sort_keys=True, ensure_ascii=False)   # target, arguments: they change the image too
            builds[os.path.relpath(context, root.resolve()), rest] = (context, context / build.get("dockerfile", "Dockerfile"))
    return [(*key, *paths) for key, paths in sorted(builds.items())]


def arguments(root: Path) -> list[str]:
    """What the kit's build script gives Docker beside the version and the commit: another argument or stage is another image."""
    script = root / "scripts" / "build-images.sh"
    text = COMMENT.sub("", script.read_text(encoding="utf-8", errors="replace")) if script.is_file() else ""
    given = re.findall(r"--(?:build-arg|build-context|target)(?:[ \t]+|=)(?:\"[^\"]*\"|'[^']*'|\S)+", text)
    return sorted({one for one in given if not re.search(r"\b(?:APP_VERSION|CI_COMMIT_SHORT_SHA)=", one)})


def stamp(root: Path, config: dict) -> str:
    """The hash of everything the compose file's images are built from; "" when it builds none."""
    builds, total = sources(root, config), hashlib.sha256()
    for name, rest, context, dockerfile in builds:
        total.update(f"{name}\0{rest}\0".encode())
        total.update(content(dockerfile, os.path.relpath(dockerfile, root.resolve())) if dockerfile.is_file() else rest.encode())
        for file, own in program_files(root, context, dockerfile):
            total.update(file.encode() + b"\0" + content(context / file, own))
    for one in arguments(root):
        total.update(one.encode() + b"\0")
    return total.hexdigest()[:16] if builds else ""


def newest(root: Path, config: dict) -> str:
    """The file edited last among those the images are built from: usually the one that made the stamp differ."""
    files = [f for _, _, context, dockerfile in sources(root, config)
             for f in (dockerfile, *(context / n for n, _ in program_files(root, context, dockerfile))) if f.exists()]
    return os.path.relpath(max(files, key=lambda f: f.stat().st_mtime), root.resolve()) if files else ""


def verdict(now: str, running: dict[str, str], last: str = "") -> tuple[bool, str]:
    """(matches?, the line) for {service: its container's label}."""
    if not running:
        return False, "контейнеров с нашими образами нет — поднимите стенд: make up-test"
    bare = sorted(s for s, label in running.items() if not label)
    if bare:
        return False, (f"{', '.join(bare)}: в образе нет отметки, из чего он собран (собран до её появления, на другой машине или не через "
                       f"make up-test) — сказать, тот ли это код, нельзя; {REBUILD}")
    old = sorted(s for s, label in running.items() if label != now)
    if old:
        return False, (f"{', '.join(old)}: файлы, из которых собирается образ, изменились после сборки — стенд работает на прежних"
                       + (f" (последним менялся {last})" if last else "") + f"; {REBUILD}")
    return True, f"{', '.join(sorted(running))}: собраны из текущих файлов ({now})"


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0] not in ("stamp", "check"):
        print(__doc__)
        return 2
    file = args[args.index("--file") + 1] if "--file" in args else "docker-compose.test.yml"
    root = Path.cwd()
    if not (root / file).is_file():
        print(f"image_source: {file} здесь нет — запускать из корня проекта", file=sys.stderr)
        return 2
    read = compose(root, file, "config", "--format", "json")
    if read.returncode == 127:
        print(f"image_source: {read.stderr}", file=sys.stderr)
        return 2
    if read.returncode:
        print(f"image_source: {file} не читается: {read.stderr.strip()[-300:]}", file=sys.stderr)
        return 2
    config = json.loads(read.stdout)
    now = stamp(root, config)
    if not now:
        print(f"image_source: в {file} нет сервисов с build", file=sys.stderr)
        return 2
    if args[0] == "stamp":
        print(now)
        return 0
    running = {}
    for name, service in config["services"].items():
        ids = compose(root, file, "ps", "-q", name).stdout.split() if service.get("build") else []
        for cid in ids:
            label = run(["docker", "inspect", "--format", f'{{{{index .Config.Labels "{LABEL}"}}}}', cid], root)
            running[name] = label.stdout.strip() if label.returncode == 0 else ""
    ok, line = verdict(now, running, newest(root, config))
    print(line)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
