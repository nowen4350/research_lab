"""A second calculation using the printed Census layout and DuckDB.

No imports from the prediction or scoring modules. Read the commodity file for
total quantities and values, plus China quantities and country maxima from the
detail file. Check this only on the eight archives used for the five decisions.
"""

import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb

HERE = Path(__file__).parent
MONTHS = ("2304", "2307", "2404", "2407", "2412", "2504", "2507", "2512")


def export(archive, date, items, countries):
    """Use fixed columns from IMP_COMM.LAY and IMP_DETL.LAY in this release."""
    files = {k.upper(): k for k in archive.namelist()}
    stamp = ("20" + date).encode("ascii")
    tag = date.encode("ascii") + b"|"
    with archive.open(files["IMP_COMM.TXT"]) as stream:
        for row in stream:
            if len(row) != 734 or row[66:72] != stamp:
                raise ValueError("Check commodity layout")
            uid = row[10:60].strip().hex().encode()
            items.write(
                tag
                + b"|".join((row[:10], uid, row[60:63].strip(), row[522:537], row[552:567]))
                + b"\n"
            )
    if date.endswith("12"):
        return
    with archive.open(files["IMP_DETL.TXT"]) as stream:
        for row in stream:
            if len(row) != 690 or row[22:28] != stamp:
                raise ValueError("Check country layout")
            countries.write(
                tag + b"|".join((row[:10], row[10:14], row[478:493], row[508:523])) + b"\n"
            )


def compare(values, expected):
    if len(values) != 2 or {r["unit"] for r in values} != {"NO", "KG"}:
        raise ValueError("Expected two unit groups")
    for rec in values:
        unit = rec["unit"]
        r = expected["reports"][unit]
        for label in ("high", "shock", "heading_ties"):
            if r[label] != rec[label]:
                raise ValueError((unit, label, rec[label], r[label]))
        for key, label in (
            ("below_half", "short"),
            ("persists", "persistent"),
            ("lower_headings", "lower"),
            ("higher_value", "higher"),
        ):
            if [r[key][k] for k in ("hits", "n")] != [rec[label], rec[label + "_n"]]:
                raise ValueError((unit, key))
        for key, mae in r["mae_points"].items():
            if round(100 * rec[key], 6) != mae:
                raise ValueError((unit, key, 100 * rec[key], mae))
    if sum(r["scored"] for r in values) != expected["scored"]:
        raise ValueError("Different target selection")


def calculate(db):
    db.execute((HERE / "offset_panel.sql").read_text())
    fields = [col[0] for col in db.description]
    return [dict(zip(fields, values, strict=True)) for values in db.fetchall()]


def verify(root):
    work = Path(".local/tmp")
    work.mkdir(mode=0o700, parents=True, exist_ok=True)
    files = json.loads((HERE / "files.json").read_bytes())["documents"]
    with TemporaryDirectory(dir=work) as scratch, duckdb.connect(config={"threads": 2}) as db:
        items = Path(scratch) / "products.psv"
        countries = Path(scratch) / "origins.psv"
        with items.open("wb") as left, countries.open("wb") as right:
            for date in MONTHS:
                file = root / f"IMDB{date}.ZIP"
                with file.open("rb") as src:
                    if hashlib.file_digest(src, "sha256").hexdigest() != files[file.name]["sha256"]:
                        raise ValueError(f"Changed source archive {file.name}")
                with ZipFile(file) as archive:
                    export(archive, date, left, right)
        db.execute(
            """CREATE TEMP TABLE products AS FROM read_csv(?, delim='|', header=false,
          columns={'dt':'INT','hts':'VARCHAR','descr':'VARCHAR','unit':'VARCHAR',
                   'volume':'BIGINT','dollars':'BIGINT'})""",
            [str(items)],
        )
        db.execute(
            """CREATE TEMP TABLE origins AS FROM read_csv(?, delim='|', header=false,
          columns={'dt':'INT','hts':'VARCHAR','cty':'VARCHAR','volume':'BIGINT',
                   'dollars':'BIGINT'})""",
            [str(countries)],
        )
        rows = calculate(db)
        compare(rows, json.loads((HERE / "results.json").read_bytes())["primary"])
    print("Independent SQL cross-check matched two units, five tests and ten forecast errors")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
