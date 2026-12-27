"""Pin a cross-industry forecast of future investment and revaluation exposure."""

import hashlib
import json
import re
import sys
from pathlib import Path

from openpyxl import load_workbook

HERE = Path(__file__).parent
MODEL = HERE / "fixed_accounts.py"
PLAN = HERE / "repricing-plan.md"
FILES = ("stk1", "inv1", "dep1", "stk2", "inv2", "dep2")
SOFT = ("ENS1", "ENS2", "ENS3")
COMPUTERS = tuple("EP1" + k for k in "ABCDEFGH")
BROAD = ("EQ00", "ST00", "IP00")
SPECIAL = ("5110", "5415", "5140")
INPUTS = SOFT + COMPUTERS + BROAD
RULES = {"codeBase": ("stk1", SOFT), "spending": ("inv1", SOFT), "hardware": ("stk1", COMPUTERS)}
PRE = 2015
POST = 2025


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def cells(path, years, categories=INPUTS):
    """Read just the requested year vector for each unique asset and industry."""
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        codes = sorted(s for s in book.sheetnames if re.fullmatch(r"[0-9][A-Z0-9]{3}", s))
        if len(codes) != 74 or not set(SPECIAL) <= set(codes):
            raise ValueError("Check industry coverage")
        rows = iter(book["Datasets"].values)
        head = next(rows)
        loc = [head.index(str(y)) for y in years]
        result = {c: {} for c in codes}
        for raw in rows:
            tag = raw[0]
            if not tag or tag[8:12] not in categories:
                continue
            c, k = tag[3:7], tag[8:12]
            if tag[-2:] != ".A" or tag[7] != "1" or k in result[c]:
                raise ValueError("Unexpected year or duplicate industry/asset")
            values = [raw[j] for j in loc]
            if any(type(x) is not int for x in values):
                raise ValueError(f"Invalid observation at {tag} in {path.name}")
            result[c][k] = values
        for c, t in result.items():
            if set(t) != set(categories):
                raise ValueError(f"Missing {set(categories) - set(t)} from {c}")
        return result
    finally:
        book.close()


def total(panel, keys, j):
    return {c: sum(v[k][j] for k in keys) for c, v in panel.items()}


def ranked(values):
    return sorted(values, key=lambda k: (-values[k], k))


def inputs(data):
    return {f + ".xlsx": sha(data / (f + ".xlsx")) for f in FILES}


def seal(signals, files):
    record = []
    for name, (src, keys) in RULES.items():
        vals = total(signals[src], keys, 0)
        record.append([name, [[c, vals[c]] for c in ranked(vals)]])
    if len(record) != 3 or any(len(v[1]) != 74 for v in record):
        raise ValueError("Incomplete forecast")
    content = json.dumps(record, separators=(",", ":")) + "\n"
    return {
        "sources": files,
        "plan": sha(PLAN),
        "code": sha(MODEL),
        "start": PRE,
        "target": POST,
        "budget": 8,
        "calls": 5,
        "special": list(SPECIAL),
        "orders": len(record),
        "industryInputs": sum(len(a) for n, a in record),
        "digest": hashlib.sha256(content.encode()).hexdigest(),
    }


if __name__ == "__main__":
    d = Path(sys.argv[1]) / "repricing/work"
    f = {n: cells(d / (n + ".xlsx"), [PRE]) for n in ("stk1", "inv1")}
    print(json.dumps(seal(f, inputs(d)), indent=2))
