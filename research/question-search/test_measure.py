from copy import deepcopy

import pytest
from materials import NEEDS
from measure import evaluate, pending


def fixture():
    rows, grades = [], {}
    for year in (2014, 2015):
        for i, kind in enumerate(NEEDS, 1):
            data = dict(
                summary=[1, 2, 3, 4, 5, 6],
                question=[6, 2, 3, 4, 5, 1],
                wrong=[5, 4, 3, 2, 1, 6],
                citations=[1, 2, 3, 4, 5, 6],
            )
            if year == 2015 and kind != "diagnosis":
                data["context"] = [10, 2, 3, 6, 5, 1]
            rows.append(dict(year=year, topic=i, kind=kind, orders=data))
            grades[year, i] = {1: 0, 2: 1, 3: 0, 4: 0, 5: 0, 6: 2, 99: 2}
    return rows, grades


def test_decision_and_costs():
    rows, grades = fixture()
    results = evaluate(rows, grades, set(range(1, 11)))
    assert results["promote_question"] and results["robust_to_missing"]
    assert results["coverage"]["definite_pairs"] == 12
    assert results["coverage"]["definite_pairs_available"] == 6
    assert results["coverage"]["definite_pairs_in_pool"] == 6
    assert results["policies"]["summary"]["five_reads"]["hits"] == 0
    assert results["policies"]["question"]["first_read"] == 6
    assert results["by_year"]["2015"]["question_vs_summary"]["wins"] == 3
    assert results["by_question"]["diagnosis"]["question_vs_summary"]["possible_net"] == [2, 2]
    assert results["either_grade_question_vs_summary"]["net"] == 0
    lookup = results["working_diagnosis"]["with_context"]
    assert [r["hits"] for r in lookup] == [2, 2, 0, 0, 0]
    assert lookup[1]["judged_slots"] == 6 and lookup[1]["slots"] == 8
    assert lookup[2]["vs_summary"]["possible_net"] == [0, 2]


def test_negative_control_and_unknowns():
    rows, grades = fixture()
    same = deepcopy(rows)
    for row in same:
        row["orders"]["wrong"] = row["orders"]["question"]
    assert not evaluate(same, grades, set(range(1, 11)))["promote_question"]
    for labels in grades.values():
        del labels[1]
        del labels[2]
    results = evaluate(rows, grades, set(range(1, 11)))
    assert results["judged_only"] == {"cases": 0}
    assert not results["robust_to_missing"]
    assert results["policies"]["question"]["vs_summary"]["possible_net"] == [0, 6]
    info, queue = pending(rows, grades)
    assert info == dict(unjudged_pairs=12, potentially_decisive=12, cases=6)
    assert {k for row in queue for k in row} == {"year", "topic", "pmc"}
    assert pending(same, grades) == (info, queue)
    with pytest.raises(ValueError, match="topics"):
        evaluate(rows, {}, set())
