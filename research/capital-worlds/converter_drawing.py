"""Single-sheet connection drawing for one imported board. Independent pin roster."""

import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
from xml.etree import ElementTree

from converter_layout import netlist


def uid(key):
    return str(uuid5(NAMESPACE_URL, "research-lab/converter/v1/" + key))


# Pin numbers follow physical pad numbering. GND and -Vo must remain distinct.
BANKS = [
    (
        "Supply and switch",
        [
            ("U1", "TPS62933DRLR", "RT EN VIN -Vo SW BST SS FB"),
            ("J2", "input  8 to 16 V", "VIN GND"),
            ("L1", "6.8 uH  /  10 mm max", "SW GND"),
            ("C7", "10 uF", "VIN GND"),
            ("C8", "10 uF", "VIN GND"),
            ("C6", "10 uF  /  DNP", "VIN GND"),
            ("C9", "100 nF", "VIN GND"),
            ("C13", "100 nF", "VIN -Vo"),
            ("C1", "100 nF", "SW NetC1_2"),
        ],
    ),
    (
        "Output and setpoint",
        [
            ("J1", "output  -12 V", "GND -Vo"),
            ("C2", "22 uF", "GND -Vo"),
            ("C3", "22 uF", "GND -Vo"),
            ("C4", "22 uF  /  DNP", "GND -Vo"),
            ("C5", "100 nF", "GND -Vo"),
            ("R2", "49.9 ohm", "NetR2_1 GND"),
            ("R3", "143k  /  1%", "FB NetR2_1"),
            ("R4", "10.2k", "-Vo FB"),
            ("R5", "0 ohm", "NetC11_1 NetR2_1"),
            ("C11", "47 pF", "NetC11_1 FB"),
        ],
    ),
    (
        "Enable and sequencing",
        [
            ("Q1", "ZXTP19100CFFTA", "NetQ1_1 VIN NetQ1_3"),
            ("U2", "LM431BCM3", "NetR9_1 NetR7_1 GND"),
            ("R7", "45.3k", "NetR7_1 VIN"),
            ("R8", "24.9k", "GND NetR7_1"),
            ("R9", "49.9k", "NetR9_1 VIN"),
            ("R10", "10k", "NetR9_1 NetQ1_1"),
            ("R11", "63.4k", "NetQ1_3 EN"),
            ("R12", "13.2k", "-Vo EN"),
            ("C10", "33 nF", "SS -Vo"),
            ("R1", "0 ohm", "BST NetC1_2"),
        ],
    ),
    (
        "Clock and terminals",
        [
            ("JP1", "bridge 1 and 2", "RT NetJP1_2"),
            ("R6", "0 ohm", "-Vo NetJP1_2"),
            *[
                (f"TP{i}", "terminal" if i in (1, 2, 5, 6) else "test point", n)
                for i, n in enumerate(["VIN", "GND", "VIN", "GND", "GND", "-Vo", "-Vo", "GND"], 1)
            ],
        ],
    ),
    (
        "Measurement",
        [
            (f"TP{i}", "test point", n)
            for i, n in enumerate(["SW", "NetR2_1", "SS", "EN", "GND", "GND", "GND", "-Vo"], 9)
        ],
    ),
]


def text(t, x, y, size):
    return (
        f'(text "{t}" (exclude_from_sim no) (at {x} {y} 0) '
        f'(effects (font (size {size} {size})) (justify left)) (uuid "{uid(t)}"))'
    )


def stroke(x, y, a, b):
    return f"""(polyline (pts (xy {x} {y}) (xy {a} {b}))
        (stroke (width 0.32) (type default)) (fill (type none)))"""


def body(ref):
    if ref == "L1":
        return "".join(
            (
                f"(arc (start {x} 0) (mid {x + 1.27} 1.27) (end {x + 2.54} 0)"
                f" (stroke (width 0.3) (type default)) (fill (type none)))"
            )
            for x in (-5.08, -2.54, 0, 2.54)
        )
    if ref.startswith("C"):
        return "".join(
            [
                stroke(-5.08, 0, -0.76, 0),
                stroke(5.08, 0, 0.76, 0),
                stroke(-0.76, -2, -0.76, 2),
                stroke(0.76, -2, 0.76, 2),
            ]
        )
    if ref.startswith("TP"):
        return (
            "(circle (center -4.318 0) (radius 0.762)"
            " (stroke (width 0.254) (type default)) (fill (type none)))"
        )
    h = 10.16 if ref == "U1" else 2.54
    return f"""(rectangle (start -5.08 {h}) (end 5.08 {-h})
        (stroke (width 0.254) (type default)) (fill (type background)))"""


def symbol(ref, label, names, x, y, foot, part):
    offset = 12.7 if ref == "U1" else 4.445
    props = (
        f'(property "Reference" "{ref}" (at {x} {y - offset} 0)'
        f" (effects (font (size 1.4 1.4) (bold yes))))"
    )
    for k, v in [("Value", part), ("Footprint", foot)]:
        props += f'(property "{k}" "{v}" (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))'
    props += f'(property "Role" "{label}" (at {x} {y + offset} 0) (effects (font (size 1.1 1.1))))'
    flags = "(in_bom yes) (on_board yes)"
    dnp = "yes" if ref in ("C4", "C6") else "no"
    lib = (
        f'(symbol "Kit:{ref}" (pin_names (offset 0.7)) {flags}'
        f' (symbol "{ref}_0_1" {body(ref)}) (symbol "{ref}_1_1" '
    )
    sch = (
        f'(symbol (lib_id "Kit:{ref}") (at {x} {y} 0) (unit 1) {flags}'
        f' (dnp {dnp}) (uuid "{uid(ref)}") {props}'
    )
    labels = []
    for i, name in enumerate(names, 1):
        left = i <= (len(names) + 1) // 2
        side = -1 if left else 1
        dy = (
            [7.62, 2.54, -2.54, -7.62][(i - 1) % 4]
            if ref == "U1"
            else (1.27 if i == 1 else -1.27)
            if len(names) == 3 and left
            else 0
        )
        title = ["RT", "EN", "VIN", "REF", "SW", "BST", "SS", "FB"][i - 1] if ref == "U1" else "~"
        lib += f"""(pin passive line (at {side * 10.16} {dy} {0 if left else 180}) (length 5.08)
             (name "{title}" (effects (font (size 1 1))))
         (number "{i}" (effects (font (size 1 1)))))"""
        sch += f'(pin "{i}" (uuid "{uid(ref + "." + str(i))}"))'
        labels.append(f"""(global_label "{name}" (shape bidirectional)
            (at {x + side * 10.16} {y - dy} {180 if left else 0})
            (effects (font (size 1.15 1.15)) (justify {"right" if left else "left"}))
            (uuid "{uid(ref + "_" + str(i))}"))""")
    sch += f'(instances (project "Kit" (path "/{uid("root")}" (reference "{ref}") (unit 1)))))'
    return lib + "))", sch + "".join(labels)


def sheet(folder):
    target = folder / "Kit.kicad_pcb"
    board = target.read_text()
    metadata = {}

    def relink(match):
        block = match.group()
        if "(pad " not in block:
            if "CE_Mark_5mm" not in block and "WEEE_Minimum" not in block:
                raise ValueError("unexpected footprint")
            return ""
        ref = re.search('property "Reference" "([^"]+)"', block)[1]
        part = re.search('property "Value" "([^"]+)"', block)[1]
        foot = re.search('footprint "([^"]+)"', block)[1]
        metadata[ref] = (foot, part)
        role = next(v for _, items in BANKS for n, v, _ in items if n == ref)
        field = (
            f'(property "Role" "{role}" (at 0 0 0) (layer "F.Fab") (hide yes)'
            f' (uuid "{uid(ref + "-role")}") (effects (font (size 1 1) (thickness 0.15))))'
        )
        block = block.replace('(property "Value"', field + ' (property "Value"')
        block = re.sub(r'\(path "[^"]+"\)', f'(path "/{uid(ref)}")', block)
        return re.sub(
            r'\(sheetname "[^"]*"\).*?\(sheetfile "[^"]*"\)',
            '(sheetname "") (sheetfile "Kit.kicad_sch")',
            block,
            flags=re.S,
        )

    board = re.sub(r"\n\t\(footprint .*?\n\t\)", relink, board, flags=re.S)

    # Remove off-board plot legends from metal and mask.
    def legend(m):
        a = m.group()
        return "" if "159.87632" in a else a

    board = re.sub(r"\n\t\(gr_text .*?\n\t\)", legend, board, flags=re.S)
    lib = []
    items = [
        text("INVERTING SUPPLY    /    CONNECTION DRAWING     +     LAB VARIANT", 18, 17, 2.4),
        text(
            "Each port joins all occurrences of the same label."
            " U1 pin 4 is the negative output. System ground is separate. Research use only.",
            18,
            24,
            1.4,
        ),
        text(
            "Check effective L and C under load, both current limits, ripple"
            " and loop stability before release. JP1 is shown without its removable shunt.",
            18,
            264,
            1.3,
        ),
    ]
    for col, (title, parts) in enumerate(BANKS):
        x = round(48.26 + col * 80.01, 3)
        items.append(text(f"0{col + 1}    {title}", x - 30, 35, 1.68))
        y = 50.8
        for ref, role, nets in parts:
            step = 2 if ref == "U1" else 1
            a, b = symbol(
                ref, role, nets.split(), x, round(y + (step - 1) * 10.16, 3), *metadata.pop(ref)
            )
            lib.append(a)
            items.append(b)
            y += step * 20.32
    if metadata:
        raise ValueError(metadata)
    target.write_text(board)
    (folder / "Kit.kicad_sch").write_text(f"""(kicad_sch (version 20250114) (generator "eeschema")
      (uuid "{uid("root")}") (paper "A3")
      (title_block (title "8-16 V to -12 V   /   Experimental assembly") (rev "Lab 1")
         (company "Research Lab"))
      (lib_symbols {"".join(lib)}) {"".join(items)} (sheet_instances (path "/" (page "1"))))""")


def audit(folder):
    tree = ElementTree.parse(folder / "Kit.xml")
    nets = {
        node.get("ref") + "." + node.get("pin"): net.get("name")
        for net in tree.findall(".//nets/net")
        for node in net.findall("node")
    }
    if nets != netlist(folder / "Kit.kicad_pcb"):
        raise ValueError("Schematic and PCB connections differ", list(nets.items())[:4], len(nets))
    drc = json.loads((folder / "Kit.json").read_text())
    erc = json.loads((folder / "erc.json").read_text())["sheets"][0]["violations"]
    findings = drc["violations"] + erc
    if (
        drc["schematic_parity"]
        or drc["unconnected_items"]
        or any(row["severity"] != "warning" for row in findings)
    ):
        raise ValueError("Unresolved circuit check")
    print(len(nets), "schematic pins matched", dict(Counter(row["type"] for row in findings)))


if __name__ == "__main__":
    import sys

    folder = Path(sys.argv[1])
    sheet(folder)
    for kind, options in [
        ("netlist", ["--format", "kicadxml", "-o", "Kit.xml"]),
        ("pdf", ["-o", "Kit.pdf"]),
    ]:
        subprocess.run(
            ["kicad-cli", "sch", "export", kind, *options, "Kit.kicad_sch"], cwd=folder, check=True
        )
    for args in [
        [
            "pcb",
            "drc",
            "--schematic-parity",
            "--refill-zones",
            "--save-board",
            "--format",
            "json",
            "-o",
            "Kit.json",
            "Kit.kicad_pcb",
        ],
        ["sch", "erc", "--format", "json", "-o", "erc.json", "Kit.kicad_sch"],
        [
            "pcb",
            "drc",
            "--schematic-parity",
            "--refill-zones",
            "--severity-error",
            "--exit-code-violations",
            "-o",
            "electrical.rpt",
            "Kit.kicad_pcb",
        ],
        [
            "pcb",
            "export",
            "pdf",
            "--mode-multipage",
            "--layers",
            "F.Cu,B.Cu,F.Silkscreen",
            "--common-layers",
            "Edge.Cuts",
            "--output",
            "copper.pdf",
            "Kit.kicad_pcb",
        ],
    ]:
        subprocess.run(["kicad-cli", *args], cwd=folder, check=True)
    audit(folder)
