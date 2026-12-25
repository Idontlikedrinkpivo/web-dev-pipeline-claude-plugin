#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""What a stage left behind — containers, volumes, networks, worktrees, temporary test databases, old images — and its removal.

    python3 leftovers.py [<project dir>] --stage=ui            # look: what is this stage's, what is not
    python3 leftovers.py [<project dir>] --stage=ui --remove   # remove what is proven to be the plugin's, look again
    python3 leftovers.py [<project dir>] --close --version=1.2.0 --remove   # the iteration's close: the main test stand with its
                                                    # data, the plugin's servers, the old images and the version's working files too
      --version=…            the version at work; needed when several are open, and at the close — there a closed one: with no
                             summary.md of it nothing is removed
      --old-images=remove    the user's yes to the list of old images the close has shown: those very ones, by id
      --old-images=keep      the user's no: not asked about again on this machine

Run at a stage's start, before it raises anything and before its resume note goes — what a run that broke off left behind — and
before «ЭТАП … ЗАКРЫТ» (pipeline → references/handover-check.md → The stage's leftovers).

**Removed is only what is proven**; a doubt is shown and never touched, and does not change the exit code:
  1. a container, volume or network with the label `dev-pipeline.project` — this project's folder, its full path — and a stage that
     is not `user` (hooks/guard.py lets no `docker run` through without the labels);
  2. a compose project started from this project's folder and called as the plugin calls its own: `<stand>-e2e-<n>`,
     `<stand>-preflight-<hex>`; the test stand itself with --close. The stand's name is the `name:` of the project's compose files; one
     that compose made of the folder's proves only with a test file under it. A volume goes with the container that has it mounted:
     left alone, or named in the file itself, it may be another clone's or another stand's;
  3. a git worktree that «Запущено» of a resume note has as an item of its own, `worktree: <full path>`, or one in
     `<git>/pipeline-work/` (in a repository of several projects — the recorded ones alone). A path mentioned in passing is no
     record: `.claude/worktrees/` holds the user's own chats. Never the one an open version is led from;
  4. a database `tmp_test_…` on the project's test stand;
  5. with --close: a server of the plugin's own that names this project's folder (progress pages, the documentation site), and
     `<git>/pipeline-work/<version>/` of the closed version — but for a patch git does not have or open-questions.md names, the
     candidate's record while the version's kit is not packed (no archive in release/<version>/) or its images are here, and the whole of it when a neighbouring project of the repository has a version of this number.
The folder a stand was started from says whose it is, not that the plugin raised it: any other compose project is the user's. A name
says nothing at all: two folders named alike, or two files with one `name:`, share it (384 «leftovers» on one machine,
2026-12). The user's stands (`-live`, `-dev`, `-demo`, `dev-pipeline.stage=user`) are never touched, nor a copy of the stand
with somebody else's container on its network or its volume.

**Another stage may be at work beside this one** (pipeline → references/two-checks.md). Whose a thing is: its stage label, else the
note that names it; neither — «владелец не подтверждён», and it stays while a neighbour runs. A label of a later stage, or of the
other check, goes only when that stage is seen to be over. Who runs is read from sessions.md, the
two checks' reports and the live notes. With several versions open — in any checkout an iteration is led from — the same goes for the
version; the test stand is one for all of them and goes with the last one open.

A worktree goes only when worktree_saved.py finds everything in it kept elsewhere, nobody works in it (git's lock, a process inside)
and git ignores nothing in it but what a command makes again. Its branch is never deleted.

Old images, at the close: the label `dev-pipeline.image` with the project's number and a name from its compose files, or no name.
Kept: the tags the compose files, the stands and the kits use, whatever a container is made of. A version's build
(`<version>-<date>-<time>`, deploy-topology → references/images.md) goes only when the version is closed, its kit is packed and the
build's own candidate.json names this image: an earlier candidate. Images from before the label prove nothing: a list and one
question to the user.

Nothing is pruned: every removal goes by an id or a name from the list, read once more right before. The last line is the
report's: «стенды удалены: …», or «осталось: …» with exit 1 — the plugin's own is still there; it names what is left to a
neighbour. Exit 1 also when Docker is silent and was needed (--remove, --close, compose files here); 2 — a key not understood, or
several projects in the repository and none named (project_scope.py; `--new` — this very folder). Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import project_scope  # noqa: E402

SUFFIX = re.compile(r"-(?:test|dev|demo|prod|e2e|live|local)$")
USERS = ("-live", "-dev", "-demo")
TEMP_DB = re.compile(r"^tmp_test_|[_-][0-9a-f]{8}(?:[_-]?[0-9a-f]{4}){3}[_-]?[0-9a-f]{12}$|[_-][0-9a-f]{10,}$")
OWN_DB = re.compile(r"tmp_test_[\w-]+")
SHOWN = 15
ALIEN = re.compile(r"не трога|чуж|пользовател|\bчат", re.I)   # in «Запущено»: the item is not the stage's own
TEST_FILE = re.compile(r"[.-](?:test|e2e)\.")
KIT_TAG = re.compile(r"(\d+(?:\.\d+)+)-\d{8}-\d{4}")
LABEL = '{{.Label "%s"}}'
COMPOSE, PROJECT, STAGE = "com.docker.compose.project", "dev-pipeline.project", "dev-pipeline.stage"
FIELDS = ["{{.Names}}", "{{.Status}}", LABEL % COMPOSE, "{{.Image}}", LABEL % "com.docker.compose.project.working_dir", LABEL % PROJECT,
          LABEL % STAGE, "{{.ID}}", LABEL % "com.docker.compose.oneoff"]
PLANS = "documentation/plans"
PART = {"smoke": "deploy", "preflight": "deploy"}   # what the scripts of a stage call themselves in the label
# in the order of removal: a database while its server is up, a patch after the worktree whose edits it keeps
WORDS = {"server": "сервер", "db": "временная база", "container": "контейнер", "network": "сеть", "volume": "том", "tree": "рабочая копия",
         "image": "образ", "folder": "рабочая папка"}
# in <git>/pipeline-work/, and of no version by right: the site's server and builds, the answer about old images
SHARED = re.compile(r"site-server.*|site-build.*|sites|old-images-.*\.json")


def run(cmd: list[str], cwd: Path | None = None, said: str = "") -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=30, cwd=cwd, input=said)
    except (OSError, subprocess.TimeoutExpired):
        return 127, ""
    return p.returncode, p.stdout


def compose_files(root: Path) -> list[Path]:
    return sorted(f for d in (root, root / "docker", root / "deploy", root / "infra") if d.is_dir()
                  for pat in ("*compose*.yml", "*compose*.yaml") for f in d.glob(pat))


def stands(root: Path) -> dict[str, bool]:
    """{the main stands' compose names: is it the test stand}. One name for a test file and an ordinary one (neither has a `name:`)
    is not the test stand's: under it the user's own may run."""
    out: dict[str, bool] = {}
    for f in compose_files(root):
        m = re.search(r"^name:\s*[\"']?([^\s\"'#]+)", f.read_text(encoding="utf-8", errors="replace"), re.M)
        name = re.sub(r"\$\{\w+:?-([^}]*)\}", r"\1", m.group(1)) if m else re.sub(r"[^a-z0-9_-]", "", f.parent.name.lower())
        if name and "$" not in name:
            out[name] = name.endswith(("-test", "-e2e")) or out.get(name, True) and bool(TEST_FILE.search(f.name))
    return out


def bases(root: Path, main: dict[str, bool]) -> set[str]:
    folder = re.sub(r"[^a-z0-9_-]", "", root.name.lower()).strip("-_")
    return {SUFFIX.sub("", n) for n in main} | ({folder} if len(folder) > 2 else set())


def whose(folder: str, root: Path, top: Path | None, neighbours: list[Path], exact: bool = False) -> bool | None:
    """True — a folder of this project's: the same git directory and the same path inside it, so its own worktree counts;
    False — another repository's or another project's of this one; None — nothing about the folder says. exact — it has to be the
    project's own folder, as the plugin's label has it: a submodule's is another project."""
    p = Path(folder).resolve()
    if top is None:
        return True if p == root or not exact and root in p.parents else \
            False if any((d / ".git").exists() for d in (p, *p.parents)) else None
    if p.exists():
        theirs = project_scope.repository(p)
        if theirs is None:
            return None
        common = project_scope.common_dir(top)
        other = project_scope.common_dir(theirs) if theirs != top else common
        if other != common and common not in (other.parents if other else ()):   # a submodule's git directory lies in it
            return False
        base = theirs if other == common else top
        if base != p and base not in p.parents or exact and base != theirs:   # a submodule is a project of its own
            return False if exact else None
        rel = p.relative_to(base)
    elif top in p.parents:   # a folder that is gone, a removed worktree's too
        rel = p.relative_to(top)
        rel = Path(*rel.parts[3:]) if rel.parts[:2] == (".claude", "worktrees") else \
            Path(*rel.parts[4:]) if rel.parts[:2] == (".git", "pipeline-work") else rel
    else:
        return None
    mine = root.relative_to(top)
    owners = [o for o in (mine, *neighbours) if o == rel or o in rel.parents]
    if owners and max(owners, key=lambda o: len(o.parts)) == mine:
        return True if rel == mine or not exact else None
    return False if owners else None


def place(root: Path) -> tuple[Path | None, list[Path]]:
    """(the repository's root, the other projects in it)."""
    top = project_scope.repository(root)
    return top, [p.relative_to(top) for p in project_scope.others(root)] if top else []


def copies(main: dict[str, bool]) -> re.Pattern:
    """The names the plugin gives a copy of the stand: a parallel run's, the check of the images'."""
    names = {b for n in main if not n.endswith(USERS) for b in (n, SUFFIX.sub("", n))}
    return re.compile(rf"(?:{'|'.join(map(re.escape, sorted(names))) or '(?!)'})-(?:e2e-\d+|preflight(?:-[0-9a-f]+)?)")


def containers(root: Path, others: set | None = None, every: list | None = None) -> tuple[list[dict] | None, int]:
    """(the project's containers, how many have no name at all), or (None, 0) when docker does not answer. "proof" says how
    each is known to be the project's: "label", "folder", or "name" — which proves nothing; "own" — that the plugin raised it.
    others — filled with the compose projects seen to be somebody else's, every — with (id, image, compose project) of each row."""
    code, out = run(["docker", "ps", "-a", "--format", "\t".join(FIELDS)])
    if code:
        return None, 0
    root = root.resolve()
    top, neighbours = place(root)
    main = stands(root)
    names, copy, mine, nameless = bases(root, main), copies(main), [], 0
    for row in filter(None, out.splitlines()):
        name, status, proj, image, folder, label, stage, id_, once = (row.split("\t") + [""] * 8)[:9]
        if every is not None:
            every.append((id_, image, proj))
        if not name and not proj:
            nameless += 1
            continue
        named = any((proj or name) == b or (proj or name).startswith(b + "-") for b in names)
        # a label that is no full path would be read against the folder this runs in: any project could call it its own
        loose, label = (label, "") if label and not os.path.isabs(label) else ("", label)
        said = whose(label or folder, root, top, neighbours, bool(label)) if label or folder else None
        odd = label and said is None and top is not None and top in Path(label).resolve().parents
        proof = ("label" if label else "folder") if said else "name" if odd else \
            "name" if said is None and not label and (named or loose and Path(loose).name in ("", root.name)) else ""
        if not proof and others is not None and proj:
            others.add(proj)
        if proof:
            kind = "user" if stage == "user" or (proj and proj.endswith(USERS)) else \
                ("test" if main[proj] else "user") if proj in main else "stage"
            up = status.startswith("Up")
            # `docker compose run` without --rm: it stays inside the stand when the command is long over
            once = once == "True" and kind == "test"
            kind = "stage" if once else kind
            mine.append(dict(name=name, up=up, status=status.split(" (")[0], proj=proj, image=image, stage=stage, kind=kind, proof=proof, id=id_, odd=bool(odd),
                             own=kind == "stage" and (proof == "label" or proof == "folder" and (not up if once else bool(copy.fullmatch(proj)))),
                             once=once))
    return mine, nameless


def left_line(c: dict) -> str:
    said = f", этап {c['stage']}" if c["stage"] else ", этап не указан" if c["proof"] == "label" or c["once"] else ""
    return f"контейнер {c['name']} ({c['status']}{said}" + (", разовый запуск" if c["once"] else "") + ")"


def checkouts(root: Path) -> tuple[dict[Path, str], Path]:
    """({the project's folder in every checkout of the repository: the branch open there}, this one first; the main checkout's)."""
    top, out, main = project_scope.repository(root), {root: ""}, None
    for block in run(["git", "worktree", "list", "--porcelain"], root)[1].split("\n\n") if top else []:
        row = dict(ln.partition(" ")[::2] for ln in block.splitlines())
        if row.get("worktree"):
            home = Path(row["worktree"]).resolve() / root.relative_to(top)
            main = main or home
            if home.is_dir():
                out[home] = row.get("branch", "").removeprefix("refs/heads/")
    return out, main or root


def under_way(root: Path) -> tuple[list[str], set[str], set, list[dict], set]:
    """(the open versions, the closed ones, {(version, stage) that runs now or waits with a live note}, the resume notes with their
    «Запущено», {(version, stage) seen to be over}). Read in every checkout, whatever branch it is on — from the worktree of 1.1.0 the
    open 1.0.0 is not to be seen, and one in the middle of a rebase is on no branch — and on the iteration/ branches, checked out or
    not. Who runs: the sessions' rows «идёт», the two checks by their own reports, a note its run goes on from."""
    import after_work
    w = after_work.w
    every, main = checkouts(root)
    homes = list(every)
    found, live, notes, over = {}, set(), [], set()
    closed = set(w.closed_versions(root)) | {v for h in homes for v in w.iterations(h / PLANS)[1]}
    tags = [t[1:] for t in run(["git", "tag", "--list", "v*"], root)[1].split() if w.VERSION_RX.fullmatch(t[1:])]   # the branch may be merged and gone
    held = run(["git", "cat-file", "--batch-check"], root, "".join(f"v{v}:./{PLANS}/{v}/summary.md\n" for v in tags))[1].splitlines()
    closed |= {v for v, answer in zip(tags, held) if not answer.endswith(" missing")}
    for home in homes:
        for v in w.iterations(home / PLANS)[0]:
            if v not in closed and (v not in found or every[home] == f"iteration/{v}"):
                found[v] = home
    for ref in run(["git", "for-each-ref", "--format=%(refname)", "refs/heads/iteration/", "refs/remotes/origin/iteration/"], root)[1].split():
        v = ref.rsplit("/", 1)[-1]
        if w.VERSION_RX.fullmatch(v) and v not in closed and v not in found and run(["git", "cat-file", "-e", f"{ref}:./{PLANS}/{v}"], root)[0] == 0:
            found[v] = root   # open, and no checkout has it: nothing of it runs, its stand may be there
    led = [h for h in homes if h in (root, main) or every[h].startswith("iteration/")]

    def leads(v: str) -> list[Path]:
        """Where the version is led from: a chat's checkout may keep a note that its own branch has long removed."""
        at = found.get(v)
        return [at] if at and every[at] == f"iteration/{v}" else list(dict.fromkeys([*([at] if at else []), *led]))
    for version, home in found.items():
        for h in leads(version):   # the last row of a stage tells how it stands
            state = {r[1].removesuffix("-fix"): r[5] for r in after_work.table(h / PLANS / version)}
            over |= {(version, key) for key, said in state.items() if said in ("закрыт", "убран")}
        over |= {(version, key) for key in after_work.CHECKS if after_work.report(home / PLANS / version, key)[0] in ("пройдена", "исправить", "оставлена", "ждёт выбора", "не прочитано")}
        live |= {(version, r[1].removesuffix("-fix")) for h in leads(version) for r in after_work.table(h / PLANS / version) if r[5] == "идёт"}
        live |= {(version, key) for key in after_work.CHECKS if after_work.report(home / PLANS / version, key)[0] == "идёт"}
    for home in homes:
        for note in sorted((home / PLANS).glob("*/resume*.md")):
            key = next((k for k, name in after_work.NOTES.items() if name == note.name), "")
            if not key:
                continue
            text, version = note.read_text(encoding="utf-8", errors="replace"), note.parent.name
            if home not in leads(version):
                continue
            stage = "work" if key == "ui" and not after_work.UI_NOTE.match(text) else key
            said = re.search(r"^- \*\*Запущено:\*\*(.*?)(?=^- \*\*|^#|\Z)", text, re.M | re.S)
            notes.append(dict(version=version, stage=stage, said=said.group(1) if said else ""))
            if version in found and note.name not in after_work.dead_notes(home, note.parent):
                live.add((version, stage))
    return sorted(found, key=w.vkey), closed, live, notes, over - live


def told(notes: list[dict], *names: str) -> list[tuple[str, str]]:
    """(version, stage) of the notes whose «Запущено» names one of these — not where it says to leave it alone."""
    return [(n["version"], n["stage"]) for n in notes if any(not ALIEN.search(rest) for rest in about(n, *names))]


def about(note: dict, *names: str) -> list[str]:
    """What the items of «Запущено» that name one of these say besides the name: a folder may itself be called «чат-бот»."""
    asked = [re.compile(rf"(?<![\w./-]){re.escape(name)}(?![\w/-]|\.\w)") for name in names if name]
    return [rx.sub("", part) for part in re.split(r"[;\n]", note["said"]) for rx in asked if rx.search(part)]


def spared(notes: list[dict], *names: str) -> bool:
    """Does a note say to leave one of these alone."""
    return any(re.search(r"не трога", rest, re.I) for n in notes for rest in about(n, *names))


def recorded(notes: list[dict], *paths: str) -> bool:
    """Does a note say «worktree: <this very path>» — an item of its own: a path mentioned in passing may be the user's chat."""
    items = [re.sub(r"[`*«»\"]", "", part) for n in notes for part in re.split(r"[;\n]|,(?=[\s`*]*worktree:)", n["said"])]
    return any((m := re.fullmatch(rf"[\s-]*worktree:?\s+{re.escape(path)}/?\s*([(—–].*)?\.?\s*", item, re.S)) and not ALIEN.search(m[1] or "")
               for item in items for path in paths if path)


def inspected(kind: str, names: list[str], unread: list[str]) -> list[dict]:
    """What docker holds of them; one it lists and does not find is missing here. No answer — a word in unread: silence is not «gone»."""
    names = [n for n in dict.fromkeys(names) if n]
    code, out = run(["docker", kind, "inspect", *names]) if names else (0, "[]")
    try:
        found = json.loads(out)
    except ValueError:
        found = None
    if not isinstance(found, list) or code and len(found) < len(names) and run(["docker", "ps", "-q"])[0]:
        unread.append({"container": "контейнеры", "volume": "тома", "network": "сети"}.get(kind, "образы"))
        return []
    return found


def labels(kind: str, info: dict) -> dict:
    return (info.get("Config") or {} if kind in ("container", "image") else info).get("Labels") or {}


def worked_in() -> list[Path]:
    """The folders processes run in: lsof where there is one, /proc elsewhere."""
    inside = [ln[1:] for ln in run(["lsof", "-a", "-d", "cwd", "-Fn"])[1].splitlines() if ln[:1] == "n"]
    for link in Path("/proc").glob("[0-9]*/cwd"):
        try:
            inside.append(os.readlink(link))
        except OSError:
            pass
    return [Path(p) for p in inside]


def built(texts: list[str], main: dict[str, bool]) -> set[str]:
    """The names of the images this project's compose files build, without the registry and the tag."""
    out = set()
    for text in texts:
        for m in re.finditer(r"^( +)([\w.-]+):[ \t]*(?:#.*)?\n((?:\1 +.*\n|[ \t]*(?:#.*)?\n)*)", text.rstrip("\n") + "\n", re.M):
            if re.search(r"^\s+build:", m[3], re.M):
                out |= {f"{name}-{m[2]}" for name in main}   # compose's own name for a service that gives none
        for name in re.findall(r"^\s+image:\s*[\"']?([^\s\"'#]+)", text, re.M):
            name = re.sub(r"\$\{\w+(?::?-([^}]*))?\}", r"\1", name).rpartition("/")[2].partition(":")[0]
            if any(name == b or name.startswith(b + "-") for b in {SUFFIX.sub("", n) for n in main}):
                out.add(name)
    return out


def kits(root: Path) -> dict[str, set[str]]:
    """{version: the tags of its kits, as the kit's own files and the version's summary name them, in any checkout}."""
    import kit_handed
    out: dict[str, set[str]] = {}
    said = []
    for at in checkouts(root)[0]:
        said += [kit_handed.read(p) for p in sorted((at / PLANS).glob("*/summary.md"))]
        for home in (at / "release").glob("*/"):
            said += [kit_handed.archived(p) for p in home.glob("*.tar")]
            said += [kit_handed.read(p) for p in home.iterdir() if p.is_file() and p.stat().st_size < 1 << 20]
    for m in KIT_TAG.finditer("\n".join(said)):
        out.setdefault(m[1], set()).add(m[0])
    return out


def packed(root: Path, version: str) -> bool:
    """Is the version's kit put together: until an archive that reads is there, the kit is made from the candidate."""
    import kit_handed
    return any(kit_handed.archived(tar) for at in checkouts(root)[0] for tar in (at / "release" / version).glob("*.tar"))


def cards(root: Path) -> list[tuple[Path, dict]]:
    """[(file, what it says)] of the builds deploy-topology/scripts/candidate.py wrote down for the whole repository; {} — it does
    not read."""
    top, out = project_scope.repository(root), []
    for card in sorted(((project_scope.common_dir(top) or top) / "pipeline-work").glob("*/candidate/*/candidate.json")) if top else ():
        try:
            said = json.loads(card.read_text(encoding="utf-8"))
            fits = (said["tag"], said["version"]) == (card.parent.name, card.parts[-4]) and isinstance(said["project"], str)
            out.append((card, dict(tag=said["tag"], project=said["project"], images={i["name"]: i["id"] for i in said["images"].values()}) if fits else {}))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            out.append((card, {}))
    return out


def in_repository(root: Path) -> str:
    """The project's folder as candidate.py writes it: "" — the repository's root."""
    said = root.relative_to(project_scope.repository(root) or root).as_posix()
    return "" if said == "." else said


def began(root: Path, version: str) -> int:
    """When the iteration started: the first commit of its folder; 0 — not known."""
    out = run(["git", "log", "--reverse", "--diff-filter=A", "--format=%ct", "--", f"documentation/plans/{version}"], root)[1].split() if version else []
    return int(out[0]) if out else 0


def look(root: Path, stage: str = "", version: str = "", close: bool = False) -> dict:
    """Everything found: "own" — goes with --remove, "shown" — stays, each with why and whose; "notes"; "unread" — what docker did
    not answer about."""
    from subsessions import STAGES
    import worktree_saved
    root = root.resolve()
    top, neighbours = place(root)
    opened, closed, live, notes, over = under_way(root)
    near = [v for v in opened if (root / PLANS / v).is_dir()]
    # at the close the open one may be the next: only the caller knows which is being closed
    version = version or (near[0] if len(near) == 1 and not close else "")
    rivals, order = [v for v in opened if v != version], list(STAGES)
    around = sorted({s for v, s in live if v not in rivals and s != stage}) if not close else []
    own: list[dict] = []
    shown: list[dict] = []
    words: list[str] = []
    unread: list[str] = []

    def rows(what: str, *cmd: str) -> list[list[str]]:
        code, out = run(["docker", *cmd])
        if code:
            unread.append(what)
        return [r.split("\t") for r in out.splitlines() if r.strip()] if not code else []

    def settle(label: str, *names: str) -> tuple[str | None, str]:
        """(whose it is — "" this stage's, None — nobody knows; why it stays)."""
        if spared(notes, *names):
            return None, "в «Запущено» сказано не трогать"
        v, _, key = label.rpartition("/")
        key = PART.get(key, key)
        if close and v and v == version and key != "user" and f"-{key}" not in USERS:   # by whatever name of a stage
            return "", ""
        if label and key not in STAGES:
            return None, f"этап «{label}» плагину не известен"
        for v, key in [(v, key)] if v in rivals or key in STAGES and (v or not rivals) else told(notes, *names):
            if v in rivals:
                return f"версия {v}", f"это версии {v}, она открыта: не трогать" + ("" if version else "; ваша — ключом --version=…")
            if v and v != version and v not in closed:
                return f"версия {v}", f"это версии {v}, а закрыта ли она, не видно: не трогать"
            if key in around:
                return STAGES[key][0], (f"этапа, который идёт сейчас ({STAGES[key][0]}): не трогать" if stage else
                                        f"сейчас идёт этап «{STAGES[key][0]}»: если это его, не трогать; если это ваш — --stage={key}")
            # an earlier stage is over once this one has begun; the two checks go side by side, a later one may be waiting
            if stage and key != stage and v not in closed and (v or version, key) not in over and (
                    order.index(key) > order.index(stage) or {key, stage} == {"ui", "audit"}):
                return STAGES[key][0], f"это этапа «{STAGES[key][0]}», а закончен ли он, не видно: его остатки уберёт --stage={key}"
            return "", ""
        if rivals and not (v and v == version):
            return None, "владелец не подтверждён, а " + (f"открыто несколько версий ({', '.join(opened)})" if len(opened) > 1 else f"открыта версия {opened[0]}")
        if around:
            now = ", ".join(STAGES[k][0] if k in STAGES else k for k in around)
            return None, f"владелец не подтверждён, а рядом идёт этап ({now}): если это его, не трогать"
        return "", ""

    def put(kind: str, key: str, text: str, verdict: tuple[str | None, str] = ("", ""), **more) -> None:
        who, why = verdict
        (shown if why else own).append({"kind": kind, "key": key, "text": text, "who": who, "why": why, "name": text.split(" (")[0].split(" ", 1)[1], **more})

    main, theirs, every, old, present = stands(root), set(), [], {}, None
    copy, names = copies(main), bases(root, main)
    mine, nameless = containers(root, theirs, every)
    if mine is None:
        words.append("docker не отвечает — контейнеры, тома, базы и образы не проверены")
        mine, unread = [], ["контейнеры"]
    else:
        seen = {i["Id"][:12]: i for i in inspected("container", [i for i, _, _ in every], unread)}
        volumes = rows("тома", "volume", "ls", "--format", "\t".join(["{{.Name}}", LABEL % COMPOSE, LABEL % PROJECT, LABEL % STAGE]))
        nets = rows("сети", "network", "ls", "--no-trunc", "--format", "\t".join(["{{.Name}}", LABEL % COMPOSE, LABEL % PROJECT, LABEL % STAGE, "{{.ID}}"]))
        volumes, nets = [(r + [""] * 3)[:4] for r in volumes], [(r + [""] * 4)[:5] for r in nets]
        groups: dict[str, list[dict]] = {}
        for c in mine:
            c["stand"] = c["proj"] if close and c["proof"] != "name" and (c["kind"] == "test" or c["once"]) else ""
            if c["own"] or c["stand"]:
                groups.setdefault(c["stand"] or (c["id"] if c["once"] else c["proj"]) or c["id"], []).append(c)
        going = {c["id"] for g in groups.values() for c in g}

        def held(nets_: set, vols: set, by: set = frozenset()) -> str:
            """A container that stays, on these networks or volumes or inside the network of one of these containers."""
            for id_, i in seen.items():
                mode = (i["HostConfig"].get("NetworkMode") or "").partition("container:")[2]
                if id_ not in going | by and (nets_ & set(i["NetworkSettings"].get("Networks") or {}) or vols & {m.get("Name") for m in i["Mounts"]}
                                              or mode and (mode[:12] in by or mode in by)):
                    return i["Name"].lstrip("/") or id_
            return ""

        def needed() -> tuple[str | None, str]:
            """The test stand is one for every version: whose its data is, nothing says, so it goes with the last one open."""
            at = rivals[0] if rivals and (version or len(opened) > 1) else ""   # not named and the only one — the one being closed
            return (f"версия {at}", f"стенд один на все версии, а {at} ещё открыта: уйдёт с её закрытием") if at else ("", "")

        def judge(key: str, group: list[dict]) -> tuple[str | None, str]:
            other = held({n[0] for n in nets if n[1] == key}, {v[0] for v in volumes if v[1] == key}, {x for c in group for x in (c["id"], c["name"])})
            if key in theirs:
                return None, "часть контейнеров с этим именем поднята из другой папки"
            if any(c["id"] not in seen for c in group):
                return None, "docker его перечисляет, но не находит"
            if other:
                return None, f"на сети или томе этой копии чужой контейнер {other}: остаётся вся"
            if group[0]["proj"] and {"сети", "тома"} & set(unread):
                return None, "docker не показал сети и тома: нет ли на них чужого контейнера, не видно"
            if group[0]["stand"] and not key.endswith(("-test", "-e2e")) and not all(
                    any(TEST_FILE.search(Path(f).name) for f in labels("container", seen[c["id"]]).get("com.docker.compose.project.config_files", "").split(","))
                    for c in group):
                return None, "имя у стенда общее с обычным, а поднят ли он из тестового compose-файла, не видно"
            if group[0]["stand"]:
                return (None, "в «Запущено» сказано не трогать") if spared(notes, key, *(c["name"] for c in group)) else needed()
            return settle(next((c["stage"] for c in group if c["stage"]), ""), key, *(c["name"] for c in group))
        while True:   # what sits on another thing's network keeps that thing too, when it stays itself
            verdicts = {key: judge(key, group) for key, group in groups.items()}
            now = {c["id"] for key, group in groups.items() if not verdicts[key][1] for c in group}
            if now == going:
                break
            going = now
        for key, group in groups.items():
            for c in group:
                i = seen.get(c["id"], {})
                put("container", i.get("Id", c["id"]), left_line(c), verdicts[key], labels=labels("container", i), stand=c["stand"])
        for c in mine:
            if c["kind"] == "stage" and not c["own"] and not c["stand"] and c["proof"] != "name":
                put("container", c["id"], left_line(c), (None, "работает, а чей запуск — не подписано" if c["once"] else
                                                        "поднят из папки проекта, но не плагином: без его меток и не копия стенда"))
        tests = {n for n, test in main.items() if close and test and not n.endswith(USERS)}
        mounted = {m.get("Name") for id_ in going if id_ in seen for m in seen[id_]["Mounts"]}
        staying = {proj for id_, _, proj in every if id_ not in going}
        for kind, found in (("network", [(n[4], *n[:4]) for n in nets]), ("volume", [(v[0], *v) for v in volumes])):
            for key, name, proj, label, said in found:
                text = f"{WORDS[kind]} {name}"
                if proj in verdicts and not label:
                    # the folder is on the containers alone: a volume is this stand's when one of them that goes has it mounted
                    put(kind, key, text, verdicts[proj] if verdicts[proj][1] or kind == "network" else
                        (None, "имя тома задано в compose-файле: им может пользоваться и другой стенд") if not name.startswith(f"{proj}_") else
                        verdicts[proj] if name in mounted else (None, f"ни один контейнер стенда {proj} им не пользуется: чьи в нём данные, не видно"), proj=proj)
                    continue
                signed = os.path.isabs(label) and said != "user" and not (proj or name).endswith(USERS) and whose(label, root, top, neighbours, True)
                if signed or proj in tests and not label:
                    other = held({name} if kind == "network" else set(), {name} if kind == "volume" else set())
                    put(kind, key, text, (None, f"держит контейнер {other}") if other else settle(said, name) if signed else
                        (None, f"контейнер с именем стенда {proj} поднят не отсюда или остаётся") if proj in staying else
                        needed() if needed()[1] else (None, "контейнеров стенда уже нет, а имя не говорит, из какой он папки: спросить пользователя"), proj=proj)
                    continue
                known = {c["proj"] for c in mine if c["proj"]} | set(main)
                if label or proj in theirs or proj in known or (proj or name).endswith(USERS) or not proj and any(name.startswith(f"{k}_") for k in known):
                    continue
                if copy.fullmatch(proj) or kind == "volume" and any((proj or name) == b or (proj or name).startswith((b + "-", b + "_")) for b in names):
                    other = held({name} if kind == "network" else set(), {name} if kind == "volume" else set())
                    put(kind, key, text, (None, "чьё — не доказано: меток плагина нет" + (f", держит контейнер {other}" if other else "")))
        unproven = [f"контейнер {c['name']} ({c['status']})" for c in mine if c["kind"] != "user" and c["proof"] == "name" and not c["odd"]]
        odd = [f"контейнер {c['name']} ({c['status']})" for c in mine if c["odd"]]
        if odd:
            words.append("метка dev-pipeline.project указывает не на папку проекта, а внутрь неё — не удаляю: " + "; ".join(odd))
        if unproven:
            words.append("чьё — не доказано (узнано только по имени), не удалять, пока не ясно, чьё: " + "; ".join(unproven))
        if not names:
            words.append("имя стенда не определено: в compose-файлах нет `name:` — контейнеры без меток не узнать")
        if nameless:
            words.append(f"контейнеров без имени: {nameless} — чьи, не видно; удалить их может пользователь (docker ps -a)")
        users = sorted({c["proj"] or c["name"] for c in mine if c["kind"] == "user" and c["up"]})
        if users:
            words.append(f"стенд пользователя работает, его не трогать: {', '.join(users)}")
        loose = [r[0] for r in rows("тома", "volume", "ls", "--filter", "dangling=true", "--format", "{{.Name}}") if re.fullmatch(r"[0-9a-f]{64}", r[0])]
        start = began(root, version or max(opened or [""], key=lambda v: [int(x) for x in v.split(".") if x])) if loose else 0
        fresh = [v for v in inspected("volume", loose, unread) if start and made(v) >= start]
        if fresh:
            words.append(f"безымянных томов, появившихся с начала итерации: {len(fresh)} — чьи, не видно; спросить пользователя")
        # stopped instead of removed: at a stage's close it stays (its data may still be needed), but not in silence
        halted = {c["proj"] for c in mine if c["kind"] == "test" and c["proof"] != "name" and c["id"] not in going}
        halted -= {c["proj"] for c in mine if c["up"]} | theirs
        if halted:
            words.append("тестовый стенд остановлен, а не удалён: " + "; ".join(
                f"{p} — ещё нужен в этой итерации: запустить; нет: docker compose -p {p} down -v --remove-orphans" for p in sorted(halted)))
        for c in mine:
            if c["id"] in going:   # its data goes with it
                continue
            env = (seen.get(c["id"], {}).get("Config") or {}).get("Env") or []   # a server the project built itself is called after the project
            if c["kind"] == "stage" or c["proof"] == "name" or not c["up"] or "postgres" not in c["image"] and not any(e.startswith("PGDATA=") for e in env):
                continue
            user = run(["docker", "exec", c["name"], "printenv", "POSTGRES_USER"])[1].strip() or "postgres"
            code, dbs = run(["docker", "exec", c["name"], "psql", "-U", user, "-d", "postgres", "-Atc", "select datname from pg_database where not datistemplate"])
            if code:
                words.append(f"базы в {c['name']} не прочитаны")
                continue
            for name in (d for d in dbs.splitlines() if TEMP_DB.search(d)):
                put("db", f"{c['name']}/{name}", f"временная база {name} в {c['name']}",
                    (None, "стенд пользователя") if c["kind"] == "user" else settle("", name) if OWN_DB.fullmatch(name) else
                    (None, "имя не плагина (`tmp_test_…`)"), at=c["name"], user=user, name=name)
        if close:
            old, present = old_images(root, main, seen, going, every, (rivals, opened, closed), put, rows, unread)

    if close:
        for what, folder, stop, verdict in servers(root, version, rivals, closed):
            put("server", str(folder), f"сервер {what} {folder}", verdict, stop=stop, root=root)

    out = run(["git", "worktree", "list", "--porcelain"], cwd=root)[1]
    trees = [dict(ln.partition(" ")[::2] for ln in block.splitlines()) for block in out.split("\n\n") if block.strip()]
    here = {top, project_scope.repository(Path.cwd().resolve())}
    home, strangers, inside = Path(trees[0]["worktree"]) if trees else root, [], None
    work = (project_scope.common_dir(home) or home) / "pipeline-work"
    for t in trees[1:]:
        path = Path(t["worktree"])
        if path.resolve() in here or project_scope.SCRIPT_COPY.search(str(path)):   # the script that made it removes it
            continue
        ways = [str(path), str(path).replace(str(Path.home()), "~", 1), str(path.relative_to(home)) if home in path.parents else ""]
        if not recorded(notes, *ways) and (neighbours or work not in path.resolve().parents):
            strangers.append(path.name)
            continue
        led = t.get("branch", "").removeprefix("refs/heads/").partition("iteration/")[2]
        verdict = (f"версия {led}", f"в ней ведётся версия {led}, она не закрыта") if led and led not in closed else settle("", *ways)
        lost = []
        if not verdict[1]:
            inside = worked_in() if inside is None else inside
            verdict, lost = keeps(path, t, home, inside)
        put("tree", str(path), f"worktree {path}", verdict, lost=lost, row=t, home=home)
    if strangers:
        words.append(f"рабочих копий, которых нет в «Запущено»: {len(strangers)} — {worktree_saved.shortly(strangers)}: чаты пользователя или чужая "
                     "работа, не трогать")
    if close and version and top:
        apart = shared_with(root, version)
        for folder in work_folders(top):
            if folder.is_symlink():   # what is behind it may be anybody's
                continue
            folder /= version
            if folder.is_symlink() or not folder.is_dir():
                continue
            builds = records(folder, root, version, None if unread else present, {i["id"] for i in own if i["kind"] == "image"})
            files, _, stays = papers(folder, root, version, builds)
            inside = worked_in() if inside is None else inside
            text = f"рабочая папка {folder} (файлов: {len(files)}, {weight(files)})"
            why = f"такая же версия есть у соседнего проекта ({', '.join(apart)}): чьи файлы, не видно" if apart else \
                "в ней работает программа" if any(folder.resolve() in (p, *p.parents) for p in inside) else ""
            if files or not stays or why:
                put("folder", str(folder), text, (None, why) if why else ("", ""), root=root, version=version, builds=builds)
            for p, reason in stays.items() if not why else ():
                put("folder", str(p), f"{'папка' if p.is_dir() else 'патч'} {p}", (None, reason))
        loose = [x for folder in work_folders(top) for x in unversioned(folder, root, opened, closed, version)]
        if loose:
            words.append(f"рабочие файлы без версии: {len(loose)} — нужны ли они ещё, не видно; показать пользователю, самим не удалять:"
                         + "".join(f"\n    · {x}" for x in loose[:SHOWN]) + (f"\n    · и ещё {len(loose) - SHOWN}" if len(loose) > SHOWN else ""))
    return dict(own=own, shown=shown, words=words, unread=unread, old=old, stand=sorted({c["proj"] for c in mine if c["kind"] == "test" and c["up"]}))


def servers(root: Path, version: str, rivals: list[str], closed: set[str]) -> list[tuple[str, Path, Path, tuple[str | None, str]]]:
    """The plugin's own servers that run: (what each shows, its folder, the script that stops it, (whose, why it stays)). Of the
    site — in every checkout; of the progress pages — of this version and of those already closed."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "docs-site" / "scripts"))
    import progress_server
    import site_server
    every, main = checkouts(root)
    found = []
    for home, branch in every.items():
        site, at, ours = home / "documentation" / "_web-docs", branch.partition("iteration/")[2], home in (root, main)
        if site.is_dir():
            verdict = (f"версия {at}", f"это сайт версии {at}, она открыта") if at in rivals else \
                ("", "") if ours or at and at in closed | {version} else (None, "открыт в другой рабочей копии: может быть, в вашем чате")
            found.append(("сайта документации", site, site_server, site_server.state_file(site), verdict))
        for state in sorted((home / PLANS).glob("*/.progress-server")) if ours or at else ():
            v = state.parent.name
            verdict = (f"версия {v}", f"это страница версии {v}, она открыта") if v in rivals else ("", "")
            found.append(("страницы прогресса", state.parent, progress_server, state, verdict))

    def runs(folder: Path, module, state: Path) -> bool:
        try:
            pid, port = (int(x) for x in state.read_text().split()[:2])
        except (OSError, ValueError):
            return False
        return progress_server.serves(port, folder) or module.legacy(pid, folder)   # both name their folder in one header
    return [(what, folder, Path(module.__file__), verdict) for what, folder, module, state, verdict in found if runs(folder, module, state)]


def work_folders(top: Path) -> list[Path]:
    """pipeline-work/ of the repository, and this checkout's own when it is a linked worktree: older versions wrote there."""
    own = Path(top / run(["git", "rev-parse", "--git-dir"], top)[1].strip()).resolve()
    return [d / "pipeline-work" for d in dict.fromkeys((project_scope.common_dir(top) or own, own))]


def shared_with(root: Path, version: str) -> list[str]:
    """The other projects of the repository that have a version of this number — in a checkout or on its branch: the working folder
    is one for all of them, and nothing in it says whose a file is."""
    top, out = project_scope.repository(root), []
    tops = [Path(r[len("worktree "):]) for r in run(["git", "worktree", "list", "--porcelain"], top)[1].splitlines() if r.startswith("worktree ")]
    refs = run(["git", "for-each-ref", "--format=%(refname)", f"refs/heads/iteration/{version}", f"refs/remotes/origin/iteration/{version}"], top)[1].split()
    for p in project_scope.others(root):
        at = f"{p.relative_to(top).as_posix()}/{PLANS}/{version}".removeprefix("./")
        if any((t / at).is_dir() for t in tops) or any(run(["git", "cat-file", "-e", f"{ref}:{at}"], top)[0] == 0 for ref in refs):
            out.append(project_scope.named(p, top))
    built_by = {said["project"] for card, said in cards(root) if said and card.parts[-4] == version} - {in_repository(root)}
    return out + sorted({project_scope.named(top / p, top) for p in built_by} - set(out))


def records(folder: Path, root: Path, version: str, present: set | None, going: set) -> dict[Path, str]:
    """{what stays of the version's candidate/: why}. A build's record goes with its images, once the kit is packed: without it nobody
    can tell what the images are. present — the ids of the project's images, None — docker did not show them."""
    at = folder / "candidate"
    if not at.is_dir():
        return {}
    if not packed(root, version):
        return {at: f"запись о сборке, из которой собирают комплект, а комплект версии {version} ещё не упакован"}
    if present is None:
        return {at: "записи о сборках: какие образы от них остались, docker не показал"}
    shipped, out = kits(root).get(version, set()), {}
    for card, said in cards(root):
        if folder not in card.parents or said and said["tag"] in shipped:
            continue
        why = "запись о сборке не читается" if not said else "какая сборка ушла в комплект, не записано" if not shipped else \
            "запись о сборке новее комплекта" if said["tag"] > max(shipped) else \
            "запись о сборке, а её образы ещё здесь" if set(said["images"].values()) & (present - going) else ""
        if why:
            out[card.parent] = why
    return out


def papers(folder: Path, root: Path, version: str, builds: dict[Path, str]) -> tuple[list[Path], list[Path], dict[Path, str]]:
    """What the version's working folder holds: (the files nobody needs once it is closed, the folders they lie in, {what stays:
    why}). A worktree or a repository inside is somebody's work; a patch goes when git has what is in it; builds — what records() keeps."""
    import save_patch
    import worktree_saved
    top = project_scope.repository(root)
    trees = {Path(r[len("worktree "):]).resolve() for r in run(["git", "worktree", "list", "--porcelain"], top)[1].splitlines() if r.startswith("worktree ")}
    files, dirs, stays = [], [], dict(builds)
    for at, names, some in os.walk(folder, onerror=lambda e: stays.setdefault(Path(e.filename), "не читается")):
        here = Path(at)
        if here.resolve() in trees or ".git" in names + some:
            names[:] = []
            stays[here] = "в ней рабочая копия или отдельный репозиторий"
            continue
        dirs.append(here)
        names[:] = [n for n in names if here / n not in stays]
        links = [n for n in names if (here / n).is_symlink()]
        names[:] = [n for n in names if n not in links]
        files += [here / n for n in links + some]
    patches = [p for p in files if p.suffix == ".patch" and not p.is_symlink()]
    if patches:
        asked = "\n".join(q.read_text(encoding="utf-8", errors="replace") for home in checkouts(root)[0]   # another version may wait for it
                          for q in (home / "documentation").rglob("open-questions.md") if "_web-docs" not in q.parts)
        units: dict[str, int] = {}   # by the author's date: sending the branch may lay the same commits anew
        for one in run(["git", "log", "--branches", "--remotes", "--tags", "--format=%x01%at%n%B", "-F", f"--grep=Plan-Unit: {version}/"], top)[1].split("\x01"):
            when, _, said = one.partition("\n")
            for unit in re.findall(rf"^Plan-Unit:\s*{re.escape(version)}/(\S+)\s*$", said, re.M):
                units[save_patch.label(unit)] = max(int(when), units.get(save_patch.label(unit), 0))
        for p in patches:
            # the unit was committed after it, maybe with the review's fixes; an attempt that lost is dropped on purpose. By the very
            # names the plugin gives: `U3-отложено.patch` may hold what nobody took
            done = p.name.endswith("-loser.patch") and p.name[:-12] in units or p.stat().st_mtime <= units.get(p.stem, 0)
            if p.name in asked:
                stays[p] = "его называет строка в open-questions.md"
            elif not done and not worktree_saved.landed(top, p):
                stays[p] = "правок из него нет в коммитах"
    return [p for p in files if p not in stays], dirs, stays


def weight(files: list[Path]) -> str:
    size = 0
    for p in files:
        try:
            size += p.lstat().st_size
        except OSError:
            pass
    return f"{size / 1e9:.1f} ГБ" if size >= 1e9 else f"{size / 1e6:.1f} МБ" if size >= 1e5 else f"{max(1, round(size / 1e3))} КБ"


def unversioned(work: Path, root: Path, opened: list[str], closed: set[str], version: str) -> list[str]:
    """What lies in pipeline-work/ outside the folder of an open version, each with its size: nothing says whether it is needed."""
    out = []
    for p in sorted(work.iterdir()) if work.is_dir() else ():
        if SHARED.fullmatch(p.name) or p.name == version or p.name in opened:
            continue
        numbered = re.fullmatch(r"\d+\.\d+\.\d+", p.name)
        if numbered and p.name not in closed:   # a neighbouring project's, or one on a branch
            continue
        files = papers(p, root, p.name, {})[0] if p.is_dir() and not p.is_symlink() else [p]
        files = [f for f in files if f.suffix != ".lock"]
        if files:
            out.append(f"{p}, {weight(files)}" + (f" — папка закрытой версии: уберёт та же команда с --version={p.name}" if numbered else ""))
    return out


def made(volume: dict) -> float:
    try:
        return datetime.fromisoformat(volume["CreatedAt"].replace("Z", "+00:00")).timestamp()
    except (KeyError, ValueError):
        return 0


def keeps(path: Path, row: dict, home: Path, inside: list[Path]) -> tuple[tuple[str | None, str], list[str]]:
    """((whose, why this worktree stays), what in it is kept nowhere else)."""
    import worktree_saved
    branch = row.get("branch", "").removeprefix("refs/heads/")
    if not path.is_dir():
        return ("", ""), worktree_saved.lost_commits(home, row.get("HEAD", ""), branch)
    if "locked" in row:
        return (None, "занята: git держит её закрытой" + (f" ({row['locked']})" if row["locked"] else "")), []
    if any(p == path.resolve() or path.resolve() in p.parents for p in inside):
        return (None, "занята: в ней работает программа"), []
    here = worktree_saved.only_here(path, home)
    if here:
        return (None, "в ней файлы, которых нет в git: " + worktree_saved.shortly(here)), []
    return ("", ""), worktree_saved.unsaved(path)


def old_images(root: Path, main: dict, seen: dict, going: set, every: list, versions: tuple, put, rows, unread: list) -> tuple[dict[str, dict], set | None]:
    """(The project's images nobody needs, the ids of all of them that are here — None: not looked at.) The labelled ones are put among the found; those from before the label are returned: they
    prove nothing, the user is asked. A build of a version — `<version>-<date>-<time>` — goes only when the version is closed, its
    kit is packed from another one and the build's own record says it is an earlier candidate."""
    rivals, opened, closed = versions
    texts = [f.read_text(encoding="utf-8", errors="replace") for f in compose_files(root) + sorted((root / "deploy").glob("*/*compose*.y*ml"))]
    if not texts:
        return {}, None
    number, ours, tags = project_scope.project_id(root), built(texts, main), kits(root)
    keep = {"test", "dev", "live", "demo", "latest"} | set(re.findall(r"^\s+image:.*?:(?:\$\{\w+:?-)?([\w.-]+)\}?[\"']?\s*(?:#.*)?$", "\n".join(texts), re.M))
    # a stand that is down now is told its tag there
    keep |= {tag for d in {f.parent for f in compose_files(root)} | {root} for f in d.glob(".env*") if f.is_file()
             for tag in re.findall(r"^[^#=\n]+=[ \t]*[\"']?([\w.-]+)[\"']?[ \t]*$", f.read_text(encoding="utf-8", errors="replace"), re.M)}
    used = {i["Image"] for id_, i in seen.items() if id_ not in going} | {i["Config"].get("Image") for id_, i in seen.items() if id_ not in going}
    used |= {image for id_, image, _ in every if id_ not in going and id_ not in seen}
    ask = lambda *a: [r for r in rows("образы", "image", "ls", "--no-trunc", "--format", "{{.ID}}\t{{.Repository}}\t{{.Tag}}", *a) if len(r) == 3]
    # by what is asked, never all of them: to inspect two hundred takes docker a quarter of a minute. -a — a nameless one is hidden without it
    named_so = [x for name in sorted(ours) for at in ("", "*/", "*/*/") for x in ("--filter", f"reference={at}{name}")]
    listed = {tuple(r): 1 for r in ask("-a", "--filter", f"label=dev-pipeline.image={number}") + (ask(*named_so) if named_so else [])
              + [r for r in ask("-a", "--filter", f"label={COMPOSE}") if r[1] == "<none>"]}
    info = {i["Id"]: i for i in inspected("image", [id_ for id_, _, _ in listed], unread)}
    old, mine = {}, in_repository(root)
    written = {said["tag"]: said["images"] for _, said in cards(root) if said and said["project"] == mine}
    recorded, ready = {id_: tag for tag, images in written.items() for id_ in images.values()}, {v: packed(root, v) for v in closed}

    def wanted(build: str, ref: str, id_: str, signed: bool) -> str:
        """Why this build of a version stays."""
        v = build.partition("-")[0]
        if v not in closed:
            return f"это сборка версии {v}, " + ("она открыта" if v in opened else "а закрыта ли она, не видно")
        if not ready[v]:
            return f"комплект версии {v} не упакован, а собирают его из такой сборки"
        if build in tags.get(v, ()):
            return "этот тег ушёл в комплект"
        if v not in tags:
            return f"какой тег ушёл в комплект версии {v}, не записано"
        if not signed:   # the user is asked about these
            return ""
        if build > max(tags[v]):
            return f"собран позже комплекта версии {v}"
        if id_ not in written.get(build, {}).values() or ref and written[build].get(ref) != id_:
            return "записи об этой сборке нет или в ней другой образ: прежний ли это кандидат, не видно"
        return ""

    for id_, repo, tag in listed:
        nameless, ref = repo == "<none>" or tag == "<none>", f"{repo}:{tag}"
        i = info.get(id_)
        if not i or id_ in used or ref in used or not nameless and tag in keep:
            continue
        label, proj = (labels("image", i).get(k, "") for k in ("dev-pipeline.image", COMPOSE))
        by_us, named = proj in main or bool(copies(main).fullmatch(proj)), not nameless and repo.rpartition("/")[2] in ours
        if label != number and (label or not (named or nameless and by_us)):
            continue
        build = tag if KIT_TAG.fullmatch(tag) else recorded.get(id_, "")
        why = f"собран проектом {proj}" if proj and not by_us else \
            "такого имени нет в compose-файлах проекта" if not nameless and not named else \
            wanted(build, "" if nameless else ref, id_, label == number) if build else \
            "владелец не подтверждён, а открыта ещё одна версия" if rivals else \
            "чей — не видно: у него нет ни имени, ни имени стенда" if nameless and not proj else ""
        size = f", {i.get('Size', 0) / 1e9:.1f} ГБ"
        name = (f"безымянный {id_[7:19]}" + (f" ({proj})" if proj else "") if nameless else ref) + size
        if label == number:
            put("image", id_ if nameless else ref, f"образ {name}", (None, why) if why else ("", ""), id=id_)
        elif not why:
            old[id_ if nameless else ref] = dict(id=id_, text=name, size=i.get("Size", 0))
    return old, {id_ for id_, _, _ in listed}


def lines(items: list[dict]) -> list[str]:
    """One line a thing; the test stand with its network and volumes together, and the databases of one server."""
    out: dict[tuple, list[dict]] = {}
    whole = {(i["stand"], i["why"]) for i in items if i.get("stand")}
    for i in items:
        lost = "не сохранено: " + "; ".join(i["lost"][:5]) + (f" и ещё {len(i['lost']) - 5}" if len(i["lost"]) > 5 else "") if i.get("lost") else ""
        stand = i.get("stand") or i.get("proj", "")
        many = ("stand", stand) if (stand, i["why"]) in whole else ("db", i["at"]) if i["kind"] == "db" else (i["kind"], i["key"])
        out.setdefault((*many, i["why"] or lost), []).append(i)
    said = []
    for (kind, key, why), some in out.items():
        n = lambda what: sum(i["kind"] == what for i in some)
        text = f"тестовый стенд {key} вместе с данными (контейнеров: {n('container')}, томов: {n('volume')})" if kind == "stand" else \
            f"временных баз в {key}: {len(some)} ({', '.join(i['name'] for i in some[:3])}{' …' if len(some) > 3 else ''})" if kind == "db" else some[0]["text"]
        said.append(text + (f" — {why}" if why else ""))
    return said


def old_ones(root: Path, old: dict[str, dict], answer: str) -> list[str]:
    """The images from before the label: shown once with a question, the user's answer kept on this machine. A yes is for the
    list that was shown, by id; a no — for good."""
    mark = (project_scope.common_dir(project_scope.repository(root) or root) or root / ".git") / "pipeline-work" / f"old-images-{project_scope.project_id(root)}.json"
    try:
        said = json.loads(mark.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        said = {}
    if answer == "remove":
        ways = {ref: "" if old.get(ref, {}).get("id") == id_ else "его уже нет или под этим именем другой" for ref, id_ in said.get("shown", {}).items()}
        ways = {ref: why or act(["docker", "rmi", "--no-prune", ref]) for ref, why in ways.items()}
        mark.unlink(missing_ok=True)
        bad = [f"{ref} ({why})" for ref, why in ways.items() if why]
        return [f"старых образов удалено: {len(ways) - len(bad)}" + (f"; не тронуты: {'; '.join(bad)}" if bad else "") if ways else
                "старые образы: списка ещё не показывали — сначала без --old-images"]
    if answer != "keep" and (not old or said.get("answer") == "keep"):
        return []
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text(json.dumps({"answer": "keep"} if answer == "keep" else {"shown": {ref: i["id"] for ref, i in old.items()}}, ensure_ascii=False), encoding="utf-8")
    if answer == "keep":
        return ["старые образы оставлены, больше о них не спрашиваю"]
    return [f"старых образов без подписи плагина: {len(old)}, до {sum(i['size'] for i in old.values()) / 1e9:.1f} ГБ — один вопрос пользователю "
            "(closing-cleanup.md → Old images); да — --old-images=remove, нет — --old-images=keep:" + "".join(f"\n    · {i['text']}" for i in old.values())]


def act(cmd: list[str], cwd: Path | None = None) -> str:
    """"" — done, else what the program said."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=cwd)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"не ответил ({type(e).__name__})"
    return "" if p.returncode == 0 else ((p.stderr.strip() or p.stdout.strip()).splitlines() or ["без объяснения"])[-1][-200:]


def take(item: dict) -> str:
    """Remove one thing, read once more right before: the list is a minute old. "" — it is gone, else why not."""
    kind, key, why = item["kind"], item["key"], ""
    if kind == "db":
        why = act(["docker", "exec", item["at"], "psql", "-U", item["user"], "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-c",
                   f'DROP DATABASE IF EXISTS "{item["name"]}"'])
        return "к ней ещё подключены" if re.search(r"other (?:session|user)", why) else why   # never WITH (FORCE)
    if kind == "tree":
        (_, why), lost = keeps(Path(key), item["row"], item["home"], worked_in())
        import worktree_saved
        return why or (f"не сохранено: {worktree_saved.shortly(lost)}" if lost else
                       act(["git", "worktree", "remove", "--force", key], item["home"]))   # --force: .pipeline-work/ and the builds
    if kind == "server":
        why = act([sys.executable, str(item["stop"]), key, "--stop"])
        for _ in range(20):
            if why or not any(str(f) == key for _, f, _, _ in servers(item["root"], "", [], set())):
                return why
            time.sleep(0.1)
        return "не остановился"
    if kind == "folder":
        files, dirs, _ = papers(Path(key), item["root"], item["version"], item["builds"])
        for p in files:
            try:
                os.chmod(p.parent, 0o700)   # a tool's cache may be read-only
                p.unlink()
            except FileNotFoundError:
                pass
            except OSError as e:
                why = f"{p}: {e.strerror}"
        for d in reversed(dirs):
            try:
                d.rmdir()   # what stays keeps its folder
            except OSError:
                pass
        return why
    silent: list[str] = []
    now = inspected(kind, [key], silent)
    if not now:
        return "docker не отвечает" if silent else ""
    if kind == "image":
        return act(["docker", "rmi", "--no-prune", key]) if now[0]["Id"] == item["id"] else "под этим именем уже другой образ"
    if kind == "container":
        return act(["docker", "rm", "-f", "-v", key]) if labels(kind, now[0]) == item["labels"] else "это уже другой контейнер"
    said = labels(kind, now[0])
    if not (os.path.isabs(said.get(PROJECT, "")) or item["proj"] and said.get(COMPOSE) == item["proj"]):
        return "метки уже другие"
    code, holders = run(["docker", "ps", "-aq", "--filter", f"{kind}={key}"])
    return "docker не отвечает" if code else "держит контейнер " + holders.split()[0] if holders.strip() else act(["docker", kind, "rm", key])


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    said = {a.partition("=")[0]: a.partition("=")[2] for a in sys.argv[1:] if a.startswith("--")}
    from subsessions import STAGES
    wrong = [a for a in said if a not in ("--new", "--close", "--remove", "--stage", "--version", "--old-images")]
    if wrong or args[1:] or said.get("--stage", "work") not in STAGES or said.get("--old-images", "keep") not in ("keep", "remove"):
        print(f"уборка: не понял «{(wrong + args[1:] + [a for a in sys.argv[1:] if a.startswith(('--stage', '--old'))])[0]}» — ничего не удалено; этапы: "
              f"{', '.join(STAGES)}", file=sys.stderr)
        sys.exit(2)
    close, remove = "--close" in said, "--remove" in said
    root = project_scope.resolve(args[0] if args else ".", "--new" in said)
    if close and remove and said.get("--version", "") not in under_way(root)[1]:   # what it takes does not come back
        print("уборка: ничего не удалено — " + (f"версия {said['--version']} ещё не закрыта (нет её итога, {PLANS}/{said['--version']}/summary.md)" if said.get("--version")
                                                 else "назовите закрытую версию: --version=…"), file=sys.stderr)
        sys.exit(2)
    ways = (root, said.get("--stage", ""), said.get("--version", ""), close)
    found, gone, failed = look(*ways), [], []
    if remove and found["own"]:
        for item in sorted(found["own"], key=lambda i: list(WORDS).index(i["kind"])):
            # the records in it say which images are the earlier builds: the next call needs them for the ones that did not go
            why = "сначала образы: они не удалились" if item["kind"] == "folder" and any(i["kind"] == "image" for i in failed) else take(item)
            (failed if why else gone).append(item | {"why": why})
        found = look(*ways)
        tried = {(i["kind"], i["key"]) for i in failed}
        found["own"] = failed + [i for i in found["own"] if (i["kind"], i["key"]) not in tried]
        found["shown"] = [i for i in found["shown"] if (i["kind"], i["key"]) not in tried]
    own, shown = lines(found["own"]), lines(found["shown"])
    for title, some in ((f"удалено: {len(gone)}", lines(gone)), ("показываю, не трогаю:", shown),
                        ("не удалилось:" if remove else "своё, удалит та же команда с ключом --remove:", own)):
        if some:
            print(title + "".join(f"\n  · {x}" for x in some))
    for word in found["words"] + (old_ones(root, found["old"], said.get("--old-images", "")) if close else []):
        print(f"⚠ {word}")

    kept: dict[str, list[str]] = {}
    for i in found["shown"]:
        if i["who"]:
            kept.setdefault(i["who"], []).append(i["name"])
    tail = "".join(f"; оставлено — {who}: {', '.join(n[:5])}" + (f" и ещё {len(n) - 5}" if len(n) > 5 else "") for who, n in kept.items())
    rest = len(lines([i for i in found["shown"] if not i["who"]]))
    tail += f"; показано и не тронуто: {rest}" if rest else ""
    if own:
        print(f"осталось: {len(own)} — " + ("не удалилось: " + "; ".join(own[:3]) if remove else "удалить: та же команда с ключом --remove") + tail)
        sys.exit(1)
    if found["unread"]:   # an unchecked docker is not a clean one
        print(f"не проверено, docker не отвечает: {', '.join(dict.fromkeys(found['unread']))}; worktree этапа не осталось{tail}")
        sys.exit(1 if (remove or close) and compose_files(root) else 0)
    print("стенды удалены: контейнеров, томов, worktree" + (f", временных баз и рабочих файлов версии {ways[2]} не осталось" if close and ways[2] else " и временных баз этапа не осталось")
          + (f"; основной стенд работает: {', '.join(found['stand'])}" if found["stand"] else "") + tail)


if __name__ == "__main__":
    main()
