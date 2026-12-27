"""Offline checks of exposure ceilings, sensitivity to task boundaries and units."""

import json
import subprocess
from itertools import combinations, product

import pytest
from desk import INPUTS, PRICE, PROJECT, compact, extreme, results, substitute
from desk_sources import (
    BEA,
    CORE,
    DETAIL,
    HERE,
    SECTORS,
    WIDE,
    activity_totals,
    inventory,
    occupation_row,
    responses,
)


@pytest.fixture
def data():
    return json.loads(INPUTS.read_bytes())


def test_coverage_and_cross_industry_totals(data):
    assert compact(data) + "\n" == INPUTS.read_text()
    firms = results(data)["industries"]
    us = firms["US"]
    assert len(firms) == 27 and len(SECTORS) == 20 and len(BEA) == 13
    assert sum(firms[k]["jobs"] for k in SECTORS) == us["jobs"] + 10 == 151853880
    assert [us[k]["jobs"] for k in ("developers", "core", "wide")] == [1656880, 35039310, 73695880]
    assert [round(us[k]["pay"] * 100, 2) for k in PROJECT] == [2.30, 25.69, 58.60, 24.73, 46.72]
    assert {k: r["wide"]["missing"] for k, r in firms.items() if r["wide"]["missing"]} == {
        "11": 2,
        "21": 1,
        "44-45": 1,
        "72": 1,
    }
    assert all(abs(firms[k]["residual"]) < 0.0005 for k in BEA)
    assert set(CORE) < set(WIDE)
    for r in firms.values():
        assert r["developers"]["pay"] <= r["core"]["pay"] <= r["wide"]["pay"] <= 1
        assert r["overlap"]["pay"] <= r["strict"]["pay"] <= r["any"]["pay"] <= r["rated"]["pay"]


def test_published_industry_and_labor_tables(data):
    result = results(data)
    note = (HERE / "desk.md").read_text()
    industry = note.split("| US industry |", 1)[1].split("\n\n", 1)[0].splitlines()[2:]
    codes = ("5415", "5411", "54", "55", "51", "52", "334", "31-33", "622")
    for line, code in zip(industry, codes, strict=True):
        row = result["industries"][code]
        values = [f"{row['comp_share']:.2%}"]
        values.extend(
            f"{row[k]['gross'] * 100:.2f}" for k in ("developers", "core", "strict", "wide")
        )
        assert line.replace("**", "").endswith("| " + " | ".join(values) + " |")
    for elasticity in (0, 0.5, 1):
        row = result["ces"]["wide"][f"0.1/{elasticity}"]
        assert (
            f"| {elasticity} | {row['cost']:.2%} | {row['service']:.2f}× | "
            f"{row['human']:.2%} | {row['volume_for_old_hours']:.2f}× |"
        ) in note


def test_missing_values_do_not_change_the_denominator():
    r = occupation_row(
        {
            "00-0000": [100, 20],
            "15-1252": [5, 50],
            "15-0000": [20, 50],
            "13-0000": ["**", 44],
            "43-0000": [30, "*"],
        }
    )
    assert r[0] == [100, 20] and r[2:6] == [None, [20, 50], None, None]
    assert r[-1] == [80, 1000]


def test_activity_thresholds_and_many_to_one_mapping(data):
    d = {"15-1252": [2, 100], "23-1011": [1, 200], "43-1001": [4, 30], "43-2000": ["**", 40]}
    p = data["ratings"]["probes"] | {"43-1001": [[4, 2, 2], [4, 3, 2]], "43-2000": [[5, 1, 1]]}
    a = activity_totals(d, p)
    assert a["rated"] == [3, 7, 520]
    assert a["strict"] == [1, 2, 200]  # Handling at exactly 3 fails.
    assert a["loose"] == [2, 3, 400]  # Lawyers enter at computer importance exactly 4.
    assert a["any"] == [2, 6, 320]
    assert data["activity"]["US"]["rated"] == [755, 140007850, 9339526730600]
    assert data["activity"]["US"]["strict"][0] == 133
    assert data["activity"]["US"]["overlap"] == [51, 16979450, 1389828013700]
    with pytest.raises(ValueError, match="No activity"):
        activity_totals(d, {"15-1252": []})


def test_nested_industries_and_denominators(data):
    r = results(data)
    mapped = r["mapped"]
    assert mapped["compensation"] == 8735968 and mapped["gross"] == 29197510
    assert [round(mapped[k]["share"] * 100, 2) for k in PROJECT] == [1.15, 9.71, 20.73, 9.92, 16.36]
    for k in PROJECT:
        lo, hi = mapped[k]["national_range"]
        assert 0 <= lo < hi <= mapped["all_employee_ceiling"]
        assert hi - lo == pytest.approx((1 - mapped["coverage"]) * mapped["all_employee_ceiling"])
    for k in (*BEA, *DETAIL):
        row = r["industries"][k]
        labor, inputs, gross = data["bea"][k]
        assert labor + inputs < gross
        for j in PROJECT:
            assert 0 < row[j]["gross"] < row[j]["purchased"] < 1
            assert row[j]["gross"] * gross == pytest.approx(row[j]["purchased"] * (labor + inputs))
    data["bea"]["5415"][0] //= 2
    assert results(data)["mapped"] == mapped


def test_rank_fails_when_changing_measure(data):
    r = results(data)
    legal, systems = (r["industries"][k] for k in ("5411", "5415"))
    assert legal["core"]["pay"] > systems["core"]["pay"]
    assert legal["core"]["gross"] < systems["core"]["gross"]
    assert [round(v["strict"]["gross"] * 100, 2) for v in (legal, systems)] == [6.18, 47.22]
    assert [s for s, d in r["compare"].items() if d["5411"]["gross"] > d["5415"]["gross"]] == [
        "all",
        "reported",
        "private",
        "Q3",
        "Q4",
    ]


def test_assigning_unmatched_pay_cannot_close_every_gap(data):
    rows = results(data)["industries"]
    assert rows["5411"]["strict"]["all_unmatched_gross"] < rows["5415"]["strict"]["gross"]
    assert rows["55"]["strict"]["gross"] < rows["334"]["strict"]["gross"]
    assert rows["55"]["strict"]["all_unmatched_gross"] > rows["334"]["strict"]["gross"]
    assert round(rows["US"]["strict"]["all_unmatched_pay"] * 100, 2) == 30.79


def test_factory_composition_and_conservation(data):
    r = results(data)
    split = r["manufacturing"]
    w = split["electronics_output_share"]
    assert round(100 * w, 2) == 5.76
    assert round(100 * split["strict"]["electronics_saving_share"], 2) == 30.44
    for k in PROJECT:
        part = r["industries"]["334"][k]["gross"]
        rest = split[k]["other_gross"]
        assert w * part + (1 - w) * rest == pytest.approx(split[k]["combined_gross"])
        assert rest < r["industries"]["31-33"][k]["gross"] < part


def test_rival_and_review_can_reverse_the_quote(data):
    q = results(data)["quotes"]
    assert 100 * (1 - 0.15) < q["us_full"] < 100 * (1 - 0.10)
    assert round(q["us_half_with_review"], 2) == 104.63
    assert q["us_full"] == pytest.approx(100 * (1 - q["china_cut_for_tie"]))
    assert round(100 * q["china_cut_for_tie"], 2) == 14.16


def test_cps_reconciles_hours_earnings_and_bands(data):
    r = results(data)
    us = r["cps"]
    assert (us["n"], us["known"], us["allocated"], us["top"]) == (125755, 119838, 43266, 6704)
    assert (us["workers"], us["hours"]) == (144567344, 5329075948)
    assert sum(line[0] for line in data["cps"]["bands"].values()) == us["n"]
    assert sum(row["share_of_wide_pay"] for row in us["bands"].values()) == pytest.approx(1)
    assert round(us["bands"]["2500"]["wide_workers"] * 100, 2) == 79.74
    for key in ("core", "wide"):
        assert us[key]["pay"] == pytest.approx(r["compare"]["all"]["US"][key], abs=1e-9)
    assert [round(v * 100, 2) for v in us["wide"]["half"]] == [25.05, 32.07, 39.09]
    assert round(us["trimmed"]["pay"] * 100, 2) == 32.35


def test_fixed_width_selection_and_changed_topcode():
    row = bytearray(b" " * 1000)
    values = {
        16: "01",
        18: "2023",
        63: " 8",
        122: "36",
        180: " 1",
        218: "-4",
        432: " 4",
        476: "17",
        498: " 1",
        527: "  350000",
        535: "1",
        603: "   4990000",
        639: " 0",
        856: "7270",
    }
    for i, v in values.items():
        row[i - 1 : i - 1 + len(v)] = v.encode()
    assert list(responses([row], 1)) == [(43, 7270, 4990000, 350000, -4, 0, 1, True)]
    with pytest.raises(ValueError, match="month"):
        list(responses([row], 2))
    row[121:123] = b"15"
    assert list(responses([row], 1)) == []


def test_hours_extrema_against_every_small_assignment():
    # Six one-hour tasks in three occupations. Enumerate ties and unequal pay.
    for rates in product((0, 1, 4), repeat=3):
        wages = [x for x, n in zip(rates, (1, 2, 3), strict=True) for _ in range(n)]
        cells = [(n, n * w) for n, w in enumerate(rates, 1)]
        for count in range(7):
            all_pay = [sum(p) for p in combinations(wages, count)]
            assert extreme(cells, count / 6, False) == pytest.approx(min(all_pay))
            assert extreme(cells, count / 6, True) == pytest.approx(max(all_pay))
    with pytest.raises(ValueError):
        extreme([], 0.5, True)


def test_service_demand_adds_up_and_review_can_bind(data):
    for p, h, v, s in product((0, 0.2, 1), (0, 0.4, 1), (0, 0.1, 1), (0, 0.5, 1)):
        x = substitute(p, h, v, s)
        paid = p * (PRICE + v) * x["service"] + (1 - p) * x["other"]
        assert x["cost"] == pytest.approx(paid)
        if s == 0:
            assert x["human"] == pytest.approx(1 - h + h * v)
        if x["human"]:
            assert x["volume_for_old_hours"] * x["human"] == pytest.approx(1)
    ces = results(data)["ces"]["wide"]
    base = ces["0.1/0"]
    assert base["human"] * 1.5 > 1 and base["cost"] < 1
    assert ces["0.1/0.5"]["human"] * 1.5 < 1
    assert ces["0/1"]["service"] > 100


def test_no_empty_run_or_missing_industry(data):
    data["cps"]["months"][0] = 0
    with pytest.raises(ValueError, match="Incomplete"):
        results(data)
    del data["oews"]["54"]
    with pytest.raises(ValueError, match="coverage"):
        results(data)


def test_release_and_private_paths():
    folder, files = inventory()
    assert len(files) == len({v["sha256"] for v in files.values()}) == 19
    paths = [f".local/{folder}/{name}" for name in files]
    ignored = subprocess.run(
        ["git", "check-ignore", *paths],
        cwd=HERE.parents[1],
        text=True,
        capture_output=True,
        check=True,
    )
    assert ignored.stdout.splitlines() == paths
