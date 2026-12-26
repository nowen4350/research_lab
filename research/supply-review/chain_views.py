"""Build the procurement, reported company, use and physical trade views."""

import re
import sys

import pyarrow as pa
from flows import form_codes, slice_trade
from ledger_inputs import HERE, crosswalk, projection, read

sys.path.insert(0, str(HERE.parent / "production-graph"))
from treasury_inputs import results, single  # noqa: E402


def sql(db, name):
    db.execute((HERE / (name + ".sql")).read_text())


def materials():
    base = HERE.parent / "continuity"
    keys, data = read(base / "series.json"), read(base / "materials.json")
    plan = keys["defense"]["fy25"]
    selected = set(form_codes().values())
    entries = {}
    for i, r in enumerate(keys["screens"]):
        name = r["name"]
        entries[name] = {
            "material": name,
            "scope": r["form"],
            "listed": i < 60,
            "ceiling": any(name in v.split() for v in plan.values()),
            "reliance": data["net"].get(r.get("net")),
            "series": r.get("net"),
            "has_forms": name in selected,
        }
    if len(entries) != 62 or not selected <= entries.keys():
        raise ValueError("Check ledger coverage")
    return entries


def contexts(db, raw, cache, periods, snapshot=None):
    crosswalk(db, raw)
    ledger = materials()
    db.from_arrow(pa.Table.from_pylist(list(ledger.values()))).create("minerals_map")
    db.execute("""CREATE TEMP TABLE flows(
        period VARCHAR,code VARCHAR,material VARCHAR,description VARCHAR,unit VARCHAR,
        country VARCHAR,country_label VARCHAR,general BIGINT,consumption BIGINT)""")
    details = {}
    for p in periods:
        if snapshot is None or p == "202412":
            t = slice_trade(raw, cache, p)
        else:
            folder, files = snapshot
            t = slice_trade(folder, cache, p, files[f"IMDB{p[2:]}.ZIP"])
        db.executemany("INSERT INTO flows VALUES (?,?,?,?,?,?,?,?,?)", t["rows"])
        details[p] = t["checks"]
    if "202412" not in details:
        raise ValueError("Missing reference edition")
    db.execute(
        "CREATE TEMP TABLE comparison AS SELECT ? AS previous,? AS current_period",
        periods[-2:] if snapshot else ["202510", "202610"],
    )
    sql(db, "evidence")
    return details


def reference(db, file, view):
    db.read_parquet(str(file)).create_view(view, replace=True)


def procure(db, file):
    reference(db, file, "current_actions")
    sql(db, "build")


def name_terms(db):
    labels = sorted(materials())
    regex = r"\b(" + "|".join(re.escape(m.upper()) for m in labels) + r")\b"
    # Substitution here is restricted to literal upper-case public mineral names.
    if "'" in regex:
        raise ValueError("Unsupported punctuation")
    db.execute(f"""CREATE OR REPLACE TEMP MACRO names_in(d) AS
        list_distinct(regexp_extract_all(upper(d),'{regex}',1));""")


def activity(db, year, period=None):
    name_terms(db)
    db.execute("""CREATE OR REPLACE TEMP TABLE mentions AS
        WITH found AS (
            SELECT r.action_id,r.award,r.psc,r.industry,r.uei,
                   unnest(names_in(r.detail)) AS token
            FROM current_actions r WHERE r.obligation>0 AND in_scope(r.psc,r.industry)
        )
        SELECT f.* EXCLUDE(token),m.material
        FROM found f JOIN minerals_map m ON upper(m.material)=f.token
        SEMI JOIN awards USING(psc,industry,award,uei)""")
    db.execute(
        "CREATE OR REPLACE TEMP TABLE window_dates AS SELECT ? AS comparison",
        [period or f"{year - 1}12"],
    )
    sql(db, "features")
    features = results(db, "SELECT * FROM features ORDER BY psc,industry")
    if not features:
        raise ValueError("Empty manufacturing population")
    return features


def links(db, file, previous):
    procure(db, file)
    reference(db, previous, "previous_actions")
    sql(db, "later")
    funnel = single(
        db,
        """SELECT count(*) AS base_actions,
           countif(nullif(office,'') IS NOT NULL
                   AND nullif(solicitation,'') IS NOT NULL) AS identified,
           (SELECT count(*) FROM requests) AS requests,
           (SELECT count(*) FROM standalone) AS unique_eligible,
           (SELECT count(*) FROM recent) AS second_half,
           (SELECT countif(seen_key OR seen_request) FROM recent) AS repeat,
           (SELECT sum(n)::BIGINT FROM outcomes) AS observed,
           (SELECT sum(missing)::BIGINT FROM outcomes) AS missing,
           (SELECT countif(n>=5) FROM outcomes) AS dense FROM base""",
    )
    output = results(db, "SELECT * FROM outcomes ORDER BY psc,industry")
    if not output or not funnel["observed"]:
        raise ValueError("Empty outcome population")
    return funnel, output


def file_for(db, root, year):
    name = {
        2022: "contracts22",
        2023: "contracts23",
        2024: "contracts24",
        2025: "contracts",
        2026: "contracts26",
    }[year]
    return projection(db, root / "raw", root / "cache", f"{name}.zip")
