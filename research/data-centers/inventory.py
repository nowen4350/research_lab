"""Read monthly EIA-860M sheets in memory, preserving original generator keys and MW."""

import re
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal

from ledger import archive
from openpyxl import load_workbook


@dataclass(frozen=True)
class Unit:
    plant: int
    code: str
    kw: int
    fuel: str
    tech: str
    status: str
    year: int
    month: int

    @property
    def key(self):
        return self.plant, self.code

    @property
    def group(self):
        if self.fuel == "MWH" or any(
            t in self.tech.lower() for t in ("batter", "storage", "flywheel")
        ):
            return "storage"
        return {"SUN": "solar", "WND": "wind", "NG": "gas"}.get(self.fuel, "other")

    @property
    def stage(self):
        if self.status in {"V", "TS"}:
            return "advanced"
        return "started" if self.status == "U" else "earlier_or_other"


def rows(sheet, heading) -> Iterator[Unit]:
    it = sheet.iter_rows(values_only=True)
    if heading not in str(next(it)[0]):
        raise ValueError(f"Wrong EIA vintage, expected {heading}")
    next(it)
    cols = [" ".join(str(v).split()) for v in next(it)]
    prefix = "Planned Operation" if sheet.title == "Planned" else "Operating"
    fields = [
        "Plant ID",
        "Generator ID",
        "Nameplate Capacity (MW)",
        "Energy Source Code",
        "Technology",
        "Status",
        prefix + " Year",
        prefix + " Month",
    ]
    indices = [cols.index(f) for f in fields]
    n = 0
    for row in it:
        plant, code, cap, fuel, tech, status, year, month = (row[i] for i in indices)
        if plant is None and code is None:  # Footnotes outside the data table.
            continue
        if not plant or code is None or not status:
            raise ValueError(f"Missing key or status at data row {n + 1}")
        status_code = re.match(r"\(([A-Z]+)\)", str(status).strip())
        if not status_code:
            raise ValueError("Unrecognized status format")
        # One November 2024 pending row has a whitespace-only capacity.
        # Its key still matters. Only positive December MW enter the denominator.
        value = str(cap).strip() if cap is not None else ""
        kw = int((Decimal(value or "0") * 1000).to_integral_value())
        if kw < 0:
            raise ValueError("Negative nameplate capacity")
        yield Unit(
            int(plant),
            str(code).strip(),
            kw,
            str(fuel).strip(),
            str(tech).strip(),
            status_code[1],
            int(str(year or 0).strip() or 0),
            int(str(month or 0).strip() or 0),
        )
        n += 1
    if not n:
        raise ValueError("Empty EIA sheet")


def sheet_units(root, year, *, plans):
    month, period = ("December", year - 1) if plans else ("November", year)
    name = f"{month.lower()}_generator{period}.xlsx"
    path = archive(root, name)
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        wanted = ("Planned",) if plans else ("Operating", "Planned")
        return {tab: list(rows(book[tab], f"{month} {period}")) for tab in wanted}
    finally:
        book.close()


def due(root, year):
    planned = sheet_units(root, year, plans=True)["Planned"]
    selected = [r for r in planned if r.year == year and 1 <= r.month <= 11 and r.kw > 0]
    if (
        not selected
        or any(not p.code for p in selected)
        or len({p.key for p in selected}) != len(selected)
    ):
        raise ValueError("Missing or ambiguous planned units")
    return selected


@dataclass(frozen=True)
class Outcome:
    plan: Unit
    category: str
    actual: Unit | None = None

    @property
    def online(self):
        return self.category == "operating"

    @property
    def in_month(self):
        return (
            self.online
            and self.actual.year > 0
            and 1 <= self.actual.month <= 12
            and (self.actual.year, self.actual.month) <= (self.plan.year, self.plan.month)
        )


def match(plans, operating, pending):
    """Credit only exact, unambiguous keys in OP status with unchanged energy source."""
    listing = defaultdict(list)
    for r in operating:
        listing[r.key].append(r)
    queue = {p.key for p in pending}
    for p in plans:
        options = listing.get(p.key, ())
        if len(options) > 1 or (options and p.key in queue):
            yield Outcome(p, "ambiguous")
        elif options:
            unit = options[0]
            if unit.fuel != p.fuel:
                label = "changed_fuel"
            elif unit.status != "OP":
                label = "listed_other_status"
            else:
                label = "operating"
            yield Outcome(p, label, unit)
        else:
            yield Outcome(p, "still_planned" if p.key in queue else "unmatched")


def observed(root, year, plans):
    end = sheet_units(root, year, plans=False)
    return list(match(plans, end["Operating"], end["Planned"]))
