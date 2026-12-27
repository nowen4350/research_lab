"""The prespecified comparison and an exhaustive check of the mirror bound."""

from decimal import Decimal
from itertools import product

import pytest
from robot_trade import (
    CODES,
    HERE,
    JP,
    RESULT,
    US,
    build,
    compact,
    match,
    milli,
    part,
    residuals,
    rows_for,
    whole,
)
from trade_calls import NAMES, judge, seal

from data.evidence import read


def test_mirror_maximum():
    n = 0
    for a, b, c, d in product(range(5), repeat=4):
        possibilities = [
            (x + y + p + q, p + q)
            for x in range(min(a, c) + 1)
            for y in range(min(b, d) + 1)
            for p in range(min(a - x, d - y) + 1)
            for q in range(min(b - y, c - x) + 1)
        ]
        for budget in range(9):
            assert match(a, b, c, d, budget) == max(
                size for size, k in possibilities if k <= budget
            )
            n += 1
    assert n == 5625
    with pytest.raises(ValueError):
        match(0, 0, 0, 0, -1)


def test_eligibility():
    for val in (Decimal("NaN"), Decimal("Infinity"), Decimal("0.0001"), True, -3, 1.0):
        with pytest.raises(ValueError):
            milli(val)
    q = {
        "partnerCode": JP,
        "isNetWgtEstimated": False,
        "qty": 5,
        "netWgt": Decimal("1.007"),
        "qtyUnitCode": 5,
    }
    assert compact(q) == [JP, 5000, 1007, None, "flag", "ok"]
    assert compact(dict(q, qtyUnitCode=None))[4] == "unit"
    assert compact(dict(q, isQtyEstimated=False, qty=Decimal("0.5")))[4] == "fraction"
    assert compact(dict(q, isQtyEstimated=True, netWgt=None))[4:] == ["estimate", "absent"]


def test_reject_bad_responses():
    q = {
        "typeCode": "C",
        "freqCode": "A",
        "refPeriodId": 20250101,
        "period": "2025",
        "refYear": 2025,
        "refMonth": 52,
        "reporterCode": 842,
        "flowCode": "M",
        "partnerCode": 0,
        "partner2Code": 0,
        "classificationCode": "H6",
        "classificationSearchCode": "HS",
        "isOriginalClassification": True,
        "cmdCode": CODES[0],
        "aggrLevel": 6,
        "isLeaf": True,
        "customsCode": "C00",
        "motCode": 0,
        "mosCode": "0",
        "qty": 4,
        "qtyUnitCode": 5,
        "isQtyEstimated": False,
        "isReported": False,
        "isAggregate": True,
        "netWgt": 6,
        "isNetWgtEstimated": False,
    }
    p = dict(q, partnerCode=392, isReported=True, isAggregate=False, netWgt=7)

    def run(rows, **changes):
        return rows_for(
            {"error": "", "count": len(rows), "data": rows, **changes}, 2025, US, "M", CODES[0]
        )

    assert residuals(run([q, p])) == [0, 1000, None]
    for rows in [
        [],
        [q] * 500,
        [q, p, p],
        [p, dict(q, refYear=2024)],
        [dict(q, isOriginalClassification=1)],
    ]:
        with pytest.raises(ValueError):
            run(rows)
    for changes in ({"count": 8}, {"error": "timed out"}):
        with pytest.raises(ValueError):
            run([q], **changes)


def test_seal_boundaries_and_both_receivers():
    assert seal() == read(HERE / "trade-lock.json")
    values = {
        (156, "M", 0): 200,
        (156, "X", 0): 200,
        (US, "M", 0): 100,
        (156, "M", JP): 50,
        (US, "M", JP): 25,
        (US, "M", 156): 15,
        (JP, "X", 156): 60,
        (JP, "X", US): 20,
    }

    def score():
        return judge(lambda i, f, p, _: values.get((i, f, p)))

    assert list(score().values()) == ["fail"] * 6 + ["pass"]
    values[JP, "X", US] = 19
    assert score()[NAMES[-1]] == "fail"
    del values[JP, "X", 156]
    assert score()[NAMES[-1]] == "open"
    values[US, "M", 0] = 0
    assert [score()[NAMES[i]] for i in [2, 4, 5]] == ["open"] * 3


def test_unknowns_stay_unknown():
    table = read(RESULT)["table"]
    assert part(table, US, "M", JP, "netWgt", codes=CODES[:1], estimates=True) == 8453279607
    assert part(table, US, "M", JP, "netWgt", codes=CODES[:1]) is None
    assert part(table, US, "M", JP, "netWgt", estimates=True) is None
    assert whole(table, JP, "X", US, year=2022) is None
    assert whole(table, JP, "X", US) == 23387
    table["2025-392-X-842870"]["totals"] = []
    assert whole(table, JP, "X", US) is None


def test_complete_table():
    r = read(RESULT)
    assert r == build(r["table"], read(HERE / "vintage.json")["observed"])
    assert list(r["primary"].values()) == ["pass", "pass", "open", "pass", "open", "open", "open"]
    assert r["gap_count_nonzero_absmax"] == {
        "qty": [47, 2, 1],
        "netWgt": [34, 7, 5],
        "primaryValue": [48, 12, 4],
    }
    assert (
        r["year"]["2025"]["pooled"]["156"]["netWgt"]["net_exports"]
        > 0
        > r["separate_2025"]["847950"]["156"]["netWgt"]["net_exports"]
    )
    for y in ("2023", "2024", "2025"):
        pair = r["year"][y]["Japan_mirror"]
        assert pair["842"]["missing_share_pct"] > 30
        assert pair["156"]["missing_share_pct"] > 15
    assert r["shared_universe_check"]["us_imports_minus_uses"] == 123555
    assert r["shared_universe_check"]["china_supply_minus_use"] == 306808
