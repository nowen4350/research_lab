"""Recreate the lab variant from a KiCad 10 import of the pinned Altium board."""

import csv
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

ORIGIN = "165.0955 108.0643"
MOVED = "165.0955 109.6645"


def prepare(folder):
    board = (folder / "Base.kicad_pcb").read_text()

    def change(old, new, count=1):
        nonlocal board
        if board.count(old) != count:
            raise ValueError(f"Check import of {old!r}")
        board = board.replace(old, new)

    change(ORIGIN, MOVED, 2)
    change("165.1463 108.0643", MOVED)
    change('(property "Value" "744770112"', '(property "Value" "7447709006"')
    change("(at 3.4163 0.744855 0)", "(at 3.9 0.744855 0)")
    change("RC0603FR-0753K6L", "143k 1% 0603")
    change("C0603C100J5GACTU", "C0603C470J5GAC7411")
    board = board.replace("(clearance 0.5)", "(clearance 0.2159)")

    # The taller replacement does not have the imported body.
    board, removed = re.subn(
        r'\n\t\t\(model "kicad-embed://WE-PD_1280_m-base_744770xxx.stp".*?\n\t\t\)',
        "",
        board,
        flags=re.S,
    )
    if removed != 1:
        raise ValueError("Unexpected inductor model")
    # Background ground must leave the chip reference intact on both layers.
    change("(priority 18)", "(priority 1)")
    change("(priority 14)", "(priority 1)")

    # Inner placement marks imported as open courtyards. Keep them as fabrication marks.
    def center(match):
        part = match.group()
        if "CrtYd" in part:
            pts = re.findall(r"\((?:start|end) (-?\d+\.?\d*) (-?\d+\.?\d*)\)", part)
            if len(pts) == 2 and any(a == b == "0" for a, b in zip(*pts, strict=True)):
                return part.replace("F.CrtYd", "F.Fab").replace("B.CrtYd", "B.Fab")
        return part

    board = re.sub(r"\n\t\t\(fp_line\n.*?\n\t\t\)", center, board, flags=re.S)
    # Keep all assembly notes legible without requiring Altium project variables.
    board = re.sub(
        r"\$\{([A-Z_]+)\}",
        lambda m: (
            m[0]
            if m[1] in ("LAYER", "REFERENCE")
            else "LAB"
            if m[1] not in ("TID", "PRJ_TITLE")
            else "TIDA-050053 study"
        ),
        board,
    )
    rows = []

    def population(match):
        block = match.group()
        ref = re.search('property "Reference" "([^"]*)"', block)[1]
        value = re.search('property "Value" "([^"]*)"', block)[1]
        if ref in ("C4", "C6"):
            block = re.sub(r"\(attr ([^)\n]+)\)", r"(attr \1 dnp)", block, count=1)
            if " dnp)" not in block:
                raise ValueError(ref)
        if "(pad " in block:
            if ref.startswith("TP") and int(ref[2:]) not in (1, 2, 5, 6):
                value = (
                    "5010"
                    if ref in ("TP3", "TP7", "TP16")
                    else "5014"
                    if 9 <= int(ref[2:]) <= 12
                    else "5011"
                )
            rows.append(
                [
                    ref,
                    value,
                    "omit"
                    if ref in ("C4", "C6")
                    else "fit + bridge pins 1,2"
                    if ref == "JP1"
                    else "fit",
                ]
            )
        return block

    board = re.sub(r"\n\t\(footprint .*?\n\t\)", population, board, flags=re.S)
    if len(rows) != 47 or board.count(" dnp)") != 2:
        raise ValueError((len(rows), board.count(" dnp)")))
    (folder / "Kit.kicad_pcb").write_text(board)
    project = {
        "net_settings": {
            "classes": [{"name": "Default", "clearance": 0.1778}],
            "meta": {"version": 4},
        }
    }
    (folder / "Kit.kicad_pro").write_text(json.dumps(project, indent=2) + "\n")
    with (folder / "assembly.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Ref", "Imported value or study override", "Lab population"])
        writer.writerows(sorted(rows))


def netlist(board):
    text = board.read_text()
    nets = {}
    for block in re.findall(r"\n\t\(footprint .*?\n\t\)", text, re.S):
        ref = re.search('property "Reference" "([^"]*)"', block)[1]
        for pad in re.findall(r"\n\t\t\(pad .*?\n\t\t\)", block, re.S):
            key = ref + "." + re.search(r'\(pad "([^"]*)"', pad)[1]
            if key in nets:
                raise ValueError(f"Duplicate {key}")
            nets[key] = re.search(r'\(net "([^"]+)"', pad)[1]
    if len(nets) != 86 or len(set(nets.values())) != 17:
        raise ValueError("Unexpected netlist")
    return nets


def via_centers(board):
    data = board.read_text()
    blocks = re.findall(r"\n\t\(via\n.*?\n\t\)", data, re.S)
    pos = [re.search(r"\(at ([\d.]+ [\d.]+)\)", b)[1] for b in blocks]
    if len(set(pos)) != 95 or len(pos) != 95:
        raise ValueError("Unexpected via count")
    return set(pos)


def verify(folder):
    base, kit = (folder / f"{s}.kicad_pcb" for s in ("Base", "Kit"))
    if netlist(base) != netlist(kit):
        raise ValueError("Net changed")
    if via_centers(kit) != (via_centers(base) - {ORIGIN}) | {MOVED}:
        raise ValueError("Via motion differs")
    data = kit.read_text()
    if data.count(MOVED) != 3 or data.count("(attr smd dnp)") != 2:
        raise ValueError("Via stubs or DNP flags")
    if not all(s in data for s in ('"7447709006"', '"143k 1% 0603"', '"C0603C470J5GAC7411"')):
        raise ValueError("Assembly overrides missing")
    result = {}
    for name in ("Base", "Kit"):
        drc = json.loads((folder / f"{name}.json").read_text())
        groups = Counter(r["severity"] for r in drc["violations"])
        if not groups or groups.keys() - {"warning", "error"}:
            raise ValueError("Empty or unknown DRC")
        result[name] = dict(
            errors=groups["error"], warnings=groups["warning"], opens=len(drc["unconnected_items"])
        )
    if result["Kit"]["errors"] or result["Kit"]["opens"]:
        raise ValueError(result)
    return result


def build(folder, cad):
    def command(*args):
        subprocess.run(["kicad-cli", "pcb", *args], check=True, cwd=folder)

    folder.mkdir(parents=True, exist_ok=False)
    from zipfile import ZipFile

    with ZipFile(cad) as z:
        (folder / "TI.PcbDoc").write_bytes(z.read("5_TIDA050053-CAD-Files/TIDA-050053.PcbDoc"))
    command("import", "--format", "altium", "-o", "Base.kicad_pcb", "TI.PcbDoc")
    prepare(folder)
    for name in ("Base", "Kit"):
        command(
            "drc",
            "--refill-zones",
            *(["--save-board"] if name == "Kit" else []),
            "--format",
            "json",
            "-o",
            f"{name}.json",
            f"{name}.kicad_pcb",
        )
    print(verify(folder))
    command(
        "drc",
        "--severity-error",
        "--exit-code-violations",
        "--refill-zones",
        "-o",
        "electrical.rpt",
        "Kit.kicad_pcb",
    )
    command(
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
    )


if __name__ == "__main__":
    import sys

    build(Path(sys.argv[1]), Path(sys.argv[2]))
