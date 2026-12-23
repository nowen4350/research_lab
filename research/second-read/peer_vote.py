"""Compare a second human opinion with the recorded AI-assisted reread at equal reader time.

Exploratory. The outcomes were already scored in this study. Fixed before running this file:
the primary queue is the least certain first reads (it needs no AI) at 20 minutes per reader.
The contrast across two different queues was added after seeing the first output.
Only aggregates leave this process.
"""

import argparse
import json
from collections import defaultdict
from dataclasses import dataclass, replace
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from random import Random
from statistics import fmean, quantiles

from cxr_replay import Pair, read_pairs, read_peers, rounded
from selection import FINDING, HERE, ROOT, First, connect, freeze, tie

FIELDS = ("false_negative", "false_positive", "corrections", "reversals", "reads", "minutes")
RULES = ("uncertainty", "gap", "uniform")
WEIGHTS = (1, 3, 10)
PRIMARY = 20
SAVED = HERE / "peer-vote.json"
type Vector = tuple[float, ...]


@dataclass(frozen=True)
class Peer:
    reader: str
    score: float
    minutes: float


@dataclass(frozen=True)
class Case:
    pair: Pair
    peers: tuple[Peer, ...]


def load_peers(db, readers):
    """Named version of read_peers with times. Two missing times take the cohort mean."""
    records = db.execute(
        """
        SELECT patient_id, with_ch, uid_clean, probability, active_time
        FROM reads WHERE design = 1 AND NOT with_ai AND pathology = ?
        AND treatment IN ('IN_NAI', 'NIN_NAI') AND visible AND round > 8
        ORDER BY uid_clean, patient_id
        """,
        [FINDING],
    ).fetchall()
    typical = fmean(r[4] for r in records if r[4] is not None)
    pools = defaultdict(list)
    for film, history, reader, score, seconds in records:
        seconds = typical if seconds is None else seconds
        pools[film, history].append(Peer(reader, score, seconds / 60))
    votes = {k: tuple(p.score >= 0.5 for p in v) for k, v in pools.items()}
    if votes != read_peers(db, readers):
        raise ValueError("Peer votes differ from the published replay")
    return {k: tuple(v) for k, v in pools.items()}, sum(r[4] is None for r in records)


def outcome(before, after, positive, reads=0.0, minutes=0.0) -> Vector:
    """Expected change from keeping the first call, given the chance of a positive final call."""
    wrong = before != positive
    change = 1 - after if before else after
    gain = change if wrong else -change
    return (
        -gain if positive else 0.0,
        0.0 if positive else -gain,
        change if wrong else 0.0,
        0.0 if wrong else change,
        reads,
        minutes,
    )


def reread(case, cutoff=0.5) -> Vector:
    p = case.pair
    return outcome(p.initial >= cutoff, float(p.again >= cutoff), p.positive, 1.0, p.seconds / 60)


def flip(case, cutoff=0.5, weight=None):
    """Chance that two distinct peers both oppose the first call. Pair mass is a product."""
    initial = case.pair.initial >= cutoff
    total = squares = against = against_sq = 0.0
    for peer in case.peers:
        w = 1.0 if weight is None else weight[peer.reader]
        total += w
        squares += w * w
        if (peer.score >= cutoff) != initial:
            against += w
            against_sq += w * w
    return (against * against - against_sq) / (total * total - squares)


def vote(case, cutoff=0.5) -> Vector:
    """Second peer, then a distinct third on conflict. Exact expectation over ordered pairs."""
    initial = case.pair.initial >= cutoff
    n = len(case.peers)
    time = sum(p.minutes for p in case.peers)
    opposed = [p.minutes for p in case.peers if (p.score >= cutoff) != initial]
    third = len(opposed) / n
    # On conflict the third reader is uniform over everyone except the opposing second.
    minutes = time / n + sum(time - m for m in opposed) / (n * (n - 1))
    change = flip(case, cutoff)
    after = 1 - change if initial else change
    return outcome(initial, after, case.pair.positive, 1 + third, minutes)


def ranks(cases, rule):
    """Zero-based place in each reader's queue. Uses only the first read and the AI estimate."""
    return queue(tuple(c.pair.first for c in cases), rule)


@lru_cache(maxsize=8)
def queue(firsts: tuple[First, ...], rule):
    blocks = defaultdict(list)
    for i, r in enumerate(firsts):
        blocks[r.reader].append((i, r))

    def order(item):
        r = item[1]
        if rule == "gap":
            return -abs(r.human - r.ai), tie(r.key)
        return abs(r.human - Decimal("0.5")), tie(r.key)

    place = [0] * len(firsts)
    for block in blocks.values():
        for n, (i, _) in enumerate(sorted(block, key=order)):
            place[i] = n
    return tuple(place)


def shares(cases, rule, k):
    """Chance that each film is sent when readers send their first k. A fraction is a lottery."""
    if rule == "uniform":
        sizes = defaultdict(int)
        for c in cases:
            sizes[c.pair.first.reader] += 1
        return [min(1.0, k / sizes[c.pair.first.reader]) for c in cases]
    return [min(1.0, max(0.0, k - place)) for place in ranks(cases, rule)]


def total(vectors, share):
    return tuple(
        sum(s * v[j] for v, s in zip(vectors, share, strict=True)) for j in range(len(FIELDS))
    )


def afford(cases, rule, costs, budget):
    """Same queue length for every reader, spending the pooled budget in expectation."""
    if rule == "uniform":
        low, high = 0.0, float(len(cases))
        if sum(costs) <= budget:
            return high
        for _ in range(50):
            middle = (low + high) / 2
            spent = sum(s * c for s, c in zip(shares(cases, rule, middle), costs, strict=True))
            low, high = (middle, high) if spent <= budget else (low, middle)
        return low
    # Spending is linear between consecutive queue places.
    place = ranks(cases, rule)
    levels = [0.0] * (max(place) + 1)
    for n, cost in zip(place, costs, strict=True):
        levels[n] += cost
    for k, cost in enumerate(levels):
        if cost > budget:
            return k + budget / cost
        budget -= cost
    return float(len(levels))


def errors(vector, weight):
    return weight * vector[0] + vector[1]


def tie_weight(change):
    """Extra positives equal to one miss at which two options tie. None if one is no worse."""
    misses, alarms = change["false_negative"], change["false_positive"]
    return -alarms / misses if misses * alarms < 0 else None


def handling(cases, vectors, budget, target, weight, rule):
    """Extra minutes per outside read at which the vote stops beating the reread."""
    for tenth in range(301):
        h = tenth / 10
        k = afford(cases, rule, [v[5] + h * v[4] for v in vectors], budget)
        if errors(total(vectors, shares(cases, rule, k)), weight) >= target:
            return h
    return None


def cell(case, cutoff=0.5):
    first = case.pair.initial >= cutoff
    ai = float(case.pair.first.ai) >= cutoff
    return f"first_{'pos' if first else 'neg'}_ai_{'pos' if ai else 'neg'}"


def start(cases, cutoff=0.5):
    calls = [(c.pair.initial >= cutoff, c.pair.positive) for c in cases]
    return {
        "reads": len(cases),
        "false_negative": sum(y and not x for x, y in calls),
        "false_positive": sum(x and not y for x, y in calls),
    }


def final(cases, vector, cutoff=0.5):
    """Totals after acting, with untouched first calls included in the errors."""
    base = start(cases, cutoff)
    row = dict(zip(FIELDS, vector, strict=True))
    for k in ("false_negative", "false_positive"):
        row[k] += base[k]
    return row


def capped(case, limit):
    pair = replace(case.pair, seconds=min(case.pair.seconds, 60 * limit))
    peers = tuple(replace(p, minutes=min(p.minutes, limit)) for p in case.peers)
    return Case(pair, peers)


def compare(cases, budget, rule, cutoff=0.5, unit="minutes"):
    j = FIELDS.index(unit)
    out = {}
    for name, action in (("reread", reread), ("vote", vote)):
        vectors = [action(c, cutoff) for c in cases]
        k = afford(cases, rule, [v[j] for v in vectors], budget)
        share = shares(cases, rule, k)
        out[name] = {
            "films_sent": sum(share),
            **final(cases, total(vectors, share), cutoff),
        }
    out["vote_minus_reread"] = {
        f: out["vote"][f] - out["reread"][f] for f in ("false_negative", "false_positive")
    }
    out["tie_miss_weight"] = tie_weight(out["vote_minus_reread"])
    return out


def resample(cases, contrasts, repetitions=1000, seed=1701):
    """Exponential weights on first readers, films and peers. Queues and budgets stay fixed.

    A contrast holds signed shares of the vote and of the reread for each film.
    """
    rng = Random(seed)
    readers = sorted({c.pair.first.reader for c in cases})
    films = sorted({c.pair.first.film for c in cases})
    peers = sorted({p.reader for c in cases for p in c.peers})
    again = [sum(reread(c)[:2]) for c in cases]
    # A correction lowers the count for its own kind of error and a reversal raises it.
    sign = [-1 if (c.pair.initial >= 0.5) != c.pair.positive else 1 for c in cases]
    sparse = {
        name: [
            [
                (i, h, r * again[i])
                for i, (h, r) in enumerate(zip(human, own, strict=True))
                if (h or r) and cases[i].pair.positive == positive
            ]
            for positive in (True, False)
        ]
        for name, (human, own) in contrasts.items()
    }
    draws = defaultdict(list)
    for _ in range(repetitions):
        rw, fw, pw = ({x: rng.expovariate(1) for x in group} for group in (readers, films, peers))
        weights = [rw[c.pair.first.reader] * fw[c.pair.first.film] for c in cases]
        scale = len(cases) / sum(weights)
        weights = [w * scale for w in weights]
        human = [s * flip(c, weight=pw) for c, s in zip(cases, sign, strict=True)]
        for name, sides in sparse.items():
            fn, fp = (sum(weights[i] * (h * human[i] + r) for i, h, r in side) for side in sides)
            draws[name, "false_negative"].append(fn)
            draws[name, "false_positive"].append(fp)
            for w in WEIGHTS:
                draws[name, f"weighted_{w}"].append(w * fn + fp)
    result = defaultdict(dict)
    for (name, field), values in draws.items():
        cut = quantiles(values, n=40, method="inclusive")
        result[name][field] = [cut[0], cut[-1]]
    return dict(result)


def validate(everyone, cases, saved):
    """Reproduce the published totals before reporting anything new."""
    ones = [1.0] * len(cases)
    human = final(cases, total([vote(c) for c in cases], ones))
    old = saved["two_plus_tiebreak"]
    checks = {
        "eligible": len(cases),
        "excluded": len(everyone) - len(cases),
        "initial_errors": sum(start(cases)[k] for k in ("false_negative", "false_positive")),
        "third_reads": human["reads"] - len(cases),
        **{k: human[k] for k in ("corrections", "reversals", "false_negative", "false_positive")},
    }
    again = final(everyone, total([reread(c) for c in everyone], [1.0] * len(everyone)))
    pairs = [(v, old[k]) for k, v in checks.items()]
    pairs += [
        (again[k], saved["policies"]["all"][k])
        for k in ("corrections", "reversals", "false_negative", "false_positive")
    ]
    pairs.append((again["minutes"] * 60, saved["policies"]["all"]["seconds"]))
    if any(abs(a - b) > 1e-5 for a, b in pairs):
        raise ValueError("Totals differ from results.json")
    return len(pairs)


def analyse(everyone, saved, repetitions=1000):
    cases = [c for c in everyone if len(c.peers) >= 2]
    matched = validate(everyone, cases, saved)
    ones = [1.0] * len(cases)
    again, human = [reread(c) for c in cases], [vote(c) for c in cases]
    readers = sorted({c.pair.first.reader for c in cases})
    n = len(readers)
    budgets = {
        str(m): {rule: compare(cases, m * n, rule) for rule in RULES} for m in (10, PRIMARY, 40)
    }

    zeros = [0.0] * len(cases)
    contrasts, chosen, primary = {}, {}, {}
    for rule in RULES:
        plans = [
            shares(cases, rule, afford(cases, rule, [v[5] for v in vectors], PRIMARY * n))
            for vectors in (again, human)
        ]
        chosen[rule] = plans
        contrasts[rule] = plans[1], [-s for s in plans[0]]
        by_reader = defaultdict(float)
        for c, a, b, s, t in zip(cases, again, human, *plans, strict=True):
            by_reader[c.pair.first.reader] += t * errors(b, 1) - s * errors(a, 1)
        whole = sum(by_reader.values())
        primary[rule] = {
            "readers_vote_better": sum(v < -1e-9 for v in by_reader.values()),
            "readers_reread_better": sum(v > 1e-9 for v in by_reader.values()),
            "leave_one_reader_out": [
                min(whole - v for v in by_reader.values()),
                max(whole - v for v in by_reader.values()),
            ],
        }
        if rule != "uniform":
            target = total(again, plans[0])
            primary[rule]["break_even_handling_minutes"] = {
                str(w): handling(cases, human, PRIMARY * n, errors(target, w), w, rule)
                for w in WEIGHTS
            }
    queue_vote, queue_reread = chosen["uncertainty"][1], chosen["gap"][0]
    contrasts["uncertain_vote_vs_first"] = queue_vote, zeros
    contrasts["uncertain_reread_vs_first"] = zeros, chosen["uncertainty"][0]
    contrasts["gap_reread_vs_first"] = zeros, queue_reread
    contrasts["uncertain_vote_vs_gap_reread"] = queue_vote, [-s for s in queue_reread]
    # Same films, both actions, ignoring cost: where does each one change calls?
    masks = {"all_films": ones}
    names = sorted({cell(c) for c in cases})
    for name in names:
        masks[name] = [float(cell(c) == name) for c in cases]
    contrasts |= {name: (mask, [-m for m in mask]) for name, mask in masks.items()}
    ranges = resample(cases, contrasts, repetitions)
    cells = {}
    for name in ["all_films", *names]:
        inside = [c for c in cases if name in ("all_films", cell(c))]
        mask = masks[name]
        cells[name] = {
            "first": start(inside),
            "reread": final(inside, total(again, mask)),
            "vote": final(inside, total(human, mask)),
            "vote_minus_reread_95": ranges[name],
        }
    for rule in RULES:
        primary[rule]["vote_minus_reread_95"] = ranges[rule]

    others = {
        name: {
            **dict(
                zip(
                    ("false_negative", "false_positive"),
                    (a + b for a, b in zip(total(human, h), total(again, r), strict=True)),
                    strict=False,
                )
            ),
            "range_95": ranges[name],
        }
        for name, (h, r) in contrasts.items()
        if "_vs_" in name
    }
    for row in others.values():
        row["tie_miss_weight"] = tie_weight(row)

    limited = [capped(c, 10) for c in cases]
    return {
        "published_totals_matched": matched,
        "readers": n,
        "films": len({c.pair.first.film for c in cases}),
        "peers": len({p.reader for c in cases for p in c.peers}),
        "first": start(cases),
        "same_films": cells,
        "minutes_per_reader": budgets,
        "at_20_minutes": primary,
        "other_contrasts_at_20_minutes": others,
        "sensitivity_uncertainty": {
            "cap_10_minutes_per_read": compare(limited, PRIMARY * n, "uncertainty"),
            "ten_human_reads_per_reader": compare(cases, 10 * n, "uncertainty", unit="reads"),
            "cutoff_0.4": compare(cases, PRIMARY * n, "uncertainty", 0.4),
            "cutoff_0.6": compare(cases, PRIMARY * n, "uncertainty", 0.6),
        },
        "repetitions": repetitions,
    }


def run(root):
    with connect(root) as db:
        rows, _, _ = freeze(db)
        pairs = read_pairs(db, rows)
        pools, missing = load_peers(db, {r.reader for r in rows})
    everyone = [Case(p, pools.get((p.first.film, p.first.history), ())) for p in pairs]
    result = analyse(everyone, json.loads((HERE / "results.json").read_bytes()))
    return rounded({"peer_times_imputed": missing, **result})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--check", action="store_true", help="Compare with the saved aggregates")
    args = parser.parse_args()
    out = run(args.root)
    if args.check:
        if out != json.loads(SAVED.read_bytes()):
            raise SystemExit("Peer vote comparison differs from the saved aggregates")
        print(
            f"Matched {out['first']['reads']} first reads, {out['peers']} peers, "
            f"{out['published_totals_matched']} published totals and "
            f"{out['repetitions']} resamples."
        )
    else:
        print(json.dumps(out, indent=2))
