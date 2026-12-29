"""Match the numeric chemistry and dimensional evidence, including free-text tolerances.

Every capability check is conditional. A list of nominal caster outputs does
not certify per-plant assignments, marginal availability or exact dimensions
of the slabs after rolling. A description of a tolerance does not certify
that a mill can hit any chosen point inside it.
"""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from itertools import product
from math import fsum

from objection_archive import SELLERS
from objection_flow import compress, frontier
from objection_forms import CSI, compare, compatible
from objection_ledger import count, disposition, groups
from objection_primal import direct
from objection_quarters import timing_limits, volumes
from objection_supply import CSI_TOTAL, US, orders, resize

INCH = 25.4
THICKNESS = (8.00, 8.75, 9.11, 9.60, 12.00)


@dataclass(frozen=True)
class Profile:
    thickness: tuple
    width: float
    length: float

    def screen(self, dims, tol=0):
        """Smallest mismatch of any listed nominal gauge and checks of upper limits."""
        (low, high), (short, long), (narrow, wide) = dims
        if low is None or high is None or low > high or tol < 0:
            raise ValueError("Need an ordered interval and a nonnegative tolerance")
        mismatch = {
            t: round(max(0, low - tol - INCH * t, INCH * t - high - tol), 8) for t in self.thickness
        }
        upper = None
        if None not in (short, long, narrow, wide):
            if not 0 < narrow <= wide or not 0 < short <= long:
                raise ValueError("Invalid dimensions")
            upper = wide <= self.width * INCH and long <= self.length * INCH
        return mismatch, upper


def menu(offer):
    txt = offer.capability_note
    sizes = re.search(
        r'CAST INTO SLAB FORM AT ([0-9., "AND]+) THICKNESSES, AT WIDTHS THROUGH (\d+)", '
        r'AND VARIABLE LENGTHS THROUGH (\d+)"',
        txt,
    )
    if not sizes:
        raise ValueError("No advertised caster menu")
    return Profile(
        tuple(float(v) for v in re.findall(r'(\d+\.\d+)"', sizes[1])),
        float(sizes[2]),
        float(sizes[3]),
    )


def allowances(form):
    """Use only the tolerance on this very submission."""
    txt = form.dimension_note
    vals = re.findall(r"PLUS (\d+) MM, MINUS (\d+) MM", txt)
    if (
        len(vals) != 2
        or "THICKNESS" not in txt
        or "WIDTH" not in txt
        or any(a != b for a, b in vals)
    ):
        raise ValueError("Unverified buyer tolerance")
    return tuple(float(a) for a, b in vals)


def screen(orders_to_test, profile):
    result = {}
    for x in orders_to_test:
        t, w = allowances(x.form)
        if (t, w) != (7, 15):
            raise ValueError("Different tolerances")
        (a, b), _, (_, width) = x.form.dims
        mismatch, upper = profile.screen(x.form.dims, t)
        if a != b or not upper or width + w > profile.width * INCH:
            raise ValueError("Review order-specific size restrictions")
        result[x.req.doc] = mismatch
    return result


def summary(book, items, gaps):
    out = {}
    for mm, row in groups(items, lambda x: x.form.dims[0][0]).items():
        choice = {tuple(gaps[x.req.doc].items()) for x in row}
        if len(choice) != 1:
            raise ValueError("Non-uniform menu within thickness")
        cost = dict(choice.pop())
        out[f"{mm:g}"] = {
            **count(x.req for x in row),
            "fits_inches": sorted(k for k, v in cost.items() if v == 0),
            "distance_mm": min(cost.values()),
            "denied_production": count(
                x.req for x in row if disposition(book.flags[x.req.doc]) == "denied_production"
            ),
        }
    return out


def overrun(needs, rows):
    """Discrepancies only under same-order, consecutive manufacture then transport."""
    excess = defaultdict(list)
    for r in rows:
        form = needs[r.doc]
        if None in (form.manufacture, form.ocean, form.lead):
            raise ValueError("Missing lead time")
        gap = form.manufacture + form.ocean - form.lead
        if gap > 0:
            excess[f"{gap:g}"].append(r)
    return {key: count(v) for key, v in excess.items()}


def evidence(book, inputs):
    needs, offers, _ = inputs
    pairs = [
        (r, offers[c.doc])
        for r, c in book.pairs()
        if r.doc in needs and c.doc in offers and c.seller == SELLERS[1]
    ]
    profiles = Counter(menu(o) for r, o in pairs)
    if set(profiles) != {Profile(THICKNESS, 106, 480)}:
        raise ValueError("Heterogeneous pooled menus")
    p = next(iter(profiles))
    items = orders(book, inputs, "csi")
    gaps = screen(items, p)
    buyers = [book.requests[i] for i in needs]
    all_csi = [x for x in orders(book, inputs, "bulk") if x.req.buyer == CSI]
    # Off the CSI sample: check affirmative replies with fully specified
    # observed thickness intervals. Do not impute CSI's tolerances.
    other = [
        (r, o)
        for r, o in pairs
        if r.buyer != CSI and compatible(r, needs[r.doc], o) and o.current == "YES" and o.share == 1
    ]
    usable = [(r, o) for r, o in other if None not in needs[r.doc].dims[0]]
    jumps = [min(p.screen(needs[r.doc].dims)[0].values()) for r, o in usable]
    support = [
        r
        for r, o in usable
        if "CAPABILITY OF PRODUCING" in needs[r.doc].explanation
        and "US STEEL" in needs[r.doc].explanation
        and "CAPTIVE" in needs[r.doc].explanation
    ]
    out = {
        "us_documents_with_list": sum(profiles.values()),
        "stated_nominals_inches": list(p.thickness),
        "width_and_length_through_inches": [p.width, p.length],
        "tolerance_mm": [7, 15],
        "matched": summary(book, items, gaps),
        "extrapolate_menu_to_all_csi": summary(book, all_csi, screen(all_csi, p)),
        "other_us_yes_read_matched": count(r for r, o in other),
        "other_thickness_specified": count(r for r, o in usable),
        "other_explicit_buyer_capability_and_captive_language": count(support),
        "other_minimum_nominal_gap_mm": min(jumps, default=None),
        "other_chemistry": dict(Counter(compare(needs[r.doc].chem, o.chem) for r, o in usable)),
        "sequential_lead_gap_days": overrun(needs, buyers),
        "insufficient_reason": sum("INSUFFICIENT" in f.reason for f in needs.values()),
        "precision": [],
    }
    for delta in (0, 0.005 * INCH, 0.25, 0.5, 1.0):
        # One delta is either favorable adjustment OR worst-case dispersion,
        # not the sum of two allowances.
        exact = [x.req for x in items if min(gaps[x.req.doc].values()) <= delta]
        robust = [x.req for x in items if min(p.screen(x.form.dims, 7 - delta)[0].values()) == 0]
        out["precision"].append(
            {"delta_mm": delta, "possible": count(exact), "guaranteed": count(robust)}
        )
    return out


def assign(items, gaps, mapping, extra):
    """Combine orders with identical dates and eligible route sets in the direct LP."""
    groups_by_slot = defaultdict(list)
    for x in items:
        feasible = {mapping[k] for k, g in gaps[x.req.doc].items() if g <= extra}
        sites = tuple(sorted(feasible.intersection(x.sites)))
        groups_by_slot[x.req.day, sites].append(x)
    return [
        replace(xs[0], sites=sites, tonnes=fsum(x.tonnes for x in xs))
        for (_, sites), xs in groups_by_slot.items()
    ]


def twins(items, profiles, targets, extra, ratios):
    """Exhibit a reversal with unchanged background output and just one changed route.

    Choose extremes over the stress grid to find a witness, never to infer
    frequency. Both configurations must offer some route for every lot.
    """
    candidates = [
        (u - v, a, b)
        for a, u in ratios.items()
        if u > 1
        for b, v in ratios.items()
        if 0 < v < 1 and sum(x != y for x, y in zip(a, b, strict=True)) == 1
    ]
    if not candidates:
        return None
    _, high, low = max(candidates)

    def lots(sites):
        return assign(items, profiles, dict(zip(THICKNESS[:3], sites, strict=True)), extra)

    opt, rates = direct(lots(high), targets, schedule=True)
    results = {}
    for label, key in (("sufficient", high), ("short", low)):
        z = frontier(compress([x.lots()[0] for x in lots(key)], rates))
        if z["ratio"] > ratios[key] + 1e-7:
            raise ArithmeticError("Direct bound exceeded")
        results[label] = {
            "map": list(key),
            "same_schedule_ratio": round(float(z["ratio"]), 9),
            "any_schedule_ceiling": ratios[key],
            "binding_demand_t": round(float(z["cut_demand_t"]), 3),
            "eligible_t": round(float(z["cut_t"]), 3),
        }
    if abs(results["sufficient"]["same_schedule_ratio"] - opt["ratio"]) > 1e-7:
        raise ArithmeticError("Inconsistent assignment witness")
    return results


def assignments(items, profiles, targets, extra):
    """Thin support: each relevant nominal thickness is available at one works.

    A site may serve several gauges serially. The different assignments are
    sensitivity cases, not equiprobable worlds. Give the dispatcher the best
    quarterly schedule in each case. Enumerate the entire 4^3 grid.
    """
    ratios = {}
    nominals = THICKNESS[:3]
    unavailable = 0
    for sites in product(US, repeat=3):
        layout = dict(zip(nominals, sites, strict=True))
        grouped = assign(items, profiles, layout, extra)
        unavailable += int(any(not x.sites for x in grouped))
        r = direct(grouped, targets)
        ratios[sites] = r["ratio"]
    if len(ratios) != 64:
        raise AssertionError("Missing site combination")
    lower = min(ratios, key=ratios.get)
    upper = max(ratios, key=ratios.get)
    summary = {}
    for sites in (1, 2, 3):
        v = [r for key, r in ratios.items() if len(set(key)) == sites]
        summary[str(sites)] = {
            "maps": len(v),
            "fit": sum(w >= 1 for w in v),
            "ratios": [min(v), max(v)],
        }
    return {
        "gauges_inches": list(nominals),
        "same_schedule": twins(items, profiles, targets, extra, ratios),
        "by_distinct_sites": summary,
        "range_best_case": [ratios[lower], ratios[upper]],
        "min_map": list(lower),
        "max_map": list(upper),
        "maps_covering_priority": sum(r >= 1 for r in ratios.values()),
        "maps_missing_a_route": unavailable,
        "smallest_ratio_with_all_routes": min(r for r in ratios.values() if r > 0),
        "maps_at_75pct": sum(r * 0.75 >= 1 for r in ratios.values()),
        "by_eight_inch_site": {
            s: sum(r >= 1 for key, r in ratios.items() if key[0] == s) for s in US
        },
    }


def sensitivity(book, inputs, path):
    strict = orders(book, inputs, "csi")
    menu = Profile(THICKNESS, 106, 480)
    profile = screen(strict, menu)
    fits = [x for x in strict if min(profile[x.req.doc].values()) == 0]
    targets = volumes(path)
    out = {}
    for name, rows, delta in [("avoid_gap", fits, 0), ("allow_quarter_mm", strict, 0.25)]:
        selected = resize(rows, "clarified")
        if abs(fsum(x.tonnes for x in selected) - CSI_TOTAL) > 1e-6:
            raise ValueError("Priority scaling")
        out[name] = {
            "eligible": count(x.req for x in rows),
            "pooled": timing_limits(rows, targets),
            "one_site_per_nominal": assignments(selected, profile, targets, delta),
            "allow_all_four_named_in_narrative": assignments(
                [replace(x, sites=US) for x in selected], profile, targets, delta
            ),
        }
    return out
