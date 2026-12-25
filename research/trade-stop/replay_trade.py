"""Recheck published aggregates or rebuild them with the archived inputs.

Numerical allocations and general equilibrium counterexamples use the separate
PEP 723 environment in market.py. No network side effects in either replay.
"""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

import chains
import commerce
import cooling
import disruption
import factories
import gas_quality
import investment
import iran
import molecules
import plant
import predictions
import recall_benchmark
import refiners
import refrigerants
import service_rules
import survey
import tariff
import tariff_rules
import temperature

from data.evidence import anchors, read

HERE = Path(__file__).parent
LOCKS = {
    "windows": ("predictions.py", "disruption"),
    "service": ("service_rules.py", "survey"),
    "export": ("export_test.py", "commerce"),
    "factory": ("factory_rules.py", "factories"),
    "tariff": ("tariff_rules.py", "tariff"),
    "allocation": ("allocation_rules.py", "refiners"),
}


def saved(key):
    return read(HERE / f"{key}.json")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def same(key, value):
    def encode(obj):
        return json.dumps(obj, sort_keys=True, allow_nan=False)

    require(encode(saved(key)) == encode(value), f"Recheck {key}.json")
    print(f"  matched {key}.json", flush=True)
    return value


def files():
    docs = saved("files")["documents"]
    sources = saved("iran-inputs")["files"]
    oil = {r["file"]: r for r in sources}
    require(len(oil) == len(sources) == 23 and not docs.keys() & oil.keys(), "Oil input inventory")
    require(
        len(docs) == 251 and sum(len(e.get("checks", [])) for e in docs.values()) == 107,
        "Study file inventory",
    )
    docs |= oil
    for name, r in docs.items():
        u = urlsplit(r["url"])
        require(
            re.fullmatch(r"[A-Za-z0-9._-]+", name)
            and ".." not in name
            and u.scheme == "https"
            and u.hostname
            and not u.username
            and not u.password
            and re.fullmatch("[0-9a-f]{64}", r["sha256"])
            and r["bytes"] > 0,
            name,
        )
    require(
        docs[recall_benchmark.RAW]["sha256"] == saved("recall_lock")["raw_sha256"],
        "Recall source mismatch",
    )
    require(
        {r["post"]["cmdCode"] for r in docs.values() if "post" in r} == set(factories.LABELS),
        "Thai reports",
    )
    return docs


def shared_inputs(previous, current):
    """A digest can occur under several requests, including empty responses."""
    same_request, different = set(), set()
    for name, item in current.items():
        for prior, old in previous.items():
            if item["sha256"] == old["sha256"]:
                key = ("url", "post")
                group = same_request if all(item.get(k) == old.get(k) for k in key) else different
                group.add((name, prior))
    return same_request, different


def overlap(docs):
    prior = read(HERE.parent / "leverage/files.json")["documents"]
    repeated, other = shared_inputs(prior, docs)
    require(
        repeated
        == {
            ("composition.pdf", "epa-components.pdf"),
            ("hub.html", "epa.html"),
            *(
                (k, k)
                for k in (
                    "epa25.xlsx",
                    "reclaim.xlsx",
                    "items2023.json",
                    "items2024.json",
                    "items2025.json",
                )
            ),
        }
        and other
        == {
            ("partner-704-X-2024.json", "mag202505.json"),
            ("partner-704-X-2024.json", "mag202608.json"),
            ("partner-704-X-2025.json", "mag202604.json"),
        },
        "Recheck shared requests with the leverage study",
    )
    return {name for name, _ in other}


def archive(root):
    docs = files()
    for name in overlap(docs):
        page = read(root / name)
        require(page["data"] == [] and page["count"] == 0, f"Unexpected trade rows in {name}")
    print("  matched 7 repeated requests and 3 cross-request pairs with no observations")
    for name, record in docs.items():
        path = root / name
        with path.open("rb") as f:
            require(
                path.stat().st_size == record["bytes"]
                and hashlib.file_digest(f, "sha256").hexdigest() == record["sha256"],
                f"Archive changed at {name}",
            )
        if record.get("checks"):
            anchors(path, record, compact=True)
    print(f"  matched {len(docs)} input digests and 107 source passages", flush=True)


def locks(folder=HERE):
    def sha(value):
        return hashlib.sha256(value).hexdigest()

    for suffix in ("-lock.json", "-protocol.md"):
        require(
            {f.name.removesuffix(suffix) for f in folder.glob("*" + suffix)} == LOCKS.keys(),
            "Unknown protocol or digest",
        )
    statuses = Counter()
    for key, (scorer, table) in LOCKS.items():
        record = read(folder / f"{key}-lock.json")
        pred = record["predictions"]
        require(
            set(record["files"]) == {f"{key}-protocol.md", scorer}
            and pred
            and sha(json.dumps(pred, sort_keys=True).encode()) == record["prediction_sha256"],
            f"Prediction mismatch for {key}",
        )
        for file, digest in record["files"].items():
            require(sha((folder / file).read_bytes()) == digest, f"Changed frozen {file}")
        scores = read(folder / f"{table}.json")["decisions"]
        require(scores.keys() == pred.keys(), f"Different decision roster for {key}")
        statuses.update(scores.values())
    require(statuses == {"pass": 8, "fail": 7, "open": 2}, "Check decision changes")
    print("  Six locks, 8 passed, 7 failed and 2 open. Separate recall lock.", flush=True)


def decisions():
    d = saved("disruption")
    e = d["goods"]
    g = d["gas"]["windows"]
    pair = e["may_july"]["2025"]
    require(
        e["months"] == 58
        and d["decisions"]
        == predictions.decide(
            pair[disruption.EQUIPMENT], pair[disruption.COMPRESSOR], g["early"], g["late"]
        ),
        "Disruption tests",
    )
    same("cooling", cooling.run(e))
    q = saved("gas_quality")
    replacement = q["spanish_balance"]["2026-08"]["lng"]
    a, b = g["early"], g["late"]
    limits = q["lagged_reporting_gj"]
    require(
        b["after"] * a["base"] < a["after"] * b["base"] < (b["after"] + replacement) * a["base"]
        and replacement < limits["minimum_added_to_reach_95"],
        "Spanish sensitivity",
    )
    t = saved("tariff")
    require(
        t["coverage"]["months"] == 34 and t["coverage"]["rows"] == 5013, "Incomplete tariff detail"
    )
    y = t["periods"]
    annual = y["2025-12"]["self"]["TH"] - y["2024-12"]["self"]["TH"]
    end = y["2026-10"]["self"]
    recent = end["TH"] - y["2025-10"]["self"]["TH"]
    require(
        t["decisions"]
        == tariff_rules.classify(annual, recent, (end["TH"], end["total"] - end["CN"])),
        "Tariff decisions",
    )
    for yr in ("2025", "2026"):
        require(
            t["shocks"][yr]["delayed_minimum_stock_all"]
            == saved("cooling")["841510"][yr]["expand_25_march"]["required_opening"],
            "Calendar disagreement",
        )
    for y, row in t["seasonal"].items():
        observed = row[y]
        sales = dict(enumerate(observed["window_sales_nov_sep"], -1))
        receipts = dict(enumerate(observed["arrivals"], 1))
        for k, out in observed["limit"].items():
            x = {m: s * int(k) // 1000 for m, s in sales.items()}
            maximum, _, _ = tariff.shipment_matching.assign(x, receipts, 1, 2)
            require(maximum + out["minimum_short"] == sum(receipts.values()), "Delay cover")
    b = saved("factories")
    require(b["observations"] == 724, "Factory scope")
    for r in b["products"].values():
        for end, before in (("2025-12", "2024-12"), ("2026-10", "2025-10")):
            require(factories.changes(r[before], r[end]) == r["change_" + end], "Stock break")
    s = saved("survey")
    weighted = s["2024_preliminary"]["weighted"]
    keys = ("low_std", "high_std", "b_million", "e_million", "long_million", "only_million")
    require(
        s["decisions"] == service_rules.decisions(*(weighted[k]["estimate"] for k in keys)),
        "Household tests",
    )
    c = saved("recall_results")
    require(
        c["lock"] == saved("recall_lock")
        and c["test_notices"] == 1301
        and c["label_status"] == {"labelled": 1295, "missing": 5, "unparsed": 1},
        "Recall denominator",
    )


def balances():
    panel = saved("refiners")
    for j, phase in enumerate(("onset", "persistence")):
        n = sum(row[j]["use_greater"] for row in panel["panel"].values())
        primary = panel["sensitivity"]["5"][j]
        require(
            n == primary["higher_use_retention"]
            and 2 * n > primary["comparable"] == 7
            and panel["decisions"][phase] == "pass",
            "Refiner votes",
        )
    for unit in ("KTONS", "KBBL"):
        proxy = panel["korea"]["jodi"][unit]["proxy"]
        require(proxy["TOTEXPSB"]["pct"] < proxy["TOTDEMO"]["pct"] < 100, "Korea quantities")
    require(panel["missing_or_large_statistical_swing"] == ["LT"], "Country sensitivity")
    oil = saved("iran")
    b = oil["nine_months_mb"]
    gap = b["supply_gap"]
    require(
        abs(gap - b["gulf_loss"] + b["elsewhere"]) < 0.002
        and abs(gap - b["lower_use"] - b["planned_build"] - b["actual_draw"]) < 0.002,
        "Implied draw balance",
    )
    s = oil["observed_stock_check_mb"]
    require(
        len(s) == 5 and [d for d, r in s.items() if abs(r["difference"]) > 50] == ["2026-09"],
        "Provisional oil tolerance changed",
    )
    for r in s.values():
        require(
            abs(r["eia_implied_draw"] - r["iea_observed_draw"] - r["difference"]) < 0.002
            and (r["provisional_50mb"] == "pass") == (abs(r["difference"]) <= 50),
            "Provisional oil check",
        )
    outside = oil["named_outside"]
    require(
        len(outside["country_deltas"]) == 22
        and abs(outside["net"] + outside["unallocated"] - b["elsewhere"] / 275) < 0.002,
        "Separate unassigned output",
    )
    cutoff = oil["draw_sensitivity"]["half_use_cutoff_mb"]
    require(
        abs(cutoff - gap / 2 + b["planned_build"]) < 0.002
        and b["actual_draw"] < cutoff < s["2026-11"]["iea_observed_draw"],
        "Draw sensitivity",
    )


def ordered(items):
    return all(a <= b for a, b in zip(items, items[1:], strict=False))


def allocations():
    book = saved("market")
    boxes = 0
    for year in ("2022", "2023", "2024"):
        x = book[year]
        a = x["audit"]
        require(
            a["areas"] == 50
            and a["sectors"] == 64
            and a["positions"] == 3200
            and a["balance_error_max_million"] == 0,
            "Unbalanced accounts",
        )
        for case, cty, experiment in (
            ("CN_0", "CN", "direct"),
            ("US_0", "US", "direct"),
            ("US_25", "US", "outside_loss_25"),
        ):
            grid = x["compatibility"][case]["floor_pct_by_extra_pct"]
            for row in grid.values():
                require(ordered([row[str(j)] for j in (0, 10, 25, 50, 100)]), "Extra acceptance")
            for v in grid["0"]:
                require(ordered([grid[j][v] for j in ("0", "0.1", "1")]), "Coverage rule")
            rates = x["local"][cty]["scenarios"]
            require(rates["normal"] == {"basket": 100, "aggregate": 100}, "Normal reproduction")
            q = rates[experiment] | {"qualified": grid["0.1"]["10"]}
            require(max(q.values()) == q["aggregate"], "Objective order")
            for label, pct in q.items():
                low, high = x["certified_ppb"][case][label]
                require(
                    0 <= low <= high <= 10**9
                    and high - low <= 2
                    and low - 51 <= pct * 1e7 <= high + 51,
                    f"Allocation bounds {year} {case} {label}",
                )
                boxes += 1
        for trace in x["tracing"].values():
            require(trace["max_residual_ppb"] < 0.001, "Unresolved trace")
            for estimate in trace["ordered_final_pct"].values():
                require(abs(sum(estimate.values()) - 2 * estimate["any"]) < 0.00003, "Origin paths")
    bounds = book["order_bounds"]
    require(
        bounds["scale"] == 10**12
        and set(bounds["cases"])
        == {
            f"{cty}_{policy}_{order}"
            for cty in ("US", "CN")
            for policy in ("normal", "direct")
            for order in ("unchanged", "C24", "C27", "C28", "C30")
        },
        "Order coverage",
    )
    for key, case in bounds["cases"].items():
        cty, policy, order = key.split("_")
        record = book["2024"]["local"][cty]["minimum_capacities"][policy][order]
        ratios = case["ratios"]
        new = case["new_thousand_units"]
        require(
            0 < case["rounds"] <= 600
            and 0 <= case["max_width"] <= 7
            and ratios.keys() == set(record["top_classes"]) | ({order} - {"unchanged"})
            and new.keys() == record["zero_base_required_million"].keys()
            and all(0 <= a <= b <= a + case["max_width"] for a, b in ratios.values())
            and all(0 < a <= b for a, b in new.values()),
            f"Order limits {key}",
        )
        for name, value in record["top_classes"].items():
            lo, hi = ratios[name]
            require(lo - 500000 <= value * bounds["scale"] <= hi + 500000, f"Ratio {key} {name}")
        for name, value in record["zero_base_required_million"].items():
            lo, hi = new[name]
            require(lo - 5e6 <= value * 1000 * bounds["scale"] <= hi + 5e6, f"Level {key} {name}")
    world = book["world"]
    require(
        sum(len(v) for v in world.values()) == 19
        and all(0 <= r["common"] <= r["total"] <= 100 for r in world.values()),
        "Global order",
    )
    runs = book["waves"]
    require(len(runs) == 3 and all(len(r) == 18 for r in runs.values()), "Wave grid")
    for row in runs.values():
        for path in row.values():
            require(
                [r["round"] for r in path["series"]] == [1, 2, 3, 6, 12]
                and all(
                    0 <= v <= 100
                    for r in path["series"]
                    for metric in ("orders_pct", "mean_to_date_pct")
                    for v in r[metric].values()
                ),
                "Round coverage",
            )
        for floor in ("0.0", "0.001", "0.01"):
            first = [r["series"][0] for name, r in row.items() if name.startswith(floor + "_")]
            require(len(first) == 6 and all(r == first[0] for r in first), "Same starting batch")
    print(f"  Cross-checked {boxes} local bounds, 20 orders, 19 joint results and 54 paths.")


def rebuild(root):
    archive(root)
    d = same("disruption", disruption.run(root))
    same("gas_quality", gas_quality.run(root, d["gas"]))
    for key, fn in (
        ("temperature", temperature.run),
        ("commerce", commerce.run),
        ("factories", factories.run),
        ("survey", survey.run),
        ("plant", plant.run),
        ("refrigerants", refrigerants.run),
        ("chains", chains.run),
        ("iran", iran.build),
        ("refiners", refiners.run),
        ("recall_results", recall_benchmark.replay),
    ):
        same(key, fn(root))
    same("tariff", tariff.run(root, d["goods"]))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, help="Directory with archived inputs")
    root = cli.parse_args().data
    overlap(files())
    locks()
    decisions()
    balances()
    allocations()
    same("molecules", molecules.run())
    same("chains", chains.run())
    same("investment", investment.run())
    if root is not None:
        rebuild(root)


if __name__ == "__main__":
    main()
