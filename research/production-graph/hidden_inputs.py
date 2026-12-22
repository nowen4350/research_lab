"""Forecast documented input triples using only the output's industry."""

import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

from data import marts
from data.collections import cache

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "input-protocol.md"
LOCK = HERE / "input-lock.json"
SOURCE = HERE.parents[1] / "data/collections/uslci-v1.json"
POLICIES = {"global": None, "industry": 0, "pooled": 4, "weak": 1, "strong": 16}


def heldout(product):
    return int(hashlib.sha256(f"inputs-1/{product}".encode()).hexdigest(), 16) % 3 == 0


def read_links(db, products):
    wanted = {p: set() for p in products}
    rows = db.execute(
        """SELECT * FROM links WHERE product IN (SELECT unnest(?))""", [list(products)]
    ).fetchall()
    for product, flow, prop, units in rows:
        wanted[product].add((flow, prop, units))
    return {p: frozenset(x) for p, x in wanted.items()}


def frequencies(groups, sets, vocabulary, strength):
    total = Counter()
    n = Counter(groups)
    by_group = defaultdict(Counter)
    for group, inputs in zip(groups, sets, strict=True):
        total.update(inputs)
        by_group[group].update(inputs)
    prior = [total[x] / len(sets) for x in vocabulary]
    rates = {"": prior}
    if strength is not None:
        for group in sorted(n):
            rates[group] = [
                (by_group[group][x] + strength * p) / (n[group] + strength)
                for x, p in zip(vocabulary, prior, strict=True)
            ]
    return rates


def predict(train, test, observations, permutations=199):
    if not train or not test or (train.keys() & test.keys()) or train.keys() != observations.keys():
        raise ValueError("Expected disjoint test outputs and exactly the training outcomes")
    products = sorted(train)
    groups = [train[p] for p in products]
    sets = [observations[p] for p in products]
    vocab = sorted(set().union(*sets))
    if not vocab:
        raise ValueError("No training triples")

    def make(strength):
        rates = frequencies(groups, sets, vocab, strength)
        # One vector per industry is sufficient for the complete prediction.
        return {g: rates.get(g, rates[""]) for g in sorted(set(test.values()))}

    predictions = {k: make(v) for k, v in POLICIES.items()}
    rng = random.Random(488)
    for i in range(permutations):
        rng.shuffle(sets)
        predictions[f"shuffle-{i}"] = make(4)
    return vocab, predictions


def paired_ci(deltas, test, draws=2000):
    blocks = defaultdict(list)
    for p in sorted(test):
        blocks[test[p]].append(deltas[p])
    keys = sorted(blocks)
    rng = random.Random(132)
    estimates = sorted(
        fmean(v for g in rng.choices(keys, k=len(keys)) for v in blocks[g]) for _ in range(draws)
    )
    return [
        round(v, 6)
        for v in (fmean(deltas.values()), estimates[draws // 40], estimates[-(draws // 40) - 1])
    ]


def ratio(n, d):
    return round(n / d, 6) if d else None


def evaluate(vocab, rates, groups, targets):
    losses = {}
    high = correct = hits = empty = positives = 0
    bins = [[0, 0, 0.0] for _ in range(5)]
    for p in sorted(groups):
        prob = rates[groups[p]]
        actual = [int(x in targets[p]) for x in vocab]
        positives += len(targets[p])
        order = sorted(range(len(vocab)), key=prob.__getitem__, reverse=True)
        hits += sum(actual[i] for i in order[:5])
        empty += int(max(prob) < 0.5)
        losses[p] = sum((a - b) ** 2 for a, b in zip(prob, actual, strict=True))
        for a, b in zip(prob, actual, strict=True):
            row = bins[min(4, int(a * 5))]
            row[0] += 1
            row[1] += b
            row[2] += a
            if a >= 0.5:
                high += 1
                correct += b
    return losses, {
        "loss": round(fmean(losses.values()), 6) if losses else None,
        "hits": hits,
        "slots": min(len(vocab), 5) * len(groups),
        "precision_at_five": ratio(hits, min(len(vocab), 5) * len(groups)),
        "recall_at_five": ratio(hits, positives),
        "abstentions": empty,
        "high_leads": high,
        "precision_at_half": ratio(correct, high),
        "calibration_n_predicted_recorded": [
            [n, ratio(total, n), ratio(y, n)] for n, y, total in bins
        ],
    }


def score(test, train_inputs, targets, vocab, predictions):
    if test.keys() != targets.keys() or not test:
        raise ValueError("Incomplete test")
    loss, policy = {}, {}
    for name in POLICIES:
        loss[name], policy[name] = evaluate(vocab, predictions[name], test, targets)
    ci = {
        k: paired_ci({p: loss["pooled"][p] - loss[k][p] for p in test}, test)
        for k in ("global", "industry")
    }
    shuffles = [
        fmean(evaluate(vocab, r, test, targets)[0].values())
        for k, r in predictions.items()
        if k.startswith("shuffle-")
    ]
    seen = set(train_inputs.values())
    vocab_set = set(vocab)
    secondary = {}
    for name, include in {
        "nonduplicate": {p: g for p, g in test.items() if targets[p] not in seen},
        "electronics": {p: g for p, g in test.items() if g.startswith("334")},
    }.items():
        secondary[name] = {
            "n": len(include),
            "loss": {
                k: evaluate(vocab, predictions[k], include, targets)[1]["loss"] for k in POLICIES
            },
        }
    return {
        "products": len(test),
        "industries": len(set(test.values())),
        "empty": sum(not x for x in targets.values()),
        "positive_links": sum(map(len, targets.values())),
        "unseen_links": sum(len(x - vocab_set) for x in targets.values()),
        "pooled_minus": ci,
        "supported": all(x[2] < 0 for x in ci.values()),
        "mean_shuffle_loss": round(fmean(shuffles), 6),
        "shuffles_at_least_as_good": sum(x <= fmean(loss["pooled"].values()) for x in shuffles),
        "policies": policy,
        "secondary": secondary,
    }


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def run(cache_root, freeze=False):
    with marts.connect() as db:
        cache.attach(db, cache_root, json.loads(SOURCE.read_text()))
        db.execute((HERE / "inputs.sql").read_text())
        outputs = dict(db.sql("SELECT product, industry FROM products ORDER BY product").fetchall())
        train = {p: g for p, g in outputs.items() if not heldout(p)}
        test = {p: g for p, g in outputs.items() if heldout(p)}
        observations = read_links(db, train)
        vocab, predictions = predict(train, test, observations)
        lock = {
            "protocol_sha256": hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
            "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            "forecast_sha256": digest([train, test, vocab, predictions]),
            "train": len(train),
            "test": len(test),
            "vocabulary": len(vocab),
            "permutations": len(predictions) - len(POLICIES),
        }
        if freeze:
            return lock
        if json.loads(LOCK.read_text()) != lock:
            raise ValueError("Inputs or predictions changed before scoring")
        return score(test, observations, read_links(db, test), vocab, predictions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--freeze", action="store_true")
    opts = parser.parse_args()
    print(json.dumps(run(opts.cache, opts.freeze), indent=2, sort_keys=True))
