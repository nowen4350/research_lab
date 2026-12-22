"""Retrospective arithmetic on Table 2 of PMID 22240785, without patient records."""

import json

# Each series is (observed count, rounded standardized incidence ratio)
# for 1–4, 5–9 and >=10 years since hospital discharge.
SERIES = {
    "no_operation_intra": [(37, 3.59), (16, 2.09), (19, 2.38)],
    "no_operation_extra": [(96, 3.71), (30, 1.55), (43, 2.12)],
    "operation_intra": [(27, 1.80), (28, 1.68), (43, 1.10)],
    "operation_extra": [(86, 2.29), (52, 1.22), (89, 0.87)],
}


def predictive(shape, rate, exposure):
    """Quantiles from the Gamma-Poisson mixture for these small counts."""
    p = rate / (rate + exposure)
    mass = p**shape
    cumulative = 0.0
    limits = []
    for k in range(10000):
        cumulative += mass
        if not limits and cumulative >= 0.025:
            limits.append(k)
        if cumulative >= 0.975:
            return [*limits, k]
        mass *= (1 - p) * (k + shape) / (k + 1)
    raise ValueError("Check mixture support")


def fit(earlier, late, prior=0.5):
    total = sum(n for n, _ in earlier)
    reference = sum(n / r for n, r in earlier)
    exposure = late[0] / late[1]
    mean = (prior + total) / (prior + reference) * exposure

    def rounded(offset):
        base = sum(n / (r + offset) for n, r in earlier)
        return (prior + total) / (prior + base) * late[0] / (late[1] - offset)

    return dict(
        mean=round(mean, 3),
        predictive_95=predictive(prior + total, prior + reference, exposure),
        rounding_range=[round(rounded(x), 3) for x in (-0.005, 0.005)],
        absolute_error=round(abs(mean - late[0]), 3),
    )


def report():
    out = {}
    for key, (first, mid, late) in SERIES.items():
        row = {"observed": late[0], "published_sir": late[1]}
        for label, data in [("both", [first, mid]), ("middle", [mid])]:
            row[label] = fit(data, late)
            row[label]["prior_sensitivity"] = [fit(data, late, v)["mean"] for v in (0, 2)]
        out[key] = row
    return out


def late_ratio(pooled, fraction, late):
    """Construct a 10–19 ratio consistent with a proposed >=20 ratio."""
    if not 0 < fraction < 1 or min(pooled, late) < 0 or late * fraction > pooled:
        raise ValueError("Impossible mixture")
    return (pooled - late * fraction) / (1 - fraction)


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
