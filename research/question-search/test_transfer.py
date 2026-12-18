import json
from hashlib import sha256

import materials
import pytest
from commitment import HERE, require_same_index
from measure import transfer


def test_long_fields_never_written(monkeypatch, tmp_path):
    upstream = b"""<topics><topic number="1" type="test" extra="private"><note>private</note>
        <description>private</description><summary> a &amp; b </summary>
        <diagnosis>private</diagnosis></topic></topics>"""
    monkeypatch.setattr(materials.subprocess, "check_output", lambda _: upstream)
    text = b'<topics><topic number="1" type="test"><summary>a &amp; b</summary></topic></topics>'
    pins = {materials.TRANSFER: sha256(text).hexdigest()}
    with pytest.raises(ValueError, match="upstream"):
        materials.checked(tmp_path, pins, fetch=True)
    assert not list(tmp_path.iterdir())
    monkeypatch.setattr(materials, "ORIGINAL", sha256(upstream).hexdigest())
    materials.checked(tmp_path, pins, fetch=True)
    assert [p.read_bytes() for p in tmp_path.iterdir()] == [text]


def test_reject_changes_to_the_reference_index():
    base = json.loads((HERE / "commitment.json").read_text())
    require_same_index(base | {"input_sha256": materials.pins(True)})
    for name in ("snapshot", "software", "coverage", "input_sha256"):
        with pytest.raises(ValueError, match="original index"):
            require_same_index(base | {name: {}})


def test_report_each_stage_even_for_unreachable_cases():
    rows = []
    g = {}
    for i, kind in enumerate(materials.NEEDS, 1):
        order = [1, 2, 3, 4, 5, 6]
        orders = dict(summary=order, question=order[::-1], citations=order, wrong=order)
        rows.append(dict(year=2016, topic=i, kind=kind, orders=orders))
        g[2016, i] = {p: 0 for p in range(1, 7)} | {i + 5: 2}
    result = transfer(rows, g, set(range(1, 7)), set(range(1, 8)))
    assert result["repeated_advantage"] and result["robust_to_missing"]
    assert result["without_known_index_match"]["cases"] == 2
    c = result["coverage"]
    assert c["definite_pairs"] == 3 and c["definite_pairs_eligible"] == 2
    assert c["cases_with_available_definite"] == 1
    assert c["definite_pairs_in_five"] == dict(question=1, summary=0, citations=0, wrong=0)
    assert result["by_question"]["test"]["cases"] == 1
    rows[0]["orders"]["wrong"] = rows[0]["orders"]["question"]
    assert not transfer(rows, g, set(range(1, 7)), set(range(1, 8)))["repeated_advantage"]
    with pytest.raises(ValueError, match="Unexpected transfer"):
        transfer(rows, g, set(range(1, 9)), set(range(1, 8)))
