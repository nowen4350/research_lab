"""Fixed forecasts on held quantities. Account separately for country clustering."""

from collections import Counter, defaultdict
from fractions import Fraction
from random import Random

from annual_mines import conflicts, mines, risk_set
from declines import compare, fit, sensitivity
from world import roles

DOMAINS = ("metals", "fuels", "ores")


def num(v):
    return round(float(v), 9)


def cluster(blocks):
    """Resample whole test countries, conditional on fit. Return ranks 250 and 9750."""
    cases = [(float(a), n) for _, (a, n) in sorted(blocks.items())]
    rng = Random(20261225)
    if len(cases) < 2:
        raise ValueError("Need multiple blocks")
    draws = []
    for _ in range(10000):
        sample = rng.choices(cases, k=len(cases))
        draws.append(sum(v for v, _ in sample) / sum(n for _, n in sample))
    draws.sort()
    return {
        "blocks": len(cases),
        "below_or_equal": sum(d <= 0 for d in draws),
        "limits": [num(draws[249]), num(draws[9749])],
    }


def stress(rows, main, multiple, models, result):
    """Country history gives a stronger competing prior, fitted before 2015."""
    history = defaultdict(Counter)
    for iso, _, _, y, _, q, last in rows:
        if y <= 2014 and q is not None:
            history[iso][int(5 * q <= 4 * last)] += 1
    blocks = defaultdict(lambda: [Fraction(), 0])
    # The only difference within a pair of models is the probability used for
    # pseudo-observations. History here is sector specific even for transfer.
    cost = {k: [Fraction(), Fraction()] for k in (5, 20, 100)}
    counts = defaultdict(lambda: [0, 0])
    for iso, gw, _, year, prior, q, last in rows:
        if year < 2015 or q is None:
            continue
        key = year - 1, gw
        marked = key in main
        a, b = models[str(int(prior)) + str(int(marked))]
        y = int(5 * q <= 4 * last)
        inc = (a - y) ** 2 - (b - y) ** 2
        blocks[iso][0] += inc
        blocks[iso][1] += 1
        label = "multiple" if key in multiple else ("other recorded" if marked else "no record")
        counts[label][y] += 1
        n = sum(history[iso].values())
        for k, value in cost.items():
            for j, p in enumerate((a, b)):
                value[j] += ((history[iso][1] + k * p) / (n + k) - y) ** 2
    n = sum(o[1] for o in blocks.values())
    if sum(o[0] for o in blocks.values()) / n != Fraction(result["exact_gain"]):
        raise ValueError("Unequal primary and block scores")
    updated = {
        str(k): {"baseline": num(a / n), "augmented": num(b / n), "gain": num((a - b) / n)}
        for k, (a, b) in cost.items()
    }
    equal = num(sum(a / nation for a, nation in blocks.values()) / len(blocks))
    return {
        "cluster": cluster(blocks),
        "equal_country": equal,
        "own_history": updated,
        "previous_year": dict(counts),
    }


def joint(panels):
    labels = {r["decision"] for r in panels}
    return "fail" if "fail" in labels else ("pass" if labels == {"pass"} else "open")


def build(root):
    main = conflicts(root)[1]["internal"]
    actors, multi = roles(root)
    out = {"coverage": actors}
    frozen = None
    aligned = None
    for domain in DOMAINS:
        domain_rows, stats = mines(root, domain)
        rows = list(risk_set(domain_rows))
        adjusted = list(risk_set(mines(root, domain, True)[0]))
        if domain == "metals":
            frozen = fit(compare(rows, main, full=True)["counts"]["train"])
            aligned = fit(compare(adjusted, main, full=True)["counts"]["train"])
        test = compare(rows, main, full=True, frozen=frozen)
        checks = stress(rows, main, multi, frozen, test)
        checks.update(
            refit=compare(rows, main),
            multiple=compare(rows, multi),
            aligned=compare(adjusted, main, frozen=aligned),
            omitted=sensitivity(rows, main, test, frozen),
        )
        out[domain] = {"archive": stats, "primary": test, "checks": checks}
    out["decision"] = joint([out[k]["primary"] for k in DOMAINS[1:]])
    return out
