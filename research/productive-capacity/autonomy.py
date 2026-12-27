"""Production, simulated decisions and service demand after software disappears.

All toy models are deterministic or exact finite counts. No assumed industry prior.
"""

import argparse
import json
import logging
import re
import xml.etree.ElementTree as ET
from math import comb, log
from pathlib import Path

from bottleneck_data import HERE, verify
from pypdf import PdfReader
from robotics import CYCLES_PER_HOUR, JOBS

from data.evidence import normalized, read

LEDGER = HERE / "autonomy-files.json"
RESULT = HERE / "autonomy.json"
WORLDS = ("stock", "flow", "scalable")


def build(world, orders):
    """One new unit per working unit, subject to a complete input bundle."""
    if world not in WORLDS:
        raise ValueError("Choose one supply rule")
    active, inventory = 1, 7
    path = [active]
    for ask in orders:
        if type(ask) is not int or ask < 0:
            raise ValueError("Orders count whole additional units")
        possible = {"stock": inventory, "flow": 4, "scalable": active}[world]
        added = min(ask, active, possible)
        if world == "stock":
            inventory -= added
        active += added
        path.append(active)
    return path


def capacity():
    orders = [2**t for t in range(10)]
    paths = {world: build(world, orders) for world in WORLDS}
    tests = [[build(world, [1, 2, 4, order])[-1] for world in WORLDS] for order in range(9)]
    first = next(i for i, row in enumerate(tests) if len(set(row)) == len(WORLDS))
    low, high = min(p[-1] for p in paths.values()), max(p[-1] for p in paths.values())
    return paths, {
        "fourth_order": first,
        "fourth_stocks": tests[first],
        "midpoint": (high + low) / 2,
        "worst_absolute_error": (high - low) / 2,
        "ratio": high / low,
    }


def scores(good, false_winner):
    """A portfolio of 1,000 abstract alternatives measured in points."""
    if type(good) is not int or not 0 < good < 1000 or type(false_winner) is not bool:
        raise ValueError("Check portfolio size or outlier flag")
    truth = [100] * good + [0] * (1000 - good)
    proxy = truth.copy()
    if false_winner:
        proxy[-1] = 101
    return truth, proxy


def search(n, size=1000, good=10, errors=1):
    """Select the highest score among n distinct, uniformly sampled alternatives.

    False winners outrank all good choices, which outrank inert choices.
    A second independent check, when present, gets only the two highest scores.
    """
    if (
        any(type(x) is not int for x in (n, size, good, errors))
        or not 1 <= n <= size
        or min(good, errors, size - good - errors) < 0
    ):
        raise ValueError("Invalid portfolio or sample")
    total = comb(size, n)
    inert = size - good - errors
    empty = comb(inert, n)
    one = comb(size - errors, n) - empty
    backup = errors * (comb(size - errors, n - 1) - comb(inert, n - 1))

    def pct(count):
        return round(100 * count / total, 6)

    return {
        "sim_pass_pct": pct(total - empty),
        "winner_good_pct": pct(one),
        "good_in_first_two_pct": pct(one + backup),
        "perfect_simulator_pct": pct(total - comb(size - good, n)),
    }


def lighting(folder):
    """Three endpoints on the same printed axes, in year-2000 pounds and klm h."""
    text = normalized(PdfReader(folder / "light.pdf").pages[12].extract_text())
    rows = {}
    for line in re.finditer(r"\b(1800|1900|2000) ([\d,.]+) [\d,]+ [\d,]+ ([\d,.]+)", text):
        year, price, use = [x.replace(",", "") for x in line.groups()]
        if year in rows:
            raise ValueError("Ambiguous lighting endpoints")
        rows[year] = [float(price), float(use)]
    return rows


def portfolio(folder):
    """Read Table 2 row by row. Reconcile each stage, both units and all programs."""
    article = ET.parse(folder / "midd.xml")
    table = article.find(".//table-wrap[@id='cpt3636-tbl-0002']")
    if table is None:
        raise ValueError("Missing time comparison")
    rows = [[normalized("".join(cell.itertext())) for cell in tr] for tr in table.iter("tr")]
    if len(rows) != 17 or rows[1][:2] != ["overall (months)", "cycle time (months)"]:
        raise ValueError("Check study-month and program-month columns")
    output = {}
    for stage, start in (("late", 2), ("early", 9)):
        if rows[start][0] != stage + " development":
            raise ValueError("Stage order changed")
        cells = {}
        for row in rows[start : start + 6]:
            line, work, cycle, _ = row[-4:]
            key = line.split(" (", 1)[1].removesuffix(")")
            if key in cells:
                raise ValueError("Duplicate area")
            cells[key] = [int(line.split()[0]), int(work), int(cycle)]
        total = cells.pop("all tas")
        if len(cells) != 5 or [sum(c) for c in zip(*cells.values(), strict=True)] != total:
            raise ValueError("Stage counts or time savings do not add up")
        output[stage] = {"all": total, "oncology": cells["oncology"]}
    if rows[-1][0] != "total" or list(map(int, rows[-1][1:4])) != [
        x + y for x, y in zip(output["early"]["all"], output["late"]["all"], strict=True)
    ]:
        raise ValueError("Different portfolio total")
    return output


def observations(root):
    folder = root / "autonomy/work"
    ledger = read(LEDGER)
    docs = ledger["documents"]
    count = verify(folder, docs)
    if len(docs) != 15 or count != 74:
        raise ValueError("Recheck archive coverage")
    for name in docs:
        if name.endswith(".json"):
            (rec,) = read(folder / name)["resultList"]["result"]
            if rec["id"] != Path(name).stem or rec["source"] != "MED":
                raise ValueError(f"Unexpected record for {name}")
    print(f"Verified {len(docs)} files, {count} passages and 5 article identities.")
    return {"lighting": lighting(folder), "portfolio": portfolio(folder)}


def changes(rows):
    if set(rows) != {"1800", "1900", "2000"}:
        raise ValueError("Expected three century endpoints")
    (p, q), (p1, q1), (p2, q2) = [rows[k] for k in sorted(rows)]
    if not (p > p1 > p2 > 0 and 0 < q < q1 < q2):
        raise ValueError("Check historical direction and units")
    # Retrospective arithmetic, computed with full knowledge of the endpoints.
    slope = log(q1 / q) / log(p / p1)
    return {
        k: round(v, 5)
        for k, v in {
            "earlier_price_factor": p / p1,
            "later_price_factor": p1 / p2,
            "earlier_use_factor": q1 / q,
            "later_use_factor": q2 / q1,
            "earlier_price_times_use_factor": p1 * q1 / (p * q),
            "later_price_times_use_factor": p2 * q2 / (p1 * q1),
            "extrapolated_over_actual_2000": q1 * (p1 / p2) ** slope / q2,
        }.items()
    }


def compare_time(data):
    count, work, cycle = [
        x + y for x, y in zip(data["early"]["all"], data["late"]["all"], strict=True)
    ]
    return {
        "programs": count,
        "overall_months": work,
        "cycle_months": cycle,
        "cycle_per_program": round(cycle / count, 3),
        "cycle_sum_over_overall_sum_pct": round(100 * cycle / work, 3),
        "sum_of_stage_means": round(sum(x["all"][2] / x["all"][0] for x in data.values()), 3),
    }


def other_certificates(ads, robots):
    """Get the order, price and latency assumptions from both checked scenarios."""
    rows = {"tiers": [x for tier in ads["buyer_tiers"] for x in tier]}
    for key in ("initial", "cheaper_outside", "adobe_cost_falls"):
        entry = ads["scenarios"][key]
        rows[key] = [
            entry["outside_cents"],
            entry["cost_cents"],
            entry["price_cents"],
            entry["adobe_ads"],
            entry["contribution_cents"],
        ]
    parity = ads["scenarios"]["parity"]
    rows["parity"] = [parity["outside_cents"], parity["cost_cents"], parity["contribution_cents"]]
    events, cases = robots["workcell"], robots["scenario"]
    recovery = cases["recovery_cycles"]["fast_separation"]
    values = [
        JOBS,
        CYCLES_PER_HOUR,
        events["misses_avoided"],
        events["extra_multi_at_printed_rates"],
        *events["extra_multi_bounds"],
        recovery["cycles_per_miss"],
        recovery["cycles_per_multiple_pick"],
        *cases["serial_delay_us"],
    ]
    if any(v < 0 or int(v) != v for v in values):
        raise ValueError("Lean row needs exact nonnegative whole units")
    rows["robot"] = list(map(int, values))
    return rows


def models(inputs):
    paths, forecast = capacity()
    truth, proxy = scores(10, True)
    return {
        "inputs": inputs,
        "certificates": {
            **paths,
            "scores": [truth[0], proxy[0], truth[-1], proxy[-1]],
            **other_certificates(read(HERE / "adobe.json"), read(HERE / "robotics.json")),
        },
        "lighting": changes(inputs["lighting"]),
        "portfolio": compare_time(inputs["portfolio"]),
        "forecast": forecast,
        "choices": {str(n): search(n) for n in (1, 10, 100, 200, 500, 1000)},
        "two_shared_errors": search(1000, errors=2),
    }


if __name__ == "__main__":
    # Some archived typefaces use fallback mappings. Require every numeric row and passage.
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="check Git-only inputs")
    mode.add_argument("--root", type=Path, help="offline archive root")
    parser.add_argument("--write", type=Path, help="rebuild results to a comparison file")
    args = parser.parse_args()
    if args.write and not args.root:
        parser.error("--write requires the original input archive")
    saved = models(observations(args.root) if args.root else read(RESULT)["inputs"])
    if args.write:
        args.write.write_text(json.dumps(saved, indent=2, allow_nan=False) + "\n")
    elif saved != read(RESULT):
        raise ValueError("Reconcile changed evidence or calculations")
    print("Matched 3 capacities, 7 simulated choices, 3 lighting dates and 2 clinical stages.")
