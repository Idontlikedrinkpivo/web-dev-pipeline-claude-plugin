#!/usr/bin/env python3
"""Scan every image of a release tar, or images by name, with trivy, one JSON file per image.

Usage: trivy_images.py <release tar> <out dir> [--severity UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL]
       trivy_images.py <out dir> [--severity …] --images <image:tag> …   # the candidate: built, nothing packed yet

`trivy image --input` takes a single-image archive; on the release tar
(backend + frontend in one file) it prints nothing and exits 0. So the image
names are read from manifest.json, loaded into docker if missing, and scanned
by name through the docker socket. An empty or malformed report is a failed
scan, never "0 findings". An image docker holds under the same name but with
another content than the tar's is loaded from the tar; still another — a failed
scan, not a report of the wrong image. Vulnerabilities are filtered by --severity (every
level by default: the reports are the full ones, as the registry's kit); a
secret counts at any severity. Each report is named by its container —
trivy-backend.json, trivy-frontend.json: the image's repository name after its
last «-» (<project>-backend → backend), never the project or the tag.

images.json beside them is the one list of what this run checked — without it a
failed scan looked like «0 findings»: scan_summary.py and deploy_check.py read
it and never ask docker.
    {"format": 1, "day": "YYYY-MM-DD", "scanner": "<version>",
     "newer": "<version>" | null, "database": "YYYY-MM-DD HH:MM UTC" | null,
     "failed": null | "<why the run did not get to the images>",
     "images": [{"name": "<image:tag>", "id": "sha256:<its config, by the tar's manifest.json; by name — docker's id>",
                 "report": "trivy-<container>.json", "sha256": "<of the report's bytes>" | null,
                 "packages": [["ОС", 18], ["Node.js", 232]], "failed": null | "<why not checked>"}]}
It is written before the first scan with every image unchecked and again after
each, so a run cut short reads as unchecked. At the start the earlier
trivy-*.json, summary.txt and images.json are removed, and nothing else: the
security audit writes its own reports into the folder it passes.
A report goes to the operators, so what a secret is — its value, the lines around it, the image's environment and build
history — never reaches the disk: scrubbed() drops it before the first write and leaves the rule, the file and the
lines to find it by; masked() does the same for the reason of a failure. The files are readable by their owner alone.
Every docker call has a time limit (LIMIT); a scanner that ran out of it is removed with its container and named as a
failed scan.
The scanner is pinned here, by version and digest, and nowhere
else (references/images.md → The scanner's version); newer_release() only
tells that a newer one exists, nothing switches to it.
Exit 0: every image scanned, nothing that stops the hand-over;
2: scanned, and a CRITICAL or a secret was found; 1: a scan failed.
"""
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path


VERSION = "0.77.0"   # released 2026-12-01; the digest is the image index's, one for amd64 and arm64
DIGEST = "sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"
REPO = "aquasecurity/trivy"
WAIT = 5   # seconds for the whole lookup of a newer version
MIN_AGE = timedelta(days=7)   # a malicious trivy image was served for days in March 2026
TOOL_AGE = timedelta(days=30)   # the plugin's release check only: a pinned npm or Python tool younger than this is not reminded of
TRIVY = ["docker", "run", "--rm", "-v", "/var/run/docker.sock:/var/run/docker.sock",
         "-v", "pipeline-trivy-cache:/root/.cache/trivy", "aquasec/trivy:%s@%s" % (VERSION, DIGEST)]
ALL_LEVELS = "UNKNOWN,LOW,MEDIUM,HIGH,CRITICAL"
LIMIT = 900   # seconds for one docker call; the first scan also downloads the vulnerability database
LISTING = "images.json"   # what was checked; scan_summary.py carries the same two names
FORMAT = 1
UNREADABLE = (OSError, KeyError, ValueError, TypeError, AttributeError, tarfile.TarError)   # what archive_images() raises
HIDDEN = {"ImageConfig", "Code", "Match", "CreatedBy"}   # where a report repeats the image's settings, history and source lines
SECRET_KEEPS = ("RuleID", "Category", "Severity", "Title", "StartLine", "EndLine", "Layer")
LANGUAGES = {"python-pkg": "Python", "node-pkg": "Node.js", "gobinary": "Go", "jar": "Java", "rustbinary": "Rust"}


def fetch_releases(repo, timeout=WAIT):
    """The project's releases from GitHub, no key needed."""
    with urllib.request.urlopen("https://api.github.com/repos/%s/releases?per_page=30" % repo, timeout=timeout) as res:
        return json.load(res)


def within(seconds, work):
    """work()'s result, or None when it failed or is not back in time: a socket timeout does not bound a DNS lookup.
    The thread is a daemon, so a stuck one holds neither the scan nor the exit."""
    done = []

    def run_it():
        try:
            done.append(work())
        except Exception:   # no network, a refusal, a cut answer: the newer version is simply not known
            pass

    thread = threading.Thread(target=run_it, daemon=True)
    thread.start()
    thread.join(seconds)
    return done[0] if done else None


def newest_above(releases, version, now=None):
    """The newest release above `version` that is at least MIN_AGE old, or None; raises on what is not a release list."""
    def number(tag):
        match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", tag)
        return tuple(map(int, match.groups())) if match else None

    limit = (now or datetime.now(timezone.utc)) - MIN_AGE
    found = [number(r["tag_name"]) for r in releases
             if not r["prerelease"] and not r["draft"]
             and datetime.fromisoformat(r["published_at"].replace("Z", "+00:00")) <= limit]
    newest = max(filter(None, found), default=None)
    return ".".join(map(str, newest)) if newest and newest > number(version) else None


NOT_A_LIST = (ValueError, KeyError, TypeError, AttributeError)   # what newest_above() raises on a refusal


def newer_release(repo=REPO, version=VERSION, fetch=fetch_releases, now=None, wait=WAIT):
    """newest_above() of the project's releases, or None — also when they cannot be learnt."""
    try:
        return newest_above(within(wait, lambda: fetch(repo)) or [], version, now)
    except NOT_A_LIST:
        return None


def container_of(name):
    """<registry>/<project>-backend:<tag> → backend."""
    repo = name.rsplit("/", 1)[-1].split("@", 1)[0].rsplit(":", 1)[0]
    return repo.rsplit("-", 1)[-1]


def report_names(names):
    """{image: report file name}; two images of one container fall back to the full name, never overwrite."""
    containers = [container_of(n) for n in names]
    return {n: "trivy-%s.json" % (c if containers.count(c) == 1 else re.sub(r"[/:@]", "_", n))
            for n, c in zip(names, containers)}


def archive_images(tar_path):
    """[(name, config digest, index digest or None)] of every tagged image of the tar. The config digest names the image
    whatever docker holds it; the index digest is what docker's containerd store calls the image's id."""
    with tarfile.open(tar_path) as tar:
        manifest = json.load(tar.extractfile("manifest.json"))
        try:
            index = json.load(tar.extractfile("index.json"))
        except KeyError:   # a tar of an older Docker
            index = {}
    digests = {(m.get("annotations") or {}).get("io.containerd.image.name", ""): m.get("digest")
               for m in index.get("manifests") or []}
    found = []
    for entry in manifest:
        config = "sha256:" + re.sub(r"\.json$", "", entry["Config"].rsplit("/", 1)[-1])
        for name in entry.get("RepoTags") or []:
            listed = next((d for n, d in digests.items() if n == name or n.endswith("/" + name)), None)
            found.append((name, config, listed))
    return found


class OutOfTime(Exception):
    """A docker call was stopped at LIMIT; the text says what to do."""


def run(cmd):
    """The command's result; OutOfTime when it is not back in LIMIT seconds. `docker run` gets a name of its own: killing the
    client leaves its container running, so the container is removed by that name."""
    name = ""
    if cmd[:2] == ["docker", "run"]:
        name = "pipeline-trivy-" + uuid.uuid4().hex[:12]
        cmd = [*cmd[:2], "--name", name, *cmd[2:]]
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=LIMIT)
    except BaseException as exc:   # Ctrl+C too
        left = "" if not name or removed(name) else ", а его контейнер остался: docker rm -f %s" % name
        if not isinstance(exc, subprocess.TimeoutExpired):
            raise
        limit = "%d мин" % (LIMIT // 60) if LIMIT >= 60 else "%g с" % LIMIT
        raise OutOfTime("сканер не ответил за %s и остановлен%s; повторите скан — первый раз дольше, скачивается база уязвимостей" % (limit, left)
                        if name else "%s не ответил за %s; проверьте, что Docker работает, и повторите скан" % (" ".join(cmd[:2]), limit)) from None


def removed(container):
    """Whether no container of this name is left. One that is not there yet may still be on its way: docker goes on creating it
    after the client is gone."""
    try:
        for _ in range(5):
            if subprocess.run(["docker", "rm", "-f", container], capture_output=True, text=True, timeout=30).stdout.strip() == container:
                return True
            time.sleep(1)
        res = subprocess.run(["docker", "ps", "-aq", "--filter", "name=" + container], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return res.returncode == 0 and not res.stdout.strip()


def masked(text):
    """The text without passwords in addresses, values after password=, token: and the like, and long random strings."""
    text = re.sub(r"-----BEGIN[^\n]*?PRIVATE KEY-----[\s\S]*?(?:-----END[^\n]*?-----|\Z)", "***", text)
    text = re.sub(r"(//)[^/\s]+@", r"\1***@", text)   # up to the last @: a password may hold one
    text = re.sub(r"(?i)(--?(?:passw(?:or)?d|pwd|secret|token|key)[ \t]+)[^\s\"',;]+", r"\1***", text)
    text = re.sub(r"\b(?:sk|pk|rk|gh[opusr]|github_pat|glpat|xox[a-z])[-_][\w-]{8,}", "***", text)
    text = re.sub(r"(?i)((?:passw(?:or)?d|pwd|secret|token|key|authorization)[\"']?\s*[=:]\s*[\"']?(?:bearer |basic )?)[^\s\"',;]+",
                  r"\1***", text)
    return re.sub(r"(?<!sha256:)\b(?=[\w+=]*\d)(?=[\w+=]*[A-Za-z])[\w+=]{20,}", "***", text)


def last_words(res):
    return masked(res.stderr.strip())[-200:] or "без сообщения"


def scrubbed(value):
    """The report without the places that hold a secret's value or a line of the image's source."""
    if isinstance(value, list):
        return [scrubbed(item) for item in value]
    if not isinstance(value, dict):
        return value
    return {key: [{k: scrubbed(s[k]) for k in SECRET_KEEPS if k in s} for s in item or []] if key == "Secrets" else scrubbed(item)
            for key, item in value.items() if key not in HIDDEN}


def trivy(name, *options):
    """Return (report dict, None) or (None, reason)."""
    # the scanner's own limit, 5 minutes, would end first and say it in a stack of errors
    cmd = [*TRIVY, "image", name, "--format", "json", "--timeout", "%ds" % (LIMIT + 60), *options]
    res = run(cmd)
    if not res.stdout.strip():
        return None, "пустой вывод trivy (%s)" % last_words(res)
    try:
        report = json.loads(res.stdout)
    except ValueError:
        return None, "вывод trivy не JSON"
    if not isinstance(report, dict) or "Results" not in report:
        if not isinstance(report, dict) or not (report.get("Metadata") or {}).get("ImageID"):
            return None, "в отчёте нет ключа Results"
        report["Results"] = []   # read, and nothing in it to list: an image of one binary, no packages
    return scrubbed(report), None


def scan(name, severity):
    """Vulnerabilities at the given severity and secrets at any, as one report."""
    report, why = trivy(name, "--scanners", "vuln", "--severity", severity, "--list-all-pkgs")
    if report is None:
        return None, why
    secrets, why = trivy(name, "--scanners", "secret", "--image-config-scanners", "secret")   # files, environment, build history
    if secrets is None:
        return None, why
    # its package targets come again with the secrets' results, so only those with a secret join the report
    report["Results"] = (report["Results"] or []) + [r for r in secrets["Results"] or [] if r.get("Secrets")]
    return report, None


def packages(report):
    """[[kind, count]] of the packages trivy listed — the OS first, then each language."""
    system, languages = None, {}
    for result in report.get("Results") or []:
        count = len(result.get("Packages") or [])
        if result.get("Class") == "os-pkgs":
            system = (system or 0) + count
        elif count:
            kind = LANGUAGES.get(result.get("Type"), result.get("Type") or "?")
            languages[kind] = languages.get(kind, 0) + count
    return ([] if system is None else [["ОС", system]]) + [[kind, count] for kind, count in languages.items()]


def database_date():
    """VulnerabilityDB.UpdatedAt of the cache the scan used, «YYYY-MM-DD HH:MM UTC», or None."""
    try:
        raw = json.loads(run([*TRIVY, "version", "--format", "json"]).stdout)["VulnerabilityDB"]["UpdatedAt"]
        stamp = datetime.fromisoformat(re.sub(r"\.\d+", "", raw).replace("Z", "+00:00"))
    except (OSError, KeyError, TypeError, ValueError, OutOfTime):
        return None
    return stamp.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def docker_id(name):
    res = run(["docker", "image", "inspect", "--format", "{{.Id}}", name])
    return res.stdout.strip() if res.returncode == 0 else None


def check_image(name, config, listed, tar_path, severity, loaded):
    """(report, None) or (None, why) for the tar's image `name`. `loaded` holds the outcome of the run's one
    `docker load`, made when docker has no such image or another one under its name. tar_path None: the image is the one docker holds."""
    if tar_path is None:
        return scan(name, severity) if config else (None, "образа с таким именем в docker нет — сначала соберите его")
    same = {digest for digest in (config, listed) if digest}
    have = docker_id(name)
    if have not in same:
        if not loaded:
            res = run(["docker", "load", "-i", tar_path])
            loaded.append("" if res.returncode == 0 else
                          "docker load не удался: %s" % last_words(res))
        have = docker_id(name)
        if have not in same:
            return None, loaded[0] or "в docker под этим именем не тот образ, что в архиве, и docker load это не исправил"
    report, why = scan(name, severity)
    if report is not None:
        seen = (report.get("Metadata") or {}).get("ImageID")
        if seen and seen not in same | {have}:
            return None, "сканер прочитал не тот образ, что в архиве"
    return report, why


def write_own(path, data):
    """Written readable by its owner alone from the first byte: a chmod afterwards leaves a moment when others can read."""
    if path.exists():
        path.unlink()
    with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
        out.write(data)


def write_listing(out_dir, listing):
    write_own(out_dir / LISTING, json.dumps(listing, ensure_ascii=False, indent=1).encode("utf-8"))


def main(argv):
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))   # stopped from outside: an exit, so that run() removes the scanner's container
    args, severity, names = list(argv), ALL_LEVELS, None
    if "--severity" in args[:-1]:
        at = args.index("--severity")
        severity = args[at + 1]
        del args[at:at + 2]
    if "--images" in args:
        at = args.index("--images")
        args, names = args[:at], args[at + 1:]
    if names == [] or len(args) != (2 if names is None else 1) or any(a.startswith("--") for a in [*args, *(names or [])]):
        print("Использование: trivy_images.py <tar релиза> <папка вывода> [--severity %s]\n"
              "          или: trivy_images.py <папка вывода> [--severity …] --images <образ:тег> …" % ALL_LEVELS)
        return 1
    tar_path, out_dir = (None if names else args[0]), Path(args[-1])
    out_dir.mkdir(parents=True, exist_ok=True)
    for earlier in [*out_dir.glob("trivy-*.json"), out_dir / "summary.txt", out_dir / LISTING]:
        if earlier.is_file():   # only this script's and scan_summary's files: the folder may be the audit's
            earlier.unlink()
    listing = {"format": FORMAT, "day": "%s" % datetime.now(timezone.utc).date(), "scanner": VERSION, "newer": None,
               "database": None, "failed": None, "images": []}

    def stop(why):
        listing["failed"] = why
        write_listing(out_dir, listing)
        print("СКАН НЕ УДАЛСЯ — %s" % why)
        return 1

    try:
        images = [(name, docker_id(name), None) for name in names] if names else archive_images(tar_path)
    except OutOfTime as exc:
        return stop(str(exc))
    except UNREADABLE as exc:   # the file's name only: the summary goes to the receiver
        if names:
            return stop("docker не найден")
        return stop("не удалось прочитать manifest.json из %s (%s)" % (Path(tar_path).name, type(exc).__name__))
    if not images:
        return stop("в manifest.json архива %s нет ни одного образа (RepoTags пуст)" % Path(tar_path).name)
    files = report_names([name for name, _config, _listed in images])
    listing["images"] = [{"name": name, "id": config, "report": files[name], "sha256": None, "packages": [],
                          "failed": "проверка не дошла до этого образа"} for name, config, _listed in images]
    write_listing(out_dir, listing)
    total = {"HIGH": 0, "CRITICAL": 0, "SECRET": 0}
    loaded = []
    failed = 0
    for row, (name, config, listed) in zip(listing["images"], images):
        try:
            report, why = check_image(name, config, listed, tar_path, severity, loaded)
            if report is not None:
                counts = {"HIGH": 0, "CRITICAL": 0, "SECRET": 0}
                for result in report["Results"] or []:
                    for vuln in result.get("Vulnerabilities") or []:
                        if vuln.get("Severity") in counts:
                            counts[vuln["Severity"]] += 1
                    counts["SECRET"] += len(result.get("Secrets") or [])
                data = json.dumps(report, ensure_ascii=False, indent=1).encode("utf-8")
                out = out_dir / row["report"]
                write_own(out, data)
                row.update(sha256=hashlib.sha256(data).hexdigest(), packages=packages(report), failed=None)
        except FileNotFoundError:
            report, why = None, "docker не найден"
        except OutOfTime as exc:
            report, why = None, str(exc)
        except Exception as exc:   # whatever breaks, the image is named as unchecked
            report, why = None, "сбой скрипта скана: %s: %s" % (type(exc).__name__, masked(str(getattr(exc, "strerror", None) or exc)))
        if report is None:
            failed += 1
            row["failed"] = " ".join(why.split())
            print("trivy %s: СКАН НЕ УДАЛСЯ — %s" % (name, row["failed"]))
        else:
            for key in total:
                total[key] += counts[key]
            print("trivy %s: HIGH %d · CRITICAL %d · секретов %d → %s"
                  % (name, counts["HIGH"], counts["CRITICAL"], counts["SECRET"], out))
        write_listing(out_dir, listing)
    listing["database"] = database_date()
    listing["newer"] = newer_release()
    write_listing(out_dir, listing)
    code = 1 if failed else 2 if total["CRITICAL"] or total["SECRET"] else 0
    verdict = {0: "все образы просканированы", 1: "есть неудавшиеся сканы, это не «0 находок»",
               2: "CRITICAL или секрет — комплект не передаётся (images.md → What stops the hand-over)"}[code]
    print("Итого: образов %d, просканировано %d, HIGH %d · CRITICAL %d · секретов %d. Код выхода %d: %s"
          % (len(images), len(images) - failed, total["HIGH"], total["CRITICAL"], total["SECRET"], code, verdict))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
