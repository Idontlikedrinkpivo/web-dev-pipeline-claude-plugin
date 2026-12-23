#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""What a stage left running: containers, volumes, worktrees and temporary test databases of the project.

    python3 leftovers.py [<project dir>]            # a stage's close
    python3 leftovers.py [<project dir>] --stage=ui # the same, with the stage's key: another live stage's are not its own
    python3 leftovers.py [<project dir>] --close    # the iteration's close: the main test stand goes too

Run before «ЭТАП … ЗАКРЫТ» (pipeline → references/handover-check.md → The stage's leftovers). It removes
nothing: the stage removes what it started — its lines in resume.md → «Запущено» — and runs this again.

Whose a container is, the first that answers:
  - the label `dev-pipeline.project` — the project's folder; the plugin puts it on every `docker run` it leaves behind
    (hooks/guard.py refuses one without it);
  - compose's own label of the folder it was started from: inside the project — the project's, inside another
    repository — not;
  - the name: it starts with the stand's name. The stand's name is the `name:` of the project's compose files without
    -test / -dev / …, not the folder's: «Дашборд руководителя» gave an empty name that matched every container of the
    machine (384 «leftovers»), «Project manager assistant» one that matched none («стенды удалены» over a stand up for
    three days, 2026-12).

Left over: every container and volume of the project except its main stands (a compose project named as one of its
compose files) and the user's own (`<name>-live`, `-dev`, `-demo`, the label `dev-pipeline.stage=user`); a git worktree
other than the main one; a temporary database on a running postgres of the project — the name ends in a uuid or a hex run
id, or starts with `tmp_test_`: a test that died before its afterAll. With --close the main test stand is left over too
(the user's decision, 2026-12-19): `docker compose -p <name> down`, without `-v` — its data stays.

**Another stage may be at work beside this one**: the acceptance run and the security audit go together. What belongs to a
stage that runs now — a container labelled with it; the stand's copies `<name>-e2e-<n>`, their volumes and the worktrees while the
acceptance runs — is named, not listed as left over, so that one of them does not put out the other's stand. Who runs is read from
sessions.md and the two checks' reports; without --stage the run's copies stay listed, with a word about it.

The last line is the report's line: «стенды удалены: …» when nothing is left, «осталось: …» otherwise (exit 1).
Docker not running is said, not guessed. Standard library only.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

SUFFIX = re.compile(r"-(?:test|dev|demo|prod|e2e|live|local)$")
USERS = ("-live", "-dev", "-demo")
TEMP_DB = re.compile(r"^tmp_test_|[_-][0-9a-f]{8}(?:[_-]?[0-9a-f]{4}){3}[_-]?[0-9a-f]{12}$|[_-][0-9a-f]{10,}$")
LABEL = '{{.Label "%s"}}'
FIELDS = ["{{.Names}}", "{{.Status}}", LABEL % "com.docker.compose.project", "{{.Image}}",
          LABEL % "com.docker.compose.project.working_dir", LABEL % "dev-pipeline.project", LABEL % "dev-pipeline.stage"]


def run(cmd: list[str], cwd: Path | None = None) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=30, cwd=cwd)
    except (OSError, subprocess.TimeoutExpired):
        return 127, ""
    return p.returncode, p.stdout


def compose_files(root: Path) -> list[Path]:
    return sorted(f for d in (root, root / "docker", root / "deploy", root / "infra") if d.is_dir()
                  for pat in ("*compose*.yml", "*compose*.yaml") for f in d.glob(pat))


def stands(root: Path) -> dict[str, bool]:
    """{the main stands' compose names: is it the test stand}."""
    out: dict[str, bool] = {}
    for f in compose_files(root):
        m = re.search(r"^name:\s*[\"']?([^\s\"'#]+)", f.read_text(encoding="utf-8", errors="replace"), re.M)
        name = re.sub(r"\$\{\w+:?-([^}]*)\}", r"\1", m.group(1)) if m else re.sub(r"[^a-z0-9_-]", "", f.parent.name.lower())
        if name and "$" not in name:
            out[name] = out.get(name, False) or name.endswith(("-test", "-e2e")) or bool(re.search(r"[.-](?:test|e2e)\.", f.name))
    return out


def bases(root: Path, main: dict[str, bool]) -> set[str]:
    folder = re.sub(r"[^a-z0-9_-]", "", root.name.lower()).strip("-_")
    return {SUFFIX.sub("", n) for n in main} | ({folder} if len(folder) > 2 else set())


def other_repo(folder: str, root: Path) -> bool:
    p = Path(folder)
    return any((d / ".git").exists() and d != root for d in (p, *p.parents))


def containers(root: Path) -> tuple[list[dict] | None, int]:
    """(the project's containers, how many have no name at all), or (None, 0) when docker does not answer."""
    code, out = run(["docker", "ps", "-a", "--format", "\t".join(FIELDS)])
    if code:
        return None, 0
    main = stands(root)
    names, mine, nameless = bases(root, main), [], 0
    inside = lambda d: bool(d) and (Path(d) == root or root in Path(d).parents)
    for row in filter(None, out.splitlines()):
        name, status, proj, image, folder, label, stage = (row.split("\t") + [""] * 6)[:7]
        if not name and not proj:
            nameless += 1
            continue
        named = any((proj or name) == b or (proj or name).startswith(b + "-") for b in names)
        own = Path(label) == root if label else True if inside(folder) else \
            named and not (folder and other_repo(folder, root))
        if own:
            kind = "user" if stage == "user" or (proj and proj.endswith(USERS)) else \
                ("test" if main[proj] else "user") if proj in main else "stage"
            mine.append(dict(name=name, up=status.startswith("Up"), status=status.split(" (")[0], proj=proj, image=image,
                             stage=stage, kind=kind))
    return mine, nameless


def left_line(c: dict) -> str:
    return f"контейнер {c['name']} ({c['status']}" + (f", этап {c['stage']}" if c["stage"] else "") + ")"


def left_containers(mine: list[dict]) -> list[str]:
    """Everything the iteration's close has to put out."""
    return [left_line(c) for c in mine if c["kind"] == "stage"] + left_stands(mine)


def left_stands(mine: list[dict]) -> list[str]:
    """The main test stand, left over at the iteration's close alone."""
    return [f"тестовый стенд {p} (контейнеров: {sum(c['proj'] == p for c in mine)}) — docker compose -p {p} down, без -v: "
            "данные остаются" for p in sorted({c["proj"] for c in mine if c["kind"] == "test"})]


def beside(root: Path, stage: str) -> set[str]:
    """The stages other than this one that run now: their sessions' rows «идёт», and the two checks by their own reports."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import after_work
    except Exception:
        return set()
    live: set[str] = set()
    for version in after_work.w.iterations(root / "documentation/plans")[0]:
        folder = root / "documentation/plans" / version
        live |= {r[1].removesuffix("-fix") for r in after_work.table(folder) if r[5] == "идёт"}
        live |= {key for key in after_work.CHECKS if after_work.report(folder, key)[0] == "идёт"}
    return live - {stage}


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    close = "--close" in sys.argv[1:]
    root = Path(args[0] if args else ".").resolve()
    main_names = stands(root)
    names = bases(root, main_names)
    left: list[str] = []
    notes: list[str] = []
    stage = next((a.partition("=")[2] for a in sys.argv[1:] if a.startswith("--stage=")), "")
    others = set() if close else beside(root, stage)
    copy = re.compile(r"-e2e-\d+(?:_|-|$)")
    run_live = "ui" in others

    def sort_out(item: str, name: str, label: str = "", may: bool = False) -> None:
        """Left over, or another running stage's: named apart and not to be touched."""
        owner = label.rpartition("/")[2]
        if owner in others or (not owner and run_live and stage and (may or copy.search(name))):
            notes.append(f"{item} — этапа, который идёт сейчас ({owner or 'прогон UI-тестов'}): не трогать")
        else:
            left.append(item + (" — сейчас идёт прогон UI-тестов: если это его, не трогать"
                                if run_live and not owner and (may or copy.search(name)) else ""))

    mine, nameless = containers(root)
    if mine is None:
        notes.append("docker не отвечает — контейнеры, тома и базы не проверены")
    else:
        for c in (c for c in mine if c["kind"] == "stage"):
            sort_out(left_line(c), c["proj"] or c["name"], c["stage"])
        left += left_stands(mine) if close else []
        if not names:
            notes.append("имя стенда не определено: в compose-файлах нет `name:` — контейнеры без меток не узнать")
        if nameless:
            notes.append(f"контейнеров без имени: {nameless} — чьи, не видно; удалить их может пользователь "
                         "(docker ps -a)")
        users = sorted({c["proj"] or c["name"] for c in mine if c["kind"] == "user" and c["up"]})
        if users:
            notes.append(f"стенд пользователя работает, его не трогать: {', '.join(users)}")
        kept = set(main_names) | {c["proj"] for c in mine if c["kind"] == "user" and c["proj"]}
        own = {c["proj"] for c in mine if c["proj"]}
        _, out = run(["docker", "volume", "ls", "--format", "{{.Name}}\t" + LABEL % "com.docker.compose.project"])
        for row in filter(None, out.splitlines()):
            vname, proj = (row.split("\t") + [""])[:2]
            if proj in kept or (not proj and any(vname.startswith(f"{k}_") for k in kept)) or (proj or vname).endswith(USERS):
                continue
            key = proj or vname
            if proj in own or any(key == b or key.startswith((b + "-", b + "_")) for b in names):
                sort_out(f"том {vname}", vname)
        for c in mine:
            if c["kind"] == "stage" or not c["up"] or "postgres" not in c["image"]:
                continue
            user = run(["docker", "exec", c["name"], "printenv", "POSTGRES_USER"])[1].strip() or "postgres"
            code, dbs = run(["docker", "exec", c["name"], "psql", "-U", user, "-Atc",
                             "select datname from pg_database where not datistemplate"])
            if code:
                notes.append(f"базы в {c['name']} не прочитаны")
                continue
            temp = [d for d in dbs.split() if TEMP_DB.search(d)]
            if temp:
                sort_out(f"временных баз в {c['name']}: {len(temp)} ({', '.join(temp[:3])}{' …' if len(temp) > 3 else ''})",
                         c["name"], may=True)   # a name does not say whose: while the run goes they may be its own

    code, out = run(["git", "worktree", "list", "--porcelain"], cwd=root)
    trees = [ln[9:] for ln in out.splitlines() if ln.startswith("worktree ")]
    for t in trees[1:]:
        if "/dev-pipeline-read-" in t:   # where_am_i.py reads another branch there for a few seconds and removes it itself
            continue
        sort_out(f"worktree {t}", t, may=True)

    for n in notes:
        print(f"⚠ {n}")
    for item in left:
        print(f"  · {item}")
    if left:
        print(f"осталось: {len(left)} — убрать своё (resume.md → «Запущено») и запустить снова")
        sys.exit(1)
    if mine is None:   # an unchecked docker is not a clean one
        print("контейнеры не проверены: docker не отвечает; worktree не осталось")
        return
    print("стенды удалены: контейнеров, томов, worktree и временных баз этапа не осталось"
          + (f"; основной стенд работает: {', '.join(sorted({c['proj'] for c in mine if c['kind'] == 'test' and c['up']}))}"
             if any(c["kind"] == "test" and c["up"] for c in mine) else ""))


if __name__ == "__main__":
    main()
