from fractions import Fraction as F
from itertools import product

import pytest
from collective import HERE, outcome, read, regional, regional_bound, report, work


def test_two_sources_and_missing_records():
    saved = read(HERE / "collective.json")
    assert report(saved["evidence"]) == saved
    old, war, late = saved["periods"]
    assert [r["starts"] for r in (old, war, late)] == [20150, 31900, 96256]
    assert [r["deaths"] for r in (old, war, late)] == [144, 25, 31]
    need = saved["extra_for_parity_per_start"]
    assert need == 657
    assert late["deaths"] + need - 1 < F(144 * 96256, 20150) <= late["deaths"] + need
    assert (late["deaths"] + 1160 - 1073) * 20150 < 144 * 96256


def test_bls_punctuation_and_coverage():
    rows = [f"{y}___ 1,888 22.3 (4) 344 2.2 8,100 .04" for y in range(1930, 1971)]
    rows[6] = rows[6].replace("1,888", "2 172")
    rows[11] = rows[11].replace("1,888", "4.288")
    parsed = work("\n".join(rows))
    assert parsed[6] == [1936, 2172, 344, 8100]
    assert parsed[11][1] == 4288
    with pytest.raises(ValueError):
        work("\n".join(rows[:-1]))
    with pytest.raises(ValueError):
        work("\n".join(rows + [rows[0]]))
    with pytest.raises(ValueError):
        regional("Depression 22 42 18 62 145 14.4")


def test_compare_to_explicit_terminal_payoffs():
    # Baseline claimant gets b, sponsor gets 0. A forced outcome
    # costs the claimant h and pays the sponsor b-s before the fee.
    for b, h, s, c, k in product(range(1, 6), range(5), range(6), range(5), range(11)):
        p = F(k, 10)
        claimant = (1 - p) * b + p * (-h)
        if claimant <= 0:
            sponsor = b - c
            predicted = ("yield", 0)
        else:
            sponsor = p * (b - s - c) + (1 - p) * (-c)
            predicted = ("resistance", p)
        if sponsor <= 0:
            predicted = ("ordinary", 0)
        branch, prob = outcome(b, h, s, c, p)
        assert (branch, prob) == predicted
        if s < b:
            assert (prob > 0) == (F(c, b - s) < p < F(b, b + h))
        if c:
            assert outcome(b, h, s, c - 1, p)[1] >= prob


def test_opposite_nonviolent_outcomes_and_ties():
    assert outcome(100, 100, 20, 32, F(1, 4)) == ("ordinary", 0)
    assert outcome(100, 100, 20, 8, F(1, 4)) == ("resistance", F(1, 4))
    assert outcome(100, 100, 20, 8, F(3, 4)) == ("yield", 0)
    assert outcome(100, 100, 20, 20, F(1, 4)) == ("ordinary", 0)
    assert outcome(100, 100, 20, 8, F(1, 2)) == ("yield", 0)
    with pytest.raises(ValueError):
        outcome(100, 100, 20, 8, F(5, 4))


def test_exposure_bound_direct_enumeration():
    # Every assignment of five starts to four regions, with early exposure
    # positive. Use rates directly and count zero late exposure as zero.
    def splits(n, start):
        for a, b, c in product(range(start, n + 1), repeat=3):
            d = n - a - b - c
            if d >= start:
                yield a, b, c, d

    before, after = [4, 6, 5, 8], [1, 0, 1, 2]
    bounds = regional_bound(before, after, 5, 5)
    for old, new in product(splits(5, 1), splits(5, 0)):
        for row in bounds:
            q = F(row["threshold"])
            eligible = sum(
                j
                for i, j, x, y in zip(old, new, before, after, strict=True)
                if j and F(y, j) >= q * F(x, i)
            )
            assert eligible <= row["max_starts_at_or_above"]
            assert 5 - eligible >= row["min_starts_below"]
    with pytest.raises(ValueError):
        regional_bound([1, 0, 1, 1], after, 5, 5)
    real = read(HERE / "collective.json")["regional_bound"]
    assert [x["max_starts_at_or_above"] for x in real] == [7800, 15600, 39000]
