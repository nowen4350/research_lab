"""Independent checks of time, information and exact LP witnesses."""

from copy import deepcopy
from fractions import Fraction as Q

import pytest
from assurance import OUT as DELIVERY
from assurance import PROOFS, assess, schedules
from reproduction import cutoff
from transition import (
    OUT,
    WITNESSES,
    Pathway,
    Program,
    audit,
    cases,
    dot,
    program,
    put,
    solve_tight,
    take,
)

from data.evidence import read


def test_joint_programs():
    archive = read(WITNESSES)
    table, repeat = audit(cases(), archive)
    assert table == read(OUT)
    assert archive == repeat and len(archive) == 27
    assert sum(map(len, archive.values())) == 162
    for name, spec in cases().items():
        full, lo, hi, f, u, secured, insured = map(Q, table["cases"][name]["exact"])
        assert f + u <= insured <= secured <= full
        assert (f <= hi and lo <= full - u) == (secured == full)
        if spec.closed:
            assert lo == f == hi
        if len(set(spec.stock[:2])) == len(set(spec.stock[2:])) == 1 and not spec.power:
            effort = Q(1, 2) if spec.spread else Q(5, 6) + 2 * spec.design
            growth = (Q(9, 10) + 1 / (10 * effort)) ** spec.rounds
            assert (f, u) == (growth * spec.stock[0], growth * spec.stock[2])


def test_physical_timing():
    one = program(Pathway(lag=1, rounds=3), floors=(1, 2), insured=True, honor=(Q(1, 2), Q(1, 4)))
    assert len(set(one.names)) == len(one.names)

    def indices(output):
        j = one.names.index(output)
        return [row for row, rhs in one.rows if row.get(j) == 1 and not rhs]

    send = one.names.index(("produce", 0, 0, 2))
    assert all(send not in c for c in indices(("stock", 1, 2)))
    assert any(c.get(send) == Q(-3, 5) for c in indices(("stock", 2, 2)))
    # A shipment begun before the stop can contribute at the old landing date.
    assert any(c.get(send) == Q(-3, 20) for c in indices(("home", 1, 1, 1, 2)))
    later = one.names.index(("produce", 1, 0, 2))
    assert all(later not in c for c in indices(("home", 1, 1, 2, 2)))
    assert any(c.get(later) == Q(-3, 20) for c in indices(("home", 1, 2, 2, 2)))
    assert ("produce", 2, 0, 2) not in one.names
    assert ("produce", 2, 0, 1) in one.names
    assert program(Pathway(rounds=3, lag=3)).names == program(Pathway(rounds=3, closed=True)).names


def test_contingencies_and_first_shipment():
    book = read(PROOFS)
    result, proofs = assess(book)
    assert result == read(DELIVERY) and proofs == book and len(book) == 63
    doors = 0
    for (label, obj, _, alone), proof, row in zip(
        schedules(), proofs, result["checks"], strict=True
    ):
        spec = cases()[label[0]]
        if label[-1] != "1" or spec.spread:
            continue
        bound = cutoff(spec.design, spec.lag, Q(9, 10) if spec.age_in_transit else Q(1))
        permitted = Q(label[1]) * Q(label[2]) >= bound
        assert (Q(row[4]) > alone) == permitted
        x = take(proof[0], len(obj.names))
        shipped = sum(
            v
            for i, v in x.items()
            if obj.names[i][0] == "produce" and obj.names[i][2] != obj.names[i][3] // 2
        )
        assert bool(shipped) == permitted
        doors += 1
    assert doors == 41


def test_exact_checks_fail_closed():
    obj = Program(["A", "B"], [({0: 1, 1: 1}, Q(1)), ({1: 2}, Q(1))], {0: 1, 1: 2})
    x = put({0: Q(1, 2), 1: Q(1, 2)})
    y = put({0: Q(1), 1: Q(1, 2)})
    assert obj.verify((x, y)) == Q(3, 2)
    delta = Q(1, 10**40)
    for bad in (
        (put({0: Q(1, 2) + delta, 1: Q(1, 2)}), y),
        (x, put({0: 1, 1: Q(1, 2) - delta})),
        (x, put({0: 1, 1: Q(1, 2) + delta})),
        (x, x),
        (x, []),
        ([], y),
    ):
        with pytest.raises(ValueError):
            obj.verify(bad)
    for term in ([[0, "1/2"], [0, "1/2"]], [[0, 1.0]], [[True, "1"]], [[2, "1"]], [[0, "-1"]]):
        with pytest.raises(ValueError):
            take(term, 2)
    for invalid in ([], [({0: 1}, 1)], [({0: 1}, 1), ({0: 1}, 2)]):
        with pytest.raises(ValueError):
            solve_tight(invalid, {0, 1})


def test_program_population():
    for candidate in ({}, {"extra": []}, {"isolated": []}, {"isolated": [[]] * 7}):
        with pytest.raises(ValueError):
            audit({"isolated": cases()["isolated"]}, candidate)
    with pytest.raises(ValueError):
        assess([])
    proof = deepcopy(read(WITNESSES)["M_loss"][1])
    with pytest.raises(ValueError):
        program(cases()["H_loss"]).verify(proof)
    with pytest.raises(ValueError):
        program(Pathway(), insured=True)
    with pytest.raises(ValueError):
        program(Pathway(), variable_floor=True)
    with pytest.raises(ValueError):
        program(Pathway(), honor=(0, Q(101, 100)))
    for args in (
        dict(lag=-1),
        dict(lag=0.5),
        dict(rounds=0),
        dict(design=0.01),
        dict(u=2),
        dict(power=(2, -1)),
        dict(stock=(1, 2, 0, 1)),
    ):
        with pytest.raises(ValueError):
            Pathway(**args)


def test_rational_pivot():
    for a in range(1, 14):
        for b in range(1, 8):
            rows = [({0: Q(1, a), 1: 1}, a), ({0: -1, 1: b}, 2 * b)]
            x = solve_tight(rows, {0, 1})
            assert all(dot(coeff, x) == rhs for coeff, rhs in rows)
            assert solve_tight(rows[::-1], {1, 0}) == x
