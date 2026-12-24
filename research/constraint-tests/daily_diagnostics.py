"""Exploratory explanations after scoring, holding all three trained rules fixed."""

import argparse
from fractions import Fraction as F
from itertools import combinations, pairwise
from pathlib import Path

from ct_sources import HERE, digest, read, require
from daily_predict import BATTERY, ONE, PENALTY, RANK, RATES, lock, predict, profiles, replay
from daily_score import RULES, mean, physical

EXTRA = tuple(F(p - ONE, ONE) for p in RATES)
PAIRS = tuple(combinations(range(len(RATES)), 2))


def cost(x, p):
    return [v + p * s for v, s in zip(x, EXTRA, strict=True)]


def choice(x, p):
    c = cost(x, p)
    return c.index(min(c))


def switches(x):
    """At a tie use the lower rate. Decisions are right-continuous."""
    for i, j in PAIRS:
        p = (x[i] - x[j]) / (EXTRA[j] - EXTRA[i])
        require(0 <= p <= 24, "outside the one-day bound")
        if 0 < p < 24 and choice(x, p) == i:
            yield p


def lines(cells, price):
    result = {}
    for key in RULES:
        intercept = slope = 0
        for fit, actual in cells:
            i = choice(fit[key], price)
            intercept += actual[i]
            slope += EXTRA[i]
        result[key] = (intercept / len(cells), slope / len(cells))
    return result


def winners(lines, p):
    cost = {key: a + b * p for key, (a, b) in lines.items()}
    return [k for k, x in cost.items() if x == min(cost.values())]


def sweep(cells):
    """Regret subtracts the same oracle for each rule. Compare realized cost
    lines between all changes in any cell's choice, including boundary ties."""
    require(len(cells) > 0, "empty price study")
    knots = {F(0), F(24)}
    for fit, _ in cells:
        for k in RULES:
            knots.update(switches(fit[k]))
            require(choice(fit[k], 24) == 0, "rate at high penalty")
    bands = []

    def extend(a, b, left, right, best):
        if bands and bands[-1]["best"] == best:
            bands[-1].update(hi=str(b), closed_hi=right)
        else:
            bands.append(dict(lo=str(a), hi=str(b), closed_lo=left, closed_hi=right, best=best))

    for a, b in pairwise(sorted(knots)):
        loss = lines(cells, a)
        inside = {a, b}
        for (u, v), (w, z) in combinations(loss.values(), 2):
            if v != z and a < (w - u) / (v - z) < b:
                inside.add((w - u) / (v - z))
        for x, y in pairwise(sorted(inside)):
            extend(x, x, True, True, winners(loss, x))
            extend(x, y, False, False, winners(loss, (x + y) / 2))
    extend(F(24), F(24), True, True, winners(lines(cells, 24), 24))
    return dict(choice_intervals=len(knots) - 1, bands=bands)


def features(row):
    b = row["fit"]["constant"][RANK]
    d = row["fit"]["replayed"][RANK] - b
    y = row["actual"][RANK]
    return (d, d * d, 2 * d * (y - b), (b + d - y) ** 2 - (b - y) ** 2)


def effect(rows):
    change, size, alignment, excess = map(sum, zip(*(features(r) for r in rows), strict=True))
    require(change == 0 and size - alignment == excess, "loss decomposition")
    return {
        k: round(float(v / len(rows)), 6)
        for k, v in zip(
            ("variation", "alignment", "excess_loss"), (size, alignment, excess), strict=True
        )
    }


def decision(rows, p):
    n = len(rows)
    oracle = sum(min(cost(row["actual"], p)) for row in rows)
    result = {}
    for key in RULES:
        choices = [choice(row["fit"][key], p) for row in rows]
        end = sum(row["actual"][i] for row, i in zip(rows, choices, strict=True))
        expense = sum(p * EXTRA[i] for i in choices)
        require(end + expense >= oracle, "negative regret")
        result[key] = dict(
            terminal=round(float(end / n), 6),
            cost=round(float(expense / n), 6),
            regret=round(float((end + expense - oracle) / n), 6),
        )
    return result


def stress(work, power):
    """Remove each cap independently. Totals suffice as finite upper bounds."""
    total, energy = sum(work), sum(power)
    actual = tuple(F(replay(work, power, p)[0], ONE) for p in RATES)
    for i, j in PAIRS:
        require(0 <= actual[i] - actual[j] <= 24 * (EXTRA[j] - EXTRA[i]), "physical rate bound")
    observed = actual[RANK]
    fast = F(replay(work, power, max(total, RATES[RANK]))[0], ONE)
    store = F(replay(work, power, RATES[RANK], energy)[0], ONE)
    relaxed = F(replay(work, power, total, energy)[0], ONE)
    for p, e, expected in (
        (max(total, RATES[RANK]), BATTERY, fast),
        (RATES[RANK], energy, store),
        (total, energy, relaxed),
    ):
        require(expected == F(physical(work, power, p, e)[0], ONE), "relaxed replay")
    require(relaxed == F(max(0, total - energy), ONE), "unbounded energy accounting")
    require(relaxed <= min(fast, store) <= max(fast, store) <= observed, "relaxation")
    return dict(actual=actual, short=relaxed, unlimited_rate=fast, unlimited_store=store)


def interaction(rows):
    """Extra reduction from removing the two limits together. Test signs before rounding."""
    base = [r["actual"][RANK] for r in rows]
    together = [b - r["short"] for b, r in zip(base, rows, strict=True)]
    separate = [
        (b - r["unlimited_rate"]) + (b - r["unlimited_store"])
        for b, r in zip(base, rows, strict=True)
    ]
    values = [a - b for a, b in zip(together, separate, strict=True)]
    return dict(
        joint=mean(together),
        separate=mean(separate),
        difference=mean(values),
        positive=sum(v > 0 for v in values),
        zero=values.count(0),
        negative=sum(v < 0 for v in values),
    )


def diagnose(train, test):
    require(lock(train) == read(HERE / "daily-lock.json"), "frozen forecast")
    fit = predict(train)
    jobs, supply = profiles(test, fit["normalization"])
    cells = []
    rows = []
    gaps = []
    for area, forecasts in fit["areas"].items():
        for day, table in enumerate(forecasts):
            f = {k: tuple(F(v, n * ONE) for v, n, _ in options) for k, options in table.items()}
            cases = []
            for week in range(4):
                index = day + 7 * week
                row = stress(jobs[index], supply[area][index])
                rows.append(dict(fit=f, week=week, **row))
                cases.append(row["actual"])
            cells.append((f, tuple(sum(v) / 4 for v in zip(*cases, strict=True))))
            r, m = f["replayed"], f["averaged"]
            i = choice(m, PENALTY)
            gap = r[i] - m[i]
            regret = cost(r, PENALTY)[i] - min(cost(r, PENALTY))
            require(0 <= regret <= gap, "training regret bound")
            gaps.append((gap, regret))
    require(len(cells) == 35 and len(rows) == 140, "diagnostic sample")
    return dict(
        physical=dict(
            interaction=interaction(rows),
            sufficient=sum(row["short"] == 0 for row in rows),
            sufficient_with_miss=sum(row["short"] == 0 < row["actual"][RANK] for row in rows),
            **{
                k: mean([r[k] for r in rows])
                for k in ("short", "unlimited_rate", "unlimited_store")
            },
        ),
        training=dict(mean_gap=mean([k for k, _ in gaps]), mean_regret=mean([v for _, v in gaps])),
        total=effect(rows),
        weeks=[effect([r for r in rows if r["week"] == w]) for w in range(4)],
        decisions={str(p): decision(rows, p) for p in (0, 3, 6, 12, 24)},
        omit_week=[decision([r for r in rows if r["week"] != w], PENALTY) for w in range(4)],
        prices=sweep(cells),
    )


def band_winners(bands, p):
    match = [
        row["best"]
        for row in bands
        if (F(row["lo"]) < p or row["closed_lo"] and F(row["lo"]) == p)
        and (p < F(row["hi"]) or row["closed_hi"] and p == F(row["hi"]))
    ]
    require(len(match) == 1, "missing or overlapping interval")
    return match[0]


def verify(report):
    source = read(HERE / "daily-results.json")
    primary = source["primary"]
    physical = report["physical"]
    require(
        physical["sufficient"] - physical["sufficient_with_miss"] == primary["no_miss"], "energy"
    )
    for key in ("unlimited_rate", "unlimited_store"):
        require(physical["short"] <= physical[key] <= primary["actual"], "constraints")
    gains = physical["interaction"]
    require(sum(gains[k] for k in ("positive", "zero", "negative")) == 140, "daily signs")
    require(
        abs(primary["actual"] - physical["short"] - gains["joint"]) < 2e-6
        and abs(
            2 * primary["actual"]
            - physical["unlimited_rate"]
            - physical["unlimited_store"]
            - gains["separate"]
        )
        < 3e-6
        and abs(gains["joint"] - gains["separate"] - gains["difference"]) < 2e-6,
        "joint effect",
    )
    for case, loss in zip(
        [report["total"], *report["weeks"]], [primary["loss"], *source["weeks"]], strict=True
    ):
        observed = loss["replayed"]["mse"] - loss["constant"]["mse"]
        require(abs(observed - case["excess_loss"]) < 2e-6, "squared error difference")
        require(abs(case["variation"] - case["alignment"] - observed) < 3e-6, "identity")
    bands = report["prices"]["bands"]
    require(F(bands[0]["lo"]) == 0 and F(bands[-1]["hi"]) == 24, "range")
    for row in bands:
        lo, hi = F(row["lo"]), F(row["hi"])
        require(lo <= hi and band_winners(bands, (lo + hi) / 2) == row["best"], "price interval")
    for a, b in pairwise(bands):
        require(a["hi"] == b["lo"] and a["closed_hi"] != b["closed_lo"], "boundary")
    for p, loss in report["decisions"].items():
        low = min(r["regret"] for r in loss.values())
        require(
            band_winners(bands, F(p)) == [k for k in RULES if loss[k]["regret"] == low], "winners"
        )
    for key in RULES:
        require(
            report["decisions"][str(PENALTY)][key]["regret"] == primary["loss"][key]["regret"],
            "protocol regrets",
        )
    require(
        all(min(w, key=lambda k: w[k]["regret"]) == "averaged" for w in report["omit_week"])
        and len(report["omit_week"]) == 4,
        "week omissions",
    )
    print(f"Matched primary losses, four omissions, {len(bands)} price bands including endpoints")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    summary = read(HERE / "daily-diagnostics.json")
    verify(summary)
    if args.check:
        for name, row in read(HERE / "daily-files.json")["extracts"].items():
            require(digest(args.check / f"{name}.json") == row["sha256"], "input digest")
        result = diagnose(read(args.check / "train.json"), read(args.check / "test.json"))
        require(result == summary, "diagnostics differ")
        print(f"Reproduced {result['prices']['choice_intervals']} intervals of fixed choices")


if __name__ == "__main__":
    main()
