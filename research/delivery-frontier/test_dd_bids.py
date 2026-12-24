"""Adversarial checks on the two utility purchase records."""

from itertools import product

import pytest
from dd_bids import HERE, bounded, dates, offers, quantity, read, verify


def test_totals_and_boundaries():
    data = read(HERE / "bids.json")
    verify(data)
    rows = data["PWC2223024"]
    for k, days in (("JST", 196), ("WESCO", 329), ("WEG", 658)):
        cells = rows[k]["cells"]
        assert bounded(cells, days)["end"] == [13, 42, 19800]
        assert bounded(cells, days - 1)["end"] != [13, 42, 19800]


def test_endpoints_attainable():
    cells = read(HERE / "bids.json")["PWC2223024"]["WEG"]["cells"]
    for d in (594, 595, 608, 609, 644, 657, 658):
        samples = [
            quantity([g for g, last in zip(cells, choices, strict=True) if g[last] <= d])
            for choices in product(("start", "end"), repeat=len(cells))
        ]
        result = bounded(cells, d)
        for i in range(3):
            assert min(s[i] for s in samples) == result["end"][i]
            assert max(s[i] for s in samples) == result["start"][i]


def test_prices_and_mixed_units():
    text = "2.00$ 2 4.00$ 3-5 weeks 8.00$ 1 8.00$ 22 days"
    specs = [("a", 650, 2), ("b", 10000, 1)]
    cells = offers(text, specs, 1200)["cells"]
    assert [g["large"] for g in cells] == [False, True]
    assert bounded(cells, 22) == {"start": [2, 3, 11300], "end": [1, 1, 10000]}
    assert offers(text.replace("2.00", "2.10"), specs, 1200)["extension_delta"] == 20
    for bad in ("", text + " ?", text.replace(" 2 ", " 1 "), text.replace("4.00", "4.01")):
        with pytest.raises(ValueError):
            offers(bad, specs, 1200)


@pytest.mark.parametrize("bad", ["missing", "reprice", "units", "late", "date", "quantity", "pair"])
def test_false_comparisons(bad):
    data = read(HERE / "bids.json")
    bids = data["PWC2223024"]
    jax = data["1411934848"]
    if bad == "missing":
        del bids["UTB"]
    if bad == "reprice":
        bids["WEG"]["cells"][0]["cents"] += 1
    if bad == "units":
        bids["JST"]["cells"][1]["units"] -= 1
    if bad == "late":
        bids["UTB"]["cells"][-1]["end"] = 161
    if bad == "date":
        jax["selected_weeks"][0] = 22
    if bad == "quantity":
        jax["units"] = 1
    if bad == "pair":
        jax["selected_cents"] = jax["opening_cents"]
    with pytest.raises(ValueError):
        verify(data)


def test_two_different_comparisons():
    required_early, required_late, planned_early, planned_late = dates(
        read(HERE / "bids.json")["1411934848"]
    )
    assert required_late > required_early > 0
    assert planned_early < 0 < planned_late
