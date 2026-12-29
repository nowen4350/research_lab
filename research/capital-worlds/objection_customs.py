"""Independent quantity envelope for *recorded imports*, never a demand forecast.

Read only the named text members. Match December year-to-date consumption and
general imports in kg. Sum the detail independently of the commodity table.
For a one-year delivery window inside two calendar years, give each matching
entry of both years to the requesters, with no other competition. Max flow
prevents reuse. Unsupported codes pass in full, unknown origin sets may use
any country. This bounds fulfillment via these recorded imports, on assumptions
about the accuracy of filed code, quantity and source and the statistical data.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from math import fsum
from pathlib import Path
from zipfile import ZipFile

from objection_archive import SLAB_CODES
from objection_flow import Lot, Rate, allocate, compress
from objection_forms import CSI
from objection_ledger import groups
from objection_route import SIZE

TAPES = Path("reallocation/v1")
PERIODS = (2018, 2019, 2020, 2021)


@dataclass
class Trade:
    labels: dict
    totals: dict
    countries: set
    by_code: dict
    rows: int


def decode_labels(raw):
    labels = {}
    for line in raw.splitlines():
        if line[:2] in (b"72", b"73") and line[210:213] == b"KG ":
            code = line[:10].decode()
            if code in labels:
                raise ValueError("Duplicate concordance code")
            labels[code] = line[10:160].decode().strip()
    return labels


def check_layout(archive, name, keys):
    text = archive.read(
        next(k for k in archive.namelist() if k.upper() == "DOCUMENTATION/" + name + ".LAY")
    )
    if any(
        " ".join(k.split()) not in " ".join(text.decode("latin1").lower().split()) for k in keys
    ):
        raise ValueError("Census layout drift")


def census(path, year):
    period = f"{year}12".encode()
    with ZipFile(path) as archive:
        check_layout(archive, "IMP_COMM", ("418-432 con_qy1_yr", "523-537 gen_qy1_yr"))
        check_layout(archive, "IMP_DETL", ("374-388 con_qy1_yr", "479-493 gen_qy1_yr"))
        check_layout(archive, "CONCORD", ("211-213 unit_qy1",))
        labels = decode_labels(archive.read("CONCORD.TXT"))
        countries = {
            line[:4].decode(): line[11:].decode().strip()
            for line in archive.read("COUNTRY.TXT").splitlines()
        }
        if countries.get("5700") != "CHINA" or len(set(countries.values())) != len(countries):
            raise ValueError("Nonunique country mapping")
        totals = {}
        for line in archive.read("IMP_COMM.TXT").splitlines():
            if line[:2] not in (b"72", b"73") or line[60:63] != b"KG ":
                continue
            code = line[:10].decode()
            if code in totals or line[66:72] != period:
                raise ValueError("Unexpected commodity period or repeat")
            totals[code] = int(line[417:432]), int(line[522:537])
        by_code = defaultdict(lambda: (Counter(), Counter()))
        n = 0
        with archive.open("IMP_DETL.TXT") as raw:
            for line in raw:
                if line[:2] not in (b"72", b"73"):
                    continue
                code = line[:10].decode()
                if code not in totals:
                    continue
                if line[22:28] != period:
                    raise ValueError("Unexpected year in detail")
                country = countries[line[10:14].decode()]
                first, second = by_code[code]
                first[country] += int(line[373:388])
                second[country] += int(line[478:493])
                n += 1
    if (
        not n
        or set(totals) != set(by_code)
        or any(tuple(sum(a.values()) for a in by_code[k]) != counts for k, counts in totals.items())
    ):
        raise ValueError("Trade files do not reconcile")
    return Trade(labels, totals, set(countries.values()), dict(by_code), n)


def archives(root):
    hist = {}
    for y in PERIODS:
        hist[y] = census(root / TAPES / f"IMDB{y % 100:02d}12.ZIP", y)
    focus = set(SIZE) | SLAB_CODES
    for code in focus:
        if len({h.labels[code] for h in hist.values()}) != 1:
            raise ValueError("Historical size class changed")
    return hist


def neighborhood(r, allowed):
    # The literal match deliberately leaves differently written names unrestricted.
    places = set(r.origins)
    return tuple(sorted(places)) if places and places <= allowed else ("*",)


def origin_optimum(jobs, supply):
    """Each tuple of alternatives is a demand class. Allocate *once* per country.

    Use one artificial slot for the two-year outer envelope. No subannual
    restriction here. Unknowns can use any remaining pool.
    """
    if not jobs or any(v < 0 for v in supply.values()):
        raise ValueError("Require nonnegative trade and positive demand")
    a, b = date(2000, 1, 1), date(2000, 1, 2)
    available = tuple(sorted(k for k, v in supply.items() if v > 0))
    lots = [Lot(a, b, available if k == ("*",) else k, v) for k, v in sorted(jobs.items()) if v > 0]
    caps = [Rate(k, a, b, supply[k]) for k in available]
    if not lots:
        return 0
    return allocate(compress(lots, caps)).served


def cap(records, first, second):
    """Conservative outer coverage, even admitting both years in full."""
    by_code = groups(records, lambda r: r.code)
    allowed = first.countries & second.countries
    free = unrestricted = 0
    limits = [0.0, 0.0]
    worldwide = [0.0, 0.0]
    mass = fsum(r.tonnes for r in records)
    for code, items in by_code.items():
        total = fsum(r.tonnes for r in items)
        if (
            not code
            or code not in first.totals
            or code not in second.totals
            or code not in first.labels
            or first.labels.get(code) != second.labels.get(code)
        ):
            free += total
            continue
        demand = Counter()
        for r in items:
            demand[neighborhood(r, allowed)] += r.tonnes
        unrestricted += demand[("*",)]
        for j in (0, 1):
            supply = first.by_code[code][j] + second.by_code[code][j]
            full = min(total, sum(supply.values()) / 1000)
            part = origin_optimum(demand, {k: v / 1000 for k, v in supply.items()})
            if part > full + 0.00001:
                raise ArithmeticError("Country restriction raised coverage")
            limits[j] += part
            worldwide[j] += full
    return {
        "requests": len(records),
        "missing_t": sum(not a.tonnes for a in records),
        "t": round(mass, 3),
        "unrestricted_code_t": round(free, 3),
        "unknown_origin_t": round(unrestricted, 3),
        "max_any_country_t": [round(x + free, 3) for x in worldwide],
        "max_listed_t": [round(x + free, 3) for x in limits],
        "min_outside_consumption_t": round(max(0, mass - free - limits[0]), 3),
    }


def check(book, episodes, hist):
    old = list({r.doc: r for r, c in book.pairs()}.values())
    slab = [r for r in old if r.code in SLAB_CODES]
    csi = [r for r in slab if r.buyer == CSI]
    later = [e for e in episodes if e.names and e.r.day.year == 2020]
    large = [e.r for e in later if SIZE.get(e.r.code) == "large"]
    key = "7304195080"
    a, b, c, d = (hist[y] for y in PERIODS)
    output = {
        "audit": {
            str(y): {
                "detail": h.rows,
                "codes": len(h.totals),
                "kg_labels": len(h.labels),
                "slab_t": sum(h.totals[k][0] for k in SLAB_CODES) / 1000,
                "large_t": sum(v[0] for k, v in h.totals.items() if SIZE.get(k) == "large") / 1000,
                "outlier_code_t": h.totals[key][0] / 1000,
                "outlier_code_china_poland_t": sum(
                    h.by_code[key][0][t] for t in ("CHINA", "POLAND")
                )
                / 1000,
            }
            for y, h in hist.items()
        }
    }
    output["2018"] = {
        label: cap(subset, a, b)
        for label, subset in [
            ("all", old),
            ("slab", slab),
            ("csi", csi),
            ("csi_no_brazil", [r for r in csi if "BRAZIL" not in r.origins]),
            ("ex_slab", [r for r in old if r.code not in SLAB_CODES]),
            ("china", [r for r in old if r.china]),
            ("only_china", [r for r in old if r.sole_china]),
        ]
    }
    output["2020"] = {
        name: cap(subset, c, d)
        for name, subset in [
            ("all", [x.r for x in later]),
            ("later_denied", [x.r for x in later if x.late == "DENIED"]),
            ("large", large),
            ("large_under_10kt", [r for r in large if r.tonnes < 10000]),
            (
                "large_balanced",
                [r for r in large if abs(fsum(v or 0 for k, v in r.portions) - (r.kg or 0)) < 1],
            ),
            ("large_china", [r for r in large if r.china]),
            ("large_only_china", [r for r in large if r.sole_china]),
            ("outlier_batch", [r for r in large if r.code == key and r.tonnes >= 10000]),
        ]
    }
    return output
