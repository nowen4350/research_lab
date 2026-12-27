import pytest

from research.leverage.afghanchoices import HERE, check, match_interval, read


@pytest.fixture
def evidence():
    return read(HERE / "afghanchoices.json"), read(HERE / "afghanchoices-files.json")


def test_totals(evidence):
    data, ledger = evidence
    assert "1168 cash eligible, 345 missed both, 5 intervals, implied -5.9 pp" in check(*evidence)
    assert sum(len(doc["checks"]) for doc in ledger["documents"].values()) == 12
    assert data["trial"]["responses"]["both"] == 1322


def test_unmatched_ids_stay_in_training(evidence):
    trial = evidence[0]["trial"]
    trial["assignment"]["total"] = trial["assignment"]["cash_eligible"]
    with pytest.raises(ValueError, match="Ineligible"):
        check(*evidence)


def test_swapping_cash_arms_within_training_can_preserve_all_margins(evidence):
    assignment = evidence[0]["trial"]["assignment"]
    assignment.update(training=[312, 313, 673], waitlist=[274, 269, 756])
    with pytest.raises(ValueError, match="within waitlist"):
        check(*evidence)


def test_overlap(evidence):
    evidence[0]["trial"]["responses"]["both"] = 0
    with pytest.raises(ValueError, match="overlap"):
        check(*evidence)


def test_difference_is_not_a_level(evidence):
    evidence[0]["illustration"]["changes"] = [[10.8, 0]]
    with pytest.raises(ValueError, match="opposite signs"):
        check(*evidence)


def test_interaction_is_not_conditional_effect(evidence):
    evidence[0]["trial"]["estimates"]["cash_index_interaction_second"][0] = -5.9
    with pytest.raises(ValueError, match="Implied"):
        check(*evidence)


def test_pdf_minus_and_positive_leading_two():
    text = "Effect 29.6 percentage points (95% CI 5 [217.6, 21.6])"
    match_interval(text, "Effect", [-9.6, -17.6, -1.6])
    with pytest.raises(ValueError, match="Mismatch"):
        match_interval(text, "Effect", [9.6, 1.6, 17.6])
    match_interval("Effect 2.3 percent (95% CI 5 [1, 20.2])", "Effect", [2.3, 1, 20.2])


def test_no_joining_measure(evidence):
    evidence[0]["trial"]["index"]["observed_joining"] = 0
    with pytest.raises(ValueError, match="willingness"):
        check(*evidence)


@pytest.mark.parametrize(
    "key, value", [("joblessness_example_speaker", "fighter"), ("forced_share", 0)]
)
def test_interview_scope(evidence, key, value):
    evidence[0]["interviews"][key] = value
    with pytest.raises(ValueError, match="attribution"):
        check(*evidence)
