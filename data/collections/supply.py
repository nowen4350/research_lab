"""Small public inputs for material, freight, weather and filer coverage studies."""

import json
from pathlib import Path

from .expansion import request
from .fetch import packed

SEC = "https://huggingface.co/datasets/syncster-data/economic-data/resolve/10990903244941e14a354db9882057f32968a2a7/sec/submissions/companies/"
PARTS = json.loads(Path(__file__).with_name("filer-parts.json").read_bytes())
MINERALS = "https://www.sciencebase.gov/catalog/file/get/69837e43b66b01367d7ec7c7?name=MCS2026_Commodities_Data.csv"
FREIGHT = "https://faf.ornl.gov/faf6/data/Download_Files/ZIP/FAF6.0_State.zip"
STORMS = "https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/"
STORM_FIELDS = """event_id,episode_id,state,state_fips,year,event_type,cz_type,cz_fips,
    cz_name,begin_date_time,end_date_time,cz_timezone,damage_property,damage_crops"""


def groups(source):
    return {
        "minerals-v1": {
            "minerals": source(
                MINERALS,
                {"minerals": "chapter IS NOT NULL AND period IS NOT NULL"},
                "minerals.csv",
                transport="plain",
                reader="minerals",
            )
        },
        "filers-v1": {
            "filers": source(
                SEC,
                {"filers": "regexp_full_match(cik,'[0-9]{10}')"},
                transport="filers",
                reader="filers",
            )
        },
        "freight-v1": {
            "freight": source(
                FREIGHT,
                {"freight": "length(sctg2)=2 AND trade_type IN ('1','2','3')"},
                "FAF6.0_State.csv",
                projection="""* EXCLUDE(tons_2022,value_2022),
            tons_2022::DOUBLE AS tons_2022,value_2022::DOUBLE AS value_2022""",
            )
        },
        "storms-v1": {
            f"storms{year}": source(
                STORMS + f"StormEvents_details-ftp_v1.0_d{year}_c20261119.csv.gz",
                {f"storms{year}": f"year='{year}' AND event_id IS NOT NULL"},
                "events.csv.gz",
                projection=STORM_FIELDS,
                transport="plain",
            )
            for year in (2022, 2025)
        },
    }


def download():
    files = {}
    for name, meta in PARTS.items():
        with request(SEC + name) as stream:
            files[name] = stream.read(meta["bytes"] + 1)
    return pack(files), {}


def pack(files):
    from data.durable import hashes

    if files.keys() != PARTS.keys() or any(
        hashes(data)["sha256"] != PARTS[name]["sha256"] for name, data in files.items()
    ):
        raise ValueError("Changed SEC company shards")
    return packed({name: files[name] for name in PARTS})


def materialize(db, source, archive, scratch):
    if source.reader == "minerals":
        path = Path(scratch) / "minerals.csv"
        path.write_bytes(archive.read(source.member).decode("cp1252").encode())
        db.execute(
            """CREATE TABLE minerals AS SELECT "MCS chapter" AS chapter,
            section, commodity, country, statistics, statistics_detail AS detail, unit,
            year AS period, value AS raw, notes, "Is critical mineral 2025" AS critical,
            "Other notes" AS other_notes FROM read_csv(?,all_varchar=true,header=true)""",
            [str(path)],
        )
        return
    if archive.namelist() != list(PARTS):
        raise ValueError("Wrong SEC inventory")
    for i, name in enumerate(PARTS):
        path = Path(scratch) / "part.parquet"
        path.write_bytes(archive.read(name))
        operation = "INSERT INTO filers" if i else "CREATE TABLE filers AS"
        db.execute(
            operation
            + """ SELECT cik,name,entityType,sic,sicDescription,tickers,
             exchanges,lei,stateOfIncorporation,formerNames FROM read_parquet(?)""",
            [str(path)],
        )
    if db.execute("SELECT count(*) != count(distinct cik) FROM filers").fetchone()[0]:
        raise ValueError("Duplicate SEC filer")
