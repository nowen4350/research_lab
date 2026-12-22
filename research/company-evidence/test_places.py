import duckdb
from places import MACROS, graph, report


def test_roles():
    with duckdb.connect() as db:
        db.execute(MACROS)
        db.execute("""
        CREATE TABLE actions AS SELECT * FROM (VALUES
          ('The Boeing Company','1','01ABC','USA','Town','WA','01234','Main','a','US','Town','WA'),
          ('THE BOEING COMPANY','1','01ABC','USA','Town','WA','01234','Main','b','US','Town','OR'),
          ('The Boeing Company','2','01ABC','USA','Town','WA','01234','Main','a',NULL,NULL,NULL),
          ('Other Boeing Company','3','02ABC','USA','Town','WA','01234','Main','a','US','Town','WA')
        ) t(label,uei,cage,country,city,region,postal,street,suite,pcountry,pcity,pregion);
        CREATE TABLE entities AS SELECT 'Town' AS city,'US-WA' AS region,'US' AS country,
           'City' AS hcity, 'US-WA' AS hregion, 'US' AS hcountry;
        CREATE TABLE marks AS SELECT 'Town' AS city, 'WA' AS region,'CA' AS country;
        """)
        graph(db)
        r = report(db)
        assert r["agreement"][1] == dict(cohort="pilot", actions=3, comparable=2, same_city=1)
        assert r["codes"][1]["multi_address"] == r["codes"][1]["multi_uei"] == 1
        assert db.sql("SELECT DISTINCT zip5 FROM sites").fetchall() == [("01234",)]
        assert db.sql("SELECT location FROM places WHERE role='owner'").fetchall() == [(None,)]
        assert any(
            x["first_role"] == "legal" and x["second_role"] == "recipient" for x in r["overlap"]
        )
