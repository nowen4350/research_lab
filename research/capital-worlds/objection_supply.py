"""Operational scenarios, from a direct matched claim to a permissive market.

The dated network consumes site *rates*, never annual output as an inventory.
Stories about which orders would be called are separate from the dispatcher.
"""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from math import fsum

from objection_archive import SELLERS, SLAB_CODES
from objection_flow import Lot, Rate, summarize
from objection_forms import CSI, compare, compatible
from objection_ledger import count, groups

NET = 0.90718474  # metric tonnes per US net ton
US = ("gary", "lakes", "valley", "granite")
AK = ("middletown", "dearborn")
US_CAP = dict(zip(US, (7500, 3800, 2900, 2800), strict=True))  # thousand net tons
OUTPUT = {
    2018: dict(zip(US, (5958, 2369, 2640, 926), strict=True)),
    2019: dict(zip(US, (4974, 1964, 2331, 2140), strict=True)),
}
AK_CAP = dict(zip(AK, (2_557_000, 1_910_000), strict=True))  # metric tonnes
AK_USAGE = 0.89
CSI_TOTAL = 2_300_000.0
MOTION = {
    # Operational scenario. Apply restart after the reported month and simple
    # equal-furnace reductions after the reported month of idling in 2019.
    ("granite", 2018): ((1, 0), (7, 1500), (11, 2800)),
    ("gary", 2019): ((1, 7500), (7, 5625), (12, 7500)),
    ("lakes", 2019): ((1, 3800), (7, 3800 * 2 / 3)),
}


def budgets(mode="adjusted"):
    """Smooth annual output over that year's active site segments, in proportion
    to modeled capability. This is a scenario, never measured monthly slack.
    """
    if mode not in ("adjusted", "nominal", "gross", "no_granite", "half"):
        raise ValueError("Unknown site schedule")
    lines = []
    for yr, outputs in OUTPUT.items():
        a, b = date(yr, 1, 1), date(yr + 1, 1, 1)
        for s, annual in US_CAP.items():
            profile = ((1, annual),)
            if mode not in ("gross", "nominal"):
                profile = MOTION.get((s, yr), profile)
            starts = [date(yr, m, 1) for m, val in profile]
            segments = [
                (lo, hi, rate * 1000 * NET / (b - a).days)
                for lo, hi, (_, rate) in zip(starts, starts[1:] + [b], profile, strict=True)
            ]
            cap = fsum((hi - lo).days * x for lo, hi, x in segments)
            baseline = 0 if mode == "gross" else outputs[s] * 1000 * NET
            if cap < baseline:
                raise ValueError("Operational ceiling below actual output")
            portion = 1 - baseline / cap
            if mode == "no_granite" and s == "granite":
                portion = 0.0
            lines.extend(Rate(s, lo, hi, x * portion) for lo, hi, x in segments)
        for s, annual in AK_CAP.items():
            share = 1 if mode == "gross" else 1 - AK_USAGE
            lines.append(Rate(s, a, b, annual * share / (b - a).days))
    if mode == "half":
        return [replace(rate, per_day=rate.per_day * 0.5) for rate in lines]
    return lines


def available(sites, start, end, rates):
    return fsum(
        rate.per_day * max(0, (min(rate.end, end) - max(rate.start, start)).days)
        for rate in rates
        if rate.plant in sites
    )


def budget_report():
    out = {}
    for mode in ("gross", "nominal", "adjusted"):
        rates = budgets(mode)
        out[mode] = {
            str(yr): {
                s: round(available((s,), date(yr, 1, 1), date(yr + 1, 1, 1), rates), 3)
                for s in US + AK
            }
            for yr in OUTPUT
        }
    return out


@dataclass(frozen=True, slots=True)
class Order:
    req: object
    form: object
    sites: tuple
    tonnes: float

    def lots(self, timing="annual", shift=30):
        # Approximate tender day. Delivery day itself is excluded from production.
        a = self.req.day + timedelta(days=shift)
        b = a + timedelta(days=365)
        if timing == "fixed":
            a = date(2018, 11, 1)
            b = date(2019, 11, 1)
        if a < date(2018, 1, 1) or b > date(2020, 1, 1):
            raise ValueError("Insufficient operational window")
        if timing == "annual" or timing == "fixed":
            return [Lot(a, b, self.sites, self.tonnes)]
        if timing == "56":
            return [Lot(a, a + timedelta(days=56), self.sites, self.tonnes)]
        if not self.form.lead or self.form.lead >= 365:
            raise ValueError("No delivery estimate")
        first = a + timedelta(days=self.form.lead)
        if timing == "import":
            return [Lot(a, first, self.sites, self.tonnes)]
        if timing == "first":
            q = self.tonnes / self.form.shipments
            lots = [Lot(a, first, self.sites, q)]
            if self.form.shipments > 1:
                lots.append(Lot(a, b, self.sites, self.tonnes - q))
            return lots
        raise ValueError("Unrecognized timing")


def orders(book, inputs, market):
    """Deduplicate objections on each docket and union routes. No tonnes counted twice."""
    needs, offers, _ = inputs
    if market not in {
        "bulk",
        "bulk_us",
        "bulk_ak",
        "production",
        "universe",
        "permissive",
        "native",
        "native_us",
        "native_ak",
        "csi",
        "csi_single",
        "csi_core",
    }:
        raise ValueError("Unexpected market")
    universe = {r.doc: r for r, c in book.pairs() if r.code in SLAB_CODES}
    out = []
    _, uss, ak = SELLERS
    for doc, r in sorted(universe.items()):
        n = needs[doc]
        if n.slab != "YES" or not r.tonnes or not n.shipments:
            raise ValueError("Not a dated slab lot")
        sites = set()
        for c in book.claims[doc]:
            if c.current != "YES" or c.seller not in (uss, ak):
                continue
            all_sites = US if c.seller == uss else AK
            if market in ("bulk", "bulk_us", "bulk_ak", "production", "universe"):
                if market == "bulk_us" and c.seller != uss:
                    continue
                if market == "bulk_ak" and c.seller != ak:
                    continue
                if market == "production" and "denied_production" not in book.flags[r.doc]:
                    continue
                sites.update(all_sites)
                continue
            o = offers.get(c.doc)
            if not compatible(r, n, o) or o.current != "YES" or o.share != 1.0:
                continue
            if c.seller == uss:
                if market == "native_ak":
                    continue
                if market in ("csi", "csi_single", "csi_core"):
                    if r.buyer != CSI or compare(n.chem, o.chem) != "same":
                        continue
                    if market == "csi_single":
                        sites.add("gary")
                        continue
                    if market == "csi_core":
                        sites.update(("gary", "lakes"))
                        continue
                if not o.plants:
                    raise ValueError("No declared U.S. sites")
                sites.update(o.plants)
            elif market in ("native", "native_ak"):
                for city, state, cap, usage, _ in o.named[:2]:
                    expected = {"MIDDLETOWN": "OHIO", "DEARBORN": "MICHIGAN"}
                    if state != expected[city] or AK_CAP[city.lower()] != cap or usage != AK_USAGE:
                        raise ValueError("Unverified AK assumption")
                    sites.add(city.lower())
        if market == "permissive":
            sites = set(US + AK)
        if market == "universe" or sites:
            out.append(Order(r, n, tuple(sorted(sites)), r.tonnes))
    return out


def resize(records, rule):
    """Apply, never infer, overlap and utilization assumptions."""
    if rule in ("full", "substitute"):
        return [replace(x, tonnes=x.tonnes * (0.4 if rule == "substitute" else 1)) for x in records]
    if rule == "clarified":
        mass = fsum(x.tonnes for x in records if x.req.buyer == CSI)
        if mass < CSI_TOTAL:
            raise ValueError("CSI volume above available sample")
        return [
            replace(x, tonnes=x.tonnes * CSI_TOTAL / mass) if x.req.buyer == CSI else x
            for x in records
        ]
    if rule == "past_cap":
        return [
            replace(x, tonnes=min(x.tonnes, x.form.past / 1000)) for x in records if x.form.past
        ]

    # Max within each stratum, keep the selected filing's window and routes.
    def key(x):
        base = (x.req.buyer, x.req.code)
        if rule == "buyer_code":
            return base
        if rule == "exact":
            return base + (x.req.received, x.req.origins, x.tonnes, x.form.dims, x.form.chem)
        if rule == "spec":
            return base + (x.form.dims, x.form.chem)
        raise ValueError("Unknown bundle")

    return [
        max(group, key=lambda x: (x.tonnes, -x.req.doc)) for group in groups(records, key).values()
    ]


def solve(records, mode="adjusted", timing="annual", shift=30):
    rates = budgets(mode)
    lots = [q for rec in records for q in rec.lots(timing, shift)]
    out = summarize(lots, rates)
    out.update(
        requests=len(records),
        buyers=len({x.req.buyer for x in records}),
        shift_days=shift if timing != "fixed" else None,
    )
    return out


def best_case(records, mode="adjusted", shift=30):
    """Two-sided bounds on the size safely covered under arbitrary composition.

    A common intersection of all routes and dates gives sufficient capacity
    for every mix up to that sum. The full union with unrestricted selection
    bounds what any mix could achieve. These bounds need not be tight.
    """
    lots = [x.lots(shift=shift)[0] for x in records]
    rates = budgets(mode)
    common = set.intersection(*(set(x.plants) for x in lots))
    start = max(x.start for x in lots)
    end = min(x.end for x in lots)
    sufficient = available(common, start, end, rates)
    return {
        "plants": sorted(common),
        "start": start.isoformat(),
        "end_exclusive": end.isoformat(),
        "sufficient_t": round(sufficient, 4),
        "fraction_for_2_3mt": round(CSI_TOTAL / sufficient, 8) if sufficient else None,
        "any_mix_at_2_3mt": sufficient >= CSI_TOTAL,
        "some_mix_upper_t": solve(records, mode, shift=shift)["call_1"]["covered_t"],
    }


def markets(book, inputs):
    scopes = (
        "csi",
        "native_us",
        "native_ak",
        "native",
        "bulk_us",
        "bulk_ak",
        "bulk",
        "universe",
        "production",
        "permissive",
    )
    cases = {k: orders(book, inputs, k) for k in scopes}
    if set(x.req.doc for x in cases["native"]) != {
        x.req.doc for k in ("native_us", "native_ak") for x in cases[k]
    }:
        raise ValueError("Joint docket union failed")
    results = {}
    for k, rs in cases.items():
        results[k] = solve(rs)
    for key in ("csi", "native_ak", "bulk", "permissive"):
        rs = cases[key]
        for mode in ("gross", "nominal", "half", "no_granite"):
            if key == "native_ak" and mode in ("nominal", "no_granite"):
                continue
            results[f"{key}_{mode}"] = solve(rs, mode)
        for timing in ("fixed", "56", "first", "import"):
            results[f"{key}_{timing}"] = solve(rs, timing=timing)
        for shift in (0, 90, 145):
            results[f"{key}_shift{shift}"] = solve(rs, shift=shift)
        for rule in ("exact", "spec", "buyer_code", "past_cap", "substitute"):
            results[f"{key}_{rule}"] = solve(resize(rs, rule))
        if key != "native_ak":
            results[f"{key}_clarified"] = solve(resize(rs, "clarified"))
    for k in ("csi_single", "csi_core"):
        rs = orders(book, inputs, k)
        results[k] = solve(rs)
        results[k + "_clarified"] = solve(resize(rs, "clarified"))
    for k in ("csi", "bulk"):
        reduced = resize(cases[k], "clarified")
        for variant in ("gross", "no_granite", "half"):
            results[f"{k}_clarified_{variant}"] = solve(reduced, variant)
        for timing in ("first", "import", "56"):
            results[f"{k}_clarified_{timing}"] = solve(reduced, timing=timing)
    # Keep the independent buyers at their stated tonnes. Show how much of
    # the difficulty survives removing the biggest requester's book entirely.
    for k in ("native", "native_ak", "bulk", "permissive"):
        rs = cases[k]
        results[k + "_outside_csi"] = solve([x for x in rs if x.req.buyer != CSI])
    combined = cases["universe"]
    return {
        "net_to_metric": NET,
        "site_budgets_t": budget_report(),
        "any_mix": {k: best_case(cases["csi"], k) for k in ("adjusted", "nominal", "half")},
        "by_mix_shift": {str(d): best_case(cases["csi"], shift=d) for d in (0, 90, 180)},
        "no_affirmative": count(x.req for x in combined if not x.sites),
        "schedules": results,
    }
