import io
import json
import struct
from types import SimpleNamespace
from zipfile import ZipFile

import duckdb
import pytest

from data.collections import assembly


def invented():
    return {
        "scenes": [{"nodes": [0]}],
        "nodes": [
            {"name": "Shelf\u200b", "children": [2, 1]},
            {"name": "100001_02", "mesh": 0, "translation": [0, 1, 0]},
            {"name": "100001_01", "mesh": 0, "children": [3]},
            {"name": "leg_53381", "mesh": 0},
        ],
        "meshes": [
            {
                "primitives": [
                    {"attributes": {"POSITION": 0}, "indices": 1, "material": 0},
                    {"attributes": {"POSITION": 2}, "indices": 1, "material": 0},
                ]
            }
        ],
        "accessors": [
            {"min": [0, 0, 0], "max": [1, 2, 3]},
            {"count": 6},
            {"min": [-1, 0, 0], "max": [0, 1, 1]},
        ],
        "materials": [{"name": "steel"}],
    }


def test_hierarchy_copies_and_combined_bounds():
    parts, materials = assembly.scene("shelf", invented())
    assert [(r["node"], r["parent"], r["depth"]) for r in parts] == [
        (0, None, 0),
        (2, 0, 1),
        (3, 2, 2),
        (1, 0, 1),
    ]
    assert [r["base_name"] for r in parts] == ["Shelf", "100001", "leg_53381", "100001"]
    assert [parts[1][f"size_{a}_m"] for a in "xyz"] == [2, 2, 3]
    assert parts[3]["offset_y_m"] == 1
    assert [m["triangles"] for m in materials] == [4, 4, 4]


@pytest.mark.parametrize("change", [{"scale": [2, 1, 1]}, {"children": [1]}, {"matrix": []}])
def test_unsupported_scenes_rejected(change):
    gltf = invented()
    gltf["nodes"][3].update(change)
    with pytest.raises(ValueError):
        assembly.scene("shelf", gltf)


def test_header_must_match_pinned_size():
    header = struct.pack("<4sIII4s", b"glTF", 2, 500, 40, b"JSON")
    assert assembly.header_length(header, 500) == 40
    with pytest.raises(ValueError):
        assembly.header_length(header, 501)


def test_tables_pass_declared_checks(tmp_path):
    group = assembly.groups(lambda url, checks, **kw: SimpleNamespace(checks=checks, **kw))
    source = group["assembly-v1"]["ikea"]
    with ZipFile(io.BytesIO(), "w") as archive, duckdb.connect() as db:
        for product in assembly.PRODUCTS:
            archive.writestr(f"{product}.gltf.json", json.dumps(invented()))
        assembly.materialize(db, "ikea", archive, source, tmp_path)
        for table, predicate in source.checks.items():
            assert db.sql(f"SELECT bool_and({predicate}) FROM {table}").fetchall() == [(True,)]
        assert db.sql("SELECT count(*), sum(parts) FROM products").fetchall() == [(6, 18)]
