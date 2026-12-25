"""Read only the published fixed-width Census tables inside a monthly import ZIP.

Use origin, not port of loading. Only read text. No software in the historical
archives is installed or run. Verify each detail column against the independent
commodity layout before selecting any products, countries or calendar windows.
"""

import hashlib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

CHINA = b"5700"
COLUMNS = ("GEN_QY1_YR", "CON_QY1_YR", "GEN_VAL_YR", "CON_VAL_YR")
ZERO = (0, 0, 0, 0)


@dataclass
class Tape:
    period: str
    # Ten-digit commodity to (description, primary reporting unit).
    legend: dict
    # All country codes include the Census subcodes and districts summed within them.
    origin: dict
    checks: dict


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def layout(source):
    fields = {}
    start = 0
    for raw in source.decode("ascii").splitlines():
        name = raw[:10].strip()
        width = int(raw[11:].split()[0])
        if not name or name in fields or width <= 0 or raw[10] not in "NC":
            raise ValueError("Check Census record layout")
        fields[name] = slice(start, start + width)
        start += width
    return fields, start


def member(z, name):
    candidates = [m for m in z.infolist() if m.filename.upper() == name]
    if len(candidates) != 1 or candidates[0].file_size > 8_000_000_000:
        raise ValueError(f"Check archive member {name}")
    return candidates[0]


def tables(z, name):
    fields, length = layout(z.read(member(z, f"REF/{name}.STR")))
    payload = member(z, name + ".TXT")
    if payload.file_size % (length + 2) or not payload.file_size:
        raise ValueError("Missing or partial fixed-width rows")
    return fields, payload, length


def add(a, b):
    return tuple(i + j for i, j in zip(a, b, strict=True))


def reader(z, period, *, monthly=False):
    columns = [k.replace("_YR", "_MO") for k in COLUMNS] if monthly else COLUMNS
    date = period.encode("ascii")
    countries = z.read(member(z, "COUNTRY.TXT")).splitlines()
    names = {row[:4]: row[11:].strip().upper() for row in countries}
    if names.get(CHINA) != b"CHINA" or names.get(b"5830") != b"TAIWAN":
        raise ValueError("Check country identifiers")
    summary, table, length = tables(z, "IMP_COMM")
    legend, target = {}, {}
    with z.open(table) as fp:
        for row in fp:
            code = row[summary["COMMODITY"]]
            if (
                len(row) != length + 2
                or not row.endswith(b"\r\n")
                or row[summary["YEAR"]] + row[summary["MONTH"]] != date
                or len(code) != 10
                or not code.isdigit()
                or code in target
            ):
                raise ValueError("Check commodity header, code or month")
            legend[code] = (row[summary["COMM_DESC"]].strip(), row[summary["UNIT_QY1"]].strip())
            target[code] = tuple(int(row[summary[k]]) for k in columns)
    if len(target) < 10_000:
        raise ValueError("Missing commodity coverage")
    f, detail, length = tables(z, "IMP_DETL")
    if (
        f["COMMODITY"] != slice(0, 10)
        or f["CTY_CODE"] != slice(10, 14)
        or f["YEAR"] != slice(22, 26)
        or f["MONTH"] != slice(26, 28)
    ):
        raise ValueError("Check detail identifiers")
    q, g, v, c = (f[k] for k in columns)
    origin = defaultdict(dict)
    numbers = 0
    with z.open(detail) as fp:
        for row in fp:
            if len(row) != length + 2 or row[22:28] != date or not row.endswith(b"\r\n"):
                raise ValueError("Check detail row or period")
            bucket = origin[row[:10]]
            key = row[10:14]
            a, b, d, e = bucket.get(key, ZERO)
            bucket[key] = (a + int(row[q]), b + int(row[g]), d + int(row[v]), e + int(row[c]))
            numbers += 1
    if origin.keys() != target.keys() or numbers != detail.file_size // (length + 2):
        raise ValueError("Incomplete origin file")
    for code, cells in origin.items():
        total = tuple(sum(nums) for nums in zip(*cells.values(), strict=True))
        if total != target[code] or any(k not in names for k in cells):
            raise ValueError(f"Reconcile totals by country for {code!r}: {total} vs {target[code]}")
    return Tape(
        period,
        legend,
        dict(origin),
        {
            "codes": len(legend),
            "detail_rows": numbers,
            "reconciled_cells": 4 * len(target),
            "country_product_rows": sum(map(len, origin.values())),
            "count_codes": sum(unit == b"NO" for _, unit in legend.values()),
            "kg_codes": sum(unit == b"KG" for _, unit in legend.values()),
        },
    )


def read_month(root, period, *, monthly=False):
    path = Path(root) / f"IMDB{period[2:]}.ZIP"
    with ZipFile(path) as z:
        return reader(z, period, monthly=monthly)


def combined(tapes):
    """Sum directly reported months on a consistent product basis."""
    if (
        not tapes
        or len({t.period[:4] for t in tapes}) != 1
        or len({t.period for t in tapes}) != len(tapes)
    ):
        raise ValueError("Need distinct months from one year")
    legend = {}
    origin = {}
    for code, label in tapes[-1].legend.items():
        if any(t.legend.get(code) != label for t in tapes):
            continue
        legend[code] = label
        bucket = {}
        for t in tapes:
            for k, values in t.origin[code].items():
                bucket[k] = add(bucket.get(k, ZERO), values)
        origin[code] = bucket
    return Tape("+".join(t.period for t in tapes), legend, origin, {})


def difference(end, start=None):
    """Cross-year comparisons must use the same calendar window."""
    if start is None:
        return end
    if start.period[:4] != end.period[:4] or start.period >= end.period:
        raise ValueError("Need increasing months in one year")
    legend = {}
    origin = {}
    for code, cells in end.origin.items():
        if start.legend.get(code) != end.legend[code]:
            continue
        before = start.origin[code]
        legend[code] = end.legend[code]
        origin[code] = {
            k: tuple(i - j for i, j in zip(cells.get(k, ZERO), before.get(k, ZERO), strict=True))
            for k in cells.keys() | before.keys()
        }
    return Tape(start.period + "-" + end.period, legend, origin, {})
