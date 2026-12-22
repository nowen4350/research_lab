"""Test product families on new FY2026 recipients. Run `fit`, `commit`, then `score`."""

import argparse
import hashlib
import json
import random
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZipFile

import duckdb
import transfer

HERE = Path(__file__).parent
TEST_ARCHIVE = "a0cb7f4f93f40b22c459045dd0a06e138f25b7c19046966f17e6011fbfdedab5"
START, MATURE, CUTOFF = "2025-10-01", "2026-05-01", "2025-07-01"
SEED, SHUFFLES, REPEATS = 20261222, 200, 2000
PULLS = (1, 2, 4, 8, 16, 32, 64, 128, float("inf"))
STRENGTHS = (0.5, 1, 2, 4, 8, 16, 32, 64)
MODELS = ("family", "support", "shuffled", "support_group", "global")

SOURCE = """FROM read_csv(?, header=true, all_varchar=true, delim=',', quote='"', escape='"',
    max_line_size=8000000) WHERE funding_agency_code <> '097'"""
# Forecasting sees no performance field. The recipient state is reduced to a presence flag.
FEATURES = f"""
SELECT contract_award_unique_key, action_date, last_modified_date, recipient_uei,
    recipient_parent_uei, funding_agency_code, product_or_service_code,
    coalesce(recipient_country_code = 'USA' AND recipient_state_code <> '', false)
{SOURCE} AND regexp_full_match(modification_number, '0+')"""
OUTCOMES = f"""
SELECT contract_award_unique_key, regexp_full_match(modification_number, '0+'), action_date,
    contract_transaction_unique_key, recipient_state_code,
    primary_place_of_performance_country_code, primary_place_of_performance_state_code
{SOURCE}"""


def check_archive(path, expected):
    with open(path, "rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError("Archive digest does not match the protocol")


def read(path, query):
    """Stream every CSV member through DuckDB without writing to disk."""

    def member_rows(member):
        command = ["unzip", "-p", path, member]
        with subprocess.Popen(command, stdout=subprocess.PIPE) as source, duckdb.connect() as db:
            rows = db.execute(query, [f"/dev/fd/{source.stdout.fileno()}"]).fetchall()
        if source.returncode:
            raise ValueError(f"unzip failed for {member}")
        return rows

    members = [name for name in ZipFile(path).namelist() if name.endswith(".csv")]
    if not members:
        raise ValueError("No CSV members")
    with ThreadPoolExecutor(3) as pool:
        return sorted((row for part in pool.map(member_rows, members) for row in part), key=str)


def family_of(code):
    return code[:1] if code[0].isalpha() else code[:2]


def band(n):
    return 0 if n == 0 else 1 if n < 5 else 2 if n < 20 else 3


def stratum(n):
    return n if n < 3 else 3 if n < 5 else 4 if n < 10 else 5 if n < 20 else 6


def permute(families, strata, rng):
    """Permute family labels among groups in the same stratum."""
    members = defaultdict(list)
    for group in sorted(families):
        members[strata[group]].append(group)
    result = {}
    for _, groups in sorted(members.items()):
        labels = [families[g] for g in groups]
        rng.shuffle(labels)
        result |= zip(groups, labels, strict=True)
    return result


class Model:
    """Family adjustment on top of a support rate, tuned without the target recipient."""

    def __init__(self, train):
        self.support = Counter(a.group for a in train)
        self.families = {a.group: a.family for a in train}
        per_group = Counter((a.recipient, a.group) for a in train)
        per_recipient = Counter(a.recipient for a in train)
        bands = [band(self.support[a.group] - per_group[a.recipient, a.group]) for a in train]
        cells = defaultdict(lambda: [0.0, 0.0])
        for a, b in zip(train, bands, strict=True):
            for key in (b, "all"):
                cells[key][0] += a.label / per_recipient[a.recipient]
                cells[key][1] += 1 / per_recipient[a.recipient]
        self.overall = cells["all"][0] / cells["all"][1]
        self.rates = [cells[b][0] / cells[b][1] if b in cells else self.overall for b in range(4)]
        # One cell for each recipient and group: successes, residual from support, weight one.
        links = defaultdict(lambda: [0.0, 0.0])
        for a, b in zip(train, bands, strict=True):
            links[a.recipient, a.group][0] += a.label / per_group[a.recipient, a.group]
            links[a.recipient, a.group][1] += (a.label - self.rates[b]) / per_group[
                a.recipient, a.group
            ]
        self.links = dict(links)
        self.groups = defaultdict(lambda: [0.0, 0.0, 0])
        for (_, group), (success, residual) in self.links.items():
            cell = self.groups[group]
            cell[0], cell[1], cell[2] = cell[0] + success, cell[1] + residual, cell[2] + 1
        self.sparse = [
            (a.recipient, a.group, a.label, 1 / per_recipient[a.recipient], b)
            for a, b in zip(train, bands, strict=True)
            if b < 2
        ]
        self.real = self.tune(self.families)
        self.plain = self.tune(self.families, pulls=(float("inf"),))
        rng = random.Random(SEED)
        strata = {g: stratum(n) for g, n in self.support.items()}
        self.shuffles = [self.tune(permute(self.families, strata, rng)) for _ in range(SHUFFLES)]

    def tune(self, families, pulls=PULLS):
        """Return family sums and the strengths with the least leave-one-cluster-out loss."""
        sums, own = defaultdict(lambda: [0.0, 0]), defaultdict(lambda: [0.0, 0])
        for (recipient, group), (_, residual) in self.links.items():
            for cell in (sums[families[group]], own[recipient, families[group]]):
                cell[0], cell[1] = cell[0] + residual, cell[1] + 1
        rows = []
        for recipient, group, label, weight, b in self.sparse:
            success, residual, n = self.groups[group]
            link = self.links[recipient, group]
            total, mine = sums[families[group]], own[recipient, families[group]]
            # Remove the target group, then this recipient's awards in other groups.
            other = total[0] - residual - mine[0] + link[1]
            count = total[1] - n - mine[1] + 1
            rows.append((success - link[0], n - 1, self.rates[b], other, count, label, weight))
        best = None
        for pull in pulls:
            priors = [
                (k, n, min(0.99, max(0.01, rate + other / (count + pull))), y, w)
                for k, n, rate, other, count, y, w in rows
            ]
            for strength in STRENGTHS:
                loss = sum(
                    w * ((k + strength * prior) / (n + strength) - y) ** 2
                    for k, n, prior, y, w in priors
                )
                if best is None or loss < best[0]:
                    best = (loss, pull, strength)
        total = sum(row[-1] for row in rows)
        loss = best[0] / total if total else 0
        return {
            "families": families,
            "sums": dict(sums),
            "pull": best[1],
            "strength": best[2],
            "loss": loss,
        }

    def predict(self, fitted, group, family):
        success, residual, n = self.groups.get(group, (0, 0, 0))
        # A seen group keeps its assigned family, so it is always removed from its own estimate.
        family = fitted["families"].get(group, family)
        total = fitted["sums"].get(family, (0, 0))
        other, count = total[0] - residual, total[1] - n
        rate = self.rates[band(self.support[group])]
        prior = min(0.99, max(0.01, rate + other / (count + fitted["pull"])))
        return (success + fitted["strength"] * prior) / (n + fitted["strength"])

    def summary(self):
        weight = sum(row[3] for row in self.sparse)
        support = sum(w * (self.rates[b] - y) ** 2 for _, _, y, w, b in self.sparse) / weight
        losses = [s["loss"] for s in self.shuffles]
        state = json.dumps(
            [self.rates, self.real, self.plain, self.shuffles], sort_keys=True, default=str
        )
        return {
            "support_rates": [round(x, 4) for x in self.rates],
            "global_rate": round(self.overall, 4),
            "family_pull": str(self.real["pull"]),
            "group_strength": self.real["strength"],
            "support_group_strength": self.plain["strength"],
            "development_awards": len(self.sparse),
            "development_brier": {
                "family": round(self.real["loss"], 4),
                "support_group": round(self.plain["loss"], 4),
                "support": round(support, 4),
                "shuffled_mean": round(sum(losses) / len(losses), 4),
                "shuffles_at_or_below_family": sum(x <= self.real["loss"] for x in losses),
            },
            "model_sha256": hashlib.sha256(state.encode()).hexdigest(),
        }


def training(path):
    """Read FY2025 and fit the main model and the vintage check."""
    check_archive(path, transfer.ARCHIVE)
    rows = transfer.read_archive(path)
    awards, counts = transfer.prepare(rows)
    labeled = [a for a in awards if a.label is not None]
    early = [a for a in labeled if a.date < CUTOFF and (a.modified or "9")[:10] < START]
    models = {"main": Model(labeled), "vintage": Model(early)}
    summary = {
        "population": counts,
        "train_awards": len(labeled),
        "train_recipients": len({a.recipient for a in labeled}),
        "train_edited_since_test_start": sum((a.modified or "9")[:10] >= START for a in labeled),
        "vintage_train_awards": len(early),
        "models": {name: model.summary() for name, model in models.items()},
    }
    return rows, models, summary


def select(old, new):
    """Keep first actions to recipient clusters absent from FY2025. Features only."""
    counts = Counter(first_actions=len(new))
    seen, copies = {row[0] for row in old}, Counter(row[0] for row in new)
    cluster = transfer.related([row for row in [*old, *new] if row[3]])
    known = {cluster[row[3]] for row in old if row[3]}
    result = []
    for row in new:
        if row[0] in seen:
            counts["award_in_fy2025"] += 1
        elif copies[row[0]] > 1:
            counts["repeated_first_action"] += 1
        elif row[1] < START:
            counts["before_test"] += 1
        elif not row[3] or not row[6]:
            counts["missing_recipient_or_code"] += 1
        elif not row[7]:
            counts["recipient_not_in_us_state"] += 1
        elif cluster[row[3]] in known:
            counts["recipient_cluster_in_fy2025"] += 1
        else:
            code = row[6]
            key = f"{row[5]}:{code}"
            result.append(
                transfer.Award(row[0], row[1], row[2], cluster[row[3]], key, family_of(code), None)
            )
    counts["forecast"] = len(result)
    return result, dict(counts)


def forecast(model, awards):
    unseen = {a.group: a.family for a in awards if a.group not in model.families}
    rng = random.Random(SEED + 1)
    relabeled = [permute(unseen, dict.fromkeys(unseen, 0), rng) for _ in model.shuffles]
    groups = {}
    for group, family in {a.group: a.family for a in awards}.items():
        n = model.support[group]
        groups[group] = {
            "support": n,
            "family": model.predict(model.real, group, family),
            "support_rate": model.rates[band(n)],
            "support_group": model.predict(model.plain, group, family),
            "global": model.overall,
            "shuffled": [
                model.predict(fitted, group, labels.get(group, family))
                for fitted, labels in zip(model.shuffles, relabeled, strict=True)
            ],
        }
    return {a.key: groups[a.group] for a in awards}


def digest(forecasts):
    result = hashlib.sha256()
    for name, rows in sorted(forecasts.items()):
        for key, row in sorted(rows.items()):
            values = [row[k] for k in ("family", "support_rate", "support_group", "global")]
            text = " ".join(f"{p:.9f}" for p in [*values, *row["shuffled"]])
            result.update(f"{name} {key} {row['support']} {text}\n".encode())
    return result.hexdigest()


def losses(row, label):
    shuffled = [(p - label) ** 2 for p in row["shuffled"]]
    return (
        (row["family"] - label) ** 2,
        (row["support_rate"] - label) ** 2,
        sum(shuffled) / len(shuffled),
        (row["support_group"] - label) ** 2,
        (row["global"] - label) ** 2,
    )


def intervals(units):
    """Bootstrap paired differences over units of (weighted loss sums, weight)."""
    rng = random.Random(SEED)
    draws = []
    for _ in range(REPEATS):
        drawn = rng.choices(units, k=len(units))
        weight = sum(w for _, w in drawn)
        draws.append([sum(s[i] for s, _ in drawn) / weight for i in range(len(MODELS))])
    result = {}
    for i, name in enumerate(MODELS[1:], 1):
        delta = sorted(d[0] - d[i] for d in draws)
        edge = [delta[int(REPEATS * 0.025)], delta[int(REPEATS * 0.975) - 1]]
        result[name] = [round(x, 4) for x in edge]
    return result


def evaluate(awards, rows, equal=True):
    """Score labeled awards. `equal` gives each recipient cluster the same weight."""
    if not awards:
        return None
    size = Counter(a.recipient for a in awards)
    weights = [1 / size[a.recipient] if equal else 1 for a in awards]
    total = sum(weights)

    def collect(field):
        units = defaultdict(lambda: ([0.0] * len(MODELS), [0.0]))
        for a, w in zip(awards, weights, strict=True):
            sums, weight = units[getattr(a, field)]
            weight[0] += w
            for i, loss in enumerate(losses(rows[a.key], a.label)):
                sums[i] += w * loss
        return [(units[key][0], units[key][1][0]) for key in sorted(units)]

    units = collect("recipient")
    brier = [sum(s[i] for s, _ in units) / total for i in range(len(MODELS))]
    shuffled = [
        sum(
            w * (rows[a.key]["shuffled"][i] - a.label) ** 2
            for a, w in zip(awards, weights, strict=True)
        )
        / total
        for i in range(len(rows[awards[0].key]["shuffled"]))
    ]
    below = sum(x <= brier[0] for x in shuffled)
    recipient_ci, family_ci = intervals(units), intervals(collect("family"))
    return {
        "awards": len(awards),
        "recipients": len(size),
        "groups": len({a.group for a in awards}),
        "families": len({a.family for a in awards}),
        "largest_recipient_award_share": round(max(size.values()) / len(awards), 4),
        "observed": round(
            sum(a.label * w for a, w in zip(awards, weights, strict=True)) / total, 4
        ),
        "brier": {name: round(x, 4) for name, x in zip(MODELS, brier, strict=True)},
        "shuffles_at_or_below_family": below,
        "shuffle_p": round((1 + below) / (1 + len(shuffled)), 4),
        "family_minus": {
            name: {
                "brier": round(brier[0] - brier[i], 4),
                "recipient_bootstrap_95": recipient_ci[name],
                "family_bootstrap_95": family_ci[name],
            }
            for i, name in enumerate(MODELS[1:], 1)
        },
    }


def bounds(awards, rows):
    """Bound recipient-equal differences over all labels for missing places."""
    size = Counter(a.recipient for a in awards)
    result = {}
    for i in (1, 2):
        ends = [0.0, 0.0]
        for a in awards:
            labels = (0, 1) if a.label is None else (a.label,)
            values = [losses(rows[a.key], y) for y in labels]
            values = [(v[0] - v[i]) / size[a.recipient] for v in values]
            ends = [ends[0] + min(values), ends[1] + max(values)]
        result[MODELS[i]] = [round(x / len(size), 4) for x in ends]
    return result


def attach(awards, actions):
    """Add first-action labels, drop awards known to be abroad and count later changes."""
    first, latest = {}, {}
    wanted = {a.key for a in awards}
    for row in actions:
        if row[0] in wanted:
            if row[1]:
                first[row[0]] = row
            if row[0] not in latest or (row[2], row[3]) > (latest[row[0]][2], latest[row[0]][3]):
                latest[row[0]] = row

    def label(row):
        return int(row[4] == row[6]) if row[4] and row[5] == "USA" and row[6] else None

    result, abroad, changed, later = [], [], 0, 0
    for a in awards:
        row = first[a.key]
        if row[5] and row[5] != "USA":
            abroad.append(a)
            continue
        result.append(a._replace(label=label(row)))
        later += latest[a.key] != row
        changed += label(latest[a.key]) != label(row)
    return result, abroad, {"with_later_action": later, "label_changed_by_latest": changed}


def report(awards, abroad, forecasts):
    rows = forecasts["main"]
    sparse = [a for a in awards if rows[a.key]["support"] < 5]
    labeled = [a for a in awards if a.label is not None]
    primary = [a for a in sparse if a.label is not None]
    result = evaluate(primary, rows)
    deltas = [result["family_minus"][name] for name in ("support", "shuffled")]
    early = forecasts["vintage"]
    support = {}
    for b, name in enumerate(transfer.SUPPORT):
        part = [a for a in awards if band(rows[a.key]["support"]) == b]
        support[name] = {
            "eligible": len(part),
            "missing_label": sum(a.label is None for a in part),
            "abroad": sum(band(rows[a.key]["support"]) == b for a in abroad),
            "score": evaluate([a for a in part if a.label is not None], rows),
        }
    return {
        "supported": all(d["recipient_bootstrap_95"][1] < 0 for d in deltas),
        "primary": result,
        "missing_label_bounds": bounds(sparse, rows),
        "award_weighted": evaluate(primary, rows, equal=False),
        "through_april": evaluate([a for a in primary if a.date < MATURE], rows),
        "vintage_training": evaluate([a for a in labeled if early[a.key]["support"] < 5], early),
        "support": support,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "commit", "score"))
    parser.add_argument("train", help="FY2025 contracts ZIP")
    parser.add_argument("test", nargs="?", help="FY2026 contracts ZIP")
    args = parser.parse_args()
    if (args.stage == "fit") == bool(args.test):
        parser.error("commit and score need both archives; fit takes FY2025 only")
    old, models, summary = training(args.train)
    if args.stage == "fit":
        print(json.dumps(summary, indent=2))
        return
    if summary != json.loads((HERE / "holdout-model.json").read_text()):
        raise ValueError("The FY2025 fit does not match the committed fit")
    check_archive(args.test, TEST_ARCHIVE)
    awards, counts = select(old, read(args.test, FEATURES))
    forecasts = {name: forecast(model, awards) for name, model in models.items()}
    commitment = {
        "forecast_sha256": digest(forecasts),
        "population": counts,
        "recipients": len({a.recipient for a in awards}),
        "last_action": max(a.date for a in awards),
        "edited_90_days_after_action": sum(
            duckdb.execute(
                "SELECT count(*) FROM unnest(?::VARCHAR[], ?::VARCHAR[]) t(a, b)"
                " WHERE CAST(left(b, 10) AS DATE) - CAST(a AS DATE) >= 90",
                [[a.date for a in awards], [a.modified for a in awards]],
            ).fetchone()
        ),
        "support": dict(
            zip(
                transfer.SUPPORT,
                (
                    sum(band(row["support"]) == b for row in forecasts["main"].values())
                    for b in range(4)
                ),
                strict=True,
            )
        ),
    }
    if args.stage == "commit":
        print(json.dumps(commitment, indent=2))
        return
    if commitment != json.loads((HERE / "holdout-commitment.json").read_text()):
        raise ValueError("Forecasts do not match the commitment")
    labeled, abroad, revisions = attach(awards, read(args.test, OUTCOMES))
    print(json.dumps({"revisions": revisions, **report(labeled, abroad, forecasts)}, indent=2))


if __name__ == "__main__":
    main()
