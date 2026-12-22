"""Extract published milestones and sum estimated calendar-quarter chip units."""

import argparse
import csv
import html
import re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from ledger import archive, report
from pypdf import PdfReader


def quarters(rows):
    totals = defaultdict(lambda: {"units": 0, "tdp_w": 0})
    seen = set()
    partial = 0
    for r in rows:
        if r["Chip manufacturer"] != "Nvidia":
            continue
        first, last = (date.fromisoformat(r[f"{s} date"]) for s in ["Start", "End"])
        if r["Incomplete"] == "True":
            partial += 1
            continue
        key = last, r["Chip type"]
        if (
            r["Incomplete"]
            or not key[1]
            or key in seen
            or first.month not in (1, 4, 7, 10)
            or first.day != 1
            or last.month != first.month + 2
            or (last + timedelta(days=1)).day != 1
            or first.year != last.year
        ):
            raise ValueError("Invalid model-quarter")
        seen.add(key)
        n, w, tdp = (int(r[x]) for x in ("Number of Units", "Chip TDP (W)", "Total TDP (W)"))
        if n <= 0 or w <= 0 or tdp != n * w:
            raise ValueError("Inconsistent chip count or wattage")
        q = totals[last.isoformat()]
        q["units"] += n
        q["tdp_w"] += tdp
    return {"counts": dict(totals), "complete_rows": len(seen), "incomplete_rows": partial}


def series(root):
    data = archive(root, "timelines_by_chip.csv", "sales-files.json")
    with data.open(newline="") as stream:
        estimates = quarters(csv.DictReader(stream))
    ends = sorted(estimates["counts"])
    if (
        len(ends) != 19
        or ends[0] != "2022-03-31"
        or ends[-1] != "2026-09-30"
        or estimates["complete_rows"] != 55
        or estimates["incomplete_rows"] != 4
    ):
        raise ValueError("Wrong Epoch time window")
    return estimates


def page(root, file, n=None, manifest="project-files.json"):
    path = archive(root, file, manifest)
    if n is not None:
        source = PdfReader(path).pages[n - 1].extract_text()
    else:
        source = html.unescape(re.sub("<[^>]+>", " ", path.read_text()))
    return " ".join(source.split())


def numbers(text, pattern):
    hits = re.findall(pattern, text)
    if len(hits) != 1:
        raise ValueError(f"Need one disclosure matching {pattern}")
    match = hits[0] if isinstance(hits[0], tuple) else (hits[0],)
    return [int(x.replace(",", "")) for x in match]


def e2e(root):
    """Match the first cluster across disclosures and keep the second one separate."""
    jan = page(root, "e2e-jan.pdf", 6)
    apr = page(root, "e2e-apr.pdf", 4)
    may = page(root, "e2e-may.pdf", 1)
    nov = page(root, "e2e-nov.pdf", 13)
    dec = page(root, "e2e-dec.pdf", 2)
    received = numbers(jan, r"already received in our Chennai location ([\d,]+) B200 GPUs")[0]
    planned = numbers(apr, r"our Cluster 1 B200 (\d+) to go live somewhere in the mid-May")[0]
    live = numbers(nov, r"GPUs live, \(including (\d+) B200s\)")[0]
    if received != planned or received != live:
        raise ValueError("B200 cohort counts disagree")
    if not all(
        [
            "January 16, 2026" in jan,
            "in the Q4 itself, we expect to see the deployment completed" in jan,
            "April 20, 2026" in apr,
            "May 29, 2026" in may,
            "E2E goes live with next-generation NVIDIA B200 cluster" in may,
            "1024+ B200s GPUs planned" in nov,
            "second NVIDIA B200 cluster into service" in dec,
        ]
    ):
        raise ValueError("Missing E2E cluster milestone")
    return {
        "received_by": "2026-01-16",
        "announced_live_by": "2026-05-29",
        "received": received,
        "planned": planned,
        "reported_live": live,
    }


def cases(root):
    cb = page(root, "terawulf.html")
    paris = page(root, "data4.pdf", 10)
    dgx = page(root, "nvidia.html")
    q1 = page(root, "teraq1.html")
    hive = page(root, "hive.html")
    irish = page(root, "irish.html")
    checks = [
        "Two weeks from hardware arrival to fully commissioned and operational"
        in page(root, "corvex.html"),
        "ahead of schedule in Abilene" in page(root, "oracles.html"),
        "delivery of CB-3 capacity in May 2026" in q1,
        "CB-4 and CB-5 remain on schedule for delivery and rent commencement in 2026" in q1,
        "Delivered in July 2026" in cb and "Delivered in December 2026" in cb,
        "Delivery expected by the end of the Q1 2027" in cb,
        "quarter ending March 31, 2026, the units became operational in May 2026" in hive,
    ]
    if not all(checks):
        raise ValueError(f"Unverified milestone {checks.index(False) + 1}")
    size, hall = numbers(
        cb, r"With (\d+) MW of contracted critical IT capacity across four (\d+) MW data halls"
    )
    steel, concrete = numbers(
        cb, r"More than ([\d,]+) tons of steel and nearly ([\d,]+) cubic yards of concrete"
    )
    cables, conduit = numbers(
        cb, r"Approximately (\d+) miles of cabling and (\d+) miles of electrical conduit"
    )
    volume, mass = numbers(paris, r"([\d,]+) m3 of concrete and (\d+) metric tonnes of steel")
    trays, gpus, switches = numbers(
        dgx,
        r"(\d+)x 1RU compute trays, each with 2 Grace CPUs and (\d+) Blackwell GPUs\. "
        r"(\d+)x 1RU NVLink switch trays",
    )
    if size != 4 * hall:
        raise ValueError("Hall and building MW disagree")
    old, total_old, new, total_new = numbers(
        irish, r"2024 ([\d,]+) [\d,]+ ([\d,]+) 22 2025 ([\d,]+) [\d,]+ ([\d,]+) 23"
    )
    return {
        "e2e_first_cluster": e2e(root),
        "cb4": {
            "it_mw": size,
            "hall_mw": hall,
            "steel_over_tons": steel,
            "concrete_nearly_yd3": concrete,
            "cable_miles": cables,
            "conduit_miles": conduit,
        },
        "data4": {
            "it_mw": numbers(paris, r"(\d+) MW IT projected at 70% usage")[0],
            "concrete_m3": volume,
            "steel_metric_t": mass,
            "wire_m": numbers(paris, r"([\d,]+) metres of wiring")[0],
        },
        "dgx": {
            "trays": trays,
            "gpus_per_tray": gpus,
            "switch_trays": switches,
            "approx_rack_kw": numbers(dgx, r"rack power consumption is approximately (\d+)kW")[0],
        },
        "hive_load_it_mw": numbers(hive, r"([0-9]+) MW of critical IT load. BUZZ has deployed 504")[
            0
        ],
        "hive_delayed_b200": numbers(
            hive, r"the (\d+) liquid-cooled Dell server-based Nvidia B200 GPUs"
        )[0],
        "nebius_active_mw": {
            "guide": numbers(
                page(root, "neb3.pdf", 5), r"(\d+) MW of active power by the end of 2025"
            )[0],
            "approx_end_2025": numbers(
                page(root, "neb4.pdf", 5), r"~(\d+) MW of active power, significantly exceeding"
            )[0],
        },
        "ireland_metered_gwh": {
            "2024": {"centers": old, "all": total_old},
            "2025": {"centers": new, "all": total_new},
        },
        "verified_milestones": len(checks),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--show", action="store_true")
    args = p.parse_args()
    report(
        {"sales_estimates": series(args.root), "cases": cases(args.root)},
        "build-inputs.json",
        args.show,
    )
