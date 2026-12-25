"""Capacity choice before economic pressure. The weights are hypothetical."""

from dataclasses import dataclass, replace
from itertools import product

from research.leverage.games import dispute


@dataclass(frozen=True)
class Pressure:
    loss: int = 7
    benefit: int = 5
    resolve: int = 4
    sunk: int = 1
    entry: int = 3
    backing: int = 0
    concession: int = 6
    keep_after_concession: int = -1

    def play(self):
        result = dispute(
            self.resolve,
            self.sunk,
            self.loss,
            self.entry,
            self.backing,
            self.concession,
            self.benefit,
            self.keep_after_concession,
        )
        return {
            "initiated": result["starts"],
            "continued": result["continued"],
            "held": result["backing"],
            "receiver": self.resolve * result["backing"] - result["realized_loss"],
        }


def funding(base, built, cost, premium, hits, total, price=1):
    """Fees and utilities in this output are multiplied by the number of states."""
    if not total > 0 or not 0 <= hits <= total or price < 0:
        raise ValueError("Bad weights or price")
    need = max(0, total * cost - hits * premium * built["continued"])
    gain = hits * (built["receiver"] - base["receiver"])
    fee = need if gain > price * need else 0
    return {
        "hits": hits,
        "total": total,
        "cost": cost,
        "premium": premium,
        "price": price,
        "minimum": need,
        "gain": gain,
        "fee": fee,
        "build": fee >= need,
        "net_gain": gain - price * fee if fee >= need else 0,
    }


def enumerate_fees(base, built, cost, premium, hits, total, price):
    """Compare all offers through one unit beyond the supplier's entire cost."""

    def payoff(fee):
        earnings = fee + hits * premium * built["continued"] - total * cost
        enter = max((True, False), key=lambda b: earnings * b)
        buyer = hits * ((built if enter else base)["receiver"] - base["receiver"])
        return buyer - price * fee * enter, enter

    options = [(payoff(f), f) for f in range(max(total * cost, 0) + 2)]
    (score, enter), fee = max(options, key=lambda x: x[0][0])
    return score, enter, fee


def grid():
    games = set()
    n = 0
    for d, v, r, k, s in product((2, 6), (-1, 0, 2), (0, 4, 7), (0, 3, 6), (0, 1)):
        p = Pressure(concession=d, keep_after_concession=v, resolve=r, entry=k, sunk=s)
        for loss, benefit in product((1, 3, 4, 7), (-1, 0, 2, 3, 4, 5)):
            q = replace(p, loss=loss, benefit=benefit)
            a, b = p.play(), q.play()
            for w, y in ((p, a), (q, b)):
                retreats = w.benefit > 0 >= v and w.loss > r
                entry = (d if retreats else max(0, w.benefit)) > k
                persists = entry and not retreats and w.benefit > 0
                if (entry, not (entry and retreats), persists) != (
                    y["initiated"],
                    y["held"],
                    y["continued"],
                ):
                    raise AssertionError("Dispute cutoff")
            games.add((a["receiver"], b["receiver"], b["continued"]))
            n += 1

    tests = 0
    for (a, b, c), cost, premium, hits, price in product(
        sorted(games), (-1, 0, 1, 3, 6), (0, 2, 4, 8), range(5), (1, 2)
    ):
        args = ({"receiver": a}, {"receiver": b, "continued": c}, cost, premium, hits, 4, price)
        result = funding(*args)
        if enumerate_fees(*args) != (result["net_gain"], result["build"], result["fee"]):
            raise AssertionError("Capacity decision")
        tests += 1
    return {"game_pairs": n, "different_funding_inputs": len(games), "fee_comparisons": tests}


def run():
    p = Pressure()
    small = replace(p, loss=3, benefit=4)
    large = replace(p, loss=1, benefit=2)
    weaker = replace(p, concession=2)
    a, b, c, d, e = [w.play() for w in (p, small, large, weaker, replace(small, concession=2))]
    return {
        "checks": grid(),
        "stress_continuations": {
            "base": a,
            "partial": b,
            "strong": c,
            "less_valuable_concession": {"base": d, "partial": e},
        },
        "funding_times_total": {
            "partial": [funding(a, b, 3, 4, h, 20) for h in (0, 10, 12, 13, 15, 20)],
            "strong": [funding(a, c, 3, 4, h, 20) for h in (0, 10, 12, 13, 15, 20)],
            "expensive": funding(a, c, 6, 8, 1, 1),
            "unsolicited": funding(d, e, 3, 4, 1, 1),
        },
    }
