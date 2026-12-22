"""Compare address roles in memory. Only counts and prespecified cities leave the session."""

import argparse
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb

from data.collections.release import check_file

HERE = Path(__file__).parent
SQL = {
    "contracts": """SELECT recipient_name AS label, recipient_uei AS uei, cage_code AS cage,
 recipient_country_code AS country, recipient_city_name AS city, recipient_state_code AS region,
 recipient_zip_4_code AS postal,recipient_address_line_1 AS street,
 recipient_address_line_2 AS suite,primary_place_of_performance_country_code AS pcountry,
 primary_place_of_performance_city_name AS pcity,primary_place_of_performance_state_code AS pregion
 FROM {}""",
    "gleif": """SELECT "Entity.LegalName" AS label,
 "Entity.LegalAddress.City" AS city,"Entity.LegalAddress.Region" AS region,
 "Entity.LegalAddress.Country" AS country,
 "Entity.HeadquartersAddress.City" AS hcity,"Entity.HeadquartersAddress.Region" AS hregion,
 "Entity.HeadquartersAddress.Country" AS hcountry FROM {} WHERE focus("Entity.LegalName")""",
    "trademarks": """SELECT own_name AS label,own_addr_city AS city,own_addr_state_cd AS region,
 own_addr_country_cd AS country FROM {} WHERE focus(own_name)""",
}
MACROS = """
CREATE MACRO norm(s) AS nullif(trim(regexp_replace(upper(trim(s)),'[^A-Z0-9]+',' ','g')),'');
CREATE MACRO focus(s) AS norm(s) IN ('THE BOEING COMPANY','BOEING COMPANY THE');
CREATE MACRO city_key(c,r,n) AS CASE WHEN norm(n) IN ('US','USA')
 AND regexp_full_match(norm(r),'(US )?[A-Z]{2}') THEN right(norm(r),2)||'/'||norm(c) END;
"""


def ingest(db, root, name, key, table):
    lock = json.loads(Path(f"data/collections/{name}-v1.json").read_text())
    source = lock["sources"][key]
    path = root / (source["sha256"] + ".zip")
    check_file(path, source)
    parquet = name == "trademarks"
    reader = (
        "read_parquet(?)"
        if parquet
        else """read_csv(?, header=true, all_varchar=true,
        delim=',',quote='"',escape='"',max_line_size=8000000)"""
    )
    with ZipFile(path) as archive, TemporaryDirectory(dir="/dev/shm") as tmp:
        file = Path(tmp) / "part"
        members = [
            n
            for n in archive.namelist()
            if (
                n.startswith("data/owner/") and n.endswith(".parquet")
                if parquet
                else n.endswith(".csv")
            )
        ]
        if not members:
            raise ValueError("No input members")
        for i, member in enumerate(members):
            with archive.open(member) as src, file.open("wb") as out:
                shutil.copyfileobj(src, out, 4 << 20)
            op = f"CREATE TEMP TABLE {table} AS " if not i else f"INSERT INTO {table} "
            db.execute(op + SQL[name].format(reader), [str(file)])
        if (
            name == "contracts"
            and db.execute("SELECT count(*) FROM actions").fetchall()[0][0]
            != lock["counts"]["contracts"]
        ):
            raise ValueError("Incomplete procurement input")


def graph(db):
    db.execute("""
    CREATE TEMP TABLE profiles AS
    SELECT uei,cage,city_key(city,region,country) AS location,
           city_key(pcity,pregion,pcountry) AS service,postal,street,suite,
           focus(label) AS pilot,n
    FROM (SELECT *,count(*) AS n FROM actions GROUP BY ALL);
    CREATE TEMP TABLE sites AS
    SELECT DISTINCT norm(uei) AS uei,upper(trim(cage)) AS cage,
           location,
           nullif(regexp_extract(trim(postal),'^([0-9]{5})(-?[0-9]{4})?$',1),'') AS zip5,
           norm(street) AS street,norm(suite) AS suite,pilot
    FROM profiles WHERE regexp_full_match(upper(trim(cage)),'[A-Z0-9]{5}');
    CREATE TEMP TABLE places AS
    SELECT 'recipient' AS role,location,n FROM profiles WHERE pilot
    UNION ALL SELECT 'performance',service,n FROM profiles WHERE pilot
    UNION ALL SELECT 'legal',city_key(city,region,country),1 FROM entities
    UNION ALL SELECT 'headquarters',city_key(hcity,hregion,hcountry),1 FROM entities
    UNION ALL SELECT 'owner',city_key(city,region,country),1 FROM marks;
    """)


def report(db):
    def rows(q, params=None):
        cur = db.execute(q, params)
        return [dict(zip([d[0] for d in cur.description], r, strict=True)) for r in cur.fetchall()]

    claims = json.loads((HERE / "city-claims.json").read_text())
    cities = sorted({c[k] for c in claims for k in ("origin", "destination") if k in c})
    return dict(
        coverage=rows("""SELECT role,sum(n) AS observations,
            sum(IF(location IS NULL,0,n)) AS us_city_rows,
            count(DISTINCT location) AS cities FROM places GROUP BY role ORDER BY role"""),
        overlap=rows("""WITH keys AS (SELECT DISTINCT role,location FROM places
          WHERE location IS NOT NULL)
          SELECT a.role AS first_role,b.role AS second_role,count(*) AS cities
          FROM keys a JOIN keys b USING(location) WHERE a.role<b.role GROUP BY ALL ORDER BY 1,2"""),
        examples=rows(
            """SELECT p.location,p.role,sum(n) AS observations
          FROM places p WHERE location IN (SELECT unnest(?))
          GROUP BY ALL ORDER BY 1,2""",
            [cities],
        ),
        codes=rows("""WITH counts AS (
            SELECT cohort,cage,count(DISTINCT uei) AS ids,count(DISTINCT location) AS cities,
            count(DISTINCT (location,zip5,street,suite)) FILTER (
              WHERE location IS NOT NULL AND zip5 IS NOT NULL AND street IS NOT NULL) AS addresses
            FROM sites CROSS JOIN (VALUES ('all'),('pilot')) g(cohort)
            WHERE cohort='all' OR pilot GROUP BY cohort,cage)
            SELECT cohort,count(*) AS codes,countif(ids>1) AS multi_uei,
             countif(cities>1) AS multi_city,countif(addresses=0) AS no_complete_address,
             countif(addresses=1) AS one_address,countif(addresses>1) AS multi_address
            FROM counts GROUP BY cohort ORDER BY cohort"""),
        agreement=rows("""SELECT cohort,sum(n) AS actions,
          sum(IF(location IS NOT NULL AND service IS NOT NULL,n,0)) AS comparable,
          sum(IF(location=service,n,0)) AS same_city
          FROM profiles CROSS JOIN (VALUES ('all'),('pilot')) g(cohort)
          WHERE cohort='all' OR pilot GROUP BY cohort ORDER BY cohort"""),
    )


def run(root):
    with duckdb.connect(
        config={"threads": 3, "memory_limit": "7GB", "max_temp_directory_size": "0B"}
    ) as db:
        db.execute(MACROS)
        for args in [
            ("contracts", "contracts", "actions"),
            ("gleif", "lei2", "entities"),
            ("trademarks", "marks", "marks"),
        ]:
            ingest(db, root, *args)
        graph(db)
        return report(db)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("root", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = run(args.root)
    if args.check and result != json.loads((HERE / "places.json").read_text()):
        raise SystemExit("Location counts changed")
    print(json.dumps(result, indent=2))
