"""Read only 2020 computer services into the choice set. No target-year projection here."""

import argparse
import csv
import hashlib
import io
import json
import shutil
import tempfile
import zipfile
from fractions import Fraction
from pathlib import Path

import duckdb
import openpyxl
from market_calls import HERE, choose, digest, freeze

FIELDS = [
    "Reporter",
    "type_Reporter",
    "Partner",
    "type_Partner",
    "Flow",
    "Item_code",
    "type_Item",
    "Year",
    "Reported_value",
    "Final_value",
    "Final_value_methodology",
    "Balanced_value",
]
NAMED = "OECD-WTO_BATIS_BPM6_November2026_bulk.csv"
LOCK = HERE / "market-selection.json"
OUTSIDE = {"US", "CN", "ROW"}


def fingerprint(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def universe(root):
    with zipfile.ZipFile(root / "codes.zip") as arc:
        (xlsx,) = (x for x in arc.namelist() if x.lower().endswith(".xlsx"))
        wb = openpyxl.load_workbook(io.BytesIO(arc.read(xlsx)), read_only=True, data_only=True)
        code = {str(row[0]): row[1] for row in wb["economies"].values if row[2] == "c"}
        items = {row[0]: row[1] for row in wb["service items"].values}
        notes = [str(row[0]) for row in wb["notes"].values]
        wb.close()
        with zipfile.ZipFile(root / "data.zip") as bulk:
            (current,) = (x for x in bulk.namelist() if x.endswith(".xlsx"))
            ref = openpyxl.load_workbook(
                io.BytesIO(bulk.read(current)), read_only=True, data_only=True
            )
            if (
                code != {str(t[0]): t[1] for t in ref["economies"].values if t[2] == "c"}
                or items != {t[0]: t[1] for t in ref["service items"].values}
                or not any("expressed in million USD" in str(t[0]) for t in ref["notes"].values)
            ):
                raise ValueError("Inconsistent vintages")
            ref.close()
    if (
        len(code) != 203
        or not OUTSIDE | {"HK", "MO", "IN", "TW"} <= code.keys()
        or items["SI2"] != "Computer services"
        or not items["SH"].startswith("Charges for the use of intellectual property")
        or not any("expressed in million USD" in n for n in notes)
    ):
        raise ValueError("Code list or units changed")
    return set(code)


def project(root, query, params):
    """The ZIP member must match. Pin all column types to avoid inferred precision."""
    with (
        tempfile.TemporaryDirectory(dir=root.parent) as tmp,
        zipfile.ZipFile(root / "data.zip") as archive,
        duckdb.connect(config={"threads": 4, "memory_limit": "4GB"}) as db,
    ):
        (member,) = (m for m in archive.namelist() if m.endswith(".csv"))
        if Path(member).name != NAMED:
            raise ValueError(member)
        path = Path(tmp) / "matrix.csv"
        with archive.open(member) as source, path.open("wb") as out:
            shutil.copyfileobj(source, out, 1 << 20)
        with path.open(encoding="utf-8-sig", newline="") as f:
            if next(csv.reader(f)) != FIELDS:
                raise ValueError("Unrecognized header")
        cols = {k: "VARCHAR" for k in FIELDS}
        db.execute(f"""create temp view matrix as
            select * from read_csv('{path.as_posix().replace("'", "''")}', delim=',',
            header=true, auto_detect=false, columns={cols}, quote='"', escape='"')""")
        return db.execute(query, params).fetchall()


BASE = """
select Reporter, Partner, Flow, Balanced_value
from matrix where Year=? and Item_code=? and
  ((Flow='X' and type_Reporter='c' and type_Partner='c')
   or (Flow='M' and type_Reporter='c' and Partner='WL'))
"""


def amount(value):
    return None if value in (None, "") else Fraction(value)


def destination_inputs(codes, values):
    """Prefer the destination's world total. Also check the separate sum including ROW."""
    base, gaps = {}, []
    stats = {"third": len(codes - OUTSIDE), "world": 0, "fallback": 0, "eligible": 0, "checked": 0}
    for dest in sorted(codes - OUTSIDE):
        total = values.get((dest, "WL", "M"))
        parts = [values.get((s, dest, "X")) for s in codes if dest != s]
        direct = sum(parts) if all(v is not None and v >= 0 for v in parts) else None
        if total is None:
            stats["fallback"] += 1
            total = direct
        else:
            stats["world"] += 1
            if direct is not None:
                gaps.append(abs(total - direct))
        u, c = (values.get((s, dest, "X")) for s in ("US", "CN"))
        if (
            total is not None
            and total > 0
            and all(v is not None and 0 <= v <= total for v in (u, c))
        ):
            base[dest] = u, c, total
    stats["eligible"] = len(base)
    stats["checked"] = len(gaps)
    stats["max_gap_million_usd"] = str(max(gaps)) if gaps else None
    return base, stats


def selection(root, base, stats):
    record = {
        "protocol": freeze()["prediction_sha256"],
        "source_sha256": {name: fingerprint(root / name) for name in ("data.zip", "codes.zip")},
        "program": fingerprint(Path(__file__)),
        "year": 2020,
        "item": "SI2",
        "population": stats,
        "input_digest": digest({k: list(map(str, v)) for k, v in base.items()}),
        "choice_digest": digest(choose(base)),
        "count": len(choose(base)["sales"]),
    }
    return {**record, "selection_sha256": digest(record)}


def from_base(root):
    if freeze() != json.loads((HERE / "markets-lock.json").read_text()):
        raise ValueError("Prediction changed")
    codes = universe(root)
    rows = project(root, BASE, ["2020", "SI2"])
    data = {(s, t, flow): amount(v) for s, t, flow, v in rows}
    if not data or len(data) != len(rows):
        raise ValueError("Empty data or duplicate pair")
    return selection(root, *destination_inputs(codes, data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    chosen = from_base(args.root / "services-markets/work")
    if args.write:
        args.write.write_text(json.dumps(chosen, indent=2) + "\n")
    elif chosen != json.loads(LOCK.read_text()):
        raise ValueError("Market choice changed")
    print(json.dumps(chosen, indent=2))
