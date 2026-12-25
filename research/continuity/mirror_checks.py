"""Mirror diagnostics use only published observations. FOB is a dimension check."""

from decimal import Decimal

from trade_mass import part, reported, valid, weigh

from data.evidence import read

OXIDE = "282580"


def at(rows, partner):
    return next((r for r in rows if r["partnerCode"] == partner), None)


def annual(root, code, p):
    if p == 56 and code == OXIDE:
        path = root / "x2025-282580.json"
    else:
        path = root / f"other-{code}-{p}.json"
    response = read(path)
    if not response["data"] and response["count"] == 0 and not response.get("error"):
        return []
    return valid(response, 2025, code, p, "X")


def row_gap(us, other, partner):
    a = at(us, partner)
    b = at(other, 842)
    value = {"name": a["partnerISO"], "us_kg": str(a["netWgt"]), "match": None}
    if b is None:
        return {**value, "missing": "country" if other else "file empty"}
    if b["reporterISO"] != a["partnerISO"]:
        raise ValueError("Country match needs review")
    value.update(
        other_kg=str(b["netWgt"]) if b["netWgt"] is not None else None,
        aggregated=[r["isAggregate"] for r in (a, b)],
        reported=[r["isReported"] for r in (a, b)],
    )
    u, v = reported(us, partner), reported(other, 842)
    world = at(other, 0)
    value["estimated"] = [b["isNetWgtEstimated"], world["isNetWgtEstimated"] if world else None]
    if u and b["netWgt"] and b["isNetWgtEstimated"] is False:
        direct = Decimal(str(b["netWgt"]))
        value["bilateral_only"] = 10 * abs(direct - u) <= u
    if a["fobvalue"] and b["fobvalue"]:
        x, y = Decimal(str(a["fobvalue"])), Decimal(str(b["fobvalue"]))
        value["fob_gap_pct"] = part(y - x, x)
    if u is None or v is None:
        return {**value, "missing": "mass, estimate or world"}
    value.update(gap_pct=part(v - u, u), match=10 * abs(v - u) <= u)
    return value


def paired(root, imports):
    catalog = {
        r["id"]: r["reporterCodeIsoAlpha3"] for r in read(root / "reporters.json")["results"]
    }
    main, supp = {}, {}
    for code, summary in imports["pairs"].items():
        if "leaders" not in summary["last"]:
            continue
        us = valid(read(root / f"u2025-{code}.json"), 2025, code)
        _, masses, names = weigh(us)
        for p, amount in masses.items():
            if not (amount > 1000000 if code == OXIDE else amount == max(masses.values())):
                continue
            if catalog.get(p) != names[p]:
                raise ValueError("Reporter lookup mismatch")
            result = row_gap(us, annual(root, code, p), p)
            if code == OXIDE:
                supp[str(p)] = result
            else:
                result["majority"] = 2 * amount > Decimal(str(at(us, 0)["netWgt"]))
                main[f"{code}-{p}"] = result
    if len(main) != 22 or len(supp) != 9:
        raise ValueError("Check selected partners")
    scored = [r for r in main.values() if r["match"] is not None]
    hits = [r for r in scored if r["match"]]
    return {
        "decision": "open"
        if len(scored) < 10
        else "pass"
        if len(hits) * 2 > len(scored)
        else "fail",
        "tested": len(scored),
        "hits": len(hits),
        "majority_hits": sum(r["majority"] for r in hits),
        "sensitivity": sensitivity(scored, main),
        "primary": main,
        "oxide": supp,
    }


def sensitivity(scored, main):
    counts = {}
    for t in (10, 15, 25, 50):
        counts[t] = sum(
            100 * abs(Decimal(r["other_kg"]) - Decimal(r["us_kg"])) <= t * Decimal(r["us_kg"])
            for r in scored
        )
    primary = [r for r in scored if r["reported"] == [True, True]]
    direct = [r["bilateral_only"] for r in main.values() if "bilateral_only" in r]
    return {
        "tolerance_pct": {str(k): v for k, v in counts.items()},
        "both_reported": [sum(r["match"] for r in primary), len(primary)],
        "direction_only": [sum(direct), len(direct)],
        "negative_gaps": sum(Decimal(r["other_kg"]) < Decimal(r["us_kg"]) for r in scored),
        "majorities_tested": sum(r["majority"] for r in scored),
    }


def monthly(root, year, month, side):
    reporter, flow, partner = {"bus": (842, "M", 56), "xbe": (56, "X", 842)}[side]
    rows = valid(read(root / f"{side}-{year}{month:02}.json"), year, OXIDE, reporter, flow, month)
    r = at(rows, partner)
    if (
        not r
        or not r["netWgt"]
        or r["isNetWgtEstimated"] is not False
        or not r["fobvalue"]
        or any(r[field] != r["netWgt"] or r[field + "UnitCode"] != 8 for field in ("qty", "altQty"))
    ):
        raise ValueError("Review weight or quantity field")
    return Decimal(str(r["netWgt"])), Decimal(str(r["fobvalue"]))


def trajectory(root, year, mirror):
    measurements = {
        side: [monthly(root, year, i, side) for i in range(1, 13)] for side in ("bus", "xbe")
    }
    parts = {}
    for name, a, b in [("full", 0, 12), ("q1", 0, 3), ("q2", 3, 6), ("q3", 6, 9), ("q4", 9, 12)]:
        (u, x), (v, y) = [
            (sum(m for m, _ in rows[a:b]), sum(f for _, f in rows[a:b]))
            for rows in measurements.values()
        ]
        parts[name] = {
            "kg": [str(u), str(v)],
            "kg_gap": str(u - v),
            "fob_diff_pct": part(y - x, x),
            "fob_per_kg": [round(float(x / u), 3), round(float(y / v), 3)],
        }
    d = parts["full"]
    d["vs_annual_kg"] = [
        str(Decimal(x) - Decimal(mirror[side]))
        for x, side in zip(d["kg"], ("us", "be"), strict=True)
    ]
    gap = Decimal(d["kg_gap"])
    d["q1_fraction_of_gap"] = part(Decimal(parts["q1"]["kg_gap"]), gap) if gap else None
    return parts


def build(root, imports):
    return {
        "quarters": {
            str(y): trajectory(root, y, imports["mirror"][str(y)]) for y in (2023, 2024, 2025)
        },
        "comparison": paired(root, imports),
    }
