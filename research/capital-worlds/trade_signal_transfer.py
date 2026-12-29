"""Hold out manufacturing groups outside the original menu. Freeze before labelling them."""

import argparse
import hashlib
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

import duckdb
import numpy as np
import trade_signal_data as source
import xlrd
from trade_signal_data import CN, HERE, PRIVATE, SQL, annual, inputs, menu, project, sha
from trade_signal_events import counts, event
from trade_signal_fit import (
    LOCAL,
    LOCKED,
    SCALE,
    YEARS,
    design,
    digest,
    origins,
    predict,
    ridge,
    train,
)

LOCK = HERE / "trade_signal_transfer_lock.json"
FILES = LOCKED + ("trade_signal_transfer_protocol.md", "trade_signal_transfer.py")
TURN = LOCAL + ("up", "down", "covered")
RETURN = TURN + ("up_elsewhere", "down_elsewhere")


def manufacturing(root):
    table = xlrd.open_workbook(root / "exp.xls").sheet_by_name("expconcord17")
    industry = defaultdict(set)
    for row in range(1, table.nrows):
        k, n = table.cell_value(row, 0), table.cell_value(row, 7)
        if re.fullmatch(r"\d{10}", k):
            industry[k[:6]].add(n)
    return {k: v for k, v in industry.items() if all(re.fullmatch(r"3[123]\d{4}", n) for n in v)}


def menus(root, through):
    """Read the original checked projections once. The two samples never overlap."""
    if through not in (2021, 2023, 2024):
        raise ValueError("Unexpected horizon")
    files = inputs(root)
    key = hashlib.sha256(
        (files["baci.zip"] + sha(SQL) + sha(Path(source.__file__)) + duckdb.__version__).encode()
    ).hexdigest()
    cache = PRIVATE / key
    cache.mkdir(parents=True, exist_ok=True)
    config = {"threads": 1, "memory_limit": "2GB", "temp_directory": str(cache / "tmp")}
    samples = {"original": {}, "extra": {}}
    with ZipFile(root / "baci.zip") as z, duckdb.connect(config=config) as conn:
        for y in range(2017, through + 1):
            data = annual(conn, project(conn, z, y, cache), CN)
            if y == 2017:
                original = set(menu(root, data))
                broad = manufacturing(root)
                extra = set(broad) - original
                if (
                    len(broad) != 4655
                    or not original.issubset(broad)
                    or len(extra) != 819
                    or sum(len(broad[k]) > 1 for k in extra) != 359
                ):
                    raise ValueError("Unexpected mapping")
            for group, kept in (("original", original), ("extra", extra)):
                samples[group][y] = {k: m for k, m in data.items() if k in kept}
    return samples


def counterflows(old, now):
    """Per continuing route, matched increase elsewhere and matched decrease elsewhere."""
    if not old or old.gap or now.gap:
        return {}
    changes = {}
    for i in old.outside.keys() & now.outside.keys():
        a, b = old.outside[i], now.outside[i]
        if a.other_gap or b.other_gap:
            continue
        local, away = b.kg - a.kg, b.other_kg - a.other_kg
        changes[i] = (max(0, min(-local, away)), max(0, min(local, -away)))
    return changes


def turnover(old, now):
    if now.gap or not now.us.kg:
        raise ValueError("Incomplete baseline")
    up = down = 0
    if old and not old.gap:
        for i in old.outside.keys() & now.outside.keys():
            diff = now.outside[i].kg - old.outside[i].kg
            up += max(0, diff)
            down += max(0, -diff)
    changes = counterflows(old, now)
    covered = sum(now.outside[i].kg for i in changes)
    values = {
        "up": up,
        "down": down,
        "up_elsewhere": sum(pair[0] for pair in changes.values()),
        "down_elsewhere": sum(pair[1] for pair in changes.values()),
    }
    return {k: math.log1p(v / now.us.kg) for k, v in values.items()} | {
        "covered": covered / now.kg if now.kg else 0.0
    }


def details(rows, history):
    for r in rows:
        r.x.update(turnover(history[r.year - 2].get(r.hs), r.base))


def calibrate(original):
    fits, sizes = train(original)
    rows, yes, draws = [], [], []
    for t in range(2019, 2022):
        for r in origins(original, t, False):
            outcome = event(r.base, original[t].get(r.hs))
            if outcome.covers() is None:
                continue
            rows.append(r)
            yes.append(outcome.covers())
            if r.base.kg:
                draws.append((r.base.kg * outcome.fall, r.base.us.kg * outcome.change))
    if not draws or (len(rows), sum(yes)) != sizes["full"]:
        raise ValueError("Original training loss count")
    details(rows, original)
    additions = {}
    for name, fields in (("turnover", TURN), ("redirection", RETURN)):
        x, stats = design(rows, fields, [])
        additions[name] = fields, stats, ridge(x, np.array(yes, dtype=float))
    return fits, additions, draws


def mechanical(draws, u, a, fallback):
    """A * historical G/A >= U * historical D/U. Preserve signs and ties exactly."""
    if not a:
        return fallback
    return round(SCALE * sum(a * g >= u * d for d, g in draws) / len(draws))


def probabilities(history, year, models, recent):
    fits, additions, draws = models
    result = predict(fits, history, year)
    rows, scores = zip(*result["full"], strict=True)
    details(rows, history)
    for name, (fields, stats, beta) in additions.items():
        x, _ = design(rows, fields, [], stats)
        for p, v in zip(scores, np.exp(-np.logaddexp(0, -(x @ beta))), strict=True):
            p[name] = round(float(v) * SCALE)
    for r, p in result["full"]:
        p["mechanical"] = mechanical(draws, r.base.us.kg, r.base.kg, p["pool"])
        p["recent"] = recent
    return {task: result[task] for task in ("loss", "full", "later")}


def freeze(samples):
    base = samples["original"]
    models = calibrate({y: d for y, d in base.items() if y <= 2021})
    result, locks = {}, {}
    for t in YEARS:
        prior = counts(base[t - 2], base[t - 1])
        recent = round(SCALE * prior["full"] / prior["weighed_losses"])
        result[t], locks[str(t)] = {}, {}
        for key, data in samples.items():
            lag = {y: data[y] for y in (t - 2, t - 1)}
            tasks = probabilities(lag, t, models, recent)
            result[t][key] = tasks
            raw = [(task, r.hs, p) for task, lst in tasks.items() for r, p in lst]
            locks[str(t)][key] = {
                "through": t - 1,
                "counts": {task: len(lst) for task, lst in tasks.items()},
                "probabilities": sum(len(p) for _, _, p in raw),
                "sha256": digest(raw),
            }
    return {
        "files": {k: sha(HERE / k) for k in FILES},
        "trained_through": 2021,
        "mechanical_draws": len(models[2]),
        "scale": SCALE,
        "years": locks,
    }, result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    print(json.dumps(freeze(menus(args.root, 2023))[0], indent=2, sort_keys=True))
