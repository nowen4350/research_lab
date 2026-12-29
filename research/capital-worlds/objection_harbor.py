"""How many reported imports could even be candidates for the contested orders?

The ceiling assigns entire cells to *one* customer, without a market share,
grade, competitor, consumption or duty-paid assumption. Narrower cuts require
additional assumptions. Never match customs records to named firms.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import fsum
from zipfile import ZipFile

from objection_customs import check_layout
from objection_release import TAPES as INPUTS

CSI_CODES = {"7207120050", "7224900055"}
JAPAN_MEXICO = {"JAPAN", "MEXICO"}
LA = {"27"}
WEST = {"25", "26", "27", "28", "29", "30", "31", "32"}
BROAD = ("7207", "7218", "7224")


@dataclass(frozen=True, slots=True)
class Cell:
    hts: str
    origin: str
    entry: str
    unlad: str
    provision: str
    consumption: int
    general: int
    value: int
    duty: int
    uncertain: bool = False

    def near(self, region):
        return self.entry in region or self.unlad in region


def fields(raw, base):
    # One 15-digit field per quantity and value. See IMP_DETL and IMP_COMM.
    return tuple(int(raw[base + d : base + d + 15]) for d in (0, 105, 30, 60))


def extract(path, ym):
    """Match YTD and current-month consumption and general kg, value and duties."""
    stamp = str(200000 + ym).encode()
    with ZipFile(path) as archive:
        check_layout(
            archive,
            "IMP_DETL",
            (
                "17-18 dist_entry",
                "19-20 dist_unlad",
                "21-22 rate_prov",
                "44-58 con_qy1_mo",
                "149-163 gen_qy1_mo",
                "374-388 con_qy1_yr",
                "404-418 con_val_yr",
                "434-448 cal_dut_yr",
                "479-493 gen_qy1_yr",
            ),
        )
        check_layout(
            archive,
            "IMP_COMM",
            (
                "88-102 con_qy1_mo",
                "418-432 con_qy1_yr",
                "448-462 con_val_yr",
                "478-492 cal_dut_yr",
                "523-537 gen_qy1_yr",
            ),
        )
        districts = {
            s[:2].decode(): s[9:].decode().strip()
            for s in archive.read("DISTRICT.TXT").splitlines()
        }
        countries = {
            s[:4].decode(): s[11:].decode().strip()
            for s in archive.read("COUNTRY.TXT").splitlines()
        }
        if not districts["27"].startswith("LOS ANGELES") or not districts.keys() >= WEST:
            raise ValueError("District codes changed")
        names = [v for k, v in countries.items() if k in {"5880", "2010", "5700"}]
        if set(names) != JAPAN_MEXICO | {"CHINA"}:
            raise ValueError("Country codes changed")
        annual = {}
        for raw in archive.read("IMP_COMM.TXT").splitlines():
            if not raw.startswith(b"72") or raw[60:63] != b"KG ":
                continue
            hts = raw[:10].decode()
            if raw[66:72] != stamp or hts in annual:
                raise ValueError("Unexpected commodity row")
            annual[hts] = fields(raw, 417) + fields(raw, 87)
        if not annual.keys() >= CSI_CODES:
            raise ValueError("Commodity absent")
        audit = defaultdict(lambda: [0] * 8)
        rows = []
        with archive.open("IMP_DETL.TXT") as stream:
            for raw in stream:
                if raw[:2] != b"72":
                    continue
                hts = raw[:10].decode()
                if hts not in annual:
                    if hts.startswith(BROAD):
                        raise ValueError("Unmeasured semi-finished import")
                    continue
                if raw[22:28] != stamp:
                    raise ValueError("Unexpected date")
                origin = countries[raw[10:14].decode()]
                e, u, p = (raw[i : i + 2].decode() for i in (16, 18, 20))
                unknown = any(
                    k not in districts or k in {"00", "60", "70", "97", "98", "99"} for k in (e, u)
                )
                ytd = fields(raw, 373)
                month = fields(raw, 43)
                subtotal = audit[hts]
                for j, v in enumerate(ytd + month):
                    subtotal[j] += v
                rows.append((Cell(hts, origin, e, u, p, *ytd, unknown), month))
        if not rows or {k: tuple(v) for k, v in audit.items()} != annual:
            raise ValueError("Port detail and commodity totals disagree")
        return rows, {"items": len(annual), "detail": len(rows)}


def load(root):
    out, audit = {}, {}
    for key in sorted(INPUTS):
        ym = int(key[-8:-4])
        data, meta = extract(root / key, ym)
        audit[str(ym)] = meta
        out[ym] = data
    return out, audit


def overlap(annual, earlier):
    """Include the entire opening month. Negative changes cannot reduce the cap.

    Monthly vintages may differ. Difference at HS10, origin, entry, unlading,
    rate within the first year. Drop negative differences in each field.
    These sensitivity windows are diagnostics, never corrections to December.
    """

    def key(x):
        return x.hts, x.origin, x.entry, x.unlad, x.provision, x.uncertain

    values = defaultdict(lambda: [0] * 4)
    for sign, dataset in [(1, annual), (-1, earlier)]:
        for x, m in dataset:
            row = values[key(x)]
            for i, v in enumerate((x.consumption, x.general, x.value, x.duty)):
                row[i] += v if sign == 1 else m[i] - v
    result = []
    losses = Counter()
    for (h, o, e, u, p, flag), v in values.items():
        if min(v) < 0:
            losses["cells"] += 1
            losses["consumption_kg"] += max(0, -v[0])
            if h.startswith(BROAD):
                losses["broad_kg"] += max(0, -v[0])
        if max(v) > 0:
            result.append(Cell(h, o, e, u, p, *(max(0, t) for t in v), flag))
    return result, dict(losses)


def tonnes(rows, field="consumption"):
    return sum(getattr(r, field) for r in rows) / 1000


def cuts(rows, origins, codes):
    """Generous nested relaxations and separate district/quantity definitions."""
    source = [r for r in rows if r.origin in origins]
    exact = [r for r in source if r.hts in codes]
    nearby = [r for r in source if r.hts.startswith(BROAD)]
    port = [r for r in exact if r.near(LA)]
    duty = [r for r in exact if r.duty > 0]
    rate = [r for r in exact if r.provision == "69"]
    all_slab = [r for r in rows if r.hts in codes]
    return {
        "us_t": tonnes(exact),
        "us_general_t": tonnes(exact, "general"),
        "la_unlading_t": tonnes(r for r in exact if r.unlad in LA),
        "la_entry_t": tonnes(r for r in exact if r.entry in LA),
        "la_either_t": tonnes(port),
        "la_general_t": tonnes(port, "general"),
        "la_plus_unknown_t": tonnes(r for r in exact if r.near(LA) or r.uncertain),
        "la_any_origin_t": tonnes(r for r in all_slab if r.near(LA)),
        "la_broad_t": tonnes(r for r in nearby if r.near(LA)),
        "west_broad_plus_unknown_t": tonnes(r for r in nearby if r.near(WEST) or r.uncertain),
        "west_all_ch72_kg_t": tonnes(r for r in source if r.near(WEST) or r.uncertain),
        "us_broad_t": tonnes(nearby),
        "duty_cell_t": tonnes(duty),
        "provision_69_t": tonnes(rate),
        "la_duty_cell_t": tonnes(r for r in duty if r.near(LA)),
        "us_broad_duty_t": tonnes(r for r in nearby if r.duty > 0),
        "rate69_value_usd": sum(r.value for r in rate),
        "rate69_duty_usd": sum(r.duty for r in rate),
        "by_origin_la_t": {o: tonnes(r for r in port if r.origin == o) for o in sorted(origins)},
        "by_origin_la_duty_t": {
            o: tonnes(r for r in port if r.origin == o and r.duty > 0) for o in sorted(origins)
        },
        "by_origin_west_broad_t": {
            o: tonnes(r for r in nearby if r.origin == o and (r.near(WEST) or r.uncertain))
            for o in sorted(origins)
        },
        "by_origin_us_t": {o: tonnes(r for r in exact if r.origin == o) for o in sorted(origins)},
    }


def binned(demand, supply):
    """Exact country and code. No substitution or reuse across cells."""
    budget = Counter()
    demand_kg = Counter()
    for x in demand:
        if len(x.origins) != 1 or not x.kg:
            raise ValueError("Unsupported multi-origin call")
        demand_kg[x.origins[0], x.code] += x.kg
    for x in supply:
        budget[x.origin, x.hts] += x.consumption
    matched = [min(q, budget[k]) for k, q in demand_kg.items()]
    return {
        "calls": len(demand),
        "cells": len(demand_kg),
        "demand_t": round(fsum(demand_kg.values()) / 1000, 3),
        "possible_t": round(fsum(matched) / 1000, 3),
        "max_common": round(min(budget[k] / q for k, q in demand_kg.items()), 9),
        "zero_cells": sum(v == 0 for v in matched),
    }


def investigation(root, episodes):
    tapes, audit = load(root)
    evaluated = {"tape_audit": audit}
    for yr, mo, end, key in [(18, 4, 7, "early"), (20, 4, 4, "late"), (20, 7, 7, "nlmk")]:
        current = yr * 100 + 12
        extra = (yr + 1) * 100 + end
        annual = [a for a, m in tapes[current]]
        long = annual + [a for a, m in tapes[current + 100]]
        first, neg = overlap(tapes[current], tapes[yr * 100 + mo])
        narrow = first + [a for a, m in tapes[extra]]
        windows = {"calendar": annual, "two_years": long, "outer_months": narrow}
        if key == "nlmk":
            cases = [
                a.r
                for a in episodes
                if a.r.day.year == 2020 and a.r.buyer == "NLMK PENNSYLVANIA LLC"
            ]
            if len(cases) != 26:
                raise ValueError("Wrong court match")
            evaluated[key] = {"negative_differences": neg}
            for k, rows in windows.items():
                evaluated[key][k] = {
                    "recorded": binned(cases, rows),
                    "duty": binned(cases, [r for r in rows if r.duty > 0]),
                    "all_origin_codes_t": tonnes(
                        r for r in rows if r.origin == "RUSSIA" and r.hts.startswith(BROAD)
                    ),
                }
            continue
        origins = JAPAN_MEXICO if yr == 18 else {"JAPAN"}
        result = {k: cuts(rows, origins, CSI_CODES) for k, rows in windows.items()}
        result["negative_differences"] = neg
        if key == "late":
            cases = [
                a.r
                for a in episodes
                if str(a.r.day).startswith("2020-04")
                and a.r.buyer == "CALIFORNIA STEEL INDUSTRIES INC"
                and a.late == "DENIED"
            ]
            if (
                len(cases) != 24
                or any(r.origins != ("JAPAN",) for r in cases)
                or {r.code for r in cases} != CSI_CODES
            ):
                raise ValueError("April portal menu changed")
            result["denied_code_match"] = binned(cases, long)
        evaluated[key] = result
    return evaluated
