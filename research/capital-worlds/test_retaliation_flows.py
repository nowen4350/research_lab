"""Audit failure modes in national items, matched observations and timing panels."""

import itertools
import json
import random
from decimal import Decimal

import pytest
from retaliation_canada import keep, panel
from retaliation_data import CA, CN
from retaliation_flows import interval
from retaliation_observations import FLOW_DIR, outcome, parse, propose, queries, read_flows, totals
from retaliation_timing import WINDOWS, periods, roster
from retaliation_valuation import recover
from trade_signal_data import US

CODE = "123456"


def record(partner, mass, year=2024):
    return dict(
        typeCode="C",
        freqCode="A",
        flowCode="M",
        customsCode="C00",
        motCode=0,
        partner2Code=0,
        period=year,
        reporterCode=CN,
        partnerCode=partner,
        cmdCode=CODE,
        aggrLevel=6,
        classificationCode="H6",
        isOriginalClassification=True,
        primaryValue=100_000,
        netWgt=mass,
        isNetWgtEstimated=False,
        altQty=mass,
        altQtyUnitAbbr="kg",
        isAltQtyEstimated=False,
        isAggregate=False,
        isReported=True,
    )


def example(u=10000, w=30000, t=7000, z=30000):
    return {
        (CN, y, CODE, s): record(s, m, y)
        for y, x, a in ((2024, u, w), (2025, t, z))
        for s, m in ((US, x), (0, a))
    }


def test_decimal_thresholds_and_missing():
    data = example()

    def measure(mode="main"):
        return outcome(data, CN, CODE, [2024], [2025], mode)

    assert measure()["full"] and measure()["loss"] and measure()["rise"]
    data[CN, 2025, CODE, US]["netWgt"] = Decimal("7000.00001")
    assert not measure()["loss"]
    assert measure("alt")["full"]
    data[CN, 2025, CODE, US]["netWgt"] = 0
    assert measure("zero") == "missing_weight"
    data[CN, 2025, CODE, US]["isAltQtyEstimated"] = True
    assert measure("alt") == "missing_weight"
    del data[CN, 2025, CODE, US]
    assert measure() == "missing_us" and measure("zero")["full"]
    del data[CN, 2024, CODE, US]
    assert measure("zero") == "missing_us"


def test_alignment_never_imputes_a_missing_year():
    data = example()
    for a, b in [
        ([2024], [2026]),
        ([2023, 2024], [2025, 2026]),
        ([202403], [202505]),
        ([], []),
        ([202401, 202401], [202501, 202501]),
    ]:
        with pytest.raises(ValueError):
            outcome(data, CN, CODE, a, b)
    assert outcome(example(w=9998), CN, CODE, [2024], [2025]) == "inconsistent"
    assert outcome(example(w=9999), CN, CODE, [2024], [2025])["full"]
    assert outcome(example(u=9999), CN, CODE, [2024], [2025]) == "small"
    assert totals(data, CN, CODE, [2021]) == "missing_world"
    with pytest.raises(ValueError):
        outcome(data, CN, CODE, [2024], [2025], "unknown")


def test_net_growth_matches_world_identity():
    rng = random.Random(248)
    for _ in range(1000):
        u, t, a, b = [rng.randint(10000, 50000) for i in range(4)]
        state = outcome(example(u, u + a, t, t + b), CN, CODE, [2024], [2025])
        assert state["loss"] == (10 * t <= 7 * u)
        assert state["full"] == (state["loss"] and u + a <= t + b)
        assert state["half"] == (state["loss"] and b - a >= (u - t) / 2)
        assert state["share_change"] == pytest.approx(t / (t + b) - u / (u + a))


def test_catalog_lock_and_query_dimensions(tmp_path):
    folder = tmp_path / FLOW_DIR
    folder.mkdir(parents=True)
    q = {"156-A": ([2024], [CODE])}
    name, *_ = next(queries(q))
    f = folder / name
    good = record(US, 25000)
    f.write_text(json.dumps({"data": [good], "count": 1}))
    ledger = propose(folder, q)
    assert len(read_flows(tmp_path, q, ledger)[0]) == 1
    with pytest.raises(ValueError):
        read_flows(tmp_path, {"156-A": ([2024], ["456780"])}, ledger)
    for bad in (
        [],
        [good, good],
        [{**good, "flowCode": "X"}],
        [{**good, "period": 2023}],
        [{**good, "partnerCode": 840}],
        [{**good, "isOriginalClassification": False}],
        [{**good, "isAltQtyEstimated": None}],
        [good] * 500,
    ):
        f.write_text(json.dumps({"data": bad, "count": len(bad)}))
        with pytest.raises(ValueError):
            parse(f, CN, 2024, [CODE])
    with pytest.raises(ValueError):
        read_flows(tmp_path, q, ledger)
    with pytest.raises(ValueError):
        list(queries({"156-A": ([2024], [CODE, CODE])}))


def test_national_partners_reconcile_to_last_dollar():
    items = {CODE + "00", CODE + "10"}
    r = dict(
        cmdCode=CODE + "00",
        typeCode="C",
        freqCode="A",
        reporterCode=CN,
        partnerCode=840,
        partnerISO="USA",
        period=2024,
        flowCode="M",
        classificationCode="H6",
        partner2Code=-1,
        motCode=-1,
        customsCode="-1",
        cifvalue=5,
        primaryValue=5,
    )
    obj = {"count": 3, "data": [r, r, {**r, "cmdCode": CODE + "10"}]}
    assert recover(items, obj, {CODE: 15}, {CODE + "00"})[CODE] == 10
    with pytest.raises(ValueError):
        recover(items, obj, {CODE: 14}, {CODE + "00"})
    r["partnerCode"] = US
    with pytest.raises(ValueError):
        recover(items, obj, {CODE: 15}, {CODE + "00"})


def test_fixed_and_varying_panels_and_exposure():
    assert len(set(itertools.chain.from_iterable(WINDOWS.values()))) == 12
    with pytest.raises(ValueError):
        roster([[CODE, CODE]])
    pairs = [["120000", "120001"], ["230001", "230002"]]
    data = {}
    for a, b in pairs:
        for k in (a, b):
            for month in range(1, 13):
                for year in (2024, 2025):
                    date = year * 100 + month
                    u = 500 if k == a and month in WINDOWS["during"] and year == 2025 else 1000
                    for i, amount in ((US, u), (0, 2000)):
                        data[CA, date, k, i] = record(i, amount)
    test = panel(data, pairs)
    assert test["fixed"]["during"]["target"]["full"] == 2
    assert test["implementation_less_flanks"]["loss"]["late"] == [1.0, 1.0, 1.0]
    assert test["implementation_less_flanks"]["share_gap"]["early"] == [-0.25, -0.25, -0.25]
    del data[CA, 202501, "120000", 0]
    alt = panel(data, pairs)
    assert alt["fixed"]["during"]["complete"] == 1
    assert alt["varying"]["during"]["complete"] == 2
    assert keep(pairs, {"120001"}) == pairs[1:]
    lost = interval(data, CA, pairs, periods("early"))
    assert lost["loss"]["all_pair_extremes"] == [-0.5, 0.5]
