"""Score the two locked comparisons. Loss bounds concern missing outcomes only."""

from math import ceil, floor

import firm_plan as plan
import pooled_firms as pool


def bounds(a, b, cap, power):
    """Sharp min and max of loss(a,y) minus loss(b,y) for y in [0,cap]."""
    if power not in (1, 2) or min(a, b) < 0 or max(a, b) > cap:
        raise ValueError("Unsupported loss or range")
    ends = [abs(a - y) ** power - abs(b - y) ** power for y in (0, cap)]
    return min(ends), max(ends)


def primary(cells, h):
    terms = []
    misses = []
    for i, k, n, _, u, f, mid in plan.forecasts(cells, h):
        y = cells[i, k, 7][n + h]
        if y is None:
            misses.append((u, f, mid))
        else:
            terms.append((u, f, mid, 2 * y))
    totals = [sum(t) for t in zip(*terms, strict=True)]
    errors = [sum(abs(r[j] - r[3]) for r in terms) for j in range(3)]
    extra = sum(f for _, f, _ in misses)
    radius = sum(bounds(u, f, 20000, 1)[1] for u, f, _ in misses)
    return dict(
        n=len(terms),
        missing=len(misses),
        sums=totals,
        absolute=errors,
        intention_missing=extra,
        radius=radius,
    )


def endpoint(t, e, i, start):
    block = range(start, start + 6)
    a, g = (t[i, s, 7] for s in "AG")
    ok = [n for n in block if a[n] is not None and g[n] is not None]
    small, big = (sum(x[n] for n in ok) for x in (a, g))
    lo = sum((g[n] or 0) - (a[n] if a[n] is not None else 10000) for n in block)
    hi = sum((g[n] if g[n] is not None else 10000) - (a[n] or 0) for n in block)
    se = [e[i, s, 7][n] for n in ok for s in "AG"]
    return [len(ok), small, big, lo, hi, sum(se) if None not in se else None]


def gaps(t, e):
    pairs = {i: [endpoint(t, e, i, 0), endpoint(t, e, i, 18)] for i in plan.sectors(t)}
    valid = [(u, v) for u, v in pairs.values() if min(u[0], v[0]) >= 4]
    return dict(
        coverage=[len(pairs), len(valid)],
        narrow=sum((u[2] - u[1]) * v[0] > (v[2] - v[1]) * u[0] for u, v in valid),
        force_narrow=sum(u[3] > v[4] for u, v in valid),
        allow_narrow=sum(u[4] > v[3] for u, v in valid),
        manufacturing=pairs["31"],
    )


def observations(t, e, std=400):
    return [(i, k, n, se, v, t[i, k, 7][n + 13]) for i, k, n, se, v in pool.predict(t, e, std)]


def losses(rows, power):
    if not rows:
        raise ValueError("Empty score")
    n = len(rows)
    return [
        sum(abs(v[j] - y) ** power for *_, v, y in rows) / (n * 100**power)
        for j in range(len(pool.NAMES))
    ]


def six(x):
    """Point results rounded once to millionths."""
    return round(x * 10**6)


def pool_score(rows):
    seen = [r for r in rows if r[-1] is not None]
    missing = [r[-2] for r in rows if r[-1] is None]
    err = losses(seen, 2)
    bands = []
    for j in (1, 3, 5):
        diff = (err[4] - err[j]) * len(seen) * 10000
        lo = hi = diff
        for v in missing:
            a, b = bounds(v[4], v[j], 10000, 2)
            lo += a
            hi += b
        # Outward rounding after summing exact fractions.
        bands.append([floor(lo * 100 / len(rows)), ceil(hi * 100 / len(rows))])
    return {
        "n": len(seen),
        "missing": len(missing),
        "mae": list(map(six, losses(seen, 1))),
        "mse": list(map(six, err)),
        "delta": bands,
    }


def sensitivity(t, e):
    rows = observations(t, e)

    def scores(r):
        return [six(x) for x in losses([x for x in r if x[-1] is not None], 2)]

    def drops(k):
        values = sorted({r[k] for r in rows})
        counts = [0] * 3
        for a in values:
            mse = scores([r for r in rows if r[k] != a])
            for j, ref in enumerate((1, 3, 5)):
                counts[j] += int(mse[4] < mse[ref])
        return [len(values), *counts]

    return {
        "columns": list(pool.NAMES),
        "overall": pool_score(rows),
        "noisy": pool_score([r for r in rows if r[3] >= 500]),
        "drop_sector": drops(0),
        "drop_wave": drops(2),
        "mse_std": {str(x): scores(observations(t, e, x * 100))[4:] for x in (1, 2, 4, 8, 16)},
    }
