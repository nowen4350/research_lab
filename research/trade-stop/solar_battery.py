"""Two civilian line orders. All rates below are quantities for 180 days at that rate."""

import argparse
import json
from fractions import Fraction as Q
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "solar_battery_inputs.json"
RESULTS = HERE / "solar_battery_results.json"
ADV = HERE.parent / "advantage"
DAYS = 180
YEAR = Q(DAYS, 365)
TONNES_PER_KLB = Q("0.45359237")


def loss(order, stock, incumbent, extra=0, delay=0):
    """Unfilled production slots, with no overtime or banking of unawarded supply.

    Cumulative demand minus supply is linear on either side of first extra delivery.
    Its largest positive value is unavoidable and is attained by working when supplied.
    """
    if min(order, stock, incumbent, extra, delay) < 0 or delay > DAYS:
        raise ValueError("Expected nonnegative amounts and a delay within the horizon")
    wait = Q(delay, DAYS)
    need = order - incumbent
    return max(0, wait * need - stock, need - stock - (1 - wait) * extra)


def last_delay(order, stock, incumbent, extra):
    """Latest whole days without extra flow that still allow the full run."""
    for day in range(DAYS, -1, -1):
        if loss(order, stock, incumbent, extra, day) == 0:
            return day
    return None


def solar(files, previous):
    panel = files["solar.pdf"]["facts"]
    customs = files["protect.pdf"]["facts"]
    year = previous["year"]["2025"]
    wafers, _, modules = year["outside_mw"]
    competing = modules - year["bypass_mw"]
    share = Q(panel["modules_kw"], competing * 1000)
    order = Q(panel["modules_kw"], 10**6) * YEAR
    stock = Q(panel["stock_kw"], 10**6)
    spring_order = Q(panel["q1_kw"] * DAYS, 90 * 10**6)
    spring_stock = Q(panel["march_kw"], 10**6)
    # Q1 cross-check only. An unrecorded receipt could explain as much as a stock draw.
    q1_gap = Q(panel["q1_kw"] - panel["q1_shipped_kw"], 10**6)
    residual = q1_gap - panel["cell_capacity_gw"] * Q(90, 365)
    trends = files["trends.pdf"]["facts"]
    pools = {
        "output": Q(wafers, 1000),
        "printed_share": trends["wafer_gw"] * (1 - trends["share"] / 100),
        "nameplate": Q(previous["rates_2025"]["outside_mw_year"][0], 1000),
    }
    supply = pools["output"] * YEAR
    incumbent = supply * share
    extra = supply - incumbent
    georgia = files["qstart.htm"]["facts"]["new_gw"] * YEAR
    # A supplier rationing against requests sees either only the US escalation
    # or matching increases from rivals. The real production order is fixed.
    triple = supply * (3 * share) / (1 + 2 * share)
    delays = [0, 40, 41, 90, panel["order_days"], DAYS]
    tape = previous["imports"]["202512"]["cells"]
    return {
        "order_gw": order,
        "stock_days": DAYS * stock / order,
        "direct_share_pct_for_half_loss": 100 * (Q(1, 2) + stock / order),
        "competition_gw_year": Q(competing, 1000),
        "allocation_pct": 100 * share,
        "tripled_request_pct": 100 * triple / supply,
        "tripled_request_loss_gw": loss(order, stock, triple),
        "incumbent_gw": incumbent,
        "all_stock_needed_gw": order - incumbent,
        "pool_pct_for_half": 100 * (order / 2 - stock) / supply,
        "pool_pct_for_all": 100 * (order - stock) / supply,
        "last_delay_days": last_delay(order, stock, incumbent, extra),
        "priority_loss_gw_by_delay": {
            str(d): loss(order, stock, incumbent, extra, d) for d in delays
        },
        "loss_no_usable_stock_gw": loss(order, 0, incumbent),
        "loss_no_flow_gw": loss(order, stock, 0),
        "loss_with_extra_georgia_gw": loss(order, stock, incumbent, georgia),
        "georgia_days_to_stay_at_half_loss": DAYS * (1 - (order / 2 - stock - incumbent) / georgia),
        "extra_stock_for_half_gw": order / 2 - stock - incumbent,
        "q1_unexplained_gw": residual,
        "loss_if_separate_opening_stock_gw": loss(order, stock + max(0, residual), incumbent),
        "spring_order_gw": spring_order,
        "spring_stock_days": DAYS * spring_stock / spring_order,
        "spring_required_gw_year": (spring_order - spring_stock) / YEAR,
        "by_wafer_basis": {
            label: {
                "available_gw": flow * YEAR,
                "pro_rata_loss_gw": loss(order, stock, share * flow * YEAR),
                "pro_rata_loss_pct": 100 * loss(order, stock, share * flow * YEAR) / order,
                "spring_priority_loss_gw": loss(spring_order, spring_stock, flow * YEAR),
            }
            for label, flow in pools.items()
        },
        # Border and importer series are diagnostics, never factory receipts.
        "china_origin_arrivals_pct": Q(100 * tape["china_w"], tape["general_w"]),
        "other_origins_ceiling_pct": Q(100 * customs["other_kw"], customs["entry_kw"]),
        "consumption_difference_w": 1000 * customs["entry_kw"] - tape["consumption_w"],
        "unexplained_shipments_kw": (
            panel["shipped_kw"] + panel["stock_kw"] - panel["prior_kw"] - customs["entry_kw"]
        ),
    }


def battery(files):
    aam = files["aam.pdf"]["facts"]
    order = files["pan.htm"]["facts"]["million"] * DAYS
    # A million cells at one gram per cell need one metric tonne.
    grams = files["cell.pdf"]["facts"]["grams"] * aam["graphite_pct"] / 100
    stock = order * Q(30, DAYS)
    tonnes = {row: aam[row + "_klb"] * TONNES_PER_KLB * Q(DAYS, 181) for row in ("forms", "market")}
    pool = tonnes["forms"] / grams
    prior = aam["prior_forms_klb"] * TONNES_PER_KLB * Q(DAYS, 182) / grams
    return {
        "order_million": order,
        "graphite_g_per_cell": grams,
        "order_t": order * grams,
        "stock_t": stock * grams,
        "direct_share_pct_for_half_loss": 100 * (Q(1, 2) + stock / order),
        "prior_rate_loss_million": loss(order, stock, prior),
        "shipment_t_by_basis": tonnes,
        "imports_t_h1": aam["imports_klb"] * TONNES_PER_KLB,
        "g_per_cell_at_zero_stock_parity": {k: v / order for k, v in tonnes.items()},
        "last_delay_days": last_delay(order, stock, 0, pool),
        "g_per_cell_at_half_loss": tonnes["forms"] / 4 / (order / 2 - stock),
        "loss_million_by_usable_pct": {
            str(pct): {
                str(d): loss(order, stock, 0, pool * pct / 100, d) for d in [0, 30, 31, 90, DAYS]
            }
            for pct in [100, 50, 0]
        },
        "market_half_delayed_loss_million": loss(order, stock, 0, tonnes["market"] / grams / 2, 90),
    }


def results():
    files = json.loads(MANIFEST.read_text(), parse_float=Q)["files"]
    previous = json.loads((ADV / "stages-result.json").read_text())
    return {"solar": solar(files, previous), "battery": battery(files)}


def render():
    return json.dumps(results(), indent=2, default=lambda x: round(float(x), 6)) + "\n"


def check():
    if RESULTS.read_text() != render():
        raise ValueError("Published line results differ. Review the output of solar_battery.py")
    print("Verified 2 orders, 3 wafer bases, 6 priority delays and 15 battery cases.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        check()
    else:
        print(render(), end="")
