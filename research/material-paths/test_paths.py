"""Only an import edge has a share. Other links carry evidence, never inferred shares."""

from pathlib import Path

import duckdb


def test_paths():
    with duckdb.connect() as db:
        db.execute("""
        CREATE SCHEMA base;
        CREATE TABLE base.minerals AS SELECT * FROM (VALUES
            ('Qatar','Helium','28','2021–24','Import Sources','percent'),
            ('China','Rare-earth compounds and metals','71','2021–24','Import Sources','percent'),
            ('China','Helium','3','2025','World Production','tonnes'),
            ('China','Helium','7','2018–21','Import Sources','percent')
        ) t(country,detail,raw,period,section,unit)
        """)
        rows = db.execute(Path(__file__).with_name("paths.sql").read_text()).fetchall()
        assert [(r[0], r[3]) for r in rows] == [("Qatar", 28), ("China", 71)]
        for _, material, _, _, nodes, relations, evidence in rows:
            assert len(nodes) == len(set(nodes)) == len(relations) == len(evidence) == 4
            assert nodes[0] == material and nodes[-1] == "motor vehicles"


def test_inventory_conservation():
    from decimal import Decimal

    kg = Decimal("3386.3499316")
    with duckdb.connect() as db:
        db.execute("""CREATE SCHEMA base;
          CREATE TABLE base.current_material_quantity_per_turbine AS
          SELECT 'land-based wind' AS facility_id,'copper' AS material_type_id,
            '3386.3499316' AS kg_per_turbine""")
        rows = db.execute(Path(__file__).with_name("queue.sql").read_text()).fetchall()
    assert len(rows) == 9
    for scenario, month, completed, remaining, possible, capacity, total in rows:
        delivered = (
            10000
            + (18000 if month > 1 else 0)
            + (4000 if scenario.startswith("extra delivery") else 0)
        )
        assert remaining >= 0 and remaining + kg * total == delivered
        assert completed == min(possible, capacity)
    assert [r[-1] for r in rows if r[1] == 3] == [7, 9, 8]
