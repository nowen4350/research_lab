"""Check aggregate tariff results or replay the private decision reconstruction."""

import argparse
import gzip
import json
import math
from pathlib import Path

from tariff_game_decision import ERRORS, interval
from tariff_game_lock import HERE, RESULTS, SCHEMES, SEAL, hashes, private

from data.evidence import read


def rounded(obj):
    if isinstance(obj, dict):
        return {k: rounded(v) for k, v in obj.items()}
    if isinstance(obj, (tuple, list)):
        return [rounded(v) for v in obj]
    return round(float(obj), 10) if isinstance(obj, float) else obj


def close(x, y):
    if not math.isclose(x, y, rel_tol=0, abs_tol=1e-9):
        raise ValueError("Inconsistent aggregate", x, y)


def check_forecast(f, seal):
    previous = read(HERE / "target-results.json")
    n = read(HERE / "target-prediction.json")["sample"]["products"]
    actual = previous["coverage"]["sample"]
    if n != 3836 or f["outcomes"] != [
        n - actual["named"],
        actual["early"],
        actual["deferred_only"],
    ]:
        raise ValueError("Outcome counts")
    for scheme in SCHEMES:
        diag = seal["diagnostics"][scheme]
        folds = diag["folds"]
        if (
            len(folds) != (1 if scheme == "refit" else 5)
            or diag["fits"] != 12 * len(folds)
            or sum(k for _, k, _ in folds) != n
            or any(min(train, test) <= 0 for train, test, _ in folds)
            or (scheme == "industry" and any(overlap for _, _, overlap in folds))
            or diag["observed_equal"] != 2 * n
            or not 0 <= diag["max_gradient"] < 1e-6
            or not 0 <= diag["max_residual"] < 1e-12
        ):
            raise ValueError("Fit or fold diagnostics")
        models = f[scheme]["models"]
        if len(models) != 15 or set(models) != set(f["sector"]["models"]):
            raise ValueError("Missing comparison")
        for m in models.values():
            if not 0 <= m["brier"] <= 2 or any(not (0 <= x < math.inf) for x in m.values()):
                raise ValueError("Invalid score")
            close(m["loss"], m["named"] + m["timing"] * actual["named"] / n)
        if scheme != "refit":
            t = f[scheme]["primary"]
            close(t["gain"], models["family"]["loss"] - models["game"]["loss"])
            low, high = t["omit_one"]
            if (
                not low <= t["gain"] <= high
                or t["passes"] != (t["gain"] >= 0.01 and low > 0)
                or sum(t["better_equal_worse"]) != f["chapters"]
            ):
                raise ValueError("Invalid threshold or omission range")
    by_fold = f["sector"]["folds"]
    close(sum(x["gain"] * x["n"] for x in by_fold) / n, f["sector"]["primary"]["gain"])
    for test in ("named", "early", "timing", "detailed"):
        table = f["sector"]["ranking"][test]
        if test == "detailed":
            if table["pairs"] != 416 or table["pooled"]["history"] != 0.5:
                raise ValueError("History-matched comparisons")
        else:
            old = previous["matched"][test]
            if any(table[k] != old[k] for k in ("pairs", "chapters", "products")):
                raise ValueError("Previous comparison changed")
            for key in ("equal", "pooled"):
                if abs(table[key]["trade"] - old[key]["trade"]) > 5.1e-9:
                    raise ValueError("Trade ranking")
        for k in ("equal", "pooled"):
            if set(table[k]) != set(models) | {"trade"} or not all(
                0 <= x <= 1 for x in table[k].values()
            ):
                raise ValueError("Invalid rank")


def check_policy(p, seal):
    n = p["products"]
    if n <= 0 or n != seal["diagnostics"]["sector"]["delayed"]:
        raise ValueError("Decision population")
    counts = ("responsive_only", "frozen_only", "neither", "both")
    for group in ("low", "high", "known", "ex_ante"):
        row = p[group]
        if (
            row["n"] != n * (2 if group == "known" else 1)
            or sum(row[k] for k in counts) != row["n"]
        ):
            raise ValueError("Delay partition")
        close(row["mean_cost"][0][1], row["mean_cost"][1][1])
        opposite = row["responsive_only"] + row["frozen_only"]
        for e in ERRORS:
            box = row["error"][str(e)]
            if not 0 <= box["opposite"] <= opposite:
                raise ValueError("Inconsistent robust disagreements")
            opposite = box["opposite"]
            if any(a + b > row["n"] for a, b in zip(box["support"], box["reject"], strict=True)):
                raise ValueError("Support and rejection overlap")
    if any(p["known"][k] != p["low"][k] + p["high"][k] for k in counts):
        raise ValueError("Priority counts")
    for i, name in enumerate(("responsive", "frozen")):
        c = p["composition"][name]
        for a, b in zip(interval(p["known"]["mean_cost"][i]), c["linked_ex_ante"], strict=True):
            close(a, b)
        if not (
            0 <= c["positive_all_states"] <= c["positive"] <= c["ordered_pairs"] == n * (n - 1)
            and c["maximum_total_savings"] + 1e-9 >= max(c["best"], 0)
        ):
            raise ValueError("Invalid pressure exchanges")
        for j, step in enumerate(p["responses"][name]):
            close(step["loss"], p["ex_ante"]["mean_cost"][i][j])
    if p["responses"]["responsive"][1] != p["responses"]["frozen"][1]:
        raise ValueError("Observed move mismatch")
    info = p["information"]["game"]
    if (
        info["access"] != 180
        or not 0 < info["expected_revelations"] < info["expected_attempts"] < 180
    ):
        raise ValueError("Reporting channel")


def validate(result):
    seal = read(SEAL)
    if seal["files"] != hashes() or result["sha256"] != seal["sha256"]:
        raise ValueError("Prediction lock mismatch")
    check_forecast(result["forecast"], seal)
    check_policy(result["policy"], seal)


def recompute(root, saved):
    from tariff_game_inputs import rebuild
    from tariff_game_predict import predict
    from tariff_game_score import score

    if saved:
        with gzip.open(private(saved)) as f:
            bundle = json.load(f)
    else:
        bundle = predict(*rebuild(root))
    return rounded(score(bundle))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    source = cli.add_mutually_exclusive_group()
    source.add_argument("--root", type=Path, help="Verified original input root")
    source.add_argument("--saved", type=Path, help="Directory of private sealed predictions")
    cli.add_argument("--emit", action="store_true", help="Print rebuilt aggregates as JSON")
    args = cli.parse_args()
    if args.root or args.saved:
        rebuilt = recompute(args.root, args.saved)
        validate(rebuilt)
        if args.emit:
            print(json.dumps(rebuilt, indent=2, allow_nan=False))
            return
        if rebuilt != read(RESULTS):
            raise ValueError("Rebuilt aggregates differ")
        print(
            "Reproduced all scores and continuation costs from",
            "25 inputs" if args.root else "sealed predictions",
        )
    elif args.emit:
        cli.error("--emit requires --root or --saved")
    result = read(RESULTS)
    validate(result)
    f, p = result["forecast"], result["policy"]
    print(sum(f["outcomes"]), "products in", f["chapters"], "chapters, 15 alternatives, 3 samples")
    print("Held-sector gain", f["sector"]["primary"]["gain"], "nats per product")
    print(
        p["known"]["n"],
        "delayed product-states,",
        p["known"]["responsive_only"],
        "support only responsive delay",
    )


if __name__ == "__main__":
    main()
