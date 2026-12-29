"""Finite assignments, conservation and malformed-record tests without a private archive."""

import json
from itertools import permutations, product

import pytest
from soy_annual import trade
from soy_inputs import HERE, PRIVATE, manifest, sha, verify
from soy_routes import AR, BR, CN, US, delta, max_flow, receipts, swaps, turnover


def test_turnover_sharp_for_each_tiny_panel():
    ids = (CN, 11, 12)
    panels = [dict(zip(ids, k, strict=True)) for k in product(range(3), repeat=3)]
    tested = 0
    for a, b in product(panels, repeat=2):
        # Label each declining and growing tonne by its market. 0 is new or retired.
        d = delta(a, b)
        released = [k for k in ids for _ in range(-d[k])] + [0] * sum(d.values())
        gains = [k for k in ids for _ in range(d[k])] + [0] * (-sum(d.values()))
        if len(released) > 5:
            continue
        feasible = [
            sum(
                (i == CN or j == CN) and i != 0 and j != 0
                for i, j in zip(released, arr, strict=True)
            )
            for arr in set(permutations(gains))
        ]
        computed = turnover(
            {k: v * 1000 for k, v in a.items()}, {k: v * 1000 for k, v in b.items()}
        )
        assert computed["paired"] == [min(feasible), max(feasible)]
        tested += 1
    assert tested == 727


def test_direct_does_not_double_count_same_market():
    shifts = {US: {CN: -20, 10: 4, 11: 15}, BR: {CN: 8, 10: -8}, AR: {CN: 3, 10: -4, 11: -7}}
    assert swaps(shifts) == 7
    shifts[US][CN] = -2
    assert swaps(shifts) == 2
    shifts[US][CN] = 1
    assert swaps(shifts) == 0


def test_additional_chain_can_close_a_gap():
    shifts = {US: {CN: -3, 10: 4}, AR: {10: -4, 11: 4}, BR: {11: -4, CN: 4}}
    assert swaps(shifts) == 0 and swaps(shifts, chain=True) == 3
    with pytest.raises(ValueError, match="capacity"):
        max_flow({(1, 2): -1}, 1, 2)


def test_all_unit_direct_graphs():
    # Enumerate every possible one-tonne pair assignment on a 2x2 market.
    edges = list(product([AR, BR], [8, 9]))
    for bits in product(range(2), repeat=8):
        ua, ub, ca, cb, *lost = bits
        shifts = {US: {CN: -2, 8: ua, 9: ub}, AR: {CN: ca}, BR: {CN: cb}}
        for (i, j), v in zip(edges, lost, strict=True):
            shifts[i][j] = -v
        legal = [(i, j) for i, j in edges if shifts[i][j] < 0 and shifts[US][j] and shifts[i][CN]]
        choices = [
            len(subset)
            for length in range(3)
            for subset in permutations(legal, length)
            if len({i for i, _ in subset}) == len({j for _, j in subset}) == length
        ]
        assert swaps(shifts) == max(choices)


def test_net_receipts_and_loss_sign():
    a = {US: 4000, BR: 1000, AR: 3000}
    report = receipts(a, {US: 2000, BR: 5000})
    assert not report["full"] and report["outside"] == report["filled"] == 1
    assert receipts(a, {US: 2000, BR: 6000})["full"]
    assert receipts(a, a)["full"] is None
    with pytest.raises(ValueError):
        delta(a, {0: 99})
    with pytest.raises(ValueError):
        delta(a, {CN: -1})


def test_private_identity_and_archive(tmp_path):
    p = tmp_path / "q"
    p.write_text("q")
    spec = {"q": {"bytes": 1, "sha256": sha(p)}}
    verify(tmp_path, spec)
    p.write_text("r")
    with pytest.raises(ValueError, match="Changed"):
        verify(tmp_path, spec)
    with pytest.raises(ValueError, match="path"):
        verify(tmp_path, {"../q": spec["q"]})
    with pytest.raises(ValueError):
        verify(tmp_path, {})
    assert str(PRIVATE) == ".local/soy-trade/v1" and len(manifest("annual")) == 37
    assert ".local/" in (HERE.parents[1] / ".gitignore").read_text()


def test_customs_rejects_capped_duplicate_missing_world_and_unknown_mass(tmp_path):
    path = tmp_path / "un-156-2025.json"
    row = dict(
        typeCode="C",
        freqCode="A",
        period="2025",
        reporterCode=CN,
        partner2Code=0,
        motCode=0,
        customsCode="C00",
        primaryValue=1,
        cmdCode="120190",
        aggrLevel=6,
        isOriginalClassification=True,
        flowCode="M",
        classificationCode="H6",
        netWgt=100000,
        partnerCode=US,
        isNetWgtEstimated=False,
    )
    world = dict(row, partnerCode=0)

    def example(rows):
        path.write_text(json.dumps(dict(count=len(rows), data=rows, error=None)))
        return trade(tmp_path, CN, 2025)

    assert example([world, row])[0] == {US: 100000}
    for case in (
        [],
        [row] * 500,
        [row, row],
        [row],
        [world, dict(row, netWgt=None)],
        [world, dict(row, cmdCode="120110")],
        [world, dict(row, netWgt=99999)],
        [world, dict(row, period="2024")],
    ):
        with pytest.raises(ValueError):
            example(case)
