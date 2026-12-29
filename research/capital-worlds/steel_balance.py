"""Tin mill product flow, buyer constraints and sensitivity. Historical accounting only."""

import argparse
import json
import math
from fractions import Fraction
from pathlib import Path

from steel_balance_after import after, calendar_stress
from steel_balance_appendix import appendix
from steel_balance_containers import containers, food_levels
from steel_balance_contracts import controls
from steel_balance_fire import fire
from steel_balance_flows import revised
from steel_balance_harvest import harvest
from steel_balance_history import history
from steel_balance_mill import closure
from steel_balance_plate import monthly
from steel_balance_quota import episode
from steel_balance_silgan import silgan
from steel_balance_sources import (
    FINAL,
    HERE,
    NEW,
    OLD,
    REVIEW,
    customers,
    pages,
    pins,
    surveys,
    verify,
)
from steel_balance_specs import study as paired_requests
from steel_balance_stock import processor
from steel_balance_tenders import coverage
from steel_balance_trade import trade
from steel_balance_users import (
    buyer_case,
    buyer_ranges,
    delivery_contrast,
    packer,
    producer,
    service_evidence,
)
from trade_forecast_data import check

PUBLIC = HERE / "steel_balance_results.json"


def non_us(stock, us, ratio, periods):
    """Outer bounds for total minus US shipments using reported physical ratios.

    Quantities rounded to 1 short ton, ratio to one decimal percent (= one per mille).
    Use rational arithmetic and round outwards. This is a check, not a new flow.
    """
    check(
        stock > 0 and us > 0 and ratio > 0 and periods in (1, 2), "Invalid inventory ratio inputs"
    )
    lo = Fraction(1000 * (2 * stock - 1), periods * (2 * ratio + 1)) - Fraction(2 * us + 1, 2)
    hi = Fraction(1000 * (2 * stock + 1), periods * (2 * ratio - 1)) - Fraction(2 * us - 1, 2)
    check(hi >= 0, "Total shipments below US shipments")
    return [max(0, math.floor(lo)), math.ceil(hi)]


def importer_flows(data):
    rows = {}
    # December at the start of each USITC period. No opening stock for 2020.
    for i, j in enumerate((None, 0, 1, 1, 2)):
        m, u, k = (data[key][i] for key in ("inbound", "delivered", "stocks"))
        ratios = [x[i] for x in data["ratios"]]
        periods = 2 if i > 2 else 1
        for flow, ratio in zip((m, u), ratios[:2], strict=True):
            check(
                abs(Fraction(1000 * k, periods * flow) - ratio) <= Fraction(1, 2),
                "Wrong ratio, quantity or period length",
            )
        lo, hi = non_us(k, u, ratios[2], periods)
        build = None if j is None else k - data["stocks"][j]
        residual = None if build is None else m - u - build
        if residual is not None:
            check(lo <= residual <= hi, "Residual lies outside physical shipment bounds")
        rows[FINAL[i]] = {
            "inbound": m,
            "us_shipments": u,
            "end": k,
            "build": build,
            "residual": residual,
            "non_us_outer_range": [lo, hi],
        }
    bridges = {}
    for prev, curr in (("2021", "2022"), ("2022H1", "2023H1")):
        a, b = rows[prev], rows[curr]
        inbound = b["inbound"] - a["inbound"]
        released = a["build"] - b["build"]
        other = a["residual"] - b["residual"]
        us = b["us_shipments"] - a["us_shipments"]
        check(inbound + released + other == us, "Importer balance")
        bridges[curr] = {
            "change_inbound": inbound,
            "minus_change_build": released,
            "minus_change_residual": other,
            "change_us": us,
            "change_us_fixed_build": inbound + other,
        }
    return {"periods": rows, "bridges": bridges}


def subset(q):
    check(len(q) == 14, "Missing quarters")

    def total(a, b):
        parts = q[a:b]
        return None if None in parts else sum(parts)

    return [total(0, 4), total(4, 8), total(8, 12), total(8, 10), total(12, 14), q[9], q[13]]


def availability(data, flow, single, double):
    arrows = data["directions"]
    final = arrows["final"]
    check(
        final["market"] == "-+--"
        and final["domestic_delivered"] == "----"
        and final["china_delivered"] == "+++-"
        and final["imports_delivered"] == "++++",
        "Revisit interpretation of final arrows",
    )
    check(
        arrows["review"]["imports_delivered"] == "-+-"
        and arrows["review"]["domestic_delivered"] == "---",
        "Review directions",
    )
    h = flow["bridges"]["2023H1"]["change_us"]
    # If A = domestic + I fell, its domestic loss must exceed I's gain.
    # Two rounded I levels can move the gain by one short ton.
    annual = flow["bridges"]["2022"]["change_us"]
    check(min(annual, h) > 0, "Missing importer gain")
    # Optional coarse ceiling. Take p. II-3's 8.5 million as rounded to 0.1m.
    # T20 and T21 both exceed T22. Thus 3*T22+H23 < 8.55m.
    # H23 >= importer deliveries + all visible domestic shipments in G-1 and G-2.
    # H2'22 >= full-year less H1 importer deliveries plus both domestic grades.
    # Subtract 0.5 ton per printed quantity when constructing lower bounds.
    i = data["delivered"]
    h23 = i[4] + single[6] + double[4] - 2  # one importer and three grade-quarters
    late22 = i[2] - i[3] + sum(data["single"][10:12] + data["double"][10:12]) - 3
    check(h23 > 0 and late22 > 0, "Missing US delivery floors")
    upper = math.ceil(Fraction(8550000 - h23, 3) - late22 - h23)
    check(upper > 0, "Infeasible market bound")
    return {
        "domestic_loss_strictly_above": {"2022": annual - 1, "2023H1": h - 1},
        "review_2022_domestic_loss_strictly_above": data["national"][0] - data["national"][1] - 1,
        "if_rounded_8_5m_and_grade_subset": {
            "h2_2022_floor": late22,
            "h1_2023_floor": h23,
            "h1_yoy_market_loss_below": upper,
        },
    }


def stress(national, cans):
    """Signed new supply deficit relative to scaled prior year's shipments.

    A positive number still has to be compared with customer inventory releases.
    No estimate of cans per ton or downstream market share is used.
    """
    out = {}
    for start, end in [(0, 1), (1, 2), (0, 2)]:
        a, b = REVIEW[start], REVIEW[end]
        y0, y1 = national[start], national[end]
        d = {"unchanged": y0 - y1}
        for j, label in enumerate(("human", "pet", "all")):
            target = Fraction(y0 * cans[b][j], cans[a][j])
            d[label] = round(target - y1)
            if label == "all":
                d["per_unit_fall_pct_for_zero_gap"] = float(round(100 * (1 - y1 / target), 3))
        out[f"{a}-{b}"] = d
    return out


def unfilled(target, received, replacement=0, stock=0, need_cut=0):
    """One customer, one deadline. Replacement excludes stock draw and need reductions."""
    check(min(target, received, replacement, stock, need_cut) >= 0, "Negative quantity")
    return max(0, target - received - replacement - stock - need_cut)


def build(root):
    n = verify(root)
    d = surveys(root / NEW)
    screening, kg, imports = trade(
        root / OLD, d["china_d2"], d["hts"], root / NEW / "simalong.xlsx"
    )
    alternative = service_evidence(root / NEW)
    flows = importer_flows(d)
    single, double = map(subset, (d["single"], d["double"]))
    us, cans, (nominal, receipt) = customers(root / NEW)
    gap = unfilled(nominal, receipt)
    closure_case = closure(root / NEW, kg)
    quota_case = episode(root / NEW)
    updated = revised(
        root / NEW,
        root / OLD,
        kg,
        d["china_d2"],
        quota_case["korean_limits"],
        closure_case["approximate_historical_annual_sales"],
    )
    doc = pages(root / NEW / "pub5745.pdf")
    observed = after(doc)
    observed["if_annual_demand"] = calendar_stress(
        observed["surveys"],
        closure_case["approximate_historical_annual_sales"],
        food_levels(root / NEW),
    )
    return {
        "after_closure_short_tons": observed,
        "fire_kg": fire(root / NEW, doc, observed),
        "silgan_kg": silgan(root / NEW),
        "appendix_units": appendix(root / NEW, root / OLD, doc, observed["surveys"]),
        "later_census": updated,
        "containers": containers(root / NEW),
        "processed_tomato_equivalent_tons": processor(root / NEW),
        "input_paths": n,
        "earlier_and_stress": history(root / NEW, d["national"], cans),
        "screen": screening,
        "tinplate": monthly(root / NEW, imports),
        "weirton_stress_short_tons_except_where_marked": closure_case,
        "directions": d["directions"],
        "tmp_short_tons": flows,
        "bounds_short_tons": availability(d, flows, single, double),
        "domestic_coils_short_tons": {
            "order": [*FINAL, "2022Q2", "2023Q2"],
            "G1": single,
            "G2": double,
            "both_q2_2020_to_2023": [d["single"][q] + d["double"][q] for q in (1, 5, 9, 13)],
        },
        "buyer_count_intersections": buyer_ranges(),
        "otif_nonsubject_minus_domestic_pp_by_common_rater_count": delivery_contrast(),
        "purchasers": {
            "periods": [*FINAL[:3], "2023H1"],
            "purchases_short_tons": d["purchases"],
            "more_less_same_2020_to_2023": d["requests"],
        },
        "tccss_annual_short_tons_2021_to_2023": d["national"],
        "food_million_cans_human_pet_total": cans,
        "proxy_signed_gap_short_tons": stress(d["national"], cans),
        "us_steel_north_america_thousand_net_tons_2019_to_2024": producer(root / NEW, us),
        "user_check": packer(root / NEW),
        "usda_definite_delivery_2022": coverage(root / NEW),
        "usda_master_rounds": controls(root / NEW),
        "seneca_orders": buyer_case(root / NEW),
        "seneca_filings": paired_requests(root / NEW),
        "korean_quota_2018_kg_except_where_marked": quota_case,
        "crop_check_short_tons_except_acres": harvest(root / NEW),
        "reported_supplier_tons": {
            "nominal_gap": gap,
            "gap_at_conflicting_target": unfilled(alternative, receipt),
            "gap_at_each_target_less_10pct": [
                unfilled(t * 9 // 10, receipt) for t in (alternative, nominal)
            ],
            "gap_at_10pct_below": unfilled(nominal * 9 // 10, receipt),
            "gap_at_25pct_below": unfilled(nominal * 3 // 4, receipt),
            "unmet_at_nominal": [unfilled(nominal, receipt, gap), gap],
        },
    }


def render(data):
    return json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["pins", "build", "check"])
    parser.add_argument("--root", type=Path, default=Path(".local"), help="restored private tree")
    args = parser.parse_args()
    if args.action == "pins":
        print(render(pins()), end="")
        return
    result = build(args.root)
    value = render(result)
    if args.action == "build":
        print(value, end="")
        return
    check(PUBLIC.read_bytes() == value.encode(), "Aggregate bytes differ")
    extra = result["korean_quota_2018_kg_except_where_marked"]["detail_lines"]["additional"]
    print(
        f"{result['input_paths']} input paths, {result['screen']['detail_lines']} final lines,"
        f" {result['earlier_and_stress']['paired_detail']['accepted_detail_lines']} older lines,"
        f" {extra} additional 2017–18 lines, 5 USITC reports, exact aggregate replay"
    )


if __name__ == "__main__":
    main()
