"""TI TIDA-050053 candidate study. Keep CAD import separate from the continuous proof."""

import argparse
import csv
import json
import logging
from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path

from converter_layout import netlist, verify, via_centers

HERE = Path(__file__).parent
RESULT = HERE / "converter-results.json"
LO, HI = F(57, 5), F(63, 5)
SLOW, FAST = (F(423, 1000), F(583, 1000)), (F(94, 100), F(1431, 1000))
FLOOR = F(41, 10)
OLD, NEW = F(12), F(34, 5)
PINS = {
    "U1.1": "RT",
    "U1.4": "-Vo",
    "JP1.1": "RT",
    "JP1.2": "NetJP1_2",
    "R6.2": "NetJP1_2",
    "R6.1": "-Vo",
    "U1.5": "SW",
    "U1.8": "FB",
    "L1.1": "SW",
    "L1.2": "GND",
    "C11.2": "FB",
    **{f"C{i}.{j}": node for i in (2, 3, 4) for j, node in [(1, "GND"), (2, "-Vo")]},
}


def corner(u, v, i, inductance, f):
    g = u / (u + v)
    mean = i / g
    swing = v * g / (2 * inductance * f)
    a = i * (1 - g)
    b = swing * g
    t = min(F(1), (a + b) / (2 * b))
    return dict(
        valley=mean - swing,
        peak=mean + swing,
        charge=t * (a + b * (1 - t)),
        on_ns=1000 * (1 - g) / f,
        off_ns=1000 * g / f,
        vin=u + v,
    )


def variants(fast, small):
    inductance = NEW if small else OLD
    frequencies = FAST if fast else SLOW
    return [
        corner(*args)
        for args in product(
            (F(8), F(16)),
            (LO, HI),
            (F(2, 5), F(6, 5)),
            (inductance * F(4, 5), inductance * F(6, 5)),
            frequencies,
        )
    ]


def accept(revised, fast, small, count, limit=FLOOR):
    corners = variants(fast, small)
    if min(x["valley"] for x in corners) <= 0 or max(x["valley"] for x in corners) >= F(29, 10):
        return False
    f = (FAST if fast else SLOW)[0]
    return revised and all(
        x["peak"] <= F(18, 5)
        and x["vin"] <= 30
        and x["on_ns"] >= 70
        and x["off_ns"] >= 140
        and x["charge"] <= f * count * limit / 10
        for x in corners
    )


def rounded(x):
    return round(float(x), 7)


def build():
    winners = []
    for rev, fast, small, *bits in product((False, True), repeat=6):
        if accept(rev, fast, small, sum(bits)):
            winners.append([i for i, pop in enumerate(bits, 2) if pop])
    envelope = variants(True, True)
    load = max(x["charge"] for x in envelope)
    return dict(
        populations=winners,
        vertex_count=len(envelope),
        divider_v=[
            rounded(ref * (1 + F("143.0499") * a / (F("10.2") * b)) + err)
            for ref, a, b, err in [
                (F(".784"), 99, 101, F("-.022")),
                (F(".816"), 101, 99, F(".022")),
            ]
        ],
        valley_a=[rounded(f(x["valley"] for x in envelope)) for f in (min, max)],
        peak_a=rounded(max(x["peak"] for x in envelope)),
        old_valley_a=rounded(corner(F(8), F("12.5"), F("1.2"), OLD, F("1.2"))["valley"]),
        threshold_uf=rounded(load / (FAST[0] * 2 * F(".1"))),
        swing_mv={
            name: rounded(1000 * load / (freq * count * cap))
            for name, freq, count, cap in [
                ("slow_three", SLOW[0], 3, FLOOR),
                ("fast_one", FAST[0], 1, FLOOR),
                ("fast_two", FAST[0], 2, FLOOR),
                ("fast_three", FAST[0], 3, FLOOR),
                ("stress_two", FAST[0], 2, F("3.9")),
            ]
        },
        positions_mil=dict(original=[159, -199], selected=[159, -262], move=63),
        positions_mm=dict(
            length=1.6002, inner_margin=rounded(F("6.6548") - F("6.25") - F(".3302"))
        ),
    )


def native(folder):
    import struct
    from io import BytesIO
    from zipfile import ZipFile

    import olefile
    from pad_field import records

    with ZipFile(folder / "cad.zip") as z:
        data = z.read("5_TIDA050053-CAD-Files/TIDA-050053.PcbDoc")
    with olefile.OleFileIO(BytesIO(data)) as doc:
        nets = [v["NAME"] for v in records(doc, "Nets")]
        parts = list(records(doc, "Components"))
        center = next(v for v in parts if v.get("SOURCEDESIGNATOR") == "L1")
        if (center["X"], center["Y"]) != ("2276mil", "2907mil"):
            raise ValueError("L1 moved")
        pairs = {}
        for number, v in records(doc, "Pads", 2):
            net, part = struct.unpack_from("<H2xH", v, 3)
            key = parts[part]["SOURCEDESIGNATOR"] + "." + number
            pairs[key] = nets[net]
        vias = []
        for v in records(doc, "Vias", 3):
            x, y, diam = struct.unpack_from("<iii", v, 13)
            vias.append((x - 22760000, y - 29070000, diam))
        if len(vias) != 95 or [p for p in vias if max(abs(p[0]), abs(p[1])) < 2620000] != [
            (1590000, -1990000, 260000)
        ]:
            raise ValueError("Changed via footprint")
        rules = doc.openstream("Rules6/Data").read()
        for rule, gap in [(b"Clearance", b"7mil"), (b"Clearance_Poly", b"8.5mil")]:
            if not any(
                b"|NAME=" + rule + b"|" in r and b"|GAP=" + gap + b"|" in r
                for r in rules.split(b"\0")
            ):
                raise ValueError("Native clearances changed")
    return pairs


def review(folder):
    from data.evidence import anchors, archived, read

    logging.getLogger("pypdf").setLevel(logging.ERROR)
    docs = read(HERE / "converter-readings.json")["documents"]
    if set(docs) != {"ti-board", "ti-bom", "ti-chip", "l12", "l68"}:
        raise ValueError("Missing document")
    for k, doc in docs.items():
        anchors(archived(folder, k, doc), doc)
    from converter_drawing import audit

    audit(folder)
    checks = verify(folder)
    kit = folder / "Kit.kicad_pcb"
    nodes = netlist(kit)
    if nodes != native(folder) or not PINS.items() <= nodes.items():
        raise ValueError("Net mismatch")
    centers = [tuple(map(F, v.split())) for v in via_centers(kit)]
    if min(max(abs(x - F("161.0569")), abs(y - F("103.0097"))) for x, y in centers) != F("6.6548"):
        raise ValueError("Recheck mil transformation")
    with (folder / "assembly.csv").open() as f:
        rows = list(csv.reader(f))[1:]
    if len(rows) != 47 or {r[0] for r in rows if r[2] == "omit"} != {"C6", "C4"}:
        raise ValueError("Assembly")
    for name, value in [
        ("L1", "7447709006"),
        ("R3", "143k 1% 0603"),
        ("C11", "C0603C470J5GAC7411"),
    ]:
        if [name, value, "fit"] not in rows:
            raise ValueError(name)
    warnings = Counter(r["type"] for r in read(folder / "Kit.json")["violations"])
    print(checks, dict(warnings))
    print(
        len(nodes),
        "pads",
        len(centers),
        "vias",
        len(set(nodes.values())),
        "nets",
        len(rows),
        "component positions",
        sum(len(r["checks"]) for r in docs.values()),
        "source checks",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--layout", type=Path)
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    body = json.dumps(build(), indent=2) + "\n"
    if args.save:
        RESULT.write_text(body)
    if body != RESULT.read_text():
        raise ValueError("Rebuild converter-results.json")
    if args.layout:
        review(args.layout)
    print("64 assemblies and 32 electrical vertices per configuration")
