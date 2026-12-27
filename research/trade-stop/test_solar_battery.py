"""Small independent checks, including days where total materials are misleading."""

import hashlib
import json
from fractions import Fraction as Q
from itertools import product
from string import Formatter

import pytest
import solar_battery as model
from solar_battery_replay import verify_file


def dispatch(order, stock, incumbent, extra, delay):
    # All physical amounts scaled by 180 to use integer per-day receipts.
    stock *= 180
    unfilled = 0
    for day in range(180):
        stock += incumbent
        if day >= delay:
            stock += extra
        done = min(stock, order)
        stock -= done
        unfilled += order - done
    return Q(unfilled, 180)


def test_loss_equals_daily_dispatch():
    for amounts in product(range(5), repeat=4):
        for day in (0, 1, 40, 90, 126, 179, 180):
            assert model.loss(*amounts, day) == dispatch(*amounts, day)


def test_delay_and_excess_flow():
    # All 180 needed units arrive by the end. The first 60 slots still go idle.
    assert model.loss(180, 30, 0, 300, 90) == 60
    assert model.last_delay(180, 30, 0, 300) == 30
    assert model.last_delay(180, 30, 0, 149) is None
    assert model.last_delay(180, 0, 180, 0) == 180
    for args in [(1, -1, 0, 0, 0), (1, 0, 0, 0, -1), (1, 0, 0, 0, 181)]:
        with pytest.raises(ValueError):
            model.loss(*args)


def test_factory_order_and_two_priority_cutoffs():
    solar = model.results()["solar"]
    assert solar["order_gw"] == Q(22_779_446 * 180, 365_000_000)
    assert solar["spring_order_gw"] == Q(7_377_432 * 2, 10**6)
    days = solar["priority_loss_gw_by_delay"]
    assert days["40"] == 0 < days["41"]
    assert solar["last_delay_days"] == 40
    assert days["0"] < solar["tripled_request_loss_gw"] < solar["order_gw"] / 2 < days["180"]
    assert 2 < solar["georgia_days_to_stay_at_half_loss"] < 3
    assert solar["loss_with_extra_georgia_gw"] < solar["order_gw"] / 2
    basis = solar["by_wafer_basis"]
    assert basis["output"]["pro_rata_loss_gw"] == days["180"]
    assert basis["printed_share"]["spring_priority_loss_gw"] > 0
    assert basis["nameplate"]["spring_priority_loss_gw"] == 0


def test_missing_receipts_or_distinct_opening_stock():
    pv = model.results()["solar"]
    ordinary = pv["priority_loss_gw_by_delay"]["180"]
    distinct = pv["loss_if_separate_opening_stock_gw"]
    assert pv["q1_unexplained_gw"] == Q(4_111_565, 10**6) - Q(32, 10) * Q(90, 365)
    assert ordinary - distinct == pv["q1_unexplained_gw"] > pv["extra_stock_for_half_gw"]
    assert distinct < pv["order_gw"] / 2 < ordinary


def test_different_series_never_become_usable_supply():
    data = json.loads(model.MANIFEST.read_text(), parse_float=Q)["files"]
    prior = json.loads((model.ADV / "stages-result.json").read_text())
    pv = model.solar(data, prior)
    assert pv["unexplained_shipments_kw"] == 954_527
    data["protect.pdf"]["facts"]["entry_kw"] *= 2
    prior["imports"]["202512"]["cells"]["china_w"] = 0
    assert pv["priority_loss_gw_by_delay"] == model.solar(data, prior)["priority_loss_gw_by_delay"]
    data["aam.pdf"]["facts"]["imports_klb"] = 0
    assert (
        model.battery(data)["loss_million_by_usable_pct"]
        == (model.results()["battery"]["loss_million_by_usable_pct"])
    )


def test_grade_and_unit_thresholds():
    b = model.results()["battery"]
    assert b["order_million"] == 1026
    assert b["order_t"] == Q(6845 * 221 * 1026, 100_000)
    grams = b["g_per_cell_at_zero_stock_parity"]
    assert grams["market"] < b["graphite_g_per_cell"] < grams["forms"]
    rows = b["loss_million_by_usable_pct"]
    assert rows["100"]["30"] == 0 < rows["100"]["31"]
    assert rows["100"]["90"] == 342 < 513 < rows["50"]["90"] < rows["0"]["90"] == 855
    assert b["g_per_cell_at_half_loss"] * 342 == b["shipment_t_by_basis"]["forms"] / 4


def test_minimum_direct_share():
    tables = model.results()
    for sample, order, stock in [
        ("solar", Q(22_779_446 * 180, 365_000_000), Q(2_104_158, 10**6)),
        ("battery", 1026, 171),
    ]:
        direct = tables[sample]["direct_share_pct_for_half_loss"] / 100
        assert model.loss(order, stock, order * (1 - direct)) == order / 2
        assert model.loss(order, stock, order * (1 - direct / 2)) < order / 2


def test_probes_cover_all_direct_transcriptions():
    files = json.loads(model.MANIFEST.read_text())["files"]
    assert len(files) == 13
    for source in files.values():
        fields = {
            name
            for probes in source["probes"].values()
            for probe in probes
            for _, name, _, _ in Formatter().parse(probe)
            if name
        }
        assert fields == set(source.get("facts", {}))
    model.check()


def test_replay_rejects_bad_digest_or_reading(tmp_path):
    path = tmp_path / "fixture.htm"
    raw = b"<p>5.7&nbsp;million</p>"
    path.write_bytes(raw)
    item = {
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "facts": {"count": 5.7},
        "probes": {"0": ["{count} million"]},
    }
    assert verify_file(path, item) == 1
    item["facts"]["count"] = 6
    with pytest.raises(ValueError, match="passage"):
        verify_file(path, item)
    path.write_bytes(raw.upper())
    with pytest.raises(ValueError, match="Digest"):
        verify_file(path, item)
