"""Post-score sensitivity of the frozen forecasts to common blending and label errors.

All comparisons and directional bounds use integer ticks. No scoring in the fit.
"""

from fractions import Fraction as F

from risk_rules import BLOCKS, PRECISION, TEST

D = 10**PRECISION
SCALE = 10**12
STEP = 10**6  # test a blend of 1 / STEP after editing labels
ADDITIONS = ("pressure", "prices", "physical", "usa")
RIVALS = (*ADDITIONS, "history")


def box(n, d):
    """Enclose SCALE * n/d exactly, even when n is negative."""
    if d <= 0:
        raise ValueError("Expected positive denominator")
    return SCALE * n // d, -((-SCALE * n) // d)


def pair(p, q):
    if not (0 < p < D and 0 < q < D):
        raise ValueError("Need interior ticks")
    # p and q are probabilities on the observed class. A label flip complements both.
    return box(q - p, p), box(p - q, D - p), F((p - q) * D, p * (D - p))


def flips(pairs):
    # Sorting the exact difference of the two slopes gives the worst k replacements.
    rows = sorted([(*pair(p, q), p, q) for p, q in pairs], key=lambda r: r[2], reverse=True)
    lo = sum(t[0][0] for t in rows)
    hi = sum(t[0][1] for t in rows)
    if hi >= 0:
        raise ValueError("This model already admits a nonnegative slope")
    bounds = [lo, hi]
    for count, (before, after, damage, _, _) in enumerate(rows, 1):
        if damage <= 0:
            break
        safe = hi
        lo += after[0] - before[0]
        hi += after[1] - before[1]
        if hi < 0:
            continue
        if lo <= 0:
            raise ValueError("Insufficient precision")
        # Construct an actual mixture. This lower bound on the log score uses
        # 1 - p/m for each row, with m = p + (q-p)/STEP after label edits.
        lower = 0
        for i, (_, _, _, p, q) in enumerate(rows):
            if i < count:
                p, q = D - p, D - q
            lower += box(q - p, STEP * p + q - p)[0]
        if lower <= 0:
            raise ValueError("No strict improvement certified for this step")
        return {
            "log": bounds,
            "minimum_changes": count,
            "upper_one_fewer": safe,
            "lower_slope": lo,
            "lower_log": lower,
        }
    raise ValueError("No sign change")


def aggregate(rows):
    if not rows:
        raise ValueError("Empty blend comparison")
    base = [r["context"] for r in rows]
    h = [r["history"] - p for r, p in zip(rows, base, strict=True)]

    def dot(a, b):
        return sum(u * v for u, v in zip(a, b, strict=True))

    residual = [D - p for p in base]
    out = {}
    for name in RIVALS:
        pairs = [(p, r[name]) for r, p in zip(rows, base, strict=True)]
        delta = [q - p for p, q in pairs]
        out[name] = {
            "moments": [dot(residual, delta), dot(h, delta)],
            **flips(pairs),
        }
    region = {}
    for label in BLOCKS:
        subset = [r for r in rows if r["region"] == label]
        if not subset:
            raise ValueError("Empty region")
        signs = {}
        for name in RIVALS:
            vals = [pair(r["context"], r[name])[0] for r in subset]
            signs[name] = [sum(a for a, b in vals), sum(b for a, b in vals)]
        region[label] = {"n": len(subset), "log": signs}
    return {"models": out, "n": len(rows), "region": region}


def harvest(panel, predictions):
    rows = []
    for k in sorted(panel.values):
        if k[2] not in TEST:
            continue
        row = {"region": k[3]}
        yes = (k[1], k[2]) in panel.events["main"]
        for m in ("context", *RIVALS):
            p = predictions["time_region", "main", m, k]
            tick = round(p * D)
            if p != tick / D:
                raise ValueError("Unsealed forecast precision")
            row[m] = tick if yes else D - tick
        rows.append(row)
    return aggregate(rows)


def bounds(data):
    """Check the aggregate certificates and derive the hindsight optima."""
    n, models = data["n"], data["models"]
    if n < 1 or set(models) != set(RIVALS):
        raise ValueError("Wrong comparison")
    a, b = models["history"]["moments"]
    if not 0 < a < b:
        raise ValueError("Brier optimum must be interior in this application")
    certs = {"history": [n, D, SCALE, STEP, a, b]}
    log, square = {}, {}
    for name in RIVALS:
        info = models[name]
        lo, hi = info["log"]
        k = info["minimum_changes"]
        lower, safe = info["lower_log"], info["upper_one_fewer"]
        if not (
            lo <= hi < 0
            and hi - lo <= n
            and 1 <= k <= n
            and safe < 0 < info["lower_slope"]
            and lower > 0
        ):
            raise ValueError("Log mixture or label-change certificate failed")
        vals = [r["log"][name] for r in data["region"].values()]
        if [sum(column) for column in zip(*vals, strict=True)] != [lo, hi]:
            raise ValueError("Inconsistent regional sum")
        # At p* = p + h*a/b, sum((D-p*) h) = a - b*a/b = 0.
        # Thus using q - p in the second factor gives the same slope as q - p*.
        c, d = info["moments"]
        z = a * d - b * c
        if (name == "history" and z) or (name != "history" and z <= 0):
            raise ValueError("Brier mixture certificate failed")
        log[name] = round(hi / (SCALE * n), 11)
        square[name] = round(-2 * z / (n * D**2 * b), 11)
        certs[name + "_log"] = [-hi, k, -safe, lower]
        if name != "history":
            if c >= 0:
                raise ValueError("This comparison expects a negative context slope")
            certs[name + "_brier"] = [-c, int(d < 0), abs(d), z]
    region = {}
    for key, g in data["region"].items():
        bands = list(g["log"].values())
        if any(u <= 0 <= v for u, v in bands):
            raise ValueError("Indeterminate regional slope")
        region[key] = [m for m in RIVALS if g["log"][m][0] > 0]
    if sum(r["n"] for r in data["region"].values()) != n:
        raise ValueError("Bad regional counts")
    return {
        "log_upper_means": log,
        "regional_positive_slopes": region,
        "brier_history_weight": round(a / b, 11),
        "brier_improvement": round(a**2 / (n * D**2 * b), 11),
        "brier_slopes": square,
        "certificates": certs,
    }
