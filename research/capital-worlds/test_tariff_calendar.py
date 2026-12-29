"""Check the direction and generosity of the filing cutoff."""

import pytest
import tariff_calendar as app


def test_earliest_subline_takes_precedence_without_crossing_groups():
    histories = [(1, 0, 2, 0, 0, 0), (0, 1, 0, 0, 0, 0), (0, 0, 1, 0, 0, 0), (0, 0, 0, 0, 0, 0)]
    rows = []
    signatures = {}
    for i, h in enumerate(histories):
        for j in range(2):
            hs = f"4201{i}{j}"
            rows.append(
                dict(
                    hs=hs,
                    first=int(i < 2),
                    hit=int(i < 3),
                    named=1 - j,
                    exposure=0,
                    scores={"trade": j},
                )
            )
            signatures[hs] = h
    result = app.split(rows, signatures)
    assert result["first"]["products"] == 4
    assert [result[k]["disjoint"] for k in ("first", "later", "neither")] == [2, 1, 1]
    rows[0]["first"] = 0
    with pytest.raises(ValueError, match="eligibility"):
        app.split(rows, signatures)


def test_ledger_and_partition():
    record = app.read(app.RECORD)
    assert sum(len(r["checks"]) for r in record["documents"].values()) == 12
    results = record["results"]
    assert app.audit(results) == 105
    assert sum(r["products"] for r in results.values()) == 3836
    assert results["first"]["products"] == 180
    results["first"]["swaps"] += 1
    with pytest.raises(ValueError, match="partition"):
        app.audit(results)
