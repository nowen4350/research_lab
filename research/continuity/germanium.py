"""Reconcile reported recycling shares with alternative denominator vintages."""

import re
from fractions import Fraction as F

from pypdf import PdfReader

from data.evidence import html_text, normalized

# DLA histories. Hand transcription of the production and cumulative delivery
# lines, with separate dates and paragraph locators in recycling.md.
PROGRAM = {
    "2023": {"produced": 2960, "pct": 10},
    "2024": {"produced": 1436, "pct": 8, "planned": 3000},
    "2025": {"delivered_to_date": 4396, "additional_expected": 7040, "expected_total": 11436},
}
# Geological Survey publications. A yearbook year is its data year.
SOURCES = {
    "ge2023.pdf": (1, 2018),
    "ge2024.pdf": (1, 2019),
    "ge2025.pdf": (1, 2020),
    "mcs2026.pdf": (92, 2021),
    "usge22.pdf": (8, 2018),
    "usge23.pdf": (7, 2019),
}
WEIGHT = r"(?:[0-9]+(?:,[0-9]{3})*|na)"


def series(text, first, yearbook):
    labels = " ".join(str(first + i) for i in range(5))
    if labels not in text or "germanium" not in text:
        raise ValueError("Check the table and dates")
    prefix = r"consumption, ge contente, [35]" if yearbook else r"consumption, estimated3"
    rows = re.findall(prefix + " " + f"({WEIGHT}(?: {WEIGHT}){{4}})(?= |$)", text)
    if len(rows) != 1:
        raise ValueError("Expected one consumption row")
    return {
        str(first + i): None if s == "na" else int(s.replace(",", ""))
        for i, s in enumerate(rows[0].split())
    }


def bounds(amount, share, error):
    if not (amount > 0 and share > error >= 0):
        raise ValueError("Require a positive weight and positive share endpoints")
    return [F(100 * amount, share + error), F(100 * amount, share - error)]


def min_error(reports):
    """Common denominator with one absolute tolerance in percentage points."""
    if not reports or any(min(mass, pct) <= 0 for mass, pct in reports):
        raise ValueError("Expected positive masses and percentages")
    e = max(F(p * b - q * a, a + b) for a, p in reports for b, q in reports)
    total = max(F(100 * a, p + e) for a, p in reports)
    if not all(abs(F(100 * a, total) - p) <= e for a, p in reports):
        raise ValueError("Invalid rounding witness")
    return e, total


def reconcile(program):
    rows = [(program[y]["produced"], program[y]["pct"]) for y in ("2023", "2024")]
    limits = [bounds(n, p, F(1, 2)) for n, p in rows]
    e, total = min_error(rows)
    final = program["2025"]
    delivered = final["delivered_to_date"]
    if delivered + final["additional_expected"] != final["expected_total"]:
        raise ValueError("Check cumulative units")
    return {
        "combined_production": sum(a for a, _ in rows),
        "delivery_less_production": delivered - sum(a for a, _ in rows),
        "nominal_denominators": [str(F(100 * a, p)) for a, p in rows],
        "nearest_pct_kg": [list(map(str, b)) for b in limits],
        "least_error_pp": str(e),
        "optimal_denominator": str(total),
        "at_least_fractional_fall": str(1 - limits[1][1] / limits[0][0]),
    }


def build(root):
    tables = {}
    for file, (page, first) in SOURCES.items():
        text = normalized(PdfReader(root / file).pages[page - 1].extract_text())
        tables[file] = series(text, first, file.startswith("usge"))
        # The 2022 import total resembles the old consumption estimate.
        if (
            file == "usge23.pdf"
            and "total, ge content 35,000 26,000 30,000 30,000 36,000" not in text
        ):
            raise ValueError("Check 2022 imports")
    news = normalized(html_text(root / "gearmy.html"))
    if not ("30,000 kilograms in 2022" in news and "recovers about 3,000 kilograms" in news):
        raise ValueError("Check article and vintage")
    return {
        "program": PROGRAM,
        "arithmetic": reconcile(PROGRAM),
        "dated_consumption_kg": tables,
        "article": {"usage_year": 2022, "kg": 30000, "yearly_recovered": 3000},
        "2022_imports_kg_in_2023_yearbook": 30000,
    }
