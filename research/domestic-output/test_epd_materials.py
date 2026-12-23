"""Guard the rules that turn declarations into material and plant links."""

import re
from copy import deepcopy

import pytest
from epd_materials import HERE, RECORDS, current, geography, links, plant_links, summary, verify

DOCS = RECORDS["documents"]


def doc(name):
    return deepcopy(next(d for d in DOCS if d["file"].startswith(name)))


def test_summary_matches_the_note():
    result = summary(DOCS)
    assert (result["files"], result["declarations"]) == (10, 9)
    assert result["geography"] == {"US": 7, "foreign": 1, "unknown": 1}
    assert result["us_single_plant_declarations"] == 4
    assert result["named_us_plants"] == 11
    assert [
        result[k]
        for k in (
            "numeric_rows_in_files",
            "usable_rows",
            "us_rows",
            "us_single_plant_rows",
            "us_single_plant_rows_without_conflict",
        )
    ] == [29, 17, 13, 7, 5]
    assert result["company_address_as_plant"] == {
        "right_state": 2,
        "wrong_place": 6,
        "cannot_tell": 1,
    }
    assert result["falcon_aluminum"] == {
        "implied_kg_per_km": 2045,
        "nominal_straight_kg_per_km": 2178,
        "gap_percent": -6.1,
    }
    assert result["rows_with_observed_input_origin"] == 0
    note = (HERE / "epd-materials.md").read_text()
    for number in (29, 17, 13, 7, 5):
        assert re.search(rf"\| {number} \|", note)
    assert all(d["url"] in note for d in DOCS)


def test_records_have_sources_and_page_locators():
    assert len({d["sha256"] for d in DOCS}) == len(DOCS)
    for item in DOCS:
        assert item["url"].startswith("https://")
        assert re.fullmatch(r"[0-9a-f]{64}", item["sha256"])
        fields = {a["field"] for a in item["anchors"]}
        assert {"composition", "address", "declaration"} <= fields
        assert not item["plants"] or "plant" in fields
        assert item["year"] is None or "year" in fields
        assert all(a["page"] >= 1 and a["text"] for a in item["anchors"])


def test_only_dated_single_plant_quantities_enter_the_graph():
    rows = plant_links(links(DOCS))
    assert len(rows) == summary(DOCS)["plant_links"] == 5
    assert {r["declaration"] for r in rows} == {"EPD833", "EPD11346"}
    assert all(len(r["plants"]) == 1 and r["input_origin"] is None for r in rows)
    assert len({(r["declaration"], r["input"]) for r in rows}) == len(rows)
    missing = doc("goldbond-lite") | {"year": None}
    assert plant_links(links([missing])) == []
    assert plant_links([rows[0] | {"basis": "range"}]) == []
    assert plant_links([rows[0] | {"geography": "foreign"}]) == []


def test_company_address_does_not_locate_a_plant():
    mobile = doc("srm")
    assert mobile["address"].endswith("Tennessee") and geography(mobile) == "unknown"
    assert geography(doc("kohler")) == "foreign"
    mobile["plants"] = [{"place": "Gallatin, Tennessee", "country": "US"}]
    with pytest.raises(ValueError, match="disagree"):
        geography(mobile)


def test_pooled_quantities_never_become_plant_quantities():
    pooled = links([doc("goldbond-ultra")])
    assert {r["applies_to"] for r in pooled} == {"plant group"}
    assert all(len(r["plants"]) == 3 for r in pooled)
    relabelled = doc("goldbond-ultra") | {"scope": "single_plant"}
    with pytest.raises(ValueError, match="one plant"):
        links([relabelled])


def test_randomized_and_withheld_recipes_give_no_links():
    for name in ("ccrete-v2", "srm", "knife"):
        assert links([doc(name)]) == []


def test_revision_replaces_the_earlier_file():
    first, second = doc("ccrete-v1"), doc("ccrete-v2")
    assert current([second, first]) == current([first, second]) == [second]
    with pytest.raises(ValueError, match="share one revision"):
        current([first, first])
    with pytest.raises(ValueError, match="share one revision"):
        current([first, second, first])


def test_invalid_components_can_still_balance():
    board = doc("goldbond-lite")
    board["composition"]["rows"] = [["first", -1], ["second", 612]]
    with pytest.raises(ValueError, match="Negative quantity"):
        links([board])
    toilet = doc("kohler")
    toilet["composition"]["rows"][0][1] = [52, 48]
    with pytest.raises(ValueError, match="Invalid percentage range"):
        links([toilet])


def test_emissions_and_incomplete_totals_are_rejected():
    board = doc("goldbond-lite")
    board["composition"]["unit"] = "kg CO2e"
    with pytest.raises(ValueError, match="not a material quantity"):
        links([board])
    board = doc("goldbond-lite")
    board["composition"]["rows"][0][1] += 1
    with pytest.raises(ValueError, match="do not sum"):
        links([board])
    toilet = doc("kohler")
    toilet["composition"]["rows"].pop(0)
    with pytest.raises(ValueError, match="cannot reach 100%"):
        links([toilet])


def test_missing_or_changed_document_fails(tmp_path):
    board = doc("goldbond-lite")
    with pytest.raises(FileNotFoundError):
        verify(tmp_path, [board])
    (tmp_path / board["file"]).write_bytes(b"another version")
    with pytest.raises(ValueError, match="Changed source"):
        verify(tmp_path, [board])
