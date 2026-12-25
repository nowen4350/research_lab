"""Re-extract selected physical measures from printed tables. No OCR or price-to-mass inference."""

import re

from pypdf import PdfReader


def page(doc, number):
    return " ".join(doc.pages[number - 1].extract_text().split())


def one(pattern, text):
    (match,) = re.findall(pattern, text)
    return match


def cells(text):
    return [int(s.replace(",", "")) if s != "-" else 0 for s in text.split()]


def epa(src):
    book = PdfReader(src / "epa.pdf")
    mass = (page(book, 44) + " " + page(book, 45)).replace("HFC- ", "HFC-")
    countries = page(book, 54)
    if "Table 29." not in mass or "Table 32." not in countries or "preliminary" not in mass:
        raise ValueError("Check table vintage")
    result = {}
    for name in ("HFC-227ea", "HFC-236fa", "HFC-32", "HFC-143a", "HFC-152a"):
        amounts = one(name + r" ((?:[,\d-]+ ){7}[,\d-]+) ", mass)
        tail = one(name + r" (.+?)(?= HFC-)", countries)
        pairs = re.findall(r"([A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)?) \(([<>]?\d+)%\)", tail)
        if len(pairs) != 8:
            raise ValueError("Inspect country schedule")
        years = cells(amounts)
        # The dash for the two import-only chemicals is confirmed by the report's text.
        if "-" in amounts and name not in ("HFC-236fa", "HFC-143a"):
            raise ValueError("Review unreported production")
        result[name] = {
            "production_t": years[-2],
            "imports_t": years[-1],
            "leading_pct": dict(pairs[-2:]),
        }
    return result


LABELS = {
    "concentrate_production": "REO Production",
    "concentrate_sales": "REO Sales",
    "oxide_production": "NdPr Production",
    "sales_equivalent": "NdPr Sales",
}


def report(src):
    annual = PdfReader(src / "mp25.pdf")
    quarter = PdfReader(src / "mp26.pdf")
    y = page(annual, 53)
    q = page(quarter, 44)
    annual_series = {}
    recent = {}
    for name, label in LABELS.items():
        prefix = label + r" Volume \(MTs\) "
        annual_series[name] = cells(one(prefix + r"([\d,]+ [\d,]+ [\d,]+)", y))[::-1]
        if name == "concentrate_sales":
            continue
        match = one(prefix + r"([\d,]+ [\d,]+) [()\d,]+ [()\d]+ ?% ([\d,]+ [\d,]+)", q)
        recent[name] = {"q3": cells(match[0])[::-1], "nine_months": cells(match[1])[::-1]}
    methods = page(quarter, 39)
    new, old = one(r"material conversion ratio of ([\d.]+),.+?ratio of (\d+\.\d+)\.", methods)
    if "not been recast" not in methods or "includes intercompany sales" not in methods:
        raise ValueError("Unexpected sales treatment")
    note = page(quarter, 14)
    floor = int(one(r"shortfall between \$(\d+) and", note))
    upside = int(one(r"will pay the DoW (\d+)% of the amount", note))
    if "reaches full production capacity" not in note:
        raise ValueError("Check timing of upside condition")
    income = one(
        r"Price protection agreement income \$ ([\d,]+) \$ — \$ [\d,]+ N/M "
        r"\$ ([\d,]+)",
        page(quarter, 45),
    )
    return {
        "annual_t_2023_2024_2025": annual_series,
        "t_2025_2026": recent,
        "conversion_per_100": [round(100 * float(k)) for k in [old, new]],
        "benchmark_usd_kg": floor,
        "later_share_pct": upside,
        "protection_thousand_usd_q3_and_ytd_2026": [cells(k)[0] for k in income],
    }


def collect(src):
    return {"mp": report(src), "preliminary_epa_2025_consumptive": epa(src)}
