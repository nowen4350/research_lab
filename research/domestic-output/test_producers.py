"""Keep the three producer records complete and consistent with the published screen."""

import json
import re
from datetime import date

import pytest
from producers import HERE, RECORDS, verify

PRODUCTS = {p["hs92"]: p for p in RECORDS["products"]}
# Settled before this sample: magnesium stopped, refrigerator-freezers continued.
EARLIER = {"810411", "841810"}


def test_every_sampled_product_has_a_record():
    assert len(RECORDS["products"]) == 3
    assert set(PRODUCTS) == {"850422", "761410", "691010"}


def test_confirmed_needs_a_plant_and_dated_evidence_in_the_window():
    first, last = RECORDS["window"]
    for product in PRODUCTS.values():
        assert product["status"] in {"confirmed", "unresolved"}
        assert product["missing"] and product["inference"] and product["evidence"]
        for item in product["evidence"]:
            assert date.fromisoformat(item["dated"]) <= date.fromisoformat(
                RECORDS["reviewed_through"]
            )
            assert item["locator"] and item["url"].startswith("https://")
            assert re.fullmatch(r"[0-9a-f]{64}", item["sha256"])
        if product["status"] == "confirmed":
            assert product["producer"] and product["place"]
            observed = {
                date.fromisoformat(e["as_of"]).year for e in product["evidence"] if e["as_of"]
            }
            assert observed and set(product["years"]) == observed
            assert all(first <= year <= last for year in observed)
        else:
            assert product["years"] == []
            assert product["producer"] is None and product["place"] is None


def test_note_and_unresolved_count_match_the_records():
    screen = json.loads((HERE / "result.json").read_text())
    reversed_codes = {r["code"] for r in screen["trade"]["reversals"]}
    confirmed = {c for c, p in PRODUCTS.items() if p["status"] == "confirmed"}
    assert set(PRODUCTS) | EARLIER <= reversed_codes
    assert len(reversed_codes - EARLIER - confirmed) == 10
    readme = (HERE / "README.md").read_text()
    assert "Ten other products remain unresolved" in readme
    assert "the 10 unresolved products" in readme
    note = (HERE / "producers.md").read_text()
    for code, product in PRODUCTS.items():
        row = next(line for line in note.splitlines() if line.startswith(f"| {code} |"))
        assert product["status"].capitalize() in row
        assert all(e["url"] in note for e in product["evidence"])


def test_missing_or_wrong_document_fails(tmp_path):
    with pytest.raises(FileNotFoundError):
        verify(tmp_path)
    (tmp_path / "691010-1.pdf").write_bytes(b"wrong version")
    with pytest.raises(ValueError, match="691010-1"):
        verify(tmp_path)
