"""What an earlier plugin left in the project's service files, and how it becomes today's. Nothing else in the plugin knows the
former look: a rule «before version …» in a skill is a step here instead (claude/tools/check_plugin.py refuses such a rule).

    python3 project_format.py migrate <project dir> [--dry]     # upgrade-docs/scripts: the command that runs it

Service files are the plugin's own notes: the answers in documentation/.dev-pipeline.json and the files of the open version's
folder. Documents, code and mockups are not touched: those are asked about (upgrade-docs, upgrade-code). What is brought up to date:

- the order of the stages, before 1.2.322: the stands were built in the release stage and CI came last. The open version gets its
  "chain" line, and a refusal written by its number gets the stage's word: 15 was the kit, and the stands too while there are none.
  What is done is read from the files (where_am_i.py), never from a number;
- the audit's resume note, before 1.2.323: resume.md → resume-audit.md;
- the page of the mutation run, before 1.2.310: the heading «Выжившие и эквивалентные» → «Тесты по мутантам»;
- the list of nested sessions (this machine's, not in git): rows of a stage's parts, before 1.2.256; the state «передан», before
  1.2.293; the numbers in the titles of the rows nobody has opened yet. An opened one keeps its title: the session is called so.

What git holds is committed by its own paths, in one commit apart, on the version's own branch only; what git ignores is written with
no commit. held() names what makes it wait: another branch (main is never written to), uncommitted work of others, an answers file
nobody can read, the same step already made on another computer and not taken from the server. The list of
sessions waits for nothing. A second run finds nothing to change. The stamp ("plugin", "by") and the answers of the project's
other versions stay as they are, and so does what the plugin for Codex keeps for itself.
A version already closed is left as it was: closed_before() tells close_iteration.py not to ask today's records of it.
Standard library only.
"""
from __future__ import annotations

import contextlib
import json
import re
import subprocess
from pathlib import Path

import project_scope
import where_am_i as w

CHAIN = "стенды и CI сразу после каркаса"   # the value of "chain"
WORDS = {1: "бизнес-требования", 2: "SRS", 3: "схема БД", 4: "API", 5: "архитектура", 6: "каркас", 7: "макеты", 8: "ТЗ на экраны",
         9: "тест-кейсы", 10: "сверка документов", 11: "план", 12: "разработка", 13: "UI-тесты", 14: "аудит", w.KIT: "комплект",
         16: "эксплуатация", w.CI: "CI", w.STANDS: "стенды"}
AUDIT_NOTE = re.compile(r"#[^\n—]*—\s*(?:аудит|безопасност)", re.I)   # the stage right after the dash: «исправления аудита» is the run's
SURVIVORS = re.compile(r"^## Выжившие и эквивалентные[ \t]*(?=\r?$)", re.M)
PART = " · часть "


def marked(root: Path, version: str) -> bool:
    """The version says by which order it goes: its line is here or on its own branch."""
    doc = root / "documentation"
    return any(w.answer(doc, "chain", version, ref) == CHAIN.lower()
               for ref in ("", f"refs/heads/iteration/{version}", f"refs/remotes/origin/iteration/{version}"))


def here(root: Path, version: str) -> bool:
    """The line is in the very file whose answers are read: a number written beside it is today's, in a file without it — the former."""
    return w.answer(root / "documentation", "chain", version) == CHAIN.lower()


def sealed(root: Path, version: str) -> bool:
    """The version is out: its tag, the mark of a branch that was not sent, or the user's no to a tag."""
    return any(w.git_ok(root, "rev-parse", "-q", "--verify", ref) for ref in (
        f"refs/tags/v{version}", f"refs/pipeline/untagged/{version}/commit")) or w.no_tag(root, version)


def closed(root: Path, version: str) -> bool:
    """Out, or its summary is committed. Nothing in a summary tells which plugin wrote it, so the files are brought up to date before
    it is (pipeline → SKILL.md → End of the pipeline, step 1); a version with its summary keeps the close it was closed by."""
    return sealed(root, version) or version in w.closed_versions(root)


def closed_before(root: Path, docs: Path, version: str) -> bool:
    """A version closed by the former order. docs — its own documents (close_iteration.as_closed): the next version writes its line
    over this one's. An answers file nobody can read does not say which order it was: only a version that is out is taken for old."""
    if docs == root and not sealed(root, version) and (w.answers(root) is None or not closed(root, version)):
        return False
    return not marked(root, version) and not (docs != root and marked(docs, version))


def refused(root: Path, version: str, word: str) -> list[int]:
    """The stage ids a refusal means when it is not written by the stage's word of today; [] — it is, or nobody can tell."""
    old = not here(root, version)
    number = int(word) if word.isdigit() else w.KIT if old and word.startswith("релиз") else 0
    if not number:
        return []
    stage = number if old else w.stage_at(number)
    if stage not in WORDS:
        return []
    return [stage, w.STANDS] if old and stage == w.KIT and not (root / "docker-compose.test.yml").is_file() else [stage]


def answers_now(root: Path, version: str) -> tuple[dict, list[str]]:
    """(the answers file as it should be, what is different in it)."""
    data, said = w.answers(root) or {}, []
    was = w.former_names(root, version, data) | {version}
    lines = data.get("declined")
    if isinstance(lines, list):
        out = []
        for line in lines:
            head, *rest = (x.strip() for x in str(line).split("·", 2))
            stages = refused(root, version, rest[0].lower()) if head in was and rest else []
            new = [" · ".join([head, WORDS[n], *rest[1:]]) for n in stages] or [line]
            if new != [line]:
                said.append(f"отказ от этапа «{rest[0]}» записан словами: {', '.join(WORDS[n] for n in stages)}")
            out += [x for x in new if x == line or x not in out]
        data["declined"] = out
    if not here(root, version):
        import subsessions   # it reads where_am_i.py too: imported here, not at the top
        data["chain"] = subsessions.beside_open(root, "chain", version, f"{version} · {CHAIN}")
        said.insert(0, "порядок этапов: стенды и CI — сразу после каркаса, проверка приложения и аудит — вместе после разработки")
    return data, said


def notes_now(folder: Path) -> list[tuple[Path, Path, bytes, str]]:
    """[(the file, its path today, its bytes today, what is different)] of the version's folder."""
    out = []
    note, audit, page = folder / "resume.md", folder / "resume-audit.md", folder / "progress-mutation.md"
    if note.is_file() and not audit.exists() and AUDIT_NOTE.match(w.read(note)):
        out.append((note, audit, note.read_bytes(), "записка остановленного аудита — resume-audit.md"))
    if page.is_file() and SURVIVORS.search(w.read(page)):
        text = page.read_bytes().decode("utf-8", "surrogateescape")
        out.append((page, page, SURVIVORS.sub("## Тесты по мутантам", text).encode("utf-8", "surrogateescape"), "заголовок страницы проверки тестов ошибками"))
    return out


def list_now(root: Path, version: str) -> tuple[str, list[dict], list[str]]:
    """(the parent session, the rows as they should be, what is different) of the list of nested sessions."""
    import subsessions as s
    parent, rows = s.read(root / "documentation/plans" / version / "sessions.md")
    said, out = [], []
    for r in rows:
        plain, part, _ = r["title"].partition(PART)
        if part:   # a stage goes on in its own session now: the last part somebody opened is the stage's row
            mine = [x for x in rows if x["stage"] == r["stage"] and x["title"].partition(PART)[0] == plain and x.get("id")]
            if r is not (mine[-1] if mine else None):
                said.append(f"строка «{r['title']}» убрана: этап идёт в одной подсессии")
                continue
            r["title"] = plain
            said.append(f"строка части названа «{plain}»")
        elif any(x["title"].startswith(plain + PART) and x.get("id") for x in rows):
            said.append(f"строка «{r['title']}» ({r.get('id') or 'сессии нет'}) убрана: работу продолжила сессия следующей части")
            continue
        if r.get("state") == "передан" and not r.get("id"):
            r["state"] = "не открыта"
            said.append(f"«{r['title']}» — не открыта: сессии у неё нет")
        elif r.get("state") == "передан":
            r["state"] = "идёт"
            said.append(f"«{r['title']}» снова «идёт»: ей ({r['id']}) отправить «продолжай здесь с того места, где остановилась: контекст сжимает "
                        "приложение, не останавливайся»")
        if not r.get("id") and r.get("state") in ("не открыта", "", None) and r["stage"] in s.STAGES:
            title = re.sub(r"^(\S+ · )\d\d(?= )", lambda m: f"{m.group(1)}{s.CHAIN.index(r['stage']) + 1:02d}", r["title"])
            if title != r["title"]:
                said.append(f"«{r['title']}» → «{title}»")
                r["title"] = title
        out.append(r)
    if said or not here(root, version):   # by the order of today; a list with nothing former in it keeps its rows where they are
        was = list(out)
        out.sort(key=lambda r: s.order_key(r["stage"]))
        if any(a is not b for a, b in zip(was, out)):
            said.append("строки — в нынешнем порядке этапов")
    return parent, out, said


def held(root: Path, version: str) -> str:
    """Why the files git holds cannot be changed now; "" — they can."""
    if w.answers(root) is None:
        return "documentation/.dev-pipeline.json испорчен — сначала поправить его"
    if stray := w.stray_chain(root, version):
        return stray
    branch = w.git(root, "symbolic-ref", "-q", "--short", "HEAD")
    if branch == f"iteration/{version}" and not here(root, version) and w.answer(
            root / "documentation", "chain", version, f"refs/remotes/origin/{branch}") == CHAIN.lower():
        return f"их уже привели на другом компьютере — сначала забрать ветку {branch} с сервера (git pull origin {branch})"
    if branch != f"iteration/{version}":
        return f"открыта ветка «{branch or 'без имени'}», а записи версии живут на iteration/{version} — сначала перейти на неё (open_iteration.py {version})"
    paths = ["documentation/.dev-pipeline.json", *(str(p.relative_to(root)) for a, b, *_ in notes_now(root / "documentation/plans" / version) for p in (a, b))]
    rows = [r for r in w.git(root, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=no").split("\0") if r]
    prefix = w.git(root, "rev-parse", "--show-prefix")
    new = [n for n in w.git(root, "ls-files", "-z", "--others", "--exclude-standard", "--", *paths).split("\0") if n]
    names = [re.sub(r"^[ MADRCUT]{1,2} +", "", r).removeprefix(prefix) for r in rows]   # git() cuts the blank the first row may begin with
    if own := [*new, *(n for n in names if n in paths)]:
        return f"не закоммичено: {', '.join(own)} — сначала закоммитить"
    if busy := [n for n in names if not n.startswith("documentation/plans/")]:
        return f"не закоммичена работа: {w.few(busy)} — в ближайшей паузе, когда она закоммичена"
    return ""


def ours(root: Path, version: str) -> bool:
    """In a repository of several projects the branch checked out may be a neighbour's: ours when the version's folder is here, or the
    branch has a commit of its own in this project."""
    branch, others = f"iteration/{version}", w.project_scope.others(root)
    if not others or (root / "documentation/plans" / version).is_dir():
        return True
    return w.project_scope.version_of(root, branch) and not w.project_scope.taken(root, version) and bool(w.git(
        root, "rev-list", "-n", "1", "HEAD", "--not", f"--exclude={branch}", "--branches", f"--exclude=origin/{branch}", "--remotes", "--", "."))


def open_version(root: Path) -> str | None:
    """The open version these files belong to: the branch's own, else the newest one whose folder is here; None — none is open here.
    A summary not committed yet is a close under way: the version is open."""
    plans, branch = root / "documentation/plans", w.git(root, "symbolic-ref", "-q", "--short", "HEAD")
    running, summed = w.iterations(plans)
    found = sorted((v for v in [*running, *summed] if not closed(root, v) and not w.left_behind(root, v, branch)), key=w.vkey)
    own = branch.removeprefix("iteration/")
    if own in found:
        return own
    if own != branch and w.VERSION_RX.fullmatch(own) and not closed(root, own) and ours(root, own):   # its folder may not be there yet
        return own
    return found[-1] if found else None


def left(root: Path, version: str | None) -> list[str]:
    """What the open version still holds in the former look; [] — nothing."""
    if not version or closed(root, version) or not ours(root, version):
        return []
    if marked(root, version) and not here(root, version) and w.git(root, "symbolic-ref", "-q", "--short", "HEAD") != f"iteration/{version}":
        return []   # brought up to date on its own branch, another one is checked out
    folder = root / "documentation/plans" / version
    return [*answers_now(root, version)[1], *(x[3] for x in notes_now(folder)), *list_now(root, version)[2]]


def line(root: Path, version: str | None) -> str:
    """The line of «где я» and of open_iteration.py; "" — the files are of today's look."""
    todo = left(root, version)
    if not todo:
        return ""
    command = Path(__file__).resolve().parents[2] / "upgrade-docs/scripts/project_format.py"
    why = held(root, version)
    return ("Служебные файлы плагина — прежнего вида: " + "; ".join(todo) + ". " + (f"Привести их сейчас нельзя: {why}. Потом" if why else
            "Привести до следующего шага, без вопроса") + f": python3 \"{command}\" migrate \"{root}\" — это делает родительская или единственная "
            "сессия, подсессия — никогда")


def migrate(root: Path, version: str, name: str, dry: bool = False) -> tuple[int, list[str]]:
    """(exit code, the lines to say). name — the plugin's version. 0 — in line now; 1 — something waits."""
    folder = root / "documentation/plans" / version
    parent, rows, listed = list_now(root, version)
    data, answered = answers_now(root, version)
    notes = notes_now(folder)
    said = [*answered, *(x[3] for x in notes)]
    if not said and not listed:
        return 0, ["Служебные файлы уже нынешнего вида, менять нечего"]
    why = held(root, version) if said else ""
    if dry:
        return 0, [f"Будет приведено: {x}" for x in [*said, *listed]] + ([f"Сейчас нельзя: {why}"] if why else [])
    out = []
    if listed:   # this machine's file: nobody's commit waits for it
        import subsessions
        subsessions.write(folder / "sessions.md", version, parent, rows)
        out += [f"Список подсессий: {x}" for x in listed]
    if why:
        return 1, [*out, *(f"Ждёт: {x}" for x in said), f"Сейчас нельзя: {why}"]
    if said:
        mark = root / "documentation/.dev-pipeline.json"
        before = {p: p.read_bytes() if p.is_file() else None for p in {mark, *(p for a, b, *_ in notes for p in (a, b))}}
        if answered:
            project_scope.mark_id(data, root)
            mark.parent.mkdir(parents=True, exist_ok=True)
            mark.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for old, new, body, _ in notes:
            new.write_bytes(body)
            if new != old:
                old.unlink()
        # held by git, or a new file it does not ignore; check-ignore would do, but refuses under a caller's GIT_LITERAL_PATHSPECS
        known = lambda p: bool(w.git(root, "ls-files", "--cached", "--others", "--exclude-standard", "--", str(p)))
        paths = [str(p) for p, was in before.items() if (p.read_bytes() if p.is_file() else None) != was and known(p)]
        run = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)
        # -A: a note under its new name is a file gone and a file come
        steps = [("add", "-A", "--", *paths), ("commit", "-q", "-m", f"chore: служебные файлы приведены к версии {name}", "--", *paths)]
        for step in steps if paths else []:   # git ignores the files: with no path named it would take the whole tree
            r = run(*step)
            if r.returncode:
                run("reset", "-q", "--", *paths)
                for p, was in before.items():
                    p.unlink(missing_ok=True) if was is None else p.write_bytes(was)
                last = (r.stderr or r.stdout).strip().splitlines()
                return 1, [*out, f"НЕ закоммичено, файлы возвращены: {last[-1] if last else 'ошибка git'}"]
        out += [f"Приведено: {x}" for x in said] + ([] if paths else ["Коммита нет: этих файлов git не хранит"])
        if rows and any(x.startswith("порядок этапов") for x in said):
            lack = [k for k, done in (("stands", w.stands_ready(root, folder)), ("ci", (root / ".github/workflows").is_dir()))
                    if not done and all(r["stage"] != k for r in rows)]
            out += [f"В списке подсессий нет строк: {', '.join(lack)}. Когда «где я» предложит этап — subsessions.py \"{root}\" {version} plan <этап>"] if lack else []
        for _, page, _, _ in notes:   # the page a person has open is made from the file
            if page.name.startswith("progress"):
                with contextlib.suppress(Exception):
                    import progress_page
                    progress_page.page(page)
    return 0, [*out, f"В чат: «Служебные файлы приведены к версии {name}.»" + (" Дальше — снова «где я»: порядок этапов у версии теперь другой" if any(
        x.startswith("порядок этапов") for x in said) else "")]
