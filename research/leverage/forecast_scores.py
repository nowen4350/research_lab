"""Score competing estimates only against a common question and dated cutoff."""

from dataclasses import dataclass
from datetime import date
from math import isfinite, log


@dataclass(frozen=True)
class Target:
    event: str
    unit: str
    start: date
    end: date
    metric: str

    def __post_init__(self):
        if self.start > self.end or not self.event or not self.unit:
            raise ValueError("Undefined target")
        if self.metric not in {"brier", "abs_log", "absolute"}:
            raise ValueError("Unknown loss")


@dataclass(frozen=True)
class Prediction:
    target: Target
    as_of: date
    value: float | None


def loss(metric, p, y):
    if p is None:
        return None
    if type(p) not in (int, float) or not isfinite(p):
        raise ValueError("Bad estimate")
    if metric == "brier":
        if not 0 <= p <= 1 or (y is not None and type(y) is not bool):
            raise ValueError("Expected probability and binary resolution")
        return None if y is None else (p - int(y)) ** 2
    if y is not None and (type(y) not in (float, int) or not isfinite(y)):
        raise ValueError("Bad measurement")
    if metric == "abs_log":
        if p <= 0 or y is not None and y <= 0:
            raise ValueError("Need positive levels")
        return None if y is None else abs(log(p) - log(y))
    if metric != "absolute":
        raise ValueError("Unknown metric")
    return None if y is None else abs(p - y)


def compare(lab, other, cutoff, outcome, *, observed_on=None):
    """Positive improvement favors the lab. An unresolved or unmatched pair has no score."""
    if lab.target != other.target:
        raise ValueError("Questions, units, periods or scores differ")
    if max(lab.as_of, other.as_of) > cutoff or cutoff >= lab.target.end:
        raise ValueError("Check issue and event deadlines")
    if outcome is not None and (
        observed_on is None or observed_on <= cutoff or observed_on < lab.target.end
    ):
        raise ValueError("Wait for an independent resolution date after the forecast")
    a, b = [loss(lab.target.metric, p.value, outcome) for p in (lab, other)]
    if outcome is None or a is None or b is None:
        return {
            "status": "missing" if None in (lab.value, other.value) else "pending",
            "improvement": None,
        }
    return {
        "status": "scored",
        "lab": round(a, 8),
        "outside": round(b, 8),
        "improvement": round(b - a, 8),
    }
