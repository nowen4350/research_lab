"""Account for net changes by product. Keep loss observations and offset observations distinct."""

from typing import NamedTuple

from trade_signal_data import Market


class Event(NamedTuple):
    loss: bool | None
    fall: int | None
    change: int | None

    def covers(self, numer=1, denom=1):
        if not self.loss or self.change is None:
            return None
        return self.change * denom >= self.fall * numer


def exposed(m: Market | None):
    return bool(m and m.us.kg is not None and m.us.kg >= 10_000 and m.us.usd >= 100_000)


def event(before: Market, after: Market | None, percent=30):
    if before.us.kg is None or before.us.kg <= 0 or not 0 < percent <= 100:
        raise ValueError("No positive starting quantity or invalid threshold")
    change = after.kg - before.kg if after and not (before.gap or after.gap) else None
    if not after or after.us.kg is None:
        return Event(None, None, change)
    fall = before.us.kg - after.us.kg
    return Event(100 * fall >= percent * before.us.kg, fall, change)


def counts(base, end):
    rows = [event(m, end.get(k)) for k, m in base.items() if exposed(m) and not m.gap]
    losses = [r for r in rows if r.loss and r.change is not None]
    if not losses:
        raise ValueError("No complete losses")
    return {
        "menu_present": len(base),
        "exposed": sum(exposed(m) for m in base.values()),
        "eligible": len(rows),
        "observed_us": sum(r.loss is not None for r in rows),
        "losses": sum(r.loss is True for r in rows),
        "weighed_losses": len(losses),
        "outside_up": sum(r.change > 0 for r in losses),
        "half": sum(r.covers(1, 2) for r in losses),
        "full": sum(r.covers() for r in losses),
    }
