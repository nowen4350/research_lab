"""Check the reporting, exclusion and conditional allocation follow-ups."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

from tariff_game import close, rounded
from tariff_game_lock import HERE, RESULTS, digest, private

from data.evidence import read

RESULT = HERE / "bargaining-challenge.json"
LOCK = HERE / "bargaining-challenge-lock.json"
ALLOCATION = HERE / "bargaining-allocation.json"


def check_allocation(result):
    seal = read(HERE / "bargaining-allocation-lock.json")
    if (
        result["hashes"] != seal["hashes"]
        or any(
            hashlib.sha256((HERE / name).read_bytes()).hexdigest() != h
            for name, h in seal["files"].items()
        )
        or digest(seal["diagnostics"]) != seal["hashes"]["diagnostics"]
    ):
        raise ValueError("Different allocation inputs or predictions")
    for scheme, n in (("sector", 20), ("refit", 4)):
        diagnostic = seal["diagnostics"][scheme]
        if diagnostic["fits"] != n or not 0 <= diagnostic["max_gradient"] < 1e-6:
            raise ValueError("Allocation diagnostics")
    all_rows = result["all"]
    if (all_rows["n"], all_rows["strata"], all_rows["pairs"]) != (488, 148, 416):
        raise ValueError("Allocation population")
    parts = [result["constant"], result["varied"]]
    for key in ("n", "strata", "listed", "pairs"):
        if not all_rows[key] == sum(r[key] for r in parts) or min(r[key] for r in parts) <= 0:
            raise ValueError("Allocation partition")
    for row in [all_rows, *parts]:
        models = row["models"]
        if len(models) != 13 or set(models) != set(all_rows["models"]):
            raise ValueError("Allocation models")
        stable = True
        for name, model in models.items():
            low, high = model["omit_one"]
            gain = model["sector"] - models["game"]["sector"]
            if (
                not low - 1e-9 <= gain <= high + 1e-9
                or min(model["sector"], model["refit"]) < 0
                or not all(0 <= model[k] <= 1 for k in ("refit_rank", "sector_rank"))
            ):
                raise ValueError("Allocation comparison")
            if name in ("family", "pressure", "x", "x_pressure", "x_schedule"):
                stable &= low > 0 and gain > 0
        if row["stable_advantage"] != stable or models["uniform"]["sector_rank"] != 0.5:
            raise ValueError("Allocation criterion")
    for model, record in all_rows["models"].items():
        for k in ("sector", "refit", "sector_rank", "refit_rank"):
            weight = "pairs" if k.endswith("_rank") else "n"
            close(
                record[k], sum(p[weight] * p["models"][model][k] for p in parts) / all_rows[weight]
            )
    for k in ("sector", "refit", "sector_rank", "refit_rank"):
        close(parts[0]["models"]["pressure"][k], parts[0]["models"]["uniform"][k])
    pressure = result["exploration"]["by_pressure"].values()
    if sum(x["n"] for x in pressure) != 3836 or sum(x["listed"] for x in pressure) != 2314:
        raise ValueError("Pressure counts")
    close(
        sum(x["n"] * x["gain"] for x in pressure) / 3836,
        read(RESULTS)["forecast"]["sector"]["primary"]["gain"],
    )
    for pair in result["exploration"]["matches"].values():
        close(pair["difference"], (pair["immediate_only"] - pair["other_only"]) / pair["n"])


def check_lotteries(s):
    """Check restrictions implied by the menu inclusions, allowing rounding."""
    table = s["lotteries"]
    keys = ("single_exchange", "maximum", "critical_error")
    tol = 1e-8
    for name in ("base", "above", "common_scenarios"):
        for row in table[name].values():
            pair = row["single_exchange"]
            if row["maximum"] < max(0, pair) or abs(row["critical_error"] - max(0, pair / 4)) > tol:
                raise ValueError("Invalid lottery bound")
    for key in keys:
        for name in ("base", "above"):
            row = table[name]
            if (
                not row["common"][key]
                >= row["family"][key]
                >= row["product"][key]
                >= row["after"][key]
            ):
                raise ValueError("Price of rule flexibility")
        common = table["base"]["common"][key]
        joint = table["common_scenarios"]
        if any(
            not joint["all"][key] <= joint[k][key] <= common for k in ("information", "payoffs")
        ):
            raise ValueError("Price of calibration uncertainty")
        for rule in ("common", "family", "product", "after"):
            if table["above"][rule][key] > table["base"][rule][key]:
                raise ValueError("Restricted lottery improves")
        if key != "single_exchange":
            for rule, pure in (("common", "common"), ("product", "heterogeneous")):
                if table["base"][rule][key] + tol < s["packages"][pure][key]:
                    raise ValueError("Lottery excluded a feasible pure plan")
    cases = table["single_by_scenario"]
    if (
        set(cases) != {"no_channel", "broad", "full", "low_ceiling", "high_ceiling", "no_reward"}
        or any(not row["common"] >= row["product"] >= row["after"] for row in cases.values())
        or len(set(cases["no_reward"].values())) != 1
    ):
        raise ValueError("Different lottery scenarios")


def validate(result):
    lock = read(LOCK)
    if result["hashes"] != lock["hashes"] or any(
        hashlib.sha256((HERE / name).read_bytes()).hexdigest() != h
        for name, h in lock["files"].items()
    ):
        raise ValueError("Different challenge inputs or predictions")
    if (
        digest(result["diagnostics"]) != lock["hashes"]["diagnostics"]
        or sum(row.get("fits", 0) for row in result["diagnostics"].values()) != 25
    ):
        raise ValueError("Incomplete fits")
    for row in result["diagnostics"].values():
        if row.get("gradient", 0) >= 1e-6 or row.get("residual", 0) >= 1e-12:
            raise ValueError("Estimation or reporting diagnostics")
    for name, size in (("first", 180), ("second", 3198)):
        group = result["awards"][name]
        k = group["positive"]
        if not 0 < k < size or group["n"] != size or group["all"]["pairs"] != k * (size - k):
            raise ValueError("Exclusion population")
        if not 0 < group["matched"]["pairs"] <= group["all"]["pairs"]:
            raise ValueError("Empty award comparison")
        for key in ("matched", "all", "whole", "literal", "drop_partial"):
            item = group[key]
            if not item["pairs"] and key in ("whole", "drop_partial"):
                continue
            if (
                not 0 < item["compared_grants"] <= k
                or len(item["pooled"]) != 6
                or any(not 0 <= v <= 1 for v in item["pooled"].values())
            ):
                raise ValueError("Bad grant rank")
            close(item["inverse_pt"], 1 - item["pooled"]["pt"])
    s = result["estimates"]
    fit_check = result["restarts"]
    if (
        fit_check["checks"] != 30
        or not 0 <= fit_check["max_objective_gap"] < 1e-10
        or not 0 <= fit_check["max_index_gap"] < 1e-4
        or not 0 <= fit_check["max_gradient"] < 1e-6
    ):
        raise ValueError("Unstable training solutions")
    if len(s["models"]) != 7:
        raise ValueError("Missing alternate models")
    for name in ("rules", "value"):
        close(
            s["matched"][name]["gain"],
            s["models"][name + "_family"]["loss"] - s["models"][name + "_game"]["loss"],
        )
    for name in ("both_rules", "both_rules_above"):
        item = s[name]
        if not 0 <= item["positive"] <= item["pairs"] == item["products"] * (item["products"] - 1):
            raise ValueError("Both-rule comparison")
    common = s["packages"]["common"]
    for name in ("above", "within", "heterogeneous"):
        smaller = s["packages"][name]
        if any(not 0 <= smaller[k] <= common[k] for k in ("maximum", "critical_error")):
            raise ValueError("Tighter package menu improved the guarantee")
    if (
        s["milp_checks"] != 11
        or common["maximum"] < s["both_rules"]["minimum_at_best_pair"]
        or common["critical_error"] + 1e-9 < s["both_rules"]["minimum_at_best_pair"] / 4
    ):
        raise ValueError("Incomplete package check")
    check_lotteries(s)
    for case in s["reveal"].values():
        if (
            case["free_b_error"] > case["common_b_error"]
            or sum(case[k] for k in ("low_only", "high_only", "both", "neither"))
            != common["families"]
            or any(
                not 0 <= x <= y <= common["products"]
                for x, y in case["minimum_exceptions"].values()
            )
        ):
            raise ValueError("Invalid revealed-choice counts")


def recompute(root, awards, saved, stress):
    from tariff_game_allocation_score import allocate
    from tariff_game_challenge_predict import commitment, extend, primary
    from tariff_game_challenge_score import evaluate, restarts
    from tariff_game_grants import grant_test
    from tariff_game_score import score

    main = primary(root, saved)
    if rounded(score(main)) != read(RESULTS):
        raise ValueError("Different primary results")
    if allocate(main) != read(ALLOCATION):
        raise ValueError("Different conditional allocations")
    if stress:
        with gzip.open(private(stress).parent / "challenge.json.gz") as f:
            extra = json.load(f)
    else:
        extra = extend(main, root)
    seal = read(LOCK)
    if commitment(extra) != seal:
        raise ValueError("Different challenge inputs or predictions")
    return {
        "hashes": seal["hashes"],
        "diagnostics": extra["diagnostics"],
        "awards": rounded(grant_test(root, awards, main["rows"], extra["exclusion"])),
        "estimates": rounded(evaluate(main, extra)),
        "restarts": restarts(main),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path)
    cli.add_argument("--awards", type=Path, help="Separate directory of 10 notices and annexes")
    cli.add_argument("--saved", type=Path)
    cli.add_argument("--stress", type=Path)
    cli.add_argument("--emit", action="store_true")
    args = cli.parse_args()
    if args.root:
        source = args.awards or args.root / "tariff-game/v1/awards"
        data = recompute(args.root, source, args.saved, args.stress)
        validate(data)
        if args.emit:
            print(json.dumps(data, allow_nan=False, indent=2))
            raise SystemExit
        if data != read(RESULT):
            raise ValueError("Different challenge results")
        print("Reproduced three commitments and score records, 30 restarts and 11 package checks")
    elif args.emit or args.saved or args.stress or args.awards:
        cli.error("Replay needs --root")
    result = read(RESULT)
    validate(result)
    check_allocation(read(ALLOCATION))
    print(
        "25 additional fits. Matched exclusion pairs",
        *(result["awards"][k]["matched"]["pairs"] for k in ("first", "second")),
    )
    print("24 conditional fits. 148 strata, 488 products and 416 pairs")
