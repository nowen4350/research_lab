"""Exactly count whole-family baskets and sample them at fixed chapter sizes."""

import random

from retaliation_baskets import DRAWS, describe, metrics
from retaliation_score import group, join, menu


def counts(sizes, k):
    """Row i counts subsets of the suffix starting at family i, by number of positions."""
    if not sizes or any(i < 1 for i in sizes) or not 0 <= k <= sum(sizes):
        raise ValueError("Invalid family sizes")
    dp = [[0] * (k + 1) for _ in range(len(sizes) + 1)]
    dp[-1][0] = 1
    for i in reversed(range(len(sizes))):
        size = sizes[i]
        for remaining in range(k + 1):
            dp[i][remaining] = dp[i + 1][remaining] + (
                dp[i + 1][remaining - size] if size <= remaining else 0
            )
    return dp


def unrank(dp, sizes, ticket):
    remaining = len(dp[0]) - 1
    if not 0 <= ticket < dp[0][remaining]:
        raise ValueError("Invalid draw")
    basket = []
    for i, n in enumerate(sizes):
        if not remaining:
            break
        without = dp[i + 1][remaining]
        if ticket >= without:
            basket.append(i)
            ticket -= without
            remaining -= n
    if remaining or ticket:
        raise ValueError("Broken quota")
    return basket


def without(full, size):
    """Divide the truncated generating polynomial by 1+x^size."""
    exc = full.copy()
    for t in range(size, len(exc)):
        exc[t] -= exc[t - size]
    return exc[-1]


def simulate(rows, strict, seed, trials=DRAWS):
    import numpy as np

    if trials <= 0:
        raise ValueError("No trials")
    rng = random.Random(seed)
    cols, matrix = metrics(rows, strict)
    if strict:
        cols.extend(("band", "local", "b_risk", "b_full", "b_easy"))
        matrix = np.column_stack(
            (
                matrix,
                np.array(
                    [
                        [
                            r["band_prior"],
                            r["local_full"],
                            r["usd"] * r["loss"],
                            r["usd"] * r["loss"] * r["coverage"],
                            r["usd"] * r["loss"] * r["band_prior"],
                        ]
                        for r in rows
                    ]
                ),
            )
        )
    mask = [r["chosen"] for r in rows]
    k = sum(mask)
    if not 0 < k < len(mask):
        raise ValueError("Empty choice")
    base = matrix[mask].sum(axis=0)
    sims = np.zeros((trials, len(base)))
    indices = [0] * trials
    options = 1
    mixed = movable = choice_chapters = 0
    for block in group(list(enumerate(rows)), lambda p: p[1]["chapter"]).values():
        packages = []
        target = []
        for cell in group(block, lambda p: p[1]["family"]).values():
            chosen = [i for i, r in cell if r["chosen"]]
            if 0 < len(chosen) < len(cell):
                mixed += len(chosen)
                sims += matrix[chosen].sum(axis=0)
                continue
            packages.append([i for i, _ in cell])
            if chosen:
                target.append(len(packages) - 1)
        if not target:
            continue
        sizes = list(map(len, packages))
        quota = sum(sizes[i] for i in target)
        dp = counts(sizes, quota)
        ways = dp[0][quota]
        if not ways:
            raise ValueError("Observed basket missing")
        options *= ways
        values = np.vstack([matrix[f].sum(axis=0) for f in packages])
        if ways == 1:
            sims += values[target].sum(axis=0)
            continue
        choice_chapters += 1
        movable += sum(sizes[i] for i in target if without(dp[0], sizes[i]))
        for j in range(trials):
            ticket = rng.randrange(ways)
            indices[j] = indices[j] * ways + ticket
            chosen = unrank(dp, sizes, ticket)
            sims[j] += values[chosen].sum(axis=0)
    if not movable:
        raise ValueError("No scope for exchanges")
    fits = 20 * abs(sims[:, 0] - base[0]) <= base[0]
    linked = dict(zip(cols, np.vstack([base, sims]).T / k, strict=True))
    linked["usd"] *= k
    v, n = linked["v"], linked["net"]
    linked.update(package=n * (1 - 0.16 * v) + v, linear=n + v)
    if strict:
        linked.update(
            supply_less_band=linked["fill"] - linked["band"],
            supply_less_local=linked["fill"] - linked["local"],
            risk_weighted=linked["b_risk"] * k / linked["usd"],
            joint_weighted=linked["b_full"] * k / linked["usd"],
            band_weighted=linked["b_easy"] * k / linked["usd"],
        )
    close = fits.copy()
    for key in ("buyer_dependence", "seller_dependence"):
        close &= abs(linked[key][1:] - linked[key][0]) <= 0.01
    ok = {idx for idx, hit in zip(indices, fits, strict=True) if hit}
    return {
        "positions": k,
        "mixed_frozen": mixed,
        "movable": movable,
        "chapters_with_alternatives": choice_chapters,
        "before_value_constraint": options,
        "draws": trials,
        "seed": seed,
        "retained": int(fits.sum()),
        "distinct_retained": len(ok),
        "also_near_shares": int(close.sum()),
        "distinct_near": len({idx for idx, hit in zip(indices, close, strict=True) if hit}),
        "near": {
            key: describe(x[0], x[1:][close])
            for key, x in linked.items()
            if key
            in {
                "buyer_dependence",
                "seller_dependence",
                "risk",
                "fill",
                "supply_less_local",
                "joint",
            }
        },
        "tight": {key: describe(x[0], x[1:][fits]) for key, x in linked.items()},
    }


def report(records, maps):
    result = {
        f"{case}_{int(strict)}": simulate(
            menu(join(records, maps, case), case, strict=strict), strict, 348 + 2 * i + int(strict)
        )
        for i, case in enumerate(("both", "canada"))
        for strict in (False, True)
    }
    for i, case in enumerate(("feb", "mar")):
        result[case + "_1"] = simulate(
            menu(join(records, maps, case), case, strict=True), True, 352 + i
        )
    return result
