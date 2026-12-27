"""Incremental surplus on one cohort of imported handling robots. No network access."""

import argparse
import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from itertools import product
from pathlib import Path

from robot_trade import CN, US, YEARS, residuals, rows_for

from data.evidence import anchors, archived, read

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "ai_trade_inputs.json"
KIT = 249
POWER = 0.025 * 0.10  # dollars per running hour


def verify(data, archive, raw):
    kit = data["documents"]["jetson.html"]
    anchors(archived(raw, "jetson", kit), kit)
    imports, exports = [], []
    records = 0
    checks = len(kit["checks"])
    for name, keys in data["archive_by_reference"].items():
        docs = read(HERE.parents[1] / name)["documents"]
        for key in keys:
            doc = docs[key]
            path = archive / doc["sha256"]
            body = path.read_bytes()
            if hashlib.sha256(body).hexdigest() != doc["sha256"]:
                raise ValueError(f"Changed archive input {key}")
            if key.endswith(".pdf"):
                anchors(path, doc)
                checks += len(doc["checks"])
                continue
            year, country, flow, code = Path(key).stem.split("-")
            y, i = int(year), int(country)
            cells = rows_for(json.loads(body, parse_float=Decimal), y, i, flow, code)
            records += len(cells)
            partner = CN if i == US else US
            _, count, _, value, status, _ = cells[partner]
            if status != "ok" or value is None:
                raise ValueError(f"Unsupported bilateral flow {key}")
            if flow == "X":
                exports.append([y, i, count // 1000, value / 1000])
                continue
            dq, _, dv = residuals(cells)
            if (dq, dv) != (0, 0):
                raise ValueError(f"World residual {key}")
            total = cells[0]
            own = cells.get(i, [i, 0, 0, 0, "ok"])
            if total[4] == own[4] == "ok":
                qty = (total[1] - own[1]) // 1000
            elif total[4] == "estimate":
                qty = None
            else:
                raise ValueError(f"Unsupported denominator {key}")
            imports.append([y, i, qty, count // 1000, (total[3] - own[3]) / 1000, value / 1000])
    if sorted(imports) != sorted(data["imports"]) or sorted(exports) != sorted(data["exports"]):
        raise ValueError("Recheck transcribed observations")
    if checks != 15 or records != 432:
        raise ValueError(f"Recheck coverage: {checks} passages, {records} customs rows")
    print(f"13 files verified, {checks} passages, {records} customs rows")


def saved(extra=500, recovery=6):
    """Fraction of control time saved on the same million accepted parcels."""
    return (22310 - 18015 - extra * recovery) / (1_000_000 + 22310 + 8400 * recovery)


def hours(days, lag):
    return 16 * max(0, days - lag)


PRINTED = saved()


def gain(t, value, fraction=PRINTED, fee=0):
    """Dollar option per eligible cell over t running hours including old code fee if any."""
    return max(0, t * (value * fraction - POWER) - KIT - fee)


@dataclass(frozen=True)
class Market:
    other: int
    bilateral: int
    lag: int


@dataclass(frozen=True)
class Account:
    outside: float
    buyer: float
    seller: float

    @property
    def exchange(self):
        return self.outside + self.buyer + self.seller

    def response_threshold(self, cost=0):
        """Break-even probability of full restoration. Above one means infeasible."""
        loss = self.buyer + self.seller
        return (self.seller + cost) / loss if loss else None


def accounts(markets, gains, share, backups=(0, 0)):
    """A supplier can match an independent offer but cannot extract more than share*g."""
    if len(markets) != 2 or not 0 <= share <= 1:
        raise ValueError("Need two markets and a valid seller share")
    outside, losses, rents = [], [], []
    for m, g, fallback in zip(markets, gains, backups, strict=True):
        if not 0 <= fallback <= g:
            raise ValueError("Invalid alternative")
        spread = g - fallback
        rent = min(share * g, spread)
        outside.append(m.other * g + m.bilateral * fallback)
        losses.append(m.bilateral * (spread - rent))
        rents.append(m.bilateral * rent)
    return tuple(Account(outside[i], losses[i], rents[1 - i]) for i in (0, 1))


def crossing(markets, days, share, fraction=PRINTED, *, interrupted=False):
    """Common $/released hour at parity, restricted to both active and US overtaking."""
    a, b = [m.other + (0 if interrupted else (1 - 2 * share) * m.bilateral) for m in markets]
    u, c = [hours(days, m.lag) for m in markets]
    if fraction <= 0 or a * u <= b * c or min(u, c) <= 0:
        return None
    v = (POWER + KIT * (a - b) / (a * u - b * c)) / fraction
    return v if gain(min(u, c), v, fraction) > 0 else None


def scenarios(data):
    rows = sorted(data["imports"], key=lambda row: (row[0], -row[1]))
    if [(r[0], r[1]) for r in rows] != list(product(YEARS, (US, CN))):
        raise ValueError("Need both countries for every year")
    if sorted((r[0], r[1]) for r in data["exports"]) != [(2025, CN), (2025, US)]:
        raise ValueError("Need both export mirrors")
    for year, i, q, b, usd, direct in rows:
        print(
            year, i, f"{b / q:.4%}" if q else "open", f"{direct / usd:.4%}", f"${direct / b:,.2f}"
        )
    u, c = rows[-2:]
    base = (Market(u[2] - u[3], u[3], 90), Market(c[2] - c[3], c[3], 30))
    mirrors = [r[2] for r in sorted(data["exports"])]
    alt = tuple(Market(m.other, b, m.lag) for m, b in zip(base, mirrors, strict=True))
    for days in (180, 1095):
        print(days, "days, US then China")
        for extra in (400, 500, 600):
            f = saved(extra)
            entry = [(KIT / hours(days, m.lag) + POWER) / f for m in base]
            print(
                extra,
                "entry, exchange, stop",
                *(
                    round(x, 4)
                    for x in (
                        *entry,
                        crossing(base, days, 0.25, f),
                        crossing(base, days, 0.25, f, interrupted=True),
                    )
                ),
            )
        print("share sweep", [round(crossing(base, days, s), 4) for s in (0, 0.25, 0.5, 0.75)])
        g = [gain(hours(days, m.lag), 165) for m in base]
        print("per cell", g)
        for state, weight in (("exchange", 0.5), ("stop", 0)):
            us, cn = [m.other + weight * m.bilateral for m in base]
            required = g[1] * cn / us
            print(
                state,
                "US/CN eligibility",
                required / g[0],
                "US lag",
                days - (KIT + required) / (16 * (165 * PRINTED - POWER)),
            )
        old = [gain(hours(days, m.lag), 165, fee=50) for m in base]
        for a in accounts(base, [x - y for x, y in zip(g, old, strict=True)], 0.25):
            print("fee cut from $50, exchange and stop", a.exchange, a.outside)
        late = [gain(hours(days, m.lag + 30), 165) for m in base]
        print(
            "fallback delays at zero buyer loss",
            [0.25 * x / (16 * (165 * PRINTED - POWER)) for x in g],
        )
        print("mirror parity", crossing(alt, days, 0.25))
        for label, markets, backup in (
            ("recipient", base, (0, 0)),
            ("mirror", alt, (0, 0)),
            ("30 days", base, late),
        ):
            print(label)
            for a in accounts(markets, g, 0.25, backup):
                print(a, "exchange", a.exchange, "p*", a.response_threshold())
    return base


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", type=Path, help="also verify referenced SHA-256 objects")
    cli.add_argument("--raw", type=Path, help="directory with jetson.html")
    args = cli.parse_args()
    inputs = read(INPUTS)
    if args.raw and not args.archive:
        cli.error("--raw requires --archive")
    if args.archive:
        verify(inputs, args.archive, args.raw or Path(inputs["private_directory"]))
    scenarios(inputs)
