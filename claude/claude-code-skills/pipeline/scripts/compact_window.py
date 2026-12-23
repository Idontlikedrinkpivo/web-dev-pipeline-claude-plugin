#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The auto-compact window of this project: how full the context gets before Claude Code compacts the session.

    python3 compact_window.py [--project <dir>]              # is there anything to ask the user about
    python3 compact_window.py --set [<tokens>] [--project …] # after the user's yes: write the window
    python3 compact_window.py --no [--project …]             # after the user's no: remember it

One line per run. Exit 0 — nothing to ask, or written; 2 — ask the user (references/context.md → Compaction → The
window); 1 — refused, the line says why. <tokens> is `context_limit` of documentation/.dev-pipeline.json when absent
(300000 without it).

--set adds the one key `autoCompactWindow` to `.claude/settings.local.json` in the repository's main folder — the file
Claude Code reads for every worktree — and leaves every other byte as it was. It refuses, and changes nothing: a file
that cannot be read, another window already there, the environment variable that would win over the file, and the home
folder: ~/.claude is the user's own, for all projects.
The refusal of --no is a file in the clone's .git: the window is a matter of this computer, and
documentation/.dev-pipeline.json goes to everyone else through git.
`window()` is read by hooks/compact-hold.py. Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import project_scope  # noqa: E402

KEY, LOCAL = "autoCompactWindow", ".claude/settings.local.json"
DEFAULT_LIMIT, HEADROOM = 300_000, 150_000   # HEADROOM: hooks/compact-hold.py holds a compaction that far past the limit
LEAST, WHOLE = 100_000, 1_000_000            # the smallest window the host takes; the largest — no early compaction
REFUSED = "dev-pipeline-compact-window"


def context_limit(project: Path) -> int:
    try:
        n = int(json.loads((project / "documentation/.dev-pipeline.json").read_text(encoding="utf-8")).get("context_limit") or 0)
        return n if n > 0 else DEFAULT_LIMIT
    except Exception:
        return DEFAULT_LIMIT


def git(project: Path, *args: str) -> str:
    try:
        r = subprocess.run(["git", *args], cwd=project, capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def main_folder(project: Path) -> tuple[Path | None, Path | None]:
    """(the repository's main folder, its .git) — the same for every worktree; (None, None) outside git."""
    common = git(project, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return (Path(common).parent, Path(common)) if common and Path(common).name == ".git" else (None, None)


def user_folder() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def tokens(value: object) -> int:
    """A window as the host reads it: a number, «200k», «1M»; 0 — not a size («auto» included)."""
    if isinstance(value, bool):
        return 0
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([kKmM]?)\s*", str(value))
    return int(float(m.group(1)) * {"": 1, "k": 1000, "m": 1_000_000}[m.group(2).lower()]) if m else 0


def in_file(path: Path, model: str = "") -> int:
    """The window a settings file gives: the model's own (saved by /autocompact; no model named — the smallest) before the
    common one."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        per = data.get("modelSettings") if isinstance(data.get("modelSettings"), dict) else {}
        own = [tokens(v.get(KEY)) for k, v in per.items() if isinstance(v, dict) and (not model or model.startswith(k))]
        return min((n for n in own if n), default=0) or tokens(data.get(KEY))
    except Exception:
        return 0


def window(project: Path, model: str = "") -> tuple[int, str]:
    """(the window set for this project, where) by the host's precedence; (0, "") — set nowhere, the host's default."""
    n = tokens(os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW") or 0)
    if n:
        return max(n, LEAST), "переменная окружения CLAUDE_CODE_AUTO_COMPACT_WINDOW"
    main, _ = main_folder(project)
    for path, name in ((main and main / LOCAL, LOCAL), (project / LOCAL, LOCAL),
                       (project / ".claude/settings.json", ".claude/settings.json"),
                       (user_folder() / "settings.json", "ваши общие настройки для всех проектов")):
        n = in_file(path, model) if path else 0
        if n:
            return n, name
    return 0, ""


def k(n: int) -> str:
    return f"{n // 1000} тыс." if n >= 1000 else str(n)


def chosen(path: Path) -> str | None:
    """The value of the key as the project's own file has it, the common one or a model's; None — the key is not there."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        per = data.get("modelSettings") if isinstance(data.get("modelSettings"), dict) else {}
        said = [x[KEY] for x in (data, *per.values()) if isinstance(x, dict) and KEY in x]
    except Exception:
        return None
    return json.dumps(said[0], ensure_ascii=False) if said else None


def show(project: Path, common: Path | None) -> int:
    n, where = window(project)
    if n and n < WHOLE:
        print(f"порог сжатия переписки — {k(n)} токенов ({where}); спрашивать не нужно")
        return 0
    if common and (common / REFUSED).is_file():
        print("порог сжатия переписки не задан: от него уже отказались; спрашивать не нужно")
        return 0
    main, _ = main_folder(project)
    said = chosen(main / LOCAL) if main else None
    if said is not None:   # «auto» or the whole window, written there by hand: --set would refuse to change it
        print(f"порог сжатия переписки выбран в {LOCAL}: {said} — сжатие в самом конце; спрашивать не нужно")
        return 0
    limit = context_limit(project)
    print(f"порог сжатия переписки не задан{f' ({where}: {k(n)} — сжатие в самом конце)' if n else ''} — спросить: "
          f"порог {k(limit)}, ждать конца задачи до {k(limit + HEADROOM)}")
    return 2


def add_key(text: str, n: int) -> str:
    """The settings text with the key put first; everything after the opening brace stays byte for byte."""
    head, rest = text[:text.index("{") + 1], text[text.index("{") + 1:]
    gap = rest[:len(rest) - len(rest.lstrip())]
    if rest.lstrip().startswith("}"):
        return f'{head}\n  "{KEY}": {n}\n{rest.lstrip()}'
    return f'{head}{gap}"{KEY}": {n},{gap or " "}{rest.lstrip()}'


def write(project: Path, main: Path | None, common: Path | None, n: int) -> str:
    """Why it was refused, or "" when written."""
    home = Path.home().resolve()
    if main is None or common is None:
        return "здесь нет репозитория git — запустите из папки проекта"
    path = (main / LOCAL).resolve()
    if home in (main.resolve(), project.resolve()) or path.parent in (home / ".claude", user_folder().resolve()):
        return "это домашняя папка: её настройки общие для всех проектов, их меняете только вы"
    env = os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW")
    if env:
        return f"порог уже задаёт переменная окружения CLAUDE_CODE_AUTO_COMPACT_WINDOW={env}, она сильнее файла"
    old = "{}\n"
    if path.exists():
        try:
            old = path.read_bytes().decode("utf-8")
            data = json.loads(old)
            if not isinstance(data, dict):
                return f"в файле {path} не набор настроек — исправьте его и повторите"
        except (OSError, ValueError) as e:
            line = getattr(e, "lineno", 0)
            return f"файл {path} не читается{f' (ошибка в строке {line})' if line else ''} — исправьте его и повторите"
        per = data.get("modelSettings") if isinstance(data.get("modelSettings"), dict) else {}
        own = {m: v[KEY] for m, v in per.items() if isinstance(v, dict) and KEY in v}
        if KEY in data and data[KEY] != n:
            return f"в {path} уже стоит другое значение: {KEY} = {json.dumps(data[KEY])}"
        if any(v != n for v in own.values()):
            return f"в {path} уже стоит другое значение для модели: " + ", ".join(f"{m} = {json.dumps(v)}" for m, v in own.items())
        if KEY in data:
            return ""
        want = {**data, KEY: n}
    else:
        want = {KEY: n}
    new = add_key(old, n)
    if json.loads(new) != want:
        return f"файл {path} записан необычно — добавьте в него строку \"{KEY}\": {n} сами"
    try:
        path.parent.mkdir(exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".settings-")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(new.encode("utf-8"))
            if path.exists():
                shutil.copymode(path, tmp)
            else:
                os.chmod(tmp, 0o644)
            os.replace(tmp, path)
        except OSError:
            os.unlink(tmp)
            raise
        # the host keeps the file out of git only when it made the file itself
        if not git(main, "ls-files", LOCAL) and not git(main, "check-ignore", LOCAL):
            (common / "info").mkdir(exist_ok=True)
            with open(common / "info/exclude", "a", encoding="utf-8") as f:
                f.write(f"\n{LOCAL}\n")
    except OSError as e:
        return f"не записалось: {e}"
    return ""


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--new"]
    project = Path.cwd()
    if "--project" in args:
        i = args.index("--project")
        if i + 1 >= len(args) or not Path(args[i + 1]).is_dir():
            print("отказ: после --project нужна папка проекта")
            return 1
        project = Path(args[i + 1]).resolve()
        del args[i:i + 2]
    project = project_scope.resolve(project, "--new" in sys.argv[1:])   # its context_limit; the window itself is one for the whole repository
    folder, common = main_folder(project)
    if not args:
        return show(project, common)
    if args[0] == "--no" and len(args) == 1:
        if common is None:
            print("отказ: здесь нет репозитория git — запустите из папки проекта")
            return 1
        try:
            (common / REFUSED).write_text(f"{context_limit(project)}\n", encoding="utf-8")
        except OSError as e:
            print(f"отказ: ответ не записался: {e}")
            return 1
        print("отказ от порога записан для этого компьютера; больше не спрашивать")
        return 0
    if args[0] == "--set" and len(args) < 3:
        n = tokens(args[1]) if len(args) == 2 else context_limit(project)
        if not LEAST <= n <= WHOLE:
            print(f"отказ: порог — от {k(LEAST)} до {k(WHOLE)} токенов, получено «{args[1] if len(args) == 2 else n}»")
            return 1
        why = write(project, folder, common, n)
        if why:
            print(f"отказ: {why}; ничего не изменено")
            return 1
        if (common / REFUSED).is_file():
            (common / REFUSED).unlink()
        print(f"порог {k(n)} токенов стоит в {LOCAL} проекта; остальные настройки не тронуты")
        return 0
    print("отказ: понимаю только --set [<токенов>], --no и --project <папка>")
    return 1


if __name__ == "__main__":
    sys.exit(main())
