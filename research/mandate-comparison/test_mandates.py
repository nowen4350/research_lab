"""Cross-check the published inputs, independent arithmetic and sensitivity claims."""

import re
import subprocess
from collections import Counter
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from math import prod

import pytest
from mandates import (
    HERE,
    LABELS,
    MIDTERM,
    US,
    adverse_flips,
    annual_counts,
    annual_observation,
    audit,
    check_register,
    classify_midterm,
    energy_balance,
    fraction,
    omitted_limit,
    percent,
    previous_ranges,
    previous_results,
    read,
    reduction,
    sensitivity,
    us_counts,
)


def inputs():
    return read(HERE / "indicators.json"), read(HERE / "evidence.json")


def test_all_targets_and_four_laggards():
    data, records = inputs()
    results = audit(data, records)
    rows = data["indicators"]
    assert data["plan"] == {"period": [2021, 2025], "review": 20}
    assert {i for i, r in rows.items() if r["force"] == "binding"} == {
        "9",
        *map(str, range(14, 21)),
    }
    assert Counter(r["mid"] for r in rows.values()) == {
        "early": 4,
        "ahead": 5,
        "on pace": 7,
        "behind": 4,
    }
    assert {i: results[i][1] for i, r in rows.items() if r["mid"] == "behind"} == {
        "12": "Meets",
        "14": "Adjusted only",
        "15": "Short",
        "16": "Meets",
    }
    assert {i for i, r in rows.items() if r["force"] == "binding" and results[i][1] == "Meets"} == {
        "9",
        "16",
        "17",
        "18",
        "19",
        "20",
    }
    assert results["1"][1] == "Annual discretion"
    assert results["4"][1] == "Reported spending"
    assert results["7"][1] == "Equal when rounded"
    assert results["8"] == (F("5.24"), "Mean only")
    assert results["19"][0] == 695 and results["20"][0] == F("5.13")
    assert results["15"][0] + F("0.3") == rows["15"]["target"]


def test_previous_box_and_force():
    data, _ = inputs()
    prev = data["previous"]
    outcomes = previous_results(data)
    assert prev["official_on_time"] == len(outcomes) == 25
    assert prev["official_early"] == 13
    rows = prev["rows"]
    binding = {k for k, r in rows.items() if r["force"] == "binding"}
    assert binding == {"10", "12", "14", *map(str, range(16, 26))}
    assert {k for k, v in outcomes.items() if v == "Short"} == {"1", "4", "5", "9", "19"}
    assert {k for k, v in outcomes.items() if v == "Estimate"} == {"2", "6", "10"}
    assert {k for k, v in outcomes.items() if v == "Open"} == {"3", "15", "17", "22"}
    assert Counter(outcomes[k] for k in binding) == {
        "Meets": 9,
        "Short": 1,
        "Open": 2,
        "Estimate": 1,
    }
    assert list(outcomes.values()).count("Meets") == 13
    assert prev["gdp"]["doubling_completion_pct"] == 96.8
    upper = 1 + percent(prev["gdp"]["first_four_annual_pct"]) + F("0.0005")
    last = 1 + percent(prev["gdp"]["last_year_pct"]) + F("0.0005")
    assert upper**4 * last < F("1.3242") < (1 + percent(rows["1"]["target"][0])) ** 5
    assert rows["19"]["target"] == [15] and rows["19"]["reported"] == [13.2]
    lines = [
        line.split("|")
        for line in (HERE / "README.md").read_text().splitlines()
        if re.match(r"^\| P\d+ \|", line)
    ]
    assert len(lines) == 25
    for i, cells in enumerate(lines, 1):
        key = str(i)
        _, num, indicator, force, target, result, reading, _ = map(str.strip, cells)
        row = rows[key]
        assert (num, indicator, force.lower(), reading) == (
            "P" + key,
            row["indicator"],
            row["force"],
            outcomes[key],
        )
        assert target.replace("≥", ">=") == ", ".join(
            f"{op} {x}" for op, x in zip(row["rule"], row["target"], strict=True)
        )
        numbers = {fraction(x) for x in re.findall(r"\d+(?:\.\d+)?", result)}
        assert all(x is None or fraction(x) in numbers for x in row["reported"])


def test_every_resolution_of_the_seven_uncertain_rows():
    data, _ = inputs()
    rows, results = data["previous"]["rows"], previous_results(data)
    assert previous_ranges(data) == ((9, 12, 13), (4, 8, 12))
    uncertain = [k for k, t in results.items() if t in {"Open", "Estimate"}]
    margins, edits = [], []
    for bits in product([False, True], repeat=len(uncertain)):
        resolved = {k: t == "Meets" for k, t in results.items()} | dict(
            zip(uncertain, bits, strict=True)
        )
        a, b = (
            sum(resolved[k] for k, r in rows.items() if r["force"] == force)
            for force in ("binding", "indicative")
        )
        margins.append(F(a, 13) - F(b, 12))
        edits.append(adverse_flips(a, 13, b, 12))
    assert len(margins) == 128 and min(margins) == F(1, 39) and min(edits) == 1
    assert F(8, 13) < F(8, 12)
    lean = (HERE.parents[1] / "proofs/Studies/MandateComparison.lean").read_text()
    assert "x ≤ 3 ∧ y ≤ 4" in lean and "CanErase (9 + x) 13 (4 + y) 12 k) ↔ 1 ≤ k" in lean


def test_composite_and_incomplete_indicators():
    data, _ = inputs()
    rows = data["previous"]["rows"]
    rows["24"]["reported"][1] = 5
    assert previous_results(data)["24"] == "Short"
    rows["24"]["reported"][1] = None
    assert previous_results(data)["24"] == "Open"
    rows["24"]["reported"].pop()
    with pytest.raises(ValueError):
        previous_results(data)


def test_annual_sets_and_minimum_flips():
    data, _ = inputs()
    annual = annual_counts(data["annual"])
    assert data["annual"]["year"] == 2025 and annual == ((15, 15), (40, 46))
    us = us_counts(read(US / "scorecard.json"))
    assert us == {
        "nightshape": (105, 395, 728),
        "mandate": (115, 325, 627),
        "by_route": ((70, 263), (40, 262), (5, 102)),
    }
    for ((a, n), (b, m)), expected in [(annual, 2), (us["by_route"][::2], 23)]:
        feasible = [
            x + y for x, y in product(range(a + 1), range(m - b + 1)) if F(a - x, n) <= F(b + y, m)
        ]
        assert min(feasible) == expected == adverse_flips(a, n, b, m)


def test_application_and_rounding_enclosures():
    data, _ = inputs()
    rows, s = data["indicators"], data["sensitivity"]
    assert [rows[k]["reported"] for k in ["1", "14", "15"]] == [5.4, 16.1, 17.7]
    assert (s["energy_growth_pct"], s["half_step_pp"], rows["14"]["target"]) == (24.2, 0.05, 13.5)
    a = sensitivity(data)
    assert a["unemployment_breaches"] == [2022]
    assert a["air_without_dust"] and rows["16"]["reported"] >= rows["16"]["target"]
    assert a["chain_drop"] == F("0.1242352192")
    assert round(a["total_energy_drop"], 5) == F("0.04519")
    assert round(a["carbon_growth"], 5) == F("0.07054")
    assert round(a["allowed_energy_growth"], 5) == F("0.12517")
    low, high = a["energy_range"]
    cl, ch = a["carbon_range"]
    assert F("0.0425") <= low <= high <= F("0.0479") < percent(rows["14"]["target"])
    assert F("0.067") <= cl <= ch <= F("0.074")
    # Independent grid in units of ten-thousandths, including half-step boundaries.
    for g, e, r in product(range(10535, 10546), range(12415, 12426), range(1765, 1776)):
        y = F(g, 10000) ** 5
        assert low <= 1 - F(e, 10000) / y <= high
        assert cl <= y * (1 - F(r, 10000)) - 1 <= ch
    lean = (HERE.parents[1] / "proofs/Studies/MandateComparison.lean").read_text()
    for phrase in (
        "CanErase 15 15 40 46 k ↔ 2 ≤ k",
        "1.0535 ≤ g ∧ g ≤ 1.0545",
        "1.2415 ≤ e ∧ e ≤ 1.2425",
        "0.1765 ≤ r ∧ r ≤ 0.1775",
        "0.0425 ≤ reduction e (g ^ 5)",
        "reduction e (g ^ 5) ≤ 0.0479",
        "1.067 ≤ (1 - r) * g ^ 5",
        "(1 - r) * g ^ 5 ≤ 1.074",
    ):
        assert phrase in lean


def test_forecast_and_observed_balance():
    data, _ = inputs()
    r = energy_balance(data)
    y = data["energy_balance"]["yearbook_2026"]
    assert r["production_shares"] == (F(402671, 496514), F(513000, 617000))
    assert r["gaps"] == {"2020": 93843, "2024": 101199, "2025": 104000}
    assert r["net_imports_2024"] == 135790
    assert r["demand_overshoot"] == (F(67, 550), F(72, 545))
    assert r["output_overshoot"] == F(43, 470)
    assert r["fuel_overshoots"] == {
        "raw_coal": F(65, 420),
        "crude_oil": F(16, 200),
        "natural_gas": F(321, 2300),
    }
    assert data["energy_balance"]["planning_2021"]["assumed_share_pct"] == 84
    assert round(r["yearbook_intensity_drop"], 5) == F("0.04491")
    assert prod(map(percent, y["gdp_previous_year_100"])) == F("1.30109108031")
    p, c = y["production"], y["consumption"]
    dp, dc = p["2025"] - p["2020"], c["2025"] - c["2020"]
    assert r["production_shares"][0] * dc < dp < dc
    lean = (HERE.parents[1] / "proofs/Studies/MandateComparison.lean").read_text()
    assert f"{p['2020']} / ({c['2020']} : ℝ) < {p['2025']} / {c['2025']}" in lean
    assert f"({c['2020']} : ℝ) - {p['2020']} < {c['2025']} - {p['2025']}" in lean


def test_energy_measurement_failures():
    for change in (
        lambda y: y.update(unit="tonnes"),
        lambda y: y["consumption"].update({"2025": 0}),
        lambda y: y["last_full_balance"].update(year=2025),
        lambda y: y["last_full_balance"].update(opening_less_closing_stocks=12815),
        lambda y: y["gdp_previous_year_100"].pop(),
        lambda y: y["production"].pop("2020"),
    ):
        data, _ = inputs()
        change(data["energy_balance"]["yearbook_2026"])
        with pytest.raises(ValueError):
            energy_balance(data)


def test_exclusion_boundary_under_growth_and_contraction():
    for out, base, reported, goal in product(
        [F(3, 4), F(1), F(5, 4)],
        [F(0), F(1, 5), F(2, 3)],
        [F(-1, 10), F("0.161"), F(1)],
        [F(0), F("0.135"), F(1)],
    ):
        edge = omitted_limit(out, base, reported, goal)
        for end in (0, max(0, edge - F(1, 1000)), max(0, edge), max(0, edge) + F(1, 1000)):
            full = (1 - base) * (1 - reported) * out + end
            assert (end <= edge) == (reduction(full, out) >= goal)
    with pytest.raises(ValueError):
        reduction(1, 0)
    with pytest.raises(ValueError):
        omitted_limit(1, 1, 0, 0)


def test_midterm_exact_partition():
    text = "".join(
        f"5项指标{phrase},分别是{'、'.join(LABELS[i : i + 5])}。"
        for i, phrase in zip(range(0, 20, 5), MIDTERM, strict=True)
    )
    assert Counter(classify_midterm(text).values()) == dict.fromkeys(MIDTERM.values(), 5)
    for bad in ("", text + text, text.replace(LABELS[0], LABELS[1]), text.replace("5项", "6项")):
        with pytest.raises(ValueError):
            classify_midterm(bad)


def test_conflicting_vintages():
    text = "全国城镇调查失业率平均值为5.0%。万元国内生产总值二氧化碳排放[12]与上年持平。"
    assert annual_observation(text + text) == (5, 0)
    for bad in ("", text + text.replace("5.0", "5.1"), text.replace("持平", "变动")):
        with pytest.raises(ValueError):
            annual_observation(bad)


def test_invalid_definitions_and_sources():
    original, records = inputs()
    for fn in [
        lambda d: d["indicators"].pop("20"),
        lambda d: d["indicators"]["3"].update(sources=["missing"]),
        lambda d: d["indicators"]["2"].update(target=5),
        lambda d: d["vintage"]["unemployment_pct"].pop(),
        lambda d: d["vintage"]["years"].reverse(),
        lambda d: d["sensitivity"].update(grain_capacity_trillion_jin=1.4),
    ]:
        d = deepcopy(original)
        fn(d)
        with pytest.raises(ValueError):
            audit(d, records)
    bad = deepcopy(original["annual"])
    bad["misses"].pop()
    with pytest.raises(ValueError):
        annual_counts(bad)
    for key, value in (("issued", "2027-01-01"), ("sha256", ""), ("checks", [])):
        bad = deepcopy(records)
        bad["plan"][key] = value
        with pytest.raises(ValueError):
            check_register(bad)
    with pytest.raises(ValueError):
        check_register({})


def test_industry_populations():
    d, _ = inputs()
    b = d["industry"]["robots"]
    assert round(F(b["china"], b["us"]), 2) == F("9.22")
    assert b["china_local_brand_target_pct"] - b["china_local_supplier_pct"] == 15
    assert b["china_local_supplier_pct"] - b["china_local_supplier_prior_pct"] == -2
    v = d["industry"]["vehicles"]
    assert v["china_domestic_pct"] > v["china_manufacturer_sales_pct"] > v["china_target_pct"]
    assert v["iea_car_share_approx_pct"] == {"china": 55, "us": 10}


def test_report_coverage():
    data, records = inputs()
    text = (HERE / "README.md").read_text()
    checked = audit(data, records)
    rows = [line.split("|") for line in text.splitlines() if re.match(r"^\| \d+ \|", line)]
    assert len(rows) == 20
    for i, cells in enumerate(rows, 1):
        _, num, indicator, force, stage, target, result, _ = map(str.strip, cells)
        row = data["indicators"][str(i)]
        assert (num, force.lower(), stage.lower()) == (str(i), row["force"], row["mid"])
        assert indicator
        if row["target"] is not None:
            assert fraction(row["target"]) in map(fraction, re.findall(r"\d+(?:\.\d+)?", target))
        assert checked[str(i)][0] in map(fraction, re.findall(r"\d+(?:\.\d+)?", result))
        assert any(records[s]["url"] in result for s in row["sources"])
    assert all(r["url"] in text for r in records.values())


def test_private_paths(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_bytes((HERE.parents[1] / ".gitignore").read_bytes())
    paths = [f".local/mandate-comparison/v1/{k}.{r['format']}" for k, r in inputs()[1].items()]
    assert len(paths) == 55
    found = subprocess.check_output(["git", "check-ignore", *paths], cwd=tmp_path, text=True)
    assert found.splitlines() == paths
