"""Inspect third-market supply, gross flows, origin concentration and mirror support."""

import json
from collections import Counter
from decimal import Decimal

from disruption import COMPRESSOR, EQUIPMENT, equipment_series
from export_test import classify

PARTS = "841590"
GOODS = (EQUIPMENT, COMPRESSOR)
REPORTERS = {764: "THA", 410: "KOR", 458: "MYS", 392: "JPN", 484: "MEX", 704: "VNM"}


def records(path, period, reporter=842, direction="M"):
    data = json.loads(path.read_bytes(), parse_float=Decimal)
    rows = data["data"]
    if data["count"] != len(rows) or len(rows) >= 500:
        raise ValueError("Check page size")
    checks = {
        "reporterCode": reporter,
        "partner2Code": 0,
        "flowCode": direction,
        "period": period,
        "typeCode": "C",
        "freqCode": "M" if len(period) == 6 else "A",
        "customsCode": "C00",
        "motCode": 0,
        "mosCode": "0",
        "classificationCode": "H6",
    }
    result = {}
    for r in rows:
        if r["cmdCode"] not in (*GOODS, PARTS):
            continue
        key = r["cmdCode"], r["partnerCode"]
        if key in result or not all(r[k] == check for k, check in checks.items()):
            result[key] = None
        else:
            result[key] = r
    return result


def status(row, mass=False):
    if not row:
        return "missing_or_ambiguous"
    key = "netWgt" if mass else "qty"
    if row["isNetWgtEstimated" if mass else "isQtyEstimated"] is not False:
        return "estimated"
    if not mass and row["qtyUnitCode"] != 5:
        return "no_count_unit"
    q = row[key]
    if q is None or q < 0 or (not mass and q != int(q)):
        return "invalid_or_empty"
    return "reported"


def value(row, mass=False):
    if status(row, mass) != "reported":
        return None
    q = row["netWgt" if mass else "qty"]
    return int(q) if q == int(q) else float(q)


def validated(rows, code):
    a = {}
    for (c, p), row in rows.items():
        if c != code:
            continue
        qty = value(row)
        if qty is None or row["partnerISO"] in a:
            raise ValueError(f"Missing/invalid partner quantity for {code}, {p}")
        a[row["partnerISO"]] = qty
    total = a.pop("W00")
    if sum(a.values()) != total or total <= 0:
        raise ValueError("Inconsistent market totals")
    return Counter(a)


def describe(counter):
    total = sum(counter.values())
    residual = total - counter["CHN"]

    def hhi(c):
        return round(10000 * sum(n * n for n in c.values()) / sum(c.values()) ** 2, 3)

    return {
        "total": total,
        "largest": dict(counter.most_common(7)),
        "outside_china": residual,
        "hhi_10000": hhi(counter),
        "hhi_ex_china": hhi({k: v for k, v in counter.items() if k != "CHN"}),
        "china_pct": round(100 * counter["CHN"] / total, 4),
        "thai_pct_ex_china": round(100 * counter["THA"] / residual, 4),
    }


def us(root, monthly, code):
    ten = {}
    annual = {}
    monthly_gaps = {}
    for y in ("2023", "2024", "2025"):
        c = validated(records(root / f"items{y}.json", y), code)
        annual[y] = describe(c)
        months = [monthly[y + f"{m:02d}"] for m in range(1, 13)]
        target = (sum(c.values()), c["CHN"], c["THA"])
        monthly_gaps[y] = [
            t - sum(v) if None not in v else None
            for t, v in zip(target, zip(*months, strict=True), strict=True)
        ]
    for y in ("2025", "2026"):
        quantities = Counter()
        for m in range(1, 11):
            p = y + f"{m:02d}"
            c = validated(records(root / f"mix{p}.json", p), code)
            if monthly[p] != [sum(c.values()), c["CHN"], c["THA"]]:
                raise ValueError("Narrow and broad pulls disagree")
            quantities.update(c)
        ten[y] = quantities
    delta = ten["2026"].copy()
    delta.subtract(ten["2025"])
    if sum(delta.values()) != sum(ten["2026"].values()) - sum(ten["2025"].values()):
        raise AssertionError("Missing partner")
    return {
        "annual": annual,
        "annual_minus_months_world_china_thai": monthly_gaps,
        "jan_oct": {y: describe(c) for y, c in ten.items()},
        "changes_jan_oct": {
            "net": sum(delta.values()),
            "net_ex_china": sum(delta.values()) - delta["CHN"],
            "gains": sum(x for x in delta.values() if x > 0),
            "losses": sum(x for x in delta.values() if x < 0),
            "largest_absolute": dict(sorted(delta.items(), key=lambda x: -abs(x[1]))[:7]),
        },
    }


def mirror(pair):
    """World growth needs both totals. Both decisions require both US observations."""
    usa, world = [], []
    for rows in pair:
        u, w = (value(rows.get((EQUIPMENT, p))) for p in (842, 0))
        if u is not None and w is not None and u > w:
            return classify(None, None)
        usa.append(u)
        world.append(w)

    def change(a):
        return None if None in a else a[1] - a[0]

    return classify(change(usa), change(world))


def cell(row):
    return {
        "units": value(row),
        "kg": value(row, True),
        "units_status": status(row),
        "kg_status": status(row, True),
    }


def upstream(reporters):
    """Report valid paired measurements. Countries and products remain separate."""
    output = {}
    for k, by in reporters.items():
        entry = {}
        for code in (EQUIPMENT, COMPRESSOR, PARTS):
            rows = []
            for year in (0, 1):
                a, b = by["M"][year], by["X"][year]
                row = {
                    "in_cn": a.get((code, 156)),
                    "in_world": a.get((code, 0)),
                    "out_us": b.get((code, 842)),
                    "out_world": b.get((code, 0)),
                }
                rows.append(row)
            both = {}
            for mass, unit in [(False, "units"), (True, "kg")]:
                for key in rows[0]:
                    pair = [value(row[key], mass) for row in rows]
                    if None not in pair:
                        both[key + "_" + unit] = pair
            entry[code] = both
        output[k] = entry
    return output


def run(root):
    monthly = equipment_series(root)["monthly"]
    markets = {code: us(root, monthly[code], code) for code in GOODS}
    reporters = {
        label: {
            direction: [
                records(root / f"partner-{reporter}-{direction}-{y}.json", y, reporter, direction)
                for y in ("2024", "2025")
            ]
            for direction in ("M", "X")
        }
        for reporter, label in REPORTERS.items()
    }
    thai = reporters["THA"]["X"]
    return {
        "markets": markets,
        "decisions": mirror(thai),
        "thai_exports": [
            {str(k): cell(rows.get((EQUIPMENT, k))) for k in (842, 0)} for rows in thai
        ],
        "paired_valid_2024_25": upstream(reporters),
    }
