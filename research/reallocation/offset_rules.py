"""Frozen descriptive and prediction tests for the import panel. Fractions by product."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from math import fsum
from statistics import median

from trade_tape import CHINA, ZERO, difference

EXCLUDE = {b"8414", b"8415", b"8505", b"2825"}
UNITS = (b"NO", b"KG")


@dataclass(frozen=True)
class Base:
    code: bytes
    desc: bytes
    unit: bytes
    prior: int
    total: int
    china: int
    outside_prior: int
    outside_peak: int
    nominal: int
    origins: int

    @property
    def heading(self):
        return self.code[:4]

    @property
    def group(self):
        if 4 * self.china >= self.total:
            return "high"
        if 20 * self.china <= self.total:
            return "low"
        return "middle"

    @property
    def outside(self):
        return self.total - self.china

    def forecasts(self):
        """Four times retained units, capped at the original requirement."""
        cn = 2 * self.china
        return {
            "unchanged": 4 * self.total,
            "flat": cn + 4 * self.outside,
            "quarter": min(4 * self.total, cn + 5 * self.outside),
            "pooled": min(4 * self.total, cn + 4 * max(self.outside, self.outside_prior)),
            "individual": min(4 * self.total, cn + 4 * self.outside_peak),
        }

    def fingerprint(self):
        return [
            self.code.decode(),
            self.desc.hex(),
            self.unit.decode(),
            self.group,
            self.prior,
            self.total,
            self.china,
            self.outside_prior,
            self.outside_peak,
            self.nominal,
            self.origins,
            self.forecasts(),
        ]


def valid(cells, metric):
    return all(row[metric] >= 0 and row[metric + 2] >= 0 for row in cells.values())


def panel(earlier, base, metric=0):
    """All assigned labels depend only on these two reference windows."""
    counts = Counter()
    fixed = {}
    for code in sorted(set(earlier.legend) | set(base.legend)):
        if not 1 <= int(code[:2]) <= 97 or code[:2] == b"93" or code[:4] in EXCLUDE:
            counts["excluded"] += 1
            continue
        if earlier.legend.get(code) != base.legend.get(code):
            counts["changed"] += 1
            continue
        desc, unit = base.legend[code]
        if unit not in UNITS:
            counts["unit"] += 1
            continue
        a, b = earlier.origin[code], base.origin[code]
        if not valid(a, metric) or not valid(b, metric):
            counts["correction"] += 1
            continue
        prior = sum(r[metric] for r in a.values())
        total = sum(r[metric] for r in b.values())
        if min(prior, total) < 1000:
            counts["small"] += 1
            continue
        china = b.get(CHINA, ZERO)[metric]
        prior_outside = prior - a.get(CHINA, ZERO)[metric]
        peak = sum(
            max(a.get(k, ZERO)[metric], b.get(k, ZERO)[metric])
            for k in a.keys() | b.keys()
            if k != CHINA
        )
        n = sum(int(v[metric] > 0) for k, v in b.items() if k != CHINA)
        fixed[code] = Base(
            code,
            desc,
            unit,
            prior,
            total,
            china,
            prior_outside,
            peak,
            sum(r[metric + 2] for r in b.values()),
            n,
        )
        counts[unit.decode() + "_" + fixed[code].group] += 1
    return fixed, dict(sorted(counts.items()))


@dataclass(frozen=True)
class Reading:
    line: Base
    total: int
    china: int
    nominal: int
    annual_gap: int | None

    @property
    def loss(self):
        return self.line.china - self.china

    @property
    def deficit(self):
        return self.line.total - self.total

    @property
    def other_gain(self):
        return self.loss - self.deficit

    @property
    def shock(self):
        return self.line.group == "high" and 10 * self.loss >= 3 * self.line.china

    @property
    def short(self):
        return self.shock and 2 * self.other_gain < self.loss

    @property
    def decline(self):
        return self.line.group == "high" and 10 * self.deficit >= self.line.total

    def errors(self):
        goal = 4 * min(self.line.total, self.total)
        return {k: abs(n - goal) / (4 * self.line.total) for k, n in self.line.forecasts().items()}


def amount(record, b, metric):
    if record.legend.get(b.code) != (b.desc, b.unit):
        return None
    cells = record.origin[b.code]
    if not valid(cells, metric):
        return None
    volume = sum(v[metric] for v in cells.values())
    return volume, cells.get(CHINA, ZERO)[metric], sum(v[metric + 2] for v in cells.values())


def score(panel, window, last, this, metric=0):
    result = []
    missing = Counter()
    for b in panel.values():
        x = amount(window, b, metric)
        if x is None:
            missing[b.unit.decode() + "_" + b.group] += 1
            continue
        a = amount(last, b, metric)
        c = amount(this, b, metric)
        gap = None if a is None or c is None else a[0] - c[0]
        result.append(Reading(b, *x, gap))
    return result, dict(sorted(missing.items()))


def seasonal(apr, jul):
    return difference(jul, apr)


def comparison(rows):
    """A heading gets one vote whether it contains two eligible products or many."""
    retained = defaultdict(lambda: defaultdict(list))
    for r in rows:
        retained[r.line.heading][r.line.group].append(min(1, Fraction(r.total, r.line.total)))
    return [
        median(t["high"]) - median(t["low"]) for t in retained.values() if t["high"] and t["low"]
    ]


def percent(a, b):
    return None if not b else round(100 * a / b, 6)


def average(v):
    return None if not v else round(100 * fsum(v) / len(v), 6)


def pair(n, d):
    return {"hits": n, "n": d, "pct": percent(n, d)}


def report(rows):
    high = [r for r in rows if r.line.group == "high"]
    shock = [r for r in high if r.shock]
    short = [r for r in shock if r.short]
    follow = [r for r in short if r.annual_gap is not None]
    lower = [r for r in high if r.decline]
    headings = comparison(rows)
    errors = [r.errors() for r in high]
    means = {
        key: average([r[key] for r in errors])
        for key in ("unchanged", "flat", "quarter", "pooled", "individual")
    }
    return {
        "high": len(high),
        "shock": len(shock),
        "below_half": pair(len(short), len(shock)),
        "persists": pair(sum(2 * r.annual_gap >= r.deficit for r in follow), len(follow)),
        "higher_value": pair(sum(r.nominal > r.line.nominal for r in lower), len(lower)),
        "lower_headings": pair(sum(d < 0 for d in headings), len(headings)),
        "heading_ties": sum(d == 0 for d in headings),
        "mae_points": means,
    }


def decisions(both):
    """A shared prediction must clear the chosen bar within both unit groups."""
    tests = {}
    if set(both) != {"NO", "KG"}:
        raise ValueError("Report both units")
    for name, minimum, criterion in [
        ("below_half", 30, lambda n, d: 2 * n > d),
        ("persists", 30, lambda n, d: 2 * n > d),
        ("higher_value", 30, lambda n, d: 10 * n >= d),
        ("lower_headings", 20, lambda n, d: 20 * n >= 11 * d),
    ]:
        cells = [s[name] for s in both.values()]
        tests[name] = (
            "open"
            if any(q["n"] < minimum for q in cells)
            else ("pass" if all(criterion(q["hits"], q["n"]) for q in cells) else "fail")
        )
    if any(x["high"] < 30 for x in both.values()):
        tests["peaks"] = "open"
    else:
        tests["peaks"] = (
            "pass"
            if all(
                round(m["individual"] + 1, 6) <= min(m["pooled"], m["unchanged"])
                for m in (v["mae_points"] for v in both.values())
            )
            else "fail"
        )
    return tests
