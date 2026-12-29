"""Account for separate February and March budgets without Monte Carlo sampling."""

from itertools import product
from math import prod

from retaliation_baskets import describe
from retaliation_blocks import counts
from retaliation_score import group, join, menu


def possibilities(sizes, bills, quota, lower, upper):
    """Generate every feasible selection by pruning suffixes outside the dollar interval."""
    if len(bills) != len(sizes) or lower > upper or min(bills) < 0:
        raise ValueError("Invalid budget")
    ways = counts(sizes, quota)

    # Moving down the suffix either uses a family in full or omits it.
    def extrema(which):
        result = [[0] * (quota + 1) for _ in range(len(bills) + 1)]
        for i in reversed(range(len(sizes))):
            for k in range(1, quota + 1):
                use = []
                if ways[i + 1][k]:
                    use.append(result[i + 1][k])
                if k >= sizes[i] and ways[i + 1][k - sizes[i]]:
                    use.append(bills[i] + result[i + 1][k - sizes[i]])
                if use:
                    result[i][k] = which(use)
        return result

    lo, hi = extrema(min), extrema(max)

    def search(i, k, spent, chosen):
        if not ways[i][k] or spent + lo[i][k] > upper or spent + hi[i][k] < lower:
            return
        if k == 0:
            yield spent, chosen
            return
        if k >= sizes[i]:
            yield from search(i + 1, k - sizes[i], spent + bills[i], chosen + (i,))
        yield from search(i + 1, k, spent, chosen)

    return search(0, quota, 0, ())


def choice_sets(rows):
    """Fix the membership and cost of partly selected families."""
    budget = sum(r["usd"] for r in rows if r["chosen"])
    mixed = []
    units = []
    index = {r["hs"]: r for r in rows}
    if len(index) != len(rows) or not budget:
        raise ValueError("Invalid menu")
    for block in group(rows, lambda r: r["chapter"]).values():
        families = []
        quota = 0
        for f in group(block, lambda r: r["family"]).values():
            selected = [r["hs"] for r in f if r["chosen"]]
            if 0 < len(selected) < len(f):
                mixed.extend(selected)
            else:
                families.append(tuple(r["hs"] for r in f))
                quota += len(selected)
        if quota:
            units.append((quota, families))
    fixed = sum(index[k]["usd"] for k in mixed)
    lo = (19 * budget + 19) // 20 - fixed
    hi = 21 * budget // 20 - fixed
    options = 1
    varying = []
    for quota, families in units:
        sizes = [len(f) for f in families]
        amounts = [sum(index[k]["usd"] for k in f) for f in families]
        ways = counts(sizes, quota)[0][-1]
        options *= ways
        if ways == 1:
            frozen = [k for f in families for k in f if index[k]["chosen"]]
            amount = sum(index[k]["usd"] for k in frozen)
            lo -= amount
            hi -= amount
            mixed.extend(frozen)
        else:
            varying.append((quota, sizes, amounts, families))
    per_chapter = []
    for i, (quota, sizes, amounts, families) in enumerate(varying):
        rest = sum(sum(c[2]) for j, c in enumerate(varying) if j != i)
        feasible = possibilities(sizes, amounts, quota, lo - rest, hi)
        per_chapter.append(
            [(value, tuple(k for j in indices for k in families[j])) for value, indices in feasible]
        )
    if prod(map(len, per_chapter)) > 5_000_000:
        raise ValueError("Use a bounded menu")
    keep = []
    for choices in product(*per_chapter):
        if lo <= sum(x for x, _ in choices) <= hi:
            keep.append(tuple(sorted(mixed + [k for _, pos in choices for k in pos])))
    actual = tuple(sorted(k for k, r in index.items() if r["chosen"]))
    if keep.count(actual) != 1 or len(set(keep)) != len(keep):
        raise ValueError("Observed basket must be unique")
    keep.remove(actual)
    return options, actual, keep


def compare(rows):
    import numpy as np

    total, actual, choices = choice_sets(rows)
    units = {r["hs"]: i for i, r in enumerate(rows)}
    common = ("s", "t", "v", "loss", "coverage", "band_prior", "local_full", "net", "usd")
    fields = common + ("dollar_risk", "dollar_joint", "dollar_joint_band", "control")
    matrix = np.array(
        [
            [r[k] for k in common]
            + [
                r["usd"] * r["loss"],
                r["usd"] * r["loss"] * r["coverage"],
                r["usd"] * r["loss"] * r["band_prior"],
                r["scores"]["control"],
            ]
            for r in rows
        ]
    )
    outcomes = np.array(
        [matrix[[units[k] for k in group]].mean(axis=0) for group in [actual, *choices]]
    )
    statistics = dict(zip(fields, outcomes.T, strict=True))
    statistics["supply_less_band"] = statistics["coverage"] - statistics["band_prior"]
    statistics["supply_less_local"] = statistics["coverage"] - statistics["local_full"]
    for name in ("dollar_risk", "dollar_joint", "dollar_joint_band"):
        statistics[name] /= statistics["usd"]
    v, n = statistics["v"], statistics["net"]
    statistics.update(
        package=v + n - 0.16 * v * n,
        linear=v + n,
        with_control=statistics["control"] + v + n - 0.16 * v * n,
        linear_control=statistics["control"] + v + n,
    )
    nearby = np.ones(len(choices), dtype=bool)
    for field in ("s", "t"):
        v = statistics[field]
        nearby &= abs(v[1:] - v[0]) <= 0.01
    return {
        "all": total,
        "alternatives": len(choices),
        "near": int(nearby.sum()),
        "dollars": {k: describe(x[0], x[1:]) for k, x in statistics.items()},
        "also_shares": {k: describe(x[0], x[1:][nearby]) for k, x in statistics.items()},
    }


def separate(records, maps):
    return {
        year + "_" + case: compare(menu(join(records, maps, case, year), case, strict=True))
        for year in ("2023", "2022")
        for case in ("feb", "mar")
    }
