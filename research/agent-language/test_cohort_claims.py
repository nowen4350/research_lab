"""Development cases for the scoped claim checker. No held-out tables required."""

from dataclasses import replace
from itertools import product

import pytest
from cohort_claims import Table, catalog, check_cohort, quantify, reviewed


def test_possible_does_not_mean_observed():
    pair = "the analysis cohorts in PMID 42583118 and PMID 39772829"
    limit = f"By primary site alone, {pair} could share exactly 53 participants."
    answer = check_cohort(limit)
    assert answer["verdict"] == "supported"
    assert answer["kind"] == "conditional"
    assert answer["compatible"] == [0, 56]
    assert [r["source"] for r in answer["sources"]] == ["PMID 42583118", "PMID 39772829"]
    other = limit.replace("39772829", "39532185")
    assert check_cohort(other)["compatible"] == [0, 35]
    assert check_cohort(other)["verdict"] == "contradicted"
    assert check_cohort(other.replace("could", "could not"))["verdict"] == "supported"
    assert check_cohort(limit.replace("could", "must"))["verdict"] == "contradicted"
    for words in ["share", "do not share", "shared", "did not share"]:
        actual = check_cohort(f"{pair} {words} exactly 53 participants.")
        assert actual["kind"] == "observed" and actual["verdict"] == "abstain"
    assert check_cohort(f"Assume {pair} share 53 people.")["kind"] == "assumption"


def test_reported_counts_are_scoped_by_source_population_and_window():
    statement = (
        "In the analysis cohort, PMID 42583118 reported 74 of 167 "
        "people in the intrahepatic category."
    )
    assert check_cohort(statement)["verdict"] == "supported"
    assert check_cohort(statement.replace("167", "56"))["verdict"] == "contradicted"
    assert check_cohort(statement.replace("74 of 167", "167 of 74"))["verdict"] == "contradicted"
    assert check_cohort(statement.replace("analysis", "surveillance"))["verdict"] == "abstain"
    assert check_cohort(statement.replace("PMID 42583118", "Malla"))["verdict"] == "abstain"
    window = (
        "PMID 43053293 reported 12 of 26 people in the relapse "
        "category in the postoperative cohort."
    )
    assert check_cohort(window)["verdict"] == "supported"
    assert (
        check_cohort(window.replace("postoperative", "surveillance"))["verdict"] == "contradicted"
    )
    complement = window.replace("12 of 26", "14 of 26").replace(
        "the relapse", "the no recorded relapse"
    )
    assert check_cohort(complement)["verdict"] == "abstain"
    assert check_cohort(window.replace("relapse", "detection"))["verdict"] == "abstain"


def test_within_report_needs_coverage_premise_for_exact_overlap():
    base = (
        "Within PMID 43053293, the postoperative and surveillance "
        "cohorts must share exactly 25 people."
    )
    assert check_cohort(base)["compatible"] == [25, 26]
    assert check_cohort(base)["verdict"] == "contradicted"
    assert check_cohort(base.replace("exactly", "at least"))["verdict"] == "supported"
    conditional = check_cohort("Assuming full coverage " + base.lower())
    assert conditional["verdict"] == "supported" and conditional["compatible"] == [25, 25]
    assert check_cohort(base.replace("43053293", "42583118"))["verdict"] == "abstain"
    assert check_cohort(base.replace("must ", ""))["verdict"] == "abstain"


def test_full_parse_and_basis_are_required():
    text = (
        "By primary site alone, the analysis cohorts in PMID 42583118 "
        "and PMID 39772829 could share 53 people."
    )
    for variant in [
        text.rstrip(".") + " and this proves a treatment effect.",
        text + " They really did.",
        text.split(", ")[1],
        text.replace("could", "might not"),
        text.replace("could", "could not possibly"),
        text.replace("39772829", "42583118"),
        text.replace("primary site", "recorded sex"),
        text.replace("42583118", "99999"),
        text.replace("analysis", "postoperative"),
        text.replace("53", "-53"),
        text.replace("53", "5.3"),
        text.replace("53", "5" * 600),
        text.rstrip(".") + " by primary site alone.",
    ]:
        assert check_cohort(variant)["verdict"] == "abstain"


def test_conditionals_equal_exhaustive_assignments():
    # Exhaust every compatible count and every integer threshold on small ranges.
    for low in range(6):
        for high in range(low, 7):
            for k in range(8):
                for q, test in [
                    ("exactly", int.__eq__),
                    ("at least", int.__ge__),
                    ("at most", int.__le__),
                ]:
                    worlds = [test(i, k) for i in range(low, high + 1)]
                    assert quantify("could", q, k, low, high) == any(worlds)
                    assert quantify("must", q, k, low, high) == all(worlds)
                    assert quantify("cannot", q, k, low, high) == (not any(worlds))
                    assert quantify(None, q, k, low, high) is None
    with pytest.raises(ValueError):
        quantify("could", "exactly", 1, 2, 1)


def test_category_alignment_enumerating_small_worlds():
    def table(key, a, b):
        return Table(
            f"PMID {key}",
            "analysis",
            "primary site",
            a + b,
            {"east": a, "west": b} if key == 1 else {"west": b, "east": a},
            "Synthetic",
            "synthetic",
        )

    claim = "By primary site alone, the analysis cohorts in PMID 1 and PMID 2 could share 1 person."
    for x, y, z, w in product(range(4), repeat=4):
        if x + y and z + w:
            source = catalog([table(1, x, y), table(2, z, w)])
            possible = {i + j for i, j in product(range(min(x, z) + 1), range(min(y, w) + 1))}
            answer = check_cohort(claim, source)
            assert answer["compatible"] == [min(possible), max(possible)]
            assert answer["verdict"] == ("supported" if 1 in possible else "contradicted")
    a, b = table(1, 1, 2), table(2, 1, 2)
    assert (
        check_cohort(claim, catalog([a, replace(b, groups={"a": 1, "b": 2})]))["verdict"]
        == "abstain"
    )
    for rows in [[a, a], []]:
        with pytest.raises(ValueError):
            catalog(rows)
    for wrong in [
        dict(total=2),
        dict(groups={"north": -1, "east": 4}),
        dict(inferred=("missing",)),
    ]:
        with pytest.raises(ValueError):
            replace(a, **wrong)
    assert len(reviewed()) == 6
