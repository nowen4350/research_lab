"""Boundary, equilibrium, enumeration and offline-source checks."""

import json
from dataclasses import replace
from fractions import Fraction
from itertools import product

import pytest
import shifting_evidence as evidence
from shifting_power import HERE, Outcome, Pact, enumerate_path, offer_rule, refusal, results, solve


def test_record():
    record = results()
    assert record == json.loads((HERE / "shifting.json").read_text())
    assert record["grid"] == dict(games=720, paths=11520, pools=10800, quotes=86400)


def test_reoffers_and_who_vetoes():
    p = Pact()
    for x, v in product(range(21), (1, 9)):
        assert p.after(x, v) == enumerate_path(p, x, v)
    assert p.after(8, 1) == Outcome("US", 13, 1)
    assert p.after(8, 9) == Outcome("China", 5, 9)
    assert p.after(7, 1) == Outcome("keep", 13, 7)
    assert p.after(9, 9) == Outcome("keep", 11, 9)


def test_reopening_is_not_rejection():
    rows = [solve(Pact(delay=d)) for d in range(10)]
    assert [d for d, row in enumerate(rows) if row["choice"] == "wait"] == [5, 6, 7]
    assert rows[2]["if_signed_reopened"] == "1/2"
    assert rows[4]["gain_over_refusal"] == "0"
    assert rows[8]["if_signed_reopened"] == "0"


def test_bond_direction_and_one_unit_short():
    for us in range(3):
        p = Pact(us_bond=us, cn_bond=2 - us)
        assert solve(p)["if_signed_reopened"] == "0"
        assert solve(p)["quotes"] == [7 + us]
    assert solve(Pact(us_bond=1))["choice"] == "wait"
    assert solve(Pact(cn_bond=1))["choice"] == "wait"


def test_probability_cutoffs_and_mean():
    rows = [solve(Pact(), ((6 - i, i),)) for i in range(7)]
    assert [i for i, row in enumerate(rows) if row["choice"] == "wait"] == [3]
    assert solve(Pact(low=5, high=5))["gain_over_refusal"] == "2"
    assert rows[3]["gain_over_refusal"] == "-1"


def test_qualification_without_the_deal():
    certain = Pact(low=9, high=9)
    assert solve(certain)["gain_over_refusal"] == "2"
    independent = solve(certain, outside=Outcome("independent", 0, 3))
    assert independent["if_signed_reopened"] == "0"
    assert independent["gain_over_refusal"] == "-1"
    assert independent["choice"] == "independent"


def test_signal_and_cost():
    reports = ((3, 1), (1, 3))
    assert solve(Pact(), reports)["quotes"] == [1, 9]
    assert solve(Pact(), reports)["if_signed_reopened"] == "1/4"
    assert solve(Pact(), reports, fee=Fraction(1, 2))["choice"] == "sign"
    assert solve(Pact(), reports, fee=1)["choice"] == "wait"
    assert solve(Pact(), ((1, 1), (1, 1)))["choice"] == "wait"


def test_final_offer_lottery():
    p = Pact()
    budget = p.surplus - p.delay
    for i in range(21):
        q = Fraction(i, 20)
        reduced = offer_rule(p, q)
        for v, equivalent in ((p.low, reduced.low), (p.high, reduced.high)):
            # Enumerate what China can keep while securing US acceptance.
            keep = max(y for y in range(budget + 1) if budget - y >= p.us_exit)
            assert keep >= v
            assert equivalent == q * v + (1 - q) * keep
        result = solve(reduced)
        assert (result["choice"] == "sign") == (q <= Fraction(3, 4))
    assert solve(offer_rule(p, 0))["payment_to_china"] == "-3"


def test_outside_actions():
    assert refusal(enforce=0) == Outcome("wait", 0, 0)
    assert refusal(damage=3, enforce=2) == Outcome("enforce", 1, -3)
    assert refusal(force=(2, -4)) == Outcome("concede", 2, -3)
    force = refusal(force=(3, -4))
    assert refusal(force=(3, -4), settlement=2) == force
    assert refusal(force=(3, -4), settlement=3) == Outcome("settle", 3, -3)
    assert solve(Pact(delay=7), outside=force)["choice"] == "force"
    assert solve(Pact(delay=7), outside=refusal(force=(3, -4), settlement=4))["choice"] == "settle"
    assert solve(Pact(delay=7), outside=refusal(force=(3, -7)))["choice"] == "sign"


def test_first_offer_against_all_prices_and_transfers():
    # Four equiprobable atoms. Every binding payment is a multiple of 1/4.
    # Enumerate prices separately for the two reports, then signing payments.
    reports = ((1, 1), (0, 2))
    for delay in (0, 6, 8):
        p = replace(Pact(), delay=delay)
        for out in (refusal(enforce=0), refusal(), refusal(force=(3, -4))):
            best = None
            for x, y in product(range(21), repeat=2):
                paths = [p.after(x, 1), p.after(x, 9), p.after(y, 9), p.after(y, 9)]
                us = sum(o.us for o in paths) - 36
                cn = sum(o.china for o in paths) - 36
                for t in range(-80, 81):
                    if cn + t >= 4 * out.china and (best is None or us - t > best):
                        best = us - t
            actual = solve(p, reports, out)
            assert best is not None
            assert 4 * Fraction(actual["gain_over_refusal"]) == best - 4 * out.us


def test_empty_or_infeasible_game():
    with pytest.raises(ValueError, match="Review"):
        Pact(delay=10)
    with pytest.raises(ValueError, match="No reports"):
        solve(Pact(), ())
    with pytest.raises(ValueError, match="Invalid report"):
        solve(Pact(), ((0, 0),))
    with pytest.raises(ValueError, match="Illegal"):
        Pact().after(21, 1)


def test_inventory():
    ledger = evidence.read_ledger()
    entries = evidence.sources(ledger)
    assert len(entries) == 7
    assert sum(len(row["checks"]) for row in entries.values()) == 18
    assert len(ledger["search"]["hits"]) == 8
    ledger["documents"].clear()
    with pytest.raises(ValueError, match="inventory"):
        evidence.sources(ledger)


def test_empty_passage_and_wrong_bytes(tmp_path):
    ledger = evidence.read_ledger()
    row = ledger["documents"]["phase-one.pdf"]
    row["checks"] = []
    with pytest.raises(ValueError, match="passages"):
        evidence.sources(ledger)
    damaged = tmp_path / "damaged.pdf"
    damaged.write_bytes(b"xyz")
    with pytest.raises(ValueError, match="Changed bytes"):
        evidence.verify(damaged, {**row, "bytes": 3})
