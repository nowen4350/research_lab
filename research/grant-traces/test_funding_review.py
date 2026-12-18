"""Check the selection rule independently of the later outcome file."""

import hashlib
from fractions import Fraction

import funding_review as review
import pytest


def key(n, code="AA"):
    return f"R01{code}{n:06}"


def test_boundaries_and_unseen_groups():
    assert review.group(key(0), 24_999_999) == ("AA", 0)
    assert review.group(key(0), 25_000_000) == ("AA", 1)
    assert review.group(key(0), 49_999_999) == ("AA", 1)
    assert review.group(key(0), 50_000_000) == ("AA", 2)
    with pytest.raises(ValueError, match="core"):
        review.group("R01AA", 0)
    training = {key(1): 100, key(2): 30_000_000}
    candidates = {key(i, "BB"): 500 for i in range(120)}
    candidates[key(3)] = 100
    out = review.forecast(training, {key(1)}, candidates)
    p = {k: Fraction(a, b) for k, _, a, b in out["forecasts"]}
    assert p[key(3)] == Fraction(11, 21)
    assert p[key(1, "BB")] == Fraction(1, 2)
    assert out["grouped"][0] == key(3)
    assert key(3) not in out["largest"]


def test_equal_draws_use_only_the_declared_tie_breaker():
    train = {key(i): i for i in range(10)}
    eligible = {key(i): 0 for i in reversed(range(125))}
    expected = sorted(eligible, key=lambda k: hashlib.sha256(k.encode()).digest())[:100]
    one = review.forecast(train, {key(3)}, eligible)
    two = review.forecast(train, {key(3)}, dict(reversed(eligible.items())))
    assert one["largest"] == one["grouped"] == expected
    assert review.canonical(one) == review.canonical(two)
    with pytest.raises(ValueError, match="insufficient"):
        review.forecast(train, {}, dict(list(eligible.items())[:99]))
    with pytest.raises(ValueError, match="training"):
        review.forecast(train, {key(34)}, eligible)


def test_two_year_screen_cannot_change_when_later_links_change():
    with review.catalog.connect() as db:
        db.execute("""
            CREATE TABLE cohort AS SELECT * FROM (VALUES
              ('A',1),('B',10),('C',20),('D',0)
            ) t(project,net);
            CREATE TABLE pairs AS SELECT * FROM (VALUES ('A',1),('B',2),('C',3)) p(project,pmid);
            CREATE TABLE paper_years AS SELECT * FROM (VALUES
              (1,2021),(2,2019),(3,2022)
            ) t(pmid,pub_year);
        """)
        assert review.missing(db, 2019, 5) == {"B": 1000, "D": 0}
        earlier = review.missing(db, 2019, 2)
        assert earlier == {"B": 1000, "C": 2000, "D": 0}
        db.execute("UPDATE paper_years SET pub_year = NULL WHERE pub_year > 2021")
        assert review.missing(db, 2019, 2) == earlier
        assert review.missing(db, 2019, 5) == earlier
