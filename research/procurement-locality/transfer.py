"""Forecast same-state performance for new recipients in sparse purchase groups.

Exploratory. `commit` writes a digest of every forecast. `score` checks it first.
"""

import argparse
import hashlib
import json
import math
import random
import subprocess
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple
from zipfile import ZipFile

import duckdb

HERE = Path(__file__).parent
ARCHIVE = "f8b8bb48e7d4652fe271dc39c25352ec058a694a985633f4d76c9b3c830a81d9"
TRAIN_END, TEST_START = "2025-04-01", "2025-07-01"
FOLDS, SEED, REPEATS = 5, 20261222, 2000
MODELS = ("global", "group_rate", "eb_global", "eb_family")
SUPPORT = ("0", "1-4", "5-19", "20+")

# Modification zero is the first action on an award. Later actions are never read.
ACTIONS = """
SELECT contract_award_unique_key, action_date, last_modified_date, recipient_uei,
    recipient_parent_uei, funding_agency_code, product_or_service_code,
    recipient_country_code, primary_place_of_performance_country_code,
    recipient_state_code, primary_place_of_performance_state_code
FROM read_csv(?, header=true, all_varchar=true, delim=',', quote='"', escape='"',
    max_line_size=8000000)
WHERE funding_agency_code <> '097' AND regexp_full_match(modification_number, '0+')
"""


class Award(NamedTuple):
    key: str
    date: str
    modified: str
    recipient: str
    group: str
    family: str
    label: int | None


def read_archive(path):
    """Stream every CSV member through DuckDB without writing to disk."""

    def read(member):
        command = ["unzip", "-p", path, member]
        with subprocess.Popen(command, stdout=subprocess.PIPE) as source, duckdb.connect() as db:
            rows = db.execute(ACTIONS, [f"/dev/fd/{source.stdout.fileno()}"]).fetchall()
        if source.returncode:
            raise ValueError(f"unzip failed for {member}")
        return rows

    members = [name for name in ZipFile(path).namelist() if name.endswith(".csv")]
    if not members:
        raise ValueError("No CSV members")
    with ThreadPoolExecutor(len(members)) as pool:
        return sorted((row for part in pool.map(read, members) for row in part), key=str)


def related(rows):
    """Join recipients that share a parent, directly or through another recipient."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            x = parent[x]
        return x

    for row in rows:
        a, b = sorted((find(row[3]), find(row[4] or row[3])))
        parent[b] = a
    return {x: find(x) for x in parent}


def prepare(rows):
    """Exclude rows using fields known at award, then label the domestic ones."""
    if len({row[0] for row in rows}) != len(rows):
        raise ValueError("An award has more than one first action")
    counts = Counter(first_actions=len(rows))
    known = []
    for row in rows:
        if not row[3] or not row[6]:
            counts["missing_recipient_or_code"] += 1
        elif row[7] != "USA" or not row[9]:
            counts["recipient_not_in_us_state"] += 1
        elif row[8] and row[8] != "USA":
            counts["performed_abroad"] += 1
        else:
            known.append(row)
    cluster = related(known)
    awards = []
    for row in known:
        code = row[6]
        # Service codes start with a letter. Product codes share a two-digit class.
        family = code[:1] if code[0].isalpha() else code[:2]
        label = int(row[9] == row[10]) if row[8] and row[10] else None
        awards.append(
            Award(row[0], row[1], row[2], cluster[row[3]], f"{row[5]}:{code}", family, label)
        )
    counts["eligible"] = len(awards)
    return awards, dict(counts)


def fold(recipient):
    return int(hashlib.sha256(f"transfer/{recipient}".encode()).hexdigest(), 16) % FOLDS


def totals(awards, field, equal=False):
    """Return successes and trials. `equal` counts a recipient once in each group."""
    size = Counter((a.recipient, a.group) for a in awards)
    result = defaultdict(lambda: [0.0, 0.0])
    for a in awards:
        weight = 1 / size[a.recipient, a.group] if equal else 1
        result[getattr(a, field)][0] += weight * a.label
        result[getattr(a, field)][1] += weight
    return dict(result)


def likelihood(cells, strength, mean=None):
    """Beta-binomial log likelihood, up to a constant. Cells count each (k, n, prior mean)."""
    total = 0
    for (k, n, m), copies in cells.items():
        m = m if mean is None else mean
        a, b = m * strength, (1 - m) * strength
        value = math.lgamma(k + a) - math.lgamma(a) + math.lgamma(n - k + b) - math.lgamma(b)
        total += copies * (value + math.lgamma(strength) - math.lgamma(n + strength))
    return total


def maximize(function, low, high):
    """Search a grid and refine around the best point."""
    for _ in range(4):
        grid = [low + (high - low) * i / 8 for i in range(9)]
        best = max(range(9), key=lambda i: function(grid[i]))
        low, high = grid[max(0, best - 1)], grid[min(8, best + 1)]
    return (low + high) / 2


def fit_strength(cells, mean=None):
    log = maximize(lambda s: likelihood(cells, math.exp(s), mean), math.log(0.1), math.log(1000))
    return math.exp(log)


def fit_prior(cells):
    cells = Counter((k, n, None) for k, n in cells)
    mean = maximize(lambda m: likelihood(cells, fit_strength(cells, m), m), 0.01, 0.99)
    return mean, fit_strength(cells, mean)


def fit(train, equal=False):
    groups, families = totals(train, "group", equal), totals(train, "family", equal)
    k, n = map(sum, zip(*groups.values(), strict=True))
    overall = k / n
    mean, strength = fit_prior(groups.values())
    family_mean, family_strength = fit_prior(families.values())

    def shrink(cell, prior, weight):
        return (cell[0] + prior * weight) / (cell[1] + weight)

    middle = {f: shrink(cell, family_mean, family_strength) for f, cell in families.items()}
    parent = {a.group: a.family for a in train}
    nested = fit_strength(Counter((*cell, middle[parent[g]]) for g, cell in groups.items()))

    def predict(group, family):
        cell = groups.get(group, (0, 0))
        return (
            overall,
            cell[0] / cell[1] if cell[1] else overall,
            shrink(cell, mean, strength),
            shrink(cell, middle.get(family, family_mean), nested),
        )

    prior = {
        "global_rate": overall,
        "group_mean": mean,
        "group_strength": strength,
        "family_mean": family_mean,
        "family_strength": family_strength,
        "group_strength_within_family": nested,
    }
    return predict, prior


def forecast(awards, equal=False):
    """Forecast each recent award from older awards to unrelated recipients."""
    older = [a for a in awards if a.date < TRAIN_END and a.label is not None]
    # The label is removed before any forecasting code sees a test award.
    recent = [a._replace(label=None) for a in awards if a.date >= TEST_START]
    result, priors = {}, []
    for number in range(FOLDS):
        train = [a for a in older if fold(a.recipient) != number]
        test = [a for a in recent if fold(a.recipient) == number]
        if {a.recipient for a in train} & {a.recipient for a in test}:
            raise ValueError("A recipient is in both train and test")
        if not train:
            raise ValueError("No training awards")
        predict, prior = fit(train, equal)
        priors.append({key: round(value, 4) for key, value in prior.items()})
        support = Counter(a.group for a in train)
        families = {a.family for a in train}
        for a in test:
            result[a.key] = {
                "support": support[a.group],
                "family_seen": a.family in families,
                "p": predict(a.group, a.family),
            }
    return result, priors


def digest(forecasts):
    text = "\n".join(
        " ".join([name, key, str(row["support"]), *(f"{p:.9f}" for p in row["p"])])
        for name, rows in sorted(forecasts.items())
        for key, row in sorted(rows.items())
    )
    return hashlib.sha256(text.encode()).hexdigest()


def bucket(n):
    return SUPPORT[0 if n == 0 else 1 if n < 5 else 2 if n < 20 else 3]


def calibration(pairs):
    """Weighted reliability in five equal bins. Withhold bins with under ten awards."""
    bins = defaultdict(list)
    for p, y, w in pairs:
        bins[min(4, int(p * 5))].append((p, y, w))
    total = sum(w for _, _, w in pairs)
    error, table = 0, []
    for number, rows in sorted(bins.items()):
        weight = sum(w for _, _, w in rows)
        p = sum(p * w for p, _, w in rows) / weight
        y = sum(y * w for _, y, w in rows) / weight
        error += abs(p - y) * weight / total
        row = {"from": number / 5, "awards": len(rows)}
        if len(rows) >= 10:
            row |= {"predicted": round(p, 4), "observed": round(y, 4)}
        table.append(row)
    return round(error, 4), table


def evaluate(awards, rows, equal=False):
    """Score labeled awards and resample whole recipients for the intervals."""
    size = Counter(a.recipient for a in awards)
    weight = [1 / size[a.recipient] if equal else 1 for a in awards]
    total = sum(weight)
    result = {
        "awards": len(awards),
        "recipients": len(size),
        "groups": len({a.group for a in awards}),
        "observed": round(sum(a.label * w for a, w in zip(awards, weight, strict=True)) / total, 4),
        "models": {},
    }
    sums = defaultdict(lambda: [0.0] * (len(MODELS) + 1))
    for a, w in zip(awards, weight, strict=True):
        sums[a.recipient][-1] += w
        for i, p in enumerate(rows[a.key]["p"]):
            sums[a.recipient][i] += w * (p - a.label) ** 2
    for i, name in enumerate(MODELS):
        pairs = [(rows[a.key]["p"][i], a.label, w) for a, w in zip(awards, weight, strict=True)]
        error, table = calibration(pairs)
        result["models"][name] = {
            "brier": round(sum(s[i] for s in sums.values()) / total, 4),
            "mean_forecast": round(sum(p * w for p, _, w in pairs) / total, 4),
            "calibration_error": error,
            "bins": table,
        }
    rng = random.Random(SEED)
    values = [sums[key] for key in sorted(sums)]
    draws = []
    for _ in range(REPEATS):
        drawn = rng.choices(values, k=len(values))
        draws.append([sum(column) for column in zip(*drawn, strict=True)])
    for name in MODELS[:-1]:
        i = MODELS.index(name)
        delta = sorted((d[-2] - d[i]) / d[-1] for d in draws)
        point = sum(s[-2] - s[i] for s in values) / total
        interval = [delta[int(REPEATS * 0.025)], delta[int(REPEATS * 0.975) - 1]]
        result[f"eb_family_minus_{name}"] = {
            "brier": round(point, 4),
            "recipient_bootstrap_95": [round(x, 4) for x in interval],
        }
    return result


def bounds(awards, rows):
    """Bound primary Brier differences over every possible label for missing places."""
    result = {}
    for i, name in enumerate(MODELS[:2]):
        low = high = 0
        for a in awards:
            p, q = rows[a.key]["p"][-1], rows[a.key]["p"][i]
            choices = [
                (p - y) ** 2 - (q - y) ** 2 for y in ((0, 1) if a.label is None else (a.label,))
            ]
            low, high = low + min(choices), high + max(choices)
        result[f"eb_family_minus_{name}"] = [round(x / len(awards), 4) for x in (low, high)]
    return result


def coverage(awards, rows):
    """Describe the split without reading a test outcome."""
    train = [a for a in awards if a.date < TRAIN_END]
    test = [a for a in awards if a.date >= TEST_START]
    old = {a.recipient for a in train}
    return {
        "train_awards": len(train),
        "train_missing_place": sum(a.label is None for a in train),
        "train_edited_after_cutoff": sum((a.modified or "9")[:10] >= TEST_START for a in train),
        "gap_awards": len(awards) - len(train) - len(test),
        "test_awards": len(test),
        "test_missing_place": sum(a.label is None for a in test),
        "test_awards_to_recipients_in_older_data": sum(a.recipient in old for a in test),
        "test_family_unseen": sum(not rows[a.key]["family_seen"] for a in test),
        "test_support": {
            name: {
                "awards": len(part),
                "missing_place": sum(a.label is None for a in part),
            }
            for name in SUPPORT
            for part in [[a for a in test if bucket(rows[a.key]["support"]) == name]]
        },
    }


def report(awards, forecasts):
    test = [a for a in awards if a.date >= TEST_START]
    rows = forecasts["awards"]
    sparse = [a for a in test if rows[a.key]["support"] < 5]
    labeled = [a for a in test if a.label is not None]
    result = {
        "primary_support_0_4": evaluate([a for a in sparse if a.label is not None], rows),
        "primary_missing_label_bounds": bounds(sparse, rows),
        "all": evaluate(labeled, rows),
        "support": {},
        "recipients_equal_support_0_4": evaluate(
            [a for a in sparse if a.label is not None], forecasts["recipients_equal"], equal=True
        ),
    }
    for name in SUPPORT:
        part = [a for a in labeled if bucket(rows[a.key]["support"]) == name]
        result["support"][name] = evaluate(part, rows) if part else None
    return result


def run(path):
    with open(path, "rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != ARCHIVE:
            raise ValueError("Archive digest does not match the protocol")
    start = time.perf_counter()
    awards, counts = prepare(read_archive(path))
    read = time.perf_counter() - start
    start = time.perf_counter()
    forecasts, priors = {}, {}
    for name, equal in (("awards", False), ("recipients_equal", True)):
        forecasts[name], priors[name] = forecast(awards, equal)
    fitted = time.perf_counter() - start
    commitment = {
        "forecast_sha256": digest(forecasts),
        "population": counts,
        "coverage": coverage(awards, forecasts["awards"]),
    }
    seconds = {"read_archive": round(read, 2), "fit_and_forecast_both": round(fitted, 2)}
    return awards, forecasts, priors, commitment, seconds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("commit", "score"))
    parser.add_argument("archive", help="local USAspending contracts ZIP")
    args = parser.parse_args()
    awards, forecasts, priors, commitment, seconds = run(args.archive)
    if args.stage == "commit":
        print(json.dumps(commitment, indent=2))
        return
    if commitment != json.loads((HERE / "transfer-commitment.json").read_text()):
        raise ValueError("Forecasts do not match the commitment")
    start = time.perf_counter()
    result = {"status": "exploratory", "priors_by_fold": priors, **report(awards, forecasts)}
    seconds["score_and_bootstrap"] = round(time.perf_counter() - start, 2)
    print(json.dumps(result | {"seconds": seconds}, indent=2))


if __name__ == "__main__":
    main()
