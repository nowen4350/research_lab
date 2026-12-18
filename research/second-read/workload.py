"""Exploratory checks after the locked comparison. Never choose by future time or labels."""

import argparse
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from random import Random

from cxr_replay import Pair, read_pairs, rounded
from selection import FINDING, HERE, ROOT, connect, freeze, tie


def finish(queue, seconds):
    """A clock interrupts the next unfinished read. No skipping to a faster film."""
    for pair in queue:
        seconds -= pair.seconds
        if seconds < 0:
            break
        yield pair


def ceiling(block: list[Pair], seconds: int):
    """Hindsight only. Best gain with indivisible rereads and known durations."""
    best = [0.0] * (seconds + 1)
    for p in block:
        cost, gain = int(p.seconds), p.gain
        if cost != p.seconds or cost <= 0:
            raise ValueError("Require positive whole seconds")
        if gain > 0:
            for t in range(seconds, cost - 1, -1):
                best[t] = max(best[t], best[t - cost] + gain)
    return best[seconds]


def timed(pairs, minutes, shuffles=256):
    blocks = defaultdict(list)
    for p in pairs:
        blocks[p.first.reader].append(p)
    rng = Random(9001)
    seconds = 60 * minutes
    if not blocks or seconds <= 0 or shuffles < 1:
        raise ValueError("Need a nonempty batch, time and shuffles")
    gain = defaultdict(float)
    completed = defaultdict(float)
    used = defaultdict(float)
    for block in blocks.values():
        gap = sorted(block, key=lambda p: (-abs(p.first.human - p.first.ai), tie(p.first.key)))
        near = sorted(block, key=lambda p: (abs(p.first.human - Decimal("0.5")), tie(p.first.key)))
        for name, queue, n in (
            ("gap", gap, 1),
            ("uncertainty", near, 1),
            ("shuffle", list(block), shuffles),
        ):
            for _ in range(n):
                if name == "shuffle":
                    rng.shuffle(queue)
                for p in finish(queue, seconds):
                    gain[name] += p.gain / n
                    completed[name] += 1 / n
                    used[name] += p.seconds / n
        gain["hindsight"] += ceiling(block, seconds)
    return {
        "readers_exhausting_batch": sum(
            sum(p.seconds for p in b) <= seconds for b in blocks.values()
        ),
        "gain_per_1000": {k: 1000 * g / len(pairs) for k, g in gain.items()},
        "completed": dict(completed),
        "seconds_on_complete_reads": dict(used),
    }


def votes(pairs, policies, threshold):
    """Keep published labels fixed. Change only the cutoff on the two reads."""
    result = {}

    def positive(p, keys):
        return (p.again if p.first.key in keys else p.initial) >= threshold

    for name, keys in policies.items():
        result[name] = {
            "false_negative": sum(not positive(p, keys) for p in pairs if p.positive),
            "false_positive": sum(positive(p, keys) for p in pairs if not p.positive),
        }
    return result


def combined(pairs):
    """Compare the same films for each reader. Report no identities or rankings."""
    blocks = defaultdict(list)
    for p in pairs:
        blocks[p.first.reader].append(p)
    result = {}
    for metric in ("squared", "binary"):
        counts = Counter()
        for block in blocks.values():
            scores = [(p.initial, float(p.first.ai), p.again) for p in block]
            if metric == "binary":
                loss = [
                    sum((x >= 0.5) != p.positive for x, p in zip(col, block, strict=True))
                    for col in zip(*scores, strict=True)
                ]
            else:
                loss = [
                    sum(p.loss(x) for x, p in zip(col, block, strict=True))
                    for col in zip(*scores, strict=True)
                ]
            a, b, c = loss
            if c > max(a, b):
                counts["worse_than_both"] += 1
            elif c < min(a, b):
                counts["better_than_both"] += 1
            elif c in (a, b):
                counts["tied_one_or_both"] += 1
            else:
                counts["between"] += 1
        result[metric] = dict(counts)
    return result


def check_peers(db, pairs):
    """Independent count formula for the exhaustive vote enumeration."""
    rows = db.execute(
        """
        SELECT patient_id, with_ch, count(*), sum(probability >= 0.5)
        FROM reads WHERE design = 1 AND NOT with_ai AND pathology = ?
        AND treatment <> 'warmup'
        GROUP BY ALL HAVING count(*) >= 2
        """,
        [FINDING],
    ).fetchall()
    pools = {(f, ch): (n, yes) for f, ch, n, yes in rows}
    count = corr = rev = shared = extra = 0
    for p in pairs:
        group = p.first.film, p.first.history
        if group not in pools:
            continue
        count += 1
        n, yes = pools[group]
        opposed = n - yes if p.initial >= 0.5 else yes
        extra += opposed / n
        change = opposed * (opposed - 1) / (n * (n - 1))
        if (p.initial >= 0.5) == p.positive:
            rev += change
        else:
            corr += change
            shared += 1 - opposed / n
    return {
        "eligible": count,
        "third_reads": extra,
        "shared_errors": shared,
        "corrections": corr,
        "reversals": rev,
    }


def context(db):
    """Separate post-hoc comparison of the four Design 1 information conditions."""
    data = db.execute(
        """
        WITH eligible AS (
            SELECT with_ch, with_ai, uid_clean, patient_id, probability p,
                   gt_average_us g, gt_binary_simple_us y, active_time
            FROM reads WHERE design = 1 AND pathology = ? AND visible AND round > 8
            AND treatment <> 'warmup'
        )
        SELECT with_ch, with_ai, count(*), count(DISTINCT uid_clean), count(DISTINCT patient_id),
               1000*avg((p-g)^2), sum(p<0.5 AND y=1), sum(p>=0.5 AND y=0), avg(active_time),
               min(n), max(n)
        FROM (SELECT *,count(*) OVER(PARTITION BY uid_clean,with_ch,with_ai) n FROM eligible)
        GROUP BY ALL ORDER BY with_ch,with_ai
        """,
        [FINDING],
    ).fetchall()
    if len(data) != 4 or any(row[2:5] != (2385, 159, 324) or row[-2:] != (15, 15) for row in data):
        raise ValueError("Design 1 must contain four balanced conditions")
    return [
        {
            "history": h,
            "ai": a,
            "reads": n,
            "readers": r,
            "films": f,
            "loss_per_1000": loss,
            "false_negative": fn,
            "false_positive": fp,
            "mean_seconds": s,
        }
        for h, a, n, r, f, loss, fn, fp, s, _, _ in data
    ]


def checks(root):
    with connect(root) as db:
        rows, selected, _ = freeze(db)
        pairs = read_pairs(db, rows)
        conditions = context(db)
        independent = rounded(check_peers(db, pairs))
    original = json.loads((HERE / "results.json").read_bytes())
    if any(v != original["two_plus_tiebreak"][k] for k, v in independent.items()):
        raise ValueError("Analytic vote counts disagree with enumeration")
    keys = {"first": set(), **selected, "all": {r.key for r in rows}}
    levels = {str(t): votes(pairs, keys, t) for t in (0.4, 0.5, 0.6)}
    for k, v in levels["0.5"].items():
        if any(original["policies"][k][i] != value for i, value in v.items()):
            raise ValueError("Binary decisions disagree with the locked replay")
    return rounded(
        {
            "minutes_per_reader": {str(m): timed(pairs, m) for m in (10, 20, 40)},
            "threshold": levels,
            "second_vs_first_and_ai": combined(pairs),
            "different_calls_all_vs_gap": sum(
                p.first.key not in selected["gap"] and (p.initial >= 0.5) != (p.again >= 0.5)
                for p in pairs
            ),
            "design_1": conditions,
        }
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    out = checks(args.root)
    if args.check:
        if out != json.loads((HERE / "checks.json").read_bytes()):
            raise SystemExit("Exploratory checks differ")
        print("Matched three time budgets, three cutoffs, peer votes and four Design 1 groups.")
    else:
        print(json.dumps(out, indent=2))
