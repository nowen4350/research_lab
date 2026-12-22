import hashlib
from io import BytesIO
from zipfile import ZipFile

import duckdb
import pytest

from data.collections import atlas, cache, catalog, release

NAME = "hs92_country_product_year_4.csv"
CSV = b"year,product_hs92_code,export_rca,export_value\n2024,0101,0.5,1200\n"
FILE = dict(id=1, doi="DVN/T4CHWJ", size=len(CSV), md5=hashlib.md5(CSV).hexdigest())


@pytest.mark.parametrize("body", [CSV[:-1], CSV + b"x", CSV.replace(b"0101", b"0102")])
def test_dataverse_integrity(tmp_path, body):
    with pytest.raises(ValueError, match="published size|content changed"):
        atlas.pack(BytesIO(body), tmp_path / "bad.zip", dict(name=NAME, **FILE))


def test_atlas_pin_and_replay(tmp_path, monkeypatch):
    monkeypatch.setattr(atlas, "files", lambda: {NAME: FILE})
    group = "atlas-v1"
    sources = atlas.groups(catalog.Source)[group]
    monkeypatch.setitem(catalog.GROUPS, group, sources)
    key = NAME[:-4]
    monkeypatch.setattr(atlas, "urlopen", lambda request, timeout: BytesIO(CSV))
    lock = cache.refresh(tmp_path, None, [], group)
    assert lock["counts"] == {key: 1}
    release.validate(lock)
    warm = cache.database(tmp_path, lock)
    with duckdb.connect(str(warm), read_only=True) as db:
        assert db.execute(f"FROM {key}").fetchall() == [(2024, "0101", 0.5, 1200)]
    cold = tmp_path / "cold"
    cold.mkdir()
    cache.database(cold, lock, cache.verified_files(tmp_path, lock))
    with ZipFile(tmp_path / "other.zip", "w") as archive:
        archive.writestr(NAME, CSV.replace(b"0101", b"0102"))
    with (
        ZipFile(tmp_path / "other.zip") as archive,
        duckdb.connect() as db,
        pytest.raises(ValueError, match="digest"),
    ):
        atlas.materialize(db, key, archive, sources[key], tmp_path)
