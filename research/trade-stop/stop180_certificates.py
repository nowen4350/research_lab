"""Common exact daily-flow certificates and an LP check for physical line tests."""

import json
import math
from dataclasses import dataclass, replace
from fractions import Fraction as Q

import numpy as np
from scipy.optimize import linprog
from solar_battery import MANIFEST, TONNES_PER_KLB, loss, results
from stop180_inputs import GOODS, HORIZON
from stop180_lines import SHORT_TON
from stop180_portfolio import exact_days
from stop180_screen import REFERENCE


@dataclass(frozen=True)
class Schedule:
    # All numbers in units of completed output. Rates are per day.
    rate: Q
    base: Q
    extra: Q
    stock: Q
    delay: int

    def missed(self):
        if self.rate <= 0 or min(self.base, self.extra, self.stock) < 0:
            raise ValueError("Invalid rate")
        return loss(
            self.rate * HORIZON, self.stock, self.base * HORIZON, self.extra * HORIZON, self.delay
        )

    def ticks(self):
        scale = math.lcm(*(x.denominator for x in (self.rate, self.base, self.extra, self.stock)))
        values = [self.rate, self.base, self.extra, self.stock, self.missed()]
        if any((v * scale).denominator != 1 for v in values):
            raise ArithmeticError("Invalid integer scale")
        return [
            self.delay,
            HORIZON - self.delay,
            *(int(x * scale) for x in values[:-1]),
            scale,
            int(values[-1] * scale),
        ]

    def solve(self):
        """LP variables are daily shares of scheduled completions. At every
        date cumulative work is bounded by the material released to date."""
        t = np.arange(1, HORIZON + 1)
        released = (
            float(self.stock / self.rate)
            + t * float(self.base / self.rate)
            + np.maximum(0, t - self.delay) * float(self.extra / self.rate)
        )
        fit = linprog(
            -np.ones(HORIZON), A_ub=np.tri(HORIZON), b_ub=released, bounds=(0, 1), method="highs"
        )
        exact = float(self.missed() / self.rate)
        if (
            not fit.success
            or abs(HORIZON + fit.fun - exact) > 1e-6
            or (np.cumsum(fit.x) - released).max() > 1e-6
        ):
            raise ArithmeticError("Check schedule, solver or units")
        return round(exact, 6)


def physical():
    src = json.loads(MANIFEST.read_text(), parse_float=Q)["files"]
    panel = src["solar.pdf"]["facts"]
    annual = results()
    pv = annual["solar"]
    solar = Schedule(
        pv["order_gw"] / HORIZON, pv["incumbent_gw"] / HORIZON, Q(0), Q(panel["stock_kw"], 10**6), 0
    )
    priority = pv["by_wafer_basis"]["output"]["available_gw"] / HORIZON - solar.base
    battery = annual["battery"]
    rate = src["pan.htm"]["facts"]["million"]
    amount = src["aam.pdf"]["facts"]["forms_klb"] * TONNES_PER_KLB
    spare = amount / (181 * battery["graphite_g_per_cell"])
    nv = Schedule(rate, Q(0), spare / 2, rate * 30, 90)
    out = {
        "solar": solar,
        "solar_additional_stock": replace(solar, stock=solar.stock + pv["q1_unexplained_gw"]),
        "battery": nv,
    }
    for delay in (40, 41, 90, 126):
        out[f"solar_priority_{delay}"] = replace(solar, extra=priority, delay=delay)
    out["battery_fast"] = replace(nv, extra=spare, delay=30)
    out["battery_one_day_late"] = replace(nv, extra=spare, delay=31)
    if (
        solar.missed() != pv["by_wafer_basis"]["output"]["pro_rata_loss_gw"]
        or nv.missed() != battery["loss_million_by_usable_pct"]["50"]["90"]
    ):
        raise ArithmeticError("Physical rates changed")
    return out


def direct(net, records, buyer, source):
    """A China-specific variant needed for fraction p of daily slots. Spend only
    this variant's initial buffer and prior departures. No substitute deliveries."""
    u, c = net.areas.index("US"), net.areas.index("CN")
    z = net.z[:, GOODS.index(source), u, GOODS.index(buyer)]
    share = Q(int(round(1000 * z[c])), int(round(1000 * z.sum())))
    cover = exact_days(records[buyer])
    return Schedule(Q(1), 1 - share, Q(0), share * (REFERENCE.transit + cover), 0)


def certificates(net, records, abr):
    cases = physical()
    for key, buyer, source in [("vehicles", "C29", "C26"), ("petroleum", "C19", "C27")]:
        cases[key] = direct(net, records, buyer, source)
    # 2018 responding-firm output and each of the two readings of other supply.
    rate = abr["benchmark_2018_short_t"] * SHORT_TON / 365
    for name, row in abr["historical_test"].items():
        cases["abrasive_" + name] = Schedule(rate, Q(row["other_t_year"], 365), Q(0), 30 * rate, 0)
    # A compact, solver-independent representation for Lean. Units are GW,
    # millions of cells, equivalent full-output days or tonnes, respectively.
    checked = {name: line.solve() for name, line in cases.items()}
    return {"rows": {name: line.ticks() for name, line in cases.items()}, "days_lost": checked}


def thresholds():
    """Evaluate both current physical examples on common stock and delivery clocks.
    For solar, the offer upgrades a proportional allocation to full priority.
    For the cell plant it awards half the non-China flow. Neither is a prior."""
    src = physical()
    out = {}
    for name, base, offer in [
        ("solar", src["solar"], src["solar_priority_40"].extra),
        ("battery", src["battery"], src["battery"].extra),
    ]:

        def missed_pct(dispatched):
            return round(float(100 * dispatched.missed() / (HORIZON * dispatched.rate)), 4)

        out[name] = {
            str(days): [
                missed_pct(replace(base, stock=base.rate * days, extra=offer, delay=d))
                for d in (0, 30, 60, 90, 126, 180)
            ]
            for days in (0, 15, 30, 60, 90, 120)
        }
    return {"delay_days": [0, 30, 60, 90, 126, 180], "missed_pct": out}
