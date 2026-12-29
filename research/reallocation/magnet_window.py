"""How much extra metal would Japan need before later receipts could help?"""

import argparse
import json
from itertools import accumulate, combinations
from pathlib import Path

from magnet_balance import HERE, RESULT, read_japan, require, sha

WINDOW = HERE / "magnet_window.json"


def extract(root):
    docs = json.loads((HERE / "magnet_files.json").read_text())["documents"]
    for name, spec in docs.items():
        if name.endswith(".csv"):
            require(sha(root / name) == spec["sha256"], "Changed input " + name)
    rows = {}
    for year in ("2024", "2025", "2026"):
        arrivals, _ = read_japan(root / f"{year}-imports.csv")
        sent, _ = read_japan(root / f"{year}-exports.csv")
        rows[year] = {
            "exports": [sum(q[i] for q in sent.values()) for i in range(10)],
            "other": [sum(q[i] for k, q in arrivals.items() if k != "105") for i in range(10)],
            "china": arrivals["105"][:10],
        }
    return rows


def compare(before, after, supply):
    """Hold the earlier net domestic contribution and inventory path fixed.

    Each month, exports plus reference imports must be met by current
    imports plus reference exports, with extra buffer carried forward.
    A negative cumulative deficit is an excess that can serve later calls.
    """
    terms = zip(
        after["exports"],
        before["other"],
        before["china"],
        before["exports"],
        after["other"],
        supply,
        strict=True,
    )
    curve = list(accumulate(e + i + c - old - n - offered for e, i, c, old, n, offered in terms))
    peak = max(0, max(curve))
    return {"peak": peak, "month": curve.index(peak) + 1 if peak else None, "gap_kg": curve}


def calculate(rows):
    anchors = json.loads(RESULT.read_text())["months"]
    require(set(rows) == {"2024", "2025", "2026"}, "Missing Japan year")
    for year, line in rows.items():
        jp = anchors[year + "10"]["jp"]
        require(
            all(len(q) == 10 and min(q) >= 0 for q in line.values())
            and sum(line["exports"]) == jp["to_world"]
            and sum(line["china"]) == jp["from_china"]
            and sum(line["other"]) == jp["from_world"] - jp["from_china"],
            "October anchor " + year,
        )
    changes = {}
    for first, last in combinations(sorted(rows), 2):
        a, b = rows[first], rows[last]
        changes[first + "_" + last] = {
            "reported": compare(a, b, b["china"]),
            "repeat_china": compare(a, b, a["china"]),
            "zero_china": compare(a, b, [0] * 10),
        }
    return {"monthly_kg": rows, "changes": changes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    if args.save and not args.root:
        parser.error("--save requires --root")
    data = extract(args.root) if args.root else json.loads(WINDOW.read_text())["monthly_kg"]
    result = calculate(data)
    if args.save:
        with args.save.open("x") as f:
            f.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
    else:
        require(result == json.loads(WINDOW.read_text()), "Japan window mismatch")
    for pair, trials in result["changes"].items():
        print(pair, {k: v["peak"] for k, v in trials.items()})
