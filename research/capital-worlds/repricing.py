"""Hold ten-year rankings fixed. Distinguish stock repricing, flows and physical service."""

import argparse
import json
import logging
from fractions import Fraction as Q
from pathlib import Path

from fixed_accounts import (
    BROAD,
    COMPUTERS,
    FILES,
    HERE,
    INPUTS,
    MODEL,
    PLAN,
    POST,
    PRE,
    RULES,
    SOFT,
    SPECIAL,
    cells,
    inputs,
    ranked,
    seal,
    sha,
    total,
)

YEARS = tuple(range(1980, POST + 1))
LOCK = HERE / "repricing-lock.json"
DEST = HERE / "repricing.json"
HISTORY = HERE / "capital-series.json"
GROUPS = {"software": SOFT, "computer": COMPUTERS, **{k: (k,) for k in SOFT}}
TARGETS = {
    "stock": ("stk1", SOFT),
    "software": ("inv1", SOFT),
    "computer": ("inv1", COMPUTERS),
    "own": ("inv1", ("ENS3",)),
}


def v(d, source, assets, year=POST):
    return total(d[source], assets, YEARS.index(year))


def group(d, src, fields, year=POST):
    return sum(v(d, src, fields, year).values())


def panel_check(d, source_hashes):
    j = YEARS.index(PRE)
    prior = {
        k: {c: {a: [t[j]] for a, t in p.items()} for c, p in d[k].items()} for k in ("inv1", "stk1")
    }
    if seal(prior, source_hashes) != json.loads(LOCK.read_text()):
        raise ValueError("Changed sources, rules or prediction")
    for k in FILES:
        if set(d[k]) != set(d["stk1"]):
            raise ValueError("Unmatched industry list")
        for p in d[k].values():
            if set(p) != set(INPUTS) or not all(
                len(t) == len(YEARS) and min(t) >= 0 for t in p.values()
            ):
                raise ValueError("Revisit asset coverage")


def winners(d, k, pre, post, skip=()):
    def keep(vs):
        return {c: a for c, a in vs.items() if c not in skip}

    whose = {name: ranked(keep(v(d, *features, year=pre)))[:k] for name, features in RULES.items()}
    whose["special"] = [c for c in SPECIAL if c not in skip]
    comparisons = {}
    for name, tgt in TARGETS.items():
        vals = keep(v(d, *tgt, year=post))
        groups = {**whose, "oracle": ranked(vals)[:k]}
        comparisons[name] = {
            "total": sum(vals.values()),
            **{rule: sum(vals[c] for c in codes) for rule, codes in groups.items()},
        }
    return comparisons


def frozen(a):
    st, sw, pc, own = (a[name] for name in TARGETS)
    return [
        5 * (st["total"] - st["special"]) > 3 * st["total"],
        2 * st["codeBase"] >= st["total"],
        sw["codeBase"] > sw["spending"],
        pc["hardware"] > pc["codeBase"],
        2 * own["codeBase"] <= own["total"],
    ]


def counts(d, k=8, skip=()):
    tests = [frozen(winners(d, k, year - 10, year, skip)) for year in range(1990, POST + 1)]
    return [len(tests), *[sum(a) for a in zip(*tests, strict=True)]]


def history(d):
    return {
        "years": list(YEARS),
        "columns": list(FILES),
        "series": {
            name: [[group(d, file, assets, y) for file in FILES] for y in YEARS]
            for name, assets in GROUPS.items()
        },
    }


def residual(rows, offset):
    return [
        row[offset] - prior[offset] - row[offset + 1] + row[offset + 2]
        for prior, row in zip(rows[:-1], rows[1:], strict=True)
    ]


def index_summary(hist):
    out = {}
    for k, rows in hist["series"].items():
        curr, fix = residual(rows, 0), residual(rows, 3)
        a = rows[YEARS.index(PRE)]
        b = rows[-1]
        # Constant-dollar detail aggregated within an asset or at fixed 2017 prices.
        ratio = [round(10000 * Q(b[i] * a[i + 3], b[i + 3] * a[i])) for i in (0, 1)]
        out[k] = {
            "residualCurrent": curr[-1],
            "residualFixed": fix[-1],
            "negativeCurrent": sum(x < 0 for x in curr),
            "stockAndFlowRatioBP": ratio,
            "fixedOver60": [[y, e] for y, e in zip(YEARS[1:], fix, strict=True) if abs(e) > 60],
        }
    return out


def aggregate(d):
    tab = winners(d, 8, PRE, POST)
    top = ranked(v(d, "stk1", SOFT))[0]
    levels = {k: [group(d, k, (a,)) for a in BROAD] for k in FILES[:3]}
    group_sums = {}
    for k, codes in {
        "special": SPECIAL,
        "finance": ("5210", "5221", "5223", "5229", "5230", "524A", "5243", "5250"),
        "manufacturing": tuple(c for c in d["stk1"] if c.startswith(("31", "32", "33"))),
        "largest": [top],
    }.items():
        group_sums[k] = [
            len(codes),
            *[sum(v(d, *features)[c] for c in codes) for features in TARGETS.values()],
        ]
    calls = frozen(tab)
    budgets = {str(k): [frozen(winners(d, k, PRE, POST)), counts(d, k)] for k in (3, 5, 8, 12, 20)}
    checks = {}
    for lab, skip in (("withoutLeader", [top]), ("withoutSpecial", SPECIAL)):
        checks[lab] = winners(d, 8, PRE, POST, skip)
    alternatives = [frozen(winners(d, 8, PRE, POST, (c,))) for c in d["stk1"]]
    a, b = [set(ranked(v(d, *RULES[k], year=PRE))[:8]) for k in ("codeBase", "spending")]
    return {
        "units": "millions of current US dollars, rounded by source cell, except counts",
        "year": POST,
        "cells": len(YEARS) * len(INPUTS) * len(FILES) * len(d["stk1"]),
        "calls": calls,
        "passes": sum(calls),
        "test": tab,
        "totals": levels,
        "crossCuts": group_sums,
        "leader": top,
        "overlap": len(a & b),
        "budgets": budgets,
        "alternative": checks,
        "singleOmissionPasses": [sum(k) for k in zip(*alternatives, strict=True)],
    }


def certificates(a, h):
    path = h["series"]["software"]
    cur = path[-1]
    st = a["test"]["stock"]
    fixed = sum(a["totals"]["stk1"])
    spend = sum(a["totals"]["inv1"])
    return {
        "coverage": [st["total"], st["total"] - st["special"], st["codeBase"], a["passes"]],
        "stocks": [path[-2][0], *cur[:3], fixed, -residual(path, 0)[-1]],
        "volumes": [path[-2][3], *cur[3:], -residual(path, 3)[-1]],
        "new": [spend, cur[1], sum(a["totals"]["dep1"]), cur[2]],
        "split": [h["series"][c][-1][0] for c in SOFT],
    }


def rebuild(d, source_hashes):
    panel_check(d, source_hashes)
    h = history(d)
    a = aggregate(d)
    a["timing"] = index_summary(h)
    a["certificates"] = certificates(a, h)
    return a, h


def validate(a, h):
    lock = json.loads(LOCK.read_text())
    if sha(MODEL) != lock["code"] or sha(PLAN) != lock["plan"]:
        raise ValueError("Study definition changed")
    if h["years"] != list(YEARS) or h["columns"] != list(FILES):
        raise ValueError("Annual series changed")
    for i, row in enumerate(h["series"]["software"]):
        if row != [sum(h["series"][c][i][j] for c in SOFT) for j in range(6)]:
            raise ValueError("Software components fail to add")
    if a["certificates"] != certificates(a, h) or a["timing"] != index_summary(h):
        raise ValueError("Reconciliation changed")
    if a["passes"] != sum(frozen(a["test"])) or a["calls"] != frozen(a["test"]):
        raise ValueError("Revisit calls")
    for name, row in a["test"].items():
        if any(not 0 <= row[k] <= row["oracle"] <= row["total"] for k in RULES):
            raise ValueError(f"Invalid aggregate budget {name}")
    if a["cells"] != 285936 or len(h["series"]["software"]) != len(YEARS):
        raise ValueError("Recheck coverage")
    # NIPA annual line 2 and three components, rounded independently of detail.
    for k, val, count in (
        ("software", 751336, 222),
        ("ENS1", 372394, 74),
        ("ENS2", 279052, 74),
        ("ENS3", 99890, 74),
    ):
        if 2 * abs(h["series"][k][-1][1] - val) > count + 1:
            raise ValueError("Investment gap exceeds rounding allowance")


def run():
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group(required=True)
    flags.add_argument("--root", type=Path)
    flags.add_argument("--build", type=Path)
    flags.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.root or args.build:
        data = (args.root or args.build) / "repricing/work"
        hashes = inputs(data)
        d = {k: cells(data / (k + ".xlsx"), YEARS) for k in FILES}
        a, h = rebuild(d, hashes)
        validate(a, h)
        if args.build:
            DEST.write_text(json.dumps(a, indent=2) + "\n")
            series = "".join(
                '    "'
                + name
                + '": [\n      '
                + ",\n      ".join(json.dumps(row) for row in items)
                + "\n    ],\n"
                for name, items in h["series"].items()
            )
            HISTORY.write_text(
                json.dumps({k: v for k, v in h.items() if k != "series"})[:-1]
                + ',\n  "series": {\n'
                + series[:-2]
                + "\n  }\n}\n"
            )
        elif a != json.loads(DEST.read_text()) or h != json.loads(HISTORY.read_text()):
            raise ValueError("Projected or observed quantities changed")
    else:
        a, h = json.loads(DEST.read_text()), json.loads(HISTORY.read_text())
        validate(a, h)
    print(f"{a['passes']}/5 calls, 74 industries and {len(YEARS)} years")


if __name__ == "__main__":
    run()
