"""Falsification checks for item, quantity, availability and timing comparisons."""

import json
from collections import Counter
from fractions import Fraction as F
from itertools import product

import pytest
import steel_balance_quota as q
from steel_balance import PUBLIC


def test_earlier_letter_and_review_have_separate_pins():
    from steel_balance_sources import NEW, pins

    archive = pins()
    excerpt = archive[str(NEW / "seneca_2018_reader.txt")]
    assert excerpt != archive[str(NEW / "seneca_2018_review.json")]
    with pytest.raises(ValueError, match="Reader excerpt changed"):
        q.reviewed_fields(b"", {"text_selection_sha256": excerpt})


def test_timing_mass_bounds_are_attainable():
    for n in range(1, 6):
        for k in range(n + 1):
            for ratio in (1, 2, 3):
                shares = [F(sum(x[:k]), sum(x)) for x in product(range(1, ratio + 1), repeat=n)]
                assert q.mass_fraction(k, n, ratio) == (min(shares), max(shares))
    for bad in ((0, 0, 2), (-1, 1, 1), (2, 1, 1), (1, 1, 0)):
        with pytest.raises(ValueError):
            q.mass_fraction(*bad)


def test_conditional_acceptance_can_reverse():
    home = F(55, 1000)
    foreign = F(17, 10000)
    r = q.yield_stress(home, foreign)
    assert r["domestic_minus_foreign_per_10000_allow_rework"] == [-550, 17]
    assert r["equal_count_extra_accepted_foreign_per_10000_no_rework"] == 533
    assert (1 - home) * 10564 < (1 - foreign) * 10000 < (1 - home) * 10565
    assert r["domestic_extra_pct_to_match_no_rework"] == 5.6402
    assert home * (1 - F(96909, 100000)) > foreign > home * (1 - F(96910, 100000))
    assert r["domestic_recovery_pct_if_foreign_recovery_zero"] == 96.9091
    with pytest.raises(ValueError):
        q.yield_stress(foreign, home)


def test_synthetic_log_rejects_missing_weeks_and_inconsistent_totals():
    text = "Company C: Total Items On Time %\n"
    for month, dates in [
        ("Jan", ["12/31", "1/7", "1/14", "1/21", "1/28"]),
        ("Feb", ["2/4", "2/11", "2/18", "2/25"]),
        ("Mar", ["3/4", "3/11", "3/18", "3/25"]),
    ]:
        text += "".join(f"{stamp} 2 1 50%\n" for stamp in dates)
        text += f"{month} {2 * len(dates)} {len(dates)} 50%\n"
    text += "1st QTR 26 13 50%\n2018 YTD 26 13 50%"
    assert q.item_log(text)["quarter_items_and_on_time"] == [26, 13]
    for edit in [
        ("1/7", "1/21"),
        ("12/31 2 1", "12/31 4 2"),
        ("Feb 8 4 50", "Feb 8 4 51"),
        ("1st QTR 26 13", "1st QTR 28 14"),
        ("YTD 26 13", "YTD 28 14"),
    ]:
        with pytest.raises(ValueError):
            q.item_log(text.replace(*edit))


def test_imports_keep_partners_distinct_and_absence_unknown():
    head = "HS Nomenclature used HS 1988/92 (H0) HS Code 721050: Imports is gross imports"
    row = (
        "<tr>"
        + "".join(
            f"<td>{c}</td>"
            for c in (
                "United States",
                "Import",
                "721050",
                "name",
                "2017",
                "World",
                "value",
                "1,100",
                "Kg",
            )
        )
        + "</tr>"
    )
    partner = row.replace("World", "China").replace("1,100", "100")
    source = head + row + partner
    assert q.wits(source, 2017, "721050", "Import") == {"World": 1100, "China": 100}
    for bad in (
        head + partner,
        source + row,
        source + partner,
        source.replace("Import", "Export"),
        source.replace("United States", "Canada"),
        source.replace("Kg", "Tons"),
    ):
        with pytest.raises(ValueError):
            q.wits(bad, 2017, "721050", "Import")


def test_monthly_changes_exclude_each_unpaired_month():
    data = {m: Counter({(q.PLATE, "korea"): m}) for m in range(72, 96) if m not in (74, 83)}
    ship = {2017: [1] * 12, 2018: [0] * 12}
    for m in (2, 11):
        ship[2018][m] = data[84 + m][q.PLATE, "korea"] = 10**6
    changes = q.witnessed(data, ship)
    for name, n in (("paired", 10), ("pre", 3), ("possible_quota_months", 7), ("after_letter", 4)):
        assert changes[name]["matched_months"] == n
        assert changes[name]["combined"] == 11 * n
    with pytest.raises(ValueError, match="Pair drift"):
        q.witnessed({**data, 83: Counter()}, ship)


def test_2018_different_signs_and_vintages_survive_replay():
    r = json.loads(PUBLIC.read_bytes())["korean_quota_2018_kg_except_where_marked"]
    assert r["buyers"]["company_c"]["quarter_items_and_on_time"] == [101, 54]
    assert r["buyers"]["company_c"]["empty_weeks"] == 1
    assert r["buyers"]["early_applications"] == {
        "requests": 3,
        "kg_each": 12000000,
        "denied_incomplete": 1,
    }
    assert r["census_pairs"]["pre"]["combined"] > 0
    assert r["census_pairs"]["possible_quota_months"]["combined"] < 0
    later = r["census_pairs"]["after_letter"]
    assert 0 < later["china"] < -later["korea"] < -later["combined"]
    limit = r["korean_limits"]["C29"]
    assert sum(r["korean_quarters"]["C29"]) - limit == 4021798
    cross = r["wits"]["2018"]
    need = limit - cross["C29_korea_reported"]
    assert cross["missing_721011_unallocated"] == 2
    assert 0 < need < cross["korea_missing_721011_outer_max"]
    shipments = r["aisishipments"]
    assert shipments["2018"] < shipments["2017"] < shipments["2018_later"]
    for year in ("2018", "2018_later"):
        flows = r["wits"]["flow_" + year]
        assert flows["outer"][0] < flows["gross"] < flows["net"] < flows["outer"][1] < 0
