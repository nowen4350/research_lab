"""Bound China's software-plus-database flow. Keep measurement and period assumptions visible."""

import argparse
import json
import logging
import re
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

from fixed_accounts import HERE, sha

from data.evidence import anchors, read

OUT = HERE / "investment.json"
LEDGER = HERE / "repricing-evidence.json"
# Private and public software, IP, fixed investment. Six seasonally adjusted annual rates.
SERIES = (
    "B985RC1Q027SBEA",
    "Y001RC1Q027SBEA",
    "FPI",
    "Y056RC1Q027SBEA",
    "Y055RC1Q027SBEA",
    "A782RC1Q027SBEA",
)


def sources(root):
    records = read(LEDGER)["documents"]
    for key, rec in records.items():
        path = root / "repricing/work" / key
        if sha(path) != rec["sha256"]:
            raise ValueError(f"Changed {key}")
        if rec["format"] != "xlsx":
            anchors(path, rec, compact=True)
    n = sum(len(rec.get("checks", [])) for rec in records.values())
    if (len(records), n) != (43, 108):
        raise ValueError("Revisit source coverage")
    print(f"Matched {len(records)} sources and {n} passages")


def receipt(records, name):
    return " ".join(m["text"] for m in records[name + ".html"]["checks"])


def numbers(records, name):
    # Amounts in billions with three decimals. All passages are human-selected.
    return [
        int(x.replace(",", "").replace(".", ""))
        for x in re.findall(r"[\d,]+\.\d{3}(?!\d)", receipt(records, name))
    ]


def states(records):
    ip, soft, pack, custom, own = numbers(records, "usannual")
    pub, public_ip, *pieces = numbers(records, "usgov")
    (fpi,) = numbers(records, "fpiann")
    (gdp,) = numbers(records, "gdp")
    (federal,) = numbers(records, "federal")
    (state,) = numbers(records, "state")
    if pack + custom + own != soft or len(pieces) != 3 or abs(sum(pieces) - federal - state) > 1:
        raise ValueError("Unreconciled annual lines")
    rows = [list(reversed(numbers(records, k))) for k in SERIES]
    if any(len(x) != 3 for x in rows):
        raise ValueError("Inconsistent quarters")
    sw, ipp, fx, gs, gi, gf = rows

    def last(a):
        return a[:0:-1]

    if (
        numbers(records, "usip") != last(ipp) + last(sw)
        or numbers(records, "usgovq") != last(gf) + last(gi) + last(gs)
        or numbers(records, "usfix") != last(fx) + last(sw)
    ):
        raise ValueError("Tables and series differ")
    totals = [soft + federal + state, ip + public_ip, fpi + pub]

    def report(triple):
        s, i, f = triple
        if not 0 < s < i < f:
            raise ValueError("Revisit denominators")
        return [*triple, round(1000000 * Q(s, i)), round(1000000 * Q(s, f))]

    qs = [[sw[j] + gs[j], ipp[j] + gi[j], fx[j] + gf[j]] for j in range(3)]
    first = [sum(r) for r in zip(*qs, strict=True)]
    return {
        "year": report(totals),
        "yearGDP": gdp,
        "yearGDPppm": round(1000000 * Q(totals[0], gdp)),
        "private": [soft, ip, fpi, pack, custom, own],
        "public": [federal, state, public_ip, pub, *pieces],
        "componentsSAAR": rows,
        "quarters": [report(row) for row in qs],
        "nineRateSum": report(first),
    }


def reports(records):
    def amount(k):
        (x,) = re.findall(r"(\d+)\s*亿元", receipt(records, k))
        return int(x)

    def rates(k):
        return [
            int(t.replace(".", "")) * 10
            for t in re.findall(r"(\d+\.\d)(?=%|\s*个\s*百分\s*点)", receipt(records, k))
        ]

    fall, ip = rates("july")
    again, u, change, pull = rates("julyread")
    growth, contribution, *annual = rates("share")
    annual_level, limited = [
        int(x) for x in re.findall(r"(\d+)\s*亿元", receipt(records, "china25"))
    ]
    if ip != again or len(annual) != 4 or "下降" not in receipt(records, "july"):
        raise ValueError("Align Chinese releases")
    return {
        "janJuly": [
            amount("july"),
            10000 - fall,
            10000 + ip,
            u,
            growth,
            contribution,
            change,
            pull,
        ],
        "earlier": [amount("prev"), annual_level, limited, annual[-1]],
        "janSep": [amount("sepfai"), rates("sepread")[-1]],
        "janNov": [amount("nov"), rates("novread")[-1]],
    }


def invert(f, t, j, u, g, k):
    """t and j are gross growth factors. g and k are changes divided by S0 and I0."""
    if min(t, j, u, g, k, f) <= 0 or k > g:
        raise ValueError("Requires positive reported increases and a feasible weight")
    old = k / g
    new = (old + k) / j
    if max(new, u) > 1:
        raise ValueError("Inconsistent totals")
    ip0 = f * u / j
    ip1 = f * u
    return {
        "ip0": ip0,
        "ip1": ip1,
        "old": old,
        "new": new,
        "share": u * new,
        "s0": ip0 * old,
        "s1": ip1 * new,
        "n0": ip0 * (1 - old),
        "n1": ip1 * (1 - new),
        "delta": u - u * t / j,
        "contribution": u * t * (j - 1) / j,
        "revised": f / t,
    }


def box(row):
    f, t, j, u, g, k, delta, pull = row

    def inputs(values):
        return invert(f, *[Q(x, 10000) for x in values])

    center = inputs((t, j, u, g, k))

    def consistent(x):
        return abs(x["delta"] * 10000 - delta) <= 5 and abs(x["contribution"] * 10000 - pull) <= 5

    if not consistent(center):
        raise ValueError("Reported changes require a different center")
    # Show the rectangular outer bounds attainable even with the other two releases.
    corners = [
        inputs((t + 5, j + a, u + b, g + c, k + d)) for a, b, c, d in product((-5, 5), repeat=4)
    ]
    feasible = [x for x in corners if consistent(x)]
    bounds = {}
    for key in ("ip0", "ip1", "old", "new", "share", "s0", "s1", "n0", "n1"):
        high = max(x[key] for x in corners)
        if high != max(x[key] for x in feasible):
            raise ValueError(f"Upper {key} not attained")
        low = min(x[key] for x in corners)
        if key == "n1":
            # N1/F1=(1-x)u+x*(pull/t), x=k(1+1/g) < 1.
            # Smallest u and j jointly violate the published IP contribution floor.
            a, b = Q(u - 5, 10000), Q(pull - 5, t + 5)
            x = Q(k + 5, 10000) * (1 + Q(10000, g - 5))
            if not b < a or not x < 1:
                raise ValueError("Invalid monotone region")
            low = f * ((1 - x) * a + x * b)
            jj = 10000 * a / (a - b)
            point = inputs((t + 5, jj, u - 5, g - 5, k + 5))
            if point[key] != low or not consistent(point) or abs(jj - j) > 5:
                raise ValueError("Lower n1 not attained")
        elif low != min(x[key] for x in feasible):
            raise ValueError(f"Lower {key} not attained")
        bounds[key] = (low, center[key], high)
    return bounds, center


def envelope(f, share, s_floor, n_floor, threshold, rho=Q(1)):
    """Carry only floors on the two disjoint July subsets into the longer period."""
    lo, hi = Q(share - 5, 10000), Q(share + 5, 10000)
    if not 0 <= rho <= 1 or min(s_floor, n_floor) < 0 or rho * (s_floor + n_floor) > lo * f:
        raise ValueError("Earlier amounts cannot be nested")
    s, n = rho * s_floor, rho * n_floor
    return {
        "lower": s / f,
        "upper": hi - n / f,
        "ipLower": s / (f * hi),
        "ipUpper": 1 - n / (f * hi),
        "carryThreshold": (hi - threshold) * f / n_floor,
        "marginUnderComparison": threshold - (hi - n / f),
    }


def ppm(q):
    return round(q * 1000000)


def build(records=None):
    if records is None:
        records = read(LEDGER)["documents"]
    us = states(records)
    china = reports(records)
    spans, pt = box(china["janJuly"])
    prev, full, _, annual = china["earlier"]
    cn = {
        "printed": china,
        "julyBands": {
            k: [(ppm(x) if k in ("old", "new", "share") else float(round(x, 3))) for x in v]
            for k, v in spans.items()
        },
        "checks": [
            ppm(pt["delta"]),
            ppm(pt["contribution"]),
            round(pt["revised"]),
            ppm(Q(china["janJuly"][0], prev) - 1),
        ],
    }
    cert = {
        "july": china["janJuly"],
        "annual": us["year"][:3],
        "nine": us["nineRateSum"][:3],
        "earlier": china["earlier"],
    }
    for k, period, label in (
        ("2025", [full, annual], "year"),
        ("nine", china["janSep"], "nineRateSum"),
        ("eleven", china["janNov"], "nineRateSum"),
    ):
        side = "0" if k == "2025" else "1"
        s = spans["s" + side][0]
        n = spans["n" + side][0]
        total, _, fi = us[label][:3]
        if k != "2025":
            cert["ch" + k] = period
        cn[k] = {
            str(rho): {key: ppm(z) for key, z in envelope(*period, s, n, Q(total, fi), rho).items()}
            for rho in (Q(1), Q(3, 4), Q(1, 2), Q(0))
        }
    s, _, f = us["nineRateSum"][:3]
    level, ip = china["janSep"]
    ceiling = Q(ip + 5, 10000) - spans["n1"][0] / level
    cn["usFractionOutsideAtFixedDenom"] = ppm(1 - ceiling * f / s)
    return {
        "units": (
            "USD millions, sum of annual rates for nine months. CNY 100m. "
            "Reports in bp, fitted shares in ppm."
        ),
        "us": us,
        "china": cn,
        "certificates": cert,
    }


def run():
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    p = argparse.ArgumentParser(description=__doc__)
    m = p.add_mutually_exclusive_group(required=True)
    m.add_argument("--check", action="store_true")
    m.add_argument("--build", action="store_true")
    m.add_argument("--root", type=Path)
    args = p.parse_args()
    if args.root:
        sources(args.root)
    out = build()
    if args.build:
        OUT.write_text(json.dumps(out, indent=2) + "\n")
    elif out != read(OUT):
        raise ValueError("Investment bridge changed")
    print("Three quarterly pairs and three partial identification intervals")


if __name__ == "__main__":
    run()
