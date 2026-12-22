"""Verify source facts behind a civilian robot assembly and independent magnet scenarios."""

import json
import re
from collections import Counter
from decimal import Decimal as D

import openpyxl
from parts_model import BOARD, DRIVER, GRADES, MCU, REFERENCE_T, SWITCH, TRANSCEIVER, requirements
from product_graph import records
from pypdf import PdfReader
from treasury_inputs import HERE, file_digest

from data import marts

ACTUATORS = {"M6C12 Actuator": "M6C12", "5010 Actuator": "5010"}


def validated_files(root):
    manifest = json.loads((HERE / "robot-parts-lock.json").read_bytes())
    if manifest["schema"] != 1 or len(manifest["files"]) != 7 or len(manifest["mirror"]) != 1:
        raise ValueError("Wrong source set")
    files = {}
    for name, (url, sha) in manifest["files"].items():
        path = root / "industry/cart" / name
        if not url.startswith("https://") or file_digest(path) != sha:
            raise ValueError(f"Workbook or PDF differs: {name}")
        files[name] = path
    ((key, expected),) = manifest["mirror"].items()
    shard = root / "industry/markdown/papers" / key
    if file_digest(shard) != expected:
        raise ValueError("Unexpected paper shard")
    return files, shard


def read_book(path):
    book = openpyxl.load_workbook(path, read_only=True, data_only=True, keep_links=False)
    try:
        if set(book.sheetnames) != set(ACTUATORS) | {"Humanoid"}:
            raise ValueError("Unexpected bill of materials")
        return {sheet.title: list(sheet.values) for sheet in book}
    finally:
        book.close()


def costs(sheets, index):
    """Reprice every included row in its own currency, retaining sub-cent precision."""
    prices = {}
    parts = Counter()
    counts = {}
    for title in [*ACTUATORS, "Humanoid"]:
        rows = sheets[title]
        total = D(0)
        included = 0
        joint_cost = D(0)
        motors = D(0)
        boards = D(0)
        plastics = D(0)
        for row in rows[1:]:
            item = row[1]
            if not item:
                continue
            if item == "IM10A":
                if row[index + 1] != "--":
                    raise ValueError("Alternative entered in total")
                continue
            q, unit, reported = [D(str(row[k])) for k in (3, index, index + 1)]
            if q <= 0 or unit < 0 or q * unit != reported:
                raise ValueError("Line total differs")
            total += reported
            included += 1
            if title != "Humanoid":
                if item.startswith("MAD Components"):
                    motors += reported
                if item == "B-G431B-ESC1":
                    boards += reported
                if item == "PLA":
                    plastics += reported
            elif item.endswith(" actuators"):
                key = item.split()[0]
                if unit != prices[key]["total"]:
                    raise ValueError("Subassembly cost differs")
                joint_cost += reported
                for group in ("motors", "boards", "plastics"):
                    parts[group] += q * prices[key][group]
            elif item == "3D print filament":
                parts["plastics"] += reported
        counts[title] = included
        (recorded,) = [D(str(row[index + 1])) for row in rows if row[0] == "Total"]
        if total != recorded or not included:
            raise ValueError("Sheet total differs")
        if title != "Humanoid":
            prices[ACTUATORS[title]] = {
                "total": total,
                "motors": motors,
                "boards": boards,
                "plastics": plastics,
            }
    parts.update({"total": total, "actuators": joint_cost})
    return {
        "lines": counts,
        "figures": {k: str(v.quantize(D(".0001"))) for k, v in parts.items()},
        "shares_pct": {
            k: float(round(v * 100 / total, 2)) for k, v in parts.items() if k != "total"
        },
    }


def sheet_counts(sheets):
    """Check the fixed integer requirements, keeping component subtrees separate."""
    totals = Counter()
    assemblies = {}
    for name, k in ACTUATORS.items():
        values = Counter()
        for r in sheets[name][1:]:
            label = r[1]
            if not label or label in ("PLA", "Misc") or label.startswith(("M2 ", "M3 ", "M4 ")):
                continue
            if label.startswith("MAD Components "):
                key = "motor:" + label.removeprefix("MAD Components ")
            elif label == "B-G431B-ESC1":
                key = BOARD
            else:
                key = "part:" + label
            values[key] += integer(r[3])
        assemblies["actuator:" + k] = values
    parts = {
        "Mini PC": "mini PC",
        "LiPo battery 6S": "6S LiPo",
        "USB-CAN adapter": "USB-CAN adapter",
        "USB hub": "USB hub",
        "BNO085": "BNO085",
        "Servo motor claw": "servo claw",
        "6803-2RS": "6803-2RS",
    }
    limb = None
    breakouts = Counter()
    for r in sheets["Humanoid"][1:]:
        if r[0] in ("Arms", "Legs"):
            limb = r[0]
        if r[1] in parts:
            totals["part:" + parts[r[1]]] += integer(r[3])
        if r[1] and r[1].endswith(" actuators"):
            key = "actuator:" + r[1].split()[0]
            count = integer(r[3])
            totals[key] += count
            breakouts[(limb, key)] += count
            for part, n in assemblies[key].items():
                totals[part] += count * n
    return totals, breakouts


def integer(value):
    if int(value) != value or value <= 0:
        raise ValueError("Invalid discrete part quantity")
    return int(value)


def paper(shard):
    with marts.connect() as db:
        ((text,),) = db.execute(
            "SELECT text FROM read_parquet(?) WHERE arxiv_id='2504.17249'", [str(shard)]
        ).fetchall()
    # This mirror places table captions immediately after each table.
    return paper_actuators(text)


def paper_actuators(text):
    headings = [f"TABLE {n}: Bill-Of-Materials" for n in ("I", "II", "III")]
    tables = []
    for heading in headings:
        table, sep, text = text.partition(heading)
        if not sep:
            raise ValueError("Missing actuator bills")
        tables.append(table)
    for table in tables[:2]:
        if any(
            table.count(token) != 1
            for token in ("B-G431B-ESC1 Motor Driver", "AS5600 Position Encoder")
        ):
            raise ValueError("Missing actuator part")
    matches = re.findall(r"\| (6512|5010) Actuators \((\d+)x\)", tables[2])
    if (
        len(matches) != 2
        or {k for k, _ in matches} != {"6512", "5010"}
        or "M6C12 BLDC Drone Motor" not in tables[0]
    ):
        raise ValueError("Missing table quantities")
    return {"actuator:" + ("M6C12" if k == "6512" else k): int(n) for k, n in matches}


def parse_board(pages, revision):
    if not all(revision in pages[i] for i in (0, 1, 3, 4)):
        raise ValueError("Unexpected board revision")
    selected = Counter()
    # Exclude the detachable debugger on sheet 3. Match distinct schematic designators.
    for i, prefix, device in [
        (1, "U", TRANSCEIVER),
        (3, "U", MCU),
        (4, "Q", SWITCH),
        (4, "U", DRIVER),
    ]:
        name = device.split(":")[1]
        refs = re.findall(r"\b(" + prefix + r"\d+)\s+" + re.escape(name) + r"\b", pages[i])
        if not refs or len(refs) != len(set(refs)):
            raise ValueError("Missing or duplicated component reference")
        selected[device] = len(refs)
    return selected


def board_counts(files):
    page = PdfReader(files["esc.pdf"]).pages[2].extract_text()
    if "B-G431B-ESC1 MB1419 UM2516 STM32G431CBU6" not in page:
        raise ValueError("Cannot connect the kit to the board family")
    designs = {}
    for name, rev in [
        ("stb01.pdf", "MB1419B 01"),
        ("stb04.pdf", "MB1419B 04"),
        ("stc01.pdf", "MB1419C 01"),
    ]:
        doc = PdfReader(files[name])
        pages = {i: doc.pages[i].extract_text() for i in (0, 1, 3, 4)}
        designs[rev] = parse_board(pages, rev)
    if len({tuple(sorted(row.items())) for row in designs.values()}) != 1:
        raise ValueError("Board alternatives differ")
    return designs


def parameters(files):
    table = " ".join(PdfReader(files["doe.pdf"]).pages[28].extract_text().split())
    if "Suffix No suffix M H SH UH EH AH" not in table or "30% total RE" not in table:
        raise ValueError("Unexpected composition table")
    for idx, start in ((0, "29.5%"), (1, "<0.5%")):
        line = start + " " + " ".join(f"{GRADES[g][idx] / 10:.1f}%" for g in ("M", "H", "SH"))
        if line not in table:
            raise ValueError("Grade and fractions disagree")
    doc = PdfReader(files["iea.pdf"])
    report = " ".join(doc.pages[44].extract_text().split())
    if (
        f"around {REFERENCE_T // 1000} kt of neodymium" not in report
        or "in 2035, equivalent to 18 kt" not in report
    ):
        raise ValueError("Wrong year or unit for the production comparison")
    firms = " ".join(doc.pages[45].extract_text().split())
    edges, _ = records(kit=True)
    names = {e.end.removeprefix("company:") for e in edges if e.kind == "listed_participant"}
    if not names or not all(name in firms for name in names):
        raise ValueError("Cannot trace a company to IEA page 46")
    return "DOE table 2 and IEA pages 45–46"


def check(root, need):
    files, shard = validated_files(root)
    sheets = read_book(files["berkeley.xlsx"])
    totals, limbs = sheet_counts(sheets)
    edges, _ = records(kit=True)
    for limb in ("Arms", "Legs"):
        subgraph = requirements(edges, "assembly:" + limb[:-1].lower() + " pair")
        for model in ACTUATORS.values():
            key = "actuator:" + model
            if subgraph[key] != limbs[limb, key]:
                raise ValueError("Arm or leg actuator counts differ")
    for k, q in paper(shard).items():
        if q != totals[k]:
            raise ValueError("Paper and workbook quantities disagree")
    revisions = board_counts(files)
    for key, q in next(iter(revisions.values())).items():
        totals[key] += q * totals[BOARD]
    items = {k: v for k, v in need.items() if not k.startswith("assembly:")}
    if dict(totals) != items:
        raise ValueError("Fixed graph counts disagree with the combined sources")
    return {
        "verified_items": len(items),
        "limbs": {f"{a} {b}": v for (a, b), v in limbs.items()},
        "sources": parameters(files),
        "boards": revisions,
        "prices": {n: costs(sheets, i) for n, i in (("usd", 4), ("cny", 7))},
    }
