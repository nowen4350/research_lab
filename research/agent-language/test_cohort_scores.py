"""Fixed scoring rules and an explicitly post-test sentence form."""

from itertools import product

import cohort_challenge as challenge
import cohort_claims
import cohort_scores as scores
import pytest
import wording


def table(i, a, b):
    return cohort_claims.Table(
        f"NCT{i:08}",
        "baseline",
        "recorded sex",
        a + b,
        {"female": a, "male": b},
        "Test only",
        "invented",
    )


def test_labels_and_integer_oracle_on_small_groups():
    for x, y, z, w in product(range(5), repeat=4):
        if not x + y or not z + w:
            continue
        a, b = table(1, x, y), table(2, z, w)
        feasible = {p + q for p in range(x + 1) for q in range(y + 1) if p <= z and q <= w}
        assert feasible == {n for n in range(-1, 10) if scores.feasible(a, b, n)}
        boundary, expected = scores.labels(a, b)
        assert boundary == max(feasible)
        assert (expected["necessary"] == "supported") == (feasible == {0})
        assert expected["observed"] == expected["denied"] == "abstain"


def test_coverage_cost_of_a_paraphrase_and_a_naive_total():
    pairs = [(table(1, 1, 9), table(2, 9, 1)), (table(3, 4, 4), table(4, 4, 4))]
    rows = challenge.predict(pairs)
    result = scores.summarize(pairs, rows)
    direct, changed = [result["wordings"][key] for key in ("direct", "changed")]
    assert direct["categories"]["passed"] and not result["passed"]["categories"]
    assert direct["total_only"]["false_acceptances"] == 1
    assert direct["total_only"]["false_contradictions"] == 1
    assert changed["categories"]["abstentions_on_determinate"] == 4
    assert not changed["abstain"]["passed"]
    fix = scores.revisit(pairs, rows)
    assert fix["changed_decisions"] == 4 and fix["wordings"]["changed"]["passed"]
    assert scores.summarize(pairs, rows) == result
    for bad in [[], rows[:1], rows + rows[:1]]:
        with pytest.raises(ValueError):
            scores.summarize(pairs, bad)


def test_unverified_decisions_count_as_errors():
    def item(i, kind, vote, label):
        return (dict(sources=[i], meaning=kind, decisions={"x": vote}), label)

    items = [
        item(0, "reported", "supported", "supported"),
        item(1, "observed", "supported", "abstain"),
        item(2, "denied", "contradicted", "abstain"),
    ]
    result = scores.metrics(items, "x")
    assert result["false_acceptances"] == result["false_contradictions"] == 1
    assert result["actual_overlap_decisions"] == result["decisions_on_unresolved"] == 2
    assert not result["passed"]
    with pytest.raises(ValueError, match="both"):
        scores.metrics(items[1:], "x")


def test_new_noun_form_is_limited_to_conditional_whole_sentences():
    first = "By primary site alone, an overlap of exactly 53 people between the "
    pair = "analysis cohorts from PMID 42583118 and PMID 39532185 is impossible."
    sentence = first + pair
    assert cohort_claims.check_cohort(sentence)["verdict"] == "abstain"
    result = wording.check_cohort(sentence)
    assert result["verdict"] == "supported" and result["compatible"] == [0, 35]
    assert "could not" in result["checked_as"]
    for claim in [
        sentence.replace("By primary site alone, ", ""),
        sentence.replace("impossible", "reported"),
        sentence.replace("impossible", "not impossible"),
        sentence.replace("impossible", "confirmed"),
        sentence + " This proves the cohorts have no participants in common.",
        sentence.replace("primary site", "recorded sex"),
    ]:
        assert wording.check_cohort(claim)["verdict"] == "abstain"
    for quantity, modal in product(["at least", "at most", "exactly"], wording.VERB):
        claim = sentence.replace("exactly", quantity).replace("impossible", modal)
        expected = (quantity == "at most") != (modal == "impossible")
        assert (wording.check_cohort(claim)["verdict"] == "supported") == expected
