"""Synthetic time masks. This module uses no scientific dependencies."""

from datetime import date, timedelta

import objection_extension as ext
import pytest
from objection_archive import SELLERS
from objection_contrast import labels
from objection_history import Event
from objection_inputs import PRE, Book, Claim, Request


def item(i, dt):
    return Request(i, dt, "7207120050", "B", 1e9, 1, (), (), "", "P")


def test_later_book_stays_closed(monkeypatch):
    columns = [*sorted(PRE), "objections"]
    rows = []
    for i, d in enumerate(("1/31/2020", "4/1/2020", "8/1/2020", "10/1/2020"), start=1):
        raw = dict.fromkeys(columns, "")
        raw.update(id=i, received_date=d, objections="{A,STEEL,2272020}" if i == 1 else "poison")
        rows.append((columns, [raw[k] for k in columns]))
    monkeypatch.setattr(ext, "portal_rows", lambda root: iter(rows))
    b = ext.collect(None)
    assert sorted(b.requests) == [1, 2, 3] and list(b.claims) == [1]
    reqs, y, history = ext.calendar(b)
    assert len(history) == len(y) == 1 and [ext.vintage(r) for r in reqs[1:]] == [ext.VINTAGE] * 2
    b.claims[2] = [Claim(0, "A", stamp="412020")]
    with pytest.raises(ValueError, match="Outcome"):
        ext.calendar(b)


def test_trailing_maturity_and_strict_knowledge():
    t = ext.VINTAGE
    h = []
    for j, a in enumerate((59, 60, 149, 150)):
        d = t - timedelta(days=a)
        marks = (d, t, date.max, date.max)
        h.append(Event(item(j, d), d + ext.MATURITY, marks))
    prior, recent = ext.priors(h, t)
    assert prior.counts[3, "B"] == [3, 3, 0, 0, 0]
    assert recent.counts[3, "B"] == [2, 2, 0, 0, 0]
    s, heads = ext.loads(prior.active, t)
    assert s == heads["7207"]
    assert s[0] == pytest.approx(3 - (60 + 149 + 150) / 365)
    assert s[1:] == [0, 0]
    assert ext.loads(prior.active, t + timedelta(days=306))[0] == [0, 0, 0]


def test_latest_mark_and_later_spelling():
    r = item(3, date(2020, 1, 1))
    test = item(4, ext.VINTAGE)
    c = Claim(0, SELLERS[1], stamp="1122020")
    b = Book(requests={3: r, 4: test}, claims={3: [c]})
    assert ext.calendar(b)[1] == [(0, 0, 0)]
    raw = {
        "received_date": "4/1/2020",
        "objections": "{UNITED STATES STEEL CORPOATION,STEEL,452020}",
    }
    assert labels(raw)[:2] == ([0, 1, 0], 0)
    raw["objections"] = raw["objections"][:-1] + ",United States Steel Corporation,STEEL,482020}"
    a, exact, counts = labels(raw)
    assert a == [0, 1, 0] and exact == counts["repeat"] == 1
