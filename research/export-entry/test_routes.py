import duckdb
from routes import plan


def test_market_budget_and_alternatives():
    with duckdb.connect() as db:
        db.execute("""
        CREATE TABLE flows AS FROM (VALUES
            (2015,1,2,'300401',9000000),
            (2015,1,3,'300401',2000000),
            (2015,1,4,'300401',2000000),
            (2015,1,5,'300401',1000000),
            (2015,1,6,'300402',500000),
            (2015,1,7,'300402',600000),
            (2015,8,6,'300401',800000),
            (2015,8,1,'300401',900000),
            (2016,1,2,'300401',10000000)
        ) t(yr,buyer,seller,item,usd)
        """)
        assert plan(db)["markets"] == 2
        assert db.execute(
            "SELECT direct,global_links,adjacent FROM plans ORDER BY yr"
        ).fetchall() == [([3, 4, 5], [6], [3, 4, 6]), ([], [], [])]
