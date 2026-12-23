#!/usr/bin/env python3
"""Which live checks of the plugin a session could have answered — for the reviewers of `reflect`.

usage: session_checks.py <project-dir> <out-dir> [--since YYYY-MM-DD[THH:MM]] [--also <old-project-dir> ...]

A live check is something only real work shows. The plugin's author keeps their list, and a release of the plugin lays the open ones
into ~/.claude/dev-pipeline-feedback/live-checks.json: {"release", "checks": [{"id", "what", "files", "since"}]}. Nobody
else has that file, and without it there is one line and nothing to do.

For each session that `sessions.py list` would name, <out-dir>/checks-<first 8 of its id>.md gets the checks whose skill, agent or
hook worked in it, on a plugin no older than the check's «since»; with the versions the session ran on and where its
transcript lies. An installed plugin has its number in the path. One that runs straight from its repository — the author's — has
none: there the number is the release that stood in the folder at that moment, by the history of plugin.json.
No such check — no file. The last line counts the checks over all the sessions, each once.
It reads no meaning: whether the moment came, and how it went, is the reviewer's to say.
"""
from __future__ import annotations
import json, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sessions import in_window, reports  # noqa: E402

LIST = "live-checks.json"
OWN = Path(__file__).resolve().parents[2]   # the plugin this script belongs to
# only the plugin of Claude Code: the plugin for Codex keeps numbers of its own in ~/.codex/plugins/cache/
PLACE = re.compile(r"(?<!\.codex/)plugins/cache/[^/\"\s]+/dev-pipeline/(\d+\.\d+\.\d+)(?:/([\w.-]+))?")
CALLED = re.compile(r"<command-name>/?dev-pipeline:([a-z0-9-]+)")


def key(v: str) -> tuple:
    return tuple(int(x) for x in v.split("."))


def releases(plugin: Path) -> list[tuple[str, str]]:
    """[(moment in UTC, version that stood in the folder from then on)], the oldest first; [] outside a repository."""
    try:
        said = subprocess.run(["git", "-C", str(plugin), "log", "--format=@%ct", "-p", "-U0", "--", ".claude-plugin/plugin.json"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    out, at = [], ""
    for line in said.splitlines():
        if re.fullmatch(r"@\d+", line):
            at = datetime.fromtimestamp(int(line[1:]), timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        elif m := re.match(r'\+\s*"version":\s*"(\d+\.\d+\.\d+)"', line):
            out.append((at, m[1]))
    return sorted(out, key=lambda x: (x[0], key(x[1])))


def used(path: Path, since: str | None, history: list[tuple[str, str]]) -> tuple[set[str], dict[str, str]]:
    """(skills and agents that worked, {plugin version: when first seen}). The agents' logs count: the stack skills
    are read by executors, not by the session. A path only quoted by the person is no work, so their text is not read."""
    names: set[str] = set()
    versions: dict[str, str] = {}
    own = re.compile(re.escape(str(OWN)) + r"/([\w.-]+)")

    def ran(version: str, at: str) -> None:
        if at and at < versions.get(version, "9"):
            versions[version] = at

    for log in [path, *sorted((path.parent / path.stem / "subagents").rglob("*.jsonl"))]:
        for line in open(log, encoding="utf-8", errors="ignore"):
            if "dev-pipeline" not in line and str(OWN) not in line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            at = str(d.get("timestamp") or "")
            if not isinstance(d, dict) or (since and at and at < since):
                continue
            message = d.get("message")
            content = message.get("content") if isinstance(message, dict) else ""
            said = []
            if d.get("attributionPlugin") == "dev-pipeline" and ":" in str(d.get("attributionSkill")):
                names.add(d["attributionSkill"].split(":", 1)[1])
            for b in content if isinstance(content, list) else [{"type": "text", "text": content}]:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "tool_use":
                    inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                    for x in (inp.get("skill") if b.get("name") == "Skill" else "", inp.get("subagent_type") if b.get("name") == "Agent" else ""):
                        if str(x or "").startswith("dev-pipeline:"):
                            names.add(str(x).split(":", 1)[1])
                    said += [x for x in inp.values() if isinstance(x, str)]
                elif b.get("type") == "text" and d.get("type") == "user":
                    text = str(b.get("text") or "")
                    names.update(CALLED.findall(text))
                    if text.startswith("Base directory for this skill:"):
                        said.append(text.partition("\n")[0])
            text = "\n".join(said)
            for v, skill in PLACE.findall(text):
                if skill:
                    names.add(skill)
                ran(v, at)
            if here := own.findall(text):
                names.update(here)
                if at and (stood := [v for t, v in history if t <= at]):
                    ran(stood[-1], at)
    return names, versions


def fits(check: dict, names: set[str], versions: dict[str, str]) -> bool:
    if versions and key(max(versions, key=key)) < key(check["since"]):
        return False
    for f in check["files"]:
        top, _, rest = f.partition("/")
        if top == "hooks" or top in names or (top == "_agents" and rest.removesuffix(".md") in names):
            return True
    return False


def page(path: Path, checks: list[dict], versions: dict[str, str]) -> str:
    ran = ", ".join(f"{v} с {at[:16].replace('T', ' ')} UTC" for v, at in sorted(versions.items(), key=lambda x: x[1]))
    agents = path.parent / path.stem / "subagents"
    return "\n".join([
        f"# Живые проверки для сессии {path.stem[:8]}", "",
        f"Переписка целиком: {path}" + (f" · агенты: {agents}/" if agents.is_dir() else ""),
        f"Плагин в этой сессии: {ran or 'версия не видна — «прошло» не ставить'}", "",
        *(f"- `{c['id']}` · с {c['since']} · {c['what']}" for c in checks), ""])


def main(argv: list[str]) -> int:
    since = dict(zip(argv, argv[1:])).get("--since")
    if len(argv) < 2 or argv[0].startswith("-") or ("--since" in argv and not since):
        print(__doc__)
        return 2
    source = reports() / LIST
    if not source.is_file():
        print("живые проверки: списка на этом компьютере нет — раздел в отчёт не нужен")
        return 0
    try:
        checks = json.loads(source.read_text(encoding="utf-8"))["checks"]
        for c in checks:
            key(c["since"]), c["id"], c["what"], c["files"][0]
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as e:
        print(f"живые проверки: {source} не читается ({type(e).__name__} {e}) — скажите об этом в отчёте, раздел не писать")
        return 1
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    met: set[str] = set()
    history = releases(OWN)
    for path, _, _, _, longer in in_window(argv[0], since, [argv[i + 1] for i, x in enumerate(argv[:-1]) if x == "--also"]):
        if longer:
            continue
        names, versions = used(path, since, history)
        mine = [c for c in checks if fits(c, names, versions)] if names else []
        if not mine:
            print(f"{path.stem[:8]}: подходящих проверок нет")
            continue
        page_at = out / f"checks-{path.stem[:8]}.md"
        page_at.write_text(page(path, mine, versions), encoding="utf-8")
        met |= {c["id"] for c in mine}
        print(f"{path.stem[:8]}: {len(mine)} · {page_at}")
    print(f"подходило к этим сессиям: {len(met)} из {len(checks)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
