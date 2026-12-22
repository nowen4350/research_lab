"""Scenario accounting for shared copper and the demand for cheaper software."""

import json
from fractions import Fraction as F

# kg copper, full-load and no-load losses in watts. Eco-sheet, tables 1 and 2.
DESIGNS = {"AA": (85, 1750, 320), "CC": (115, 1475, 210), "amorphous": (155, 1475, 60)}


def copper(lead, substitute=False, opening=230, shock=True):
    """Two weekly CC orders, three build slots. One replacement for withheld deliveries."""
    if lead < 0 or opening < 0:
        raise ValueError("Negative lead or stock")
    stock = opening
    shipped = used = substitutes = backlog = received = 0
    history = []
    for week in range(12):
        stock_in = 0 if shock and week < 3 else 230
        if shock and week == lead:
            stock_in += 690
        stock += stock_in
        received += stock_in
        backlog += 2
        # If prequalified, prefer lighter AA during the outage only.
        design = "AA" if shock and substitute and week < lead and week < 3 else "CC"
        kg = DESIGNS[design][0]
        units = min(3, backlog, stock // kg)
        stock -= units * kg
        used += units * kg
        backlog -= units
        shipped += units
        if design == "AA":
            substitutes += units
        if stock < 0 or stock + used != opening + received or shipped + backlog != 2 * (week + 1):
            raise ValueError("Unbalanced ledger")
        history.append(
            dict(
                week=week + 1,
                receipts=stock_in,
                kg=stock,
                built=units,
                backlog=backlog,
                design=design,
            )
        )
    return history, dict(
        stock=stock,
        backlog=backlog,
        late_unit_weeks=sum(x["backlog"] for x in history),
        peak=max(x["backlog"] for x in history),
        substitutes=substitutes,
    )


def loss_kwh(design, load=F(1, 4)):
    _, full, idle = DESIGNS[design]
    return (idle + full * load**2) * 8760 / 1000


def software(coding, review, elasticity, pass_through=F(1), budget=2500):
    """One reviewer unit costs one. Demand is continuous, fixed product mix."""
    cost = 40 + coding + review
    price = 100 + pass_through * (cost - 100)
    demand = 100 * (F(100) / price) ** elasticity
    filled = min(demand, F(budget, review))
    return dict(
        cost=cost,
        price=price,
        demand=demand,
        filled=filled,
        unfilled=demand - filled,
        spending=filled * price,
        margin=filled * (price - cost),
    )


def run():
    return {
        "copper": {
            f"{lead}/{sub}/{opening}": copper(lead, sub, opening)[1]
            for lead in (1, 3, 6, 13)
            for sub in (False, True)
            for opening in (0, 230, 460)
        },
        "annual_loss_kwh": {d: float(loss_kwh(d)) for d in DESIGNS},
        "software": {
            f"{code}/{review}/{e}/{share}": {
                k: round(float(v), 3) for k, v in software(code, review, e, share).items()
            }
            for code in (40, 0)
            for review in (10, 20, 25, 30)
            for e in (0, 1, 2)
            for share in (F(1, 2), F(1))
        },
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
