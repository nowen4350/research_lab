"""Build a reduced ledger from tiny local ZIPs, including links outside the cohort."""

import json
from shutil import copyfile

import pytest

from data import marts
from data.funding import extract, sources
from data.funding import marts as funding
from data.funding.test_extract import FULL, NIH, assistance, example
from data.marts.build import build


def test_grant_projection_reuses_only_the_correct_years(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    raw.mkdir()
    for year in (2023, 2024, 2025):
        assistance(
            raw / FULL.replace("2024", str(year)),
            [
                {
                    "action_date_fiscal_year": str(year),
                    "award_id_fain": "R01XX000000",
                    "awarding_sub_agency_code": "7529",
                }
            ],
        )
    projects = "NIH-projects-2024.zip"
    example(
        raw / projects,
        (
            ",".join(extract.PROJECTS)
            + "\n1,R01,1,R01XX000000,2024,,100,New\n2,R01,3,R01XX000000,2024,,20,Extra\n"
            + "3,R01,5,R01YY000000,2024,,10,Other\n"
        ).encode(),
    )
    example(raw / NIH, b"PMID,PROJECT_NUMBER\n1,R01XX000000\n1,R01XX000000\n1,Outside\n2,Outside\n")
    lock = sources.pin(raw)
    for name, ref in lock["sources"].items():
        extract.build(raw, tmp_path / "cache", name, ref)
    for manifest, names in {
        "assistance": [k for k in lock["sources"] if k.startswith("FY")],
        "assistance-fy2024": [FULL],
        "nih-projects-fy2024": [projects],
        "nih-links": [NIH],
    }.items():
        (tmp_path / f"{manifest}-v1.json").write_bytes(
            sources.encode({"format": 1, "sources": {k: lock["sources"][k] for k in names}})
        )
    for file in funding.HERE.glob("*.sql"):
        copyfile(file, tmp_path / file.name)
    monkeypatch.setattr(funding, "HERE", tmp_path)
    monkeypatch.setattr(marts, "LOCKS", tmp_path)
    lookup = {"fy": 2024, "pubmed": "fixture", "years_sha256": marts.digest(b"1\t2025\n")}
    nodes, variables = funding.recipes(2024, lookup)
    years = tmp_path / "years" / f"funding-years-{lookup['years_sha256']}.tsv"
    years.parent.mkdir()
    years.write_bytes(b"1\t2026\n")
    name = "r01-2024-v1"
    with pytest.raises(ValueError, match="Changed PubMed"):
        build(name, tmp_path, tmp_path, nodes, variables)
    years.write_bytes(b"1\t2025\n")
    spec = build(name, tmp_path, tmp_path, nodes, variables)
    marts.lock_path(name).write_text(json.dumps(spec))
    with marts.open_mart(name, tmp_path, deep=True) as db:
        assert db.sql("SELECT sum(total_cost) FROM projects").fetchall() == [(120,)]
        assert db.sql("SELECT fy FROM actions").fetchall() == [(2024,)]
        assert db.sql("SELECT fy FROM adjacent ORDER BY fy").fetchall() == [(2023,), (2025,)]
        assert db.sql(
            "SELECT pmid, count(*), count(DISTINCT project) FROM links GROUP BY pmid"
        ).fetchall() == [(1, 3, 2)]
        assert db.sql("SELECT * FROM paper_years").fetchall() == [(1, 2025)]
