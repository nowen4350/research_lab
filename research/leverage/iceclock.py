"""First-passage stress test for Arctic September area and extent in the Sea Ice Index."""

import argparse
import csv
import json
import math
from pathlib import Path

from data.evidence import anchors, archived, read

HERE = Path(__file__).parent
ORIGINS = (2001, 2006, 2011, 2016, 2021, 2026)
WINDOWS = ("all", "20y")
HORIZONS = (2030, 2035, 2040, 2050)


def sufficient(ys):
    x = range(len(ys))
    return [
        len(ys),
        sum(ys),
        sum(y * y for y in ys),
        sum(i * y for i, y in zip(x, ys, strict=True)),
    ]


def fit(stats):
    # Integer inputs in 10,000 sq km. Return levels and slopes in million sq km.
    n, total, squares, cross = stats
    if n < 3 or total <= 0:
        raise ValueError("Insufficient series")
    xbar = (n - 1) / 2
    sxx = n * (n * n - 1) / 12
    slope = (cross - xbar * total) / sxx
    residual = squares - total * total / n - slope * slope * sxx
    if residual <= 0:
        raise ValueError("Need positive residual variance")
    return (total / n + slope * xbar) / 100, slope / 100, math.sqrt(residual / (n - 2)) / 100


def first(probabilities):
    if not probabilities or not all(0 <= p <= 1 for p in probabilities):
        raise ValueError("Invalid marginal probabilities")
    independent = (
        -math.expm1(math.fsum(math.log1p(-p) for p in probabilities))
        if max(probabilities) < 1
        else 1.0
    )
    return {
        "low": max(probabilities),
        "independent": independent,
        "high": min(1, math.fsum(probabilities)),
    }


def predict(stats, threshold, years):
    level, slope, sigma = fit(stats)
    p = [
        math.erfc((level + slope * i - threshold) / (sigma * math.sqrt(2))) / 2
        for i in range(1, years + 1)
    ]
    return {k: float(f"{v:.7g}") for k, v in first(p).items()}


def aggregate(rows):
    if [int(r["year"]) for r in rows] != list(range(1979, 2027)):
        raise ValueError("Check for omitted or revised years")
    if any(r["region"].strip() != "N" or int(r["mo"]) != 9 for r in rows):
        raise ValueError("Arctic September only")

    def values(k):
        return [round(float(r[k]) * 100) for r in rows]

    if any(not 100 <= a <= e for a, e in zip(values("area"), values("extent"), strict=True)):
        raise ValueError("Check prior crossing or missing value")
    output = {}
    for k in ("area", "extent"):
        series = values(k)
        runs = []
        for y in ORIGINS:
            i = y - 1978
            threshold = sum(series[i - 5 : i]) - 250
            runs.append(
                {
                    "origin": y,
                    "all": sufficient(series[:i]),
                    "20y": sufficient(series[i - 20 : i]),
                    "proxy": threshold / 500,
                    "event": 5 * min(series[i : i + 5]) < threshold if y < 2026 else None,
                }
            )
        output[k] = {"runs": runs, "last": series[-1] / 100, "min": min(series) / 100}
    return output


def extract(root):
    src = read(HERE / "iceclock-files.json")
    paths = {k: archived(root / "iceclock/v1", k, src[k]) for k in ("guide", "september")}
    for key, path in paths.items():
        anchors(path, src[key], compact=True)
    with paths["september"].open() as f:
        return aggregate(list(csv.DictReader(f, skipinitialspace=True)))


def report(inputs):
    results = {}
    for kind in ("area", "extent"):
        rows = inputs[kind]["runs"]
        if [r["origin"] for r in rows] != list(ORIGINS) or rows[-1]["event"] is not None:
            raise ValueError("Check time splits")
        out = {}
        for w in WINDOWS:
            checks = []
            for r in rows:
                if r[w][0] != (20 if w == "20y" else r["origin"] - 1978):
                    raise ValueError("Check cutoff")
                if r is rows[-1]:
                    continue
                if type(r["event"]) is not bool:
                    raise ValueError("Unresolved hindcast")
                prob = predict(r[w], r["proxy"], 5)["independent"]
                checks.append(
                    {"origin": r["origin"], "p": prob, "brier": round((prob - r["event"]) ** 2, 8)}
                )
            current = rows[-1][w]
            out[w] = {
                "level_slope_sigma": [round(x, 6) for x in fit(current)],
                "by": {str(y): predict(current, 1, y - 2026) for y in HORIZONS},
                "next_five_year_proxy": predict(current, rows[-1]["proxy"], 5),
                "proxy_cases": checks,
                "brier": round(sum(x["brier"] for x in checks) / len(checks), 5),
            }
        results[kind] = out
    return {"stats": inputs, "projection": results}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path)
    p.add_argument("--print-json", action="store_true")
    args = p.parse_args()
    if args.print_json and args.root:
        print(json.dumps(report(extract(args.root)), indent=2))
        return
    result = read(HERE / "iceclock.json")
    if report(result["stats"]) != result or (args.root and report(extract(args.root)) != result):
        raise ValueError("Projection changed")
    print(
        "Checked two series, four trends, 16 horizons and 20 proxy forecasts",
        "including 48 Septembers" if args.root else "from moments",
    )


if __name__ == "__main__":
    main()
