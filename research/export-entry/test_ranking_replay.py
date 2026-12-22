"""Replay a small invented Atlas against digests computed by the code before policies had names."""

import hashlib
import json
import shutil

import atlas_data
import duckdb
import precision
import product_leads
import pytest
import threshold

ATLAS = """
CREATE TABLE hs92_country_product_year_4 AS
SELECT c::INTEGER country_id, y::INTEGER AS year,
    lpad((s*100+p)::VARCHAR,4,'0') product_hs92_code,
    (((c*37+s*11+p*29+y*17)%113)/80.0)::DOUBLE export_rca,
    (0.55+((c*19+s*23+p*3+y)%45)/100.0)::DOUBLE distance,
    (((c*31+s*5+p*43+y*13)%90)*30000)::BIGINT export_value
FROM range(1,9) a(c), range(1995,2025) b(y), (VALUES (30),(61),(90)) d(s), range(1,15) e(p)
WHERE (c*3+s+p*7+y*5)%29<>0;
CREATE TABLE hs92_country_year AS
SELECT c::INTEGER country_id, y::INTEGER AS year, (c*c*3000000000+y)::BIGINT export_value
FROM range(1,9) a(c), range(1995,2025) b(y);
"""
# From e860d81 on the same tables.
DECISIONS = {
    "leads": "766416280ceded2fd0737d2ff4844ea75deca195bd404d1a106f93b25bd82683",
    "threshold": "acb82bc8b470b66508fc4b2e1d14e8421bdb3996440044d3c3e0cbe36a1e8a50",
    "precision": "c36e4c3ed1c6670f39a1d26785649ada5bb6910525db6852e25d71239e4aec79",
}
REPORTS = {
    "leads": "133671b460b6719c564d58ee1c106b45afd3986b9bab7f0918ffd071b31d47f2",
    "threshold": "331b8d54de24800bffa62cde35f92551959e29405ac8de672d2cce6fc9d125e3",
}


def digest(value):
    return hashlib.sha256(json.dumps(value).encode()).hexdigest()


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "atlas.duckdb"
    with duckdb.connect(str(path)) as source:
        source.execute(ATLAS)
    monkeypatch.setattr(atlas_data.cache, "database", lambda root, lock: path)
    study = tmp_path / "study"
    study.mkdir()
    for name in ("leads-protocol.md", "threshold-protocol.md"):
        shutil.copy(atlas_data.HERE / name, study)
    for module in (product_leads, threshold):
        monkeypatch.setattr(module, "HERE", study)
    with duckdb.connect(config={"threads": 1}) as db:
        yield db


def test_named_policies_reproduce_positional_rankings(db):
    def reset():
        db.execute("DROP TABLE panel")
        db.execute("DETACH base")

    study = product_leads.HERE
    lock, decisions = product_leads.freeze(db)
    assert lock["decisions"] == DECISIONS["leads"]
    assert list(lock) == ["protocol", "queues", "decisions"]
    leads = product_leads.report(decisions, baseline="industry", contrast="shared")
    assert digest(leads) == REPORTS["leads"]
    (study / "leads-lock.json").write_text(json.dumps(lock))
    (study / "leads.json").write_text(json.dumps(leads))

    reset()
    lock, items = threshold.reference(db)
    assert (lock["products"], lock["decisions"]) == (922, DECISIONS["threshold"])
    assert digest(threshold.score(items)) == REPORTS["threshold"]

    reset()
    lock, _ = threshold.reference(db, precision.tiebreak, "precision-lock.json")
    assert lock["decisions"] == DECISIONS["precision"]
    assert list(lock) == ["queues", "products", "decisions", "protocol"]

    reset()
    with pytest.raises(ValueError, match="order"):
        threshold.reference(db, precision.tiebreak)


def test_cannot_mix_policies_in_a_single_ranking(db):
    lock, _ = product_leads.freeze(db)
    (product_leads.HERE / "leads-lock.json").write_text(json.dumps(lock))
    db.execute("DROP TABLE panel")
    db.execute("DETACH base")

    def mixed(rows, rates):
        ordinary = threshold.queues(rows, rates)
        return [precision.Controls(*ordinary[0]), *ordinary[1:]]

    with pytest.raises(ValueError, match="changed within"):
        threshold.reference(db, mixed)
