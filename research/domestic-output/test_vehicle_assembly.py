import json
from collections import Counter
from itertools import combinations_with_replacement, product

import pytest
from vehicle_assembly import HERE, fits, labels, recall, segment


def test_same_filing_reordered_with_duplicate_and_mixed_origins():
    first = "Hyundai Motor\nCompany Genesis Example MPV 10% 75% K US K US\n"
    second = "Hyundai Motor\nCompany Hyundai Other PC 52% 33% K 15% M K K K\n"
    result = labels(2 * first + second, second + 2 * first)
    assert result["all_rows"] == 3
    assert result["us_assembly_by_motor_transmission"] == {"K/US": 2}
    assert result["us_assembly_below_half_us_canada_value"] == 2
    with pytest.raises(ValueError):
        labels(first, first * 2)
    for invalid in ("", "Hyundai Motor", first.replace("K US K US", "K US K US K")):
        with pytest.raises(ValueError):
            labels(invalid, invalid)


def test_recall_population_is_broader_than_the_pair():
    table = (
        "NHTSA Recall No.: 26V047\nTotal number of potentially involved: 11\n"
        "Vehicle 1: 2026-2026 HYUNDAI SANTA FE\nNumber of potentially involved: 2\nAlabama\n"
        "Vehicle 2: 2026-2026 HYUNDAI SANTA FE HYBRID\nNumber of potentially involved: 4\nAlabama\n"
        "Vehicle 3: OTHER\nNumber of potentially involved: 5\n"
    )
    assert recall(table) == {"campaign": 11, "groups": 3, "standard": 2, "hybrid": 4}
    for old, new in (("11", "6"), ("Alabama", "Unknown"), (" HYBRID", "")):
        with pytest.raises(ValueError):
            recall(table.replace(old, new))


def test_period_region_and_balance():
    table = "shipments, which are in kt (1,000 metric tonnes)\n" + "".join(
        f"Selected Operating Results Six Months Ended September 30, {year} North America Europe "
        "Asia\nNet sales | $ | 1,201 | 42\nTotal rolled products | 50 | 16\n"
        "Non-rolled products | 3 | 4\nTotal shipments | 53 | 20\n"
        for year in (2026, 2025)
    )
    assert segment(table)["2025"]["sales_millions"] == 1201
    for old, new in (("53", "52"), ("2025", "2026"), ("North America", "Asia"), ("kt", "kg")):
        with pytest.raises(ValueError):
            segment(table.replace(old, new))


def test_reported_aggregates():
    data = json.loads((HERE / "assembly.json").read_text())
    rows = data["hyundai_motor_company_my2026"]
    assert rows["all_rows"] == 30
    assert sum(rows["us_assembly_by_motor_transmission"].values()) == rows["us_assembly"] == 8
    assert rows["us_assembly_below_half_us_canada_value"] == 4
    vehicles = data["recall_26v047_potentially_involved"]
    assert vehicles["campaign"] == 41651 and vehicles["groups"] == 12
    assert vehicles["standard"] + vehicles["hybrid"] == 5704
    years = data["novelis_north_america_six_months_to_september_30"]
    old, new = years["2025"], years["2026"]
    assert round(100 * (new["sales_millions"] / old["sales_millions"] - 1), 1) == 33.0
    assert [new[k] - old[k] for k in ("total_kt", "rolled_kt", "other_kt")] == [4, -11, 15]


def test_assembly_theorems():
    for n in range(4):
        for arrival in ((0, 1), (1, 1)):
            result = fits((1, 1), (0, 1), arrival, (0, 0), (n, n))
            assert result == (n >= 2 - arrival[0])
    for pool in ((), (0,), (2, 1), (-1, 2), (0.5, 1)):
        with pytest.raises(ValueError):
            fits((1, 1), (0, 1), (0, 1), (0, 0), pool)


def possible(a, b, own_a, own_b, pool):
    """Spend actual parts as orders come due, keeping all feasible inventories."""
    previous = (0, 0, 0, 0, 0)
    stocks = {(0, 0, 0)}
    for today in zip(a, b, own_a, own_b, pool, strict=True):
        da, db, sa, sb, shared = (x - y for x, y in zip(today, previous, strict=True))
        stocks = {
            (la + sa - x, lb + sb - y, spare + shared - (da - x) - (db - y))
            for la, lb, spare in stocks
            for x in range(min(da, la + sa) + 1)
            for y in range(min(db, lb + sb) + 1)
            if (da - x) + (db - y) <= spare + shared
        }
        previous = today
    return bool(stocks)


def census():
    paths = list(combinations_with_replacement(range(3), 2))
    counts = Counter()
    for a, b, sa, sb, pool in product(paths, repeat=5):
        ok = possible(a, b, sa, sb, pool)
        assert fits(a, b, sa, sb, pool) == ok
        by_date = [max(a[i] - sa[i], 0) + max(b[i] - sb[i], 0) <= pool[i] for i in range(2)]
        counts["cases"] += 1
        counts["feasible"] += ok
        counts["endpoint"] += by_date[-1]
        counts["each_date"] += all(by_date)
    return counts


def test_all_two_date_calendars():
    assert census() == {"cases": 7776, "feasible": 4569, "endpoint": 6392, "each_date": 4643}
