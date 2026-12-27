"""Separate software payments, foreign affiliate supply and national income claims."""

import argparse
import json
import logging
from collections import Counter
from pathlib import Path

from payment_calls import CALLS, CLOUD, HERE, SOFTWARE, judge, receipt
from payments_data import LINES, PLACES, REVIEW, YEARS, national, raw_inputs

from data.evidence import read

TARGET = HERE / "payments.json"
WORLD = "All countries"
CHANNELS = {
    "distribution": (44,),
    "end_user": (56,),
    "software": SOFTWARE,
    "cloud": CLOUD,
    "computer": (55,),
    "other_computer": (58,),
    "all_services": (1,),
    "ip": (39,),
    "tci": (53,),
}


def row(d, name, year=2025):
    return dict(zip(LINES, d["amounts"][name][str(year)], strict=True))


def support(value):
    """Half-million ticks. Conserve BEA flags even if the other side has usable data."""
    if type(value) is int:
        return (2 * value - 1, 2 * value + 1) if value else (0, 0)
    if value == "(*)":
        return -1, 1
    if value not in ("(D)", "n.a.", "....."):
        raise ValueError("Unknown cell")
    return None


def interval(data, formula):
    # Combine like terms before bounding. A shared cell cannot move both ways.
    coefs = Counter()
    for n, name, lines, net in formula:
        for i in lines:
            coefs[name, i] += n
            if net:
                coefs[name, i + 103] -= n
    low = high = 0
    for (name, i), k in coefs.items():
        if not k:
            continue
        pair = support(row(data, name)[i])
        if not pair:
            return None
        a, b = sorted(k * x for x in pair)
        low += a
        high += b
    return [low, high]


def pair(observation, lines):
    """Displayed whole millions only. Leave marked small or suppressed cells unfilled."""
    out = []
    for shift in (0, 103):
        cells = [observation[i + shift] for i in lines]
        out.append(sum(cells) if all(type(x) is int for x in cells) else None)
    return [*out, None if None in out else out[0] - out[1]]


def share(n, d):
    return round(100 * n / d, 5) if d > 0 else None


def run_ratio(loss, gain):
    """Required multiple of the original receipts at 99.9% common displacement."""
    return round(1 + 999 * loss / (1000 * gain), 6) if gain > 0 else None


def exposure(info, elsewhere, total):
    if not 0 <= info <= total or not 0 <= elsewhere <= total:
        raise ValueError("Inconsistent populations")
    return [max(0, info + elsewhere - total), min(info, elsewhere)]


def margin(v):
    """Four cells in fixed order. Host affiliated and unaffiliated, then both elsewhere."""
    ha, hu, ea, eu = v
    return [sum(v), ha + ea, hu + eu, ha + hu, ha, hu, ea + eu, ea, eu]


def compatible(counts, record):
    """Cells in tenths of millions. Every displayed margin must round strictly."""
    return min(counts) >= 0 and all(
        abs(a - 10 * b) < 5 for a, b in zip(margin(counts), record, strict=True)
    )


def witnesses(per, ctrl):
    """Two explicit nonnegative 3 × 4 × 2 tables for the stated subset of margins."""
    # Choose adjustments inside half a million for the discrepant world margins.
    world = [1391886, 15373507, 2868952, 4901101]
    info = [278070, 3151900, 692230, 2734220]
    publishing = [15197, 970240, 75776, 522360]

    def subtract(a, b):
        return [x - y for x, y in zip(a, b, strict=True)]

    for v, name in zip(
        [world, info, publishing],
        ["All industries", "Information", "Software publishers"],
        strict=True,
    ):
        if not compatible(v, ctrl[name]):
            raise ValueError(f"Check world margins {name}")
    country = per["Ireland"]
    d = ctrl["Ireland"]
    local = [10 * d[k] for k in (4, 5, 7, 8)]
    if not compatible(local, d):
        raise ValueError("Check Irish destination cells")
    total = [publishing, subtract(info, publishing), subtract(world, info)]
    broad = 10 * country["information"]
    publishers = 10 * country["publishers"]
    other = sum(local) - broad
    outside = [0, 0, 0, other]
    ireland = subtract(local, outside)
    tables = {}
    for key, books in (("host", [0, publishers, 0, 0]), ("elsewhere", [0, 0, 0, publishers])):
        allocation = [books, subtract(ireland, books), outside]
        remainder = [subtract(allrow, part) for allrow, part in zip(total, allocation, strict=True)]
        if any(min(x) < 0 for x in allocation + remainder):
            raise ValueError("Negative flow in witness")
        if [sum(x) for x in allocation] != [publishers, broad - publishers, other] or [
            sum(v) for v in zip(*allocation, strict=True)
        ] != local:
            raise ValueError("Bad witness margins")
        tables[key] = {"ireland": allocation, "rest": remainder}
    return tables


def foreign(aff):
    per = aff["by_location"]
    x = per["Ireland"]
    ds = aff["world_total_host_elsewhere_elsewhere_unaffiliated"]
    t, h, o = x["total_host_elsewhere"]
    total = ds["Information"][2]
    b = exposure(x["information"], o, t)
    u = exposure(x["information"], x["elsewhere_unaffiliated"], t)
    routes = {k: share(z[2], z[0]) for k, z in ds.items()}
    if t != h + o or 2 * (2 * b[0] - 2) <= 2 * total + 1:
        raise ValueError("Check majority after rounding")
    cases = witnesses(per, aff["comparison_margins"])
    return {
        "third_share_by_industry": routes,
        "ireland_information": b,
        "ireland_unaffiliated_information": u,
        "ireland_publishers": exposure(x["publishers"], o, t),
        "ireland_fraction_floor_pct": share(b[0], total),
        "rounding_safe_floor_pct": share(2 * b[0] - 2, 2 * total + 1),
        "witness_tenths": cases,
    }


def aggregate_comparison(x, s):
    z = x["bop"]
    m = x["commerce"]
    if set(z) != set(m):
        raise ValueError("Different service headings")
    diff = {k: [a - b for a, b in zip(m[k], z[k], strict=True)] for k in m}
    error = [
        v - sum(row[j] for k, row in diff.items() if k != "total")
        for j, v in enumerate(diff["total"])
    ]
    if max(map(abs, error)) > 65:
        raise ValueError("Service totals fail rounding check")
    nom = national()
    q, p = nom["us_investment_musd_25_24"], nom["us_2017_price_index_milli_25_24"]
    return {
        "national": nom,
        "us_growth_pct": {
            k: {
                "spending": share(q[k][0] - q[k][1], q[k][1]),
                "price": share(p[k][0] - p[k][1], p[k][1]),
                "implied_quantity": share(q[k][0] * p[k][1] - q[k][1] * p[k][0], q[k][1] * p[k][0]),
            }
            for k in q
        },
        "commerce_minus_bop": diff,
        "difference_minus_categories": error,
        "broad_net_ip_and_tci": {
            "US_BEA": s["ip"][2] + s["tci"][2],
            "China_SAFE": z["ip"][2] + z["tci"][2],
            "China_MOFCOM": m["ip"][2] + m["tci"][2],
        },
        "nonsw_exports_plus_sw_imports_to_tie_musd": {
            k: v["ip"][0] + v["tci"][0] - s["software"][2] for k, v in (("SAFE", z), ("MOFCOM", m))
        },
        "china_narrow_software_outer_musd": {
            k: [-v["ip"][1] - v["tci"][1], v["ip"][0] + v["tci"][0]]
            for k, v in (("SAFE", z), ("MOFCOM", m))
        },
    }


def incidence(external, group, a, b, drop_x, drop_m):
    """Million dollars times thousandths. Positive amounts are losses to the chosen group."""
    if min(*external[:2], *group[:2]) < 0 or not 0 <= a <= 1 or not 0 <= b <= 1:
        raise ValueError("Fee or offset")
    if not 0 <= drop_x <= 1000 or not 0 <= drop_m <= 1000:
        raise ValueError("Displacement")
    return (external[0] + (1 - a) * group[0]) * drop_x - (external[1] + (1 - b) * group[1]) * drop_m


def offsets(external, group):
    cases = {}
    for label, ex, im in (("equal", 999, 999), ("exports", 999, 0), ("imports", 0, 999)):
        cases[label] = [
            incidence(external, group, a, b, ex, im) for a, b in ((0, 0), (0, 1), (1, 0), (1, 1))
        ]
    return cases


def compute(x):
    lock = receipt()
    if lock != read(HERE / "payments-lock.json"):
        raise ValueError("Frozen comparison changed")
    data = x["trade"]
    if data["lines"] != LINES:
        raise ValueError("Line order")
    intervals = {k: interval(data, formula) for k, formula in CALLS.items()}
    answers = judge(lambda rule: interval(data, rule))
    cross = {name: {k: pair(row(data, name), v) for k, v in CHANNELS.items()} for name in PLACES}
    trend = {
        n: {str(y): [pair(row(data, n, y), v)[2] for v in (SOFTWARE, CLOUD)] for y in YEARS}
        for n in REVIEW
    }
    ws = cross[WORLD]["software"]
    cases = {}
    for k in REVIEW:
        a = cross[k]
        fee = a["software"][2]
        cloud = a["cloud"]
        cases[k] = {
            "annual_fee_loss_1000usd": 999 * fee,
            "cloud_common_factor": run_ratio(fee, cloud[2]),
            "cloud_export_factor": run_ratio(fee, cloud[0]),
        }
    group = cross["Affiliated"]["software"]
    independent = cross["Unaffiliated"]["software"]
    if any(z != u + v for z, u, v in zip(ws, group, independent, strict=True)):
        raise ValueError("2025 affiliate partition")
    delta = ws[2] - trend[WORLD]["2023"][0]
    affiliated_change = group[2] - trend["Affiliated"]["2023"][0]
    abroad = foreign(x["affiliates"])
    ctrl = x["affiliates"]["comparison_margins"]
    geo = x["affiliates"]["by_location"]["Ireland"]
    rights = row(data, "Ireland")[44]
    local = row(data, "Unaffiliated")[44]
    irish = exposure(row(data, "Affiliated")[44], rights, row(data, WORLD)[44])
    cert = {
        "global": [*ws[:2], *cross[WORLD]["cloud"][:2]],
        "affiliated": [*group[:2], *cross["Affiliated"]["cloud"][:2]],
        "external": [*independent[:2], *cross["Unaffiliated"]["cloud"][:2]],
        "mainland": [*cross["China"]["software"][:2], *cross["China"]["cloud"][:2]],
        "royalty": [row(data, WORLD)[44], local, rights, irish[0], irish[1]],
        "host": [
            *geo["total_host_elsewhere"],
            geo["information"],
            geo["publishers"],
            ctrl["Information"][6],
        ],
        "rates": [1000, 999],
        "corners": offsets(independent, group)["equal"],
        "margins": [
            a
            for name in ("All industries", "Information", "Software publishers", "Ireland")
            for a in ctrl[name]
        ],
        **{
            name + "_table": [
                val for loc in ("ireland", "rest") for row_ in table[loc] for val in row_
            ]
            for name, table in abroad["witness_tenths"].items()
        },
    }
    return {
        "prediction_sha256": lock["prediction_sha256"],
        "decisions": answers,
        "half_million_intervals": intervals,
        "certificates": cert,
        "cross_section_x_m_net": cross,
        "trend_net_software_cloud": trend,
        "shares_pct": {
            "china_net": share(cross["China"]["software"][2], ws[2]),
            "ireland_net": share(cross["Ireland"]["software"][2], ws[2]),
            "affiliated_gross": share(group[0], ws[0]),
            "affiliated_net": share(group[2], ws[2]),
            "affiliated_net_change_2023_25": share(affiliated_change, delta),
            "software_to_services_net": share(ws[2], cross[WORLD]["all_services"][2]),
        },
        "royalties": {
            "affiliated_ireland_musd": irish,
            "affiliated_minimum_after_rounding_musd": rights - local - 1,
        },
        "fixed_volume": cases,
        "offset_losses_1000usd": offsets(independent, group),
        "affiliate_constraint": abroad,
        "accounts": aggregate_comparison(x, cross[WORLD]),
        "inputs": x,
    }


def main():
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--root", type=Path)
    group.add_argument("--check", action="store_true")
    p.add_argument("--write", type=Path)
    args = p.parse_args()
    if args.write and not args.root:
        p.error("Rebuild from source tables before writing")
    data = raw_inputs(args.root) if args.root else read(TARGET)["inputs"]
    out = compute(data)
    if args.write:
        args.write.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    elif read(TARGET) != out:
        raise ValueError("Software payment results changed")
    print(f"Eight frozen comparisons {dict(Counter(out['decisions'].values()))}")
    print("Checked 14 groups, 44 time points, 13 Chinese accounts and 2 affiliate allocations.")
    if args.root:
        print(data["trade"]["audit"])


if __name__ == "__main__":
    main()
