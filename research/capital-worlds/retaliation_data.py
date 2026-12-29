"""Dated inputs for tariff composition. Keep all projections private and disposable."""

import hashlib
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb
from trade_signal_data import CN, HERE, US, annual, sha

CA = 124
BUYERS = (CN, CA)
PRIVATE = Path(".local/retaliation-transfer/v1")
TRADE = "baci17-202501.zip"
VINTAGE = "75d975f19fb844b4ad587db104c1e97f44c31f8b39130988c00fe665c52f2b5e"
EARLY = "baci17-202401b.zip"
DATES = {"202501": (2025, 1, 30), "202401b": (2024, 4, 9), "202601": (2026, 1, 22)}
SEAL = HERE / "retaliation-lock.json"
SOURCES = HERE / "retaliation-inputs.json"


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
    ).hexdigest()


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, allow_nan=False, ensure_ascii=False) + "\n")


def check_vintage(archive, vintage):
    """Use the vintage's declared date, not the later HTTP date of the legacy mirror."""
    note = archive.read("Readme.txt").decode()
    date = DATES[vintage]
    if not all(
        s in note
        for s in (
            "Release Date: " + " ".join(f"{d:02}" for d in date),
            "Version: " + vintage,
            "i: exporter",
            "j: importer",
            "k: product",
            "Values in thousand USD and quantities in metric tons.",
        )
    ):
        raise ValueError("Wrong BACI release or units")
    members = [m for m in archive.infolist() if m.filename.startswith("BACI_")]
    if sorted(m.filename for m in members) != [
        f"BACI_HS17_Y{y}_V{vintage}.csv" for y in range(2017, date[0] - 1)
    ] or any(m.date_time[:3] > date for m in members):
        raise ValueError("Wrong years or later ZIP members")


# Replicate the previous study's outside-market convention separately for each buyer.
# A Canadian origin can supply China, and vice versa. Both calculations exclude Japan.
BASE = """
WITH flows AS MATERIALIZED (
    SELECT i, j, k, (v * 1000)::BIGINT AS usd, (nullif(q,0) * 1000)::BIGINT AS kg
    FROM read_csv($filename, header=true, nullstr=['', 'NA', '           NA'], columns={{
        't':'INTEGER', 'i':'INTEGER', 'j':'INTEGER', 'k':'VARCHAR',
        'v':'DECIMAL(18,6)', 'q':'DECIMAL(18,6)'}})
    WHERE CASE WHEN t=$year AND i>0 AND j>0 AND i<>j
                 AND regexp_full_match(k, '[0-9]{{6}}')
                 AND v>0 AND v=round(v,3)
                 AND (q IS NULL OR q>=0 AND q=round(q,3))
               THEN true ELSE error('Unexpected BACI row') END
), sellers AS MATERIALIZED (
    SELECT k, i, sum(usd)::BIGINT AS value_all,
           CASE WHEN count(kg)=count(*) THEN sum(kg)::BIGINT END AS mass_all,
           {markets}
    FROM flows GROUP BY k, i
)
{projections}
ORDER BY j, k, i
"""
ABROAD = """
sum(usd) FILTER (j NOT IN ({b},392,842))::BIGINT AS other_usd_{b},
sum(kg) FILTER (j NOT IN ({b},392,842))::BIGINT AS other_kg_{b},
sum(usd) FILTER (j NOT IN ({b},392,842) AND kg IS NULL)::BIGINT AS other_gap_{b}
"""
BUYER = """
SELECT f.k, f.j, f.i, f.usd, f.kg, s.value_all, s.mass_all,
       coalesce(s.other_usd_{b},0) AS other_usd, coalesce(s.other_kg_{b},0) AS other_kg,
       coalesce(s.other_gap_{b},0) AS other_gap, u.usd AS via_usd, u.kg AS via_kg,
       w.w_usd, w.w_kg, w.w_gap
FROM flows AS f JOIN sellers AS s USING (k, i)
JOIN (
    SELECT k,
           coalesce(sum(other_usd_{b}) FILTER (i NOT IN ({b},392,842)),0)::BIGINT AS w_usd,
           coalesce(sum(other_kg_{b}) FILTER (i NOT IN ({b},392,842)),0)::BIGINT AS w_kg,
           coalesce(sum(other_gap_{b}) FILTER (i NOT IN ({b},392,842)),0)::BIGINT AS w_gap
    FROM sellers GROUP BY k
) AS w ON w.k=f.k
LEFT JOIN flows AS u ON u.k=f.k AND u.i=842 AND u.j=f.i
WHERE f.j={b}
"""
# A product may be sold exclusively by the three excluded origins. SUM must then be zero.
SQL = BASE.format(
    markets=",".join(ABROAD.format(b=b) for b in BUYERS),
    projections=" UNION ALL ".join(BUYER.format(b=b) for b in BUYERS),
)


def project(conn, archive, output, year, vintage):
    path = output / f"{year}.parquet"
    receipt = path.with_suffix(".json")
    if receipt.is_file():
        if json.loads(receipt.read_bytes()) != {"sha256": sha(path), "year": year}:
            raise ValueError(f"Changed projection {year}")
        return path
    with TemporaryDirectory(dir=output) as work:
        raw = Path(work) / "annual.csv"
        with archive.open(f"BACI_HS17_Y{year}_V{vintage}.csv") as f, raw.open("wb") as g:
            header = f.readline()
            if header.strip() != b"t,i,j,k,v,q":
                raise ValueError("Bad BACI header")
            g.write(header)
            shutil.copyfileobj(f, g, 1024 * 1024)
        tmp = Path(work) / path.name
        conn.sql(SQL, params={"filename": str(raw), "year": year}).write_parquet(str(tmp))
        tmp.replace(path)
        write(receipt, {"sha256": sha(path), "year": year})
    return path


def panel(archive_path, *, private=PRIVATE):
    """Read the earlier panel. Revised observations are a separate two-year audit only."""
    vintages = {TRADE: "202501", EARLY: "202401b", "baci.zip": "202601"}
    vintage = vintages[archive_path.name]
    ledger = HERE / "target-inputs.json" if vintage == "202601" else SOURCES
    expected = json.loads(ledger.read_bytes())["documents"][archive_path.name]["sha256"]
    if vintage == "202501" and expected != VINTAGE:
        raise ValueError("Changed vintage identity")
    if sha(archive_path) != expected:
        raise ValueError("Unrecognized BACI vintage")
    path = private / digest([expected, SQL, duckdb.__version__, sha(Path(__file__))])
    path.mkdir(parents=True, exist_ok=True)
    config = {"threads": 1, "memory_limit": "2400MB", "temp_directory": str(path / "temp")}
    data = {j: {} for j in BUYERS}
    sales = {}
    with ZipFile(archive_path) as z, duckdb.connect(config=config) as c:
        check_vintage(z, vintage)
        years = (2017, 2023) if vintage == "202601" else range(2017, DATES[vintage][0] - 1)
        for year in years:
            f = project(c, z, path, year, vintage)
            for b in BUYERS:
                data[b][year] = annual(c, f, b)
            if year >= 2022:
                sales[year] = {
                    k: (usd, kg)
                    for k, usd, kg in c.execute(
                        "SELECT DISTINCT k,value_all,mass_all FROM read_parquet(?) "
                        "WHERE i=? ORDER BY k",
                        [str(f), US],
                    ).fetchall()
                }
    return data, sales
