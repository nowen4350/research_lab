import pytest

from research.leverage.afghandoctrine import HERE, check, explanations, read


@pytest.fixture
def evidence():
    return read(HERE / "afghandoctrine.json"), read(HERE / "afghandoctrine-files.json")


def test_comparison(evidence):
    study, ledger = evidence
    assert check(study, ledger) == "5 sources, 3 events, 3 compatible referral paths"
    assert sum(len(d["checks"]) for d in ledger["documents"].values()) == 22


@pytest.mark.parametrize(
    "field", ["all_disputes", "taliban_cases", "threat_observed_for_referrals"]
)
def test_no_imputed_zeros(evidence, field):
    study, ledger = evidence
    study["marjah"][field] = 0
    with pytest.raises(ValueError, match="Unobserved"):
        check(study, ledger)


def test_one_referred_completion_changes_the_prediction():
    assert explanations(True, True) == {(False, False, False)}
    assert explanations(False, True) == set()
    assert all(blanket for blanket, _, _ in explanations(False, False))


def test_not_a_preference_survey(evidence):
    study, ledger = evidence
    study["attribution"]["national_preference_share"] = 0.5
    with pytest.raises(ValueError, match="denominator"):
        check(study, ledger)


def test_doctrine_does_not_measure_outcomes(evidence):
    study, ledger = evidence
    study["record"]["fm06"]["kind"] = study["record"]["forces"]["kind"]
    with pytest.raises(ValueError, match="roles"):
        check(study, ledger)


def test_dates_need_the_right_page(evidence):
    study, ledger = evidence
    study["timeline"][0]["page"] = 16
    with pytest.raises(ValueError, match="February"):
        check(study, ledger)


def test_no_isolated_expectation_effect(evidence):
    study, ledger = evidence
    study["attribution"]["expectations_effect_holding_support_fixed"] = 0
    with pytest.raises(ValueError, match="isolated"):
        check(study, ledger)


def test_case_count_needs_the_original_passage(evidence):
    study, ledger = evidence
    ledger["documents"]["lessons"]["checks"][1]["text"] = "five"
    with pytest.raises(ValueError, match="Case count"):
        check(study, ledger)
