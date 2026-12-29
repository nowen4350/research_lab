"""Public checks for nonempty support, time ordering, rank limits and mass accounting."""

import json

import retaliation_beef_plan as meat
import retaliation_dispatch as dispatch
import retaliation_mobility_plan as mobile
import retaliation_preference_plan as choices
import retaliation_scope as national
from retaliation_data import HERE, SEAL, sha
from retaliation_mirror_plan import MIRROR
from retaliation_plan import FLOW_FILES, LOCK, MONTHS, PAIRS
from retaliation_predict import LOCKED
from retaliation_shortlist_plan import METHODS as EXTRA_METHODS
from retaliation_shortlist_plan import SHORTLIST
from retaliation_timing import METHODS, TIMING

OUTPUTS = (
    "choice",
    "revisions",
    "falsifiers",
    "impact",
    "mirror",
    "shortlist",
    "access",
    "partners",
    "alignment",
    "preference",
    "scope",
    "mobility",
)


def require(condition, label):
    if not condition:
        raise ValueError(label)


def published(name):
    if name not in OUTPUTS:
        raise ValueError("Unknown report")
    return HERE / f"retaliation-{name}.json"


def locks():
    source, flow, timing, mirror = (
        json.loads(f.read_bytes()) for f in (SEAL, LOCK, TIMING, MIRROR)
    )
    for locked, keys in (
        (json.loads(meat.LOCK.read_bytes())["methods"], meat.RULES),
        (json.loads(dispatch.SEAL.read_bytes())["methods"], dispatch.METHODS),
        (json.loads(choices.SEAL.read_bytes())["methods"], choices.PREMISES),
        (json.loads(national.SEAL.read_bytes())["methods"], national.RULES),
        (json.loads(mobile.LOCK.read_bytes())["methods"], mobile.FILES),
        (json.loads(SHORTLIST.read_bytes())["methods"], EXTRA_METHODS),
        (source["files"], LOCKED),
        (flow["files"], FLOW_FILES),
        (timing["methods"], METHODS),
        (
            mirror["files"],
            ("retaliation-flow-lock.json", "retaliation-mirror.md", "retaliation_mirror_plan.py"),
        ),
    ):
        require(locked == {k: sha(HERE / k) for k in keys}, "Sealed method changed")
    require({k: d["pairs"] for k, d in flow["matched"].items()} == PAIRS, "Pair populations")
    require(
        flow["listed"] == 573 and mirror["codes_sha256"] == flow["requests"]["156-M"]["sha256"],
        "Changed roster",
    )
    require(
        timing["pair_sha256"] == flow["matched"]["ca"]["sha256"]
        and mirror["pairs_sha256"] == flow["matched"]["cn"]["sha256"],
        "Changed timeline",
    )
    require(
        MONTHS == timing["periods"] == mirror["periods"] and len(MONTHS) == 24,
        "Wrong monthly ranges",
    )
    scores = sum(v["scores"] for s in source["release"].values() for v in s["markets"].values())
    require(scores == 399672 and set(source["release"]) == {"2022", "2023"}, "Dated scores")
    return source


def rankings(choice, adverse):
    for year, decisions in choice["composition"].items():
        for case, entry in decisions.items():
            for name, model in (("sales", "game"), ("physical", "supply")):
                r = entry[name]
                require(
                    0 < r["informative"] <= r["selected"] < r["eligible"]
                    and r["pairs"] >= r["informative"],
                    "No informative products",
                )
                require(
                    r["macro"]["constant"] == 0.5 and all(0 <= v <= 1 for v in r["macro"].values()),
                    "Bad ranking",
                )
                if r["chapters"] >= 2:
                    gain = r["macro"][model] - r["macro"][r["best"]]
                    require(abs(r["gain"] - gain) < 2e-7, "Gain mismatch")
                    passed = (
                        r["gain"] >= 0.02
                        and r["drop"][0] > 0
                        and r["chapters"] >= 10
                        and r["informative"] >= 50
                    )
                    require(r["passed"] == passed, "Bad decision rule")
                if year == "2023" and case in ("both", "canada"):
                    k = case + "_" + str(int(name == "physical"))
                    v = choice["adverse"][k]["game_vs_linear"]
                    require(
                        v["pairs"] == r["pairs"]
                        and v["chapter_min"] <= v["observed"] <= v["chapter_max"],
                        "Infeasible ranking",
                    )
                    require(
                        abs(r["macro"]["game"] - r["macro"]["linear"] - v["observed"]) < 2e-7,
                        "Rank sum mismatch",
                    )
                    for key in ("chapter", "heading", "band", "history"):
                        draws = choice["stress"][k][key]
                        require(
                            draws["trials"] == 20_000 and 0 < draws["movable"] <= r["selected"],
                            "Missing simulation",
                        )
    for case in ("feb", "mar"):
        exact = adverse["exact"]["2023_" + case]
        simulation = adverse["blocks"][case + "_1"]
        require(
            exact["all"] == simulation["before_value_constraint"]
            and exact["all"] > exact["alternatives"] >= exact["near"] > 0,
            "Broken exact menu",
        )


def paired(s):
    n = s["complete"]
    for k in ("target", "control"):
        x = s[k]
        require(
            0 <= x["full"] <= x["half"] <= x["rise"] <= x["loss"] <= n
            and x["short"] + x["full"] == x["loss"],
            "Unnested events",
        )
    for k in ("loss", "short", "full"):
        require(
            s["target"][k] - s["control"][k] == s[k]["target_only"] - s[k]["control_only"],
            "Discordant outcomes",
        )
    if "pairs" in s:
        require(n + sum(s["unavailable"].values()) == s["pairs"], "Assignments lost")


def flows(impact, mirror):
    data = impact["observed"]
    for k, n in PAIRS.items():
        annual = data["annual"][k]
        for name, s in annual.items():
            if name == "balanced":
                require(s["earlier"]["complete"] == s["test"]["complete"], "Changed annual panel")
                for comp in s.values():
                    paired(comp)
            else:
                paired(s)
        require(annual["test"]["pairs"] == n, "Pair coverage")
    for label in ("cn", "ca"):
        require(data["annual"][label]["test"]["complete"] > 0, "No complete pairs")
        comparison = impact["sensitivity"][label]["brier"]["main"]["all"]
        first = data["predictive"][label + "_signals"]["full"]
        require(
            first["n"] > 0
            and all(comparison[k] == first[k] for k in comparison.keys() & first.keys()),
            "Bad loss comparison",
        )
    line = impact["national"]
    require(
        line["both"]["total"] == line["feb"]["total"] + line["mar"]["total"],
        "Nonadditive decisions",
    )
    broad = data["dollars"]["both"]["listed"]
    require(
        broad["all_dollars"] - line["partial_total"]
        == line["both"]["total"] - line["partial_selected"]
        == broad["full_line_dollars"],
        "Wrong national valuation",
    )
    for name, values in impact["timing"].items():
        if name == "monthly_totals":
            continue
        require(len({x["complete"] for x in values["fixed"].values()}) == 1, "Moving timing panel")
        for sample in ("fixed", "varying"):
            for x in values[sample].values():
                paired(x)
    require(len(impact["calendar"]["156-M"]["unavailable"]) == 12, "Missing scope changed")
    require(
        impact["audit"]["outcomes"]["complete"] > 0
        and impact["audit"]["exposure"]["original"] == 3836,
        "No independent check",
    )
    require(impact["timing"]["main"]["fixed"]["during"]["complete"] > 0, "No monthly panel")
    require(
        len(mirror["inputs"]["releases"]) == 24 and mirror["main"]["pairs"] == PAIRS["cn"],
        "Invalid export coverage",
    )
    require(any(s["complete"] for s in mirror["main"]["varying"].values()), "No US comparison")
    for mode in ("main", "dollars", "zero", "alt", "plus_hk", "unestimated", "feb", "mar"):
        for x in mirror[mode]["varying"].values():
            require(
                x["complete"] + sum(x["missing"].values()) == mirror[mode]["pairs"],
                "Incomplete mirror",
            )
            require(
                x["target"]["loss"] - x["control"]["loss"] == x["target_only"] - x["control_only"],
                "Unbalanced mirror",
            )


def supplementary(shortlist, access, impact):
    pre = json.loads(SHORTLIST.read_bytes())
    link = shortlist["linkage"]
    require(
        link["proposed"] == pre["proposed_items"] == link["off_schedule"] + pre["in_schedule"]
        and link["distinct_options"] == pre["eligible_groups"]
        and link["shared"]
        == link["enacted"]
        == impact["subsequent_orders"]["orders"]["second"]["items"]
        and link["later_exact_in_menu"] + link["later_touched_earlier"] == link["later_groups"],
        "Inconsistent shortlist",
    )
    for case, date in (("main", "2023"), ("earlier_release", "2022")):
        scores = pre["predictions"][date]
        require(
            scores["non_core"] == shortlist[case]["sales"]["eligible"] and scores["scores"] > 0,
            "Shifted shortlist",
        )
    for key in ("sales", "physical"):
        result = shortlist["main"][key]
        require(
            result["limit"]["pairs"] == result["pairs"] > 0
            and result["basket"]["movable"] == result["informative"]
            and result["basket"]["trials"] == 20000,
            "Missing shortlist comparisons",
        )
    cn = access["manufacturing"]
    base = cn["main"]
    require(
        base["usd"] == impact["national"]["both"]["usd"]["main"]
        and all(
            base[k] == v for k, v in impact["sensitivity"]["shortfall"]["main"].items() if k in base
        ),
        "Changed bill or shortfall",
    )
    for tag in ("cn", "cn_signals"):
        pair = cn[tag]
        require(
            pair["targets"] == PAIRS[tag]
            and pair["complete_pairs"] == impact["observed"]["annual"][tag]["test"]["complete"],
            "Changed match denominator",
        )
        a, b = pair["complete"], pair["outside_complete"]
        require(
            a["usd"] + b["usd"] == base["usd"]
            and a["usd"] <= pair["assigned"]["usd"]
            and abs(a["observed_fall_share"] + b["observed_fall_share"] - 1) < 1e-6,
            "Unaccounted shortfall",
        )
    for case in access["timing"].values():
        require(len({x["complete"] for x in case["fixed"].values()}) == 1, "Access panel changed")
        for result in case["fixed"].values():
            paired(result)


def partner_check(partners, alignment):
    source = json.loads(meat.LOCK.read_bytes())
    grid = json.loads(dispatch.SEAL.read_bytes())
    require(
        source["goods"] == alignment["goods"] == 4
        and source["outside_suppliers"] == 5
        and source["us_monthly"] == MONTHS
        and grid["cells"] == 864,
        "Changed partner population",
    )
    require(
        sum(v["files"] for v in partners["inputs"].values()) == 45
        and partners["inputs"]["buyer"]["estimated"] == 0
        and partners["origins"]["matched_aggregates"] == 24,
        "Missing partners",
    )
    for year in ("2024", "2025"):
        obj = partners["origins"][year]
        q = obj["tonnes"]
        require(
            abs(q["gross_up"] - q["gross_down"] - q["outside_change"]) < 0.002
            and abs(q["initial"] - q["us_initial"] - q["outside_initial"]) < 0.002
            and abs(q["final"] - q["us_final"] - q["outside_final"]) < 0.002
            and 0 <= q["net_clipped"] <= q["gross_clipped"] <= q["event_loss"],
            "Unbalanced gains",
        )
        for group in ("suppliers", "us"):
            record = partners["exporters"][group][year]["net"]
            m = record["mirror"]
            require(
                0 < m["common"] <= record["routes"]
                and m["same_direction"] <= m["common"]
                and 0 <= record["tonnes"]["possible_shift"] <= record["tonnes"]["gross_up"],
                "Unsupported exporter claims",
            )
    for cases in partners["exporters"]["fixed_timing"].values():
        require(
            len(cases) == 4 and len({v["routes"] for v in cases.values()}) == 1,
            "Different window support",
        )
    calendar = alignment["monthly"]
    annual = alignment["annual"]
    checks = alignment["reconciliation"]
    picked = calendar["best_by_observed_months"]
    threshold = calendar["correction_threshold_kg"]
    require(
        not alignment["strict"]
        and not checks["2023"]["strict"]
        and checks["2024"]["strict"]
        and checks["2023"]["absolute_gap_kg"] == 56100
        and checks["2024"]["absolute_gap_kg"] == 0
        and threshold * 2 == calendar["margin_kg"]
        and calendar["picked"] == (picked if threshold > 56100 else None),
        "Failed timing reconciliation hidden or sensitivity overstated",
    )
    require(
        0 < alignment["common_goods"] <= 4
        and calendar["2023"]["methods"][picked]["absolute"]
        == min(v["absolute"] for v in calendar["2023"]["methods"].values())
        and annual["common_routes"]
        == partners["exporters"]["suppliers"]["2025"]["net"]["mirror"]["common"],
        "Missing or selected timing comparison",
    )
    for k in ("2023", "2024"):
        m = calendar[k]
        require(
            m["months"] == 12
            and list(m["methods"]) == list(dispatch.LAGS)
            and abs(
                m["methods"]["same"]["absolute"]
                - m["methods"][picked]["absolute"]
                - m["improvement"]
            )
            < 2e-7,
            "Broken timing arithmetic",
        )
    for r in annual["methods"].values():
        require(
            abs(r["absolute_gap_fraction"] - abs(r["gap_tonnes"] / annual["original_gap_tonnes"]))
            < 1e-6,
            "Bad remaining gap",
        )


def menus(data):
    summary = json.loads(choices.SEAL.read_bytes())["menus"]
    screens = json.loads(national.SEAL.read_bytes())["menus"]

    def check(result, n):
        require(result["n"] == n, "Changed eligible baskets")
        if not n:
            require(result == {"n": 0}, "Missing support")
            return
        for key in ("amount", "share"):
            x = result[key]
            require(
                0 <= x["both"]["exclude"] <= x["both"]["better"] <= x["fewest"] <= n
                and x["exact"] == (x["fewest"] == 0)
                and 0 <= x["first_weight"] <= 1
                and x["min_bps"] >= 0,
                "Inconsistent preference summary",
            )
            for m in x["fixed"].values():
                require(
                    x["fewest"] <= m["better"] <= n
                    and x["both"]["exclude"] <= m["exclude"] <= min(m["better"], result["families"])
                    and x["min_bps"] <= m["bps"],
                    "Invalid family exclusions",
                )

    for case, measure in summary.items():
        other = data["falsifiers"]["exact"][case]
        require(
            measure["within_budget"] == other["alternatives"]
            and measure["sizes"]["near"] == other["near"],
            "Changed budget",
        )
        for rule, size in measure["sizes"].items():
            check(data["preference"][case][rule], size)
            counts = screens[case]["counts"][rule]
            require(
                max(counts["industry"], counts["heading"])
                <= counts["slots"]
                <= counts["uniform"]
                <= size,
                "Non-nested scope",
            )
            for k, n in counts.items():
                check(data["scope"][case][rule][k], n)


def mobility(data):
    locked = json.loads(mobile.LOCK.read_bytes())
    report = data["mobility"]
    counts = report["audit"]
    require(
        locked["previous"] == 86
        and locked["products"] == 92
        and counts["repeated"] + counts["repeated_absence"] == 86 * 6
        and counts["observations"] == counts["repeated"] + 36,
        "Inconsistent repeated extract",
    )
    for t in ("2023_feb", "2023_mar"):
        obj = report["results"][t]
        for name in ("near", "tight"):
            cases = data["scope"][t][name]
            for subset, reference in (
                ("", data["preference"][t][name]),
                ("_slots", cases["slots"]),
                ("_industry", cases["industry"]),
            ):
                d = obj["menus"][name + subset]
                n = reference["n"]
                require(d["alternatives"] == n, "Unmatched choice sets")
                if not n:
                    continue
                require(
                    0 < d["one_share"] <= d["ever_share"] <= 1
                    and 0 < d["movable"] <= obj["positions"]
                    and 0 <= d["all_manufacturing_loss_share"] <= 1
                    and d["unestimated"]["comparable"] <= d["main"]["comparable"],
                    "Invalid turnover",
                )
                for mode in ("main", "unestimated"):
                    group = d[mode]
                    require(
                        0 <= group["unseen_comparable"] <= group["comparable"] <= n,
                        "Excess observations",
                    )
                    for window in ("earlier", "later"):
                        values = group[window]
                        require(
                            set(values) == {"loss", "joint", "fall", "fill"}
                            and all(
                                len(z) == 3 and min(z) >= 0 and sum(z) == n for z in values.values()
                            ),
                            "Inconsistent sign bounds",
                        )


def quick():
    source = locks()
    data = {name: json.loads(published(name).read_bytes()) for name in OUTPUTS}
    for year, tag in (("2023", "202501"), ("2022", "202401b")):
        train = data["revisions"]["training"][tag]["full_given_loss"]
        require(
            source["release"][year]["training"]["full"] == [train["observed"], train["yes"]],
            "Training changed",
        )
    rankings(data["choice"], data["falsifiers"])
    flows(data["impact"], data["mirror"])
    supplementary(data["shortlist"], data["access"], data["impact"])
    partner_check(data["partners"], data["alignment"])
    menus(data)
    mobility(data)
    return data
