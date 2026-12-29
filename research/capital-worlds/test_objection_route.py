"""Vintage firewalls, unit checks and the held decision menu."""

import json
from datetime import date

import objection_decision as decision
import objection_route as route
import pytest
from objection_inputs import HERE, PRE, sha


def test_index_only_permitted_cells(monkeypatch):
    header = sorted(
        PRE | {"objections", "01/19 status", "11/09 status", "previous_bis", "explanation"}
    )

    class Row:
        def __init__(self, n, d, valid):
            self.fields = {k: None for k in valid}
            self.fields.update(id=n, hts="7304390080", received_date=d)

        def __getitem__(self, index):
            return self.fields[header[index]]

    earlier = Row(1, "09/30/2020", PRE)
    earlier.fields.update(
        {
            "01/19 status": "denied",
            "objections": '{"United States Steel Corporation",STEEL,1182020}',
        }
    )
    held = Row(3, "02/01/2021", PRE)
    rows = [earlier, Row(2, "10/01/2020", ()), held, Row(4, "07/01/2021", ())]
    z, m, o = route.collect([(header, r) for r in rows])
    assert [a.doc for a in m] == [3]
    assert m[0].day == date(2021, 2, 1)
    assert z[0][1] == 3 and not o
    with pytest.raises(KeyError):
        route.collect([(header, earlier), (header, Row(5, "09/01/2020", PRE))])
    held.fields["11/09 status"] = "granted"
    monkeypatch.setattr(decision, "portal_rows", lambda root: ((header, r) for r in rows))
    assert decision.statuses(None, m) == ["GRANTED"]
    rows.append(held)
    with pytest.raises(ValueError):
        decision.statuses(None, m)


def test_route_lock():
    f = json.loads(route.LOCK.read_text())
    assert f["code_sha256"] == {k: sha(HERE / k) for k in route.CODE}
    assert sum(f["held"].values()) == 2316 and f["held"]["large"] == 1620
    assert len(route.SIZE) == 27 and set(f["predictions"]) >= set(route.BENCH)
    assert len(f["predictions"]) == 16 and all(len(v) == 64 for v in f["predictions"].values())
    assert f["last_training_day"] == "2020-09-30"
