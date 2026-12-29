"""Fast aggregate checks or an offline replay from pinned originals."""

import argparse
import json
import math
from pathlib import Path

from filing_inputs import HERE, inventory
from filing_lock import check_recipe, dump, run, scalar

RESULTS = ("forecast",)


def normalized(obj):
    if isinstance(obj, dict):
        return {k: normalized(v) for k, v in sorted(obj.items())}
    if isinstance(obj, (list, tuple)):
        return [normalized(v) for v in obj]
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise ValueError("Nonfinite output")
        return float(f"{obj:.10g}")
    if obj is None or isinstance(obj, (int, str)):
        return obj
    return normalized(scalar(obj))


def compact(obj, level=0):
    """Keep short aggregate vectors together for review."""
    inline = json.dumps(obj, allow_nan=False)
    if not isinstance(obj, dict) or 2 * level + len(inline) <= 105:
        return inline
    prefix = "  " * level
    inner = ",\n".join(
        prefix + "  " + json.dumps(k) + ": " + compact(v, level + 1) for k, v in obj.items()
    )
    return "{\n" + inner + "\n" + prefix + "}"


def validate(result):
    """Light checks. An exact replay additionally re-fits every model."""
    core = result["forecast"]
    if tuple(core["fields"]) != ("log_loss", "brier", "predicted_rate", "auc"):
        raise ValueError("Score labels changed")
    for name, total, eligible, matched, first in [
        ("development", 10814, 1665, 10715, 2869),
        ("held", 2869, 413, 2772, 737),
    ]:
        audit = core["audit"][name]
        tables = core[name]
        if (
            sum(audit["all"].values()) != total
            or audit["eligible_10"] != eligible
            or sum(audit["outside"].values()) != total - matched
            or tables["docs"]["n"] != matched
            or tables["grant"]["n"] != first
            or tables["file"]["n"] != eligible
            or tables["file"]["yes"] != audit["filed_10"]
            or audit["all"]["Granted"] - audit["outside"]["Granted"] != tables["docs"]["yes"]
            or tables["early"]["yes"] > tables["file"]["yes"]
            or tables["any"]["yes"] > tables["file"]["yes"]
        ):
            raise ValueError("Scope mismatch")
        for table in tables.values():
            if not table["values"] or not 0 < table["yes"] < table["n"]:
                raise ValueError("Missing comparison")
            for error, brier, mean, auc in table["values"].values():
                if not (error >= 0 and all(0 <= v <= 1 for v in (brier, mean, auc))):
                    raise ValueError("Invalid forecast metrics")
    if max(core["fitting"]["equilibrium"].values()) >= 1e-12:
        raise ValueError("Check equilibrium")
    comparisons = core["comparisons"]
    for task in ("file", "grant"):
        metrics = core["held"][task]["values"]
        entry = comparisons[task]
        for key in ("primary", "rival"):
            comp = entry[key]
            a, b = comp["models"]
            if abs(metrics[b][0] - metrics[a][0] - comp["gain"]) > 1e-8:
                raise ValueError("Reversed or inconsistent comparison")
        useful = (
            entry["primary"]["gain"] >= 0.01
            and entry["primary"]["hs4"]["delete"][0] > 0
            and entry["rival"]["gain"] > 0
        )
        if useful != entry["useful"]:
            raise ValueError("Decision threshold")
    if comparisons["joint"] != (comparisons["file"]["useful"] and comparisons["grant"]["useful"]):
        raise ValueError("Joint criterion")


def artifact(name):
    return HERE / f"filing-{name}.json"


def check():
    check_recipe()
    recorded = {name: json.loads(artifact(name).read_text()) for name in RESULTS}
    validate(recorded)
    return recorded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local"))
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--check", action="store_true")
    choice.add_argument("--pins", action="store_true")
    choice.add_argument("--emit", choices=RESULTS)
    args = parser.parse_args()
    if args.pins:
        print(dump({"files": inventory()}))
        return
    if args.check:
        check()
        print("Aggregate invariants, source recipe and lock chain verified")
        return
    generated = normalized(run(args.root, "score"))
    validate(generated)
    if args.emit:
        print(compact(generated[args.emit]))
        return
    check()
    for name in RESULTS:
        if artifact(name).read_text() != compact(generated[name]) + "\n":
            raise ValueError(f"Replay mismatch: {name}")
    print(f"Exact replay of two prediction locks and {len(RESULTS)} aggregate files")


if __name__ == "__main__":
    main()
