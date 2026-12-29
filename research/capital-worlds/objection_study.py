"""Section 232 objection supply. Check aggregates or reproduce from archived files."""

import argparse
import json
from math import isclose
from pathlib import Path

import objection_menu
from objection_archive import LOCAL, private
from objection_calls import scenarios
from objection_release import LOCKS, artifact, check_locks, exact, forecast, pins, verify_inputs
from objection_results import EXHIBITS, canonical, compact, rebuild


def require(condition, issue):
    if not condition:
        raise ValueError(issue)


def close(a, b, atol=1e-8):
    require(isclose(a, b, abs_tol=atol, rel_tol=1e-11), f"Expected {b}, found {a}")


def check_scores():
    counts = check_locks()
    a, b, c, d = [json.loads(artifact(k + "scores").read_text()) for k in LOCKS]
    require(
        not any((a["joint_pass"], b["joint_pass"], c["passed"], d["passed"])),
        "Changed study decision",
    )
    for k, n, h in (("old", 2868, 92), ("current", 2868, 81), ("portal", 21708, 1090)):
        z = a[k]["held"]
        require(z["n"] == 3 * n and z["hits"] == h and len(z["scores"]) == 12, "Entry panel")
        s = z["scores"]
        delta = a[k]["contrasts"]["rich"]["gain"]
        close(s["rich"]["log"] - s["game"]["log"], delta)
        require(delta < 0, "Loss against rich")
    for k, n, h in (("Q2", 26008, 609), ("Q3", 29352, 554)):
        z = b[k]
        require(z["n"] == 3 * n and z["hits"] == h and len(z["scores"]) == 17, "Later test")
        diff = z["reverse_gains"]["pivotal"]
        close(z["scores"]["pivotal"]["log"] - z["scores"]["reverse"]["log"], diff["overall"])
        require(diff["overall"] < 0 and max(diff["leave_seller"]) < 0, "Reversal")
    large = c["subsets"]["large"]
    require(
        sum(c["status"].values()) == 2316
        and (large["menu"], large["resolved"], large["denied"]) == (1620, 1613, 354),
        "Route sample",
    )
    require(
        c["comparisons"]["hierarchy"]["gain"] < 0 < c["comparisons"]["q3"]["gain"],
        "Route baseline reversal",
    )
    routes = d["panels"]
    for k, n, r, denied in (("seamless", 2929, 2607, 254), ("other", 11801, 10122, 2319)):
        total = routes[k]["all"]
        require(
            (total["requests"], total["resolved"], total["denied"]) == (n, r, denied),
            "Renewal scope",
        )
        trend = total["gain"]
        close(trend, routes[k]["scores"]["detail"]["log"] - routes[k]["scores"]["strict"]["log"])
        require(
            trend < 0 if k == "seamless" else total["gain_range"][0] < 0 < trend, "Renewal reversal"
        )
    return counts


def accounting(record):
    ledger = record["ledger"]
    headline = ledger["headline"]
    require((headline["firms"], headline["links"]) == (66, 14492), "Headline counts")
    close(headline["objection_kg"], 144135528617.242, 0.001)
    x = ledger["request_day_through_nov1"]
    require(
        [x[k]["n"] for k in ("repeated_request", "seller_request", "once")] == [14963, 14412, 9086],
        "Changing unit",
    )
    close(x["once"]["kg"], 54776580850.039, 0.001)
    for d in [x, ledger["slab_codes"], ledger["china_listed"], ledger["china_sole"]]:
        outcomes = d["dispositions"]["outcomes"].values()
        for key in ("n", "kg", "zero", "missing_kg"):
            close(sum(o[key] for o in outcomes), d["once"][key], 0.005)
            close(d["any_current"]["total"][key] + d["no_current"][key], d["once"][key], 0.005)
    require(ledger["slab_china"]["n"] == 0 and x["both"]["n"] == 5254, "Status or geography")
    parts = record["sensitivity"]["all_links"]
    close(parts["short_of_full_t"] + parts["timely_even_substitutes_t"][1], parts["total_t"], 0.002)
    require(
        parts["share_verified"] == sum(parts["share_counts"].values()) == 1022, "Reference support"
    )
    docs = record["forms"]
    forms = docs["combined"]
    require(
        forms["attempts"] == sum(forms["retrieval"].values()) == 1986
        and forms["requests"] + forms["objections"] == 1456,
        "Form scope",
    )
    require(
        docs["nucor_slab"]["all_four_checks"] == 443
        and record["continuation"]["matched"]["n"] == 238,
        "Objection coding",
    )
    require(
        record["anchors"]["decisions"] == 4 and record["anchors"]["casters"] == 8, "Landmark counts"
    )


def allocation(value, geo, calendar):
    markets = value["market"]
    require(
        len(markets["frontiers"]) == 95 and markets["max_check_error_t"] < 2e-5,
        "Unverified markets",
    )
    for key, row in markets["frontiers"].items():
        n, t, single, one, rate, cap, required, served, gap = row
        require(
            n > 0
            and t > 0
            and 0 <= single <= n
            and min(one, rate, gap) >= 0
            and served <= t + 0.001,
            key,
        )
        close(rate * required, cap, 0.05)
    for k, ratio in value["direct_optimization"].items():
        priority = k.endswith("_priority")
        z = (
            value["csi"]["quarterly"]
            if k == "csi"
            else value["priority"][k.removesuffix("_priority")]
        )
        bounds = (
            z["priority"]["pro_rata"]["other_ratio_1"] if priority else z["service_ratio_range"]
        )
        require(0 <= bounds[0] <= bounds[1] and ratio["residual"] < 1e-6, "Timing witness")
        close(bounds[1], ratio["ratio"])
    require(value["hearing"]["candidate_no_brazil"]["n"] == 170, "Court candidate")
    fixed = geo["fixed"]["eligible_only"]
    lo, hi = fixed["narrow"], fixed["broad"]
    require(
        lo["full_single_ok"] == hi["full_single_ok"] == 218
        and lo["common_ratio"] < 1 < hi["common_ratio"],
        "Layout witness",
    )
    close(lo["shift_t"], lo["cut_demand_t"] - lo["cut_capacity_t"], 0.002)
    plate = calendar["casters"]["cut"]
    close(plate["late_t"] + plate["min_ramp"] * plate["increase_t"], plate["t"], 0.01)
    p = calendar["schedules"]
    demand, cap = p["first_80"]["annual_bounds_t"]["granite"]
    close(demand * p["first_80"]["ratio"], cap, 0.002)
    require(
        p["first_80"]["parcels"] == 10710 and p["first_80"]["ratio"] < 1 < p["annual"]["ratio"],
        "Cadence",
    )
    require(
        p["first_80"]["flow_gap_t"] < 1e-5 and p["first_80_lag_56_rounding"]["ratio"] > 1,
        "Timing sensitivity",
    )
    switch = p["crossing"]
    require(
        switch["before_t"] > switch["capacity_t"] >= switch["at_t"]
        and switch["solution"]["ratio"] >= 1,
        "Date threshold",
    )


def independent(external, conduct):
    p = external["portal"]
    require(p["coverage"]["menu"] == 142200 and p["rolling"]["must"]["n"] == 203, "Portal period")
    require(
        p["nlmk_july"]["denied"]["requests"] == 26 and p["nlmk_july"]["denied"]["marks"] == 78,
        "Court docket",
    )
    require(p["csi_april"]["remove_one_to_match_court"] == 0, "No exact April reconstruction")
    audit = external["customs"]["audit"]
    require(
        sum(v["detail"] for v in audit.values()) == 351008
        and sum(v["codes"] for v in audit.values()) == 3933,
        "Census population",
    )
    f = external["tubes"]["frontier"]
    require(
        f["all"]["always"]["single_fail"] == 9
        and f["under_10kt"]["always"]["common_ratio"] < 1 < f["balanced"]["always"]["common_ratio"],
        "Operational counterexample",
    )
    q = conduct["dependence"]
    require(
        q["Q2"]["conditional"]["buyer_product_origin_day"]["observed"] == 45
        and q["Q3"]["conditional"]["buyer_product_origin_day"]["two_vary"] == 0,
        "Support",
    )


def reserve(record):
    tapes = record["customs"]
    require(
        len(tapes["tape_audit"]) == 12
        and sum(x["detail"] for x in tapes["tape_audit"].values()) == 172360,
        "Port checks",
    )
    a = tapes["early"]["two_years"]
    close(sum(a["by_origin_la_t"].values()), a["la_either_t"])
    require(
        0
        < a["la_duty_cell_t"]
        < a["la_either_t"]
        < a["west_broad_plus_unknown_t"]
        < a["us_broad_duty_t"]
        < 1373000
        < min(a["us_t"], a["la_any_origin_t"]),
        "Port geography",
    )
    for s in record["production"].values():
        for r in s["corners"].values():
            require(
                r["max_error_t"] < 1e-5 and (r["largest_gap_t"] == 0) == r["guaranteed"],
                "Unverified monthly coverage",
            )
    site = record["production"]["site"]
    require(
        site["corners"]["la"]["guaranteed"]
        and not site["corners"]["la_14k"]["guaranteed"]
        and record["production"]["late_letter"]["corners"]["la_duty_9k_half"]["guaranteed"],
        "Merchant ceiling sensitivity",
    )
    d = record["candidates"]
    denom = int(d["all_count"])
    require(denom > int(d["both_origins_count"]) > 0 and d["matched_items"] == 139, "Court menu")
    for key in ("relaxed", "width", "native", "literal"):
        r = d[key]
        for g in r["schedules"].values():
            lo, hi = int(g["sufficient_count"]), int(g["at_most_count"])
            require(0 < lo <= hi <= int(r["routable_count"]) <= denom, "Subset counts")
            close(lo / denom, g["share_range"][0])
            close(hi / denom, g["share_range"][1])
    for alt in record["late_candidates"].values():
        require(sum(alt["by_alloy_t"].values()) == alt["possible_14_sets"] > 0, "Later subset")
    x = record["exchange"]
    require(
        x["thin"] == x["dravosburg"] == 27 and (x["inner_parcels"], x["outer_parcels"]) == (19, 16),
        "Plant naming or cutoff",
    )
    for i, key in enumerate(("one", "two"), 1):
        q = x[key]
        require(
            q["denied"] == q["count"] == 31
            and q["same"] == 31 - i
            and q["t"] == 1373000
            and q["easy"]["ratio"] > 1 > q["hard"]["ratio"]
            and q["easy_rounded"]["ratio"] > 1 > q["hard_rounded"]["ratio"]
            and q["extra_route_hard_inner"]["ratio"] > 1
            and q["hard_all_year"]["ratio"] > 1
            and int(q["stems_separating"]) >= int(q["different_stems_at_chosen_total"]) > 0,
            "Exchange falsifier",
        )
        close(q["valley_t"][1] - q["valley_t"][0], q["swap_t"])
        for j, k in enumerate(("easy", "hard")):
            result = q[k]
            demand, cap = result["annual_bounds_t"]["valley"]
            close(demand, q["valley_t"][j] * (19 if j == 0 else 16) / 45, 0.001)
            close(result["ratio"] * demand, cap, 0.002)
            require(result["flow_gap_t"] < 1e-5 and result["residual"] < 1e-6, "Exchange flow")
        close(q["common_call_ceiling"], q["hard"]["ratio"])
    z = x["smooth"]
    require(
        z["valley_t"][0] < z["lower_valley_t"] < z["upper_valley_t"] < z["valley_t"][1]
        and z["optimized_hard_outer"]["ratio"] > 1,
        "Timing of historical output",
    )


def cargo(data):
    audit = data["audit"]
    require(
        sum(data["direct_cell_checks"].values()) == 495
        and len(audit["monthly_t"]) == 16
        and audit["coverage"]["1905"] == {"active": 9, "derived_cells": 33}
        and not audit["zero_and_rate_checks"]
        and not any(
            any(row) for row in audit["absolute_discrepancies_kg_general_kg_value_duty"].values()
        ),
        "Monthly reconciliation",
    )
    for lead, scopes in data["exposure"].items():
        for name, q in scopes.items():
            close(sum(q["jp_mx_t"]), q["tonnes"], 0.002)
            if name in ("la_broad", "broad"):
                continue
            for mode, bounds in q.items():
                if not isinstance(bounds, dict):
                    continue
                require(
                    0 < bounds["inner"]["ratio"] <= bounds["outer"]["ratio"] + 1e-7,
                    f"Timing order {lead} {name} {mode}",
                )
                for z in bounds.values():
                    require(
                        z["residual"] < 1e-6
                        and z["network_relative_error"] < 1e-7
                        and z["flow_gap_t"] < 1e-4
                        and z["smooth_ratio"] <= z["ratio"] * (1 + 1e-7),
                        "Cargo solution",
                    )
    x = data["exposure"]["80"]
    s = data["sequence"]
    close(x["duty"]["tonnes"], s["all"]["t"])
    close(sum(s["entry_t"].values()), s["all"]["t"], 0.002)
    require(
        x["la"]["tonnes"] < 24 < x["west_broad"]["tonnes"]
        and x["west_broad"]["rolling"]["inner"]["smooth_ratio"] > 1
        and x["duty"]["parcels"]["inner"]["ratio"] > 1 > x["duty"]["rolling"]["outer"]["ratio"]
        and s["matched_requests"] == 31
        and s["matched_t"] == 1373000,
        "Monthly reversal",
    )
    for case in ("all", "without_may"):
        q = s[case]
        require(q["early_inner"]["ratio"] > 1 > q["late_outer"]["ratio"], "Sequencing")
        for direction in ("early_inner", "late_outer"):
            r = q[direction]
            due, cap = r["annual_bounds_t"]["valley"]
            close(due * r["ratio"], cap, 0.002)
    easy, hard = s["all"]["day_2_to_28"]
    require(easy[0] > 0.5 > hard[1], "No smooth reversal")
    for v in s["necessary_move"].values():
        close(v["due_t"] - v["min_shared_t"], v["test"]["annual_bounds_t"]["valley"][1], 0.002)
        close(v["test"]["ratio"], 1)
    limits = data["capacity"]
    for k, n in (("1", 7), ("2", 4), ("4", 1)):
        block = limits[k]
        require(block["whole"] == (k != "1") and len(block["ranges"]) == n, "Intervals")
        pos, end = limits["range_t"]
        for seg in block["ranges"]:
            lo, hi = seg["cap_t"]
            close(lo, pos, 1e-6)
            require(
                lo < hi
                and min(seg["margin_t"]) >= 249.999
                and seg["max_flow_error_t"] < 1e-4
                and seg["max_residual"] < 1e-6
                and min(seg["easy_inner_ratios"]) > 1 > seg["hard_outer_ratio"],
                "Sensitivity certificate",
            )
            pos = hi
        if block["whole"]:
            close(pos, end, 1e-6)


def pairing(data):
    w = data["coverage"]
    require(
        w["new"] == sum(w["final"].values()) == 2578 and w["new_needs"] + w["new_offers"] == 2366,
        "Additional forms",
    )
    for key in ("comparison", "comparison_ex_china", "china", "sole", "china_others", "slab"):
        r = data[key]
        z = r["by_stage"]
        lo, hi = r["disputed_t"]
        f = r["restricted_lower_t"]
        require(
            0
            <= f["fast_full_chemistry"]
            <= f["fast_comparable"]
            <= f["no_slower"]
            <= f["current"]
            <= lo
            <= hi
            <= z["total"][1]
            and z["both_full"][0]
            <= z["disagree_current"][0]
            <= z["disagree"][0]
            <= z["both_shares"][0]
            <= z["total"][0]
            and all(sum(v.values()) == z[k][0] for k, v in r["outcomes"].items()),
            "Pairing bounds",
        )
    for k, (n, t, _) in data["china"]["by_stage"].items():
        u, v = (data[s]["by_stage"][k] for s in ("sole", "china_others"))
        require(n == u[0] + v[0], "Origin overlap")
        close(t, u[1] + v[1], 0.002)
    c = data["china"]
    require(
        c["audit"]["objections"] == 1261
        and c["by_stage"]["disagree"][0] == 762
        and c["by_stage"]["fast_exact"] == [3, 325, 1]
        and c["by_stage"]["fast_full_chemistry"][0] == 0,
        "Paired cross-check",
    )
    line = data["line"]
    p = line["panels"]
    audit = line["audit"]
    require(
        sum(line["additional"].values()) == 383
        and audit["links"] == audit["current"] == audit["full_shares"] == 408
        and audit["direct_links"] == 281
        and audit["direct_locations"] == 1,
        "Single-seller coverage",
    )
    require(
        line["tight"]["partial"]["requests"] == 36 and line["input"]["all"]["n"] == 93,
        "Intake or specifications",
    )
    x = line["batch"]
    gross = x["gross"]
    for k in ("one", "three", "four"):
        for method, v in x[k]["rates"].items():
            close(v["annual_t"] * v["days"] / 365, v["cut_t"], 0.00001)
            close(v["annual_t"] * x[k]["max_call_gross"][method], gross, 0.00005)
    require(
        x["od_bands"] == 4
        and x["all_three_in_one_code"]
        and x["three"]["n"] == 3
        and x["one"]["rates"]["buyer"]["annual_t"] < gross < x["three"]["rates"]["wide"]["annual_t"]
        and x["one"]["rates"]["seller"]["annual_t"] > gross,
        "Batch critical rate",
    )
    for subset in p.values():
        for m in ("direct", "production"):
            d = subset[m]
            for k, v in d["rates"].items():
                q = d["imports_rates"][k]
                close(q["annual_t"] * q["days"] / 365, q["cut_t"], 0.00001)
                require(
                    0 < q["annual_t"] <= v["annual_t"] + 1e-6 and v["residual_t"] <= 2e-5,
                    "Demand restriction",
                )
    d = p["all"]["direct"]
    require(
        d["n"] == 270
        and d["rates"]["wide"]["annual_t"] > sum(audit["annual_unique_t"])
        and d["imports_rates"]["tight"]["annual_t"] < max(audit["annual_unique_t"]),
        "Import reversal",
    )


def restart(source):
    t = source["years"]
    rate = source["q2_rate_t_per_year"]
    close(rate["output"] + rate["immediate"], 17_000_000 * 0.90718474)
    close(rate["output"] + rate["idle"], 13_200_000 * 0.90718474)
    close(
        rate["idle"] + rate["lakes_share_to_eight"] * (rate["immediate"] - rate["idle"]), 8_000_000
    )
    require(
        source["starts"] == 92 and rate["idle"] < 8_000_000 < rate["immediate"], "Trough stress"
    )
    for k, v in t.items():
        low, high = v["t"]
        close(v["bundle_fraction"][0] * high, 425000)
        close(v["bundle_fraction"][1] * low, 425000)
        require(425000 < low < high and (high > 8_000_000) == (k == "0"), "Restart limits")
        for day, baseline in (("2020-04-01", 8746), ("2020-07-01", 9763)):
            lo, hi = v["selected_t"][day]
            close(lo, hi)
            days = 275 if day == "2020-04-01" else 184
            gross = 13200 * (days / 366 + (365 - days) / 365)
            if k != "idle":
                gross += 3800 * ((days - int(k)) / 366 + (365 - days) / 365)
            close((gross - baseline) * 907.18474, lo, 1e-5)
    require(
        t["0"]["possible_eight"] == [["2020-04-18", "2020-05-17"]]
        and 19 < source["eight_lag_days"] < 20
        and source["level_output_immediate_t"] < 8_000_000
        and len(source["idle_monthly"]) == 4
        and all(
            x["equal_monthly_t"] == 0 < source["target_t_per_month"] < x["level_output_monthly_t"]
            for x in source["idle_monthly"].values()
        ),
        "Calendar sensitivity",
    )


def tails(study, conduct):
    ref = conduct["dependence"]
    require(set(study) == {"Q2", "Q3", "portal", "old", "current"}, "Panels missing")
    for key, d in study.items():
        counts = ref[key]["calls_by_names"]
        require(d["triples"] == counts[-1] and d["n"] == sum(counts), "Triple opportunities")
        require(set(d["models"]) == set(ref[key]["multi"]), "Missing competitor")
        for m, t in d["models"].items():
            old = ref[key]["multi"][m]["raw"]["possible_all_means"]
            for x, y in zip(t["expected_range"], old, strict=True):
                close(x, y, 2e-8)
            q = t["at_most_0_1_5_10"]
            grouped = t["zero_independent_blocks"]
            require(
                sorted(q) == q
                and 0 <= min(q) <= max(q) <= 1
                and all(0 <= b <= q[0] + 2e-10 for n, b in grouped.values())
                and all(grouped["request"][1] <= b + 2e-10 for n, b in grouped.values()),
                "Tail inequality",
            )
    focus = study["Q2"]["models"]["reverse"]
    require(
        0.05 < focus["at_most_0_1_5_10"][0] < 0.06
        and focus["zero_independent_blocks"]["request"][1] < 1e-36
        and study["Q3"]["triples"] == 26
        and study["Q3"]["triple_buyers"] == 1,
        "Dependence sensitivity",
    )


def check_menu():
    text = artifact("menu").read_text()
    value = json.loads(text)
    require(text == compact(canonical(value)) + "\n", "Unstable supplementary evidence")
    b = value["batch"]
    large = b["products"]["7304490060"]
    alt = b["products"]["7304416045"]
    require(
        (b["day"], b["profiles"], b["total_t"]) == (33, 33, 49500)
        and large["od_separated"]
        and not alt["od_separated"]
        and large["ranks"]["code"]["placements"] == 2300
        and large["ranks"]["combined"]["placements"] == 90
        and large["ranks"]["combined"]["all_smallest"]
        and b["repeated_groups"]["mixed"] == 30,
        "Product mix",
    )
    require(value["calls"] == canonical(scenarios()), "Filing and call game")
    require(
        [value["campaigns"][k]["high"] for k in ("Q2", "Q3")] == [46, 19], "Campaign denominator"
    )


def check():
    counts = check_scores()
    tables = {}
    for key in EXHIBITS:
        text = artifact(key).read_text()
        tables[key] = json.loads(text)
        require(text == compact(canonical(tables[key])) + "\n", f"Noncanonical {key}")
    accounting(tables["accounting"])
    allocation(tables["allocation"], tables["geometry"], tables["cadence"])
    independent(tables["external"], tables["conduct"])
    reserve(tables["reserve"])
    cargo(tables["cargo"])
    pairing(tables["pairing"])
    restart(tables["restart"])
    tails(tables["tails"], tables["conduct"])
    check_menu()
    print(
        f"Checked {len(pins())} pin definitions, {len(LOCKS)} lock chains, "
        f"{sum(counts.values())} held probabilities by digest "
        f"and {len(tables) + 1} exploratory tables",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".local"))
    parser.add_argument("--work", type=Path, default=LOCAL / "replay")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Check public artifacts without inputs")
    mode.add_argument("--pins", action="store_true", help="Write a release pin map on stdout")
    mode.add_argument(
        "--finish",
        action="store_true",
        help="After the core replay, check its artifacts and repeat the menu and campaign audits",
    )
    mode.add_argument(
        "--rebuild",
        action="store_true",
        help="Regenerate from archives in an empty private directory",
    )
    mode.add_argument(
        "--exhibits",
        action="store_true",
        help="Replay the exploratory work after the lock and score replay",
    )
    args = parser.parse_args()
    if args.pins:
        print(json.dumps({"files": pins()}, sort_keys=True, indent=2))
        return
    check()
    if args.check:
        return
    verify_inputs(args.root)
    work = private(args.work)
    if args.rebuild:
        work.mkdir(exist_ok=True, parents=True)
        require(not any(work.iterdir()), "Use an empty private replay directory")
        forecast(args.root, work)
    else:
        for k in LOCKS:
            for what in ("predictions", "scores"):
                exact(work, artifact(k + what))
    if args.finish:
        for key in EXHIBITS:
            exact(work, artifact(key))
    else:
        rebuild(args.root, work)
    objection_menu.supplement(args.root, work)
    print(
        "Exact offline replay complete" if args.rebuild else "Exact supplementary replay complete"
    )


if __name__ == "__main__":
    main()
