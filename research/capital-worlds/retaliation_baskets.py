"""Uniform tariff baskets conditional on nested policy constraints, with a common concession."""

from statistics import median

from retaliation_score import group, partitions

DRAWS = 20_000


def metrics(rows, strict):
    import numpy as np

    # Only the preceding year's menu determines the three thresholds.
    medians = {}
    if strict:
        for ch, cell in group(rows, lambda r: r["chapter"]).items():
            medians[ch] = [median(r[k] for r in cell) for k in ("v", "loss", "coverage")]
    data = []
    for r in rows:
        record = {
            "usd": r["usd"],
            "seller_dependence": r["t"],
            "buyer_dependence": r["s"],
            "v": r["v"],
            "net": r["net"],
            "local_game": r["net"] * (1 - 0.16 * r["v"]) + r["v"],
            "observed_loss": r["weighed"] > 0,
            "observed_full": r["full"] > 0,
            "food_consumer": r["food_consumer"],
        }
        if strict:
            record.update(
                risk=r["loss"],
                fill=r["coverage"],
                joint=all(
                    r[k] > v
                    for k, v in zip(("v", "loss", "coverage"), medians[r["chapter"]], strict=True)
                ),
            )
        data.append(record)
    cols = list(data[0])
    return cols, np.array([list(x.values()) for x in data], dtype=float)


def draws(rows, matrix, by, count, seed):
    """The k smallest independent continuous draws give a uniform subset without repeats."""
    import numpy as np

    if count <= 0 or not rows or len(matrix) != len(rows):
        raise ValueError("Empty or inconsistent draw design")
    rng = np.random.default_rng(seed)
    cells = group(list(enumerate(rows)), lambda p: (p[1]["chapter"], partitions(p[1], by)))
    sims = np.zeros((count, matrix.shape[1]))
    movable = 0
    for options in cells.values():
        ids = [j for j, _ in options]
        k = sum(r["chosen"] for _, r in options)
        if k == 0:
            continue
        base = matrix[ids]
        size = len(base)
        if k == size:
            sims += base.sum(axis=0)
            continue
        movable += k
        for start in range(0, count, 500):
            stop = min(start + 500, count)
            rand = rng.random((stop - start, size))
            q = min(k, size - k)
            idx = np.argpartition(rand, q - 1, axis=1)[:, :q]
            subtotal = base[idx].sum(axis=1)
            sims[start:stop] += subtotal if q == k else base.sum(axis=0) - subtotal
    return movable, sims


def describe(actual, candidates):
    import numpy as np

    if len(candidates) == 0:
        return [round(float(actual), 7), None, None]
    lower = np.count_nonzero(candidates < actual - 1e-10)
    tied = np.count_nonzero(abs(candidates - actual) <= 1e-10)
    return [
        round(float(actual), 7),
        round(float(np.median(candidates)), 7),
        round(float(lower + 0.5 * tied) / len(candidates), 7),
    ]


def basket(rows, strict, by, seed, count=DRAWS):
    import numpy as np

    chosen = [r["chosen"] for r in rows]
    k = sum(chosen)
    if not 0 < k < len(rows):
        raise ValueError("No choice")
    cols, matrix = metrics(rows, strict)
    observed = matrix[chosen].sum(axis=0)
    free, sims = draws(rows, matrix, by, count, seed)
    if not free:
        raise ValueError("All basket positions frozen")
    if np.any(sims[:, 0] <= 0):
        raise ValueError("Nonpositive trade")
    dollars = int(observed[0])
    keep = 20 * abs(sims[:, 0] - dollars) <= dollars
    all_draws = np.vstack((observed, sims)) / k
    values = dict(zip(cols, all_draws.T, strict=True))
    values["usd"] *= k
    v, net = values["v"], values["net"]
    values.update(
        linear=v + net,
        package=net * (1 - 0.16 * v) + v,
        relief=-0.16 * v * net,
        coordination=net * (1 - 0.16 * v) + v - values["local_game"],
    )

    def calculate(mask):
        return {key: describe(x[0], x[1:][mask]) for key, x in values.items()}

    result = {
        "positions": k,
        "movable": free,
        "seed": seed,
        "trials": count,
        "largest": round(float(matrix[chosen, 0].max() / dollars), 7),
        "within_five": int(keep.sum()),
        "adequate_draws": bool(keep.sum() >= 100),
        "tight": calculate(keep),
    }
    if by == "chapter":
        result["unrestricted_value"] = calculate(slice(None))
    return result
