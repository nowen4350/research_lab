"""Check reconstruction and the interpretation of a quarter end independently."""

from copy import deepcopy
from datetime import date, timedelta
from fractions import Fraction as F
from itertools import combinations_with_replacement, product

import pytest
from bounds import ALL, window
from frame import HERE, load, read
from quarter_tables import table
from remedy_checks import analyze, incremental, need, reconcile, rework
from remedy_score import run

HEAD = """Recall Quarterly Report 24V-001
Owner Notification Beginning Date : JAN 15, 2024
Report # Submission Date Report Quarter Recall Population \
Total Remedied Total Unreachable Total Removed
1 APR 12, 2024 2024-1 1,234 890 11 5
This Document Last Updated : APR 30, 2024"""


def test_both_file_layouts_and_bad_rows():
    old = table(HEAD, "24V001")
    new = table(
        HEAD.replace("24V-001", "24V001")
        .replace("Date Report Quarter", "Date Update Date Report Quarter")
        .replace("2024 2024-1", "2024 Apr 14, 2024 2024-1"),
        "24V001",
    )
    expected = dict(
        number=1,
        end="2024-03-31",
        filed="2024-04-12",
        updated=None,
        population=1234,
        done=890,
        unreachable=11,
        removed=5,
    )
    assert old["rows"] == [expected]
    assert new["rows"] == [dict(expected, updated="2024-04-14")]
    for before, after in [
        ("24V-001", "24V-123"),
        ("890", "8,90"),
        ("1 APR", "2 APR"),
        ("Total Removed", "Missing"),
        ("890", ""),
    ]:
        with pytest.raises(ValueError):
            table(HEAD.replace(before, after), "24V001")


def test_exhaustive_date_windows():
    # Two ordered publication windows [0,1] and [2,3]. Compare every feasible
    # nondecreasing integer trajectory against the interval calculation.
    days = [(date(2024, 1, 1) + timedelta(days=t)).isoformat() for t in range(4)]
    count = 0
    for n in range(1, 6):
        paths = list(combinations_with_replacement(range(n + 1), 4))
        c = dict(population=n, received=days[0])
        for x, y in combinations_with_replacement(range(n + 1), 2):
            feasible = [p for p in paths if x in p[:2] and y in p[2:]]
            rows = [
                dict(filed=days[t], end=days[t + 1], done=k, population=n)
                for t, k in [(0, x), (2, y)]
            ]
            for day in range(4):
                (lo, hi), _ = window(c, rows, day)
                assert {z for z in range(n + 1) if lo <= F(z, n) <= hi} == {
                    p[day] for p in feasible
                }
                count += 1
    assert count == 220


def test_distinct_units_when_the_second_visit_overlaps():
    # States indicate whether each unit was closed and whether it requires
    # a second visit (0 no, 1 outstanding, 2 successfully checked).
    counts = {}
    trials = 0
    for n in range(7):
        for units in product(range(6), repeat=n):
            closed = {i for i, t in enumerate(units) if t >= 3}
            affected = {i for i, t in enumerate(units) if t % 3}
            fixed = {i for i, t in enumerate(units) if t % 3 == 2}
            key = (n, len(closed), len(affected), len(fixed))
            counts.setdefault(key, set()).add(len((closed - affected) | fixed))
            trials += 1
    assert trials == 55987
    for key, found in counts.items():
        lo, hi = rework(*key)
        assert found == set(range(lo, hi + 1))


def test_missing_observation_thresholds():
    cases = 0
    for n, m in product(range(1, 6), repeat=2):
        for x, y in combinations_with_replacement(range(n + 1), 2):
            for a, b in combinations_with_replacement(range(m + 1), 2):
                d = need((F(x, n), F(y, n)), (F(a, m), F(b, m)), n, m)
                for k in range(m + 1):
                    assert (k <= d["right_highest_clear"]) == (10 * (x * m - k * n) > n * m)
                    assert (k >= d["right_lowest_fail"]) == (10 * (y * m - k * n) <= n * m)
                for k in range(n + 1):
                    assert (k >= d["left_lowest_clear"]) == (10 * (k * m - b * n) > n * m)
                    assert (k <= d["left_highest_fail"]) == (10 * (k * m - a * n) <= n * m)
                cases += 1
    assert cases == 3025


def test_selection_with_revision_and_no_imputation():
    sample, lock = load()
    archive = read(HERE / "reports.json")
    result = run(sample, lock, archive)
    assert result == read(HERE / "pdf-results.json")
    assert result["summary"]["receipt"] == dict(result="open", clears=3, open=3, fails=0)
    for key in result["audit"]["missing"]:
        r = result["intervals"][key]
        assert (F(r["low"]), F(r["high"])) == ALL and r["support"] == "missing"
    altered = deepcopy(archive)
    altered["24v456-q8243"]["rows"][0]["done"] -= 1
    changed = run(sample, lock, altered)
    assert changed["audit"]["changes"][0][:2] == ["24V456", "2024-12-31"]
    assert changed["pairs"] == result["pairs"]
    partial = dict(archive)
    partial.pop("24v456-q8243")
    with pytest.raises(ValueError):
        run(sample, lock, partial)


def test_repeated_pairs_and_rework():
    details = analyze()
    assert details == read(HERE / "diagnostics.json")
    assert details["means"]["receipt"]["one_per_maker_low"] > 15
    assert details["means"]["notice"]["mean_low"] > 10
    assert details["rework"]["2024-03-31"]["units"] == [9923, 11574]


def test_new_completions_do_not_require_a_zero_baseline():
    # Every ordered pair of windows on days 1..4, with no day-zero measurement.
    days = [(date(2024, 1, 1) + timedelta(days=t)).isoformat() for t in range(5)]
    count = 0
    for n in range(1, 6):
        paths = list(combinations_with_replacement(range(n + 1), 5))
        c = dict(population=n, received=days[0])
        assert incremental(c, [], ALL) == ALL
        for x, y in combinations_with_replacement(range(n + 1), 2):
            feasible = [p for p in paths if x in p[1:3] and y in p[3:]]
            rows = [
                dict(filed=days[t], end=days[t + 1], done=k, population=n)
                for t, k in [(1, x), (3, y)]
            ]
            for day in range(1, 5):
                span, _ = window(c, rows, day)
                lo, hi = incremental(c, rows, span)
                assert {z for z in range(n + 1) if lo <= F(z, n) <= hi} == {
                    p[day] - p[0] for p in feasible
                }
                count += 1
    assert count == 220
    with pytest.raises(ValueError, match="strictly later"):
        incremental(c, [dict(rows[0], filed=days[0])], ALL)
    with pytest.raises(ValueError, match="stable population"):
        incremental(c, [dict(rows[0], population=7)], ALL)


def test_levels_and_growth_have_different_answers():
    changes = analyze()["after_receipt"]
    assert changes["exclude_prefiled_clear"] == 4
    gaps = changes["growth"]
    assert len(gaps) == 6 and all(v["decision"] == "open" for v in gaps.values())
    assert gaps["24V718/24V456"]["low"] == round(-100 * 6793 / 11688, 4)
    assert gaps["24V623/24V499"]["low"] == round(100 * (1800 / 7745 - 1313 / 7545), 4)


def test_prior_activity_can_disprove_an_increment_claim():
    caps = analyze()["prior_caps"]
    assert caps["end"] == dict(
        pairs=["24V865/24V466", "24V865/24V499"],
        prior=7181,
        remaining=564,
        max_lead_pp=round(56400 / 7745, 4),
        rules_out_ten=True,
    )
    assert caps["late"]["prior"] == 0 and not caps["late"]["rules_out_ten"]
    assert caps["r1_account"]["pairs"] == ["24V827/25V085"]
    assert caps["r1_account"]["max_lead_pp"] == 0 and caps["r1_account"]["rules_out_ten"]


def test_agency_rows_expand_the_same_scored_campaigns():
    sample, lock = load()
    archive = read(HERE / "reports.json")
    official = read(HERE / "agency.json")
    result = run(sample, lock, archive, official)
    assert result == read(HERE / "results.json")
    audit = result["audit"]
    assert (audit["selected_rows"], audit["n_records"], audit["repeated"]) == (143, 233, 90)
    assert not (
        audit["missing"]
        or audit["changes"]
        or audit["population_mismatch"]
        or audit["notice_mismatch"]
    )
    assert {k for k, v in audit["chosen"].items() if not v.endswith("-agency")} == {
        "22V411",
        "24V827",
    }
    assert result["summary"]["receipt"] == dict(result="open", clears=5, open=1, fails=0)
    assert result["summary"]["365"]["clears"] == 6
    repeated = 0
    for doc in archive.values():
        bulk = official["tables"][doc["campaign"].lower() + "-agency"]
        assert doc["notice"] == bulk["notice"]
        entries = {row["number"]: row for row in bulk["rows"]}
        for row in doc["rows"]:
            assert dict(row, updated=None) == entries[row["number"]]
            repeated += 1
    assert repeated == 90


def test_coverage_changes_and_conflicts_are_visible():
    sample, lock = load()
    pdf = read(HERE / "reports.json")
    agency = read(HERE / "agency.json")
    incomplete = deepcopy(agency)
    del incomplete["tables"]["25v387-agency"]
    with pytest.raises(ValueError, match="scored agency coverage"):
        run(sample, lock, pdf, incomplete)
    broken = deepcopy(agency)
    broken["tables"]["24v718-agency"]["rows"][0]["number"] = 2
    with pytest.raises(ValueError, match="agency numbering"):
        run(sample, lock, pdf, broken)
    revised = deepcopy(agency)
    revised["tables"]["24v718-agency"]["rows"][0]["done"] -= 1
    changes = run(sample, lock, pdf, revised)["audit"]["changes"]
    assert changes == [["24V718", "2024-12-31", "24v718-q1671", "24v718-agency", ["done"]]]


def test_every_deadline_against_direct_integer_inequalities():
    # Use the agency rows alone. Two winning PDF versions contain identical series.
    sample, lock = load()
    frame = sample["campaigns"]
    data = read(HERE / "agency.json")["tables"]
    pairs = [(p["left"], p["right"]) for p in lock["pairs"] if p["group"] == "primary"]
    dates = read(HERE / "diagnostics.json")["deadlines"]
    assert dates["receipt"]["clears"] == [[223, 476]]
    assert dates["receipt"]["fails"] == [[102, 133]]
    assert dates["late"]["clears"] == [[252, 476]]
    trials = 0
    for variant in ("receipt", "notice", "late"):
        windows = {}
        for k in {k for pair in pairs for k in pair}:
            origin = date.fromisoformat(frame[k]["notice" if variant == "notice" else "received"])
            windows[k] = []
            for row in data[k.lower() + "-agency"]["rows"]:
                end = (date.fromisoformat(row["end"]) - origin).days
                filed = (date.fromisoformat(row["filed"]) - origin).days
                windows[k].append(
                    (min(end, filed), max(end, filed) if variant == "late" else end, row["done"])
                )
        for d in range(731):
            status = []
            for left, right in pairs:
                n = frame[left]["population"]
                m = frame[right]["population"]
                x = max([v for _, t, v in windows[left] if t <= d], default=0)
                y = min([v for t, _, v in windows[left] if t >= d], default=n)
                p = max([v for _, t, v in windows[right] if t <= d], default=0)
                q = min([v for t, _, v in windows[right] if t >= d], default=m)
                if 10 * (x * m - q * n) > n * m:
                    status.append("clears")
                elif 10 * (y * m - p * n) <= n * m:
                    status.append("fails")
                else:
                    status.append("open")
                trials += 1
            expected = "fails" if "fails" in status else "open" if "open" in status else "clears"
            actual = [k for k, spans in dates[variant].items() for a, b in spans if a <= d <= b]
            assert actual == [expected]
    assert trials == 13158


def test_nested_reconciliation_and_identification():
    result = analyze()["ocean"]
    assert result["min_absent"] == 850 and result["max_count"] == 6699
    assert result["min_population"] == 8728 and result["min_tolerance_bp"] == 1147
    count = 0
    for n in range(1, 11):
        for c, rate, tol in product(range(1, n + 1), [2000, 5000, 8600], [0, 50, 1000]):
            v = reconcile(c, n, rate, tol)
            maximum = max(j for j in range(n + 1) if 10000 * j <= (rate + tol) * n)
            assert n == v["population"]
            assert v["min_absent"] == max(0, c - maximum)
            d = v["min_population"]
            assert (d - 1) * (rate + tol) < c * 10000 <= d * (rate + tol)
            t = v["min_tolerance_bp"]
            assert 10000 * c <= (rate + t) * n
            assert t == 0 or 10000 * c > (rate + t - 1) * n
            count += 1
    assert count == 495
    with pytest.raises(ValueError):
        reconcile(3, 2, 8600, 50)
