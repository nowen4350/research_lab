"""Compare reported origins, shipments by stage, and a separate inventory model."""

import argparse
import hashlib
import json
import re
from collections import Counter
from itertools import accumulate, pairwise
from pathlib import Path

HERE = Path(__file__).parent
# Only the two makes in the Hyundai Motor Company block of these MY2026 tables.
ROW = re.compile(
    r"Company (?:Genesis|Hyundai) .+? (?:PC|MPV|Truck) (\d+)% "
    r"(?:\d+% (?:K|CH|M|H) ){1,2}(US|K|SI) (US|K) (US|K)"
)


def records(text):
    lines = [line.split(": ", 1)[-1].split("MY2026 AALA")[0] for line in text.splitlines()]
    rows = []
    for i, line in enumerate(lines):
        if line == "Hyundai Motor":
            if i + 1 == len(lines) or not ROW.fullmatch(lines[i + 1]):
                raise ValueError("Ambiguous or missing Hyundai Motor Company row")
            rows.append(lines[i + 1])
        elif line.startswith(("Company Genesis ", "Company Hyundai ")) and (
            not i or lines[i - 1] != "Hyundai Motor"
        ):
            raise ValueError("Unmatched make")
    return Counter(rows)


def labels(alpha, percent):
    rows = records(alpha)
    if not rows or rows != records(percent):
        raise ValueError("Empty or inconsistent sort orders")
    origins = Counter()
    below = 0
    for row in rows.elements():
        content, assembly, motor, transmission = ROW.fullmatch(row).groups()
        if assembly == "US":
            origins[f"{motor}/{transmission}"] += 1
            below += int(content) < 50
    return {
        "all_rows": rows.total(),
        "us_assembly": origins.total(),
        "us_assembly_by_motor_transmission": dict(origins),
        "us_assembly_below_half_us_canada_value": below,
    }


def recall(text):
    """Reconcile the full 26V047 population before isolating the two Alabama groups."""
    total = re.search(r"Total number of potentially involved: ([\d,]+)", text)
    if not total or "NHTSA Recall No.: 26V047" not in text:
        raise ValueError("Check campaign and total")
    targets = {
        "2026-2026 HYUNDAI SANTA FE": "standard",
        "2026-2026 HYUNDAI SANTA FE HYBRID": "hybrid",
    }
    counts = {}
    groups = re.split(r"Vehicle \d+: ", text)[1:]
    for group in groups:
        name = group.splitlines()[0]
        numbers = re.findall(r"Number of potentially involved: ([\d,]+)", group)
        if name in counts or len(numbers) != 1:
            raise ValueError("Check group counts")
        if name in targets and "Alabama" not in group:
            raise ValueError("Missing plant")
        counts[name] = int(numbers[0].replace(",", ""))
    if (
        sum(counts.values()) != int(total[1].replace(",", ""))
        or not targets.keys() <= counts.keys()
    ):
        raise ValueError("Incomplete recall population")
    return {
        "groups": len(counts),
        "campaign": sum(counts.values()),
        **{key: counts[name] for name, key in targets.items()},
    }


def segment(text):
    """Read only North America, the first column in the two six-month tables."""
    if "shipments, which are in kt" not in text or "1,000 metric tonnes" not in text:
        raise ValueError("Missing scale")
    rows = {}
    fields = {
        "Net sales $": "sales_millions",
        "Total rolled products": "rolled_kt",
        "Non-rolled products": "other_kt",
        "Total shipments": "total_kt",
    }
    for raw in text.splitlines():
        line = " ".join(raw.split(": ", 1)[-1].replace("|", " ").split())
        if line.startswith("Selected Operating Results"):
            match = re.match(
                r"Selected Operating Results Six Months Ended September 30, "
                r"(202[56]) North America Europe ",
                line,
            )
            if not match or match[1] in rows:
                raise ValueError("Check period and first segment")
            current = rows[match[1]] = {}
        for prefix, key in fields.items():
            if line.startswith(prefix + " "):
                if not rows or key in current:
                    raise ValueError("Duplicate or misplaced row")
                current[key] = int(line.removeprefix(prefix).split()[0].replace(",", ""))
    if set(rows) != {"2025", "2026"}:
        raise ValueError("Missing period")
    for row in rows.values():
        if (
            set(row) != set(fields.values())
            or row["total_kt"] != row["rolled_kt"] + row["other_kt"]
        ):
            raise ValueError("Reconcile shipments")
    return rows


def required(due, dedicated):
    """Least cumulative backup allocations for one line, in parts."""
    return list(accumulate((max(d - s, 0) for d, s in zip(due, dedicated, strict=True)), max))


def fits(a, b, own_a, own_b, pool):
    """All inputs are nondecreasing cumulative counts from the first deadline."""
    for seq in (a, b, own_a, own_b, pool):
        if not seq or len(seq) != len(pool) or any(type(x) is not int for x in seq):
            raise ValueError("Need aligned integer counts")
        if seq[0] < 0 or any(x > y for x, y in pairwise(seq)):
            raise ValueError("Need cumulative counts")
    return all(
        x + y <= available
        for x, y, available in zip(required(a, own_a), required(b, own_b), pool, strict=True)
    )


def run(root):
    files = json.loads((HERE / "assembly-files.json").read_text())

    def read(name):
        raw = (root / "assembly" / name).read_bytes()
        if (
            len(raw) != files[name]["bytes"]
            or hashlib.sha256(raw).hexdigest() != files[name]["sha256"]
        ):
            raise ValueError("Changed text extraction " + name)
        return raw.decode()

    return {
        "hyundai_motor_company_my2026": labels(read("alpha.txt"), read("percent.txt")),
        "recall_26v047_potentially_involved": recall(read("recall.txt")),
        "novelis_north_america_six_months_to_september_30": segment(read("segment.txt")),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    result = run(args.root)
    if args.show:
        print(json.dumps(result, indent=2, sort_keys=True))
    elif result != json.loads((HERE / "assembly.json").read_text()):
        raise ValueError("Published aggregates changed")
    else:
        print("Matched both label tables, 12 recall groups and both shipment accounts.")
