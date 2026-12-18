from fractions import Fraction as F

import duckdb
import pytest
from ratios import audit, compatible, review_sql


def test_review_threshold_is_inclusive_and_allows_a_category_to_surface():
    with duckdb.connect() as db:
        db.execute("""
            CREATE TABLE articles AS SELECT * FROM (VALUES
                (1, 2019, 'direct', '1/2 (45%), 1/2 (45.1%) and 1/2 (45.000%).'),
                (2, 2026, 'broader', 'ECOG 0/1 (63.4%).')
            ) AS t(pmid, year, scope, abstract)
        """)
        rows = db.sql(review_sql()).fetchall()
        assert [r[0] for r in rows] == [2, 1, 1]
        assert {r[6] for r in rows if r[0] == 1} == {1, 1000}


def test_asymmetric_reconstruction_and_printed_precision():
    assert audit() == 8
    assert compatible(1, 8, "12")["fits"] and compatible(1, 8, "13")["fits"]
    assert not compatible(1, 8, "12.0")["fits"]
    assert compatible(69, 85, "72.6")["denominators_at_fixed_numerator"] == [95, 95]
    assert compatible(30, 146, "34")["numerators_at_fixed_denominator"] == [49, 50]
    assert compatible(37, 54, "84.6")["denominators_at_fixed_numerator"] == []
    assert compatible(37, 54, "84.6")["numerators_at_fixed_denominator"] == []
    assert compatible(0, 7, "0")["denominators_at_fixed_numerator"] == [1, None]
    for args in [(0, 0, "1"), (2, 1, "100"), (1, 2, "101"), (1, 2, "1e2")]:
        with pytest.raises(ValueError):
            compatible(*args)


def test_ranges_against_all_small_substitutions():
    def contains(interval, n):
        return bool(interval) and interval[0] <= n and (interval[1] is None or n <= interval[1])

    for text in ["0", "0.0", "0.5", "12", "12.0", "50", "99.9", "100"]:
        tolerance = F(1, 20) if "." in text else F(1, 2)
        for d in range(1, 13):
            for n in range(d + 1):
                result = compatible(n, d, text)
                for replacement in range(d + 1):
                    expected = abs(F(100 * replacement, d) - F(text)) <= tolerance
                    assert (
                        contains(result["numerators_at_fixed_denominator"], replacement) == expected
                    )
                for den in range(max(1, n), 22):
                    expected = abs(F(100 * n, den) - F(text)) <= tolerance
                    assert contains(result["denominators_at_fixed_numerator"], den) == expected
