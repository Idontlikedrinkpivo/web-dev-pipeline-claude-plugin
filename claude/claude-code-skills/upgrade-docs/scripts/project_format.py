"""Which of the plugin's format changes a project still lacks, and the project's stamp of the plugin version.

    python3 project_format.py hook  <project dir>        # the session-start line; prints nothing when the project is in line
    python3 project_format.py next  <project dir> [--kind docs|code] [--after <id>]
                                                         # only the next pending change (docs by default), with its
                                                         # place in the queue; --after <id>: the one after that id —
                                                         # how a change answered «позже» is passed over this time
    python3 project_format.py list  <project dir> [--kind docs|code]   # every pending change in full, of one kind
                                                         # or of both (--json for a machine; --count: the counts
                                                         # only, without the changes' text)
    python3 project_format.py check <project dir> <id>   # exit 0 when this change is no longer pending
    python3 project_format.py skip  <project dir> <id>   # the user declined it for good: never offered again
    python3 project_format.py plan  <project dir> <id> [<id> …]
                                                         # the user put these code changes into an iteration's plan, to be its
                                                         # first units: recorded, so that no later chat asks about them again
    python3 project_format.py stamp <project dir>        # record the installed version — only when nothing is pending
    python3 project_format.py migrate <project dir> [--dry]
                                                         # bring the plugin's own service files of the open version up to date
                                                         # and commit them apart, with no question; --dry only names them.
                                                         # The parent or the only session runs it, a nested one never
    python3 project_format.py born  <project dir>        # a new project's first document (brainstorm or srs-writer, when
                                                         # documentation/ did not exist at the stage's start): record the
                                                         # installed version at once, committed with that document — its
                                                         # stages produce today's formats, so the session-start check must
                                                         # not report them as missing; no-op when stamped
    python3 project_format.py set   <project dir> [--next [--after <id>] | --foreign]
                                                         # the document set (doc_set.py): which documents the code calls
                                                         # for, which are there; --next: only the next missing one;
                                                         # --foreign: the project's own files under documentation/

The changes are ../changes.json: each names the plugin version that brought it, its kind (`"kind": "code"` for the
project's code and settings, brought in by the upgrade-code skill; no kind — documents, the upgrade-docs skill), a
check that it applies to the project (`applies`) and a check that the project is still behind (`behind`). A check is one of
{"exists": path}, {"missing": path} (a path with * is a glob), {"grep": {"path": file or folder, "pattern": regex}} (text files under a
folder, multiline; a path with * is a glob of files read whatever their type — `*/Dockerfile`, `*/src/bootstrap/*`), {"all": [...]}, {"any": [...]}, {"not": check}; paths are relative to the project.
For a rule every part of the project holds to — {"lacks": {"paths": [files and globs], "pattern": regex}}: true while at least one of
these files has no match, so one part brought up does not hide the others; no such files — false. Optional: "where": regex — only the
files that match it are parts the rule is about; "except": regex — the files that match it are passed over; "beside": true — the
pattern may stand in any file of the same folder, "beside": "src" — in any of the nearest folder of that name above; "part": check — the file counts only when this check holds for its folder, written
{dir} in the check's paths and patterns (a .dockerignore works only in a folder some build takes as its context). node_modules, release, dist and hidden folders are not looked at. `list`, `next`
and `check` name the files left: «Не обновлены: …»; a `behind` that is one grep names the files it is found in: «Где: …»
(`not_updated` in --json, all of them). A rule about one file holding one line and not another is one pattern with \\A and
lookaheads: two checks on a folder may be answered by two different files.
For a script a project keeps a copy of — {"differs": {"path": the copy, "from": the plugin's file by its path from the skills folder,
"names": [NAME, …]}}: true while a line `NAME = "…"` of the copy says something else than the plugin's, or is not there; no copy, or
no such file in the plugin — false.
"always": true on a change — it is checked under any stamp, for its check follows what the plugin holds now and falls behind again
with a later version, when the stamp has long counted the change as done.
A change that got a new id keeps the former ones, and the id the Codex edition gave the same change, in "aliases": every command
takes them, a refusal recorded under one holds, and skip records them all.
The stamp is documentation/.dev-pipeline.json — {"plugin": "<version>", "by": "claude" or "codex" — whose version it is,
"by_version": the same version once more — it stays when an edition that does not know `by` changes "plugin",
"skipped": [ids], "accepted": [the code audit's kept deviations while the project has no architecture: {"id", "audit",
"rule", "where": [...], "reason", "date"}]} and other answers of the user, committed with the documents. "planned" is
{"<id>": version} of the code changes chosen for a plan — the iteration open at the choice, "" for the next one; `list`
and `next` mark them, `skip` and `stamp` take the record off. "id" is the project's own number (project_scope.project_id), written with the
stamp once a commit can give it. Changes up to the
stamped version count as done, but for the "always" ones; a project without a stamp is checked against all, and so is one whose stamp is the other
plugin's (stamped_version below). The refusals hold under any stamp.
`migrate` is not one of the changes: what it knows is in pipeline/scripts/older_files.py, and `hook` and where_am_i.py say when it
is due. Exit 1 — something waits, the line says for what.
Read-only except skip, plan, stamp, migrate and born. Standard library only. Adding a row: ../references/adding-a-change.md.
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "pipeline" / "scripts"))
import doc_set  # noqa: E402
import project_scope  # noqa: E402
CHANGES = HERE.parent / "changes.json"
STAMP = "documentation/.dev-pipeline.json"
TEXT = {".md", ".yaml", ".yml", ".json", ".txt", ".sql", ".dbml", ".html"}


def ver(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v))


OURS = "claude"   # "by" of our own stamp; the plugin for Codex has a copy of its own and writes its own name


def installed() -> str:
    """The installed version; "0" — no manifest found."""
    for d in [HERE, *HERE.parents]:
        for p in (d / ".claude-plugin" / "plugin.json", d / "plugin.json"):
            if p.is_file():
                try:
                    return json.loads(p.read_text(encoding="utf-8"))["version"]
                except (ValueError, KeyError):
                    pass
    return "0"


def stamp_of(root: Path, write: bool = False) -> dict:
    """The project's stamp, {} when there is none. A broken file reads as none, but is never written over: it holds
    the user's refusals and other answers. The keys used here come out in their own types whatever a hand left there:
    the session-start hook hides an error, so a crash would silence the line about the updates."""
    p = root / STAMP
    try:
        st = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st = None
    if isinstance(st, dict):
        for k in ("plugin", "by", "by_version"):
            if k in st:
                st[k] = "" if st[k] is None else str(st[k])
                if not st[k]:
                    del st[k]
        if "skipped" in st:
            v = st["skipped"]
            st["skipped"] = [str(x) for x in v] if isinstance(v, (list, dict)) else [v] if isinstance(v, str) and v else []
        if "planned" in st:
            v = st["planned"]
            v = v if isinstance(v, dict) else dict.fromkeys(v if isinstance(v, list) else [v] if isinstance(v, str) and v else [])
            st["planned"] = {str(k): str(x or "") for k, x in v.items()}
        return st
    if write and p.exists():
        sys.exit(f"{STAMP} испорчен и не прочитан, поэтому ничего не записано: в нём отказы и ответы пользователя. "
                 "Исправить файл (или вернуть прежний из git) и запустить снова.")
    return {}


def write_stamp(root: Path, st: dict) -> None:
    if not st.get("planned"):
        st.pop("planned", None)
    project_scope.mark_id(st, root)
    first = {k: st[k] for k in ("plugin", "by", "by_version") if k in st}
    (root / STAMP).parent.mkdir(parents=True, exist_ok=True)
    (root / STAMP).write_text(json.dumps({**first, **st}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def put_version(st: dict) -> None:
    st["by"], st["plugin"] = OURS, installed()
    st["by_version"] = st["plugin"]


def stamped_version(st: dict) -> str | None:
    """The stamp's version when it says something about this plugin's changes, else None.

    The two editions count their versions apart, so the other's number — newer or older — tells nothing here. A stamp
    without `by` is an old one of either: newer than the installed plugin it cannot be ours. Our own newer one is a plugin
    rolled back, and counts. An edition that does not know `by` changes the version and leaves our name beside it; from
    1.3.0 the two editions' numbers look alike, so ours is the one `by_version` repeats. A wrong guess here only means that
    the files are checked again."""
    v, now = st.get("plugin"), installed()
    if not ver(v or "") or st.get("by", OURS) != OURS:
        return None
    if now != "0" and ver(v) > ver(now) and ("by" not in st or ver(v)[:2] != ver(now)[:2]):
        return None
    if ver(v) >= (1, 3) and st.get("by_version") != v:
        return None
    return v


def grep(root: Path, path: str, pattern: str) -> bool:
    return next(matching(root, path, pattern), None) is not None


def matching(root: Path, path: str, pattern: str):
    """The files under `path` in which the pattern is found."""
    rx = re.compile(pattern, re.M)
    p = root / path
    if "*" in path:  # a glob names its files exactly (a Dockerfile, a source folder), so their type is not filtered
        files = [f for f in root.glob(path) if f.is_file()]
    else:
        files = [p] if p.is_file() else [f for f in p.rglob("*") if f.is_file() and f.suffix in TEXT] if p.is_dir() else []
    for f in files:
        try:
            if rx.search(f.read_text(encoding="utf-8", errors="replace")):
                yield f
        except OSError:
            continue


def present(root: Path, path: str) -> bool:
    return any(root.glob(path)) if "*" in path else (root / path).exists()


NOT_PARTS = {"node_modules", "release", "dist"}  # other people's code and what a build made


def read(p: Path) -> str | None:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def for_folder(c: object, folder: str, key: str = "") -> object:
    """The check with {dir} replaced by the folder, taken literally in a pattern and in a glob."""
    if isinstance(c, dict):
        return {k: for_folder(v, folder, k) for k, v in c.items()}
    if isinstance(c, list):
        return [for_folder(x, folder, key) for x in c]
    if not isinstance(c, str):
        return c
    return c.replace("{dir}", re.escape(folder) if key == "pattern" else glob.escape(folder) if "*" in c else folder)


def lacking(root: Path, rule: dict) -> list[str]:
    """The files of a `lacks` check that have no match, relative to the project."""
    has, where, but = (re.compile(rule[k], re.M) if k in rule else None for k in ("pattern", "where", "except"))
    out = set()
    for f in {f for path in rule["paths"] for f in root.glob(path) if f.is_file()}:
        rel = f.relative_to(root)
        if any(d in NOT_PARTS or d.startswith(".") for d in rel.parts[:-1]):
            continue
        text = read(f)
        if text is None or (where and not where.search(text)) or (but and but.search(text)):
            continue
        if "part" in rule and not holds(root, for_folder(rule["part"], rel.parent.as_posix())):
            continue
        near = [text]
        if top := next((d for d in f.parents if d.name == rule.get("beside")), None):
            near = [read(x) or "" for x in top.rglob("*" + f.suffix) if x.is_file()]
        elif rule.get("beside"):
            near = [read(x) or "" for x in f.parent.iterdir() if x.is_file()]
        if not any(has.search(t) for t in near):
            out.add(rel.as_posix())
    return sorted(out)


def lagging(root: Path, c: dict) -> list[str]:
    """The files that keep the check `behind` true, as far as its `lacks` parts name them."""
    if "lacks" in c:
        return lacking(root, c["lacks"])
    if "any" in c or ("all" in c and holds(root, c)):
        return sorted({f for x in c.get("any", c.get("all")) for f in lagging(root, x)})
    return []


SHOWN = 5  # the files a line names before «и ещё N»


def found(root: Path, c: dict) -> list[str]:
    """The files a `behind` that is one grep is true in, relative to the project."""
    if "grep" not in c:
        return []
    return sorted(f.relative_to(root).as_posix() for f in matching(root, c["grep"]["path"], c["grep"]["pattern"]))


def left(root: Path, c: dict, indent: str = "") -> str:
    """The line that names what is still behind: the parts of a `lacks`, the files of a grep; "" when the check names none."""
    files, where = lagging(root, c["behind"]), found(root, c["behind"])
    if files:
        return f"\n{indent}Не обновлены: {', '.join(files)}"
    more = f" и ещё {len(where) - SHOWN}" if len(where) > SHOWN else ""
    return f"\n{indent}Где: {', '.join(where[:SHOWN])}{more}" if where else ""


def differs(root: Path, rule: dict) -> bool:
    """Whether the project's copy of a plugin's script names other values than the plugin's own file."""
    copy, own = read(root / rule["path"]), read(HERE.parents[1] / rule["from"])
    if copy is None or own is None:
        return False
    said = lambda text: [re.findall(rf"^{re.escape(name)}\s*=\s*[\"']([^\"'\n]*)", text, re.M)[:1] for name in rule["names"]]
    return said(copy) != said(own)


def holds(root: Path, c: dict) -> bool:
    if "lacks" in c:
        return bool(lacking(root, c["lacks"]))
    if "differs" in c:
        return differs(root, c["differs"])
    if "exists" in c:
        return present(root, c["exists"])
    if "missing" in c:
        return not present(root, c["missing"])
    if "grep" in c:
        return grep(root, c["grep"]["path"], c["grep"]["pattern"])
    if "all" in c:
        return all(holds(root, x) for x in c["all"])
    if "any" in c:
        return any(holds(root, x) for x in c["any"])
    if "not" in c:
        return not holds(root, c["not"])
    raise ValueError(f"unknown check {c}")


SKILL = {"docs": "dev-pipeline:upgrade-docs", "code": "dev-pipeline:upgrade-code"}
WHAT = {"docs": "documents", "code": "code and project settings"}


def kind(c: dict) -> str:
    return c.get("kind", "docs")


def names(c: dict) -> set:
    return {c["id"], *c.get("aliases", [])}


def all_changes() -> list[dict]:
    return json.loads(CHANGES.read_text(encoding="utf-8"))


def pending(root: Path, only: str | None = None) -> list[dict]:
    st = stamp_of(root)
    since, skipped = ver(stamped_version(st) or "0"), doc_set.refusals(st.get("skipped", []))
    return [c for c in all_changes() if (c.get("always") or ver(c["version"]) > since) and not names(c) & skipped
            and (only is None or kind(c) == only) and holds(root, c["applies"]) and holds(root, c["behind"])]


def planned(root: Path) -> dict:
    """{id: version} of the changes the user chose for a plan ("" — the next version), under today's ids."""
    said = stamp_of(root).get("planned", {})
    return {c["id"]: said[n] for c in all_changes() for n in names(c) & set(said)}


def mark(chosen: dict, c: dict) -> str:
    """The line that says the user has already answered about this change."""
    if c["id"] not in chosen:
        return ""
    v = chosen[c["id"]]
    return f"\n  Решение пользователя: в план — выбрано, для {'версии ' + v if v else 'следующей версии'}"


def older():
    """The script that knows the former look of the service files; imported only where it is asked."""
    import older_files
    return older_files


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, root = sys.argv[1], Path(sys.argv[2]).resolve()
    if cmd == "hook":
        if not (root / "documentation").is_dir():
            return
        if late := older().line(root, older().open_version(root)):
            print(f"dev-pipeline: {late}. The session-start hook only reports it.")
        todo = pending(root)
        if not todo:
            return
        st = stamp_of(root)
        head = (f"this project was brought in line with {st['plugin']}." if stamped_version(st) else
                f"the project's stamp {st['plugin']} is not this plugin's number, so the files themselves were checked."
                if st.get("plugin") else "this project has no stamp of the plugin version.")
        print(f"The dev-pipeline plugin is {installed()}; {head} {len(todo)} change(s) of the plugin's formats are not in the project yet.")
        chosen = planned(root)
        waiting = [c for c in todo if c["id"] not in chosen]
        groups = [k for k in SKILL if any(kind(c) == k for c in waiting)]
        for k in groups:
            print(f"{WHAT[k].capitalize()} — the {SKILL[k]} skill: "
                  + "; ".join(f"«{c['title']}» ({c['version']})" for c in waiting if kind(c) == k) + ".")
        if len(waiting) < len(todo):
            print("The user has already chosen these for an iteration's plan, do not offer them again: "
                  + "; ".join(f"«{c['title']}»" for c in todo if c["id"] in chosen) + ".")
        if groups:
            print("Tell the user in one or two plain sentences and offer "
                  + " and ".join(f"the {SKILL[k]} skill for the {WHAT[k]}" for k in groups)
                  + "; change nothing without their answer.")
        return
    if cmd == "next":
        only = sys.argv[sys.argv.index("--kind") + 1] if "--kind" in sys.argv else "docs"
        if only not in SKILL:
            sys.exit(f"--kind is docs or code, not {only}")
        todo = pending(root, only)
        order = [c["id"] for c in all_changes()]
        after = sys.argv[sys.argv.index("--after") + 1] if "--after" in sys.argv else None
        after = next((c["id"] for c in all_changes() if after in names(c)), after)
        rest = [c for c in todo if after is None or after not in order or order.index(c["id"]) > order.index(after)]
        if not rest:
            print(f"nothing pending of kind {only}" + (f" after {after}" if after and todo else ""))
            return
        c = rest[0]
        print(f"change {todo.index(c) + 1} of {len(todo)} pending ({only})")
        print(f"[{c['id']}] {c['title']} — {c['version']}{mark(planned(root), c)}\n  Что: {c['what']}\n  Чем исправить: {c['fix']}{left(root, c, '  ')}")
        return
    if cmd == "list":
        only = sys.argv[sys.argv.index("--kind") + 1] if "--kind" in sys.argv else None
        if only not in (None, *SKILL):
            sys.exit(f"--kind is docs or code, not {only}")
        todo, chosen = pending(root, only), planned(root)
        if "--json" in sys.argv:
            print(json.dumps([{**c, "not_updated": lagging(root, c["behind"]) or found(root, c["behind"]),
                               **({"planned": chosen[c["id"]]} if c["id"] in chosen else {})} for c in todo], ensure_ascii=False, indent=1))
            return
        st = stamp_of(root)
        foreign = " (not this plugin's number, not counted)" if st.get("plugin") and not stamped_version(st) else ""
        print(f"plugin {installed()}; project stamp {st.get('plugin', 'none')}{foreign}; skipped {st.get('skipped', [])}")
        if not todo:
            print("nothing pending" + (f" of kind {only}" if only else ""))
        elif "--count" in sys.argv:
            print(f"{len(todo)} pending" + (f" of kind {only}" if only else ""))
        rest = [c for c in pending(root) if only and kind(c) != only]
        if rest:
            print(f"also pending, for the {SKILL[kind(rest[0])]} skill: " + ", ".join(c["id"] for c in rest))
        for c in ([] if "--count" in sys.argv else todo):
            print(f"\n[{c['id']}] {c['title']} — {c['version']}{mark(chosen, c)}\n  Что: {c['what']}\n  Чем исправить: {c['fix']}{left(root, c, '  ')}")
        return
    if cmd == "check":
        cid = sys.argv[3]
        c = next((c for c in all_changes() if cid in names(c)), None)
        if c is None:
            sys.exit(f"no change {cid}")
        behind = holds(root, c["applies"]) and holds(root, c["behind"])
        print("still behind" + left(root, c) if behind else "done")
        sys.exit(1 if behind else 0)
    if cmd == "migrate":
        version = older().open_version(root)
        if not version:
            print("Открытой версии в этой папке нет: приводить нечего. Версия на другой ветке — сначала перейти на неё (open_iteration.py)")
            return
        code, lines = older().migrate(root, version, installed(), "--dry" in sys.argv)
        print("\n".join(lines))
        sys.exit(code)
    if cmd == "born":
        st = stamp_of(root, write=True)
        if "plugin" in st:
            print(f"{STAMP}: already stamped — left as it is")
            return
        put_version(st)
        write_stamp(root, st)  # a file the code audit started (its `accepted` list) keeps its keys
        print(f"{STAMP}: born at {installed()}")
        return
    if cmd == "set":
        skipped = set(stamp_of(root).get("skipped", []))
        if "--foreign" in sys.argv:
            own = doc_set.foreign(root)
            print("\n".join(own) if own else "no files of the project's own under documentation/")
            return
        rows = doc_set.state(root, skipped)
        missing = [r for r in rows if r[2] in ("нет", "неполный")]
        if "--next" in sys.argv:
            after = sys.argv[sys.argv.index("--after") + 1] if "--after" in sys.argv else None
            ids = [r[0] for r in rows]
            rest = [r for r in missing if after is None or after not in ids or ids.index(r[0]) > ids.index(after)]
            if not rest:
                print("nothing missing in the set" + (f" after {after}" if after and missing else ""))
                return
            did, title, status, why, how = rest[0]
            needed = [r[0] for r in rows if r[2] != "не нужен"]  # a stable count: written ones stay in it
            print(f"document {needed.index(did) + 1} of {len(needed)} in the set; missing now: {len(missing)}")
            print(f"[{did}] {title} — {status}\n  Нужен, потому что: {why}\n  Как создать: {how}")
            return
        sig = doc_set.signals(root)
        print("code shows: " + (", ".join(k for k, v in sig.items() if v) or "nothing"))
        for did, title, status, why, how in rows:
            print(f"[{did}] {title}: {status}" + (f" — {why}" if status in ("нет", "неполный") else ""))
        own = doc_set.foreign(root)
        print(f"missing: {len(missing)}; the project's own files under documentation/: {len(own)}")
        return
    if cmd == "plan":
        st = stamp_of(root, write=True)
        todo, said, chosen = pending(root), sys.argv[3:], []
        if not said:
            sys.exit("не названо ни одного изменения — в план ничего не записано. Обозначения печатают list и next")
        for cid in said:
            c = next((c for c in todo if cid in names(c)), None)
            if c is None:
                sys.exit((f"изменение «{cid}» этому проекту сейчас не нужно: сделано, отклонено или не про него"
                          if any(cid in names(x) for x in all_changes()) else
                          f"такого изменения нет: «{cid}» (обозначения печатают list и next)") + " — в план ничего не записано")
            if kind(c) != "code":
                sys.exit(f"«{cid}» меняет документы, а не код: в план оно не идёт, его делает upgrade-docs — в план ничего не записано")
            chosen.append(c["id"])
        from project_memory import current  # the open iteration is told the same way everywhere
        version = current(root) or ""
        behind = {c["id"] for c in todo}  # a record of a change since made is dropped, or it would answer for a later lag
        st["planned"] = {**{i: v for i, v in planned(root).items() if i in behind}, **dict.fromkeys(chosen, version)}
        write_stamp(root, st)
        print(f"{STAMP}: в план — {', '.join(chosen)}, для {'версии ' + version if version else 'следующей версии'}")
        return
    if cmd in ("skip", "stamp"):
        st = stamp_of(root, write=True)
        if cmd == "skip":  # every id of the change: the other edition's plugin knows it by its own
            cid = sys.argv[3] if len(sys.argv) > 3 else ""
            known = next((names(c) for c in all_changes() if cid in names(c)), {cid} & {d[0] for d in doc_set.SET})
            if not known:
                sys.exit(f"такого изменения или документа нет: «{cid}» — отказ не записан. Обозначения печатают list, next и set")
            st["skipped"] = sorted(doc_set.refusals(set(st.get("skipped", [])) | known))
            st["planned"] = {i: v for i, v in st.get("planned", {}).items() if i not in st["skipped"]}
        else:
            todo = pending(root)
            if todo:
                print("not stamped — pending: " + ", ".join(f"{c['id']} ({SKILL[kind(c)]})" for c in todo))
                sys.exit(1)
            put_version(st)
            st.pop("planned", None)
        write_stamp(root, st)
        print(f"{STAMP}: {json.dumps(st, ensure_ascii=False)}")
        return
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
