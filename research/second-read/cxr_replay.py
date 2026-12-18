"""Replay the locked allocations. Only aggregate scores leave this process."""

import argparse
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import permutations
from pathlib import Path
from random import Random
from statistics import fmean, quantiles

from selection import BUDGET, FINDING, HERE, ROOT, First, Key, connect, freeze, tie


@dataclass(frozen=True)
class Pair:
    first: First
    again: float
    seconds: float
    reference: float
    positive: bool

    @property
    def initial(self):
        return float(self.first.human)

    def loss(self, score):
        return (score - self.reference) ** 2

    @property
    def gain(self):
        return self.loss(self.initial) - self.loss(self.again)


def read_pairs(db, rows):
    lookup = {r.key: r for r in rows}
    records = db.execute(
        """
        SELECT uid_clean, patient_id, with_ch, probability, active_time,
               gt_average_us, gt_binary_simple_us, alg_pred
        FROM reads
        WHERE design = 3 AND with_ai AND pathology = ? AND visible AND round BETWEEN 51 AND 100
        ORDER BY uid_clean, patient_id
        """,
        [FINDING],
    ).fetchall()
    refs, pairs = {}, []
    for reader, film, history, prob, seconds, ref, label, ai in records:
        r = lookup.pop((reader, film), None)
        if not r or history != r.history or float(r.ai) != ai:
            raise ValueError("Mismatched first and second reads")
        if not (0 <= prob <= 1 and 0 <= ref <= 1 and math.isfinite(seconds) and seconds >= 0):
            raise ValueError("Invalid probability, panel score or time")
        if label not in (0, 1) or refs.setdefault(film, (ref, label)) != (ref, label):
            raise ValueError("Inconsistent panel reference")
        pairs.append(Pair(r, prob, seconds, ref, bool(label)))
    if lookup or not pairs:
        raise ValueError("Missing second reads")
    return pairs


def read_peers(db, readers):
    records = db.execute(
        """
        SELECT uid_clean, patient_id, with_ch, probability
        FROM reads WHERE design = 1 AND NOT with_ai AND pathology = ?
        AND treatment IN ('IN_NAI', 'NIN_NAI') AND visible AND round > 8
        ORDER BY uid_clean, patient_id
        """,
        [FINDING],
    ).fetchall()
    pools = defaultdict(dict)
    if len(records) != 4770:
        raise ValueError("Unexpected peer coverage")
    for reader, film, history, score in records:
        pool = pools[film, history]
        if reader in pool or reader in readers or not 0 <= score <= 1:
            raise ValueError("Invalid or repeated peer")
        pool[reader] = score >= 0.5
    return {k: tuple(v.values()) for k, v in pools.items()}


def hindsight(pairs, budget):
    """Oracle for the stated loss, allowed to skip detrimental and zero-gain changes."""
    blocks = defaultdict(list)
    for p in pairs:
        if p.gain > 0:
            blocks[p.first.reader].append(p)
    return {
        p.first.key
        for block in blocks.values()
        for p in sorted(block, key=lambda p: (-p.gain, tie(p.first.key)))[:budget]
    }


def score(pairs, selected: set[Key], *, chance=None, ai_only=False):
    """Evaluate fixed choices or a uniform lottery in expectation over the whole slate."""
    out = Counter(
        dict.fromkeys(
            (
                "second_reads",
                "seconds",
                "loss_per_1000",
                "corrections",
                "reversals",
                "false_negative",
                "false_positive",
            ),
            0.0,
        )
    )
    for p in pairs:
        take = int(p.first.key in selected) if chance is None else chance
        out["second_reads"] += take
        out["seconds"] += take * p.seconds
        base = float(p.first.ai) if ai_only else p.initial
        for mass, x in ((1 - take, base), (take, p.again)):
            correct = (x >= 0.5) == p.positive
            was_correct = (p.initial >= 0.5) == p.positive
            out["loss_per_1000"] += 1000 * mass * p.loss(x) / len(pairs)
            # Differences against the unaided call. The AI-only line is a substitution.
            if not correct:
                out["false_negative" if p.positive else "false_positive"] += mass
            if correct != was_correct:
                out["corrections" if correct else "reversals"] += mass
    return dict(out)


def independent_votes(pairs, pools):
    """Uniform ordered draws without replacement. The third vote only costs a read on a tie."""
    totals = Counter(
        dict.fromkeys(
            (
                "eligible",
                "excluded",
                "initial_errors",
                "third_reads",
                "corrections",
                "reversals",
                "shared_errors",
                "false_negative",
                "false_positive",
            ),
            0,
        )
    )
    for p in pairs:
        peers = pools[p.first.film, p.first.history]
        if len(peers) < 2:
            totals["excluded"] += 1
            continue
        totals["eligible"] += 1
        initial = p.initial >= 0.5
        wrong = initial != p.positive
        totals["initial_errors"] += wrong
        mass = 1 / (len(peers) * (len(peers) - 1))
        for second, third in permutations(peers, 2):
            if initial == second:
                final = initial
                if wrong:
                    totals["shared_errors"] += mass
            else:
                totals["third_reads"] += mass
                final = third
            if initial != final:
                totals["corrections" if wrong else "reversals"] += mass
            if final != p.positive:
                totals["false_negative" if p.positive else "false_positive"] += mass
    if not totals["eligible"]:
        raise ValueError("No films with two independent peers")
    return dict(totals)


def stability(diffs: dict[Key, float], repetitions=5000):
    """Paired gain over uniform, resampling crossed reader and film IDs with fixed decisions."""
    readers = sorted({r for r, _ in diffs})
    films = sorted({f for _, f in diffs})
    rng = Random(1701)
    gains = []
    for _ in range(repetitions):
        rw = Counter(rng.choices(readers, k=len(readers)))
        fw = Counter(rng.choices(films, k=len(films)))
        mass = total = 0
        for (reader, film), d in diffs.items():
            w = rw[reader] * fw[film]
            total += w * d
            mass += w
        if not mass:
            raise ValueError("Empty resampled batch")
        gains.append(total / mass)
    cut = quantiles(gains, n=40, method="inclusive")
    return [cut[0], cut[-1]]


def summary(pairs, selected, pools):
    keys = {p.first.key for p in pairs}
    if not pairs or len(keys) != len(pairs):
        raise ValueError("Need distinct pairs")
    rate = BUDGET / 50
    policies = {
        "first": score(pairs, set()),
        "ai": score(pairs, set(), ai_only=True),
        "all": score(pairs, keys),
        "uniform": score(pairs, set(), chance=rate),
        **{name: score(pairs, take) for name, take in selected.items()},
        "hindsight": score(pairs, hindsight(pairs, BUDGET)),
    }
    for result in policies.values():
        result["gain_per_1000"] = policies["first"]["loss_per_1000"] - result["loss_per_1000"]
    gap = selected["gap"]
    diffs = {p.first.key: 1000 * ((p.first.key in gap) - rate) * p.gain for p in pairs}
    by_reader = defaultdict(list)
    by_history = defaultdict(list)
    shared = Counter()
    for p in pairs:
        key = p.first.key
        by_reader[p.first.reader].append(diffs[key])
        by_history["history" if p.first.history else "no_history"].append(diffs[key])
        if (p.initial >= 0.5) == (p.first.ai >= 0.5):
            shared["agree"] += 1
            if (p.initial >= 0.5) != p.positive:
                shared["false_negative" if p.positive else "false_positive"] += 1
    interval = stability(diffs)
    return {
        "readers": len(by_reader),
        "pairs": len(pairs),
        "films": len({p.first.film for p in pairs}),
        "panel_positive_pairs": sum(p.positive for p in pairs),
        "overlap": len(gap & selected["uncertainty"]),
        "policies": policies,
        "gap_minus_uniform_gain": {
            "gain_per_1000": fmean(diffs.values()),
            "stability_95": interval,
            "passed": fmean(diffs.values()) > 0 and interval[0] > 0,
            "readers_improved": sum(fmean(x) > 0 for x in by_reader.values()),
            "readers_tied": sum(fmean(x) == 0 for x in by_reader.values()),
            "by_history": {k: fmean(x) for k, x in by_history.items()},
        },
        "first_and_ai": dict(shared),
        "two_plus_tiebreak": independent_votes(pairs, pools),
    }


def rounded(obj):
    if isinstance(obj, dict):
        return {k: rounded(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [rounded(v) for v in obj]
    return round(obj, 6) if isinstance(obj, float) else obj


def run(root, *, download=False):
    with connect(root, download=download) as db:
        rows, selected, _ = freeze(db)
        pairs = read_pairs(db, rows)
        pools = read_peers(db, {r.reader for r in rows})
    return rounded(summary(pairs, selected, pools))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--check", action="store_true", help="Compare with the published scores")
    parser.add_argument("--download", action="store_true", help="Fetch the pinned OSF release")
    args = parser.parse_args()
    result = run(args.root, download=args.download)
    if args.check:
        if result != json.loads((HERE / "results.json").read_bytes()):
            raise SystemExit("Replay differs from the published scores")
        print(
            f"Matched {result['pairs']} pairs, {result['films']} films, "
            f"{result['readers']} readers, {len(result['policies'])} policies and peer votes."
        )
    else:
        print(json.dumps(result, indent=2))
