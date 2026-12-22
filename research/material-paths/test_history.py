import hashlib

import duckdb
import pytest
from history import summarize
from history_files import acquire


def test_cache(tmp_path):
    target = tmp_path / "2021-00000.parquet"
    info = {"bytes": 2, "sha256": hashlib.sha256(b"ok").hexdigest()}
    with pytest.raises(FileNotFoundError):
        acquire(tmp_path, target.name, info)
    target.write_bytes(b"ok")
    assert acquire(tmp_path, target.name, info) == str(target)
    target.write_bytes(b"no")
    with pytest.raises(ValueError, match="Changed shard"):
        acquire(tmp_path, target.name, info, fetch=True)
    with pytest.raises(ValueError, match="Unexpected"):
        acquire(tmp_path, "../" + target.name, info)


@pytest.mark.parametrize("duplicate", [False, True])
def test_history(duplicate):
    with duckdb.connect() as db:
        db.execute("""CREATE TABLE history AS SELECT * FROM (VALUES
         (2021,'a','2021-11-01','The Boeing Company','Fiber placement lay-up',true),
         (2025,'b','2025-02-01','THE BOEING COMPANY','Coatings',false),
         (2025,'c','2025-01-01','Subsidiary of The Boeing Company','Curing',true),
         (2022,'d',NULL,NULL,'Welding',NULL)
        ) t(y,id,filed,applicant,title,classified)""")
        if duplicate:
            db.execute("INSERT INTO history SELECT * FROM history")
            with pytest.raises(ValueError, match="overlapping"):
                summarize(db)
            return
        result = summarize(db)
        assert result["total"] == [dict(filings=4, ids=4, names=2)]
        assert [(r["topic"], r["earlier"], r["latest"]) for r in result["comparison"]] == [
            ("coating", 0, 1),
            ("layup", 1, 0),
        ]
