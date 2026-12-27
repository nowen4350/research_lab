import pytest

from research.leverage.knighthood import RECORD, SOURCES, check, quarters, read, results


def test_ledger():
    record = read(RECORD)
    docs = read(SOURCES)["documents"]
    assert check(record, docs) == {
        "fee_entries": 37,
        "fees": 52.75,
        "covered_person_days": 160,
        "mean_expense_marks_per_hire": 9,
        "call_met_despite_objection": True,
    }
    del docs["market"]
    with pytest.raises(ValueError, match="source"):
        check(record, docs)


def test_no_double_counting_or_rounding():
    assert quarters("five knights' fees and a half: here two knights' fees, etc.") == 22
    assert quarters("one knight's fee here, and half a knight's fee there") == 6
    assert quarters("one fourth part of a knight's fee") == 1
    with pytest.raises(ValueError, match="Unreadable"):
        quarters("an unspecified grant")


def test_promised_service_is_not_a_receipt():
    cases = read(RECORD)["cases"]
    cases["call"]["recovered_total"] = cases["holdings"]["printed_fees"] * 2
    with pytest.raises(ValueError, match="receipt"):
        results(cases)


@pytest.mark.parametrize(
    "change", [{"knights_hired": 0}, {"knights_hired": 3}, {"accepted_and_directed_by": None}]
)
def test_offer_alone_does_not_meet_call(change):
    cases = read(RECORD)["cases"]
    cases["call"].update(change)
    assert not results(cases)["call_met_despite_objection"]


def test_distinguish_units_and_payees():
    cases = read(RECORD)["cases"]
    call = cases["call"]
    assert call["expense_marks_total"] == 36
    assert call["release_pounds_for_service_beyond_term"] == 100
    assert call["agreed_marks_per_fee"] == 2
    # A change in what the king receives cannot change the men's expense advance.
    before = results(cases)
    call["release_pounds_for_service_beyond_term"] *= 2
    assert results(cases) == before


def test_quota_is_not_the_number_of_men_present():
    cases = read(RECORD)["cases"]
    holdings = cases["holdings"]
    assert holdings["quota_in_1166"] == 40
    holdings["persons_serving"] = holdings["quota_in_1166"]
    with pytest.raises(ValueError, match="attendance"):
        results(cases)
