from fractions import Fraction
from itertools import product

import pytest
from automakers import analyze, cutoff, lock, nissan, read, score


def test_report():
    r = analyze(read(".json")["inputs"], read("-files.json"))
    assert r == read(".json")["results"]
    assert r["observed"]["Honda"] == [915634, 285292]
    assert (
        r["score"]["scale"]["pooled_error_pp"]
        > r["posthoc_same_months"]["pooled_error_pp"]
        > r["score"]["twice_trend"]["pooled_error_pp"]
    )
    assert r["score"]["twice_trend"]["leaders_hit"] == {
        "Nissan": False,
        "Honda": True,
        "Toyota": True,
        "Pool": True,
    }
    assert lock()["observations"]["Toyota"][-1] == [1394004, 1567036]


def test_production_after_sales(tmp_path):
    p = tmp_path / "x.html"
    p.write_text(
        "".join(
            "<tr><td>" + r + "</td></tr>"
            for r in [
                "US 1 0 1 0 1",
                "China 5 0 5 0 5",
                "Global sales",
                "US 3 0 11 0 12",
                "China 4 0 13 0 14",
                "Global production",
            ]
        )
    )
    assert nissan(p) == [[11, 13], [12, 14]]
    p.write_text(p.read_text().replace("Global production", "Dealer sales"))
    with pytest.raises(ValueError):
        nissan(p)


def test_cutoff():
    count = 0
    for a, c, b, d in product(range(6), repeat=4):
        if b >= d:
            continue
        w = cutoff([a, c], [a + b, c + d])
        assert a + w * b == c + w * d
        for x in (Fraction(0), Fraction(1, 2), Fraction(1), w):
            assert (a + x * b < c + x * d) == (x > w)
        count += 1
    assert count == 540
    with pytest.raises(ValueError):
        cutoff([3, 1], [2, 9])


def test_ties_and_pool():
    r = score(
        {"Honda": [1, 1], "Toyota": [3, 5], "Nissan": [11, 4]},
        {"Honda": [1, 2], "Toyota": [2, 2], "Nissan": [11, 4]},
    )
    assert r["leaders_hit"] == {"Honda": False, "Toyota": False, "Nissan": True, "Pool": True}
