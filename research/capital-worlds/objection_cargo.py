"""An alternative to equally spaced deliveries, using published import months.

Ask for capacity to replace every unit in an *upper envelope* of candidate
cargo, allowing an adversarial mix. Never assign imports to a specific buyer.
All time and physical routing assumptions are conditional.
"""

from collections import defaultdict
from datetime import date, timedelta
from math import fsum
from pathlib import Path

from objection_cadence import deadlines, matrices, verify
from objection_casters import UNIT, capacity, ramp
from objection_csi import FIRST_RESPONSE, LAST_RESPONSE
from objection_flow import Lot, compress, frontier
from objection_harbor import BROAD, CSI_CODES, JAPAN_MEXICO, LA, WEST, Cell, extract
from objection_inputs import PREFIX
from objection_quarters import production, volumes
from objection_reserve import operations
from objection_supply import OUTPUT
from objection_witness import cover_rates

MONTHS = (*range(1804, 1813), *range(1901, 1908))
EXISTING = {1804, 1807, 1812, 1904, 1907}
FILL = 1905
ONE = timedelta(days=1)


def key(ym):
    parent = Path("reallocation/v1") if ym in EXISTING else PREFIX
    return str(parent / f"IMDB{ym}.ZIP")


def date_range(ym):
    if ym not in MONTHS:
        raise ValueError("Unexpected month")
    y, m = 2000 + ym // 100, ym % 100
    return date(y, m, 1), date(y + int(m == 12), m % 12 + 1, 1) - ONE


def interval(ym, lead, inner, rolling):
    """Half-open production dates, excluding the due day.

    For an exact rolling lead, take the intersection or union of all feasible
    windows in a month. For advance scheduling hold production open from the
    common certification-date bound. Include the entire first and last month
    whenever they intersect the horizon. No date prior to the first response.
    """
    if lead <= 31:
        raise ValueError("No common time guaranteed for short leads")
    a, b = date_range(ym)
    earliest = max(a, FIRST_RESPONSE + timedelta(days=lead))
    latest = min(b, LAST_RESPONSE + timedelta(days=365))
    if earliest > latest:
        return None
    start = LAST_RESPONSE if inner else FIRST_RESPONSE
    if rolling:
        start = max(start, (latest if inner else earliest) - timedelta(days=lead))
    end = earliest if inner else latest
    if start >= end:
        raise ValueError("Inverted production window")
    return start, end


def channels(row):
    if row.origin not in JAPAN_MEXICO or not row.hts.startswith(BROAD):
        return ()
    names = ["broad"]
    if row.duty:
        names.append("broad_duty")
    if row.near(WEST) or row.uncertain:
        names.append("west_broad")
    if row.near(LA):
        names.append("la_broad")
    if row.hts in CSI_CODES:
        names.append("codes")
        if row.near(LA):
            names.append("la")
            if row.duty:
                names.append("la_duty")
        if row.duty:
            names.append("duty")
        if row.provision == "69":
            names.append("chapter")
    return names


def aggregate(ym, rows):
    """Current period, then that month's cumulative. Check each dimension."""
    books = []
    audit = defaultdict(int)
    for current in (True, False):
        labels = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0]))
        for r, mo in rows:
            x = (
                Cell(r.hts, r.origin, r.entry, r.unlad, r.provision, *mo, r.uncertain)
                if current
                else r
            )
            for category in channels(x):
                values = labels[category][x.origin]
                for i, n in enumerate((x.consumption, x.general, x.value, x.duty)):
                    if n < 0:
                        raise ValueError("Negative raw series")
                    values[i] += n
            if x.origin in JAPAN_MEXICO and x.hts.startswith(BROAD):
                period = "mo" if current else "ytd"
                if x.value and not x.consumption:
                    audit[period + "_value_without_kg"] += x.value
                if x.consumption and not x.value:
                    audit[period + "_kg_without_value"] += x.consumption
                if x.consumption and x.hts in CSI_CODES and (x.duty > 0) != (x.provision == "69"):
                    audit[period + "_unmatched_rate_kg"] += x.consumption
        books.append({k: dict(v) for k, v in labels.items()})
    if ym not in MONTHS or not books[0]:
        raise ValueError("No published window")
    return (*books, dict(audit))


def units(rows):
    """Pool subcodes only within a single published customs cell."""
    total = defaultdict(lambda: [0] * 8)
    for r, mo in rows:
        if r.origin in JAPAN_MEXICO and r.hts.startswith(BROAD):
            k = r.hts, r.origin, r.entry, r.unlad, r.provision, r.uncertain
            for i, v in enumerate((r.consumption, r.general, r.value, r.duty, *mo)):
                total[k][i] += v
    return dict(total)


def missing_month(previous, following):
    """Cumulative June less current June and cumulative April, field by field."""
    result = {}
    for k in sorted(previous.keys() | following.keys()):
        earlier = previous.get(k, [0] * 8)
        later = following.get(k, [0] * 8)
        subtotal = [later[i] - later[i + 4] for i in range(4)]
        new = [subtotal[i] - earlier[i] for i in range(4)]
        if min(new) < 0:
            raise ValueError("Unexplained cumulative revision")
        result[k] = subtotal + new
    return result


def monthly(raw):
    """Check the reconstruction on adjacent direct reports before using it."""
    observations = {}
    history = {}
    tests = {}
    for ym in MONTHS:
        if ym == FILL:
            continue
        rows, meta = raw(ym)
        history[ym] = units(rows)
        observations[ym] = (*aggregate(ym, rows), meta)
        if ym in (1804, 1906):
            continue
        prior = history[ym - 1] if ym != 1901 else {}
        count = 0
        for k in prior.keys() | history[ym].keys():
            earlier = prior.get(k, [0] * 8)
            now = history[ym].get(k, [0] * 8)
            if any(now[i] - now[i + 4] != earlier[i] for i in range(4)):
                raise ValueError("Failed adjacent direct report")
            count += 1
        tests[str(ym)] = count
    pairs = missing_month(history[1904], history[1906])
    restored = [(Cell(*k[:5], *v[:4], k[5]), v[4:]) for k, v in pairs.items()]
    meta = {"derived_cells": len(pairs), "active": sum(any(v[4:]) for v in pairs.values())}
    observations[FILL] = (*aggregate(FILL, restored), meta)
    return observations, tests, history | {FILL: pairs}


def data(root):
    return monthly(lambda ym: extract(root / key(ym), ym))


def vector(panel, ym, scope, origin, cumulative=False):
    return panel[ym][int(cumulative)].get(scope, {}).get(origin, [0] * 4)


def amount(panel, ym, scope, col=0, cumulative=False):
    return sum(vector(panel, ym, scope, o, cumulative)[col] for o in JAPAN_MEXICO)


def audit(panel):
    names = [
        "la",
        "la_duty",
        "la_broad",
        "west_broad",
        "codes",
        "duty",
        "chapter",
        "broad",
        "broad_duty",
    ]
    monthly = {}
    check = {}
    for ym in MONTHS:
        monthly[str(ym)] = [amount(panel, ym, k) / 1000 for k in names]
    for k in names:
        residuals = []
        for o in sorted(JAPAN_MEXICO):
            for ym in MONTHS:
                if ym == 1804:
                    continue
                current = vector(panel, ym, k, o)
                previous = vector(panel, ym - 1, k, o, True) if ym % 100 > 1 else [0] * 4
                end = vector(panel, ym, k, o, True)
                residuals.append(
                    [x + y - z for x, y, z in zip(previous, current, end, strict=True)]
                )
        check[k] = [sum(abs(t[j]) for t in residuals) for j in range(4)]
    return {
        "columns": names,
        "monthly_t": monthly,
        "absolute_discrepancies_kg_general_kg_value_duty": check,
        "coverage": {str(ym): panel[ym][3] for ym in MONTHS},
        "zero_and_rate_checks": {str(ym): panel[ym][2] for ym in MONTHS if panel[ym][2]},
    }


def envelope(panel, scope, lead, *, general=False):
    amounts = {}
    for ym in MONTHS:
        if interval(ym, lead, False, False) is None:
            continue
        for origin in sorted(JAPAN_MEXICO):
            q = vector(panel, ym, scope, origin)[int(general)] / 1000
            if q:
                amounts[ym, origin] = q
    if not amounts:
        raise ValueError("Empty import envelope")
    return amounts


def reserve(orders, kind):
    """A single flow gives both the all-restrictive and mixed coverage tests.

    Each Japanese tonne may require Granite or accept Gary/Granite, each
    Mexican tonne Mon Valley or Gary/Granite. Include Japan on Granite, and
    independent reservation capacity for Mexico on Valley AND Gary/Granite.
    Valley is disjoint from the other two sites, so fixed background output
    supporting both extreme cases permits these reservations simultaneously.
    Use only one reservation per Mexican tonne. Every mixture can be served
    by deleting the unused alternatives, including partial orders.
    """
    if kind not in {"all", "restrictive", "shared"}:
        raise ValueError("Unknown dispatch")
    result = []
    for a, b, o, t in orders:
        if o not in JAPAN_MEXICO:
            raise ValueError("Unknown supplier group")
        if kind != "shared":
            site = "granite" if o == "JAPAN" else "valley"
            result.append(Lot(a, b, (site,), t))
        if kind == "shared" or (o == "MEXICO" and kind == "all"):
            result.append(Lot(a, b, ("gary", "granite"), t))
    if not result:
        raise ValueError("No cargo")
    return result


def program(lots, targets, *, alpha=1.0, fixed=None):
    """Optimize the guaranteed share with one production ledger for all mixes."""
    import numpy as np
    from scipy.optimize import linprog

    if not lots or not 0 <= alpha <= 1:
        raise ValueError("Bad reservation")
    base, extra = ramp(lots)
    slots = capacity(base, extra, alpha)
    ledger = production(slots, targets)
    n = len(slots)

    def constraints(x, y):
        return [({i: row[i] for i in np.flatnonzero(row)}, b) for row, b in zip(x, y, strict=True)]

    eq = constraints(ledger.eq, ledger.target)
    le = constraints(ledger.limits, ledger.rhs)
    # A finite innocuous upper bound, including very small imported amounts.
    top = 1 + sum(v for s, a, b, v in slots) * UNIT / fsum(lot.demand for lot in lots)
    bounds = list(ledger.bounds) + [(0.0, top)]
    limit = [{i: 1.0} for i in range(n)]
    for lot in lots:
        row = {n: -lot.demand / UNIT}
        for i, (s, a, b, v) in enumerate(slots):
            if s in lot.plants and a >= lot.start and b <= lot.end:
                j = len(bounds)
                bounds.append((0.0, v))
                row[j] = 1.0
                limit[i][j] = 1.0
        eq.append((row, 0.0))
    le.extend((row, v) for row, (*_, v) in zip(limit, slots, strict=True))
    x, y = matrices(eq, len(bounds))
    u, h = matrices(le, len(bounds))
    c = np.zeros(len(bounds))
    c[n] = -1
    fit = linprog(
        c,
        A_ub=u,
        b_ub=h,
        A_eq=x,
        b_eq=y,
        bounds=bounds,
        method="highs",
        options={"primal_feasibility_tolerance": 1e-9, "dual_feasibility_tolerance": 1e-9},
    )
    error = verify(fit, c, x, y, u, h, bounds)
    scale = float(fit.x[n])
    rates = cover_rates(slots, fit.x[:n], 1)
    result = frontier(compress(lots, rates))
    ratio_error = abs(result["ratio"] - scale) / max(1, scale)
    if ratio_error > 1e-7:
        raise ArithmeticError("Cargo network mismatch")
    response = {
        "ratio": round(scale, 9),
        "residual": round(error, 11),
        "network_relative_error": round(ratio_error, 11),
        "flow_gap_t": round(result["gap"], 9),
    }
    if fixed is not None:
        ref = frontier(compress(lots, fixed))
        if ref["ratio"] > scale * (1 + 1e-7) + 1e-7:
            raise ArithmeticError("Smooth dispatch beats optimum")
        response["smooth_ratio"] = round(ref["ratio"], 9)
    cuts = {}
    for site in ("granite", "valley"):
        year = sum(v for s, a, b, v in slots if s == site and a.year == 2018)
        residual = (year - OUTPUT[2018][site]) * UNIT
        due = fsum(q.demand for q in lots if q.plants == (site,) and q.end <= date(2019, 1, 1))
        if due * scale > residual + 1e-4:
            raise ArithmeticError("Violates annual capacity")
        cuts[site] = [round(due, 3), round(residual, 3)]
    response["annual_bounds_t"] = cuts
    return response


def evaluate(buckets, targets, smooth, lead, mode, kind="all", alpha=1):
    if mode not in {"parcels", "rolling", "advance"}:
        raise ValueError("Bad timing")
    out = {}
    for name, inside in (("inner", True), ("outer", False)):
        if mode == "parcels":
            start, at = (
                (LAST_RESPONSE, FIRST_RESPONSE) if inside else (FIRST_RESPONSE, LAST_RESPONSE)
            )
            orders = [
                (start, t, o, fsum(w for (m, k), w in buckets.items() if k == o) / 45)
                for t in deadlines(at, 45, lead)
                for o in sorted({k for m, k in buckets})
            ]
        else:
            orders = [
                (*interval(ym, lead, inside, mode == "rolling"), o, q)
                for (ym, o), q in buckets.items()
            ]
        out[name] = program(reserve(orders, kind), targets, alpha=alpha, fixed=smooth)
    if out["inner"]["ratio"] > out["outer"]["ratio"] + 1e-7:
        raise ValueError("Bad temporal sandwich")
    return out


def study(panel, source):
    targets = volumes(source)
    rates, _ = operations(targets)
    alt, _ = operations(targets, 0)
    out = {}
    for lead in (56, 80):
        tests = {}
        for scope in ("la", "la_broad", "west_broad", "duty", "broad_duty", "codes", "broad"):
            amounts = envelope(panel, scope, lead)
            acc = {
                "tonnes": round(fsum(amounts.values()), 3),
                "jp_mx_t": [
                    round(fsum(q for (ym, o), q in amounts.items() if o == k), 3)
                    for k in sorted(JAPAN_MEXICO)
                ],
                "by_year_end_t": round(fsum(q for (ym, o), q in amounts.items() if ym <= 1812), 3),
            }
            if scope in ("la", "west_broad", "duty", "broad_duty", "codes"):
                for mode in ("parcels", "advance", "rolling"):
                    acc[mode] = evaluate(amounts, targets, rates, lead, mode)
                acc["flexible_only"] = evaluate(amounts, targets, rates, lead, "rolling", "shared")
            if lead == 80 and scope in ("duty", "west_broad"):
                acc["slow"] = evaluate(amounts, targets, alt, lead, "rolling", alpha=0)
                acc["no_backup"] = evaluate(amounts, targets, rates, lead, "rolling", "restrictive")
            tests[scope] = acc
        out[str(lead)] = tests
    return out


def analyze(root, source):
    panel, tests, cells = data(root)
    checks = audit(panel)
    if any(any(row) for row in checks["absolute_discrepancies_kg_general_kg_value_duty"].values()):
        raise ArithmeticError("Monthly and cumulative measures diverge")
    return {"audit": checks, "direct_cell_checks": tests, "exposure": study(panel, source)}, cells
