"""Protect the ambiguity of grant counts, recorded grades and partial months."""

import json
from dataclasses import replace
from datetime import date, timedelta
from itertools import product

import pytest
from steel_balance import PUBLIC
from steel_balance_census import CONS, GEN
from steel_balance_deadline import DE, FS, NL, TIMES, total, window
from steel_balance_silgan import NAME, Filing, paired_scenarios, repeated
from steel_balance_specs import PLATE, rows
from test_steel_balance_specs import member


def test_buyer_key_keeps_trailing_tabs_but_excludes_near_name_and_other_metal():
    records = (
        '"ERId","Company","Product","Note"\r\n'
        f'"1","{NAME}\t\t","Steel","x"\r\n'
        f'"2","{NAME} Ltd","Steel","x"\r\n'
        f'"3","{NAME}","Aluminum","x"\r\n'
        f'"4","{NAME}","Steel","x"\r\n'
    )
    with member("ExclusionRequests", records) as z:
        assert [r["ERId"] for r in rows(z, "ExclusionRequests", ("ERId",), buyer=NAME)] == [
            "1",
            "4",
        ]


def item(kg):
    return Filing(
        kg,
        3,
        (890, 900),
        (2, 3),
        (4, 5),
        (("YieldStrength", "4", "5"),),
        "drawn and wall ironed",
        ((DE, DE, kg),),
    )


def test_multiset_match_cannot_reuse_one_country_or_duplicate_a_route():
    a = item(5)
    b = replace(a, routes=((NL, NL, 5), (NL, "Belgium", 5)))
    assert b.origins == (NL,)
    for m, n in product(range(4), repeat=2):
        cases = paired_scenarios([a] * m, [b] * n, 7)
        for result in cases.values():
            assert result["paired"] == dict(requests=min(m, n), kg=5 * min(m, n))
            assert result["if_each_pair_counts_once"] == 5 * max(m, n)
            assert result["June_year_entries_less_need"] == 7 - 5 * max(m, n)


def test_weighted_intersection_and_missing_strength_are_distinct():
    a = item(11)
    b = replace(a, coating=(4, 6))
    c = replace(a, strength=(("YieldStrength", "", ""),))
    d = replace(a, average=4)
    assert repeated([a, item(4)], [item(4), a, a], lambda f: f.profile("geometry"))["kg"] == 15
    cases = paired_scenarios([a] * 4, [a, b, c, d], 20)
    assert [cases[k]["paired"]["requests"] for k in ("geometry", "coating", "strength")] == [
        3,
        2,
        1,
    ]
    with pytest.raises(ValueError, match="coating"):
        replace(a, coating=()).profile("strength")


def test_calendar_contains_every_within_month_allocation_including_leap_day():
    # Place each country's entire monthly entry on one day and enumerate all allocations.
    months = (202312, 202401, 202402)
    cells = {(m, PLATE, c, CONS): k for c in FS for m, k in zip(months, [1, 2, 4], strict=True)}
    first = date(2023, 12, 28)
    last = date(2024, 2, 27)
    assert window(cells, FS, first, last) == [4, 14]
    for start in (first, first + timedelta(days=4), date(2024, 2, 7)):
        for end in (last, date(2024, 2, 29)):
            lo, hi = window(cells, FS, start, end)
            for a, b in product(range(1, 32), range(1, 30)):
                exact = 2 * sum(
                    v
                    for t, v in (
                        (date(2023, 12, a), 1),
                        (date(2024, 1, 8), 2),
                        (date(2024, 2, b), 4),
                    )
                    if start <= t <= end
                )
                assert lo <= exact <= hi
    assert window(cells, FS, last, last) == [0, 8]
    assert window(cells, FS, first, last, GEN) == [0, 0]
    with pytest.raises(ValueError, match="Reversed"):
        window(cells, FS, last, first)
    with pytest.raises(ValueError, match="country"):
        total(cells, FS + FS, TIMES)
    with pytest.raises(ValueError, match="month"):
        total(cells, FS, months * 2)


def study():
    return json.loads(PUBLIC.read_bytes())["silgan_kg"]


def test_counterparty_cap_and_rivals_survive_both_import_measures():
    r = study()["China_2024"]
    assert r["same_annual_same_average"] == 6 and r["matching_recorded_strength"] == 2
    assert r["granted_among_six"] == 3 and r["granted_matching_recorded_strength"] == 0
    q = r["annual_quantity"]
    s = r["stress"]
    fs = s["origins"]["France_Spain"]
    assert s["assumed_end"] == "2025-02-13" and q == 25_000_000
    assert fs["full_request_uncovered_by_new_entries_alone"] == [5_073_845, q]
    for measure in ("all_us_entries_inner_outer", "all_us_general_inner_outer"):
        assert s["proportional_at_365_days_rounded_up"] < fs[measure][0] <= fs[measure][1] < q
        for partner in ("China", "Canada", "German_Dutch_UK"):
            assert s["origins"][partner][measure][0] > q
    f = s["France_Spain"]
    assert f["start_dates_through_response"] == 48 and f["max_outer_across_starts"] < q
    assert f["if_grant_30_more_days"][1] < q < f["if_12_complete_months_from_filing_month"]
    assert fs["outer_if_start_after_manufacture"] < s["proportional_at_365_days_rounded_up"]


def test_earlier_dispute_with_lag_and_specification_reversal():
    r = study()
    x = r["Weirton_2023"]
    y = r["entries"]["German_Dutch"]
    assert x["between_rounds_width_gauge"] == {"requests": 56, "kg": 767_500_000}
    assert x["June_requested"] == x["first_requested"] == 790_600_000
    assert x["June_DWI"]["kg"] + x["June_other_kg"] == x["June_requested"]
    assert x["June_min_width_over_inches"]["41"]["requests"] == 36
    assert y["peak_12_windows"] == 35 and y["peak_12"] < x["June_requested"]
    assert y["from_June_for_18"] < x["June_requested"] < y["from_June_for_24"]
    z = x["between_origins"]
    assert z["geometry"]["if_each_pair_counts_once"] < y["from_June_2023"]
    assert z["coating"]["June_year_entries_less_need"] == -107176
    assert z["coating"]["if_each_pair_counts_once"] < y["from_July_2023"]
    assert z["strength"]["if_each_pair_counts_once"] > y["peak_12"]
    assert x["excluding_inconsistent"]["coating"]["June_year_entries_less_need"] > 0
