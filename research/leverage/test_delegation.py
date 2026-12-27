import pytest

from research.leverage.delegation import HERE, check, read, register


@pytest.fixture
def evidence():
    return read(HERE / "delegation.json"), read(HERE / "delegation-files.json")


def test_pair(evidence):
    cases, ledger = evidence
    assert check(cases, ledger) == "2 cases, 17 records, 4/4 pardoned"
    assert len(ledger["documents"]) == 9
    assert sum(len(doc["checks"]) for doc in ledger["documents"].values()) == 30


def test_equal_counts_can_hide_a_different_person(evidence):
    cases, ledger = evidence
    rows = cases["iraq"]["events"]
    rows["clemency"]["people"][0] = rows["breach"]["leader"]
    with pytest.raises(ValueError, match="Different people"):
        check(cases, ledger)


def test_leader_was_outside_the_four(evidence):
    cases, ledger = evidence
    cases["iraq"]["events"]["breach"]["leader"] = "Slatten"
    with pytest.raises(ValueError, match="Shift leader"):
        check(cases, ledger)


def test_payer_cannot_be_filled_in_as_issuer(evidence):
    cases, ledger = evidence
    rows = cases["iraq"]["events"]
    rows["breach"]["order_issuer"] = rows["buyer"]["actor"]
    with pytest.raises(ValueError, match="Issuer"):
        check(cases, ledger)


@pytest.mark.parametrize("key", ["mutiny", "sponsor"])
def test_organization_and_domestic_records_cannot_fill_a_host_gap(evidence, key):
    cases, ledger = evidence
    cases["mali"]["events"][key]["scope"] = "Mali"
    with pytest.raises(ValueError, match="assigned to Mali"):
        check(cases, ledger)


@pytest.mark.parametrize("outcome", [True, False])
def test_no_observed_response_to_a_refusal(evidence, outcome):
    cases, ledger = evidence
    cases["mali"]["events"]["approval"]["refusal_obeyed"] = outcome
    with pytest.raises(ValueError, match="compliance"):
        check(cases, ledger)


def test_match_sentence_to_both_person_and_grant_date():
    iraq = {
        "clemency": {"date": "2020-12-22"},
        "life": {"date": "2019-08-14", "people": ["Example"]},
        "amended": {"date": "2019-09-05", "people": ["Other"]},
    }
    start = "December 22, 2020 NAME DISTRICT "
    life = "A Example District of Columbia Life imprisonment (August 14, 2019)"
    other = "B Other District of Columbia 12 months' imprisonment (as amended on September 5, 2019)"
    split = " Download PDF Clemency Records "
    end = " December 23, 2020 NAME DISTRICT "
    register(start + life + split + other + end, iraq)
    with pytest.raises(ValueError, match="record for Other"):
        register(start + life + split + end + other, iraq)
    iraq["life"]["people"], iraq["amended"]["people"] = ["Other"], ["Example"]
    with pytest.raises(ValueError, match="Sentence for Other"):
        register(start + life + split + other + end, iraq)
