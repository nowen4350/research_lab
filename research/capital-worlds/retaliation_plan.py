"""Freeze the matched subpopulations and requested periods before seeking customs outcomes."""

import argparse
import json
from pathlib import Path

from retaliation_data import CA, CN, HERE, PRIVATE, digest, sha, write
from retaliation_lists import orders
from retaliation_match import match
from retaliation_score import fixed, join, menu

LOCK = HERE / "retaliation-flow-lock.json"
FLOW_FILES = (
    "retaliation-lock.json",
    "retaliation-flow-protocol.md",
    "retaliation_lists.py",
    "retaliation_match.py",
    "retaliation_score.py",
    "retaliation_plan.py",
)
YEARS = [2023, 2024, 2025]
MONTHS = [y * 100 + m for y in (2024, 2025) for m in range(1, 13)]
PAIRS = {"cn": 53, "cn_signals": 34, "farm": 3, "mine": 4, "ca": 230, "ca_signals": 106}


def schedule(records, maps):
    pairs = {}
    for case, kind, physical, name in (
        ("both", "made", False, "cn"),
        ("both", "made", True, "cn_signals"),
        ("both", "farm", False, "farm"),
        ("both", "mine", False, "mine"),
        ("canada", "made", False, "ca"),
        ("canada", "made", True, "ca_signals"),
    ):
        sample = menu(join(records, maps, case), case, kind, strict=physical)
        chosen, _ = match(sample)
        pairs[name] = sorted([[a["hs"], b["hs"]] for a, b in chosen])
    if {k: len(v) for k, v in pairs.items()} != PAIRS:
        raise ValueError("Changed matched sample")
    all_cn = sorted(k for k, values in maps["both"].items() if values["listed"])
    cn, ca = set(all_cn), set()
    for name, choices in pairs.items():
        (ca if name.startswith("ca") else cn).update(k for pair in choices for k in pair)
    if len(all_cn) != 573 or cn & {"710812", "970510"}:
        raise ValueError("Unexpected overlap with data availability checks")
    requests = {
        f"{CN}-A": (YEARS, sorted(cn)),
        f"{CA}-A": (YEARS, sorted(ca)),
        f"{CN}-M": (MONTHS, sorted(k for pair in pairs["cn"] for k in pair)),
    }
    seal = {
        "files": {name: sha(HERE / name) for name in FLOW_FILES},
        "listed": len(all_cn),
        "listed_sha256": digest(all_cn),
        "matched": {k: {"pairs": len(v), "sha256": digest(v)} for k, v in pairs.items()},
        "requests": {
            k: {"periods": years, "codes": len(s), "sha256": digest(s)}
            for k, (years, s) in requests.items()
        },
    }
    return seal, pairs, requests


def verify_plan(records, maps):
    seal, pairs, requests = schedule(records, maps)
    if seal != json.loads(LOCK.read_bytes()):
        raise ValueError("Changed flow subpopulations, priorities or calendar")
    return pairs, requests


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    records = fixed()
    maps, _ = orders(args.root)
    seal, pairs, requests = schedule(records, maps)
    if LOCK.exists() and seal != json.loads(LOCK.read_bytes()):
        raise ValueError("Flow commitments differ")
    write(PRIVATE / "draft/flow-lock.json", seal)
    write(PRIVATE / "draft/requests.json", requests)
    write(PRIVATE / "draft/pairings.json", pairs)
    for label, (t, x) in requests.items():
        print(label, len(t), len(x))
