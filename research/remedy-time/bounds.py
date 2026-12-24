"""Partial identification with a common elapsed time, fixed before obtaining reports."""

from datetime import date, timedelta
from fractions import Fraction as F
from math import ceil

from frame import require

ALL = (F(0), F(1))
THRESHOLD = F(1, 10)


def window(campaign, rows, day=180, clock="received", timing="end", denominator="range"):
    """N is bracketed by the frame and observed populations across all quarters.
    Treat any denominator shift as a reporting issue, conditional on one stable cohort.
    Never extrapolate an early lead or use a later value as if known at the deadline.
    """
    require(day >= 0 and clock in ("received", "notice"), "clock")
    require(timing in ("end", "late") and denominator in ("range", "frame"), "variant")
    at = date.fromisoformat(campaign[clock]) + timedelta(days=day)
    n = campaign["population"]
    require(n > 0, "frame population")
    if not rows:
        return ALL, "missing"
    stamps = [date.fromisoformat(r["end"]) for r in rows]
    counts = [r["done"] for r in rows]
    totals = [r["population"] for r in rows]
    submitted = [date.fromisoformat(r["filed"]) for r in rows]
    if not (stamps == sorted(set(stamps)) and counts == sorted(counts)):
        return ALL, "conflict"
    if not all(0 <= d <= p and p > 0 for d, p in zip(counts, totals, strict=True)):
        return ALL, "invalid"
    maximum = max([n, *totals]) if denominator == "range" else n
    minimum = min([n, *totals]) if denominator == "range" else n
    minimum = max(minimum, max(counts))
    if minimum > maximum:
        return ALL, "invalid"
    # A return filed before quarter end is allowed to date back to submission.
    # For the late variant, timing can also stretch through submission.
    lower = 0
    upper = minimum
    before = after = False
    for end, reported, count in zip(stamps, submitted, counts, strict=True):
        lo = min(end, reported)
        hi = max(end, reported) if timing == "late" else end
        if hi <= at:
            lower = max(lower, count)
            before = True
        if lo >= at:
            upper = min(upper, count)
            after = True
    if lower > upper:
        return ALL, "conflict"
    kind = "both" if before and after else "early" if before else "late" if after else "none"
    return (F(lower, maximum), F(upper, minimum)), kind


def difference(left, right):
    a, b = left
    c, d = right
    require(0 <= a <= b <= 1 and 0 <= c <= d <= 1, "invalid interval")
    return a - d, b - c


def verdict(gap, threshold=THRESHOLD):
    low, high = gap
    require(-1 <= low <= high <= 1, "gap")
    if low > threshold:
        return "clears"
    if high <= threshold:
        return "fails"
    return "open"


def break_count(a, b, n, m, threshold=THRESHOLD):
    """First integer allowance per campaign that can erase a strict lead.
    a,b are completed counts at adverse endpoints with denominators n,m.
    """
    require(n > 0 and m > 0 and 0 <= a <= n and 0 <= b <= m and 0 <= threshold <= 1, "counts")
    gap = F(a, n) - F(b, m)
    return max(0, ceil((gap - threshold) / (F(1, n) + F(1, m))))


def all_pairs(labels):
    require(len(labels) == 6 and set(labels) <= {"clears", "fails", "open"}, "six primary pairs")
    if "fails" in labels:
        return "fails"
    if "open" in labels:
        return "open"
    return "clears"
