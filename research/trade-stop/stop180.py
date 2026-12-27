# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = ["numpy>=2.2,<3","scipy>=1.15,<2","duckdb==2.0.1","openpyxl==3.1.5"]
# ///

"""Replay the US production stress test. Private inputs are optional for the small checks."""

import argparse
import json
import os
from pathlib import Path

from stop180_inputs import HERE, materials, survey, verify

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"


def emit(name, values, path):
    raw = json.dumps(values, sort_keys=True, indent=2, allow_nan=False) + "\n"
    if path:
        path.mkdir(parents=True, exist_ok=True)
        (path / name).write_text(raw)
    elif (HERE / name).read_text() != raw:
        raise ValueError(f"Disagreement with {name}. Rebuild into a private directory to inspect.")
    print("Wrote" if path else "Matched", name, flush=True)


def evidence(root):
    from solar_battery import MANIFEST
    from stop180_lines import abrasives, industries, pv
    from stop180_routes import route_test, routes
    from stop180_trade import trade

    raw = root / "stop180/raw"
    data = industries(raw)
    cases = json.loads((HERE / "stop180-files.json").read_text())["abrasives"]
    print("Reconcile 8 April/October tapes", flush=True)
    data["trade"] = trade(root)
    print("Compare crude abrasive imports and actual 2018 production", flush=True)
    data["abrasives"] = abrasives(root, cases)
    print("Compare solar cell quantities by month, form, origin and definition", flush=True)
    data["cell_balance"] = pv(root)
    route = routes(root)
    panel = json.loads(MANIFEST.read_text())["files"]["solar.pdf"]["facts"]
    data["route_test"] = route_test(route, panel)
    for key, expected in data["cell_balance"]["cumulative_2026"].items():
        monthly = route["monthly_2026"][: int(key)]
        wt = sum(row["cspv_w"] for row in monthly)
        entries = sum(row["cspv_entry_w"] for row in monthly)
        if (wt, entries) != (expected["cspv_general_w"], expected["cspv_consumption_w"]):
            raise ValueError("Inconsistent cell quantities")
    data["routes"] = route
    return data


def worlds(root, observed, output):
    from figaro import read
    from stop180_certificates import certificates, thresholds
    from stop180_grid import MFG, comparisons, grid, run_once
    from stop180_portfolio import ledger
    from stop180_screen import forecast, validate_screen

    path = root / "stop180/raw"
    ratings, foreign, counts = survey(path / "criticality.zip")
    records = {
        y: materials(path / name, y)
        for y, name in [(2022, "EC2231BASIC.zip"), (2024, "2024-AIES31BASIC01.zip")]
    }
    cover = {
        y: foreign[:MFG] + [row["cover_days"] for row in rows.values()]
        for y, rows in records.items()
    }
    us = cover[2024]
    report = {
        "materials": records,
        "rating_counts": counts,
        "reference_by_trade_year": {},
        "alternative_cover_days": [round(x, 5) for x in foreign],
        "common_clocks": thresholds(),
    }
    for year, net in read(root / "trade-stop/v1/io.tsv.gz", [2022, 2023, 2024]):
        print("Test production with trade year", year, flush=True)
        if net.z.min() < 0 or net.final.min() < 0:
            raise ArithmeticError("Source has negative routes")
        report["reference_by_trade_year"][year] = run_once(net, ratings, us, foreign)
        if year != 2024:
            continue
        validate_screen(root, forecast(net, ratings, us, foreign))
        report["reference"] = run_once(net, ratings, us, foreign, trace=True)
        report["stock_bounds"] = ledger(net, ratings, records[2024])
        report["contrasts"] = comparisons(
            net, ratings, us, foreign, cover[2022], observed["trade"]["2024"]["equalization"]
        )
        emit("stop180-rates.json", certificates(net, records[2024], observed["abrasives"]), output)
        print("Run matched scenarios", flush=True)
        report["grid"] = grid(net, ratings, us, foreign)
    return report


def rebuild(root, output):
    from stop180_compare import compare

    print("Verified", verify(root, "source"), "data digests", flush=True)
    emit("stop180-validation.json", compare(root), output)
    data = evidence(root)
    emit("stop180-observed.json", data, output)
    model = worlds(root, data, output)
    emit("stop180.json", model, output)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, help="root containing the archived study directories")
    p.add_argument("--write", type=Path, help="save aggregate results to a separate directory")
    args = p.parse_args()
    if args.write and not args.data:
        p.error("Rebuilding aggregates requires --data")
    if args.data:
        rebuild(args.data, args.write)
    if not args.write:
        from stop180_checks import check

        check()


if __name__ == "__main__":
    main()
