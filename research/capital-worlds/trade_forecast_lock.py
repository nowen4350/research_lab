"""Compare predictions with the immutable public lock before opening a score."""

import json
from collections import Counter
from pathlib import Path

from trade_forecast_data import (
    CLASSES,
    FUTURE,
    HERE,
    LAST,
    ROOT,
    check,
    cutoff,
    encode,
    extract,
    month,
    pretty,
    read_panel,
    sha,
    ym,
)
from trade_forecast_model import CHALLENGE, DEVELOP, METHODS, PRIMARY, predict

PROTOCOL = "743d368d32f42e206246d2a327a35ac2ab70306d"
INPUTS = HERE / "trade_forecast_inputs.json"
LOCK = HERE / "trade_forecast_lock.json"
SPLITS = {"development": DEVELOP, "primary": PRIMARY, "challenge": CHALLENGE}


def frozen_files():
    names = ["protocol.md", "inputs.json", "model.py", "data.py"]
    files = [HERE / f"trade_forecast_{name}" for name in names]
    return {path.name: sha(path.read_bytes()) for path in files}


def validate(row, t, methods=METHODS):
    check(row["target"] == ym(t) and row["cutoff_et"] == cutoff(t).isoformat(), "Target clock")
    check(3 <= row["h"] <= 9 and row["last_month"] == ym(t - row["h"]), "Horizon mismatch")
    check(
        month(t - row["h"] + 1).isoformat() <= row["last_release"] < row["cutoff_et"],
        "Release timing",
    )
    n = row["calibration_n"]
    check(18 <= n <= 36, "Calibration denominator")
    check(len(row["prior_year_tonnes"]) == 6 and min(row["prior_year_tonnes"]) > 0, "Prior year")
    check(len(row["scale_12m_sum"]) == 3 and min(row["scale_12m_sum"]) > 0, "Scale missing")
    forecasts = row["q10_25_50_75_90"]
    check(set(forecasts) == set(methods), "Methods changed")
    for classes in forecasts.values():
        check(set(classes) == set(CLASSES), "Classes changed")
        for q in classes.values():
            check(len(q) == 5 and min(q) >= 0 and q == sorted(q), "Invalid quantiles")
            check(all(type(v) is int for v in q), "Expected integer tons")
    for j, product in enumerate(CLASSES):
        check(forecasts["seasonal"][product][2] == row["prior_year_tonnes"][j], "Seasonal naive")
    counts = row["down_offset_counts"]
    check(set(counts) == {"paired", "frequency"}, "Event models changed")
    for down, offset in counts.values():
        check(0 <= offset <= down <= n, "Inconsistent events")


def predictions_bytes(rows):
    return b"".join(encode(row) for row in rows)


def summary(rows, targets, methods=METHODS):
    check(len(rows) == len(targets) > 0, "Wrong prediction count")
    for row, t in zip(rows, targets, strict=True):
        validate(row, t, methods)
    return {
        "first": rows[0]["target"],
        "last": rows[-1]["target"],
        "origins": len(rows),
        "class_months": len(rows) * len(CLASSES),
        "horizon_counts": dict(sorted(Counter(str(row["h"]) for row in rows).items())),
        "predictions_sha256": sha(predictions_bytes(rows)),
    }


def build(rows_by_split, prospective):
    validate(prospective, FUTURE)
    return {
        "protocol_commit": PROTOCOL,
        "frozen_files": frozen_files(),
        "methods": list(METHODS),
        "units": "metric tons, Census basis, imports for consumption from China, NSA",
        "history": {key: summary(rows_by_split[key], targets) for key, targets in SPLITS.items()},
        "official": "median6",
        "january_2027": prospective,
        "january_2027_sha256": sha(encode(prospective)),
    }


def public_check():
    lock = json.loads(LOCK.read_bytes())
    check(lock["protocol_commit"] == PROTOCOL, "Protocol commit")
    check(lock["frozen_files"] == frozen_files(), "Locked source or methodology changed")
    check(lock["methods"] == list(METHODS) and lock["official"] == "median6", "Locked methods")
    check(sha(encode(lock["january_2027"])) == lock["january_2027_sha256"], "January digest")
    validate(lock["january_2027"], FUTURE)
    for key, targets in SPLITS.items():
        data = lock["history"][key]
        check(data["origins"] == len(targets) and data["class_months"] == 3 * len(targets), key)
        check(sum(data["horizon_counts"].values()) == len(targets), key)
        check(data["first"] == ym(targets[0]) and data["last"] == ym(targets[-1]), key)
    return lock


def history(root: Path = ROOT, rebuild=False):
    inputs = json.loads(INPUTS.read_bytes())
    if rebuild:
        extract(root, inputs)
    panel = read_panel(root, inputs["panel_sha256"])
    check(len(panel) == LAST + 1, "Panel length mismatch")
    return panel


def regenerate(panel):
    requested = [t for targets in SPLITS.values() for t in targets] + [FUTURE]
    by_month = dict(zip(requested, predict(panel, requested), strict=True))
    split_rows = {key: [by_month[t] for t in targets] for key, targets in SPLITS.items()}
    return build(split_rows, by_month[FUTURE]), split_rows


def verified(root: Path = ROOT, rebuild=False):
    """Recreate every forecast before scoring, with no reliance on saved predictions."""
    lock = public_check()
    panel = history(root, rebuild)
    generated, rows = regenerate(panel)
    check(
        pretty(generated) == LOCK.read_bytes() and generated == lock, "Prediction digest mismatch"
    )
    for key, values in rows.items():
        (root / "work" / f"{key}.jsonl").write_bytes(predictions_bytes(values))
    return panel, rows, lock["january_2027"]
