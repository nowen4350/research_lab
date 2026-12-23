import json
import math

import pytest
import roomba_lifetimes as study


@pytest.fixture(scope="module")
def record():
    return json.loads(study.RECORD.read_text())


def test_ledgers_reconcile_except_one(record):
    out = {x["source"]: study.reconcile(x) for x in record["ledgers"]}
    assert len(out) == 7 and sum(x["rows"] for x in out.values()) == 172
    assert {k: v["residual_g"] for k, v in out.items()} == {
        "roomba-800": 0,
        "roomba-980": 0,
        "rvc-y1": 0.4,
        "rvd-y1": -3.6,
        "rca-y1": -221.6,
        "rcg-y1": 1.7,
        "rcc-y2": -0.78,
    }
    for ledger in out.values():
        assert sum(ledger["grams"].values()) == pytest.approx(ledger["itemized_g"])
    assert out["roomba-980"]["grams"]["battery"] == 641
    with pytest.raises(ValueError):
        study.reconcile({"dated": "", "declared_g": 1, "rows": []})
    with pytest.raises(ValueError):
        study.reconcile({"dated": "", "declared_g": 1, "rows": [["a", "b", 0, "c", 1]]})


def test_exact_limits():
    # No events in n: upper limit 1 - tail**(1/n). Symmetry covers the lower limit.
    assert study.exact(0, 9) == (0, pytest.approx(1 - 0.025 ** (1 / 9)))
    assert study.exact(9, 9) == (pytest.approx(0.025 ** (1 / 9)), 1)
    cases = 0
    for n in (1, 9, 30):
        for k in range(n + 1):
            low, high = study.exact(k, n)
            mirror = study.exact(n - k, n)
            assert low <= k / n <= high
            assert (low, high) == (pytest.approx(1 - mirror[1]), pytest.approx(1 - mirror[0]))
            cases += 1
    assert cases == 43
    with pytest.raises(ValueError):
        study.exact(2, 1)


def test_cohorts_keep_missing_status_open(record):
    swiss, atlanta = (study.cohort_bounds(x) for x in record["cohorts"])
    assert swiss["share_pct"] == [22.22, 33.33]
    assert swiss["interval_pct"] == [2.81, 70.07]
    assert atlanta["share_pct"] == [3.33, 100] and "interval_pct" not in atlanta
    assert atlanta["lower_limit_pct"] == 0.17


def test_survival_by_hand():
    rows = [(0, 2, True), (0, 3, False), (0, 4, True), (3, 5, True)]
    # Late entrant is absent at 2, present at 4. Censored robot leaves the risk set after 3.
    assert study.survival(rows) == [(2, pytest.approx(2 / 3)), (4, pytest.approx(1 / 3)), (5, 0)]
    assert study.median_life(rows) == 4
    assert study.median_life([(0, 1, False), (0, 1, False)]) is None
    for bad in ([], [(2, 2, True)], [(-1, 2, True)]):
        with pytest.raises(ValueError):
            study.survival(bad)


def test_ignoring_late_entry_overstates_survival():
    rows = [(0, 1, True), (0, 5, True), (4, 6, True), (4, 7, True)]
    pretend_new = [(0, leave, retired) for _, leave, retired in rows]
    assert study.survival(rows)[0][1] == 0.5
    assert study.survival(pretend_new)[0][1] == 0.75


def test_illustration_shows_what_follow_up_buys():
    assert study.illustrate(30, 0.5)["median_seen_pct"] == 0
    late = study.illustrate(200, 8)
    assert late["median_seen_pct"] == 100
    low, high = late["middle_90pct_years"]
    assert 4 < low < 5 < high < 6
    assert study.seen_median(0) == 5.0
    assert study.seen_median(0) > study.seen_median(0.15) > study.seen_median(0.3)


def test_repair_summary():
    def visit(robot, status, age, source="A", problem="akku"):
        return (robot, robot, source, status, age, problem == "akku", problem)

    rows = [visit(True, "End of life", a) for a in range(1, 7)]
    rows += [visit(True, "Fixed", None, "B", None), visit(True, "Unknown", 9)]
    rows += [visit(False, "End of life", a) for a in range(1, 7)]
    rows += [visit(False, "Fixed", None)] * 6
    out = study.repair_summary(rows)
    assert out["robots"]["records"] == 8 and out["robots"]["known_outcome"] == 7
    assert out["same_source"] == {
        "robots": 6,
        "end_of_life": 6,
        "expected_at_other_vacuum_rates": 3.0,
    }
    assert out["robot_end_of_life_by_age"] == {
        "under 4": [3, 3],
        "4 to 6": [3, 3],
        "7 and over": [0, 0],
    }
    assert out["battery_mentioned"] == [7, 7]
    ages = study.age_summary(range(1, 101))
    assert ages["median"] == 50.5 and ages["median_95pct"] == [40, 61]
    assert math.isclose(study.cdf(2, 2, 0.5), 1)


def test_repair_query(tmp_path):
    duckdb = pytest.importorskip("duckdb")
    path = tmp_path / "r.csv"
    path.write_text(
        "data_provider,country,partner_product_category,product_category,brand,"
        "product_age,repair_status,problem\n"
        'X,DEU,Saugroboter,Vacuum,Unknown,5,Fixed,"Akku, defekt"\n'
        "X,DEU,Vacuum,Vacuum,iRobot,,End of life,\n"
        "X,DEU,Vacuum,Vacuum,Miele,x,Fixed,cord\n"
        "X,FRA,robot cuisine,Food processor,Kenwood,3,Fixed,\n"
    )
    db = duckdb.connect()
    db.execute((study.HERE / "robot-repairs.sql").read_text(), [str(path)])
    got = db.execute("SELECT robot, irobot, age, battery_text FROM visits").fetchall()
    assert got == [(True, False, 5, True), (True, True, None, False), (False, False, None, False)]
    with pytest.raises(ValueError, match="Changed"):
        study.repairs(path, "0")
