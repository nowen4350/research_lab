"""Check the projection, cache separation and registration without any network."""

import csv
import io
import json
from zipfile import ZipFile

import pyarrow.parquet as pq
import pytest

from data.funding import catalog, extract, inventory, sources
from data.funding.test_sources import AGENCY, FULL, NIH, example


def assistance(path, rows):
    text = io.StringIO()
    writer = csv.DictWriter(
        text, fieldnames=[*extract.ACTIONS, "total_obligated_amount", "assistance_type_description"]
    )
    writer.writeheader()
    for i, updates in enumerate(rows):
        writer.writerow(
            {
                "assistance_transaction_unique_key": f"test-{i}",
                "assistance_type_code": "04",
                "federal_action_obligation": "10.30",
                "action_date_fiscal_year": "2024",
                "action_date": "2023-10-04",
                "awarding_agency_code": "075",
                "total_obligated_amount": "999.00",
                **updates,
            }
        )
    return example(path, text.getvalue().encode())


def test_signed_dollars_and_scope_survive_projection(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    cache = tmp_path / "cache"
    assistance(
        raw / FULL,
        [
            {"transaction_description": 'One line,\nthen "two".'},
            {"assistance_type_code": "05", "federal_action_obligation": "-0.35"},
            {"assistance_type_code": "06", "federal_action_obligation": "200.00"},
            {"assistance_type_code": "02", "federal_action_obligation": "0.00"},
            {"assistance_type_code": "03", "federal_action_obligation": "0.00"},
        ],
    )
    example(raw / NIH, b"PMID,PROJECT_NUMBER\n111,R01AA000000\n")
    projects = "NIH-projects-2024.zip"
    example(
        raw / projects,
        (",".join(extract.PROJECTS) + "\n1,R01,1,R01AA000000,2024,,100,Example\n").encode(),
    )
    lock = sources.pin(raw)
    manifest = tmp_path / "bundle.json"
    manifest.write_bytes(sources.encode(lock))
    with catalog.connect() as db:
        with pytest.raises(FileNotFoundError):
            catalog.register(db, cache, [manifest])
        with pytest.raises(ValueError, match="Repeated"):
            catalog.register(db, cache, [manifest, manifest])
        for name, ref in lock["sources"].items():
            record = extract.build(raw, cache, name, ref)
            if name == FULL:
                assert (record["rows"], record["source_rows"]) == (4, 5)
        catalog.register(db, cache, [manifest])
        [cost] = db.sql("SELECT sum(obligation), min(agency), count(*) FROM actions").fetchall()
        assert (str(cost[0]), *cost[1:]) == ("9.95", "075", 4)
        assert db.sql("SELECT max(description) FROM actions").fetchall() == [
            ('One line,\nthen "two".',)
        ]
        assert db.sql(
            "SELECT project, pmid FROM links JOIN projects USING(project)"
        ).fetchall() == [("R01AA000000", 111)]


def test_members_and_cache_versions_are_independent(tmp_path, monkeypatch):
    name = NIH
    path = example(tmp_path / name, b"PMID,PROJECT_NUMBER\n1,old\n")
    old = sources.checked(path)
    cache = tmp_path / "cache"
    first = extract.build(tmp_path, cache, name, old)
    path.unlink()
    assert extract.build(tmp_path, cache, name, old) == first
    example(path, b"PMID,PROJECT_NUMBER\n2,new\n")
    new = sources.checked(path)
    extract.build(tmp_path, cache, name, new)
    prior = extract.part(cache, name, old)
    assert pq.read_table(prior / "data.parquet")["project"].to_pylist() == ["old"]
    with monkeypatch.context() as m:
        m.setattr(extract, "recipe", lambda: "new-recipe")
        assert extract.part(cache, name, old) != prior
        assert extract.build(tmp_path, cache, name, new)["recipe"] == "new-recipe"
    stale = json.loads((prior / "receipt.json").read_bytes())
    stale["sha256"] = "a" * 64
    (prior / "receipt.json").write_text(json.dumps(stale))
    with pytest.raises(ValueError, match="Inconsistent"):
        extract.build(tmp_path, cache, name, old)


def test_new_codes_can_occur_in_old_years_and_do_not_replace_a_named_projection(
    tmp_path, monkeypatch
):
    import pyarrow as pa

    values = ["02", "03", "04", "05", "06", *(f"F{i:03}" for i in range(1, 11))]
    assistance(tmp_path / FULL, [{"assistance_type_code": v} for v in values])
    manifest = tmp_path / "scope.json"
    lock = sources.pin(tmp_path)
    manifest.write_bytes(sources.encode(lock))
    ref = lock["sources"][FULL]
    cache = tmp_path / "cache"
    old = "b" * 64
    with monkeypatch.context() as patch:
        patch.setattr(extract, "recipe", lambda: old)
        patch.setattr(extract, "GRANTS", pa.array(values[:4]))
        assert extract.build(tmp_path, cache, FULL, ref)["rows"] == 4
    with pytest.raises(FileNotFoundError):
        extract.paths(lock, cache)
    assert extract.build(tmp_path, cache, FULL, ref)["rows"] == 6
    for profile, expected in [(old, values[:4]), (None, [*values[:4], "F001", "F002"])]:
        with catalog.connect() as db:
            catalog.register(db, cache, [manifest], projection=profile)
            codes = db.execute("SELECT assistance_type FROM actions ORDER BY 1").fetchall()
            assert [x[0] for x in codes] == expected
    with pytest.raises(ValueError, match="SHA-256"):
        extract.paths(lock, cache, projection="../other")
    old_folder = extract.part(cache, FULL, ref, projection=old)
    receipt = old_folder / "receipt.json"
    receipt.write_text(receipt.read_text().replace(old, extract.recipe()))
    with pytest.raises(ValueError, match="Inconsistent"):
        extract.paths(lock, cache, projection=old)


def test_census_checks_each_code_and_rejects_new_grant_labels(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    raw.mkdir()
    source = raw / FULL
    assistance(
        source,
        [
            {"assistance_type_description": "project grant"},
            {"assistance_type_description": "project grant"},
            {
                "assistance_type_code": "F002",
                "assistance_type_description": "COOPERATIVE AGREEMENT",
            },
            {"assistance_type_code": "06", "assistance_type_description": "Direct payment"},
        ],
    )
    lock = sources.pin(raw)
    monkeypatch.setattr(inventory, "HERE", tmp_path)
    monkeypatch.setattr(inventory, "INPUTS", ("example",))
    (tmp_path / "example-v1.json").write_bytes(sources.encode(lock))
    extract.build(raw, tmp_path / "cache", FULL, lock["sources"][FULL])
    result = inventory.inventory(tmp_path, raw=raw)
    assert result["counts"]["grant_actions"] == 3
    assert result["counts"]["f001_f002"] == 1
    assert result["codes"][FULL] == {"04": 2, "06": 1, "F002": 1}
    assert inventory.inventory(tmp_path, recorded=result) == result
    result["codes"][FULL].update({"04": 1, "F002": 2})
    with pytest.raises(ValueError, match="Scope differs"):
        inventory.inventory(tmp_path, recorded=result)
    assistance(source, [{"assistance_type_code": "F099", "assistance_type_description": "Grant"}])
    with pytest.raises(ValueError, match="Unrecognized grant"):
        inventory.census(source, sources.checked(source))


def test_description_round_trip_including_nulls(tmp_path):
    cases = [(x, y) for x in (None, "same", "other") for y in (None, "same", "other")]
    assistance(
        tmp_path / FULL,
        [
            {"transaction_description": x, "prime_award_base_transaction_description": y}
            for x, y in cases
        ],
    )
    lock = sources.pin(tmp_path)
    manifest = tmp_path / "bundle.json"
    manifest.write_bytes(sources.encode(lock))
    extract.build(tmp_path, tmp_path / "cache", FULL, lock["sources"][FULL])
    with catalog.connect() as db:
        catalog.register(db, tmp_path / "cache", [manifest])
        actual = db.sql(
            "SELECT description, base_description FROM actions ORDER BY transaction_id"
        ).fetchall()
        assert cases == actual
        assert db.table("actions").columns == list(extract.ACTIONS.values())


@pytest.mark.parametrize(
    "bad",
    [
        {"action_date_fiscal_year": "2023"},
        {"awarding_agency_code": "049"},
        {"federal_action_obligation": "invalid"},
    ],
)
def test_incomplete_csv_never_publishes_a_partition(tmp_path, bad):
    path = assistance(tmp_path / AGENCY, [bad])
    ref = sources.checked(path)
    with pytest.raises(ValueError):
        extract.build(tmp_path, tmp_path / "cache", AGENCY, ref)
    assert not list(tmp_path.rglob("receipt.json"))


def test_empty_and_multipart_sources(tmp_path):
    file = assistance(tmp_path / FULL, [])
    with pytest.raises(ValueError, match="Empty input"):
        extract.convert(file, tmp_path / "empty.parquet")
    assistance(file, [{}])
    with ZipFile(file, "a") as archive:
        member = archive.namelist()[0]
        archive.writestr(member.replace("_1.csv", "_2.csv"), archive.read(member))
    assert extract.convert(file, tmp_path / "both.parquet")["rows"] == 2
