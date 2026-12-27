"""Reference checks for the frozen hierarchy and the subsequent sorting comparison."""

import json
from dataclasses import replace
from fractions import Fraction as Q
from itertools import product

import coercion as c
import pytest
import sanction_inputs as s


def sample(year=1985, **fields):
    return {
        "startyear": year,
        "endyear": 1988,
        "threat": 1,
        "caseid": 1,
        "targetstate": 221,
        "primarysender": 2,
        "sender1": 2,
        "sender2": "",
        "sender3": "",
        "sender4": "",
        "sender5": "",
        "issue1": 13,
        "institution": 0,
        "scommit": 2,
        "anticipatedtargetcosts": 3,
        "anticipatedsendercosts": 1,
        "finaloutcome": 6,
        "imposition": 1,
        **fields,
    }


def test_timing_and_chinese_actors():
    file = s.SOURCES[0]
    assert s.population(file, sample()) == "train"
    assert s.population(file, sample(endyear=1990)) == "excluded"
    assert s.population(file, sample(year=1990, endyear="")) == "world"
    assert s.population(file, sample(year=2006)) == "excluded"
    assert s.population(file, sample(year=1998, threat=0)) == "noThreat"
    for k in ("primarysender", "targetstate", *[f"sender{i}" for i in range(1, 6)]):
        assert s.population(file, sample(**{k: 710.0})) == "legacy"


def test_change_future_labels():
    file = s.SOURCES[0]
    start = [(file, 1, sample()), (file, 2, sample(finaloutcome=3, imposition=0))]
    more = [
        (file, 3, sample(1999)),
        (file, 4, sample(endyear=1998)),
        (file, 5, sample(sender2=710)),
    ]
    before = s.fit(start)
    assert s.fit(start + more) == before
    for _, _, row in more:
        row.update(finaloutcome="9", imposition="0")
    assert s.fit(start + more) == before
    assert s.label(file, more[0][2], "direct") == 0
    assert s.fit(start[:1]) != before


def test_labels_do_not_infer_an_outcome_from_stage():
    for code in (None, "", 0, 1.5, 11, "1a", "-1", "1.0"):
        assert s.label(s.SOURCES[0], sample(finaloutcome=code), "direct") is None
    for i in range(1, 11):
        row = sample(finaloutcome=str(i), imposition="?")
        assert s.label(s.SOURCES[2], row, "direct") == int(i in (1, 2, 6, 7))
        assert s.label(s.SOURCES[2], row, "broad") == int(i in (1, 2, 5, 6, 7, 10))
        assert s.label(s.SOURCES[2], row, "imposed") is None


def test_matching_uses_all_prefixes():
    file = s.SOURCES[0]
    training = [
        (file, 1, sample()),
        (file, 2, sample(finaloutcome=3, scommit=1)),
        (file, 3, sample(finaloutcome=3, issue1=2)),
    ]
    table = s.fit(training)
    f = s.features(file, 4, sample(1999))
    cells, p = s.predict(table, f, "direct")
    assert cells == [(1, 3), (1, 2), (1, 2), (1, 2), (1, 2), (1, 1)]
    ref = Q(2, 5)
    assert p[0] == ref
    for k, (w, n) in enumerate(((16, 2), (12, 2), (12, 2), (12, 2), (12, 1)), 1):
        ref = (1 + w * ref) / (n + w)
        assert p[k] == ref
    missing = replace(f, target_cost=None, source=s.SOURCES[1])
    _, p = s.predict(table, missing, "direct")
    assert len(p) == 5 and p[4] == p[3] == p[2]


def test_sharp_matching_ranges_equal_individual_completions():
    f = s.features(s.SOURCES[0], 4, sample(1999))
    for a, b in product(range(1, 4), repeat=2):
        low = replace(f, target_cost=1)
        for choices in product((None, 0, 1), repeat=a + b):
            rows = [
                c.Row(low if i < a else f, y, (Q(0),) * 4 + (Q(1 if i < a else 4, 5),))
                for i, y in enumerate(choices)
            ]
            bounds = c.cell_bounds(c.cell_evidence(rows), len(rows))
            trials = []
            m = Q(a + 4 * b, 5 * (a + b))
            for complete in product(*((0, 1) if y is None else (y,) for y in choices)):
                trials.append(
                    sum(
                        (m - z) ** 2 - (x.p[4] - z) ** 2
                        for x, z in zip(rows, complete, strict=True)
                    )
                    / len(rows)
                )
            assert bounds == (min(trials), max(trials))


def test_never_sort_on_two_equal_forecasts():
    f = s.features(s.SOURCES[0], 5, sample(1995))
    rows = [c.Row(f, y, (Q(1, 7),) * 4 + (Q(2, 7),)) for y in (None, 1, 0, 1)]
    assert c.gain(rows)["known"] > 0
    assert c.cell_evidence(rows) == []
    assert set(c.matched(rows).values()) == {0}
    with pytest.raises(ValueError):
        c.cell_bounds([[2, 2, 1, 1, 1, 2, "1/4"]], 3)


def test_frozen_result_and_edits():
    results = json.loads(c.REPORT.read_text())
    assert c.validate(results) == 3
    assert results["stress"]["recode"]["negativeLower"] == 2
    assert results["stress"]["dropSender"][2] > 0
    assert results["panels"]["world"]["direct"]["contextGain"]["known"] < 0
    assert results["panels"]["target"]["direct"]["coverageGain"]["known"] > 0
    assert results["panels"]["target"]["direct"]["withinGain"]["upper"] < 0
    results["panels"]["fromUS"]["cells"][0][5] = 1
    with pytest.raises(ValueError):
        c.validate(results)
