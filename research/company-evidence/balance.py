"""Finite, dimensionless regional balance example. No fitted coefficients."""

from itertools import product


def states():
    # One period. Positive inventory change is accumulation.
    for output, imports, domestic, stock, other, intensity in product(
        range(11), range(4), range(5), range(-1, 2), range(9), range(1, 3)
    ):
        exports = output + imports - domestic - stock
        load = 2 * output + other
        if exports >= 0:
            yield dict(
                output=output,
                imports=imports,
                domestic=domestic,
                stock=stock,
                exports=exports,
                other=other,
                load=load,
                intensity=intensity,
                emissions=load * intensity,
            )


def possible(**observations):
    return sorted(
        {s["output"] for s in states() if all(s[k] == v for k, v in observations.items())}
    )


if __name__ == "__main__":
    obs = {}
    for k, v in [("exports", 6), ("imports", 1), ("emissions", 32), ("load", 16), ("other", 4)]:
        obs[k] = v
        print(k, possible(**obs))
