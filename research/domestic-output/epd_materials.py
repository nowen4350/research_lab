"""Turn reviewed product declarations into product, input, plant and year links."""

import argparse
import hashlib
import json
import logging
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
RECORDS = json.loads((HERE / "epd_materials.json").read_text())
MASS_UNITS = {"percent", "kg"}
SINGLE = "single_plant"
# Scenario for the nominal FALCON area, before any stranding allowance.
KCMIL_MM2 = 0.506707
ALUMINUM_KG_PER_MM2_KM = 2.703


def current(documents):
    """Keep the latest revision of each declaration."""
    latest = {}
    seen = set()
    for doc in documents:
        key = doc["declaration"], doc.get("revision", 1)
        if key in seen:
            raise ValueError(f"Two files share one revision of {doc['declaration']}")
        seen.add(key)
        old = latest.get(doc["declaration"])
        if not old or doc.get("revision", 1) > old.get("revision", 1):
            latest[doc["declaration"]] = doc
    return list(latest.values())


def geography(doc):
    """Use named production sites only. A company address never locates a plant."""
    countries = {p["country"] for p in doc["plants"]}
    if (doc["scope"] == "unlocated") != (not countries):
        raise ValueError(f"Scope and plants disagree in {doc['file']}")
    if (doc["scope"] == SINGLE) and len(doc["plants"]) != 1:
        raise ValueError(f"Single-plant scope needs one plant in {doc['file']}")
    if not countries:
        return "unknown"
    if countries == {"US"}:
        return "US"
    return "mixed" if "US" in countries else "foreign"


def check_quantities(doc):
    """Accept only mass units, and require components to account for the product."""
    comp = doc["composition"]
    if not comp["rows"]:
        return
    if comp["unit"] not in MASS_UNITS or not comp["per"]:
        raise ValueError(f"{comp['unit']} is not a material quantity in {doc['file']}")
    if comp["basis"] == "point":
        if any(value < 0 for _, value in comp["rows"]):
            raise ValueError(f"Negative quantity in {doc['file']}")
        total = 100 if comp["unit"] == "percent" else doc["declared_mass"]["kg"]
        if abs(sum(value for _, value in comp["rows"]) - total) > 0.01:
            raise ValueError(f"Components do not sum to {total} in {doc['file']}")
    if comp["basis"] == "range":
        if comp["unit"] != "percent" or any(
            not 0 <= lo <= hi <= 100 for _, (lo, hi) in comp["rows"]
        ):
            raise ValueError(f"Invalid percentage range in {doc['file']}")
        low, high = (sum(r[1][i] for r in comp["rows"]) for i in (0, 1))
        if not low <= 100 <= high:
            raise ValueError(f"Ranges cannot reach 100% in {doc['file']}")


def links(documents):
    """List each usable input with the plants its quantity describes."""
    rows = []
    for doc in current(documents):
        check_quantities(doc)
        where = geography(doc)
        comp = doc["composition"]
        if comp["basis"] not in {"point", "range"}:
            continue
        page = next(a["page"] for a in doc["anchors"] if a["field"] == "composition")
        for name, value in comp["rows"]:
            rows.append(
                {
                    "declaration": doc["declaration"],
                    "producer": doc["producer"],
                    "basis": comp["basis"],
                    "product": doc["product"],
                    "input": name,
                    "value": value,
                    "unit": comp["unit"],
                    "per": comp["per"],
                    "plants": [p["place"] for p in doc["plants"]],
                    "geography": where,
                    "applies_to": "plant" if doc["scope"] == SINGLE else "plant group",
                    "input_origin": None,
                    "year": doc["year"],
                    "conflicts": doc["conflicts"],
                    "source": f"{doc['url']}#page={page}",
                }
            )
    return rows


def plant_links(rows):
    """Reviewed quantities for one US plant in one known data year."""
    return [
        row
        for row in rows
        if row["geography"] == "US"
        and row["applies_to"] == "plant"
        and row["basis"] == "point"
        and row["year"] is not None
        and not row["conflicts"]
    ]


def state(place):
    return place.rsplit(", ", 1)[-1]


def falcon_check(documents):
    """Compare the EPD interpretation with an assumed 1,590 kcmil straight conductor."""
    doc = next(d for d in current(documents) if d["product"].startswith("FALCON"))
    share = dict(doc["composition"]["rows"])["aluminum"] / 100
    declared = share * doc["declared_mass"]["kg"]
    minimum = 1590 * KCMIL_MM2 * ALUMINUM_KG_PER_MM2_KM
    return {
        "implied_kg_per_km": round(declared),
        "nominal_straight_kg_per_km": round(minimum),
        "gap_percent": round(100 * (declared / minimum - 1), 1),
    }


def summary(documents):
    docs = current(documents)
    rows = links(documents)
    reviewed = plant_links(rows)
    us = [r for r in rows if r["geography"] == "US"]
    plant = [r for r in us if r["applies_to"] == "plant"]
    address = {"right_state": 0, "wrong_place": 0, "cannot_tell": 0}
    for doc in docs:
        if not doc["plants"]:
            address["cannot_tell"] += 1
        elif {state(p["place"]) for p in doc["plants"]} == {state(doc["address"])}:
            address["right_state"] += 1
        else:
            address["wrong_place"] += 1
    return {
        "files": len(documents),
        "declarations": len(docs),
        "geography": {
            g: sum(geography(d) == g for d in docs) for g in ("US", "foreign", "unknown")
        },
        "us_single_plant_declarations": sum(
            geography(d) == "US" and d["scope"] == SINGLE for d in docs
        ),
        "named_us_plants": len(
            {p["place"] for d in docs for p in d["plants"] if p["country"] == "US"}
        ),
        "numeric_rows_in_files": sum(len(d["composition"]["rows"]) for d in documents),
        "usable_rows": len(rows),
        "us_rows": len(us),
        "us_single_plant_rows": len(plant),
        "us_single_plant_rows_without_conflict": sum(not r["conflicts"] for r in plant),
        "declarations_with_plant_links": len({r["declaration"] for r in reviewed}),
        "plant_links": len(reviewed),
        "rows_with_observed_input_origin": sum(r["input_origin"] is not None for r in rows),
        "company_address_as_plant": address,
        "falcon_aluminum": falcon_check(documents),
    }


def flat(text):
    return re.sub(r"\s+", " ", text.replace("\u2019", "'")).casefold()


def verify(root, documents):
    """Check each file digest, then find every cited phrase on its cited page."""
    from pypdf import PdfReader

    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    found = 0
    for doc in documents:
        path = root / doc["file"]
        with path.open("rb") as source:
            if hashlib.file_digest(source, "sha256").hexdigest() != doc["sha256"]:
                raise ValueError(f"Changed source {path}")
        reader = PdfReader(path)
        pages = {}
        for anchor in doc["anchors"]:
            number = anchor["page"]
            if number not in pages:
                pages[number] = flat(reader.pages[number - 1].extract_text())
            for phrase in anchor["text"]:
                if flat(phrase) not in pages[number]:
                    raise ValueError(f"{doc['file']} p. {number} lacks {phrase!r}")
                found += 1
    if not found:
        raise ValueError("No cited phrases checked")
    return found


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--links", action="store_true", help="include ranges and flagged estimates")
    output.add_argument("--plant-links", action="store_true", help="only dated US plant quantities")
    parser.add_argument("--sources", type=Path, help="also check private PDFs")
    args = parser.parse_args()
    data = RECORDS["documents"]
    if args.plant_links:
        result = plant_links(links(data))
    else:
        result = links(data) if args.links else summary(data)
    if args.sources:
        count = verify(args.sources, data)
        print(
            f"Verified {len(data)} documents and {count} phrases on their cited pages",
            file=sys.stderr,
        )
    print(json.dumps(result, indent=2))
