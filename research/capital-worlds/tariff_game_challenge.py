"""Replay the separate reporting and exclusion challenge after the primary lock."""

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
    from tariff_game_challenge_predict import commitment, extend, primary
    from tariff_game_challenge_score import evaluate
    from tariff_game_grants import grant_test
    from tariff_game_score import score

    main = primary(root, saved)
    if rounded(score(main)) != read(RESULTS):
        raise ValueError("Different primary results")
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
        print("Primary and exclusion results, both commitments and 11 package checks reproduced")
    elif args.emit or args.saved or args.stress or args.awards:
        cli.error("Replay needs --root")
    result = read(RESULT)
    validate(result)
    print(
        "25 additional fits. Matched exclusion pairs",
        *(result["awards"][k]["matched"]["pairs"] for k in ("first", "second")),
    )
