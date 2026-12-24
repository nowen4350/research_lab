from itertools import combinations, product

import pytest
from ct_sources import HERE, read
from pumps import SOURCES, dated_total, part_numbers, quarter_rows, verify


def test_dates_not_downstream_claim_dates():
    ids = ["toy-amend", "honda-orig", "subaru-1"]
    assert dated_total(SOURCES, ids, "2021-08-24") == 2315320
    assert dated_total(SOURCES, ids, "2021-08-25") == 2326262
    for inputs in [ids + ["honda"], ["yaris"]]:
        with pytest.raises(ValueError):
            dated_total(SOURCES, inputs, "2021-08-01")


def test_reject_double_count():
    v = read(HERE / "pumps.json")
    verify(v)
    v["series"][-1]["as_dated"] += 3572
    with pytest.raises(ValueError):
        verify(v)


def test_quarter_and_part_extraction():
    line = "1 OCT 25, 2022 2022-3 3,000 1,500 0 15"
    text = "1 JAN 25, 2024 2023-1 to 2023-4 3,000 2,000 0 16\n" + line
    assert quarter_rows(text) == {"2022-3": (1, 3000, 1500)}
    with pytest.raises(ValueError):
        quarter_rows(text + "\n" + line)
    with pytest.raises(ValueError):
        quarter_rows("summary only")
    assert part_numbers("Component Part Number : A, B, C (2WD)\nComponent Part Number : A") == {
        "A",
        "B",
        "C",
    }


def subsets(seq):
    for n in range(len(seq) + 1):
        yield from map(set, combinations(seq, n))


def test_replan_after_a_group_and_individual_losses():
    stock = range(3)
    count = 0
    # Physical enumeration versus the theorem for every pair of compatibility sets.
    for a, b, group in product(list(subsets(stock)), repeat=3):
        for k in range(4):
            can = all(
                any(x != y for x in a - group - other for y in b - group - other)
                for other in subsets(stock)
                if len(other) <= k
            )
            slack = min(len(a - group) - 1, len(b - group) - 1, len((a | b) - group) - 2)
            assert can == (slack >= k)
            count += 1
    assert count == 2048
