"""A finite, conserved stress test on FIGARO industry pairs. See stop180.md."""

from dataclasses import dataclass

import numpy as np
from stop180_inputs import GOODS, HORIZON


def ratio(a, b):
    return np.divide(a, b, out=np.zeros(np.broadcast_shapes(np.shape(a), np.shape(b))), where=b > 0)


@dataclass(frozen=True)
class Case:
    # All durations in days. Demand and scheduled quantities stay at baseline.
    scope: str = "world"
    step: int = 15
    transit: int = 15
    cover: float = 1
    foreign_cover: float = 1
    policy: str = "proportional"
    match: str = "lines"
    qualification: int = 60
    replace: float = 0
    divert: float = 0.1
    critical: str = "rated"
    threshold: float = 0

    def __post_init__(self):
        if (
            self.scope not in ("world", "us_only", "direct", "none")
            or self.policy not in ("proportional", "home", "factories")
            or self.match not in ("pool", "lines", "independent", "disjoint")
            or self.critical not in ("rated", "extended", "all")
            or not 0 <= self.threshold <= 1
            or not 0 <= self.cover <= 10
            or not 0 <= self.foreign_cover <= 10
            or not 0 <= self.replace <= 1
            or not 0 <= self.divert <= 1
            or not 0 <= self.transit <= HORIZON
            or not 0 <= self.qualification <= HORIZON
            or self.step <= 0
            or HORIZON % self.step
            or self.transit % self.step
            or self.qualification % self.step
        ):
            raise ValueError("Invalid policy, duration or fraction")


def ration(x, orders, home, final, policy):
    """Fill outstanding production orders. Return domestic, foreign and residual final flows.

    A supplier can only reassign its own output. All final orders and orders outside
    modeled industries still claim their shares. Production, home and final overlap.
    """
    total = x * orders
    if policy == "proportional":
        local = foreign = x
        left = final * x
    elif policy == "home":
        local = np.minimum(1, ratio(total, home))
        foreign = np.minimum(1, ratio(np.maximum(0, total - home), orders - home))
        # Home and export final customers remain separate under home priority.
        left = None
    elif policy == "factories":
        local = foreign = np.minimum(1, ratio(total, orders - final))
        left = np.maximum(0, total - (orders - final))
    else:
        raise ValueError("Unknown priority")
    return local, foreign, left


class Production:
    """Each row represents one critical supplier class and a using industry.
    Columns on the stock ledger are buyer areas. Route matrices also keep origin.
    """

    def __init__(self, net, ratings, us_days, foreign_days, case, *, china_units=None):
        self.case = case
        self.c, self.n = net.c, len(GOODS)
        c, n = self.c, self.n
        self.us, self.cn = net.areas.index("US"), net.areas.index("CN")
        if net.sectors[:n] != GOODS or len(us_days) != n:
            raise ValueError("Check area, industry or coverage mappings")
        stock = np.broadcast_to(np.array(foreign_days, dtype=float)[:, None], (n, c)).copy()
        stock *= case.foreign_cover
        stock[:, self.us] = np.array(us_days) * case.cover
        if not np.isfinite(stock).all() or stock.min() < 0:
            raise ValueError("Invalid opening stock")
        self.days = stock
        self.orders = net.output[:, :n].T.copy()
        self.final = net.final[:, :n].sum(axis=(2, 3)).T
        self.local_final = net.final[np.arange(c), :n, np.arange(c)].sum(axis=2).T
        self.local = net.trade[np.arange(c), :n, np.arange(c)].T

        ratings = np.asarray(ratings)
        cutoff = {"rated": 1, "extended": 0.5, "all": -1}[case.critical]
        if ratings.shape != (n, n):
            raise ValueError("Missing ratings")
        i, j = np.nonzero(ratings >= cutoff)
        self.i, self.j = i, j
        # z axes are source, product, buyer area, using industry.
        routes = net.z[:, i, :, j].copy()
        self.need = routes.sum(axis=1)
        active = (self.need > 0) & (self.need >= case.threshold * self.orders[j])
        active[:, self.cn] = False  # the experiment fixes Chinese demand, isolates outbound goods
        if not np.any(active[:, self.us]):
            raise ValueError("No live US constraints")
        self.active = active
        if china_units is not None:
            factors = np.asarray(china_units)
            if factors.shape != (n,) or not np.isfinite(factors).all() or factors.min() <= 0:
                raise ValueError("Invalid unit conversion")
            routes[:, self.cn, self.us] *= factors[i]
        cn = routes[:, self.cn, :].copy()
        routes[:, self.cn, :] = 0
        other = routes.sum(axis=1)
        self.scale = other + cn
        self.share = ratio(cn, self.scale)
        self.block = np.ones(c, dtype=bool)
        self.block[self.cn] = False
        if case.scope != "world":
            self.block[:] = False
            self.block[self.us] = case.scope != "none"

        # Qualified offers are requested from known suppliers in proportion to their
        # existing sales to this user. A supplier must give up final sales to accept.
        self.request = ratio(cn * self.block * active * case.replace, other)
        self.incumbents = routes
        self.local_routes = routes[:, np.arange(c), np.arange(c)]
        if case.replace:
            requests = routes @ self.request[..., None]
            self.book = np.zeros_like(self.orders)
            self.home_book = np.zeros_like(self.orders)
            np.add.at(self.book, i, requests[:, :, 0])
            np.add.at(self.home_book, i, self.local_routes * self.request)
            self.export_book = np.maximum(0, self.book - self.home_book)

    def receipts(self, local, foreign):
        """An independently rationed fraction for each supplying area and class."""
        i = self.i
        base = (foreign[i, None, :] @ self.incumbents)[:, 0, :]
        return base + self.local_routes * (local[i] - foreign[i])

    def supply(self, x, start):
        case = self.case
        if case.scope == "direct":
            x = np.ones_like(x)
        loc, away, left = ration(x, self.orders, self.local, self.final, case.policy)
        other = self.receipts(loc, away)
        cn = self.share if start < case.transit else self.share * (~self.block)
        substitute = np.zeros_like(self.share)
        if case.replace and start >= max(case.qualification, case.transit):
            if left is None:
                to_home = self.local_final * loc * case.divert
                to_export = (self.final - self.local_final) * away * case.divert
                local = np.minimum(1, ratio(to_home, self.home_book))
                foreign = np.minimum(1, ratio(to_export, self.export_book))
                spent = self.home_book * local + self.export_book * foreign
                limit = to_home + to_export
            else:
                limit = left * case.divert
                local = foreign = np.minimum(1, ratio(limit, self.book))
                spent = self.book * local
            moved = self.request * self.receipts(local, foreign)
            if (
                np.max(spent - limit) > 1e-6
                or not np.isclose(moved.sum(), spent.sum(), rtol=1e-10, atol=1e-6)
                or np.max(moved - case.replace * self.share * self.scale) > 1e-6
            ):
                raise ArithmeticError("Diverted an unavailable or unqualified unit")
            substitute = ratio(moved, self.scale)
        return cn + substitute, ratio(other, self.scale), substitute

    def run(self, *, trace=False, opening=None):
        case = self.case
        if trace and case.match not in ("lines", "pool"):
            raise ValueError("Binding attribution requires aligned misses")
        step = case.step
        days = self.days[self.j]
        # A local diagnostic only. Keep all other pairs at the baseline cover.
        for (source, buyer), extra in (opening or {}).items():
            row = (self.i == GOODS.index(source)) & (self.j == GOODS.index(buyer))
            if row.sum() != 1 or not self.active[row, self.us].item():
                raise ValueError("No such active US input")
            days[row, self.us] += extra
        if days.min() < 0 or not np.isfinite(days).all():
            raise ValueError("Invalid pair-specific stock")
        cn_stock = days * self.share
        other_stock = days * (1 - self.share)
        x = np.ones((self.n, self.c))
        path = []
        bind = np.zeros((self.n, self.n))
        additional = np.zeros_like(cn_stock)
        for start in range(0, HORIZON, step):
            cn, other, shift = self.supply(x, start)
            additional += step * shift
            cn_stock += cn * step
            other_stock += other * step
            x, cn_stock, other_stock, missing = batch(
                cn_stock, other_stock, self.share, self.j, self.active, step, case.match, self.n
            )
            if trace:
                record_binds(bind, self.i, self.j, missing[:, self.us], x[:, self.us], step)
            path.append(x[:, self.us])
        if min(cn_stock.min(), other_stock.min()) < -1e-7:
            raise ArithmeticError("Negative final stocks")
        return np.array(path), bind, additional[:, self.us]


def batch(china, other, share, buyers, active, step, match, n):
    """Serve one normal batch at most and bank unconsumed stocks.

    China-qualified supplies can also come from approved replacements. With separate
    variants only a fraction 'share' of normal lines can draw from this bin. Other
    suppliers cannot cover these lines automatically. Pooling relaxes both caps.
    """
    if match == "pool":
        a, b = china, other
    else:
        a = np.minimum(china, step * share)
        b = np.minimum(other, step * (1 - share))
    available = np.minimum(step, a + b)
    missing = np.where(active, np.clip(1 - available / step, 0, 1), 0)
    x = np.ones((n, share.shape[1]))
    if match == "independent":
        np.multiply.at(x, buyers, 1 - missing)
    elif match == "disjoint":
        np.subtract.at(x, buyers, missing)
        x = np.maximum(0, x)
    elif match in ("lines", "pool"):
        np.minimum.at(x, buyers, 1 - missing)
    else:
        raise ValueError("Unknown variant overlap")
    used = np.where(active, step * x[buyers], 0)
    # Proportional depletion of available variants on nonbinding inputs.
    use_a = ratio(a, a + b) * used
    use_b = used - use_a
    if (use_a - a).max() > 1e-7 or (use_b - b).max() > 1e-7:
        raise ArithmeticError("Production without inputs")
    return x, np.maximum(0, china - use_a), np.maximum(0, other - use_b), missing


def record_binds(bind, i, j, missing, x, step):
    """Split ties. For aligned losses only, the recorded contributions sum to lost days."""
    hit = (missing > 1e-10) & (abs(1 - x[j] - missing) < 1e-10)
    count = np.bincount(j[hit], minlength=len(x))
    np.add.at(bind, (j[hit], i[hit]), step * missing[hit] / count[j[hit]])
