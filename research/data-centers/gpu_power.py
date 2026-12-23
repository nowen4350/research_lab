"""Reconcile a fiscal quarter with a modeled sales mix and reported cluster ratings."""

from argparse import ArgumentParser
from datetime import date, timedelta
from math import isclose

from ledger import read, report
from supply import HOURS

# Family-level power proxies only. A package sold separately need not go into such a system.
PROXY = {"H100/H200": "H100", "B200": "GB200", "B300": "GB300"}


def days(first, last):
    return (last - first).days + 1


def fiscal_calendar(quarterly, first, last):
    """Spread each complete quarter evenly over its actual calendar days."""
    daily = {}
    for end, q in quarterly.items():
        start, end = date.fromisoformat(q["start"]), date.fromisoformat(end)
        size = days(start, end)
        if size <= 0:
            raise ValueError("Bad sales period")
        for i in range(days(max(first, start), min(last, end))):
            d = max(first, start) + timedelta(days=i)
            if d in daily or not q["models"]:
                raise ValueError("Overlapping or empty sales periods")
            daily[d] = {k: (v["n"] / size, v["price"], v["w"]) for k, v in q["models"].items()}
    if not daily or len(daily) != days(first, last):
        raise ValueError("Incomplete fiscal period")
    return daily


def reported(e):
    rows = e["spacex"]["online"]
    if len({r["cluster"] for r in rows}) != len(rows):
        raise ValueError("Duplicate deployment")
    rates = {r["processor"]: 1000 * r["compute_mw"] / r["units"] for r in rows}
    if len(rows) != len(rates) or set(rates) != set(PROXY.values()):
        raise ValueError("Expected one power anchor per family")
    core = e["core_scientific"]
    paper = e["cluster_paper"]
    return rates, {
        "colossus_approx_units": sum(r["units"] for r in rows),
        "colossus_approx_compute_mw": sum(r["compute_mw"] for r in rows),
        "colossus_compute_kw_per_gpu": {k: round(v, 4) for k, v in rates.items()},
        "chronoscale_deployed_h100": e["chronoscale"]["deployed_h100"],
        "paper_allocated_kw_per_gb200": round(1000 * paper["mw"] / paper["gb200"], 4),
        "rack_max_kw_per_gb300": round(e["rack"]["max_kw"] / e["rack"]["gb300"], 4),
        "core_leased_less_billable_mw": core["leased_mw"] - core["billable_mw"],
        "core_billable_change_mw": core["billable_mw"] - core["june_billable_mw"],
        "core_leased_change_mw": core["leased_mw"] - core["june_leased_mw"],
    }


def scaled(units, compute_gw, price, revenue_bn, share, multiplier, pue=1.2, draw=0.8):
    if min(units, compute_gw, price, multiplier, revenue_bn) <= 0 or not (
        0 <= share <= 1 and 0 <= draw <= 1 and pue >= 1
    ):
        raise ValueError("Invalid equipment assumptions")
    n = revenue_bn * 1e9 * share / (price * multiplier)
    gw = n / units * compute_gw
    return {
        "units": round(n),
        "compute_gw": round(gw, 4),
        "facility_gw": round(gw * pue, 4),
        "annual_twh": round(gw * pue * draw * HOURS / 1000, 4),
    }


def active_fraction(batches, year, lag_days):
    """Power-weighted share of a calendar year, assuming step activation and no attrition."""
    if lag_days < 0 or not batches or min(batches.values()) < 0 or not sum(batches.values()):
        raise ValueError("Bad activation data")
    left, right = date(year, 1, 1), date(year + 1, 1, 1)
    exposure = sum(
        w * max(0, (right - max(left, d + timedelta(days=lag_days))).days)
        for d, w in batches.items()
    )
    return exposure / ((right - left).days * sum(batches.values()))


def calculate(inputs, e):
    filing = e["nvidia"]
    if not isclose(
        filing["compute_usd_bn"] + filing["network_usd_bn"], filing["data_center_usd_bn"]
    ):
        raise ValueError("Revenue mismatch")
    rates, observed = reported(e)
    daily = fiscal_calendar(inputs["epoch"], *map(date.fromisoformat, filing["period"]))
    batches = {
        d: sum(n * rates[PROXY[k]] for k, (n, _, _) in mix.items()) for d, mix in daily.items()
    }
    items = [v for mix in daily.values() for v in mix.values()]
    n = sum(q for q, _, _ in items)
    cost = sum(q * p for q, p, _ in items)
    compute = sum(batches.values()) / 1e6
    price = cost / n
    grid = {
        f"{share:.0%}_price_x{factor}": scaled(
            n, compute, price, filing["compute_usd_bn"], share, factor
        )
        for share in [0.7, 0.85, 1.0]
        for factor in [0.8, 1, 1.2]
    }
    annual = grid["85%_price_x1"]["annual_twh"]
    return {
        "reported": observed,
        "fiscal_interpolation": {
            "days": len(daily),
            "units": round(n),
            "by_model": {
                k: round(sum(mix[k][0] for mix in daily.values() if k in mix)) for k in PROXY
            },
            "chip_design_gw": round(sum(q * w for q, _, w in items) / 1e9, 4),
            "modeled_usd_bn": round(cost / 1e9, 4),
            "mean_price_usd": round(price, 2),
            "compute_kw_per_gpu": round(compute * 1e6 / n, 4),
            "cluster_proxy_compute_gw": round(compute, 4),
        },
        "revenue_scenarios": grid,
        "calendar_2026_twh_at_85pct": {
            str(lag): round(annual * active_fraction(batches, 2026, lag), 3)
            for lag in [0, 90, 180, 365]
        },
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--show", action="store_true")
    args = p.parse_args()
    report(
        calculate(read("equipment-inputs.json"), read("equipment-evidence.json")),
        "gpu-power.json",
        args.show,
    )
