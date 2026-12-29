"""Small checks in the ordinary locked environment. No scientific dependencies."""

import json
import subprocess
from datetime import date

import objection_archive as arc
import objection_inputs as oi
import pytest


def test_existing_private_ignore_and_guard(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_bytes((oi.HERE.parents[1] / ".gitignore").read_bytes())
    for suffix in ("docket/x.bin", "inputs/forms.tar.xz", "work/private.jsonl", "RUN.md"):
        subprocess.run(["git", "check-ignore", "-q", arc.LOCAL / suffix], cwd=tmp_path, check=True)
    with pytest.raises(ValueError, match="private"):
        arc.private(oi.HERE / "objection-publish.json")


def test_corrupt_core(tmp_path):
    folder = tmp_path / oi.PREFIX
    folder.mkdir(parents=True)
    (folder / "old.zip").write_bytes(b"test")
    with pytest.raises(ValueError, match="Wrong source"):
        oi.checked(tmp_path, "old.zip")


def test_portal_names_and_dates():
    raw = '{"FIRM, INC.",STEEL,1122019,"B",STEEL,12312019,"B",STEEL,12312019}'
    assert oi.parse_marks(raw) == [("FIRM, INC.", "1122019"), ("B", "12312019"), ("B", "12312019")]
    assert oi.parse_marks("") == []
    assert oi.mark_dates("1122019") == [date(2019, 1, 12), date(2019, 11, 2)]
    assert oi.mark_dates("2292020") == [date(2020, 2, 29)]
    assert not oi.mark_dates("2292019")
    assert oi.seller_name("  UNITED  STATES Steel CORPROATION ") == arc.SELLERS[1]
    assert oi.seller_name("United States Steel Subsidiary") not in arc.SELLERS


@pytest.mark.parametrize("bad", ["a", "{A,STEEL}", "{A,ALUMINUM,112020}"])
def test_fail_closed_on_portal_change(bad):
    with pytest.raises(ValueError, match="portal|triple"):
        oi.parse_marks(bad)


def test_units_and_missing():
    data = dict.fromkeys(oi.PRE)
    data.update(
        id=arc.key(3),
        posted_date="4/7/2018",
        received_date="4/4/2018",
        hts=7207120050,
        total_amount="5000",
        percent=0.8,
        origin_1="China",
        origin_2="Japan",
        quantity_1=2300,
        quantity_2=2700,
    )
    old = oi.request(data)
    assert old.china and not old.sole_china and old.tonnes == 5
    assert old.code == "7207120050" and old.day.day == 7 and old.doc == 3
    assert old.portions[0] == ("CHINA", 2300)
    data.update(id=3, percent=80, origin_2="-999", quantity_2=-999)
    new = oi.request(data, portal=True)
    assert new.sole_china and new.unavailable == old.unavailable and new.day.day == 4
    assert new.portions[1][1] is None
    assert oi.number("-999") is oi.number("nan") is None
    assert oi.number(0) == 0 and not oi.hts(7207120050.99)
    assert oi.request(dict(data, percent=700), portal=True).unavailable is None


def test_projection_does_not_keep_test_labels(tmp_path, monkeypatch):
    monkeypatch.setattr(oi, "private", lambda p: p)
    heads = ["id", "received_date", "objections", "approved", "explanation", "company"]
    source = [
        (heads, [1, "12/1/2019", "past", 1, "foo", "buyer"]),
        (heads, [2, "1/1/2020", "future", 1, "secret", "buyer2"]),
        (heads, [3, "4/2/2020", "excluded", 1, "other", "buyer3"]),
    ]
    monkeypatch.setattr(oi, "portal_rows", lambda _: iter(source))
    path = tmp_path / "x"
    oi.project(None, path, "portal")
    dev, menu = list(oi.rows(path))
    assert dev["objections"] == "past" and menu["company"] == "buyer2"
    assert [menu[k] for k in heads[2:5]] == [None] * 3
    assert "future" not in path.read_text() and "excluded" not in path.read_text()
    oi.project(None, path, "portal", reveal=True)
    assert [row["objections"] for row in oi.rows(path)] == ["future"]


def test_sample_and_receipts(tmp_path, monkeypatch):
    recs = [(1, "7207120050", 100, 3, arc.SELLERS[1]), (2, "7207120050", 50, 4, "OTHER")]
    assert arc.select(recs) == [1, 2, 3]
    extras = [(n, "7300000000", n, 1000 + n, arc.SELLERS[0]) for n in range(137)]
    docs = arc.select(extras)
    assert len(docs) == 130 and docs[-100:] == list(range(1037, 1137))
    assert docs == arc.select(extras[::-1])
    monkeypatch.setattr(arc, "private", lambda p: p)
    raw = b"PK\x03\x04sample"
    (tmp_path / (arc.key(1) + ".bin")).write_bytes(raw)
    for rec in [[1, "zip", len(raw), arc.sha(raw)], [2, "http_403", 0, None]]:
        (tmp_path / (arc.key(rec[0]) + ".json")).write_text(json.dumps(rec))
    target = tmp_path / "example.tar.xz"
    arc.pack(tmp_path, [1, 2], target)
    assert list(arc.unpack(target, [1, 2])) == [(1, "zip", raw), (2, "http_403", None)]
    with pytest.raises(ValueError, match="selection"):
        list(arc.unpack(target, [1]))
    (tmp_path / (arc.key(1) + ".bin")).write_bytes(raw + b"!")
    with pytest.raises(ValueError, match="attachment"):
        arc.pack(tmp_path, [1, 2], tmp_path / "other.tar.xz")
