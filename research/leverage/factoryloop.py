"""Domestic vehicle flows, fleet renewal and a dated production-line constraint."""

import argparse
import json
import logging
import re
from decimal import Decimal
from itertools import accumulate
from pathlib import Path

from pypdf import PdfReader

from data.evidence import anchors, archived, html_text, normalized, read

HERE = Path(__file__).parent
SOURCES = {
    "sector",
    "stock",
    "june25",
    "june26",
    "freight",
    "plugplan",
    "plugs",
    "grid",
    "caam25",
    "caam26",
    "market",
    "retail",
    "byd",
    "shenzhen",
    "source",
    "kirin",
    "commission",
    "calibration",
    "asml",
    "metrology",
    "printer",
    "taicang",
    "lunar",
}


def match(text, pattern):
    hits = set(re.findall(pattern, text))
    if len(hits) != 1:
        raise ValueError(f"Missing or conflicting values for {pattern}")
    return hits.pop()


def thousand(value, multiplier=10):
    units = Decimal(value) * multiplier
    if units != int(units):
        raise ValueError("Fractional thousand")
    return int(units)


def deliveries(s):
    # The cumulative paragraph, not the November-only one. 万辆 = 10,000 vehicles.
    start = r"1-11月,(?:我国)?新能源汽车"
    v = r"([0-9.]+)万辆"
    production, sales = match(s, start + "产销分别完成" + v + "和" + v)
    home, cars, cv = match(
        s,
        start
        + "国内销量"
        + v
        + r".{0,40}?新能源乘用车国内销量"
        + v
        + r".{0,30}?新能源商用车国内销量"
        + v,
    )
    pct = r"([0-9.]+)%"
    shares = match(
        s,
        start
        + r"国内销量(?:占汽车国内销量)?比例为"
        + pct
        + ".*?乘用车国内销量比例为"
        + pct
        + ".*?商用车国内销量比例为"
        + pct,
    )
    return {
        "produced": thousand(production),
        "sold": thousand(sales),
        "domestic": thousand(home),
        "passenger": thousand(cars),
        "commercial": thousand(cv),
        "export": thousand(match(s, start + "出口" + v)),
        "share_pct": dict(zip(("all", "passenger", "commercial"), map(float, shares), strict=True)),
    }


def registration(s):
    return {
        "autos": thousand(match(s, r"其中汽车([0-9.]+)亿辆"), 100000),
        "nev": thousand(match(s, r"新能源汽车保有量达([0-9.]+)万辆")),
        "battery_only": thousand(match(s, r"纯电动汽车保有量([0-9.]+)万辆")),
    }


def manufacturer(page):
    # Only the passenger rows. Exactly two pairs of million-unit YTD columns per row.
    result = {}
    for key, start, end in (
        ("all", "-乘用车", "-纯电动"),
        ("bev", "-纯电动", "-插电式混合动力"),
        ("phev", "-插电式混合动力", "-商用车"),
    ):
        row = page.split(start)[1].split(end)[0]
        pairs = re.findall(r"(\d,\d{3},\d{3})(\d,\d{3},\d{3})", row)
        if len(pairs) != 2:
            raise ValueError("Expected production and sales pairs")
        result[key] = [int(x.replace(",", "")) for x in reversed(pairs[1])]
    return result


def extract(root):
    records = read(HERE / "factoryloop-files.json")
    if set(records) != SOURCES:
        raise ValueError("Source inventory changed")
    docs = {}
    for key, r in records.items():
        path = archived(root / "factoryloop/v1", key, r)
        anchors(path, r, compact=True)
        if key in {"caam25", "caam26", "june25", "june26", "sector", "stock"}:
            docs[key] = normalized(html_text(path), True)
        if key == "byd":
            docs[key] = normalized(PdfReader(path).pages[0].extract_text(), True)
    targets = match(docs["sector"], r"各自领域新车总销量的占比分别达到(\d+)%、(\d+)%")
    return {
        "jan_nov_thousand": [deliveries(docs[k]) for k in ("caam25", "caam26")],
        "june_thousand": [registration(docs[k]) for k in ("june25", "june26")],
        "byd_world_passenger_units": manufacturer(docs["byd"]),
        "domestic_goals_pct": dict(
            zip(("passenger", "commercial"), map(int, targets), strict=True)
        ),
        "fleet_goal_pct": int(match(docs["stock"], r"新能源汽车保有量占比力争达到(\d+)%")),
    }


def calendar(kits):
    """One seed. Cumulative available outside kits include unused stock."""
    if any(type(q) is not int or q < 0 for q in kits):
        raise ValueError("Arrivals must be whole, nonnegative kits")
    caps = list(accumulate(kits, initial=1))
    path = [1]
    for cap in caps[1:]:
        path.append(min(2 * path[-1], cap))
    bounds = [cap * 2 ** (len(kits) - t) for t, cap in enumerate(caps)]
    if path[-1] != min(bounds):
        raise ValueError("Deadline proof disagrees with dispatch")
    return {
        "deliveries": kits,
        "lines": path,
        "binding_dates": [t for t, b in enumerate(bounds) if b == path[-1]],
    }


def trials():
    timely = [2**j for j in range(6)]
    late = [0, 3, *timely[2:]]
    return {
        k: calendar(v)
        for k, v in {
            "timely": timely,
            "one_late": late,
            "fixed_supplier": [1] * 6,
            "early": [63, 0, 0, 0, 0, 0],
            "last": [0, 0, 0, 0, 0, 63],
        }.items()
    }


def lean_check(r):
    s = " ".join((HERE.parents[1] / "proofs/Studies/FactoryLoop.lean").read_text().split())
    for snippet in (
        "def punctual (t : ℕ) : ℕ := 2 ^ t",
        "def delayed (t : ℕ) : ℕ := if t = 1 then 1 else punctual t",
    ):
        if snippet not in s:
            raise ValueError("Check the two Lean supply schedules")
    for k, name in (("timely", "punctual"), ("one_late", "delayed")):
        row = r[k]
        caps = list(accumulate(row["deliveries"], initial=1))
        if caps != [1 if t == 1 and k == "one_late" else 2**t for t in range(7)]:
            raise ValueError("Calendar disagrees with Lean")
        if f"installed {name} 6 = {row['lines'][-1]}" not in s:
            raise ValueError("Replay Lean terminal count")


def projection(fleets, target):
    previous, now = fleets
    pace = now["nev"] - previous["nev"]
    if pace <= 0 or not 0 < target <= 100:
        raise ValueError("Need positive historical additions and a valid goal")
    # Work in vehicles. 9 half-years from June 2026 through December 2030.
    carried = now["nev"] * 1000 + pace * 4500
    scenarios = {}
    for case, annual in [("flat", 0), ("repeat", now["autos"] - previous["autos"])]:
        end = now["autos"] * 1000 + annual * 4500
        need = (end * target + 99) // 100 - now["nev"] * 1000
        scenarios[case] = {
            "end_autos": end,
            "required_net_nev": need,
            "mean_per_year": round(need / 4.5),
            "pace_increase_pct": round(100 * (need / (4500 * pace) - 1), 2),
            "share_if_repeat_pct": round(100 * carried / end, 2),
        }
    return {"last_year_net_nev": pace * 1000, "repeated_nev_2030": carried, "scenarios": scenarios}


def report(inputs):
    old, new = inputs["jan_nov_thousand"]
    for row in (old, new):
        if (
            abs(row["domestic"] + row["export"] - row["sold"]) > 1
            or abs(row["passenger"] + row["commercial"] - row["domestic"]) > 1
        ):
            raise ValueError("Vehicle totals outside displayed precision")
    delta = {k: (new[k] - old[k]) * 1000 for k in old if k != "share_pct"}
    if delta["sold"] <= 0:
        raise ValueError("Net growth share requires a positive denominator")
    byd = inputs["byd_world_passenger_units"]
    if any(
        total != bev + phev
        for total, bev, phev in zip(byd["all"], byd["bev"], byd["phev"], strict=True)
    ):
        raise ValueError("BYD passenger sales mix changed")
    return {
        "inputs": inputs,
        "change_units": delta,
        "export_share_of_net_pct": round(100 * delta["export"] / delta["sold"], 2),
        "points_remaining": {
            k: round(v - new["share_pct"][k], 1) for k, v in inputs["domestic_goals_pct"].items()
        },
        "byd_change_units": {k: y - x for k, (x, y) in byd.items()},
        "fleet": projection(inputs["june_thousand"], inputs["fleet_goal_pct"]),
        "synthetic": trials(),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path)
    p.add_argument("--print-json", action="store_true")
    args = p.parse_args()
    # RepRap contains embedded Type 1 fonts. Only reviewed strings count as matches.
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    if args.print_json:
        if args.root is None:
            p.error("Supply the archive to reconstruct the reference file")
        print(json.dumps(report(extract(args.root)), indent=2))
        return
    r = read(HERE / "factoryloop.json")
    if report(r["inputs"]) != r or (args.root and report(extract(args.root)) != r):
        raise ValueError("Reference mismatch")
    lean_check(r["synthetic"])
    if args.root:
        print(
            "Verified",
            len(SOURCES),
            "private files and",
            sum(len(x["checks"]) for x in read(HERE / "factoryloop-files.json").values()),
            "passages",
        )
    print("Two periods, two fleet paths, three BYD rows and five calendars. Two Lean comparisons.")


if __name__ == "__main__":
    main()
