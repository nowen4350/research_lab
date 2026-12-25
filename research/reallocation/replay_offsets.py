"""Check the public aggregates or reconstruct the panel on the cited archives."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zipfile import ZipFile

from adjustment_panel import follow
from offset_lock import HERE, locked
from offset_rules import decisions, pair, percent
from origin_history import describe, history, rates
from trade_tape import read_month, sha, tables

from data.evidence import anchors

RECENT = [
    "2304",
    "2307",
    "2312",
    "2404",
    "2405",
    "2406",
    "2407",
    "2412",
    "2504",
    "2505",
    "2506",
    "2507",
    "2512",
]
OLDER = [f"{y}{m:02}" for y in range(13, 23) for m in (4, 7, 12) if (y, m) != (13, 12)]
MONTHS = OLDER + RECENT
CHECKS = ("below_half", "persists", "lower_headings", "higher_value")


def saved(stem):
    return json.loads((HERE / (stem + ".json")).read_bytes())


def validate(ok, msg):
    if not ok:
        raise ValueError(msg)


def check_files(root=None):
    records = saved("files")["documents"]
    names = {f"IMDB{m}.ZIP" for m in MONTHS}
    pages = {"list.html", "definitions.html", "prices.html", "ownership.html"}
    validate(set(records) == names | pages, "Incomplete inputs")
    base = {k: records[f"IMDB{k[2:]}.ZIP"]["sha256"] for k in locked()["inputs"]}
    validate(base == locked()["inputs"], "The reference period changed")
    for k, rec in records.items():
        if k in names:
            m = k[4:8]
            u = f"https://www.census.gov/trade/downloads/20{m[:2]}/Merch/im_m/{k}"
            validate(rec["period"] == "20" + m and rec["url"] == u, "Check month " + k)
        validate(rec["bytes"] > 0 and len(rec["sha256"]) == 64, "Check receipt " + k)
    if root is None:
        return
    for name, r in records.items():
        f = root / name
        validate(sha(f) == r["sha256"] and f.stat().st_size == r["bytes"], "Check input " + name)
        if name in pages:
            anchors(f, r, compact=True)
    catalog = (root / "list.html").read_text()
    validate(all(records[k]["url"] in catalog for k in names), "Catalog does not list all archives")
    print(len(records), "hashes and", sum(len(records[k]["checks"]) for k in pages), "passages")


def check_decisions(out):
    both = out["reports"]
    validate(decisions(both) == out["decisions"], "Frozen decisions")
    for unit, r in both.items():
        for key in CHECKS:
            cell = r[key]
            a, b = cell["hits"], cell["n"]
            validate(0 <= a <= b and cell == pair(a, b), f"{unit} counts for {key}")
        validate(r["below_half"]["n"] == r["shock"] <= r["high"], "Non-nested shocks")
        validate(r["persists"]["n"] <= r["below_half"]["hits"], "Persistence follow-up")
        validate(r["higher_value"]["n"] <= r["high"], "Value denominator")
        validate(
            0 <= r["heading_ties"] <= r["lower_headings"]["n"] - r["lower_headings"]["hits"],
            "Heading ties",
        )
        validate(all(0 <= x <= 100 for x in r["mae_points"].values()), "Capped errors")


def comparison(controls):
    """Reconcile two previously studied products with the UN publication. Keep both series."""
    s = HERE.parent / "trade-stop" / "disruption.json"
    other = json.loads(s.read_bytes())["goods"]["may_july"]["2025"]
    result = {}
    for name in ("841430", "841510"):
        a, b = (controls[y][name] for y in ("2024", "2025"))
        r = other[name]
        loss = a["china"] - b["china"]
        validate(loss > 0 and r["lost"] > 0, "Check reference declines")
        result[name] = {
            "census_minus_comtrade": {
                "total_2024": a["total"] - r["base"],
                "total_2025": b["total"] - r["after"],
                "china_2024": a["china"] - r["named_base"],
                "china_2025": b["china"] - r["named_after"],
            },
            "census_offset_pct": percent(loss + b["total"] - a["total"], loss),
            "comtrade_offset_pct": percent(r["other_change"], r["lost"]),
        }
    return result


def check_audit(audit, expected):
    validate(set(audit) == expected, "Check dates")
    for t, v in audit.items():
        validate(v["reconciled_cells"] == 4 * v["codes"] >= 40000, "Check reconciliations " + t)
        validate(
            v["country_value_cells"] >= 400 and v["country_value_cells"] % 2 == 0,
            "Check country coverage " + t,
        )
        validate(v["detail_rows"] >= v["country_product_rows"] >= v["codes"], "Check totals " + t)


def check_origins(r, v):
    o = v["origin"]
    q, c = v["quantities"], o["counts"]
    a = v["valuation"]
    validate(
        a["higher_value"] == r["higher_value"]["hits"] == a["comparable"] + a.get("unpriced", 0),
        "Nominal subtotal",
    )
    validate(
        a["comparable"]
        == a["prior_unit_values_suffice"]
        + a["also_requires_entrant_value"]
        + a["requires_higher_within"]
        == a["has_entrant"] + a["no_entrant"],
        "Value attribution",
    )
    validate(
        0
        <= a["prior_suffices_cap_125"]
        <= a["prior_suffices_cap_200"]
        <= a["prior_suffices_cap_400"]
        <= a["prior_unit_values_suffice"]
        <= a["comparable"],
        "Expansion ceilings",
    )
    n = o["recoveries"]
    lost = r["below_half"]
    validate(
        0 < n == o["shock_count"] - lost["hits"] and o["shock_count"] == lost["n"], "Recoveries"
    )
    validate(all(0 <= a <= n for a in c.values()), "Threshold counts")
    validate(c["above_sum_required"] <= c["observed_above_peak_required"], "Peaks comparison")
    validate(
        c["new_to_both_required"]
        <= min(c["not_in_base_required"], c["observed_above_peak_required"]),
        "Origin support",
    )
    validate(
        c["outside_alone_covers_order"] <= c["fully_replaced"] == q["full_offset"]["hits"],
        "Replacement volume",
    )
    validate(
        c["still_half_if_quarter_interrupted"] <= c["still_half_if_tenth_interrupted"], "Loss order"
    )
    validate(
        n - c["above_sum_required"]
        <= o["enough_at_separate_peaks"]
        <= o["shock_count"] - c["above_sum_required"],
        "Enough at peaks",
    )
    validate(q["demand_scaling"]["100"] == lost, "Path not at unity")
    ratios = [q["demand_scaling"][str(k)]["hits"] for k in range(80, 121, 10)]
    validate(ratios == sorted(ratios), "Nonmonotone failure counts")
    t = v["timing"]
    validate(
        0 <= t["would_miss_without_pre_gain"] <= min(t["pre_gain"], t["annual_caught_up"]),
        "Calendar explanation",
    )
    validate(
        t["annual_caught_up"] + r["persists"]["hits"] <= t["complete"] == r["persists"]["n"],
        "Annual eligibility",
    )
    u = v["stress"]
    for scenario in u.values():
        validate(
            scenario["n"] == r["high"]
            and 0
            <= scenario["enough"]
            <= scenario["at_least_90"]
            <= r["high"] - scenario["below_half"]
            <= r["high"],
            "Ordered coverage",
        )
    for k in ("enough", "mean_pct", "at_least_90"):
        validate(
            u["later_double"][k] <= u["later_quarter_loss"][k] <= u["later"][k], "Stress order"
        )
        validate(u["earlier"][k] <= u["independent_peaks"][k], "Historical peaks")


def check_panel(out):
    f = locked()["predictions"]
    validate(f["general"]["coverage"] == out["base"], "Changed product frame")
    for name, kind in (("primary", "general"), ("consumption", "consumption")):
        panel = out[name]
        check_decisions(panel)
        validate(
            panel["scored"] + sum(panel["missing"].values()) == f[kind]["lines"],
            "Unmatched products",
        )
        for u, r in panel["reports"].items():
            key = u + "_high"
            validate(
                r["high"] + panel["missing"].get(key, 0) == f[kind]["coverage"][key],
                "Exposure denominator",
            )
    check_decisions(out["direct_months"])
    for u, r in out["primary"]["reports"].items():
        v = out["by_unit"][u]
        check_origins(r, v)
        mm = v["matched_months"]
        validate(
            mm["pairs"]
            == mm["earlier_qty"]
            == mm["later_qty"]
            == mm["later_china"]
            == mm["same_below_half"],
            "Months and differences diverged",
        )
        validate(
            out["fixed_frame"]["general"][u]["high"]
            == out["fixed_frame"]["consumption"][u]["high"],
            "Fixed label drift",
        )
    validate(
        sum(x["matched_months"]["pairs"] for x in out["by_unit"].values())
        == out["primary"]["scored"],
        "Missing month comparisons",
    )
    validate(
        comparison(out["outside_controls"]) == out["reference_differences"], "External controls"
    )
    check_audit(
        out["audit"],
        {f"20{m}_yr" for m in RECENT if m[2:] in {"04", "07", "12"}}
        | {f"20{y}{m:02}_mo" for y in (24, 25) for m in (5, 6, 7)},
    )


def check_alternatives(v):
    a = v["alternatives"]
    for kind in ("by_count", "by_concentration"):
        for measure in ("high", "shock", "joint"):
            validate(sum(row[measure] for row in a[kind].values()) == v[measure], "Exposure totals")
        for row in a[kind].values():
            validate(row["joint_pct"] == percent(row["joint"], row["high"]), "Exposure share")
    for key in ("matched", "same_lines_without_size", "including_size"):
        x = a[key]
        num, den = x["difference_exact"]
        validate(0 < x["weight"] <= min(x["concentrated"], x["spread"]), "No common support")
        validate(x["difference_points"] == percent(num, den) and den > 0, "Matched difference")
        validate(
            abs(x["concentrated_pct"] - x["spread_pct"] - x["difference_points"]) < 0.0000011,
            "Weights",
        )
    for key in ("concentrated", "spread", "concentrated_hits", "spread_hits"):
        validate(
            a["same_lines_without_size"][key] == a["including_size"][key], "Different products"
        )


def check_pairs(record):
    grid = record["windows"]
    for unit in ("NO", "KG"):
        data = record["paired"][unit]
        validate(set(data) == set(grid) - {"2025"}, "Missing paired benchmark")
        for year, t in data.items():
            past = grid[year]["units"][unit]
            now = grid["2025"]["units"][unit]
            n = t["n"]
            validate(0 < n <= min(past["high"], now["high"]), "No overlap")
            for measure in ("shock", "joint"):
                r = t[measure]
                a, b, c, d = (r[k] for k in ("earlier_only", "later_only", "both", "neither"))
                validate(min(a, b, c, d) >= 0 and a + b + c + d == n, "Inconsistent pairing")
                validate(a + c <= past[measure] and b + c <= now[measure], "Too many events")
                validate(
                    r["earlier_pct"] == percent(a + c, n)
                    and r["later_pct"] == percent(b + c, n)
                    and r["difference_points"] == percent(b - a, n),
                    "Paired rate",
                )


def check_history(record, primary):
    check_pairs(record)
    windows = record["windows"]
    check_audit(record["audit"], {f"20{m}_yr" for m in OLDER})
    validate(set(windows) == {str(y) for y in range(2015, 2026)}, "Incomplete history")
    validate(all(windows["2025"][k] == v for k, v in primary.items()), "Latest window changed")
    validate(
        windows["2025"]["forecast_digest"] == locked()["predictions"]["general"]["digest"],
        "Final history differs from locked frame",
    )
    for yr, w in windows.items():
        check_decisions(w)
        validate(
            w["forecast_lines"] == w["scored"] + sum(w["missing"].values()), "Forecast count " + yr
        )
        for u, r in w["reports"].items():
            v = w["units"][u]
            expected = rates(r, w["missing"].get(u + "_high", 0))
            validate(all(v[k] == val for k, val in expected.items()), "Incidence " + yr)
            check_alternatives(v)
            m = v["matched"]
            validate(
                0 < m["high"] <= r["high"] and 0 < m["controls"] <= m["eligible_controls"],
                "No matched controls",
            )
            validate(0 <= m["joint"] <= min(m["high"], v["joint"]), "Matched counts")
            validate(
                abs(m["difference_points"] - m["high_pct"] + m["weighted_control_pct"]) < 0.0000011,
                "Adjusted rates",
            )
    for unit in ("NO", "KG"):
        validate(describe(windows, unit) == record["comparison"][unit], "Historical ranks")


def country_counts(archive, tape, monthly):
    """Check the other margin using the publication by origin, in dollars only.

    A country cannot aggregate unlike physical units. Keep all product quantities
    checked separately in trade_tape. The country file is a second tabulation
    of the same declarations, not independent evidence of plant output.
    """
    fields, member, size = tables(archive, "IMP_CTY")
    frequency = "MO" if monthly else "YR"
    measures = [fields[f"{metric}_VAL_{frequency}"] for metric in ("GEN", "CON")]
    expected = {}
    for row in archive.read(member).splitlines():
        code = row[fields["CTY_CODE"]]
        date = row[fields["YEAR"]] + row[fields["MONTH"]]
        validate(
            len(row) == size and date == tape.period.encode() and code not in expected,
            "Country record, period or key",
        )
        expected[code] = tuple(int(row[s]) for s in measures)
    actual = {}
    for suppliers in tape.origin.values():
        for code, (_, _, gen, con) in suppliers.items():
            a, b = actual.get(code, (0, 0))
            actual[code] = a + gen, b + con
    validate(
        bool(expected) and actual == expected, f"Country value mismatch {tape.period} {frequency}"
    )
    return 2 * len(expected)


def verified_month(root, period, *, monthly=False, reader=read_month):
    tape = reader(root, period, monthly=monthly)
    with ZipFile(root / f"IMDB{period[2:]}.ZIP") as source:
        tape.checks["country_value_cells"] = country_counts(source, tape, monthly)
    return tape


def year_reader(pool):
    """Request only dates used by the study. Consume each archive column set once."""
    pending = {}
    seen = set()

    def read(root, period, *, monthly=False):
        key = (period, monthly)
        if key not in pending:
            year = (period[:4], monthly)
            if year in seen:
                raise ValueError("Repeated or unexpected Census column set")
            seen.add(year)
            months = (5, 6, 7) if monthly else (4, 7, 12)
            batch = [f"{year[0]}{m:02}" for m in months]
            for date in batch:
                if date[2:] in MONTHS:
                    pending[date, monthly] = pool.submit(
                        verified_month, root, date, monthly=monthly
                    )
        tape = pending.pop(key).result()
        validate(tape.period == period, "Unordered reader result")
        return tape

    return read


def rebuild(root):
    periods = {}
    with ProcessPoolExecutor(max_workers=3) as pool:
        read = year_reader(pool)
        out = follow(root, read, periods=periods)
        out["reference_differences"] = comparison(out["outside_controls"])
        validate(out == saved("results"), "Primary results changed")
        print(
            "Both prediction receipts, all five checks and their sensitivities matched", flush=True
        )
        earlier = history(root, periods, read)
    validate(earlier == saved("historical"), "Historical results changed")
    print("All 11 windows and matched comparisons reproduced")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, help="Directory with the inputs in files.json")
    args = p.parse_args()
    check_files(args.data)
    panel = saved("results")
    check_panel(panel)
    past = saved("historical")
    check_history(past, panel["primary"])
    values = sum(t["country_value_cells"] for o in (panel, past) for t in o["audit"].values())
    cells = sum(t["reconciled_cells"] for o in (panel, past) for t in o["audit"].values())
    print(
        f"Checked {panel['primary']['scored']:,} scored products, five decisions, "
        f"11 windows, {cells:,} commodity and {values:,} country reconciliations in the record"
    )
    if args.data is not None:
        rebuild(args.data)


if __name__ == "__main__":
    main()
