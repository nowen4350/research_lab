"""Challenge the information set, evidence linkage and robust placement."""

from fractions import Fraction as Q
from itertools import product

import pytest
from carry import apply, repair
from east import history, usable, validate
from power import DATA, OUT, SOURCES, outputs, score_rules, stale
from power_records import BA, advance, combine, lock
from window import unpack

from data.evidence import read


def test_frozen_rules():
    d = read(DATA)
    docs = read(SOURCES)["documents"]
    result = outputs(d, docs)
    assert result == read(OUT)
    assert [row[1] for row in result["initial"]] == [8, 2, 6, 7, 7, 1, 0]
    assert [row[1] for row in result["transfer"]] == [1, 1, 0, 1, 1]
    assert d["hours"] == 274560
    for kind in ("power", "carry"):
        with pytest.raises(ValueError):
            lock(kind, {k: {"sha256": "bad"} for k in docs})


def test_information_and_missingness():
    train = [(100, 100, None)] * 200
    test = [(95, 95, None), (96, 95, None), (None, 93, None), (50, None, None), (95, 96, None)]
    r = advance(train, test)
    assert r[:6] == [100, 200, 3, 1, 3, 1]
    assert r[6:9] == [0, 1, 2]
    assert r[9:12] == [0, 1, 2]
    assert stale(train, train)[1] == 32
    assert score_rules(dict.fromkeys(BA, r), 200, len(test))["qualified"] == 0
    with pytest.raises(ValueError):
        score_rules({}, 1, 1)
    x = {"A": test}
    assert unpack(combine(x, {"A": 100})) == [500, 400, 0, 500, 500]
    assert unpack(combine(x, {"A": 100}, optimistic=True)) == [500, 400, 500, 500, 500]


def test_november_gap_and_july_witness():
    d = read(DATA)
    calls = lock("carry", read(SOURCES)["documents"])
    o = apply(d["transfer"]["2026"], calls, 8016)
    assert o["contracts"][2][6:9] == [4353, 4386, 69108650]
    assert all(not any(row[2:]) for row in d["events"][0])
    assert len(d["events"][0]) == 8
    assert d["sensitivity"]["2025"]["raw_zero"][6] == 0
    assert d["sensitivity"]["2025"]["raw_full"][6] == 1
    for name in ("optimistic", "raw_full", "tva", "raw_zero"):
        assert d["sensitivity"]["2026"][name][6] == 0
    assert d["sensitivity"]["2026"]["rebuilt"][6] == 1
    with pytest.raises(ValueError):
        apply(d["transfer"]["2025"], calls, 8015)


def test_repair_witnesses():
    d = read(DATA)
    record = d["transfer"]["2026"]
    result = repair(record, d["sites"]["2026"])
    assert result["eligible"] == ["CISO", "TVA"]
    assert result["useful_hours"] == [33, 20]
    assert sum(k for _, k in result["last_minute"]) == 491350
    with pytest.raises(ValueError):
        repair(record, {})


def test_power_consistency():
    cn = read(DATA)["cn"]
    e = cn["east"]
    top = sum(e["modeled_peaks_GW"])
    assert e["variants"]["original"][0] < top < e["reported_east"][0] / 100
    assert e["variants"]["preserve_energy"][3] == e["variants"]["original"][3]
    assert e["variants"]["rescale"][3] != e["variants"]["original"][3]
    assert cn["exceed"][1][3] > 2 * cn["exceed"][0][3]


def test_joint_histories():
    e = read(DATA)["cn"]["east"]
    p = [k * 100 for k in e["power_10MW"]]
    q = [k * 1000000 for k in e["energy_100GWh"]]
    for k in range(6):
        residual = [75700 * int(i == k) for i in range(5)] if k < 5 else [Q(75700, 5)] * 5
        blocks = history(p, q, residual)
        validate(p, q, 4210000, blocks)
        with pytest.raises(ValueError):
            validate(p, q, 4210001, blocks)
        with pytest.raises(ValueError):
            validate(p, [x + 1 for x in q], 4210000, blocks)
        with pytest.raises(ValueError):
            validate(p, q, 4210000, blocks[:-1])


def test_robust_location_exhaustive():
    counts = 0
    p = [4, 6, 5]
    for gap in range(1, 5):
        for budget in range(13):
            values = []
            for plan in product(range(budget + 1), repeat=3):
                if sum(plan) != budget:
                    continue
                worst = min(
                    usable(p, row, plan)
                    for row in product(*(range(m + 1) for m in p))
                    if sum(row) <= sum(p) - gap
                )
                assert worst == min(gap, min(plan))
                values.append(worst)
                counts += 1
            assert max(values) == min(gap, budget // 3)
    assert counts == 1820
