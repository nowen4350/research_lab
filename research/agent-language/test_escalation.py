"""What a policy reading only the first verdict and wording could know."""

import cohort_challenge as study
import escalation
import pytest
from test_cohort_scores import table


def test_two_identifiers_do_not_settle_a_claim():
    dropped = dict(kind="unparsed", verdict="abstain")
    for text in ["No source.", "PMID 20 and PMID 20", "PMID 1 and PMID 2 and PMID 3"]:
        assert not escalation.routes(text, dropped)["identified"]
    assert escalation.routes("NCT00000001 and NCT00000002", dropped)["identified"]
    seen = escalation.routes("PMID 21 and PMID 25", dict(kind="observed", verdict="abstain"))
    assert seen["abstentions"] and not seen["plus_bounds"]


def test_routing_abstentions_cannot_repair_confident_errors():
    pairs = [(table(1, 1, 9), table(2, 9, 1))]
    predicted = study.predict(pairs)
    out = escalation.replay(pairs, predicted)
    by_category = out["rules"]["categories"]
    assert by_category["identified"]["second_passes"] == 2
    for rule in ("identified", "abstentions", "unparsed", "plus_bounds", "all"):
        assert by_category[rule]["correct"] == 14
        assert by_category[rule]["left_unresolved"] == 10
    simple = out["rules"]["total_only"]
    for rule in ("none", "abstentions", "identified"):
        assert simple[rule]["false_acceptances"] == 2
        assert simple[rule]["false_contradictions"] == 1
    assert simple["plus_bounds"]["correct"] == 14
    predicted[0]["decisions"]["categories"] = "abstain"
    with pytest.raises(ValueError, match="First pass changed"):
        escalation.replay(pairs, predicted)
