"""Fixed cost-rank projections for the threat-stage comparison. No outcome scoring here."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import xlrd

HERE = Path(__file__).parent
SOURCES = ("ties.xls", "csender.csv", "ctarget.csv")
ENDPOINTS = ("direct", "broad", "imposed")
MODELS = ("base", "issue", "context", "coverage", "pressure", "commitment")
PSEUDOS = (16, 12, 12, 12, 12)
CALLS = (
    "world direct coverage-pressure >= 0.001",
    "world trade and other direct coverage-pressure > 0 in each",
    "world imposed pressure-commitment >= 0.002",
    "primary direct coverage-pressure > 0",
    "target direct coverage-pressure > 0",
)


def code(v):
    if isinstance(v, str):
        digits = v.strip()
        return int(digits) if digits.isascii() and digits.isdecimal() else None
    return int(v) if isinstance(v, (int, float)) and int(v) == v else None


def score(v):
    return v if v in {1, 2, 3} else None


@dataclass(frozen=True)
class Threat:
    source: str
    index: int
    case: str
    group: str
    sender: str
    target: str
    trade: bool
    us: bool
    institution: bool
    target_cost: int | None
    sender_cost: int | None
    commitment: int | None

    def prefix(self):
        known = self.target_cost is not None and self.sender_cost is not None
        edge = self.target_cost > self.sender_cost if known else None
        standard = (self.trade, (self.us, self.institution), known, edge)
        return standard + (self.commitment,) if self.source == SOURCES[0] else standard


def records(data: Path):
    workbook = xlrd.open_workbook(data / SOURCES[0], on_demand=True)
    sheet = workbook.sheet_by_index(0)
    names = sheet.row_values(0)
    if len(set(names)) != len(names):
        raise ValueError("duplicate TIES header")
    for i in range(1, sheet.nrows):
        yield SOURCES[0], i, dict(zip(names, sheet.row_values(i), strict=True))
    workbook.release_resources()
    for name, encoding in zip(SOURCES[1:], ("cp1252", "utf-8-sig"), strict=True):
        with (data / name).open(encoding=encoding, newline="") as stream:
            for i, row in enumerate(csv.DictReader(stream), start=1):
                if None in row:
                    raise ValueError("misaligned CES record")
                yield name, i, row


def population(name, row):
    if code(row["threatsanct" if name == SOURCES[1] else "threat"]) != 1:
        return "noThreat"
    if name == SOURCES[1]:
        return "primary" if code(row["primarysender"]) == 710 else "other"
    if name == SOURCES[2]:
        return "target"
    actors = ["targetstate", "primarysender", *(f"sender{i}" for i in range(1, 6))]
    if any(code(row[key]) == 710 for key in actors):
        return "legacy"
    start = code(row["startyear"])
    if start is not None and 1990 <= start <= 2005:
        return "world"
    end = code(row["endyear"])
    if start is not None and start < 1990 and end is not None and 1945 <= end < 1990:
        return "train"
    return "excluded"


def features(name, i, row):
    group = population(name, row)
    if group in {"excluded", "noThreat"}:
        return None
    sending = name == SOURCES[1]
    receiving = name == SOURCES[2]
    us = (
        row["primarysender"].strip() == "United States"
        if receiving
        else code(row["primarysender"]) == 2
    )
    return Threat(
        name,
        i,
        str(row["caseid" if name == SOURCES[0] else "Case ID"]).strip(),
        group,
        row["primarysender"].strip() if receiving else str(code(row["primarysender"])),
        "710" if receiving else str(code(row["ccode_target" if sending else "targetstate"])),
        code(row["issue1"]) == 13,
        us,
        code(row["institution"]) == 1,
        score(code(row["anticTarget_CES" if sending else "anticipatedtargetcosts"])),
        score(code(row["anticSender_CES" if sending else "anticipatedsendercosts"])),
        score(code(row["scommit"])) if name == SOURCES[0] else None,
    )


def label(name, row, ep):
    if ep == "imposed":
        y = code(row["imposesanct" if name == SOURCES[1] else "imposition"])
        return y if y in {0, 1} else None
    accept = {"direct": {1, 2, 6, 7}, "broad": {1, 2, 5, 6, 7, 10}}[ep]
    y = code(row["finaloutcome"])
    return int(y in accept) if y in range(1, 11) else None


def fit(rows):
    table = defaultdict(Counter)
    for name, i, row in rows:
        f = features(name, i, row)
        if f is None or f.group != "train":
            continue
        prefix = f.prefix()
        for ep in ENDPOINTS:
            outcome = label(name, row, ep)
            if outcome is not None:
                for depth in range(len(prefix) + 1):
                    table[ep, prefix[:depth]][outcome] += 1
    return dict(table)


def predict(table, f, ep):
    prefix = f.prefix()
    cells, probabilities = [], []
    for depth in range(len(prefix) + 1):
        cell = table.get((ep, prefix[:depth]), Counter())
        yes, n = cell[1], cell.total()
        cells.append((yes, n))
        if depth == 0:
            p = Fraction(yes + 1, n + 2)
        elif depth == 4 and prefix[3] is None:
            p = probabilities[-1]
        else:
            w = PSEUDOS[depth - 1]
            p = (yes + w * probabilities[-1]) / (n + w)
        probabilities.append(p)
    return cells, probabilities


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(data):
    rows = list(records(data))
    table = fit(rows)
    totals = defaultdict(Counter)
    forecast = {}
    seal = hashlib.sha256()
    for name, i, row in rows:
        totals[name][population(name, row)] += 1
        f = features(name, i, row)
        if f is None or f.group == "train":
            continue
        for ep in ENDPOINTS:
            cells, probs = predict(table, f, ep)
            forecast[name, i, ep] = probs
            item = name, i, f.group, ep, cells, [str(p) for p in probs]
            seal.update((json.dumps(item, separators=(",", ":")) + "\n").encode())
    result = {
        "protocol": fingerprint(HERE / "coercion-plan.md"),
        "code": fingerprint(Path(__file__)),
        "inputs": {name: fingerprint(data / name) for name in SOURCES},
        "rows": dict(totals),
        "training": {ep: [table[ep, ()][1], table[ep, ()].total()] for ep in ENDPOINTS},
        "models": MODELS,
        "calls": CALLS,
        "endpointRows": len(forecast),
        "sha256": seal.hexdigest(),
    }
    return rows, forecast, json.loads(json.dumps(result))


if __name__ == "__main__":
    import sys

    _, _, lock = freeze(Path(sys.argv[1]) / "credibility/work")
    print(json.dumps(lock, indent=2))
