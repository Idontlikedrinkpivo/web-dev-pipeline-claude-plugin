#!/usr/bin/env python3
"""Compare two variants (the plugin before and after a change) over several runs of the same tasks.

usage:
  compare.py --metric <name> [--metric <name> ...]
             --task <name> --base <a.json> <b.json> ... --variant <x.json> <y.json> ...
             [--task <name> --base ... --variant ...]

Each json is one run's figures from `measure.py … --json` (one run = one `work` over the same plan, or one stage
over the same input). For each metric and task: the median of the base runs and of the variant runs, and their
ratio; over all tasks, the geometric mean of those ratios with a 95% interval from a bootstrap that resamples the
runs of each task. A change is real only when the interval stays on one side of 1.00 — inside it, the runs did
not tell the variants apart. Metrics: total, session, session_peak, calls, executors_over_250k, per_accepted_unit,
first_review_share, or any group name («Исполнители», «Ревью кода», …). Lower is better except first_review_share.

first_review_share is a share and often 0, so it is compared by difference, not ratio: variant − base of the medians
in percentage points, the interval around 0. Every other metric with a median of 0 has no ratio: the table shows the
numbers and the summary says so.

The figures must mean the same. A run whose journals were not read whole is left out, with a line saying which; when no task keeps both sides, there is nothing to compare. Runs
measured with other token weights, or given another input (measure.py --input) within one task, are not compared at
all («сравнивать нельзя», exit 1). Runs of different dates are.
Standard library only (method: reflect/references/comparing.md).
"""
from __future__ import annotations

import json
import math
import random
import statistics
import sys
from pathlib import Path

SHARE = "first_review_share"


def value(run: dict, metric: str) -> float | None:
    v = run.get(metric)
    if v is None:
        v = (run.get("groups") or {}).get(metric)
    return float(v) if isinstance(v, (int, float)) else None


def parse(args: list) -> tuple[list, list]:
    metrics, tasks, cur, slot = [], [], None, None
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--metric":
            metrics.append(args[i + 1])
            i += 2
            continue
        if a == "--task":
            cur = {"name": args[i + 1], "base": [], "variant": []}
            tasks.append(cur)
            i += 2
            continue
        if a in ("--base", "--variant"):
            slot = a[2:]
        elif cur is not None and slot:
            cur[slot].append(dict(json.loads(Path(a).read_text(encoding="utf-8")), _file=Path(a).name))
        i += 1
    return metrics, tasks


def ratio(base: list, variant: list) -> float | None:
    if not base or not variant:
        return None
    b, v = statistics.median(base), statistics.median(variant)
    return v / b if b > 0 and v > 0 else None


def drop_incomplete(tasks: list) -> None:
    for task in tasks:
        for side in ("base", "variant"):
            for run in task[side]:
                if run.get("complete") is False:
                    print(f"Пропущен неполный прогон {run['_file']}: его журналы прочитаны не целиком, расход занижен.")
            task[side] = [r for r in task[side] if r.get("complete") is not False]


def unlike(tasks: list) -> str:
    """Why the runs cannot be compared, or "". Weights are compared over all runs — a model's only between the runs that
    used it, so a new row in the price list spoils nothing; the input task by task."""
    runs = [r for task in tasks for r in task["base"] + task["variant"]]
    for run in runs:
        if not run.get("weights"):
            return f"в {run['_file']} нет весов замера — он сделан прежним measure.py, перемерьте этот прогон"
    for run in runs[1:]:
        one, two = ({k: v for k, v in r["weights"].items() if k != "read"} for r in (runs[0], run))
        if one != two:
            return f"разные веса замера в {runs[0]['_file']} и {run['_file']} — перемерьте оба одним measure.py"
    seen: dict = {}
    for run in runs:
        for model, share in (run["weights"].get("read") or {}).items():
            first, where = seen.setdefault(model, (share, run["_file"]))
            if first != share:
                return (f"разный вес чтения кэша у {model} в {where} и {run['_file']} — перемерьте оба одним "
                        "measure.py")
    for task in tasks:
        inputs = sorted({str(r.get("input") or "не записан") for r in task["base"] + task["variant"]})
        if len(inputs) > 1:
            return f"у задачи «{task['name']}» разный вход: {', '.join(inputs)}"
    return ""


def interval(boots: list) -> tuple:
    boots.sort()
    return boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]


def shares(ok: list, rnd: random.Random) -> str:
    """The summary of a share: the mean over tasks of the medians' difference, in percentage points."""
    diff = lambda b, v: (statistics.median(v) - statistics.median(b)) * 100
    point = statistics.mean(diff(b, v) for _, b, v in ok)
    lo, hi = interval([statistics.mean(diff([rnd.choice(b) for _ in b], [rnd.choice(v) for _ in v]) for _, b, v in ok)
                       for _ in range(2000)])
    verdict = "хуже" if round(hi, 6) < 0 else "лучше" if round(lo, 6) > 0 else "разницы не видно"
    return f"вариант − база = {point:+.0f} п. п. [{lo:+.0f}..{hi:+.0f}] — {verdict}"


def ratios(ok: list, rnd: random.Random) -> str:
    point = math.exp(statistics.mean(math.log(ratio(b, v)) for _, b, v in ok))
    boots = []
    for _ in range(2000):
        logs = []
        for _, b, v in ok:
            r = ratio([rnd.choice(b) for _ in b], [rnd.choice(v) for _ in v])
            if r:
                logs.append(math.log(r))
        if logs:
            boots.append(math.exp(statistics.mean(logs)))
    lo, hi = interval(boots)
    verdict = "лучше" if hi < 1 else "хуже" if lo > 1 else "разницы не видно"
    return f"вариант / база = {point:.2f} [{lo:.2f}..{hi:.2f}] — {verdict}"


def main() -> None:
    metrics, tasks = parse(sys.argv[1:])
    if not metrics or not tasks or any(not t["base"] or not t["variant"] for t in tasks):
        sys.exit(__doc__)
    drop_incomplete(tasks)
    left = [t["name"] for t in tasks if not t["base"] or not t["variant"]]
    reason = f"полных прогонов не осталось у задачи «{'», «'.join(left)}»" if len(left) == len(tasks) else unlike(tasks)
    if reason:
        print(f"сравнивать нельзя: {reason}")
        sys.exit(1)
    if not any(r.get("input") for t in tasks for r in t["base"] + t["variant"]):
        print("Вход прогонов не записан (measure.py --input): одинаков ли он, не проверено.")
    rnd = random.Random(7)
    cell = lambda xs: f"{statistics.median(xs):.4g} ({len(xs)})" if xs else "нет данных"
    print("| Показатель | Задача | База, медиана (прогонов) | Вариант, медиана (прогонов) | Вариант / база; доля — разница |")
    print("|---|---|---|---|---|")
    summary = []
    for m in metrics:
        ok, zero = [], []
        for t in tasks:
            b = [x for x in (value(r, m) for r in t["base"]) if x is not None]
            v = [x for x in (value(r, m) for r in t["variant"]) if x is not None]
            last = "—"
            if b and v:
                if m == SHARE:
                    ok.append((t["name"], b, v))
                    last = f"{(statistics.median(v) - statistics.median(b)) * 100:+.0f} п. п."
                elif ratio(b, v):
                    ok.append((t["name"], b, v))
                    last = f"{ratio(b, v):.2f}"
                else:
                    zero.append(f"«{t['name']}»: база {statistics.median(b):.4g}, вариант {statistics.median(v):.4g}")
            print(f"| {m} | {t['name']} | {cell(b)} | {cell(v)} | {last} |")
        no_ratio = f"отношение не считается: медиана 0 ({'; '.join(zero)})" if zero else ""
        if not ok:
            summary.append(f"- {m}: {no_ratio or 'нет данных'}")
            continue
        said = (shares if m == SHARE else ratios)(ok, rnd)
        runs = min(min(len(b), len(v)) for _, b, v in ok)
        note = " · прогонов меньше 3 на вариант — интервал ненадёжен" if runs < 3 else ""
        summary.append(f"- {m}: {said}{note}" + (f" · {no_ratio}" if no_ratio else ""))
    print("\nИтог (по задачам вместе: отношения — средним геометрическим, доля — средним; 95% интервал):")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
