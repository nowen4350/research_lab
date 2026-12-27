"""Which lead, which promise and which forecast? Compare matched objects only."""

import argparse
import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path
from statistics import mean

from openpyxl import load_workbook
from pypdf import PdfReader

from data.evidence import anchors, archived, read
from research.leverage.forecast_scores import Prediction, Target, compare
from research.leverage.metalfutures import PRICES

HERE = Path(__file__).parent
NAMES = [
    "Economic capability",
    "Military capability",
    "Resilience",
    "Future resources",
    "Economic relationships",
    "Defence networks",
    "Diplomatic influence",
    "Cultural influence",
]


def rank(pairs, weights):
    if (
        len(pairs) != 8
        or len(weights) != 8
        or sum(weights) != 10000
        or any(type(w) is not int or w < 0 for w in weights)
    ):
        raise ValueError("Check eight nonnegative basis point weights")
    if any(len(r) != 2 or any(type(x) is not int or not 0 <= x <= 1000 for x in r) for r in pairs):
        raise ValueError("Check the component units")
    gap = [a - b for a, b in pairs]
    scores = [sum(w * r[i] for r, w in zip(pairs, weights, strict=True)) for i in [0, 1]]
    lead = scores[0] - scores[1]
    src = gap.index(max(gap))
    dst = gap.index(min(gap))
    span = gap[src] - gap[dst]
    if lead <= 0 or not span:
        raise ValueError("This study requires a nonconstant US lead")
    size = lead // span + 1
    if weights[src] < size:
        raise ValueError("One transfer cannot witness this bound")
    return {
        "scores": [s / 100000 for s in scores],
        "lead": lead / 100000,
        "gap_tenths": gap,
        "smallest_strict_reversal_bp": size,
        "from": NAMES[src],
        "to": NAMES[dst],
        "after": (lead - span * size) / 100000,
        "before_last_step": (lead - span * (size - 1)) / 100000,
        "robust_last_positive_bp": (lead - 10001) // span,
        "robust_first_negative_bp": (lead + 10000) // span + 1,
    }


def sheet(path, year):
    workbook = load_workbook(path, data_only=True, read_only=True)
    try:
        rows = list(workbook.active.values)
    finally:
        workbook.close()
    if rows[3][8:13] != (year - 2, year - 1, f"{year}f", f"{year + 1}f", f"{year + 2}f"):
        raise ValueError("Forecast header changed")
    result = {}
    for n in (*range(82, 89), 91, 92, 93):
        row = rows[n - 1]
        name = (row[0] or row[1]).strip()
        result[name] = [row[6], *row[8:13]]
    if list(result) != PRICES:
        raise ValueError("Check commodity rows")
    return result


def extract(root):
    folder = root / "race/v1"
    src = read(HERE / "race-files.json")
    sheets = {}
    for k, rec in src.items():
        if rec["format"] == "xlsx":
            p = folder / (k + ".xlsx")
            if hashlib.sha256(p.read_bytes()).hexdigest() != rec["sha256"]:
                raise ValueError("Workbook changed")
            sheets["20" + k[1:]] = sheet(p, 2000 + int(k[1:]))
        else:
            anchors(archived(folder, k, rec), rec, compact=True)
    doc = PdfReader(folder / "lowy.pdf")
    pairs = []
    for page in range(18, 26):
        s = " ".join(doc.pages[page - 1].extract_text().split())

        def score(label, text=s):
            return int(re.findall(label + r" (\d+\.\d)\b", text)[-1].replace(".", ""))

        pairs.append([score("United States"), 180 if page == 23 else score("China")])
    text = " ".join(doc.pages[26].extract_text().split())
    weights = [
        int(float(re.findall(label + r" (\d+(?:\.\d+)?)%", text, re.I)[-1]) * 100)
        for label in NAMES
    ]
    return {"pairs_tenths": pairs, "weights_bp": weights, "prices": sheets}


def price_rows(sheets):
    rows = []
    for year in (2023, 2024, 2026):
        for name in PRICES:
            unit, _, _, current, next_year, _ = sheets[str(year)][name]
            actual = sheets["2026"][name]
            if unit != actual[0]:
                raise ValueError("Quote units changed")
            final = actual[year - 2023 + 1] if year < 2026 else None
            t = Target(name, unit, date(year + 1, 1, 1), date(year + 1, 12, 31), "abs_log")
            issued = date(year, 10, 31)
            record = compare(
                Prediction(t, issued, current),
                Prediction(t, issued, next_year),
                issued,
                final,
                observed_on=date(2026, 12, 27) if final is not None else None,
            )
            rows.append(
                dict(
                    year=year + 1,
                    commodity=name,
                    unit=unit,
                    flat=current,
                    world_bank=next_year,
                    actual=final,
                    score=record,
                )
            )
    return rows


def price_summary(rows):
    scored = [r["score"] for r in rows if r["score"]["status"] == "scored"]
    if not scored:
        return None
    return {
        "n": len(scored),
        "flat_wins": sum(s["improvement"] > 0 for s in scored),
        "ties": sum(s["improvement"] == 0 for s in scored),
        "flat_error": round(mean(s["lab"] for s in scored), 6),
        "bank_error": round(mean(s["outside"] for s in scored), 6),
    }


def taiwan(crowd):
    # Stationary instantaneous hazard calibrated to the middle horizon only.
    (base,) = [c for c in crowd if c["id"] == 10880]
    start = datetime.fromisoformat(base["at"])
    until = datetime.fromisoformat(base["before"])
    result = {}
    for yr in (2027, 2029, 2030, 2034, 2035):
        end = until.replace(year=yr + 1)
        ratio = (end - start) / (until - start)
        level = 1 - (1 - base["p"]) ** ratio
        other = next(
            (c["p"] for c in crowd if c["before"] == end.isoformat().replace("+00:00", "Z")), None
        )
        target = Target(
            "Metaculus 11480 current resolution rule",
            "probability",
            date(2022, 1, 1),
            date(yr, 12, 31),
            "brier",
        )
        check = compare(
            Prediction(target, start.date(), level),
            Prediction(target, start.date(), other),
            start.date(),
            None,
        )
        result[str(yr)] = {
            "flat_hazard": round(level, 6),
            "crowd": other,
            "status": "fitted" if end == until else check["status"],
        }
    return result


def lean_check(r):
    body = (HERE.parents[1] / "proofs/Studies/AsiaIndex.lean").read_text()

    def vector(k):
        m = re.search(r"def " + k + r" .*:= !\[([^\]]+)\]", body)
        if m is None:
            raise ValueError("Lean input missing")
        return [int(x) for x in m[1].split(",")]

    if vector("gap") != r["ranking"]["gap_tenths"] or vector("weight") != r["inputs"]["weights_bp"]:
        raise ValueError("Reconcile component scores with Lean")


def added(current, rounded_growth):
    # Enclose previous integer units when the annual rate was rounded to the nearest point.
    if current <= 0 or rounded_growth <= 0:
        raise ValueError("Need a growing series")
    prior_min = (200 * current + 200 + 2 * rounded_growth) // (201 + 2 * rounded_growth)
    prior_max = 200 * current // (199 + 2 * rounded_growth)
    if prior_min > prior_max:
        raise ValueError("No admissible integer base")
    return [current - prior_max, current - prior_min]


def robot_comparison(industrial):
    rows = []
    for region, flat, forecast, actual in [
        ("world", 541000, 555000, 603307),
        ("Europe", 92000, 85000, 73054),
        ("Americas", 55000, 63000, 57044),
        ("world", 603307, 655000, None),
    ]:
        y = 2025 if actual is not None else 2026
        stamp = date(2024, 9, 30) if y == 2025 else date(2026, 12, 27)
        t = Target(
            "IFR industrial robot installations " + region,
            "units",
            date(y, 1, 1),
            date(y, 12, 31),
            "absolute",
        )
        score = compare(
            Prediction(t, stamp, flat),
            Prediction(t, stamp, forecast),
            stamp,
            actual,
            observed_on=date(2026, 12, 27) if actual is not None else None,
        )
        rows.append(
            dict(assessment=y, region=region, flat=flat, ifr=forecast, actual=actual, score=score)
        )
    if industrial["china"] != 354226 or industrial["us"] != 38428:
        raise ValueError("Check prior IFR measurements")
    low, high = added(603307, 11)
    a, b = added(industrial["china"], 20)
    return {
        "cases": rows,
        "two_vintages": {
            "world": 603307 - 542076,
            "china": industrial["china"] - 295045,
            "us": industrial["us"] - 34164,
            "elsewhere": (603307 - 542076)
            - (industrial["china"] - 295045)
            - (industrial["us"] - 34164),
            "growth_share_china": (industrial["china"] - 295045) / (603307 - 542076),
        },
        "world_added": [low, high],
        "china_added": [a, b],
        "china_share_of_growth": [a / high, b / low],
        "other_added": [low - b, high - a],
    }


def threshold(gate, chance):
    """Required conditional completion rate. None means impossible on this gate."""
    if not (0 < gate <= 1 and 0 < chance <= 1):
        raise ValueError("Positive probabilities required")
    return None if chance > gate else round(chance / gate, 6)


def unresolved(odds):
    # These questions have no comparable estimates. Invert the event tree for stress tests.
    if set(odds["candidates"]) != {"labor", "biped", "nano"}:
        raise ValueError("Review event definitions")
    return {
        key: {
            "horizons": odds["candidate_year_ends_utc"],
            "outside": odds["comparable_probabilities"][key],
            "needed_for_one_in_ten": {str(g): threshold(g, 0.1) for g in [0.05, 0.1, 0.25, 0.5]},
        }
        for key in odds["candidates"]
    }


def report(inputs):
    older = read(HERE.parent / "mandate-comparison/indicators.json")["industry"]
    robots = older["robots"]
    rows = price_rows(inputs["prices"])
    odds = read(HERE / "frontierodds.json")
    return {
        "inputs": inputs,
        "components": NAMES,
        "ranking": rank(inputs["pairs_tenths"], inputs["weights_bp"]),
        "policy": {
            "us_announcement_days": (date(2025, 10, 21) - date(2025, 7, 23)).days,
            "china_robots_ratio": round(robots["china"] / robots["us"], 4),
            "china_local_share_minus_advisory_pp": robots["china_local_supplier_pct"]
            - robots["china_local_brand_target_pct"],
            "vehicles": older["vehicles"],
        },
        "price_cases": rows,
        "price_test": {
            str(y): price_summary([r for r in rows if y == "both" or r["year"] == y])
            for y in (2024, 2025, "both")
        },
        "taiwan": taiwan(odds["crowd"]),
        "technology": unresolved(odds),
        "industrial": robot_comparison(robots),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path)
    p.add_argument("--print-json", action="store_true")
    args = p.parse_args()
    if args.print_json and args.root:
        print(json.dumps(report(extract(args.root)), indent=2))
        return
    result = read(HERE / "race.json")
    if report(result["inputs"]) != result or (args.root and report(extract(args.root)) != result):
        raise ValueError("Comparison changed")
    lean_check(result)
    print(
        "8 weights and gaps match Lean. 20 retrospective prices, 10 pending, 5 Taiwan horizons",
        "with fifteen files" if args.root else "from Git",
    )


if __name__ == "__main__":
    main()
