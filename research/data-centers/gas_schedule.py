"""Extrapolate reported starts within a fixed plan. All fitted capacities use original kW."""

from argparse import ArgumentParser
from collections import Counter
from statistics import mean

from ledger import read, report

STAGES = ("begun", "earlier")


def predict(past, plan):
    if not past:
        raise ValueError("No training years")
    scheduled = Counter()
    realized = Counter()
    for row in past:
        for key in STAGES:
            total = row["scheduled"][key]
            hit = row["revised_match"][key]
            if not 0 <= hit <= total or plan[key] < 0:
                raise ValueError("Inconsistent capacity")
            scheduled[key] += total
            realized[key] += hit
    if any(scheduled[key] == 0 for key in STAGES):
        raise ValueError("Unobserved stage")
    size = sum(plan[key] for key in STAGES)
    return {
        "full": size,
        "pooled": round(size * realized.total() / scheduled.total()),
        "stage": round(sum(plan[k] * realized[k] / scheduled[k] for k in STAGES)),
    }


def backtest(rows, first=2022):
    """A November t-1 inventory can include November revisions for starts in t-2."""
    results = {}
    for year, row in sorted(rows.items()):
        if year < first:
            continue
        train = [v for t, v in rows.items() if t <= year - 2]
        preds = predict(train, row["scheduled"])
        results[str(year)] = {**preds, "target": sum(row["revised_match"].values())}
    if not results:
        raise ValueError("No evaluation years")
    return results, {
        k: round(mean(abs(r[k] - r["target"]) for r in results.values()))
        for k in ("full", "pooled", "stage")
    }


def estimates(history, plan):
    rows = list(history.values())
    tests, errors = backtest(history)
    leave_out = [
        predict([v for t, v in history.items() if t != omitted], plan)["stage"]
        for omitted in history
    ]
    return {
        "historical_schedule": {k: sum(r["scheduled"][k] for r in rows) for k in STAGES},
        "historical_match": {k: sum(r["revised_match"][k] for r in rows) for k in STAGES},
        "backtest": tests,
        "mean_absolute_error": errors,
        "forecast_2027": predict(rows, plan),
        "stage_omit_one_year_range": [min(leave_out), max(leave_out)],
        "highest_gross": max(r["revised_gross"] for r in rows),
    }


def evaluate(inputs):
    history = inputs["completed_years"]
    if set(map(int, history)) != set(range(2019, 2026)):
        raise ValueError("Unexpected calendar years")
    result = {"units": "kW"}
    for key in ("generation", "gas", "turbine_units"):
        obs = {int(t): row[key] for t, row in history.items()}
        result[key] = estimates(obs, inputs["scheduled_2027"][key])
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    report(evaluate(read("calendar-results.json")), "gas-results.json", args.show)
