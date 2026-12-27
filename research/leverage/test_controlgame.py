"""Check the physical bounds by enumeration and test the decision reversals."""

import json
import subprocess
from fractions import Fraction
from itertools import product

import controlgame as c
import pytest


@pytest.fixture
def inputs():
    return json.loads(c.SAVED.read_bytes())["inputs"]


def test_real_counts_and_release(inputs):
    docs = c.ledger()
    assert len(docs) == len({v["sha256"] for v in docs.values()}) == 24
    assert sum(len(v["checks"]) for v in docs.values()) == 75
    assert sum(v["bytes"] for v in docs.values()) == 99488948
    result = c.results(inputs)
    assert result == json.loads(c.SAVED.read_bytes())["results"]
    assert result["etch_2023"] == {"same_year": [213, 427], "older": [179, 393], "exit_residual": 9}
    assert result["etch_2024"]["same_year"] == [703, 908]
    assert result["post_2022_sales_through_2024"] == [1121, 1335]
    assert result["break_even_growth_pct"] == [17.091, 31.031]
    assert result["two_year_targets_at_pre_rates"] == [1250.61, 1532.99]
    assert result["first_2024_miss"] == 263
    assert result["etch_2025_max_growth_pct"] == 36.56


def test_project_goals_and_dates(inputs):
    published = c.milestones(inputs["project_rmb_m"], c.ledger())
    assert published == {"small volume": 991, "production": 1205}
    row = "用于5-3纳米逻辑芯片制造的ICP刻蚀机1.490.140.61研究阶段研制成功在客户产线上量产"
    assert c.project(row) == ["research", 14, 61]
    with pytest.raises(ValueError, match="project row"):
        c.project(row + row)
    with pytest.raises(ValueError, match="project stage"):
        c.project(row.replace("研究阶段", "未知"))


def test_vintage_sharp_by_all_small_allocations():
    # Each opening or new unit may be sold, kept or removed. A second-year
    # sale from first-year carry counts toward the two-year total only once.
    observed = {}
    for old, new, later in product(range(4), repeat=3):
        for states in product("skr", repeat=old + new):
            stock = [i >= old for i, state in enumerate(states) if state == "k"]
            first = states.count("s")
            same = states[old:].count("s")
            available = stock + [True] * later
            for end in product("skr", repeat=len(available)):
                key = (old, (new, first, len(stock)), (later, end.count("s"), end.count("k")))
                fresh = sum(v for v, state in zip(available, end, strict=True) if state == "s")
                observed.setdefault(key, set()).add(same + fresh)
    assert len(observed) == 7792
    for args, feasible in observed.items():
        lo, hi = c.two_years(*args)
        assert set(range(lo, hi + 1)) == feasible


def test_missing_source_and_scope(inputs):
    with pytest.raises(ValueError, match="inflows"):
        c.vintage(0, 3, 2, 2)
    inputs["amec_fen"]["2025"]["chambers"]["etch"] = [1660, 1240, 1010]
    with pytest.raises(ValueError, match="scope"):
        c.results(inputs)


def test_domestic_sharp_by_all_small_tables():
    for n in range(1, 9):
        for a, b in product(range(n + 1), repeat=2):
            firm = {"revenue": n, "mainland": a, "etch": b}
            possible = [x for x in range(n + 1) if min(a - x, b - x, n - a - b + x) >= 0]
            assert c.domestic(firm, 0) == (min(possible), max(possible))


def test_common_clock_and_geography(inputs):
    result = c.results(inputs)
    rows = result["lam_weeks_china_rest_share"]
    assert rows["2023"] == [52, 4849387, 9467760, 33.87]
    assert rows["2024"][0] == 53
    assert result["lam_china_2023_half_changes_pct"] == [-38.71, 13.84]
    rev = result["relative_revenue"]
    assert rev["post_cagr_pct"] == [27.95, 37.83]
    growth = rev["growth_pct_low_high_weekly_low"]
    assert min(row[2] for row in growth.values()) == 3.63
    assert growth["2025"][1] < growth["2022"][0]
    del inputs["lam_usd_thousands"]["2021-12-26"]
    with pytest.raises(ValueError, match="coverage"):
        c.results(inputs)


def test_geographic_column_and_sum():
    header = (
        "by geographic region: Three Months Ended Six Months Ended "
        "December 25, 2022 December 26, 2021 December 25, 2022 December 26, 2021 "
        "(In thousands) China "
    )
    table = "$ 1,000 $ 2,000 $ 3,000 $ 4,000 " * 7 + "$ 7,000 $ 14,000 $ 21,000 $ 28,000"
    assert c.lam(header + table, False)["2022-12-25"] == [3000, 21000]
    with pytest.raises(ValueError, match="sum"):
        c.lam(header + table.replace("21,000", "21,001"), False)


def test_supplier_and_government_ties():
    def outcome(cost, **kw):
        return c.game(100, 100, cost, 0, **kw)["if_restricted"]

    assert outcome(100)["grant"] == 0
    assert outcome(100)["accelerated"] == 100
    assert outcome(200)["grant"] == 100
    assert outcome(200, loss=10000)["delay"] == 1
    assert outcome(201)["delay"] == 1
    assert outcome(201, tail=1500)["delay"] == 0
    assert outcome(250, tail=1500)["delay"] == 0
    assert outcome(251, tail=1500)["delay"] == 1
    assert c.game(228, 205, 0, 0)["restrict"]
    assert not c.game(0, 0, 300, 1)["restrict"]


@pytest.mark.parametrize(("floor", "critical"), [(80, Fraction(2, 5)), (180, Fraction(1, 15))])
def test_common_software_shock(floor, critical):
    assert c.game(100, 205, floor, critical + Fraction(1, 1000))["restrict"]
    assert not c.game(100, 205, floor, critical)["restrict"]
    assert c.game(100, 205, 300, 0, tail=1500)["restrict"]


def test_selected_panel():
    assert c.selective(Fraction(1, 2), 3) == {
        "visible_share": "3/4",
        "us_true": "5000",
        "us_from_reports": "-2500",
    }
    assert c.selective(Fraction(2, 3), 1)["us_true"] == "0"
    assert c.selective(Fraction(3, 4), Fraction(1, 3)) == {
        "visible_share": "1/2",
        "us_true": "-2500",
        "us_from_reports": "5000",
    }
    assert c.selective(Fraction(1, 2), 3, 1)["us_from_reports"] == "15000"
    with pytest.raises(ValueError, match="selection"):
        c.selective(Fraction(1, 2), 0)


def test_private_set_and_digest(tmp_path):
    root = tmp_path / "controlgame/v1"
    root.mkdir(parents=True)
    docs = c.ledger()
    with pytest.raises(ValueError, match="private file set"):
        c.extract(tmp_path, docs)
    for key in docs:
        (root / key).touch()
    with pytest.raises(ValueError, match="Changed input"):
        c.extract(tmp_path, docs)
    subprocess.run(
        ["git", "check-ignore", "-q", ".local/controlgame/v1/amec23.pdf"],
        check=True,
        cwd=c.HERE.parents[1],
    )
