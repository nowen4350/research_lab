"""Dated risk sets. Only prior request and objection information enters X."""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from itertools import groupby
from math import log, log1p

from objection_archive import SELLERS
from objection_inputs import NEW_TEST, OLD_TEST, Request, mark_dates

NAMES = {"old": "any", "current": "current", "portal": "any"}
LAG = 45


@dataclass(frozen=True, slots=True)
class Event:
    req: Request
    enter: date
    # One availability date per seller and one for any other objector
    seen: tuple


def dates(req, obs, target, portal):
    """First ascertainable link per name. Never infer date from dossier number."""
    first = [date.max] * 4
    for claim in obs:
        if target == "current" and claim.current != "YES":
            continue
        i = SELLERS.index(claim.seller) if claim.seller in SELLERS else 3
        if portal:
            valid = [d for d in mark_dates(claim.stamp) if d >= req.day]
            if not valid:
                raise ValueError("Objection date not interpretable")
            day = max(valid)
        else:
            day = req.day + timedelta(days=30)
        first[i] = min(first[i], day)
    return tuple(first)


def answer(day_marks, cutoff):
    return tuple(int(d <= cutoff) for d in day_marks[:3])


def window(name):
    portal = name == "portal"
    lo, hi = NEW_TEST if portal else OLD_TEST
    year = lo.year - 1
    return date(year, 8 if portal else 7, 1), date(year, 10, 31), lo, hi


def keys(req):
    return (
        req.code[:4],
        req.code[:6],
        req.code,
        req.buyer,
        (req.buyer, req.code),
        req.product,
        (req.code, req.origins[:1]),
    )


def prepare(book, name):
    start, end, lo, hi = window(name)
    training, future, history = [], [], []
    target = NAMES[name]
    for req in sorted(book.requests.values(), key=lambda r: (r.day, r.doc)):
        if lo <= req.day <= hi:
            if req.doc in book.claims or req.doc in book.flags:
                raise ValueError("Held marks present at forecast")
            future.append(req)
        if req.day > end:
            continue
        marks = dates(req, book.claims.get(req.doc, ()), target, name == "portal")
        ev = Event(req, req.day + timedelta(days=LAG), marks)
        history.append(ev)
        if req.day >= start:
            training.append((req, answer(marks, lo - timedelta(days=1))))
    if not training or not future:
        raise ValueError("No transfer sample")
    return training, future, history


@dataclass
class Prior:
    """Accumulate only matured risk sets, then marks as they become observable."""

    counts: dict = field(default_factory=lambda: defaultdict(lambda: [0, 0, 0, 0, 0]))
    active: dict = field(default_factory=dict)
    timeline: list = field(default_factory=list)
    pos: int = 0

    def schedule(self, history):
        for i, event in enumerate(history):
            self.timeline.append((event.enter, i, -1, event.req))
            for k, d in enumerate(event.seen):
                if d < date.max:
                    when = max(event.enter, d + timedelta(days=1))
                    self.timeline.append((when, i, k, event.req))
        self.timeline.sort(key=lambda x: x[:3])

    def advance(self, t):
        while self.pos < len(self.timeline) and self.timeline[self.pos][0] <= t:
            _, i, k, req = self.timeline[self.pos]
            self.pos += 1
            for j, value in enumerate(keys(req)):
                self.counts[j, value][k + 1] += 1
            if 0 <= k < 3:
                if i not in self.active:
                    self.active[i] = req, []
                self.active[i][1].append(k)

    def load(self, t):
        """All, equal shares, and maximal remaining call per buyer and code, in Mt."""
        whole = [0.0] * 3
        shares = [0.0] * 3
        maxima = [defaultdict(float) for _ in range(3)]
        for req, responding in self.active.values():
            age = (t - req.day).days
            if age >= 365:
                continue
            amount = req.tonnes / 1e6 * (1 - age / 365)
            pair = (req.buyer, req.code)
            for j in responding:
                whole[j] += amount
                shares[j] += amount / len(responding)
                maxima[j][pair] = max(maxima[j][pair], amount)
        return list(zip(whole, shares, [sum(m.values()) for m in maxima], strict=True))


def covariates(req, prior):
    """All records get the same three opportunities, even for an unseen code."""
    size = log1p(req.tonnes)
    basic = [
        size,
        size * size,
        float(req.kg is None),
        req.unavailable if req.unavailable is not None else 0.5,
        float(req.unavailable is None),
        float(req.unavailable == 1),
        float(req.china),
        float(req.sole_china),
        len(set(req.origins)),
        float(req.code[:2] == "72"),
        float(not req.code),
    ]
    counts = [prior.counts[j, value] for j, value in enumerate(keys(req))]
    features, rates = [], []
    for j in range(3):
        x = list(basic)
        for n, a, b, c, other in counts:
            own = (a, b, c)[j]
            rivals = a + b + c - own
            x += [
                log1p(n),
                log1p(own),
                log1p(rivals),
                log1p(other),
                float(own > 0),
                float(rivals > 0),
                log((own + 0.5) / (n - own + 4.5)),
                (own + 0.25) / (n + 5),
                (rivals + 0.5) / (2 * n + 5),
                (other + 0.5) / (n + 5),
            ]
        rate = 0.02
        for bucket in counts[:3]:
            rate = (bucket[j + 1] + 15 * rate) / (bucket[0] + 15)
        rates.append(rate)
        features.append(x)
    return features, rates, len(basic), counts[2][0]


def panel(book, name):
    """Yield chronological, label-safe features and training outcomes only."""
    training, future, history = prepare(book, name)
    labels = dict((req.doc, y) for req, y in training)
    inputs = [r for r, _ in training] + future
    prior = Prior()
    prior.schedule(history)
    freeze = window(name)[2]
    for t, rs in groupby(inputs, key=lambda r: r.day):
        prior.advance(min(t, freeze))
        loads = prior.load(t)
        for r in rs:
            features, rates, basic, count = covariates(r, prior)
            exposures = [[past + r.tonnes / 1e6 for past in row] for row in loads]
            yield r, labels.get(r.doc), features, rates, basic, count, exposures
