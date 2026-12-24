"""Check the China match, its counterexamples and the archive guards."""

import json
import zipfile
from copy import deepcopy
from datetime import date

import pytest
from dd_china import (
    HERE,
    between,
    extra_racks,
    is_large,
    matched,
    pack,
    plain,
    power,
    read,
    results,
    same,
    screen,
    validate,
    weighted,
)

DOC = read(HERE / "china.json")
SAVED = read(HERE / "china-results.json")


@pytest.fixture
def doc():
    return deepcopy(DOC)


def test_saved_results_recompute():
    assert results(DOC) == SAVED["results"]


def test_city_table_reproduces_the_published_averages():
    # The plan prints 61.8% for the province and 63.3% for the Pearl River Delta.
    assert abs(float(weighted(DOC["cities_2019"])) - 61.8) < 0.1
    assert SAVED["results"]["city_table"]["delta"] == "63.37"
    # It prints 55.1% elsewhere. The table gives 54.56%, so that figure stays unreconciled.
    assert abs(float(SAVED["results"]["city_table"]["elsewhere"]) - 55.1) > 0.5


@pytest.mark.parametrize(
    ("decision", "reading", "ok"),
    [
        ("2026-07-10", "2019-12-31", False),
        ("2023-03-10", "2020-12-31", False),
        ("2021-12-31", "2020-12-31", True),
        ("2020-11-24", "2020-12-31", False),
    ],
)
def test_occupancy_must_be_recent_and_come_first(decision, reading, ok):
    assert matched(decision, reading) is ok


def test_threshold_edges():
    row = {"racks": 200, "occupancy_percent": "49.5"}
    assert extra_racks(row, 50) == 1
    assert extra_racks({**row, "occupancy_percent": "50"}, 50) == 0
    assert is_large({"racks": 3000}) and not is_large({"racks": 2999})
    assert not is_large({"racks": None})


def test_period_includes_both_ends():
    rows = [{"date": d} for d in ("2021-04-24", "2021-04-25", "2022-12-31", "2023-01-01")]
    assert len(between(rows, date(2021, 4, 25), date(2022, 12, 31))) == 2


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d["decisions"].append(deepcopy(d["decisions"][-1])),
        lambda d: d["decisions"][-1].update(date="2027-01-01"),
        lambda d: d["decisions"][0].update(city="Fuzhou"),
        lambda d: d["decisions"][5].update(kind="refusal"),
        lambda d: d["decisions"][5].update(racks=None),
        lambda d: d["decisions"][-1]["cabinets"].pop(),
        lambda d: d["cities_2019"].pop(),
        lambda d: d["enforcement"][4].update(observed=24000),
        lambda d: d["enforcement"][1].update(later_decision=1),
        lambda d: d["watch"].append({"decision": 1, "expected": "2027-01"}),
    ],
)
def test_broken_records_fail(doc, change):
    change(doc)
    with pytest.raises(ValueError):
        validate(doc)


def test_a_current_city_reading_would_change_the_match(doc):
    row = next(r for r in doc["decisions"] if r["city"] == "Shantou")
    assert not matched(row["date"], "2019-12-31")
    assert matched(row["date"], "2026-06-30")


def test_screen_reads_the_page_and_skips_scripts():
    pages = {
        "1.html": "<p>数据</p><p>中心</p>",
        "2.html": "<script>数据中心</script><p>纸业</p>",
    }
    assert screen(pages, "数据中心") == {1}
    assert plain("<p>标准 机架</p>") == "标准机架"


def test_changed_archive_fails(tmp_path):
    path = tmp_path / "a.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("1.html", json.dumps({}))
    with pytest.raises(ValueError, match="Changed input"):
        pack(tmp_path, "a.zip", {"bytes": path.stat().st_size, "sha256": "0" * 64})


def test_title_match_ignores_brackets_and_keeps_phase_numbers():
    assert same("项目（一期） 审查意见") == same("项目(一期)审查意见")
    assert same("项目（一期）审查意见") != same("项目（二期）审查意见")


def test_one_more_25_kw_cabinet_reaches_the_size_limit():
    row = next(r for r in DOC["decisions"] if r["racks"] == 2990)
    assert not is_large(row)
    more = [[n + (kw == "25"), kw] for n, kw in row["cabinets"]]
    assert power(more) == 7500 == 3000 * 2.5


def test_physical_and_standard_racks_can_disagree():
    row = next(r for r in DOC["decisions"] if r["name"] == "Unicom Tongle")
    assert sum(n for n, _ in row["cabinets"]) == 1104
    assert is_large(row)


def test_energy_and_rating_are_different_periods():
    data = deepcopy(DOC)
    figures = results(data)["enforcement"]
    assert figures["shenyu_2022_kwh"] == 155_830_000
    assert figures["shenyu_2022_mean_kw"] == 17_789
    assert figures["shenyu_2023_rated_kw"] == 16_415
    next(x for x in data["enforcement"] if x["source"] == "case-shenzhen")["electricity_year"] = (
        2023
    )
    with pytest.raises(ValueError, match="Shenyu"):
        results(data)
