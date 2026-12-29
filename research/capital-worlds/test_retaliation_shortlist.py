"""The public option set must be determined before considering enactments."""

import gzip

import pytest
from retaliation_access import footprint, omit_drinks
from retaliation_shortlist import categorize
from retaliation_shortlist_plan import candidates, capture, columns
from retaliation_verify import quick, supplementary


def test_proposal_columns_are_not_body_references():
    opening = "<tr><th>Tariff Item</th></tr>"
    row = '<tr><th scope="row" class="fnt-nrml">0123.45.67</th><td>4567.89.10</td></tr>'
    assert columns(opening + row) == {"01234567"}
    with pytest.raises(ValueError, match="repeated"):
        columns(opening + row * 2)
    with pytest.raises(ValueError, match="Ambiguous"):
        columns(opening + row.replace("0123.45.67", ""))
    with pytest.raises(ValueError, match="Scope"):
        columns(opening + row.replace('scope="row"', 'scope="col"'))
    with pytest.raises(ValueError, match="header"):
        columns(row)


def test_missing_archived_evidence_fails():
    index = ["id", "20250305001416", "source", "text/html", "200", "incorrect"]
    with pytest.raises(ValueError, match="Archive"):
        capture(gzip.compress(b"changed"), index[1], index, "source")


def test_broad_exclusion_and_partial_offers():
    book = {"01112200", "01112201", "02223300", "02223301", "02224400"}
    proposal = {"01112201", "02223301", "02224400", "11111111"}
    assert candidates(book, {"01112200"}, proposal) == {"022233": False, "022244": True}
    with pytest.raises(ValueError, match="No supported"):
        candidates(book, {"01112200"}, {"01112201"})


def test_not_every_overlap_is_an_adoption():
    book = {"03111201", "03111202", "04222301", "04222302", "05333400", "06111900"}
    first = {"03111201"}
    draft = {"03111202", "04222301", "05333400"}
    act = {"03111202", "04222302", "05333400"}
    status, counts = categorize(book, first, draft, act)
    assert "031112" not in status and counts["later_touched_earlier"] == 1
    assert status["042223"]["chosen"] and not status["042223"]["supported"]
    assert status["053334"]["whole"] and counts["later_exact_in_menu"] == 1
    assert counts["excluded_false_overlaps"] == 1
    with pytest.raises(ValueError, match="Invalid"):
        categorize(book, first, draft, act | first)


def test_weight_and_missingness_have_different_denominators():
    lost = {
        "fall": 0.8,
        "fill": 0.4,
        "partial": 0.5,
        "loss": True,
        "full": False,
        "outside_not_up": False,
    }
    weights = {"a": 10, "b": 80, "c": 10}
    try_one = footprint({"a": lost, "b": None, "c": lost}, weights, {"a"})
    assert try_one["share"] == 0.1 and try_one["observed_fall_share"] == 0.5
    assert try_one["filled_share"] == 0.5
    with pytest.raises(ValueError, match="Unsupported"):
        footprint({"a": lost}, weights, {"a"})


def test_both_sides_of_access_filter_and_use_partitions():
    pairs = [
        ("a", "2202"),
        ("2201", "b"),
        ("c", "d"),
        ("e", "f"),
        ("g", "h"),
        ("k", "l"),
        ("m", "n"),
    ]
    uses = {"e": "0", "f": "0", "g": "1", "h": "1", "k": "4", "l": "0", "m": "mixed", "n": "mixed"}
    by = omit_drinks(pairs, {"d"}, uses)
    assert len(by["no_later_no_beverages"]) == 4
    assert by["same_end_use"] == [("e", "f"), ("g", "h")]
    assert by["same_food_consumer"] == [("e", "f")]
    assert by["same_other_use"] == [("g", "h")]


def test_public_access_fails_closed():
    data = quick()
    args = [data[k] for k in ("shortlist", "access", "impact")]
    args[1]["manufacturing"]["cn"]["outside_complete"]["usd"] += 1
    with pytest.raises(ValueError, match="Unaccounted"):
        supplementary(*args)
    args[0]["linkage"]["shared"] -= 1
    with pytest.raises(ValueError, match="Inconsistent"):
        supplementary(*args)
