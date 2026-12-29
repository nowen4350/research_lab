"""Calendar, history and risk-set tests. No array packages needed."""

from datetime import date, timedelta

import pytest
from objection_archive import SELLERS
from objection_history import Event, Prior, answer, dates, panel, prepare
from objection_inputs import Book, Claim, Request

T = date(2018, 5, 1)


def make(doc=1, offset=0, kg=1e9):
    return Request(doc, T + timedelta(days=offset), "7207120050", "B", kg, 1, (), (), "", "P")


def test_lag_depletion_and_overlap():
    never = date.max
    other = (T, T + timedelta(days=45), never, never)
    a, b = make(), make(2, kg=5e8)
    ledger = Prior()
    ledger.schedule(
        [
            Event(a, T + timedelta(days=45), other),
            Event(b, T + timedelta(days=45), (T, never, never, never)),
        ]
    )
    ledger.advance(T + timedelta(days=44))
    assert not ledger.active
    ledger.advance(T + timedelta(days=45))
    assert ledger.counts[2, a.code] == [2, 2, 0, 0, 0]
    ledger.advance(T + timedelta(days=46))
    assert ledger.counts[2, a.code] == [2, 2, 1, 0, 0]
    remaining = (365 - 46) / 365
    s = ledger.load(T + timedelta(days=46))
    assert s[0] == pytest.approx((1.5 * remaining, remaining, remaining))
    assert s[1] == pytest.approx((remaining, 0.5 * remaining, remaining))
    assert s[2] == (0, 0, 0)
    assert ledger.load(T + timedelta(days=365)) == [(0, 0, 0)] * 3


def test_portal_latest_and_repeat():
    r = make()
    c = Claim(0, SELLERS[0], stamp="1122019")
    d = Claim(0, SELLERS[1], stamp="1022019")
    marked = dates(r, [c, c, d], "any", True)
    assert answer(marked, date(2019, 10, 31)) == (0, 1, 0)
    assert answer(marked, date(2019, 12, 31)) == (1, 1, 0)
    with pytest.raises(ValueError):
        dates(r, [Claim(0, SELLERS[0], stamp="1115")], "any", True)


def test_refuse_future_response_and_distinguish_negative():
    train, test = make(1, 80), make(2, 250)
    b = Book(requests={1: train, 2: test})
    b.claims[1] = [Claim(4, SELLERS[1], current="NO"), Claim(5, SELLERS[0], current="YES")]
    assert prepare(b, "old")[0][0][1] == (1, 1, 0)
    assert prepare(b, "current")[0][0][1] == (1, 0, 0)
    x, y = list(panel(b, "old"))
    assert x[5] == 0 and y[5] == 1 and y[1] is None
    assert x[6][0][0] == 1 and y[6][0][0] > 1
    b.claims[2] = [Claim(6, SELLERS[2])]
    with pytest.raises(ValueError, match="Held"):
        prepare(b, "old")


def test_late_period_does_not_feed_transfer():
    b = Book(requests={r.doc: r for r in [make(1, 80), make(2, 250)]})
    refs = list(panel(b, "old"))
    b.requests[3] = make(3, 190)
    b.claims[3] = [Claim(10, SELLERS[1])]
    b.flags[1] = ("denied",)
    assert list(panel(b, "old")) == refs
