"""Fresh test on Japan's own monthly nine-digit declarations, without BACI outcomes for 2025."""

import argparse
import csv
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import numpy as np
from pypdf import PdfReader
from trade_signal_data import HERE, sha
from trade_signal_fit import SCALE, design, digest, growth, rel, ridge
from trade_signal_prior import FILE, TRAIN, band

from data.evidence import read

USA = 304
SECTIONS = {6: (28, 38), 7: (39, 40), 15: (72, 83), 16: (84, 85), 17: (86, 89), 18: (90, 92)}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
HEADER = ["Exp or Imp", "Year", "HS", "Country", "Unit1", "Unit2"] + [
    f"{name}-{period}"
    for period in ["Year", *MONTHS]
    for name in ("Quantity1", "Quantity2", "Value")
]
SUPPORT = ("country_e.htm", "code_e.htm", "yougo_e.htm", "faq.htm", "hakodate.pdf")
INPUTS = HERE / "trade_signal_japan_inputs.json"
TEST = HERE / "trade_signal_japan_holdout.json"
LOCK = HERE / "trade_signal_japan_lock.json"
PROTOCOL = HERE / "trade_signal_japan_protocol.md"
TASKS = ("loss", "rise", "half", "full")


def verify(root, holdout=False):
    years = [2025] if holdout else [2022, 2023, 2024]
    docs = read(TEST if holdout else INPUTS)["documents"]
    expected = {f"{y}-{s}.csv" for s in SECTIONS for y in years}
    if not holdout:
        expected.update(SUPPORT)
    if set(docs) != expected:
        raise ValueError("Incomplete Japan input ledger")
    for k, rec in docs.items():
        f = root / k
        if f.stat().st_size != rec["bytes"] or sha(f) != rec["sha256"]:
            raise ValueError("Changed Japan input", k)
    if not holdout:
        glossary = (root / "faq.htm").read_bytes().decode("cp932")
        keys = unicodedata.normalize(
            "NFKC", PdfReader(root / "hakodate.pdf").pages[2].extract_text()
        )
        if not all(
            w in glossary for w in ("計上単位は1,000円", "輸入については原産国", "単位未満")
        ):
            raise ValueError("Check counting conventions")
        if not all(w in keys for w in ("KG Kilo-Grammes", "NO Raw Number")):
            raise ValueError("Check units")


class Flow(NamedTuple):
    value: int  # thousand yen
    q: tuple  # twelve monthly Quantity2 observations
    number: int  # annual Quantity1, used only for NO with KG

    @property
    def kg(self):
        return sum(self.q)


EMPTY = Flow(0, (0,) * 12, 0)


@dataclass(frozen=True)
class Line:
    units: tuple
    suppliers: dict

    @property
    def us(self):
        return self.suppliers.get(USA, EMPTY)

    @property
    def alt(self):
        return [f for i, f in self.suppliers.items() if i != USA]

    @property
    def kg(self):
        return sum(f.kg for f in self.alt)

    def eligible(self):
        return self.units[1] == "KG" and self.us.kg >= 10_000 and self.us.value >= 10_000


def parse(row, year, section):
    if len(row) != len(HEADER) or row[:2] != ["2", str(year)]:
        raise ValueError("Expected Japanese import row")
    _, _, hs, i, u, v, *fields = row
    lo, hi = SECTIONS[section]
    if not (
        re.fullmatch(r"'[0-9]{2}[0-9A-Z]{7}'", hs)
        and lo <= int(hs[1:3]) <= hi
        and re.fullmatch(r"[0-9]{3}", i)
        and all(k.isdigit() for k in fields)
    ):
        raise ValueError("Unexpected national code, partner or monthly field")
    numbers = list(map(int, fields))
    if numbers[2] <= 0 or any(numbers[k] != sum(numbers[k + 3 :: 3]) for k in range(3)):
        raise ValueError("Annual totals conflict with months")
    return (
        hs[1:-1],
        int(i),
        (u.strip(), v.strip()),
        Flow(numbers[2], tuple(numbers[4::3]), numbers[0]),
    )


def load(root, year):
    result, info = {}, Counter()
    for section in SECTIONS:
        with (root / f"{year}-{section}.csv").open(encoding="ascii", newline="") as f:
            rows = csv.reader(f)
            if next(rows) != HEADER:
                raise ValueError("Unexpected e-Stat layout")
            count = 0
            for row in rows:
                code, i, units, flow = parse(row, year, section)
                count += 1
                if not code.isdigit():
                    info["masked"] += 1
                    continue
                if code not in result:
                    result[code] = Line(units, {})
                if i in result[code].suppliers or result[code].units != units:
                    raise ValueError("Duplicate country or mixed units within line")
                result[code].suppliers[i] = flow
                info["kg_below_unit"] += int(units[1] == "KG" and not flow.kg)
            if not count:
                raise ValueError("Empty section")
            info["rows"] += count
    info["codes"] = len(result)
    info["eligible"] = sum(m.eligible() for m in result.values())
    info["dual"] = sum(m.eligible() and m.units[0] == "NO" for m in result.values())
    return result, dict(info)


def total(line, number=False):
    if number:
        if line.units != ("NO", "KG"):
            raise ValueError("No count in natural units")
        return line.us.number, sum(f.number for f in line.alt)
    if line.units[1] != "KG":
        raise ValueError("Not a kilogram line")
    return line.us.kg, line.kg


def label(base, end, number=False):
    if end is None or base.units != end.units:
        return None
    u, a = total(base, number)
    v, b = total(end, number)
    if not u:
        return None
    d = u - v
    if 10 * d < 3 * u:
        return {"loss": False}
    gain = b - a
    return {"loss": True, "rise": gain > 0, "half": 2 * gain >= d, "full": gain >= d}


LOCAL = ("share", "depth", "size", "unit", "value", "us_growth", "a_growth", "missing")
MONTH = ("origins", "hhi", "near", "regular", "smallest", "repeat", "volatility", "late")


@dataclass(frozen=True)
class Example:
    hs: str
    line: Line
    x: dict


def row(code, base, previous):
    if not base.eligible():
        raise ValueError("Invalid pre-period base")
    u, a = total(base)
    valid = previous is not None and base.units == previous.units
    alt = base.alt
    months = [sum(r.q[i] for r in alt) for i in range(12)]
    old = previous.suppliers if valid else {}
    return Example(
        code,
        base,
        {
            "share": u / (u + a),
            "depth": math.log(0.01 + a / u),
            "size": math.log(u),
            "unit": math.log(base.us.value / u),
            "value": base.us.value / sum(v.value for v in base.suppliers.values()),
            "us_growth": growth(u, previous.us.kg) if valid else 0.0,
            "a_growth": growth(a, previous.kg) if valid else 0.0,
            "missing": int(not valid),
            "origins": math.log1p(sum(f.kg > 0 for f in alt)),
            "hhi": sum(f.kg**2 for f in alt) / a**2 if a else 1,
            "near": rel(
                sum(
                    f.kg
                    for f in alt
                    if f.kg * base.us.value <= 2 * f.value * u
                    and f.value * u <= 2 * f.kg * base.us.value
                ),
                a,
            ),
            "regular": rel(sum(f.kg for f in alt if sum(q > 0 for q in f.q) >= 9), a),
            "smallest": rel(min(months) * 12, a),
            "repeat": rel(
                sum(f.kg for i, f in base.suppliers.items() if i != USA and old.get(i, EMPTY).kg), a
            ),
            "volatility": rel(sum(abs(q * 12 - a) for q in months), 12 * a),
            "late": rel(sum(months[-3:]), a),
        },
    )


def examples(previous, base):
    out = [row(k, v, previous.get(k)) for k, v in sorted(base.items()) if v.eligible()]
    if not out:
        raise ValueError("No eligible Japanese lines")
    return out


def coefficients(train, test, outcomes, cols):
    chapters = sorted({r.hs[:2] for r in train})
    design_train, stats = design(train, cols, chapters)
    beta = ridge(design_train, np.array(outcomes, dtype=float))
    design_test, _ = design(test, cols, chapters, stats)
    return np.exp(-np.logaddexp(0, -(design_test @ beta)))


def threshold_draws(training, end):
    """Critical A/U for each observed loss under the earlier proportional shocks."""
    draws = []
    for r in training:
        u, a = total(r.line)
        v, b = total(end[r.hs])
        if a:
            draws.append((a * (u - v), u * max(0, b - a)))
    if not draws:
        raise ValueError("No historical shocks")
    return draws


def predictions(data):
    sample = examples(data[2022], data[2023])
    test = examples(data[2023], data[2024])
    history = read(FILE)
    result, sizes = {}, {}
    for task in TASKS:
        obs = [(r, (label(r.line, data[2024].get(r.hs)) or {}).get(task)) for r in sample]
        train = [r for r, y in obs if y is not None]
        y = [v for _, v in obs if v is not None]
        n = len(y)
        sizes[task] = [n, sum(y)]
        pool = sum(y) / n
        by_band = {}
        for g in ("below_5", "5_to_below_20", "at_least_20"):
            group = [a for a, r in zip(y, train, strict=True) if band(*total(r.line)) == g]
            if not group:
                raise ValueError("No Japan training stratum")
            by_band[g] = sum(group) / len(group)
        specs = {
            "pool": [pool] * len(test),
            "share": [by_band[band(*total(r.line))] for r in test],
            "local": coefficients(train, test, y, LOCAL),
            "monthly": coefficients(train, test, y, LOCAL + MONTH),
        }
        if task == "full":
            draws = threshold_draws(train, data[2024])
            specs["scale"] = [
                sum(a * den >= u * num for num, den in draws) / len(draws) if a else pool
                for u, a in map(lambda r: total(r.line), test)
            ]
            cells = {
                g: sum((Counter(history[str(t)][g]) for t in TRAIN), Counter()) for g in by_band
            }
            specs["china"] = [
                cells[g]["full"] / cells[g]["weighed_losses"]
                for g in (band(*total(r.line)) for r in test)
            ]
        result[task] = [
            (r, {k: round(float(z[i]) * SCALE) for k, z in specs.items()})
            for i, r in enumerate(test)
        ]
    return result, sizes


def prior_losses(start, first):
    for k, b in sorted(start.items()):
        if not b.eligible():
            continue
        flag = label(b, first.get(k))
        if flag and flag["loss"]:
            yield k, b, first[k], flag["full"]


def retained(b, m, later):
    if not later or later.units != b.units:
        return None
    return later.kg - b.kg >= b.us.kg - m.us.kg


def follow(data):
    by_status = {False: [], True: []}
    for k, b, m, s in prior_losses(data[2022], data[2023]):
        v = retained(b, m, data[2024].get(k))
        if v is not None:
            by_status[s].append(v)
    rates = {k: round(SCALE * sum(v) / len(v)) for k, v in by_status.items()}
    records = by_status[True] + by_status[False]
    pooled = round(SCALE * sum(records) / len(records))
    return [
        (k, b, m, {"pool": pooled, "status": rates[s]})
        for k, b, m, s in prior_losses(data[2023], data[2024])
    ]


def freeze(root):
    verify(root)
    data, receipts = {}, {}
    for year in (2022, 2023, 2024):
        data[year], receipts[str(year)] = load(root, year)
    scores, sizes = predictions(data)
    later = follow(data)
    rows = [(name, r.hs, p) for name, rr in scores.items() for r, p in rr]
    rows.extend(("later", k, p) for k, _, _, p in later)
    files = [
        Path(__file__),
        INPUTS,
        PROTOCOL,
        FILE,
        HERE / "trade_signal_prior.py",
        HERE / "trade_signal_fit.py",
        HERE / "trade_signal_data.py",
    ]
    return (
        {
            "files": {f.name: sha(f) for f in files},
            "source": receipts,
            "training": sizes,
            "predicted": len(scores["loss"]),
            "after_loss": len(later),
            "probabilities": sum(len(p) for _, _, p in rows),
            "scale": SCALE,
            "sha256": digest(rows),
        },
        data,
        scores,
        later,
    )


if __name__ == "__main__":
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(freeze(parser.parse_args().root)[0], indent=2))
