"""Freeze the historical transfer test, feature sets and sign requirements."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
Y0 = 2005
FIT_END = 2013
TEST = range(2015, 2026)
LEAD_END = 2023
RIDGE = 32.0
CLIP = 4.0
PRECISION = 10
EPS = 1e-6
BANDS = (0.05, 0.20, 0.50, 0.80, 1.0)
REGIONS = {
    "Latin America & Caribbean": "Americas",
    "North America": "Americas",
    "Europe & Central Asia": "Europe and Central Asia",
    "East Asia & Pacific": "Asia Pacific",
    "South Asia": "Asia Pacific",
    "Sub-Saharan Africa": "Sub-Saharan Africa",
    "Middle East & North Africa": "Middle East and North Africa",
}
BLOCKS = sorted(set(REGIONS.values()))
PRODUCTS = ("Copper", "Nickel", "Lead", "Tin", "Zinc", "Gold", "Silver")
HISTORY = ["state", "nonstate", "onesided", "state5", "nonstate5", "onesided5"]
CONTEXT = HISTORY + ["ln_population", "ln_income", "ge", "cc", *PRODUCTS]
PHYSICAL = CONTEXT + ["mine", "refinery", "mine_kg", "refinery_kg"]
MODELS = {
    "history": HISTORY,
    "context": CONTEXT,
    "physical": PHYSICAL,
    "prices": PHYSICAL + ["price"],
    "pressure": PHYSICAL + ["price", "china_gap"],
    "usa": PHYSICAL + ["price", "usa_gap"],
    "lead": PHYSICAL + ["lead_price", "lead_gap"],
}
PRIMARY = ("main", "state", "nonstate")
SPLITS = ("time_region", "time")
CALLS = [
    "context beats history in both splits",
    "transfer pressure saves over .001 versus context and wins at least three blocks",
    "transfer pressure beats physical and USA",
    "transfer pressure beats the lead on the common 2015-23 window",
]


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def digest(record):
    return hashlib.sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def plan():
    spec = {
        "files": {f: sha(HERE / f) for f in ("risk-plan.md", "risk_rules.py")},
        "calls": CALLS,
        "blocks": BLOCKS,
        "models": MODELS,
    }
    return {**spec, "digest": digest(spec)}


def decide(n, events, earlier, blocks, transfer, time, matched):
    """Lower scores are better. Do not open the primary on a missing lead alone."""
    ready = n >= 1400 and min(events, n - events) >= 100 and set(blocks) == set(BLOCKS)

    def mark(value, ok=ready):
        return "open" if not ok else "supported" if value else "failed"

    return [
        mark(all(d["context"] < d["history"] for d in (transfer, time))),
        mark(
            transfer["context"] - transfer["pressure"] > 0.001
            and sum(d["pressure"] < d["context"] for d in blocks.values()) >= 3
        ),
        mark(transfer["pressure"] < min(transfer["physical"], transfer["usa"])),
        mark(matched["pressure"] < matched["lead"], ready and earlier >= 1000),
    ]


if __name__ == "__main__":
    print(json.dumps(plan(), indent=2))
