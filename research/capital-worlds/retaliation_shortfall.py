"""Within-product mass accounting with alternative predetermined and realized bill weights."""

from decimal import Decimal

from retaliation_data import CN
from retaliation_observations import outcome, totals
from retaliation_score import join, mean, menu


def price_screen(data, k, dates, observations):
    prices = []
    for year, (value, us, other) in zip(dates, observations, strict=True):
        abroad = data[CN, year, k, 0]["primaryValue"] - value
        if min(value, us, other, abroad) <= 0:
            return False
        prices.append(value / us)
        ratio = (abroad / other) / prices[-1]
        if ratio < Decimal(".5") or ratio > 2:
            return False
    return max(prices) <= 2 * min(prices)


def item(data, k, year, mode):
    dates = (year, year + 1)
    measurement = mode if mode in ("unestimated", "alt", "zero") else "main"
    state = outcome(data, CN, k, [year], [year + 1], measurement)
    if isinstance(state, str):
        return None
    observed = [totals(data, CN, k, [y], measurement, y != year) for y in dates]
    if mode == "price" and not price_screen(data, k, dates, observed):
        return None
    (_, u, a), (_, t, b) = observed
    falling = state["loss"]
    d = u - t if falling else 0
    g = min(d, max(0, b - a))
    return dict(
        loss=falling,
        full=state["full"],
        fall=float(d / u),
        fill=float(g / u),
        partial=float(g / d) if falling else None,
        outside_not_up=bool(falling and b <= a),
    )


def fraction(a, b):
    return round(a / b, 7) if b > 0 else None


def account(items, weights):
    """Allow any screen-out to be a complete loss and to gain either all or none back."""
    known = {k: r for k, r in items.items() if r is not None and k in weights}
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("Missing portfolio value")
    observed = sum(weights[k] for k in known)
    missing = total - observed

    def mass(field):
        return sum(r[field] * weights[k] for k, r in known.items())

    lost = mass("fall")
    fill = mass("fill")
    if not 0 <= fill <= lost <= observed:
        raise ValueError("Ill-ordered shortfalls")
    return {
        "positions": len(weights),
        "eligible": len(known),
        "losses": sum(r["loss"] for r in known.values()),
        "fully_offset": sum(r["full"] for r in known.values()),
        "measured_bill": fraction(observed, total),
        "loss_bill": fraction(mass("loss"), total),
        "full_bill": fraction(mass("full"), total),
        "not_up_given_loss_bill": fraction(mass("outside_not_up"), mass("loss")),
        "fall_index": fraction(lost, total),
        "fill_index": fraction(fill, total),
        "filled_share": fraction(fill, lost),
        "extremes": [fraction(fill, lost + missing), fraction(fill + missing, lost + missing)],
        "unweighted_fill": mean([r["partial"] for r in known.values() if r["loss"]]),
    }


def portfolio(data, keys, weights, year, mode="main"):
    selected = {k: weights[k] for k in sorted(set(keys) & weights.keys()) if weights[k] > 0}
    observations = {k: item(data, k, year, mode) for k in selected}
    result = account(observations, selected)
    if mode == "main":
        for size in (4, 2):
            choices = sorted({k[:size] for k in selected})
            deleted = (
                [
                    account(observations, {k: v for k, v in selected.items() if k[:size] != h})
                    for h in choices
                ]
                if len(choices) > 1
                else []
            )
            valid = [r["filled_share"] for r in deleted if r["filled_share"] is not None]
            result["omit_" + str(size)] = [
                len(choices),
                len(valid),
                min(valid, default=None),
                max(valid, default=None),
            ]
        total = sum(selected.values())
        result["largest_five_share"] = fraction(
            sum(sorted(selected.values(), reverse=True)[:5]), total
        )
        result["effective_positions"] = fraction(total**2, sum(v * v for v in selected.values()))
    return result


def checks(data, records, maps, values):
    positions = [r for r in menu(join(records, maps, "both"), "both") if r["chosen"]]
    keys = {r["hs"] for r in positions}
    whole = {r["hs"] for r in positions if r["all"]}
    dated = {r["hs"]: r["usd"] for r in positions}
    # Scaling by available pre-policy trade does not change the event or the assignment.
    out = {
        mode: portfolio(data, keys, values, 2024, mode)
        for mode in ("main", "alt", "unestimated", "price", "zero")
    }
    out["whole"] = portfolio(data, whole, values, 2024)
    out["dated"] = {str(year): portfolio(data, keys, dated, year) for year in (2023, 2024)}
    common = {k for k in keys if item(data, k, 2023, "main") and item(data, k, 2024, "main")}
    out["dated_same"] = {str(year): portfolio(data, common, dated, year) for year in (2023, 2024)}
    return out
