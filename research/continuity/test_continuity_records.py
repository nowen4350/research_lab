"""Which data are admissible under the prospective definitions?"""

from decimal import Decimal
from io import StringIO
from shutil import copyfile

import continuity_replay as replay
import euro
import germanium
import mirror_checks
import pytest
import reserve
import trade_mass


def test_digest_and_names(tmp_path):
    for name in replay.PROTOCOLS:
        for ext in ("-lock.json", "-protocol.md"):
            file = name + ext
            copyfile(replay.HERE / file, tmp_path / file)
    assert replay.locked(tmp_path) == 16
    text = tmp_path / "offers-protocol.md"
    text.write_text(text.read_text().replace("Prediction", "Revised prediction") + "\n")
    with pytest.raises(ValueError, match="offers"):
        replay.locked(tmp_path)
    text.unlink()
    with pytest.raises(ValueError, match="inventory"):
        replay.locked(tmp_path)


def test_altered_archive(tmp_path):
    (tmp_path / "note.txt").write_text("one")
    docs = {"note.txt": {"bytes": 3, "sha256": "0" * 64}}
    with pytest.raises(ValueError, match="note.txt"):
        replay.archive(tmp_path, docs)


def row(partner, kilos, estimated=False):
    return dict(
        netWgt=kilos,
        partnerCode=partner,
        partnerISO={0: "WLD", 56: "BEL", 842: "USA"}[partner],
        reporterISO="BEL" if partner == 842 else "USA",
        isNetWgtEstimated=estimated,
        isReported=True,
        isAggregate=False,
        fobvalue=None,
        altQty=kilos,
        isAltQtyEstimated=False,
        altQtyUnitCode=8,
    )


def test_tied_mass_and_units():
    w = row(0, 100)
    a, b = row(56, 50), row(842, 50)
    assert trade_mass.weigh([a, b, w])[0]["leaders"] == ["BEL", "USA"]
    assert trade_mass.weigh([a, b, row(0, 101)])[0]["ok"]
    for bad in (row(0, 102), row(0, 100, True), row(0, None), row(0, 100, None)):
        assert trade_mass.weigh([a, b, bad])[1] is None
    assert trade_mass.weigh([a, b, dict(w, altQtyUnitCode=1)], "altQty")[1] is None
    with pytest.raises(ValueError, match="mass"):
        trade_mass.weigh([a, b, row(0, -1)])


def test_both_world_totals_required():
    def gap(partner):
        return mirror_checks.row_gap([row(56, 100), row(0, 180)], partner, 56)

    assert gap([row(842, 110), row(0, 130)])["match"]
    assert gap([row(842, 89), row(0, 130)])["match"] is False
    assert gap([])["match"] is None
    for missing in ([row(842, 100)], [row(842, 100), row(0, 130, True)]):
        assert gap(missing)["bilateral_only"]
        assert gap(missing)["match"] is None


def test_eurostat_metadata():
    dates = {"2025-01": 0, "2025-02": 1, "2025-03": 2}
    codes = ["M", "BE", "US", euro.OXIDE, "2", "QUANTITY_IN_100KG"]
    dims = {
        k: {"category": {"index": {v: 0}}} for k, v in zip(euro.FIELDS[:-1], codes, strict=True)
    }
    dims["time"] = {"category": {"index": dates}}
    dims["product"]["category"]["label"] = {euro.OXIDE: "Antimony oxides"}
    doc = dict(
        source="ESTAT",
        id=euro.FIELDS,
        size=[1] * 6 + [3],
        dimension=dims,
        value={"0": 1.9, "1": 1.2},
        status={"1": "e"},
    )
    assert euro.series(doc, *codes[:4]) == {
        "2025-01": Decimal(190),
        "2025-02": None,
        "2025-03": None,
    }
    with pytest.raises(ValueError):
        euro.series(doc, "M", "US", "BE", euro.OXIDE)


def test_twelve_months():
    table = {f"2025-{n:02d}": Decimal(100) for n in range(1, 13)}
    full = euro.years({"2025": Decimal(1200)}, table, 2025)
    assert full is not None and len(full) == 13
    one_percent = [Decimal(1212)] + [Decimal(101)] * 12
    assert euro.classify(full, one_percent, full)["decision"] == "fail"  # HS6/8 mismatch
    assert euro.classify(one_percent, one_percent, full)["decision"] == "pass"
    assert euro.classify(full, full, full, False)["decision"] == "open"
    table.pop("2025-05")
    partial = euro.years({"2025": Decimal(1200)}, table, 2025)
    assert euro.classify(full, partial, full)["decision"] == "open"


def test_commodity_mass():
    source = "date,HS6,country,region,price,Quantity/qty,units\n202501,720293,CA,1,400,2,TNE\n"
    k, detail, info = reserve.measure(StringIO(source), 2025, 1, False)
    assert k == "HS6" and detail == {("202501", "CA", "1"): 2000}
    with pytest.raises(ValueError, match="calendar"):
        reserve.measure(StringIO(source), 2025, 2, False)
    stats = dict(unmatched=0, max_gap=1000, HS6=info, HS8=dict(info, units=["KGM"]))
    assert reserve.decision(stats, stats, 0, 2000, 1300, False) == "open"
    assert reserve.decision(stats, stats, 0, 2000, 1300, True) == "fail"
    assert reserve.decision(stats, stats, 0, 2000, 1299, True) == "pass"
    assert reserve.decision(stats, stats, 1, 2000, 1299, True) == "open"
    assert not reserve.ready(dict(stats, max_gap=1001), True)


def test_unknown_consumption():
    doc = "germanium 2019 2020 2021 2022 2023 consumption, estimated3 30,000 30,000 0 na na"
    values = germanium.series(doc, 2019, False)
    assert values["2022"] is None and values["2021"] == 0 and values["2019"] == 30000
    for source in (
        doc + " " + doc,
        doc.replace("2021", "2026"),
        doc.replace("estimated3", "estimated5"),
    ):
        with pytest.raises(ValueError):
            germanium.series(source, 2019, False)


def test_labels_must_match_table():
    doc = replay.HERE.joinpath("README.md").read_text()
    bad = doc.replace("(coding-protocol.md) | Pass", "(coding-protocol.md) | Open")
    assert bad != doc
    with pytest.raises(ValueError, match="protocol table"):
        replay.verify_decisions(bad)
