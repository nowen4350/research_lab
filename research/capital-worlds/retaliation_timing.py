"""Seal the Canadian timing exercise after observing the annual results."""

import json

from retaliation_data import CA, HERE, digest, sha
from retaliation_plan import LOCK, MONTHS, PAIRS

TIMING = HERE / "retaliation-timing-lock.json"
METHODS = ("retaliation-timing.md", "retaliation_timing.py", LOCK.name)
WINDOWS = {"early": (1, 2), "during": (3, 4, 5, 6, 7, 8), "late": (9, 10, 11, 12)}
SIZE = 230


def roster(choices):
    locked = json.loads(LOCK.read_bytes())["matched"]["ca"]
    groups = sorted(k for pair in choices for k in pair)
    if (
        digest(choices) != locked["sha256"]
        or len(groups) != len(set(groups))
        or len(groups) != 2 * PAIRS["ca"]
    ):
        raise ValueError("Changed Canadian pairs")
    plan = {f"{CA}-M": (MONTHS, groups)}
    return {
        "methods": {k: sha(HERE / k) for k in METHODS},
        "periods": MONTHS,
        "products": len(groups),
        "pair_sha256": locked["sha256"],
        "codes_sha256": digest(groups),
        "windows": {k: list(w) for k, w in WINDOWS.items()},
        "batch": SIZE,
    }, plan


def verify_timing(pairs):
    seal, plan = roster(pairs["ca"])
    if seal != json.loads(TIMING.read_bytes()):
        raise ValueError("Timing plan changed")
    return plan


def periods(window):
    return tuple([100 * y + m for m in WINDOWS[window]] for y in (2024, 2025))
