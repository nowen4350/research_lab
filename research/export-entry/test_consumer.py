import duckdb
from consumer import events, freeze


def test_history_reaches_dormant_partner_and_excludes_leader():
    with duckdb.connect() as db:
        db.execute("""
        CREATE TABLE supply AS FROM (VALUES
            (2013,1,6,'420201',7000000),
            (2013,1,3,'420201',8000000),
            (2015,1,2,'420201',7000000),
            (2015,1,3,'420201',2000000),
            (2015,1,4,'420201',1000000),
            (2015,1,5,'420201',500000)
        ) t(yr,buyer,seller,item,usd)
        """)
        assert freeze(db)["markets"] == 1
        assert db.execute("SELECT leader,direct,past,dormant FROM markets").fetchone() == (
            2,
            5,
            6,
            True,
        )
        db.execute("""
            INSERT INTO supply VALUES
            (2016,1,2,'420201',3500000),(2016,1,5,'420201',1000000),(2016,1,6,'420201',1500000)
        """)
        assert events(db) == [(1, 2015, "4202", True, True, 0.25, 0.75)]


def test_committed_protocol_has_its_original_digest():
    import hashlib
    import json

    from consumer import HERE

    for name, lock, key in [
        ("consumer.md", "consumer-lock.json", "protocol"),
        ("routes.md", "route-lock.json", "routes.md"),
        ("routes.sql", "route-lock.json", "routes.sql"),
    ]:
        assert (
            hashlib.sha256((HERE / name).read_bytes()).hexdigest()
            == json.loads((HERE / lock).read_bytes())[key]
        )
