"""Keep a stated assembly process separate from candidate trade flows."""

import json
import sys
from hashlib import sha256
from pathlib import Path

from data.evidence import anchors

HERE = Path(__file__).parent


def paths(inputs, node, prefix=()):
    """Trace requirements of one configuration. No substitution or quantity inference."""
    if node in prefix:
        raise ValueError("Cycle in design")
    route = (*prefix, node)
    if node not in inputs:
        yield route
    else:
        for child in inputs[node]:
            yield from paths(inputs, child, route)


def allocation(gain, units, kg, grams, *, other=0, confirmed=0, excluded=0):
    """Interval for units from one candidate pool. 'other' is reserved upstream units."""
    values = gain, units, kg, grams, other, confirmed, excluded
    if any(type(v) is not int or v < 0 for v in values) or grams == 0:
        raise ValueError("Invalid count or mass")
    upper = min(gain - excluded, units - other, kg * 1000 // grams)
    if confirmed > upper:
        raise ValueError("Inconsistent records")
    return confirmed, upper


def inspect_record(year, rows, expected):
    if rows.get("error") or len(rows["data"]) != rows["count"] or rows["count"] != 3:
        raise ValueError("Incomplete export record")
    seen = set()
    for r in rows["data"]:
        code = r["cmdCode"]
        if (
            code not in expected
            or code in seen
            or r["refYear"] != int(year)
            or (r["reporterCode"], r["partnerCode"], r["partner2Code"]) != (156, 704, 0)
            or (r["freqCode"], r["flowCode"], r["motCode"], r["customsCode"])
            != ("A", "X", 0, "C00")
            or r["classificationCode"] != "H6"
            or r["aggrLevel"] != 6
            or not r["isReported"]
            or not r["isOriginalClassification"]
            or r["isAggregate"]
            or r["qtyUnitCode"] != 5
            or r["isQtyEstimated"]
            or r["qty"] != expected[code]["units"]
        ):
            raise ValueError("Export dimension or unit count")
        if code != "852852" and (r["isNetWgtEstimated"] or r["netWgt"] != expected[code]["kg"]):
            raise ValueError("Unverified module mass")
        seen.add(code)


def check(root=None):
    data = json.loads((HERE / "monitor.json").read_bytes())
    us = json.loads((HERE / "diversion.json").read_bytes())["annual"]["triangle"]["examples"][
        "852852"
    ]
    design = data["design"]
    route = ("VN:monitor", "VN:display_module", "CN:open_cell")
    required = list(paths(design["inputs"], "VN:monitor"))
    if (
        route not in required
        or ("VN:monitor", design["marking_basis"]) not in required
        or design["matched_shipments"] is not None
    ):
        raise ValueError("Check ruling scope")
    if root is not None:
        for name, doc in data["documents"].items():
            path = root / name
            if sha256(path.read_bytes()).hexdigest() != doc["sha256"]:
                raise ValueError(f"Changed input {name}")
            if name == "mirror.html":
                anchors(path, doc)
            else:
                inspect_record(
                    path.stem, json.loads(path.read_bytes()), data["china_to_vietnam"][path.stem]
                )
    before, after = (data["china_to_vietnam"][y] for y in ("2024", "2025"))
    gain = us["after"] - us["before"]
    if (gain, before["852852"]["units"], after["852852"]["units"]) != (
        data["us_gain"],
        us["from_china_before"],
        us["from_china"],
    ):
        raise ValueError("Prior comparison changed")
    stress = data["stress"]
    pool = after["852491"]["units"]
    limits = {
        code: allocation(gain, **after[code], grams=stress["minimum_grams"])[1]
        for code in data["candidate_inputs"][route[1]]
    }
    if (
        limits != stress["candidate_max"]
        or round(100 * gain / pool, 2) != stress["with_drivers_fraction_pct"]
        or round(100 * gain / (pool - before["852491"]["units"]), 2)
        != stress["with_drivers_increment_pct"]
        or round(1000 * after["852411"]["kg"] / after["852411"]["units"], 2)
        != stress["without_drivers_mean_grams"]
    ):
        raise ValueError("Scenario changed")
    print(
        f"Checked {len(required)} paths, 2 candidate codes, {gain:,} additional monitors, "
        f"{3 if root else 0} raw files"
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
