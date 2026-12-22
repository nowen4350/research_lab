import io
import json
from zipfile import ZipFile

import duckdb
import pytest

from data.collections import batpac, inventory_lca, revisions


def test_bmu_preserves_negative_offset():
    page = "Table 7.1. Reference costs and amounts\n(Mvehicle)\n"
    page += "\n".join(f"part {i} 1.01 1,000 0.9 0 1 -2 1" for i in range(29))
    rows = batpac.components(page)
    assert rows[0]["asic_offset"] == -2 and rows[-1]["volume_basis"] == 1000
    with pytest.raises(ValueError):
        batpac.components(page.split("part 28")[0])


def test_only_integer_industry_codes():
    assert revisions.code(111110.0) == "111110"
    with pytest.raises(ValueError):
        revisions.code(111110.1)


def test_inventory_preserves_provider_and_reference():
    ref = {"@id": "id", "name": "item"}
    exchange = {
        "flow": ref,
        "flowProperty": ref,
        "unit": ref,
        "amount": 1,
        "internalId": 1,
        "isInput": False,
        "isQuantitativeReference": True,
    }
    process = {
        **ref,
        "processType": "UNIT_PROCESS",
        "version": "1",
        "exchanges": [
            exchange,
            {
                **exchange,
                "internalId": 2,
                "isInput": True,
                "isQuantitativeReference": False,
                "defaultProvider": {"@id": "other"},
            },
        ],
    }
    with ZipFile(io.BytesIO(), "w") as archive, duckdb.connect() as db:
        archive.writestr("processes/a.json", json.dumps(process))
        archive.writestr("flows/a.json", json.dumps({**ref, "flowType": "PRODUCT_FLOW"}))
        archive.writestr(
            "unit_groups/a.json", json.dumps({**ref, "units": [{**ref, "conversionFactor": 1}]})
        )
        inventory_lca.materialize(db, archive)
        assert db.sql(
            "SELECT is_reference,provider_id FROM exchanges ORDER BY ordinal"
        ).fetchall() == [(True, None), (False, "other")]
        archive.writestr("flows/b.json", json.dumps(ref))
        with pytest.raises(ValueError, match="Duplicate"):
            list(inventory_lca.records(archive, "flows"))
