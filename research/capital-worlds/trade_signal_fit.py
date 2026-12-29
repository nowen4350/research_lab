"""Frozen two-clock comparison. Predict every eligible route before seeing the outcome slice."""

import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from trade_signal_data import CN, HERE, JP, Market, panel, sha
from trade_signal_events import event, exposed

SCALE = 10**8
YEARS = (2022, 2023, 2024)
TASKS = ("loss", "rise", "half", "full", "later")
HUBS = (344, 446, 702, 704, 484, 528)
LOCKED = (
    "trade_signal_protocol.md",
    "trade_signal.sql",
    "trade_signal_data.py",
    "trade_signal_events.py",
    "trade_signal_fit.py",
    "tariff_inputs.py",
    "target-inputs.json",
)

# Prespecified groups. Local means flows in this buyer's market only.
SHARE = ("us_share", "depth")
LOCAL = SHARE + (
    "us_size",
    "unit",
    "value_share",
    "us_growth",
    "a_growth",
    "a_down",
    "us_up",
    "us_unknown",
    "a_unknown",
)
STATE = ("lost_fraction", "filled", "margin", "positive_margin")
BREADTH = ("count", "hhi", "large", "similar", "hub")
ROUTES = ("us_reliance", "a_reliance", "elsewhere", "route_gap", "upstream")
HISTORY = ("world", "growth", "export_growth", "was_active", "other_declines", "world_gap")
SPECS = {
    "pool": (),
    "chapter": (),
    "count": ("count",),
    "share": SHARE,
    "local": LOCAL,
    "sector": LOCAL,
    "breadth_only": LOCAL + BREADTH,
    "routes_only": LOCAL + ROUTES,
    "history_only": LOCAL + HISTORY,
    "supply": LOCAL + BREADTH + ROUTES + HISTORY,
}
BASE = ("pool", "chapter", "count", "share", "local", "sector")
SECTOR = {"chapter", "sector", "breadth_only", "routes_only", "history_only", "supply"}


def rel(a, b):
    return a / b if b else 0.0


def growth(now, old):
    return rel(now - old, now + old)


def features(m: Market, prev: Market | None):
    """All scale denominators belong to m or an earlier slice. No outcome as argument."""
    u, a = m.us.kg, m.kg
    if not u or m.gap:
        raise ValueError("Incomplete starting weights")
    old = prev.outside if prev else {}
    us_ok = prev is not None and prev.us.kg is not None
    a_ok = prev is not None and not prev.gap
    ug = growth(u, prev.us.kg) if us_ok else 0.0
    ag = growth(a, prev.kg) if a_ok else 0.0
    values = list(m.outside.values())
    # Comparisons within a factor of two use cross-products, avoiding a unit-price cutoff error.
    near = sum(
        r.kg
        for r in values
        if r.kg * m.us.usd <= 2 * r.usd * u and r.usd * u <= 2 * r.kg * m.us.usd
    )
    shared = [(r, old[i]) for i, r in m.outside.items() if i in old]
    contraction = sum(max(0, p.other_kg - r.other_kg) for r, p in shared)
    return {
        "depth": math.log(0.01 + a / u),
        "us_share": u / (a + u),
        "us_size": math.log(u),
        "unit": math.log(m.us.usd / u),
        "value_share": m.us.usd / (m.us.usd + m.usd),
        "us_growth": ug,
        "a_growth": ag,
        "a_down": min(ag, 0),
        "us_up": max(ug, 0),
        "us_unknown": int(not us_ok),
        "a_unknown": int(not a_ok),
        "count": math.log1p(len(values)),
        "hhi": rel(sum(r.kg**2 for r in values), a**2) if a else 1.0,
        "large": rel(max((r.kg for r in values), default=0), a),
        "similar": rel(near, a),
        "hub": rel(sum(r.kg for i, r in m.outside.items() if i in HUBS), a),
        "us_reliance": u / (u + m.us.other_kg),
        "a_reliance": rel(sum(r.kg**2 / (r.kg + r.other_kg) for r in values), a),
        "elsewhere": math.log1p(sum(r.other_kg for r in values) / u),
        "route_gap": rel(sum(r.other_gap for r in values), sum(r.other_usd for r in values)),
        "upstream": rel(sum(min(r.kg, r.via_kg or 0) for r in values), a),
        "world": math.log1p(m.world.kg / u),
        "growth": growth(m.world.kg, prev.world.kg) if prev else 0.0,
        "export_growth": growth(m.us.other_kg, prev.us.other_kg) if prev else 0.0,
        "was_active": rel(sum(r.kg for r, _ in shared), a),
        "other_declines": math.log1p(contraction / u),
        "world_gap": rel(m.world.gap, m.world.usd),
    }


@dataclass(frozen=True)
class Origin:
    year: int
    hs: str
    base: Market
    x: dict
    gap: int | None = None  # earlier US fall in kg, fixed before observing this year

    def label(self, task, current):
        if task == "later":
            if self.gap is None:
                raise ValueError("No earlier loss")
            if current and not current.gap:
                return current.kg - self.base.kg >= self.gap
            return None
        if self.gap is not None:
            raise ValueError("Invalid comparison clock")
        r = event(self.base, current)
        if task == "loss":
            return r.loss
        if not r.loss or r.change is None:
            return None
        return {"rise": r.change > 0, "half": r.covers(1, 2), "full": r.covers()}[task]


def origins(data, year, later):
    """A year y prediction reads y−1 and y−2 only. Later cases need a measured y−1 loss."""
    lag, old = data[year - 1], data[year - 2]
    rows = []
    for k, m in sorted((old if later else lag).items()):
        if not exposed(m) or m.gap:
            continue
        if not later:
            rows.append(Origin(year, k, m, features(m, old.get(k))))
            continue
        r = event(m, lag.get(k))
        if not r.loss or r.change is None:
            continue
        # Local state at the first observation after a loss. Retain pre-loss scale even on exit.
        x = features(m, None)
        n = lag[k]
        ag = growth(n.kg, m.kg)
        margin = math.asinh((r.change - r.fall) / r.fall)
        x.update(
            lost_fraction=r.fall / m.us.kg,
            filled=int(r.covers()),
            margin=margin,
            positive_margin=max(0, margin),
            a_growth=ag,
            a_down=min(0, ag),
            growth=growth(n.world.kg, m.world.kg),
            export_growth=growth(n.us.other_kg, m.us.other_kg),
            was_active=rel(sum(v.kg for i, v in m.outside.items() if i in n.outside), m.kg),
            other_declines=math.log1p(
                sum(
                    max(0, v.other_kg - n.outside[i].other_kg)
                    for i, v in m.outside.items()
                    if i in n.outside
                )
                / m.us.kg
            ),
        )
        rows.append(Origin(year, k, m, x, r.fall))
    if not rows:
        raise ValueError(f"No eligible products {year=} {later=}")
    return rows


def ridge(x, y):
    """Sum of Bernoulli log losses + 10/2 times squared non-intercept coefficients."""
    if len(set(y)) != 2 or not np.isfinite(x).all():
        raise ValueError("No variation or nonfinite feature")
    penalty = np.full(x.shape[1], 10.0)
    penalty[0] = 0
    b = np.zeros(x.shape[1])

    def cost(beta):
        z = x @ beta
        return np.sum(np.logaddexp(0, z) - y * z) + ((beta * penalty) @ beta) / 2

    for _ in range(50):
        p = np.exp(-np.logaddexp(0, -(x @ b)))
        g = x.T @ (p - y) + penalty * b
        if max(abs(g)) < 1e-7:
            return b
        h = x.T @ ((p * (1 - p))[:, None] * x) + np.diag(penalty)
        step = np.linalg.solve(h, g)
        current = cost(b)
        for _ in range(32):
            if cost(b - step) <= current + 1e-10:
                b -= step
                break
            step /= 2
        else:
            break
    raise ValueError("Ridge did not converge")


def design(rows, cols, chapters, stats=None):
    raw = np.array([[r.x[c] for c in cols] for r in rows], dtype=float)
    if stats is None:
        stats = raw.mean(axis=0), raw.std(axis=0)
    mean, sd = stats
    # Suppress constant training columns including missing-lag flags.
    x = np.divide(raw - mean, sd, out=np.zeros_like(raw), where=sd > 1e-10)
    sector = np.array([[r.hs[:2] == k for k in chapters] for r in rows], dtype=float)
    return np.column_stack([np.ones(len(rows)), x, sector]), stats


def train(data):
    fits, sizes = {}, {}
    for later in (False, True):
        sample = [r for y in range(2019, 2022) for r in origins(data, y, later)]
        for task in ("later",) if later else TASKS[:-1]:
            pairs = [(r, r.label(task, data[r.year].get(r.hs))) for r in sample]
            pairs = [(r, v) for r, v in pairs if v is not None]
            rows, y = [r for r, v in pairs], np.array([v for r, v in pairs], dtype=float)
            sizes[task] = (len(rows), int(y.sum()))
            fits[task] = {}
            for model, fields in SPECS.items():
                cols = fields + (STATE if later and model not in BASE[:4] else ())
                chapters = sorted({r.hs[:2] for r in rows}) if model in SECTOR else []
                x, stats = design(rows, cols, chapters)
                fits[task][model] = (cols, chapters, stats, ridge(x, y))
            if later:
                x, stats = design(rows, ("filled",), [])
                fits[task]["status"] = (("filled",), [], stats, ridge(x, y))
    return fits, sizes


def predict(fits, data, year):
    result = {}
    for later in (False, True):
        rows = origins(data, year, later)
        for task in ("later",) if later else TASKS[:-1]:
            scores = defaultdict(dict)
            for model, (cols, chapters, stats, beta) in fits[task].items():
                x, _ = design(rows, cols, chapters, stats)
                p = np.exp(-np.logaddexp(0, -(x @ beta)))
                for r, v in zip(rows, p, strict=True):
                    scores[r.hs][model] = round(float(v) * SCALE)
            result[task] = [(r, scores[r.hs]) for r in rows]
    return result


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def seal(fits, sizes, data, year):
    if year not in YEARS or set(data) != {CN, JP}:
        raise ValueError("Unexpected test")
    result = {j: predict(fits, d, year) for j, d in data.items()}
    receipts = {}
    for j, tasks in result.items():
        rows = [(k, r.hs, s) for k, pairs in tasks.items() for r, s in pairs]
        receipts[str(j)] = {
            "counts": dict(Counter(k for k, _, _ in rows)),
            "probabilities": sum(len(s) for _, _, s in rows),
            "sha256": digest(rows),
        }
    return {
        "year": year,
        "as_of_trade_year": year - 1,
        "trained_through": 2021,
        "training": {k: list(v) for k, v in sizes.items()},
        "scale": SCALE,
        "files": {k: sha(HERE / k) for k in LOCKED},
        "markets": receipts,
    }, result


def verify(receipt):
    if receipt != json.loads((HERE / f"trade_signal_{receipt['year']}.json").read_text()):
        raise ValueError("Prediction seal changed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Directory containing the six tariff inputs")
    parser.add_argument("year", type=int, choices=YEARS)
    args = parser.parse_args()
    data = {j: panel(args.root, args.year - 1, j)[1] for j in (CN, JP)}
    receipt, _ = seal(*train(data[CN]), data, args.year)
    print(json.dumps(receipt, indent=2))
