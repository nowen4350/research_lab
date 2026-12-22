import duckdb
from registry_study import HERE, report


def test_identity_domains():
    with duckdb.connect() as db:
        db.execute("""
        CREATE TABLE facilities AS SELECT '01' registry_id,'WA' state_code,'RENTON' city_name;
        CREATE TABLE industry AS SELECT '01' registry_id, '123456' naics_code;
        CREATE TABLE tri AS SELECT * FROM (VALUES
          ('01','T','THE BOEING CO','123456'),('01','T','THE BOEING CO','123456'),
          ('02','U','A','111111')) t(registry_id,facility_id,company,naics);
        CREATE TABLE npri AS SELECT '01' facility_id,'A' company,'123456' naics;
        CREATE TABLE municipal AS SELECT * FROM (VALUES
          ('Beijing','air','district','plant','911000000000000001'),
          ('Beijing','water','district','plant','911000000000000001'),
          ('Shanghai','air','district','X',NULL)) t(city,category,district,label,registration);
        CREATE SCHEMA reg;
        CREATE TABLE reg.lei2 AS SELECT * FROM (VALUES
          ('L','911000000000000001','X','CN','RA000092'),
          ('S','911000000000000001','Y','CN','OTHER'))
          t(lei,registry_id,legal_name,jurisdiction,authority);
        """)
        db.execute((HERE / "registry_graph.sql").read_text())
        result = report(db)
        assert result["china"][0]["matched"] == 1
        assert result["china"][0]["also_exact"] == 0
        assert result["candidates"] == [dict(city="Shanghai", exact_names=1, leis=1)]
        assert result["us_reports"][0]["linked_tri"] == 1
        assert result["us_reports"][0]["tri_ids"] == 2
        assert db.sql("SELECT count(*) FROM registry_edges WHERE kind='tri_id'").fetchall() == [
            (1,)
        ]
        assert db.sql(
            "SELECT count(DISTINCT dst) FROM registry_edges WHERE kind='industry'"
        ).fetchall() == [(2,)]
