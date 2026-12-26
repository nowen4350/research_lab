"""Project data into literal definitions. Never generate a premise, tactic or proof."""

import argparse
import json
import re
from collections import deque
from itertools import pairwise
from pathlib import Path

HERE = Path(__file__).parent
STUDY = HERE.parents[1] / "proofs/Studies/Monitor.lean"
BEGIN = "-- BEGIN monitor projection\n"
END = "-- END monitor projection\n"


def select_path(inputs, product, part):
    """One shortest witness in the design relation, never through candidate codes."""
    queue = deque([product])
    parent = {product: None}
    while queue:
        node = queue.popleft()
        if node == part and node != product:
            path = [part]
            while path[-1] != product:
                path.append(parent[path[-1]])
            return list(pairwise(reversed(path)))
        children = inputs.get(node, [])
        if not isinstance(children, list) or not all(isinstance(x, str) for x in children):
            raise ValueError("Expected a list of required inputs")
        for child in sorted(children):
            if child not in parent:
                queue.append(child)
                parent[child] = node
    raise ValueError("No documented nonempty design path")


def identifier(label):
    if not re.fullmatch(r"[A-Za-z0-9_:-]+", label):
        raise ValueError("Invalid node identifier")
    return f'"{label}"'


def project(data):
    design = data["design"]
    if design["source"] != "N349107" or design["matched_shipments"] is not None:
        raise ValueError("Review design provenance or shipment matches")
    path = select_path(design["inputs"], "VN:monitor", "CN:open_cell")
    pairs = ",\n  ".join(f"({identifier(p)}, {identifier(i)})" for p, i in path)
    lines = [f"def cellPath : List (String × String) := [\n  {pairs}]"]
    values = {"gain": data["us_gain"], "minimumGrams": data["stress"]["minimum_grams"]}
    for code, label in (("852491", "driver"), ("852411", "plain")):
        record = data["china_to_vietnam"]["2025"][code]
        values[label + "Units"] = record["units"]
        values[label + "Kg"] = record["kg"]
    for name, value in values.items():
        if type(value) is not int or value <= 0:
            raise ValueError(f"Expected a positive integer for {name}")
        lines.append(f"def {name} : ℕ := {value}")
    return "\n".join(lines) + "\n"


def render(source, data):
    if source.count(BEGIN) != 1 or source.count(END) != 1:
        raise ValueError("Expected one generated block")
    header, body = source.split(BEGIN)
    _, footer = body.split(END)
    return header + BEGIN + project(data) + END + footer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh only the literal definitions")
    args = parser.parse_args()
    source = STUDY.read_text()
    data = json.loads((HERE / "monitor.json").read_bytes())
    updated = render(source, data)
    if source != updated:
        if not args.write:
            raise SystemExit("Stale monitor projection. Review the input and rerun with --write.")
        STUDY.write_text(updated)
    print(project(data), end="")


if __name__ == "__main__":
    main()
