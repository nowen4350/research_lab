"""Later portal reconciliation. This file uses outcomes and must follow both locks.

The last quarter here is a denominator check only. There are no 2021 requests.
Statuses are snapshots, never features. A date common to all names on a request
does not separate the actions of its sellers.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from math import fsum

from objection_archive import SELLERS
from objection_inputs import (
    OLD_END,
    Request,
    clean,
    mark_dates,
    parse_marks,
    portal_rows,
    request,
    seller_name,
    us_date,
)


@dataclass(frozen=True, slots=True)
class Entry:
    r: Request
    names: tuple
    dates: tuple
    early: str
    late: str

    @property
    def unique(self):
        return set(self.names)


def entry(raw):
    r = request(raw, True)
    marks = parse_marks(raw["objections"])
    names = tuple(seller_name(n) for n, stamp in marks)
    candidate = {tuple(t for t in mark_dates(stamp) if t >= r.day) for n, stamp in marks}
    if len(candidate) > 1 or () in candidate:
        raise ValueError("Shared portal date interpretation failed")
    return Entry(
        r, names, next(iter(candidate), ()), clean(raw["01/19 status"]), clean(raw["11/09 status"])
    )


def episodes(root):
    rows = []
    for header, row in portal_rows(root):
        if us_date(row[header.index("received_date")]).year <= 2020:
            rows.append(entry(dict(zip(header, row, strict=True))))
    if not rows or len({a.r.doc for a in rows}) != len(rows):
        raise ValueError("Empty or nonunique portal rows")
    return rows


def tonnes(records):
    return round(fsum(a.r.tonnes for a in records), 3)


def month_bound(end):
    """Exclusive endpoint, inclusive start one calendar year earlier."""
    if end.day != 1:
        raise ValueError("Use whole months")
    return end.replace(year=end.year - 1)


def interval(row, start, end):
    if not row.names or start >= end:
        raise ValueError("Expect dated objections and positive interval")
    within = [start <= t < end for t in row.dates]
    return (
        start <= row.r.day < end,
        all(within),
        any(within),
        within[0],
        within[-1],
    )


def totals(rows):
    return {
        "requests": len(rows),
        "distinct": sum(len(x.unique) for x in rows),
        "marks": sum(len(x.names) for x in rows),
        "once_t": tonnes(rows),
        "distinct_t": round(fsum(x.r.tonnes * len(x.unique) for x in rows), 3),
        "marks_t": round(fsum(x.r.tonnes * len(x.names) for x in rows), 3),
    }


def sellers(rows):
    data = defaultdict(list)
    for a in rows:
        for name in a.unique:
            data[name].append(a)
    bymass = {s: tonnes(z) for s, z in data.items()}
    return {
        "distinct_sellers": len(data),
        "largest_t": max(bymass.values(), default=None),
        "leaders_t": [bymass.get(k, 0) for k in SELLERS],
        "leaders_count": [len(data[k]) for k in SELLERS],
        "leaders_equal_split_t": [
            round(fsum(a.r.tonnes / len(a.unique) for a in data[k]), 3) for k in SELLERS
        ],
    }


def audit_window(records, end, *, full=False):
    """Pointwise bounds over possible month/day splits of each docket mark."""
    start = month_bound(end)
    groups = ("received", "must", "may", "earliest", "latest")
    selected = {k: [] for k in groups}
    for a in records:
        if a.names:
            for k, keep in zip(groups, interval(a, start, end), strict=True):
                if keep:
                    selected[k].append(a)
    r = {}
    for k, rows in selected.items():
        t = totals(rows)
        if full:
            r[k] = {**t, **sellers(rows)}
            if k in {"received", "must", "may"}:
                r[k]["any_china"] = totals([x for x in rows if x.r.china])
                r[k]["sole_china"] = totals([x for x in rows if x.r.sole_china])
                r[k]["later_denied"] = totals([x for x in rows if x.late == "DENIED"])
        else:
            r[k] = [t[q] for q in ("once_t", "distinct_t", "marks_t")]
    if full:
        unmarked = [x for x in records if start <= x.r.day < end and not x.names]
        r["blind_spot"] = {}
        for k, test in (
            ("all", lambda a: True),
            ("later_denied", lambda a: a.late == "DENIED"),
            ("withdrawn", lambda a: a.late == "WITHDRAWN"),
            ("early_open", lambda a: a.early == "PENDING-OBJECTION WINDOW OPEN"),
        ):
            z = [a for a in unmarked if test(a)]
            r["blind_spot"][k] = [len(z), tonnes(z)]
    return r


def provenance(records):
    a = [x for x in records if x.names]
    if not a:
        raise ValueError("No portal marks")
    multi = [x for x in a if len(x.unique) > 1]
    balanced = [x for x in a if abs(fsum(v or 0 for _, v in x.r.portions) - (x.r.kg or 0)) < 1]
    return {
        "menu": len(records),
        "period": [str(min(x.r.day for x in records)), str(max(x.r.day for x in records))],
        "total_records": totals(a),
        "ambiguous_date": sum(len(x.dates) > 1 for x in a),
        "after_60_even_at_earliest": sum((x.dates[0] - x.r.day).days > 60 for x in a),
        "multi_name_all_same_date_set": len(multi),
        "missing_or_zero_t": sum(not x.r.tonnes for x in a),
        "balanced_origin_parts": len(balanced),
        "balanced_origin_mass_t": tonnes(balanced),
        "early_open": sum(x.early == "PENDING-OBJECTION WINDOW OPEN" for x in records),
        "early_open_then_denied": sum(
            x.early == "PENDING-OBJECTION WINDOW OPEN" and x.late == "DENIED" for x in records
        ),
        "late": {
            k: [sum(x.late == k for x in records), sum(x.late == k for x in a)]
            for k in sorted({x.late for x in records})
        },
    }


def portal_dossier(records, court_ids):
    """Check every ID in the July NLMK complaint and the CSI April discrepancy."""
    july = [a for a in records if a.r.buyer == "NLMK PENNSYLVANIA LLC" and a.r.day.year == 2020]
    if (
        len(court_ids) != 26
        or set(court_ids) != {a.r.doc for a in july}
        or any(
            a.r.day != date(2020, 7, 15)
            or a.late != "DENIED"
            or a.unique != set(SELLERS)
            or len(a.names) != 3
            or a.r.origins != ("RUSSIA",)
            for a in july
        )
    ):
        raise ValueError("Court cohort or attribution changed")
    april = [
        a
        for a in records
        if a.r.buyer == "CALIFORNIA STEEL INDUSTRIES INC"
        and a.r.day.replace(day=1) == date(2020, 4, 1)
    ]
    if not any(a.r.doc == 82953 and SELLERS[1] in a.unique for a in april):
        raise ValueError("Missing court representative")
    denied = [a for a in april if a.late == "DENIED"]
    linked = [a for a in denied if SELLERS[1] in a.unique]
    possible = [
        a for a in denied if round(tonnes(denied) - a.r.tonnes, 3) == 425_000 and len(denied) == 24
    ]
    return {
        "nlmk_july": {
            "denied": totals(july),
            "codes": dict(Counter(a.r.code for a in july)),
            "mark_range": [
                str(min(a.dates[0] for a in july)),
                str(max(a.dates[-1] for a in july)),
            ],
            "all_three_every_request": True,
        },
        "csi_april": {
            "all": totals(april),
            "withdrawn": totals([a for a in april if a.late == "WITHDRAWN"]),
            "denied": totals(denied),
            "denied_us_steel_link": totals(linked),
            "early_open_late_denied": totals(
                [a for a in denied if a.early == "PENDING-OBJECTION WINDOW OPEN"]
            ),
            "remove_one_to_match_court": len(possible),
        },
    }


def rolling(records):
    """Scan every complete one-year window in the portal through December 2020.

    Use the intersection and union of the intervals induced by the recorded
    dates. The two readings are less than a year apart, so the union is connected.
    """
    from bisect import bisect_right

    end = date(2021, 1, 1)
    first = min(v.r.day for v in records).replace(year=2020)
    ends = [first + timedelta(days=k) for k in range((end - first).days + 1)]
    starts = [t.replace(year=t.year - 1) for t in ends]
    result = {}
    for label in ("received", "must", "may"):
        changes = [0.0] * (len(ends) + 1)
        for a in records:
            if not a.dates:
                continue
            left, right = a.dates[0], a.dates[-1]
            if label == "received":
                left = right = a.r.day
            elif label == "must":
                left, right = right, left
            if abs((left - right).days) >= 365:
                raise ValueError("Disjoint date intervals")
            lo, hi = bisect_right(ends, left), bisect_right(starts, right)
            if lo < hi:
                changes[lo] += a.r.tonnes
                changes[hi] -= a.r.tonnes
        series = []
        total = 0.0
        for day, increment in zip(ends, changes[:-1], strict=True):
            total += increment
            series.append((round(total, 3), str(day - timedelta(days=1))))
        result[label] = {
            "minimum": list(min(series)),
            "maximum": list(max(series)),
            "n": len(series),
        }
    return result


def check(records, court_ids):
    if min(a.r.day for a in records) <= OLD_END:
        raise ValueError("Mixed archival generations")
    intervals = [date(2020, m, 1) for m in range(7, 13)] + [date(2021, 1, 1)]
    return {
        "coverage": provenance(records),
        "rolling": rolling(records),
        "ordered_sellers": list(SELLERS),
        "november": audit_window(records, date(2020, 12, 1), full=True),
        "annual_by_last_month": {
            (end - timedelta(days=1)).strftime("%Y-%m"): audit_window(records, end)
            for end in intervals
        },
        **portal_dossier(records, court_ids),
    }
