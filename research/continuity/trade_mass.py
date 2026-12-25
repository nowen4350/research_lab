"""Reported net mass, kept separate from the supplementary quantity in kilograms."""

import re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from data.evidence import read

HERE = Path(__file__).resolve().parent
URL = (
    "https://comtradeapi.un.org/public/v1/preview/C/A/HS?period={}"
    "&reporterCode=842&cmdCode={}&flowCode=M&includeDesc=true"
)
ADDITIONAL = [
    "711031",
    "711039",
    "711041",
    "711049",
    "711019",
    "711029",
    "811010",
    "280530",
    "284690",
    "810820",
    "261100",
    "250410",
    "252921",
    "252922",
    "810110",
    "261590",
]


def predictions():
    pairs = re.findall(
        r"^\| (\d{6}) \| [^|]+ \| [^|]+ \| (\d+) \|$",
        (HERE / "sources-protocol.md").read_text(),
        re.MULTILINE,
    )
    if len(pairs) != 10 or len(dict(pairs)) != 10:
        raise ValueError("Expected ten locked partner predictions")
    return {k: int(v) for k, v in pairs}


def valid(doc, year, code, reporter=842, flow="M", month=None):
    rows = doc["data"]
    expected = {
        "typeCode": "C",
        "freqCode": "A" if month is None else "M",
        "reporterCode": reporter,
        "partner2Code": 0,
        "flowCode": flow,
        "customsCode": "C00",
        "motCode": 0,
        "period": str(year if month is None else 100 * year + month),
        "refYear": year,
        "cmdCode": code,
        "classificationCode": "H6" if year >= 2022 else "H5",
    }
    if month is not None:
        expected["refMonth"] = month
    if not 0 < len(rows) < 500 or len(rows) != doc["count"] or doc.get("error"):
        raise ValueError("Incomplete response")
    if any(
        any(r[k] != v for k, v in expected.items()) or type(r["partnerCode"]) is not int
        for r in rows
    ) or len({r["partnerCode"] for r in rows}) != len(rows):
        raise ValueError(f"Check partners or series for {year} {code}")
    return rows


def weigh(rows, field="netWgt"):
    if field not in ("netWgt", "altQty"):
        raise ValueError("Unknown field")
    mass = {}
    names = {}
    estimated = missing = other = 0
    for r in rows:
        p = r["partnerCode"]
        q = r[field]
        names[p] = r["partnerISO"]
        estimated += (
            r["isNetWgtEstimated" if field == "netWgt" else "isAltQtyEstimated"] is not False
        )
        other += field == "altQty" and r["altQtyUnitCode"] != 8
        missing += q is None
        if q is not None:
            v = Decimal(str(q))
            if v < 0 or not v.is_finite():
                raise ValueError("Invalid mass")
            mass[p] = v
    total = mass.pop(0, None)
    gap = None if total is None else sum(mass.values()) - total
    invalid = {
        "estimated": estimated,
        "unknown": missing,
        "other_unit": other,
        "bad_total": not total,
        "gap_over_kg": gap is not None and abs(gap) > 1,
    }
    ok = not any(invalid.values()) and bool(mass)
    report = {
        "kg": str(total) if total is not None else None,
        "gap": str(gap) if gap is not None else None,
        "partners": len(rows) - int(0 in names),
        "ok": ok,
        **{k: v for k, v in invalid.items() if v},
    }
    if ok:
        high = max(mass.values())
        report.update(
            leaders=sorted(names[p] for p, v in mass.items() if v == high),
            first_kg=str(high),
            share_pct=round(float(high * 100 / total), 4),
        )
    return report, mass if ok else None, names


def decision(tests):
    n = sum(x is not None for x in tests)
    hits = tests.count(True)
    return {
        "tested": n,
        "hits": hits,
        "decision": "open" if n < 6 else "pass" if 3 * hits >= 2 * n else "fail",
    }


def judge(rows, partner, field):
    report, mass, names = weigh(rows, field)
    if mass is None or partner not in mass:
        return None, report
    report["prior_source"] = names[partner]
    report["prior_kg"] = str(mass[partner])
    return mass[partner] == max(mass.values()), report


def primary(root, field="netWgt"):
    details = {}
    tests = []
    for h, p in predictions().items():
        rows = valid(read(root / f"u2025-{h}.json"), 2025, h)
        result, report = judge(rows, p, field)
        details[h] = {"match": result, **report}
        tests.append(result)
    return {**decision(tests), "details": details}


BE = ("261710", "811010", "282580")
YEARS = range(2021, 2026)


def panel(root, prefix, code):
    """Use the same six-digit code and text across the HS transition."""
    reporter, flow = {"u": (842, "M"), "b": (56, "M"), "x": (56, "X")}[prefix]
    sections = {}
    desc = set()
    for year in YEARS:
        data = valid(read(root / f"{prefix}{year}-{code}.json"), year, code, reporter, flow)
        desc.update(r["cmdDesc"] for r in data)
        sections[year] = data
    if len(desc) != 1:
        raise ValueError("Check six-digit definition across revisions")
    return sections


def part(v, total):
    return round(float(v * 100 / total), 4)


def collect(annual):
    """A missing mass anywhere blocks the pooled share. Do not invent partner observations."""
    bad = []
    mass = defaultdict(Decimal)
    total = Decimal(0)
    reported = {}
    for year, rows in annual.items():
        rec, amounts, _ = weigh(rows)
        if not rec["ok"]:
            bad.append(year)
            continue
        total += Decimal(rec["kg"])
        for p, v in amounts.items():
            mass[p] += v
            name = next(r["partnerISO"] for r in rows if p == r["partnerCode"])
            if reported.setdefault(p, name) != name:
                raise ValueError("Check partner coding")
    if bad:
        return {"excluded": bad}
    biggest = max(mass.values())
    r = {
        "kg": str(total),
        "leaders": sorted(reported[p] for p in mass if mass[p] == biggest),
        "share_pct": part(biggest, total),
        "first_kg": str(biggest),
    }
    if 156 in mass:
        r.update(china_kg=str(mass[156]), china_pct=part(mass[156], total))
    return r


def pool(annual):
    first = collect({y: annual[y] for y in YEARS if y < 2025})
    last = collect({2025: annual[2025]})
    changed = None
    if "leaders" in first and "leaders" in last:
        changed = set(last["leaders"]).isdisjoint(first["leaders"])
    result = {"before": first, "last": last, "changed": changed}
    if "excluded" in last:
        result["audit"] = weigh(annual[2025])[0]
        result["other_kg"] = weigh(annual[2025], "altQty")[0]
    return result


def reported(rows, partner):
    picked = {r["partnerCode"]: r for r in rows if r["partnerCode"] in (0, partner)}
    if len(picked) != 2 or any(
        r["netWgt"] is None or r["netWgt"] <= 0 or r["isNetWgtEstimated"] is not False
        for r in picked.values()
    ):
        return None
    return Decimal(str(picked[partner]["netWgt"]))


def mirror(us, belgium):
    imports = reported(us, 56)
    exports = reported(belgium, 842)
    row = {
        "us": str(imports) if imports else None,
        "be": str(exports) if exports else None,
        "decision": "open",
    }
    if exports and imports:
        gap = exports - imports
        row.update(
            gap=str(gap),
            gap_pct=part(gap, imports),
            decision="pass" if 10 * abs(gap) <= imports else "fail",
        )
    return row


def balance(belgian, amounts):
    """Input-side upper bound. No extraction chemistry is inferred."""
    feed = [weigh(belgian[code][2025])[0] for code in BE]
    if not all(r["ok"] for r in feed):
        return None
    gross = sum(Decimal(r["kg"]) for r in feed)
    checks = {}
    for side in ("us", "be"):
        if amounts[side]:
            q = Decimal(amounts[side])
            checks[side] = {
                "break_pct": part(gross, q),
                "residual_kg_at_75pct": str(max(Decimal(0), q * Decimal("0.75") - gross)),
            }
    return {"gross_kg": str(gross), **checks}


def build(root):
    all_us = {h: panel(root, "u", h) for h in list(predictions()) + ADDITIONAL}
    all_be = {h: panel(root, "b", h) for h in BE}
    out = panel(root, "x", "282580")
    mirror_rows = {str(y): mirror(all_us["282580"][y], out[y]) for y in YEARS}
    detail = {code: pool(a) for code, a in all_us.items()}
    eligible = [v["changed"] for v in detail.values() if v["changed"] is not None]
    return {
        "primary": primary(root),
        "alternate": primary(root, "altQty"),
        "pairs": detail,
        "matched": len(eligible),
        "changed": sum(eligible),
        "mirror": mirror_rows,
        "belgium": {k: pool(v) for k, v in all_be.items()},
        "balance": balance(all_be, mirror_rows["2025"]),
    }
