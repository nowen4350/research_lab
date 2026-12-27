"""Fix simulated choices without consulting the physical evaluation rows."""

import hashlib
import json
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
PAPER = "6a9481f3c0fc43fa6736e5f5fc8ddb72ebf05aad7dbd0ff31721e4d6bffec9e5"
LOCK = HERE / "sim-choice-lock.json"
GOOGLE = ("RT-1 (Converged)", "RT-1 (15%)", "RT-1-X", "RT-2-X", "Octo-Base", "RT-1 (Begin)")
WIDOW = ("RT-1-X", "Octo-Base", "Octo-Small")
SCREENS = {
    "google_visual": (26, GOOGLE, 9, (3, 4, 7, 8)),
    "google_variant": (16, GOOGLE, 9, (3, 4, 7, 8)),
    "widow_visual": (48, WIDOW, 8, (1, 3, 5, 7)),
    "widow_grasp": (48, WIDOW, 8, (0, 2, 4, 6)),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def table(path):
    if digest(path) != PAPER:
        raise ValueError("Wrong paired benchmark")
    lines = PdfReader(path).pages[18].extract_text().splitlines()
    if [lines[i] for i in (15, 25, 47)] != [
        "(Variant Aggregation)",
        "(Visual Matching)",
        "(Visual Matching)",
    ]:
        raise ValueError("Inspect simulator column labels")
    return lines


def parse(lines, start, names, count, columns):
    rows = []
    for idx, name in enumerate(names):
        fields = lines[start + idx].split()
        if " ".join(fields[:-count]) != name:
            raise ValueError(f"Check label and width for {name}")
        rates = tuple(Fraction(x) for x in fields[-count:])
        if not all(0 <= x <= 1 for x in rates):
            raise ValueError("Expected fractions")
        rows.append([int(1000 * rates[j]) for j in columns])
        if any(int(v * 1000) != v * 1000 for v in rates):
            raise ValueError("Expected at most three decimals")
    return rows


def predict(rows, available):
    if not available or any(len(row) != 4 for row in rows):
        raise ValueError("Expected four tasks and at least one controller")
    rankings = [sorted(available, key=lambda i: (-rows[i][task], i)) for task in range(4)]
    return {
        "single": min(available, key=lambda i: (-sum(rows[i]), i)),
        "top_two": [ranking[:2] for ranking in rankings],
    }


def ballots(rows):
    return [
        (menu, predict(rows, menu))
        for n in range(1, len(rows) + 1)
        for menu in combinations(range(len(rows)), n)
    ]


def seal(lines):
    predictions = {}
    for key, setup in SCREENS.items():
        rows = parse(lines, *setup)
        predictions[key] = {"inputs": rows, "choices": ballots(rows)}
    payload = json.dumps(predictions, sort_keys=True, separators=(",", ":")).encode()
    receipt = {
        "paper_sha256": PAPER,
        "protocol_sha256": digest(HERE / "sim-choice-protocol.md"),
        "reader_sha256": digest(Path(__file__)),
        "predictions_sha256": hashlib.sha256(payload).hexdigest(),
        "menus": {key: len(p["choices"]) for key, p in predictions.items()},
    }
    return receipt, payload


if __name__ == "__main__":
    import sys

    folder = Path(sys.argv[1]) / "robotpairs"
    receipt, payload = seal(table(folder / "work" / "simpler.pdf"))
    (folder / "decisions.json").write_bytes(payload)
    print(json.dumps(receipt, indent=2))
