"""Second reads for the portfolios and customs rows. No imports from the score code."""

import io
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb

HERE = Path(__file__).parent


def load(con, path, name):
    sql = (HERE / "approval.sql").read_text()
    first = True
    with ZipFile(path) as z, TemporaryDirectory() as tmp:
        for member in z.namelist():
            if not (member.startswith(("PGE_", "SCE_")) and member.lower().endswith(".csv")):
                continue
            # One private, transient regular file avoids a dependency on fsspec.
            csv = Path(tmp) / "input.csv"
            with (
                io.TextIOWrapper(z.open(member), encoding="latin-1", newline="") as raw,
                csv.open("w", encoding="utf-8", newline="") as output,
            ):
                shutil.copyfileobj(raw, output)
            con.execute(
                """create or replace temp table raw as
                select "Utility", "Service County","Service City","CSLB Number",
                       "App Approved Date","System Size DC","Customer Sector",
                       "Technology Type","Self Installer","Preceding Id"
                from read_csv(?,header=true,delim=',',all_varchar=true,null_padding=true,
                       quote='"',escape='"',auto_detect=true)""",
                [str(csv)],
            )
            op = f"create temp table {name} as" if first else f"insert into {name}"
            con.execute(op + " " + sql, {"revised": path.name == "revision.zip"})
            first = False
    if first:
        raise ValueError("no CSV member")
    return con.execute(f"select count(*) from {name}").fetchone()[0]


def approvals(root, lock, tables):
    """Reconstruct both group memberships, all four windows and raw totals."""
    con = duckdb.connect(config={"threads": 3})
    try:
        if load(con, root / "before.zip", "base") != lock["raw_rows"]["eligible"]:
            raise ValueError("training exclusions")
        con.execute(
            "create temp table sites(utility varchar,county varchar,city varchar,start_date date)"
        )
        con.executemany(
            "insert into sites values(?,?,?,?)",
            [
                (row["utility"], row["county"], s, row["launch"][:7] + "-01")
                for s, row in lock["markets"].items()
            ],
        )
        con.execute("""
        create temp table training as
          select * from base where when_approved >= date '2017-10-01'
                                 and when_approved < date '2018-10-01';
        create temp table own as
          select utility, county, city, firm, sum(watts) as size
          from training join sites using(utility,county,city)
          where firm <> '?' group by utility, county, city, firm
          qualify row_number() over (partition by utility,county,city
                                     order by size desc,firm asc)<=5;
        create temp table away as
          select s.city, t.firm, sum(t.watts) as size
          from sites s join training t on s.county <> t.county
          where t.firm <> '?' group by s.city, t.firm
          qualify row_number() over (partition by s.city order by size desc,t.firm asc)<=10
        """)
        train = con.execute("""select city, count(*),sum(watts),sum(watts*(firm='?')::int)
           from training join sites using(utility,county,city) group by city""").fetchall()
        if len(train) != 9:
            raise ValueError("training sites")
        for k, count, size, unknown in train:
            item = lock["markets"][k]
            if (count, size, unknown) != (item["rows"], item["watts"], item["unassigned_watts"]):
                raise ValueError("training disagreement")
        for year, source in [("2022", "outcome"), ("2025", "revision")]:
            record = tables[year]
            if load(con, root / (source + ".zip"), "followup") != record["rows"]["eligible"]:
                raise ValueError("follow-up exclusions")
            for metric, unit in [("applications", "1"), ("watts", "w")]:
                data = con.execute(f"""
                with included as (
                  select f.city,f.watts w, f.firm='?' u, l.firm is not null as local_leader,
                         x.firm is not null as external_leader,
                         date_diff('month',s.start_date,when_approved) as age
                  from followup f
                  inner join sites s using(utility,county,city)
                  left join own l on l.city=f.city and l.firm=f.firm
                  left join away x on x.city=f.city and x.firm=f.firm
                )
                select city, pos, sum({unit}),
                    sum({unit}*u::int),
                    sum({unit}*local_leader::int),
                    sum({unit}*external_leader::int),
                    sum({unit}*(local_leader and external_leader)::int)
                from included join (values (0,-24),(1,-12),(2,1),(3,4)) as windows(pos,lo)
                 on age between lo and lo+11
                group by city,pos
                """).fetchall()
                if len(data) != 36:
                    raise ValueError("missing SQL window")
                for k, i, *v in data:
                    stored = record["markets"][k][metric][i]
                    if v != [stored[c] for c in ("total", "unknown", "L", "X", "both")]:
                        raise ValueError(f"SQL cross-check {year}, {metric}, {k}, {i}")
            con.execute("drop table followup")
    finally:
        con.close()


def tape(path, stamp, expected):
    """Fixed byte columns printed in IMP_DETL.LAY. No dynamic offsets or name lookup."""
    checks = {
        b"8541420010": [0] * 4,
        b"8541420080": [0] * 4,
        b"8541430010": [0] * 4,
        b"8541430080": [0] * 4,
    }
    china = {b"854142": 0, b"854143": 0}
    countries = {b"5600": [0] * 3, b"5530": [0] * 3}
    size = 0
    count = 0
    with ZipFile(path) as z:
        [file] = [k for k in z.namelist() if k.upper() == "IMP_DETL.TXT"]
        with z.open(file) as stream:
            for v in stream:
                size += 1
                if len(v) != 690:
                    raise ValueError("check fixed byte layout")
                line = v[:10]
                if line not in checks:
                    continue
                if v[22:28] != stamp.encode():
                    raise ValueError("wrong month")
                count += 1
                # General items, general watts, consumption items, consumption watts.
                amounts = (int(v[478:493]), int(v[493:508]), int(v[373:388]), int(v[388:403]))
                for i, n in enumerate(amounts):
                    checks[line][i] += n
                place = v[10:14]
                if place == b"5700":
                    china[line[:6]] += amounts[1]
                if place in countries and line[:6] == b"854143":
                    for i, j in enumerate([0, 1, 3]):
                        countries[place][i] += amounts[j]
    if not count or (size, count) != (expected["scanned"], expected["relevant"]):
        raise ValueError("row counts")
    if {k.decode(): v for k, v in checks.items()} != expected["reconciled"]:
        raise ValueError("fixed-offset totals")
    for code, label in ((b"854142", "cells"), (b"854143", "modules")):
        if china[code] != expected[label]["china_w"]:
            raise ValueError("mainland")
    for code, label in ((b"5600", "INDONESIA"), (b"5530", "LAOS")):
        ref = expected["arrivals"].get(label, {})
        if [ref.get(k, 0) for k in ("units", "watts", "consumed")] != countries[code]:
            raise ValueError("origin totals")
