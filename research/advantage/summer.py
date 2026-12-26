"""Predictions frozen before retrieval of the Finnish load and physical flow series."""

from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).parent
PLAN = "520f3d6d58fabdc09c0c42d2ff5f9bd255aa9b6fd0005002168076b74aa59935"
S = 40_560_000
JULY = 12_000_000
PREDICTIONS = {
    "cover": "Every 2022 day fits S. At least one 2021 day exceeds S.",
    "reversal": "Total P exceeds 2022 consumption. Unmet demand under P exceeds that under S.",
    "use": "At least one July 2022 physical entry to Finland exceeds 12 GWh.",
}


def days(year):
    return [date(year, 6, 1) + timedelta(days=i) for i in range(92)]


def published(d):
    if d.month == 6:
        return 65_400_000 if d.day <= 19 else 45_600_000
    if d.month == 7:
        return JULY
    if d.month == 8:
        return 65_400_000
    raise ValueError("outside summer")


def load(rows, year):
    window = days(year)
    if set(rows) - set(window) or any(type(v) is not int or v < 0 for v in rows.values()):
        raise ValueError("unexpected consumption date or kWh")
    if len(rows) < len(window):
        return None
    return [rows[d] for d in window]


def score(before, after, entries):
    """Unique, validated, nonnegative kWh per gas day. None means unresolved."""
    a = load(before, 2021)
    b = load(after, 2022)
    p = [published(d) for d in days(2022)]
    if set(entries) - {d for d in days(2022) if d.month == 7} or any(
        type(v) is not int or v < 0 for v in entries.values()
    ):
        raise ValueError("expected July 2022 entry kWh")
    cover = reversal = None
    if a and b:
        cover = max(b) <= S < max(a)
    if b:
        miss_p = sum(max(0, y - x) for x, y in zip(p, b, strict=True))
        miss_s = sum(max(0, y - S) for y in b)
        reversal = sum(p) > sum(b) and miss_p > miss_s
    use = any(v > JULY for v in entries.values())
    return {
        "cover": cover,
        "reversal": reversal,
        "use": use if use or len(entries) == 31 else None,
    }


def lock():
    return {
        "plan": PLAN,
        "protocol": sha256((ROOT / "summer-plan.md").read_bytes()).hexdigest(),
        "scorer": sha256(Path(__file__).read_bytes()).hexdigest(),
        "unit": "kWh",
        "published": sum(map(published, days(2022))),
        "contingency": 92 * S,
        "predictions": PREDICTIONS,
    }
