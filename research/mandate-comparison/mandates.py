"""Audit reported targets without mixing proposals, annual indicators and plan outcomes."""

import argparse
import operator
import re
import sys
from collections import Counter
from datetime import date
from fractions import Fraction
from math import prod
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
US = HERE.parent / "project-2025"
POLICY = HERE.parent / "policy-signals"
sys.path[:0] = [str(HERE.parents[1]), str(US)]
try:
    from scorecard import adverse_flips, recount, require

    from data.evidence import anchors, archived, html_text, normalized, read
finally:
    del sys.path[:2]

CUTOFF = date(2026, 12, 23)
FORCE = {"binding", "indicative"}
STAGES = {"early", "ahead", "on pace", "behind"}
COMPARE = {">=": operator.ge, ">": operator.gt, "<": operator.lt}
MIDTERM = {
    "提前实现": "early",
    "快于预期": "ahead",
    "基本符合预期": "on pace",
    "滞后预期": "behind",
}
# Short fragments unique to each indicator inside the four enumerations.
LABELS = (
    "gdp增长",
    "劳动生产率",
    "城镇化",
    "研发",
    "发明",
    "数字经济",
    "收入",
    "失业",
    "教育",
    "医师",
    "养老",
    "托位",
    "寿命",
    "能源消耗",
    "二氧化碳",
    "空气质量",
    "地表水",
    "森林",
    "粮食",
    "能源综合",
)


def fraction(value):
    return Fraction(str(value))


def percent(value):
    return fraction(value) / 100


def reduction(input_factor, output_factor):
    """End/start ratios for the same dates. A positive result means improvement."""
    require(output_factor > 0 and input_factor >= 0, "Invalid factors")
    return 1 - input_factor / output_factor


def omitted_limit(output_factor, omitted_start, reported, target):
    """Largest end exclusion consistent with success, in total base-year input units."""
    require(output_factor > 0 and 0 <= omitted_start < 1, "Invalid coverage")
    return output_factor * (reported - target + omitted_start * (1 - reported))


def annual_counts(row):
    a, n = row["binding_met"], row["binding"]
    b, m = row["met"] - a, row["total"] - n
    require(0 <= a <= n and 0 <= b <= m and min(n, m) > 0, "Invalid annual totals")
    require(
        len(set(row["misses"])) == len(row["misses"]) == n + m - a - b,
        "Missing or repeated shortfall",
    )
    return (a, n), (b, m)


def check_register(records):
    require(
        records and len({r["sha256"] for r in records.values()}) == len(records),
        "Missing or repeated document",
    )
    for key, r in records.items():
        require(re.fullmatch("[a-z][a-z0-9]+", key) and r["url"].startswith("https://"), key)
        require(r["title"] and r["location"] and r["language"] in {"zh", "en"}, key)
        issued = r["issued"]
        # Annual tables carry an edition year. Do not assign a publication day.
        require(len(issued) in (4, 7, 10), key)
        earliest = date.fromisoformat(issued + {4: "-01-01", 7: "-01", 10: ""}[len(issued)])
        require(earliest <= CUTOFF, key)
        require(r["bytes"] > 0 and re.fullmatch("[a-f0-9]{64}", r["sha256"]), key)
        require(r["format"] in {"pdf", "html", "jpg"}, key)
        require(bool(r["checks"]) == (r["format"] != "jpg"), key)
        for m in r["checks"]:
            if r["format"] == "pdf":
                require(m["page"] >= 1, key)
            require(("text" in m) != ("image_sha256" in m), key)
            if "image_sha256" in m:
                require(
                    r["format"] == "pdf" and re.fullmatch("[a-f0-9]{64}", m["image_sha256"]), key
                )
            else:
                require(m["text"].strip(), key)


def audit(data, records):
    check_register(records)
    rows, v = data["indicators"], data["vintage"]
    require(list(rows) == [str(i) for i in range(1, 21)], "Expected Box 1 in plan order")
    require(len({r["indicator"] for r in rows.values()}) == 20, "Duplicate indicator")
    start, end = data["plan"]["period"]
    require(v["years"] == list(range(start, end + 1)) and end == data["annual"]["year"], "Window")
    require(v["sources"] == rows["8"]["sources"][:-1], "Wrong annual issues")
    count = len(v["years"])
    for series in ("sources", "unemployment_pct", "carbon_intensity_decline_pct"):
        require(len(v[series]) == count, "Incomplete years")
    require(len(set(v["sources"])) == count, "Duplicate annual issue")
    mean_rate = mean(map(fraction, v["unemployment_pct"]))
    results = {}
    for key, row in rows.items():
        require(row["force"] in FORCE and row["mid"] in STAGES, key)
        require(row["unit"] and row["sources"] and set(row["sources"]) <= records.keys(), key)
        rule, target, value = row["rule"], row["target"], row["reported"]
        if key == "8":
            require(value is None, "Unemployment must use the annual series")
            value = mean_rate
        else:
            value = fraction(value)
        if rule == "annual":
            require(key == "1" and target is None, key)
            result = "Annual discretion"
        elif rule == "aligned":
            require(key == "7", key)
            result = "Equal when rounded" if value == fraction(target) else "Needs tolerance"
        else:
            require(rule in COMPARE, key)
            if COMPARE[rule](value, fraction(target)):
                result = {"4": "Reported spending", "8": "Mean only", "14": "Adjusted only"}.get(
                    key, "Meets"
                )
            else:
                result = "Short"
        results[key] = (value, result)
    require(rows["1"]["reported"] == rows["2"]["target"] == rows["7"]["target"], "GDP benchmark")
    s = data["sensitivity"]
    require(fraction(s["grain_capacity_trillion_jin"]) * 500 == results["19"][0], "Grain units")
    require(
        fraction(s["energy_capacity_hundred_million_tce"]) / 10 == results["20"][0], "Energy units"
    )
    return results


def previous_results(data):
    """Test the 2016–20 review against Box 2 using only the figures printed there."""
    prev = data["previous"]
    rows, gdp = prev["rows"], prev["gdp"]
    require(list(rows) == [str(i) for i in range(1, 26)], "Expected Box 2 in plan order")
    require(prev["period"] == [2016, 2020] and prev["sources"] == ["p13", "prevplan"], "Prior plan")
    outcomes = {}
    for key, row in rows.items():
        require(row["force"] in FORCE and row["indicator"], key)
        rules, targets, values = row["rule"], row["target"], row["reported"]
        require(0 < len(rules) == len(targets) == len(values) and set(rules) <= COMPARE.keys(), key)
        if key == "1":
            require(values == [None] and rules == [">"], "Compare real GDP growth, not levels")
            factor = (1 + percent(gdp["first_four_annual_pct"])) ** 4 * (
                1 + percent(gdp["last_year_pct"])
            )
            ok = factor > (1 + percent(targets[0])) ** 5
        elif None in values:
            require(not row.get("estimate"), "Incomplete estimates")
            outcomes[key] = "Open"
            continue
        else:
            ok = all(
                COMPARE[r](fraction(v), fraction(t))
                for r, t, v in zip(rules, targets, values, strict=True)
            )
        if row.get("estimate"):
            outcomes[key] = "Estimate"
        else:
            outcomes[key] = "Meets" if ok else "Short"
    return outcomes


def previous_ranges(data):
    """Minimum and maximum successes with all estimates and open rows unconstrained."""
    outcomes = previous_results(data)
    intervals = []
    for force in ("binding", "indicative"):
        tags = [outcomes[k] for k, r in data["previous"]["rows"].items() if r["force"] == force]
        require(tags, "Empty comparison")
        intervals.append((tags.count("Meets"), len(tags) - tags.count("Short"), len(tags)))
    return tuple(intervals)


def sensitivity(data):
    rows, s, v = data["indicators"], data["sensitivity"], data["vintage"]
    g = 1 + percent(rows["1"]["reported"])
    e = 1 + percent(s["energy_growth_pct"])
    r = percent(rows["15"]["reported"])
    t = percent(rows["14"]["target"])
    h = percent(s["half_step_pp"])
    years = len(v["years"])
    require(years > 0 and 0 <= h < min(g, e, 1 - r), "Invalid ranges")
    return {
        "total_energy_drop": reduction(e, g**years),
        "energy_range": (reduction(e + h, (g - h) ** years), reduction(e - h, (g + h) ** years)),
        "allowed_energy_growth": (1 - t) * g**years - 1,
        "carbon_growth": (1 - r) * g**years - 1,
        "carbon_range": ((1 - r - h) * (g - h) ** years - 1, (1 - r + h) * (g + h) ** years - 1),
        "chain_drop": 1 - prod(1 - percent(x) for x in v["carbon_intensity_decline_pct"]),
        "air_without_dust": fraction(s["air_after_dust_pct"]) >= fraction(rows["16"]["target"]),
        "unemployment_breaches": [
            year
            for year, x in zip(v["years"], v["unemployment_pct"], strict=True)
            if x >= rows["8"]["target"]
        ],
    }


def energy_balance(data):
    """Keep capacity, flows and trade distinct. Retain table units for the balance."""
    inputs = data["energy_balance"]
    y = inputs["yearbook_2026"]
    p, c, b = y["production"], y["consumption"], y["last_full_balance"]
    require(y["unit"] == "10,000 tonnes of standard coal equivalent", "Yearbook units")
    require(p.keys() == c.keys() == {"2020", "2024", "2025"}, "Energy window")
    require(all(p[k] >= 0 and c[k] > 0 for k in c), "Invalid energy quantities")
    gaps = {k: c[k] - p[k] for k in c}
    net = b["imports"] - b["exports"]
    require(
        b["year"] == 2024
        and net + b["opening_less_closing_stocks"] - b["balance_difference"] == gaps["2024"],
        "Unreconciled energy balance",
    )
    plan = inputs["planning_2021"]["in_billion_tce"]
    low, high = fraction(plan["demand_low"]), fraction(plan["demand_high"])
    require(0 < low <= high and plan["possible_output"] > 0, "Invalid projection")
    use = Fraction(c["2025"], 100_000)
    supply = Fraction(p["2025"], 100_000)
    indices = y["gdp_previous_year_100"]
    require(len(indices) == 5 and min(indices) > 0, "Expected five real GDP indices")
    return {
        "production_shares": tuple(Fraction(p[k], c[k]) for k in ("2020", "2025")),
        "gaps": gaps,
        "net_imports_2024": net,
        "demand_overshoot": (use / high - 1, use / low - 1),
        "output_overshoot": supply / fraction(plan["possible_output"]) - 1,
        "fuel_overshoots": {
            k: fraction(r["reported"]) / fraction(r["projection"]) - 1
            for k, r in inputs["fuels"].items()
        },
        "yearbook_intensity_drop": reduction(
            Fraction(c["2025"], c["2020"]), prod(map(percent, indices))
        ),
    }


def us_counts(score):
    n, m = score["nightshape"], score["mandate_tracker"]
    require(n["export"] == m["as_of"] == "2026-12-22", "Tracker edition")
    for group in (n, m):
        require(sum(group["stages"].values()) == group["tracked"] > 0, "Stage totals")
    routes = m["routes"]
    require(sum(r["total"] for r in routes.values()) == m["tracked"], "Route totals")
    live = m["stages"]["implemented"] + m["stages"]["completed"]
    require(sum(r["in_effect"] for r in routes.values()) == live, "Route hits")
    return {
        "nightshape": (
            n["stages"]["implemented"],
            n["stages"]["implemented"] + n["stages"]["underway"],
            n["tracked"],
        ),
        "mandate": (live, live + m["stages"]["in_progress"], m["tracked"]),
        "by_route": tuple(
            (routes[k]["in_effect"], routes[k]["total"]) for k in ("no", "partial", "yes")
        ),
    }


def classify_midterm(text):
    status = {}
    for phrase, stage in MIDTERM.items():
        groups = re.findall(r"(\d+)项指标" + phrase + r",分别是([^。]+)。", text)
        require(len(groups) == 1, "Ambiguous midterm group")
        n, items = groups[0]
        names = items.split("、")
        require(int(n) == len(names), "Midterm count differs from enumeration")
        for name in names:
            ids = [str(i) for i, k in enumerate(LABELS, 1) if k in name]
            require(len(ids) == 1 and ids[0] not in status, "Ambiguous or repeated indicator")
            status[ids[0]] = stage
    require(len(status) == len(LABELS), "Incomplete midterm enumeration")
    return status


def annual_observation(text):
    # Identical figures appear in the desktop and mobile copies of each release.
    jobless = set(re.findall(r"全国城镇调查失业率平均值为([\d.]+)%", text))
    decline = set(
        re.findall(
            r"万元国内生产总值二氧化碳排放\[\d+\](?:比上年)?(?:与上年持平|下降([\d.]+)%)", text
        )
    )
    require(len(jobless) == len(decline) == 1, "Missing or conflicting annual observation")
    return fraction(jobless.pop()), fraction(decline.pop() or 0)


def verify_files(root, records, score, data):
    paths = {}
    for k, r in records.items():
        path = archived(root / "mandate-comparison/v1", k, r)
        paths[k] = path
        if r["format"] != "jpg":
            anchors(path, r, compact=r["language"] == "zh")

    def text(k):
        return normalized(html_text(paths[k]), compact=True)

    mid = classify_midterm(text("mid"))
    require(mid == {k: r["mid"] for k, r in data["indicators"].items()}, "Midterm changed")
    v = data["vintage"]
    for k, u, c in zip(
        v["sources"], v["unemployment_pct"], v["carbon_intensity_decline_pct"], strict=True
    ):
        require(annual_observation(text(k)) == (fraction(u), fraction(c)), f"Changed rates in {k}")
    a = data["annual"]
    require(
        f"{a['total']}项指标中,有{a['met']}项" in text("outcome")
        and f"{a['binding']}个约束性指标全部完成" in text("outcome")
        and a["binding_met"] == a["binding"],
        "Changed annual denominator",
    )
    # The 2025 baseline column in the next plan is a separate image. Verify its parent.
    outline = read(POLICY / "records.json")["outline"]["versions"]["zh"]
    parent = archived(root / "policy-signals/v1", "outline.zh", outline)
    url = records["newtable"]["url"]
    require(
        url.rsplit("/", 1)[0] == outline["url"].rsplit("/", 1)[0]
        and url.rsplit("/", 1)[1] in parent.read_text(encoding="utf-8"),
        "Unlinked table",
    )
    prior = read(US / "evidence.json")
    files = {
        k: archived(root / "project-2025/v1", k, prior[k])
        for k in ("mandate", "one", "night", "snapshot")
    }
    anchors(
        files["mandate"],
        {
            "format": "pdf",
            "checks": [
                {"page": 570, "text": "End federal mandates and subsidies of electric vehicles"}
            ],
        },
    )
    anchors(
        files["one"],
        {
            "format": "html",
            "checks": [
                {"text": "70502. TERMINATION OF CLEAN VEHICLE CREDIT"},
                {"text": "acquired after September 30, 2025"},
            ],
        },
    )
    require(recount(read(files["night"]), read(files["snapshot"])) == score, "US recount")
    checks = sum(len(r["checks"]) for r in records.values())
    print(f"Verified {len(records)} study files and {checks} passage/image checks.")
    print("Matched 20 midterm judgments, five annual pairs, annual totals, the plan image link,")
    print("two US documents and both tracking exports.")


def show(data, results, score):
    rows = data["indicators"]
    previous = previous_results(data)
    (a, a_high, n), (b, b_high, m) = previous_ranges(data)
    print(f"2016–20 binding {a}–{a_high}/{n}, indicative {b}–{b_high}/{m}")
    print(
        "Minimum margin",
        Fraction(a, n) - Fraction(b_high, m),
        "minimum adverse changes",
        adverse_flips(a, n, b_high, m),
    )
    print("2016–20 below threshold", [k for k, v in previous.items() if v == "Short"])
    for force in sorted(FORCE):
        group = [k for k, r in rows.items() if r["force"] == force]
        print("2021–25 midterm", force, len(group), dict(Counter(rows[k]["mid"] for k in group)))
    for k, (value, result) in results.items():
        row = rows[k]
        print(k, row["indicator"], f"{float(value):g}", row["unit"], result)
    cn = annual_counts(data["annual"])
    us = us_counts(score)
    print("US", us)
    print("China annual", cn)
    for label, (a, n), (b, m) in (
        ("Annual", *cn),
        ("US routes", us["by_route"][0], us["by_route"][2]),
    ):
        print(label, "minimum adverse changes", adverse_flips(a, n, b, m))
    for key, x in (sensitivity(data) | energy_balance(data)).items():
        if isinstance(x, tuple):
            x = " to ".join(f"{float(y):.4%}" for y in x)
        elif isinstance(x, Fraction):
            x = f"{float(x):.4%}"
        elif key == "fuel_overshoots":
            x = {fuel: f"{float(delta):.2%}" for fuel, delta in x.items()}
        elif key in ("gaps", "net_imports_2024"):
            key += " (10,000 tce)"
        print(key, x)
    bot = data["industry"]["robots"]
    print(f"Robot installation ratio {bot['china'] / bot['us']:.3f}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", type=Path, help="Private input root, e.g. .local")
    args = cli.parse_args()
    data, records, score = (
        read(HERE / "indicators.json"),
        read(HERE / "evidence.json"),
        read(US / "scorecard.json"),
    )
    show(data, audit(data, records), score)
    if args.check:
        verify_files(args.check, records, score, data)


if __name__ == "__main__":
    main()
