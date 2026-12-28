"""Separate copper geometry, electrostatic transfer and a conditional noise preference."""

import argparse
import hashlib
import json
import logging
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).parent
RESULTS = HERE / "pad-results.json"


def divider(upper_k, lower_k=10.2, tap_ohm=49.9):
    if lower_k <= 0 or min(tap_ohm, upper_k) < 0:
        raise ValueError("Invalid divider")
    return 0.8 * (1 + (upper_k + tap_ohm / 1000) / lower_k)


def editions(high):
    if not 0 < high < 1:
        raise ValueError("Expected finite ideal switch duty")
    result = {}
    for k, r in [("files", 53.6), ("guide", 143)]:
        magnitude = divider(r)
        result[k] = dict(
            r3_kohm=r,
            magnitude_v=magnitude,
            min_duty=magnitude / (16 + magnitude),
            max_duty=magnitude / (8 + magnitude),
            implied_input_v=magnitude * (1 - high) / high,
        )
    return result


def stress(row, ratio):
    """Normalize common slew and system return weight to one."""
    if ratio <= 0:
        raise ValueError("Use positive impedance weights")
    return max(row["system_ff"], ratio * row["ref_ff"])


def decision(old, new):
    if not (0 < new["system_ff"] < old["system_ff"] and 0 < old["ref_ff"] < new["ref_ff"]):
        raise ValueError("Retest the two signs before applying the crossing theorem")
    out = dict(tie_ratio=old["system_ff"] / new["ref_ff"])
    for k in ("ref", "system", "feedback", "total"):
        out[k + "_pct"] = 100 * (new[k + "_ff"] / old[k + "_ff"] - 1)
    for key, w in [("equal", 1), ("tenth", 0.1)]:
        out[key + "_pct"] = 100 * (stress(new, w) / stress(old, w) - 1)
    return out


def rounded(obj):
    if isinstance(obj, dict):
        return {k: rounded(v) for k, v in obj.items()}
    if isinstance(obj, float):
        return round(obj, 6)
    return obj


def build(data, high):
    g = data["geometry"]
    if g["divider"] != {"R2": "49.9", "R3": "53.6 k", "R4": "10.2 k"}:
        raise ValueError("New feedback variant")
    if not 0 < g["sw_to_ref_mm2"] < g["sw_to_extended_mm2"] <= g["sw_pour_mm2"]:
        raise ValueError("Reconsider the copper comparison")
    if set(data["meshes"]) != {"center", "wider", "finer", "offset"}:
        raise ValueError("Missing mesh check")
    compare = {}
    for name, m in data["meshes"].items():
        a, b = m["base"], m["extended"]
        diff = b["total_ff"] - a["total_ff"]
        if not (diff > 0 and abs(diff - m["change_ff"]) < 1e-4 and m["clamps"] > 0):
            raise ValueError("Check energy identity or clamp geometry")
        compare[name] = decision(a, b)
    return rounded(
        dict(
            raw=data,
            divider=editions(high),
            comparisons=compare,
            overlap_pct=100 * g["sw_to_ref_mm2"] / g["sw_pour_mm2"],
            extended_pct=100 * g["sw_to_extended_mm2"] / g["sw_pour_mm2"],
        )
    )


def remeasure(root):
    from pad_field import run_meshes

    from data.evidence import anchors, archived, read

    logging.getLogger("pypdf").setLevel(logging.ERROR)
    inputs = read(HERE / "pad-inputs.json")
    d = root / inputs["version"]
    docs = inputs["documents"]
    for k, r in docs.items():
        if k != "cad.zip":
            anchors(archived(d, Path(k).stem, r), r)
            continue
        path = d / k
        if (
            path.stat().st_size != r["bytes"]
            or hashlib.sha256(path.read_bytes()).hexdigest() != r["sha256"]
        ):
            raise ValueError("CAD archive changed")
        with ZipFile(path) as z:
            (member,) = r["checks"]
            if hashlib.sha256(z.read(member["member"])).hexdigest() != member["digest"]:
                raise ValueError("PCB changed")
    print(
        len(docs), "files and", sum(len(v["checks"]) for v in docs.values()), "checks", flush=True
    )
    return run_meshes(d / "cad.zip", d / "layout.pdf")


def main():
    from data.evidence import read

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    if args.write and not args.root:
        p.error("--write requires the original inputs")
    data = rounded(remeasure(args.root)) if args.root else read(RESULTS)["raw"]
    high = read(HERE / "buck-results.json")["figures"]["trace"]["median_high"]
    result = build(data, high)
    if args.write:
        RESULTS.write_text(json.dumps(result, indent=2) + "\n")
    if result != read(RESULTS):
        raise SystemExit("Field or inference mismatch")
    count = sum(s["points"] for s in data["geometry"]["plots"].values())
    print(
        "Two divider readings,",
        count,
        "plot vertices, four mesh pairs, two return weights",
        "from native CAD" if args.root else "from saved aggregates",
    )


if __name__ == "__main__":
    main()
