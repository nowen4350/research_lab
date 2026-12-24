"""Test each transformer lead against the full proof a US factory record needs."""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RECORDS = HERE / "factory.json"
RESULT = HERE / "factory-result.json"
DOMESTIC = ROOT / "research/domestic-output"


def gaps(lead, limits, window):
    """Return every requirement the lead leaves unproved. An empty list passes."""
    found = []
    ratings = lead["kva"]
    # Every stated rating must fit, so a fan rating above the limit cannot hide behind the base.
    if not ratings or any(
        r is None or not limits["above"] < r <= limits["through"] for r in ratings
    ):
        found.append("rating")
    if lead["liquid"] is not True:
        found.append("liquid")
    if not lead["built"] or not window[0] <= int(lead["built"][:4]) <= window[1]:
        found.append("build date")
    if not lead["plant"]:
        found.append("plant")
    if lead["country"] != "US":
        found.append("US origin")
    if not lead["specific_unit"]:
        found.append("finished unit")
    return found


def plate_errors(plate):
    """Check engraved numbers that must agree if the plate describes one real design."""
    found = []
    for volts, amps in plate["taps"]:
        # The top rating sets the current. Older plates round to 0.01 A, newer ones to 1 A.
        current = max(plate["kva"]) * 1000 / (math.sqrt(3) * volts)
        if abs(current - amps) > plate["amp_rounding"]:
            found.append(f"current at {volts} V")
    pounds = plate["pounds"]
    if pounds["core_and_coils"] + pounds["oil"] + pounds["case"] != pounds["total"]:
        found.append("weight")
    # Broad band covering mineral oil and natural esters in pounds per US gallon.
    if not 7.0 <= pounds["oil"] / plate["gallons"] <= 7.8:
        found.append("fluid density")
    return found


def analyze(data):
    limits, window = data["kva"], data["window"]
    leads = [
        {
            "source": lead["source"],
            "plant": lead["plant"],
            "missing": gaps(lead, limits, window),
        }
        for lead in data["leads"]
    ]
    passed = [lead for lead in data["leads"] if not gaps(lead, limits, window)]
    for lead in passed:
        plate = data["plates"].get(lead["source"])
        if not plate or lead["kva"] != plate["kva"] or lead["built"] != plate["built"]:
            raise ValueError(f"No matching plate for {lead['source']}")
        if errors := plate_errors(plate):
            raise ValueError(f"Inconsistent plate {lead['source']}: {errors}")
    serials = {data["plates"][lead["source"]]["serial"] for lead in passed}
    if len(serials) != len(passed):
        raise ValueError("A physical unit was counted twice")

    screen = json.loads((DOMESTIC / "result.json").read_text())["trade"]["reversals"]
    codes = {row["code"] for row in screen}
    products = json.loads((DOMESTIC / "producers.json").read_text())["products"]
    # Magnesium stopped and refrigerator-freezers continued before the three-product sample.
    settled = {"810411", "841810"} | {p["hs92"] for p in products if p["status"] == "confirmed"}
    after = settled | ({data["hs92"]} if passed else set())
    if not settled <= codes or data["hs92"] not in codes:
        raise ValueError("Product missing from the trade screen")

    def by_year(rows, value):
        return {
            str(y): sum(value(lead) for lead in rows if lead["built"][:4] == str(y))
            for y in range(window[0], window[1] + 1)
        }

    lot = data["seller_lot"]
    return {
        "status": "confirmed" if passed else "unresolved",
        "leads": leads,
        "minimum_units_by_year": by_year(passed, lambda lead: 1),
        "minimum_base_kva_by_year": by_year(passed, lambda lead: min(lead["kva"])),
        "seller_reported_units": lot["undamaged"] + lot["damaged"],
        "seller_reported_kva": (lot["undamaged"] + lot["damaged"]) * lot["kva"],
        # Units from one seller chain may share a photo or listing error, so drop them together.
        "units_left_without_lot": {
            name: by_year([lead for lead in passed if lead["lot"] != name], lambda lead: 1)
            for name in sorted({lead["lot"] for lead in passed})
        },
        "unresolved_reversals": {"before": len(codes - settled), "after": len(codes - after)},
        "domestic_share": None,
    }


def check(root, data):
    sys.path.insert(0, str(ROOT))
    from data.evidence import anchors, archived

    images = []
    for key, record in data["sources"].items():
        if record["format"] == "webp":
            raw = (root / f"{key}.webp").read_bytes()
            if len(raw) != record["bytes"] or hashlib.sha256(raw).hexdigest() != record["sha256"]:
                raise ValueError(f"Changed input {key}.webp")
            images.append(key)
            continue
        path = archived(root, key, record)
        if record["format"] == "jpg":
            images.append(key)
        else:
            anchors(path, record)
    if len(data["sources"]) != 34 or len(images) != 8:
        raise ValueError("Expected 34 sources, including eight images")
    return len(data["sources"]), images


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="private source files")
    parser.add_argument("--write", action="store_true", help="refresh the public result")
    args = parser.parse_args()
    data = json.loads(RECORDS.read_text())
    result = analyze(data)
    if args.write:
        RESULT.write_text(json.dumps(result, indent=2) + "\n")
    if json.loads(RESULT.read_text()) != result:
        raise SystemExit("factory-result.json is out of date")
    passed = sum(not lead["missing"] for lead in result["leads"])
    print(f"{result['status']}: {passed} of {len(result['leads'])} leads meet all six tests")
    print(f"unresolved reversals {result['unresolved_reversals']}")
    if args.check:
        count, images = check(args.check, data)
        print(f"{count} files match, {count - len(images)} with text anchors")
        print(f"read by eye: {', '.join(images)}")


if __name__ == "__main__":
    main()
