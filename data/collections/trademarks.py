"""Curated USPTO application snapshot. Preserve source Parquet and project local fields."""

import json
import shutil
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from .expansion import request

BASE = "https://huggingface.co/datasets/illeatmyhat/uspto-trademarks/resolve/8ebca96fccb92622b2892676620a444ede336f57/"
PARTS = json.loads(Path(__file__).with_name("trademark-parts.json").read_bytes())
PACKS = {
    "marks": ["case_file", "owner", "owner_name_change"],
    "classes": [
        "classification",
        "intl_class",
        "us_class",
        "design_search",
        "foreign_app",
        "prior_mark",
        "madrid_intl_file",
        "correspondent",
    ],
    "history": ["event"],
    "statements": ["statement"],
}
ROWS = {
    "case_file": 14456825,
    "owner": 33297154,
    "owner_name_change": 259783,
    "classification": 17234310,
    "intl_class": 17413071,
    "us_class": 61843972,
    "design_search": 9017601,
    "foreign_app": 721230,
    "prior_mark": 2612861,
    "madrid_intl_file": 206462,
    "correspondent": 13045408,
    "event": 254311182,
    "statement": 30131694,
}
FIELDS = {
    "case_file": "serial_no,registration_no,mark_id_char,filing_dt,"
    "registration_dt,abandon_dt,cancel_dt,status_cd,status_dt,file_dt_source",
    "owner": "serial_no,own_seq,own_type_cd,own_name,own_altn_name,"
    "own_entity_cd,own_entity_desc,own_addr_country_cd,"
    "own_nalty_country_cd,own_nalty_state_cd,file_dt_source",
    "owner_name_change": "serial_no,change_seq,change_text",
    "classification": "serial_no,class_seq,primary_cd,class_status_cd,use_first_commerce_dt",
    "intl_class": "serial_no,class_seq,intl_class_cd",
    "foreign_app": "serial_no,foreign_seq,for_country_cd,for_app_dt",
    "statement": "serial_no,statement_seq,statement_type_cd,statement_text",
}


def groups(source):
    return {
        "trademarks-v1": {
            key: source(
                BASE + "#" + key,
                {t: "serial_no IS NOT NULL" for t in tables if t in FIELDS}
                or {"event_counts": "records>0"},
                transport="trademark",
                reader="trademark",
                max_bytes=1_600_000_000,
            )
            for key, tables in PACKS.items()
        }
    }


def members(key):
    return [p for p in PARTS if p.split("/")[1] in PACKS[key]]


def bundle(path, source):
    from .release import copy_stream, file_hashes

    key = source.url.split("#")[1]
    tmp = path.with_suffix(".parquet")
    with ZipFile(path, "w") as archive:
        for name in members(key):
            with request(BASE + name) as stream:
                copy_stream(stream, tmp, PARTS[name]["bytes"])
            if file_hashes(tmp)["sha256"] != PARTS[name]["sha256"]:
                raise ValueError("Trademark shard changed")
            with tmp.open("rb") as src, archive.open(ZipInfo(name), "w") as out:
                shutil.copyfileobj(src, out, 4194304)
            tmp.unlink()


def materialize(db, key, archive, scratch):
    from .release import file_hashes

    if archive.namelist() != members(key):
        raise ValueError("Wrong trademark shards")
    path = Path(scratch) / "part.parquet"
    for table in PACKS[key]:
        count = 0
        names = [n for n in members(key) if n.split("/")[1] == table]
        for i, name in enumerate(names):
            with archive.open(name) as src, path.open("wb") as out:
                shutil.copyfileobj(src, out, 4194304)
            if file_hashes(path)["sha256"] != PARTS[name]["sha256"]:
                raise ValueError("Wrong trademark content")
            count += db.execute("SELECT count(*) FROM read_parquet(?)", [str(path)]).fetchone()[0]
            if table in FIELDS:
                op = f"CREATE TABLE {table} AS" if i == 0 else f"INSERT INTO {table}"
                db.execute(f"{op} SELECT {FIELDS[table]} FROM read_parquet(?)", [str(path)])
            elif table == "event":
                if i == 0:
                    db.execute(
                        "CREATE TEMP TABLE events(year INTEGER, code VARCHAR, records BIGINT)"
                    )
                db.execute(
                    "INSERT INTO events SELECT year(event_dt),event_cd,count(*) "
                    "FROM read_parquet(?) GROUP BY ALL",
                    [str(path)],
                )
            path.unlink()
        if count != ROWS[table]:
            raise ValueError(f"Unexpected {table} count: {count}")
        if table == "event":
            db.execute(
                "CREATE TABLE event_counts AS SELECT year,code,sum(records)::BIGINT AS records "
                "FROM events GROUP BY ALL"
            )
        if (
            table == "case_file"
            and db.execute("SELECT count(distinct serial_no) FROM case_file").fetchone()[0] != count
        ):
            raise ValueError("Duplicate trademark case")
