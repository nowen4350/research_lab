"""Check public arithmetic, replay both decision locks, or score the later import holdout."""

import argparse
import csv
import json
from pathlib import Path

import air_imports
import import_case
import power_case
from choose import (
    HERE,
    RULES,
    TAPES,
    YEARS,
    choose_days,
    grid_names,
    load,
    lock,
    rank,
    read_tapes,
    save,
    sha,
    summary,
)

from data.evidence import anchors, read

INPUTS = HERE / "inputs.json"
OUTPUT = HERE / "results.json"
FORWARD = HERE / "forward.json"
LOCK = HERE / "lock.json"
PERIODS = (*TAPES, "2607")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify(root=None):
    docs = read(INPUTS)["documents"]
    old = read(LOCK)
    for key, name in (("choices", "choose.py"), ("plan", "plan.md")):
        require(sha(HERE / name) == old[key], f"Check frozen {key}")
    require(old["inputs"].keys() == set(grid_names()) | {f"IMDB{k}.ZIP" for k in TAPES}, "Scope")
    for f, digest in old["inputs"].items():
        require(docs[f]["sha256"] == digest, f"Forecast input mismatch for {f}")
    expected = set(grid_names()) | {f"4cp{y}.xlsx" for y in YEARS}
    expected.update(f"IMDB{k}.ZIP" for k in (*air_imports.PERIODS, "2512"))
    expected.update(
        ("cp-list.json", "definitions.html", "eiadoc.html", "ercot-rate.pdf", "april-release.html")
    )
    require(set(docs) == expected, "Inventory")
    if root is None:
        return
    passages = 0
    for name, record in docs.items():
        path = root / name
        require(path.stat().st_size == record["bytes"] and sha(path) == record["sha256"], name)
        if record.get("checks"):
            anchors(path, record, compact=True)
            passages += len(record["checks"])
    posts = read(root / "cp-list.json")["ListDocsByRptTypeRes"]["DocumentList"]
    for y in YEARS:
        [d] = [x["Document"] for x in posts if x["Document"]["FriendlyName"].startswith(f"4CP{y}")]
        record = docs[f"4cp{y}.xlsx"]
        require(record["url"].endswith("=" + d["DocID"]), "Workbook ID")
        require(record["bytes"] == int(d["ContentSize"]), "Workbook size")
    print(f"Verified {len(docs)} input hashes, {passages} passages and 3 workbook entries")


def check(out, forward):
    old = read(LOCK)
    energy = out["texas"]["fees"]
    for rule, r in energy.items():
        require(sum(v["calls"] for v in r["year"].values()) == r["calls"], rule)
        require(sum(v["hits"] for v in r["year"].values()) == r["hits"], rule)
        require(r["calls"] == old["texas"]["pauses"][rule], rule)
        for t in (r, *r["year"].values()):
            require(0 <= t["hits"] <= min(12, t["calls"]), "Peak count")
            for k, v in power_case.cash(t["hits"], t["calls"]).items():
                require(v == t[k], f"Check {rule} {k}")
    require(old["texas"]["months"] == 12 and old["texas"]["missing"] == 0, "Hours")
    for unit in ("NO", "KG"):
        row = out["imports"][unit]
        n = row["n"]
        require(n == old["imports"][unit]["n"] and n // 10 == row["primary"]["budget"], unit)
        for trial in [row["primary"], *row["sensitivity"].values()]:
            b, h = trial["budget"], trial["hits"]
            require(0 < b <= n and trial["events"] <= n - row["missing"], "Review budget")
            for rule in RULES:
                require(0 <= h[rule] <= min(trial["events"], b - trial["unmatched"][rule]), rule)
            for rule, pair in trial["vs"].items():
                delta = h["mix"] - h[rule]
                require(delta == pair["only_mix_hits"] - pair["only_control_hits"], "Pair")
                require(pair["low"] <= delta <= pair["high"], "Pair bounds")
        require(
            row["pass"] == all(20 * v["low"] >= n // 10 for v in row["primary"]["vs"].values()),
            "Decision",
        )
        forecast = forward["rankings"][unit]
        require(forecast["n"] // 10 == forecast["budget"] > 0, "Future budget")
        require(len(forecast["rankings_sha256"]) == 64, "Future lock")
    air = out["cooling"]
    proof = air["capacity"]
    rows = proof["cumulative"]
    require(len(rows) == 5 and all(len(r) == 6 for r in rows), "AC certificate")
    for j, y in enumerate(("25", "26")):
        rec = air["years"][y]
        for i, date in enumerate(("jan_apr", "jan_jun_direct", "jan_jul")):
            require(sum(r[2 * i + j] for r in rows) == rec[date]["total"], "AC units")
    split = [air_imports.reserve([r]) for r in rows]
    require(split == proof["per_code"], "AC reserve by size")
    require(
        proof["stock"]
        == [air_imports.reserve(rows), air_imports.reserve(rows[:3]) + sum(split[3:]), sum(split)],
        "AC stock",
    )
    for y, rec in air["years"].items():
        for k, v in rec.items():
            if isinstance(v, dict):
                require(sum(v.values()) == 2 * v["total"], f"Check {y} {k}")
        require(
            rec["jan_jun_inferred"]["total"] + rec["jul"]["total"] == rec["jan_jul"]["total"],
            f"AC bridge {y}",
        )
        if y in ("25", "26"):
            require(rec["jul"]["total"] == out["families"]["841510"][y + "07"]["all"], "AC tape")
    print("Checked 12 peaks, 5 schedules, 2 units, 12 budget and event comparisons, 3 AC years")


def rebuild(root):
    verify(root)
    days = choose_days(root)
    tapes = read_tapes(root, PERIODS)
    lists = rank(tapes)
    require(lock(root, days, lists) == read(LOCK), "Frozen schedules or rankings changed")
    base, later = tapes["2507"][0], tapes["2607"][0]
    counted = lists["NO"]
    hits, _ = import_case.labels(counted["mix"], base, later, 20)
    out = {
        "texas": power_case.score(days, power_case.read_peaks(root)),
        "imports": import_case.score(lists, base, later),
        "tapes": {k: v[1] for k, v in tapes.items()},
        "families": import_case.families(tapes, counted["mix"]),
        "cooling": air_imports.audit(root, counted, hits),
    }
    return out, import_case.forecast(tapes)


def locked_orders(root):
    # Accept a new file only after checking every previously committed decision.
    verify(root)
    tapes = read_tapes(root, import_case.FUTURE)
    require(import_case.forecast(tapes) == read(FORWARD), "Later choices changed")
    orders = rank(tapes, import_case.FUTURE)
    require(summary(orders) == read(FORWARD)["rankings"], "Forecast lock")
    return orders, tapes


def review_rows(orders, tapes):
    """One record per line selected by either of the two competing quantity rules."""
    for unit, rankings in orders.items():
        n = len(rankings["mix"]) // 10
        short = {
            rule: {code: i for i, code in enumerate(rankings[rule][:n], 1)}
            for rule in ("trend", "mix")
        }
        trend, mix = short["trend"], short["mix"]
        for code in sorted(trend.keys() | mix.keys()):
            desc, _, total, _ = tapes["2604"][0][code]
            text = desc.decode("ascii").strip()
            if text.startswith(("=", "+", "-", "@")):
                text = "'" + text
            group = "Both" if code in trend and code in mix else "Trend" if code in trend else "Mix"
            yield [
                group,
                "HS " + code,
                text,
                unit,
                trend.get(code, ""),
                mix.get(code, ""),
                total,
                (4 * total) // 5,
                tapes["2507"][0][code][2],
                tapes["2607"][0][code][2],
            ]


def export_reviews(root):
    orders, tapes = locked_orders(root)
    path = root.parent / "reviews-2027-04.csv"
    rows = list(review_rows(orders, tapes))
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "Selected by",
                "US import code",
                "Census description",
                "Unit",
                "Trend rank",
                "Mix rank",
                "Jan-Apr 2026",
                "Hit if Jan-Apr 2027 at or below",
                "July 2025",
                "July 2026",
            ]
        )
        writer.writerows(rows)
    print(f"Wrote {len(rows)} private reviews to {path}")


def future(root, new_root):
    orders, tapes = locked_orders(root)
    later, checks = load(new_root, "2704")
    results = import_case.score(orders, tapes["2604"][0], later)
    print(
        json.dumps(
            {
                "sha256": sha(new_root / "IMDB2704.ZIP"),
                "reconciliation": checks,
                "imports": results,
            },
            indent=2,
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    options = parser.add_mutually_exclusive_group()
    options.add_argument(
        "--build", type=Path, help="Write a fresh comparison to a private directory"
    )
    options.add_argument("--future", type=Path, help="Directory containing IMDB2704.ZIP")
    options.add_argument("--reviews", action="store_true", help="Save the private review list once")
    args = parser.parse_args()
    if (args.build or args.future or args.reviews) and not args.root:
        parser.error("Supply --root for the archived inputs")
    if args.reviews:
        export_reviews(args.root)
        return
    if args.future:
        future(args.root, args.future)
        return
    if args.root:
        out, forward = rebuild(args.root)
        if args.build:
            args.build.mkdir(parents=True, exist_ok=True)
            save(args.build / OUTPUT.name, out)
            save(args.build / FORWARD.name, forward)
        else:
            require(out == read(OUTPUT), "Historical results changed")
            require(forward == read(FORWARD), "Future choices changed")
            print("Rebuilt historical scores and the prospective ranking digests")
    else:
        verify()
        out, forward = read(OUTPUT), read(FORWARD)
    check(out, forward)


if __name__ == "__main__":
    main()
