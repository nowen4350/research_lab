"""Replay paid-runtime examples and compare with the published BEA projection."""

import argparse
import json
from pathlib import Path

import scarcity
from bottleneck_data import HERE, INDUSTRIES, production
from emergency import standard

from data.evidence import read

RESULT = HERE / "scarce180.json"
SOURCES = HERE / "bottleneck-files.json"


def certificates(apps, offers, plan):
    """Hold the question constant for Lean. Require the full input vector where it matters."""
    base = apps["free"]["base"]
    inputs = apps["priced"]["inputs"]
    free = apps["free"]["inputs"]
    if free != {**inputs, "build": 0} or inputs["workflows"] < 51:
        raise ValueError("Different workflows or fee treatment")

    def slots(case):
        machine, minutes = scarcity.LIMITS[case]
        return min(machine, minutes // inputs["minutes"])

    rows = {
        "workflows": [
            inputs["requests"],
            inputs["gross"] - inputs["execution"],
            inputs["build"] + inputs["deployment"],
            free["deployment"],
            slots("base"),
            base["tools"],
            base["value"],
        ],
        "extra": [slots("one_extra_task"), apps["free"]["one_extra_task"]["value"]],
        "base_game": [scarcity.REFUSAL, scarcity.DENIAL_COST, scarcity.ASK_COST, scarcity.PRIZE],
        "material_limit": [plan["stations"], plan["materials"]],
    }
    if base["requests"] != slots("base") or apps["priced"]["base"]["tools"]:
        raise ValueError("Activation witness changed")
    for case in ("displacement", "both_fit"):
        offer = offers[case]
        old, new = offer["projects"]
        if (
            old["build"]
            or old["benefit"] - old["run"] != 10
            or new["benefit"] - new["run"] != 12
            or [old["slots"], new["slots"]] != [2, 1]
            or old["review"] + new["review"] > offer["review"]
        ):
            raise ValueError("Proof requires independent use and sufficient review")
        rows[case] = [offer["available"] - 1, offer["available"], new["build"]] + [
            offer[regime][stock]["value"]
            for regime in ("priced", "free")
            for stock in ("without", "with")
        ]
    ids = {"no_demand": 0, "concession": 1, "denial": 2}
    rows["outcomes"] = [
        ids[offers[case]["free"][kind]]
        for case, kind in [
            ("time_also_missing", "outcome"),
            ("limited", "outcome"),
            ("uptake", "outcome"),
            ("uptake", "high_refusal"),
            ("uptake", "no_value_from_harm"),
        ]
    ]
    rows["harm"] = [offers[k]["free"]["loss"] for k in ("time_also_missing", "limited", "uptake")]
    return rows


def firms(ledger):
    """A company total must be present in the indicated report, including sign."""
    companies = ledger["companies"]
    if set(companies) != {"Cloudflare", "Microsoft"}:
        raise ValueError("Expected two consolidated earnings tables")
    for company in companies.values():
        checks = ledger["documents"][company["source"]]["checks"]
        for tag in ("revenue", "cost_of_revenue", "rd", "operating_income"):
            x = company[tag]
            pattern = f"{x:,}" if x >= 0 else f"({-x:,})"
            if not any(pattern in entry["text"] for entry in checks):
                raise ValueError(f"No check for {tag} in {company['source']}")
    return scarcity.firm_cost(companies)


def build(root):
    reference = read(SOURCES)
    data = read(RESULT)["production"] if root is None else production(root / "collections")
    if set(data) != {"software", "hosting"} or any(
        v["complete_embodied"] != 402
        or set(v["selected"]) != set(INDUSTRIES)
        or not (0 < v["complete_direct"] < 402 and 0 < v["under_1pct"] < 402)
        for v in data.values()
    ):
        raise ValueError("Check BEA coverage")
    apps = scarcity.software()
    comparisons = scarcity.offers()
    plan = standard()["limited_input"]["plan"]
    return {
        "software": apps,
        "limits": {k: list(v) for k, v in scarcity.LIMITS.items()},
        "offers": comparisons,
        "companies": firms(reference),
        "production": data,
        "certificates": certificates(apps, comparisons, plan),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--check", action="store_true", help="Recheck public inputs and model choices"
    )
    mode.add_argument("--root", type=Path, help="Offline input root with collections/")
    parser.add_argument("--write", type=Path, help="Write a separate comparison file")
    args = parser.parse_args()
    if args.write and not args.root:
        parser.error("--write needs the input collection")
    results = build(args.root)
    if args.write:
        args.write.write_text(json.dumps(results, sort_keys=True, indent=2, allow_nan=False) + "\n")
    elif results != read(RESULT):
        raise ValueError("Changed scarce input comparisons")
    print(
        "Checked 4 workflow prices at 5 limits, 5 portfolio comparisons, 2 firms and 8 proof rows."
    )
    if args.root:
        print("Recomputed 402 BEA projections per group and 6 earlier checks.")


if __name__ == "__main__":
    main()
