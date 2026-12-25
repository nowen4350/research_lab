"""Check reporting frequency, code granularity and geographic aggregation."""

from decimal import Decimal

from mirror_checks import OXIDE, at, monthly
from trade_mass import part, valid

from data.evidence import read

MEMBERS = [
    "AUT",
    "BEL",
    "BGR",
    "HRV",
    "CYP",
    "CZE",
    "DNK",
    "EST",
    "FIN",
    "FRA",
    "DEU",
    "GRC",
    "HUN",
    "IRL",
    "ITA",
    "LVA",
    "LTU",
    "LUX",
    "MLT",
    "NLD",
    "POL",
    "PRT",
    "ROU",
    "SVK",
    "SVN",
    "ESP",
    "SWE",
]
FIELDS = ["freq", "reporter", "partner", "product", "flow", "indicators", "time"]
EXTENDED = OXIDE + "00"
REPORTS = [
    ("BE", "US", OXIDE),
    ("BE", "US", EXTENDED),
    ("BE", "WORLD", OXIDE),
    ("EU27_2020", "US", OXIDE),
]


def series(doc, freq, country, dest, code):
    expected = [freq, country, dest, code, "2", "QUANTITY_IN_100KG"]
    dim = doc["dimension"]
    index = dim["time"]["category"]["index"]
    if (
        doc["source"] != "ESTAT"
        or doc["id"] != FIELDS
        or doc["size"] != [1] * 6 + [len(index)]
        or any(
            dim[n]["category"]["index"] != {x: 0}
            for n, x in zip(FIELDS[:-1], expected, strict=True)
        )
        or dim["product"]["category"]["label"][code].lower() != "antimony oxides"
        or set(index.values()) != set(range(len(index)))
    ):
        raise ValueError("Recheck Comext series identity")
    return {
        t: None
        if str(i) in doc.get("status", {}) or str(i) not in doc["value"]
        else 100 * Decimal(str(doc["value"][str(i)]))
        for t, i in index.items()
    }


def years(a, m, y):
    items = [m.get(f"{y}-{i:02d}") for i in range(1, 13)]
    if not a.get(str(y)) or a[str(y)] <= 0 or any(v is None or v < 0 for v in items):
        return None
    return [a[str(y)], *items]


def classify(left, right, reference, version=True):
    if not version or left is None or right is None or not all(reference):
        return {"decision": "open"}
    if any(len(row) != 13 for row in (left, right, reference)):
        raise ValueError("Check all months")
    max_error = max(abs(a - b) for a, b in zip(left, right, strict=True))
    totals = []
    inside = max_error <= 1
    for row in (left, right):
        m = sum(row[1:])
        gaps = [
            (m - row[0], row[0]),
            (row[0] - reference[0], reference[0]),
            (m - sum(reference[1:]), sum(reference[1:])),
        ]
        inside = inside and all(100 * abs(x) <= d for x, d in gaps)
        totals.append([part(x, d) for x, d in gaps])
    return {
        "decision": "pass" if inside else "fail",
        "max_product_gap_kg": str(max_error),
        "gaps_pct": totals,
        "annual": str(left[0]),
        "sum": str(sum(left[1:])),
        "by_month_less_UN": [str(a - b) for a, b in zip(left[1:], reference[1:], strict=True)],
    }


def aggregate(root, y, euwide, belgian, annual):
    imports = valid(read(root / f"u{y}-{OXIDE}.json"), y, OXIDE)
    exports = valid(read(root / f"x{y}-{OXIDE}.json"), y, OXIDE, 56, "X")
    union = [r for r in imports if r["partnerISO"] in MEMBERS]
    if len(set(MEMBERS)) != 27:
        raise ValueError("Revisit geographic definitions")
    good = bool(union) and all(
        r and r["netWgt"] and r["isNetWgtEstimated"] is False for r in union + [at(imports, 0)]
    )
    q = sum(Decimal(str(r["netWgt"])) for r in union) if good else None
    un_export = at(exports, 842)
    world = at(exports, 0)

    def quantity(row):
        return str(row["netWgt"]) if row and row["netWgt"] is not None else None

    return {
        "us_origins": len(union),
        "us_kg": str(q) if good else None,
        "eu_exports_kg": str(euwide[0]) if euwide else None,
        "eu_months_kg": str(sum(euwide[1:])) if euwide else None,
        "gap_pct": part(euwide[0] - q, q) if good and euwide else None,
        "be_to_world_kg": str(belgian[0]) if belgian else None,
        "be_world_months_kg": str(sum(belgian[1:])) if belgian else None,
        "un_be_to_world_kg": quantity(world),
        "be_to_us_kg": str(annual[0]) if annual else None,
        "un_be_to_us_kg": quantity(un_export),
    }


def build(root, imports):
    data = {}
    stamps = set()
    for r, p, h in REPORTS:
        for f in ("A", "M"):
            doc = read(root / f"eu-{f}-{r}-{p}-{h}.json")
            if p == "US" and r == "BE":
                stamps.add(doc["updated"])
            data[r, p, h, f] = series(doc, f, r, p, h)
    merged = {}
    checks = {}
    for y in range(2021, 2026):
        short, long, world, eu = [years(data[k + ("A",)], data[k + ("M",)], y) for k in REPORTS]
        merged[str(y)] = aggregate(root, y, eu, world, short)
        if y >= 2023:
            reported = imports["mirror"][str(y)]["be"]
            ref = [Decimal(reported) if reported else None]
            ref.extend(monthly(root, y, i, "xbe")[0] for i in range(1, 13))
            checks[str(y)] = classify(short, long, ref, len(stamps) == 1)
    return {"vintages": sorted(stamps), "comparison": checks, "geography": merged}
