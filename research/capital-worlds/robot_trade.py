"""Test a sealed set of physical trade claims and bound two-code mirror matches."""

import argparse
import hashlib
import json
from collections import Counter
from decimal import Decimal
from itertools import product
from pathlib import Path

from trade_calls import HERE, judge, seal

from data.evidence import read

CODES = ("842870", "847950")
YEARS = (2022, 2023, 2024, 2025)
CN, JP, US = (156, 392, 842)
REPORTERS = (CN, JP, US)
FLOW = ("M", "X")
LEDGER = HERE / "customs-files.json"
RESULT = HERE / "robot-trade.json"
# Fields stored in each bilateral or world aggregate, with all quantities scaled by 1,000.
FIELDS = ["qty", "netWgt", "primaryValue"]
COLUMNS = ["partner", "item_milli", "grams", "usd_milli", "item_status", "kg_status"]


def key(year, reporter, flow, code):
    return f"{year}-{reporter}-{flow}-{code}"


def milli(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (Decimal, int)):
        raise ValueError("Numeric or absent measure required")
    q = Decimal(value) * 1000
    if not q.is_finite() or q < 0 or q != q.to_integral_value():
        raise ValueError("Expected finite nonnegative measure to thousandths")
    return int(q)


def status(value, flag, *, units=None):
    if value is None:
        return "absent"
    if units is not None and units != 5:
        return "unit"
    if flag is True:
        return "estimate"
    if flag is not False:
        return "flag"
    if units is not None and value % 1000:
        return "fraction"
    return "ok"


def compact(row):
    q, g, v = [milli(row.get(k)) for k in FIELDS]
    return [
        row["partnerCode"],
        q,
        g,
        v,
        status(q, row.get("isQtyEstimated"), units=row.get("qtyUnitCode", -1) or -1),
        status(g, row.get("isNetWgtEstimated")),
    ]


def rows_for(payload, year, reporter, flow, code):
    common = {
        "typeCode": "C",
        "freqCode": "A",
        "refPeriodId": year * 10000 + 101,
        "period": str(year),
        "refYear": year,
        "refMonth": 52,
        "reporterCode": reporter,
        "flowCode": flow,
        "partner2Code": 0,
        "classificationCode": "H6",
        "classificationSearchCode": "HS",
        "isOriginalClassification": True,
        "cmdCode": code,
        "aggrLevel": 6,
        "isLeaf": True,
        "customsCode": "C00",
        "motCode": 0,
        "mosCode": "0",
    }
    rows = payload["data"]
    if payload["error"] or not 0 < len(rows) == payload["count"] < 500:
        raise ValueError("Empty, truncated or error response")
    cells = {}
    for row in rows:
        partner = row["partnerCode"]
        if type(partner) is not int or partner < 0 or partner in cells:
            raise ValueError("Invalid or duplicate partner")
        dims = dict(common, isAggregate=partner == 0, isReported=partner != 0)
        if any(row[k] != z or type(row[k]) is not type(z) for k, z in dims.items()):
            raise ValueError("Mismatched selection or aggregation")
        cells[partner] = compact(row)
    return cells


def residuals(cells):
    """Partner sum less world. Include estimates here, but require complete, like units."""
    out = []
    for i in (1, 2, 3):
        if (
            0 not in cells
            or len(cells) == 1
            or any(row[i] is None or (i == 1 and row[4] == "unit") for row in cells.values())
        ):
            out.append(None)
        else:
            out.append(sum(r[i] for p, r in cells.items() if p != 0) - cells[0][i])
    return out


def input_tables(root, docs):
    out = {}
    sizes = Counter()
    for args in product(YEARS, REPORTERS, FLOW, CODES):
        k = key(*args)
        f = k + ".json"
        raw = (root / "robot-trade/work" / f).read_bytes()
        if hashlib.sha256(raw).hexdigest() != docs[f]["sha256"]:
            raise ValueError(f"Input changed in {f}")
        cells = rows_for(json.loads(raw, parse_float=Decimal), *args)
        sizes[args[0]] += len(cells)
        # Only world totals, Japan's paired flows and direct Chinese supplies to US.
        _, reporter, flow, _ = args
        keep = {0}
        if reporter in (CN, US) and flow == "M":
            keep.add(JP)
            if reporter == US:
                keep.add(CN)
        elif reporter == JP and flow == "X":
            keep.update((CN, US))
        out[k] = {
            "n": len(cells),
            "gap": residuals(cells),
            "totals": [cells[p] for p in sorted(keep) if p in cells],
        }
    if len(out) != len(docs) or list(sizes.values()) != [608, 626, 647, 690]:
        raise ValueError("Recheck annual selection")
    print(f"Verified {len(docs)} responses, {sizes.total()} partner and world records.")
    return out


def part(table, reporter, flow, partner, field, *, year=2025, codes=CODES, estimates=False):
    i = FIELDS.index(field) + 1
    total = 0
    for code in codes:
        chosen = [r for r in table[key(year, reporter, flow, code)]["totals"] if r[0] == partner]
        if len(chosen) != 1:
            return None
        row = chosen[0]
        if row[i] is None:
            return None
        if i in (1, 2) and row[i + 3] != "ok" and not (estimates and row[i + 3] == "estimate"):
            return None
        total += row[i]
    return total


def whole(table, *args, **kwargs):
    q = part(table, *args, "qty", **kwargs)
    if q is None:
        return None
    if q % 1000:
        raise ValueError("Expected unestimated whole items")
    return q // 1000


def pct(amount, base):
    if base in (None, 0) or amount is None:
        return None
    return round(100 * amount / base, 5)


def gap_pct(x, m):
    return pct(x - m, m) if x is not None and m is not None else None


def match(a, b, c, d, budget):
    """Largest count match with at most budget reclassifications in either direction combined."""
    if any(type(k) is not int or k < 0 for k in (a, b, c, d, budget)):
        raise ValueError("Nonnegative items and budget required")
    return min(a + b, c + d, min(a, c) + min(b, d) + budget)


def mirror(table, year, partner):
    routes = [(partner, "M", JP), (JP, "X", partner)]
    items = [whole(table, *r, year=year, codes=[code]) for r in routes for code in CODES]
    pair = [part(table, *r, "primaryValue", year=year) for r in routes]
    masses = [part(table, *r, "netWgt", year=year) for r in routes]
    result = {
        "items": items,
        "value_milli": pair,
        "value_gap_pct": gap_pct(*pair[::-1]),
        "grams": masses,
        "mass_gap_pct": gap_pct(*masses[::-1]),
    }
    if None in items:
        return result
    m = sum(items[:2])
    x = sum(items[2:])
    same = match(*items, 0)
    any_code = match(*items, m)
    result.update(
        imports=m,
        exports=x,
        gap_pct=gap_pct(x, m),
        same_code=same,
        any_code=any_code,
        changes_for_max=any_code - same,
        missing_at_least=m - any_code,
        missing_share_pct=pct(m - any_code, m),
    )
    return result


def survey(table, reporter, year, codes):
    out = {}
    for field in FIELDS:

        def amount(flow, partner, *, field=field):
            return part(table, reporter, flow, partner, field, year=year, codes=codes)

        m, x = amount("M", 0), amount("X", 0)
        out[field] = {"imports": m, "exports": x, "net_exports": None if None in (m, x) else x - m}
        for p in [JP, CN] if reporter == US else [JP] if reporter == CN else []:
            out[field][f"share_{p}_pct"] = pct(amount("M", p), m)
    return out


def build(table, fleet):
    locked = seal()
    if locked != read(HERE / "trade-lock.json"):
        raise ValueError("Prediction receipt changed")
    score = judge(lambda *args: part(table, *args))
    coverage = {}
    for i, field in enumerate(FIELDS):
        gaps = [r["gap"][i] for r in table.values() if r["gap"][i] is not None]
        coverage[field] = [len(gaps), sum(g != 0 for g in gaps), max(map(abs, gaps))]
    years = {}
    for year in YEARS:
        years[str(year)] = {
            "pooled": {str(c): survey(table, c, year, CODES) for c in REPORTERS},
            "Japan_mirror": {str(c): mirror(table, year, c) for c in (CN, US)},
        }
    separate = {code: {str(c): survey(table, c, 2025, [code]) for c in REPORTERS} for code in CODES}
    cn, us = [fleet["installs_2023_25"][k][-1] for k in ("CN", "US")]
    production = fleet["china_produced_sets"]
    mi, xi, mu, xu = [whole(table, c, f, 0) for c in (CN, US) for f in FLOW]
    certificates = {}
    for c in (CN, US):
        z = years["2025"]["Japan_mirror"][str(c)]
        certificates[str(c)] = z["items"] + [
            z[k] for k in ("same_code", "changes_for_max", "any_code", "missing_at_least")
        ]
    certificates["supply"] = [production, mi, xi, cn, mu, xu, us]
    return {
        "prediction_sha256": locked["prediction_sha256"],
        "primary": score,
        "certificates": certificates,
        "shared_universe_check": {
            "china_supply_minus_use": production + mi - xi - cn,
            "us_imports_minus_uses": mu - xu - us,
            "us_share_pct": pct(mu - xu - us, mu),
        },
        "year": years,
        "separate_2025": separate,
        "gap_count_nonzero_absmax": coverage,
        "columns": COLUMNS,
        "table": table,
    }


def encode(v):
    # Keep one line per compact record so a change in one cell is reviewable.
    parts = {k: val for k, val in v.items() if k not in ("table", "year", "separate_2025")}
    s = json.dumps(parts, indent=2, allow_nan=False)[:-2]
    for key in ("year", "separate_2025", "table"):
        block = ",\n".join(
            "    " + json.dumps(k) + ": " + json.dumps(z, allow_nan=False)
            for k, z in v[key].items()
        )
        s += ",\n  " + json.dumps(key) + ": {\n" + block + "\n  }"
    return s + "\n}\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--root", type=Path)
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    if args.write and not args.root:
        parser.error("A full replay is required to write new results")
    table = (
        input_tables(args.root, read(LEDGER)["documents"]) if args.root else read(RESULT)["table"]
    )
    result = build(table, read(HERE / "vintage.json")["observed"])
    if args.write:
        args.write.write_text(encode(result))
    elif read(RESULT) != result:
        raise ValueError("Robot trade aggregates or scoring changed")
    print(f"Scored {len(result['primary'])} tests. {dict(Counter(result['primary'].values()))}")
    print("Compared 8 Japan mirrors and 12 annual balances.")


if __name__ == "__main__":
    main()
