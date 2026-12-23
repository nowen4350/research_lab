"""Which robot designs support a magnet mass per service hour? Refuse the rest, with reasons."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from pypdf import PdfReader

RECORD = Path(__file__).with_name("magnet-hours.json")
WEIGHED = {"measured", "manufacturer"}


def gaps(design):
    """Reasons a design cannot give a whole-robot ratio. An empty list means it can."""
    magnet, hours = design["magnet"], design["hours"]
    missing = []
    if not design["chemistry"]:
        missing.append("chemistry")
    if not magnet:
        missing.append("magnet mass")
    else:
        if magnet["scope"] != "whole robot":
            missing.append("whole-robot scope")
        if magnet["basis"] not in WEIGHED:
            missing.append("weighed mass")
    if not hours:
        missing.append("service hours")
    elif hours["event"] != "product life" or hours["basis"] != "observed":
        missing.append("hours to end of service")
    return missing


def intensity(grams, hours):
    """Bounds in mg of finished magnet per service hour. Assumes no replacement magnets."""
    (g_low, g_high), (h_low, h_high) = grams, hours
    if not (0 <= g_low <= g_high and 0 < h_low <= h_high):
        raise ValueError("Ordered, nonnegative masses and positive hours required")
    return 1000 * g_low / h_high, 1000 * g_high / h_low


def ratio(design):
    if missing := gaps(design):
        raise ValueError(f"{design['name']} lacks {', '.join(missing)}")
    magnet, hours = design["magnet"], design["hours"]
    return intensity((magnet["low"], magnet["high"]), (hours["low"], hours["high"]))


def arc_mass(bore, gap, thickness, length, coverage, density):
    """Grams in uniform surface arcs. Lengths in mm, density in g/cm3."""
    outer = bore / 2 - gap
    inner = outer - thickness
    if min(inner, gap, thickness, length, density) <= 0 or not 0 < coverage <= 1:
        raise ValueError("Impossible rotor")
    return math.pi * (outer**2 - inner**2) * length * coverage * density / 1000


def vacuum_hours():
    """Life in hours: 100 h or 104 h a year, at 6 years and at one standard deviation of 3."""
    return {years: (100 * years, 104 * years) for years in (3, 6, 9)}


def summary(record):
    designs = record["designs"]
    if not designs:
        raise ValueError("No designs to check")
    return {
        "designs": len(designs),
        "supported": [d["name"] for d in designs if not gaps(d)],
        "gaps": {d["name"]: gaps(d) for d in designs},
        "joint_motor_g": [round(arc_mass(80, 0.5, 2, 20, 5 / 6, d), 1) for d in (7.4, 7.5, 7.6)],
        "vacuum_mg_per_hour_per_gram": {
            str(y): [round(v, 2) for v in intensity((1, 1), h)] for y, h in vacuum_hours().items()
        },
    }


def flat(text):
    return " ".join(text.split())


def check_sources(record, folder):
    """Match every pinned file, page quotation and whole-document term count."""
    seen = {"files": 0, "quotes": 0, "term_counts": 0}
    for name, source in record["sources"].items():
        path = folder / f"{name}.pdf"
        if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError(f"Changed source: {name}")
        pages = PdfReader(path).pages
        for number, quotes in source["quotes"].items():
            text = flat(pages[int(number) - 1].extract_text())
            for quote in quotes:
                if quote not in text:
                    raise ValueError(f"{name} p. {number} lacks {quote!r}")
                seen["quotes"] += 1
        if terms := source.get("terms"):
            text = " ".join(page.extract_text() for page in pages).lower()
            for term, count in terms.items():
                if text.count(term) != count:
                    raise ValueError(f"{name}: {term} appears {text.count(term)} times")
                seen["term_counts"] += 1
        seen["files"] += 1
    if not all(seen.values()):
        raise ValueError("Nothing checked")
    return seen


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sources", type=Path, help="Folder with the pinned PDFs")
    args = ap.parse_args()
    record = json.loads(RECORD.read_text())
    out = summary(record)
    if args.sources:
        out["checked"] = check_sources(record, args.sources)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
