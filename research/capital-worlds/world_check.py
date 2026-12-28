"""Compare decisions on the same public signals and on different feasible designs."""

import argparse
import csv
import hashlib
import json
import logging
from bisect import bisect_right
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction
from io import StringIO
from math import prod
from pathlib import Path
from typing import NamedTuple
from zipfile import ZipFile

from pypdf import PdfReader
from world_kernel import Context, Kernel, conditional, point

from data.evidence import anchors, archived, read

HERE = Path(__file__).parent
OUTPUT = HERE / "world-results.json"


# A catalogue of histories, with no probability assigned across histories.
HISTORIES = ("deliberate", "routine", "accident", "test_input", "shared_relay", "quiet")


def sender(*, isolate_test=False, fix_relay=False):
    """The same record can follow execution, an unintended change or a reporting error."""

    def intended(actor, signal):
        return point({"deliberate": "send", "routine": "routine"}.get(signal))

    def update(c, action):
        return point(action is not None or c.shock == "accident")

    def record(c, action, after):
        upstream = after or (c.shock == "test_input" and not isolate_test)
        received = upstream or (c.shock == "shared_relay" and not fix_relay)
        return point((upstream, (received, received)))

    return Kernel(lambda c: point(c.state), intended, lambda c, a: point(a), update, record)


def receiver_signal(c):
    # Keep the hidden history for retrospective scoring. Only the pair is public.
    return point(c.state[-1])


RECEIVER = Kernel(
    receiver_signal,
    lambda actor, pair: point("review" if all(pair) else None),
    lambda c, a: point(a),
    lambda c, a: point((c.state, a)),
    lambda c, a, after: point(a),
)


def interaction(history, *, isolate_test=False, fix_relay=False, receiver=RECEIVER):
    if history not in HISTORIES:
        raise ValueError(history)
    shock = history if history in ("accident", "test_input", "shared_relay") else None
    prior = point(Context(history if not shock else "quiet", shock, "sender"))
    first = sender(isolate_test=isolate_test, fix_relay=fix_relay)
    second = conditional(
        first.events(prior),
        lambda e: Context(
            (e.intended, e.executed, e.after, *e.report), e.context.shock, "receiver"
        ),
    )
    return receiver.events(second)


def histories_reviewed(**changes):
    return [
        h
        for h in HISTORIES
        if conditional(interaction(h, **changes), lambda e: e.intended).get("review")
    ]


class Row(NamedTuple):
    size: int
    left: int
    right: int

    def interval(self):
        if not (0 <= self.left <= self.size and 0 <= self.right <= self.size):
            raise ValueError("Invalid flag counts")
        return max(0, self.left + self.right - self.size), min(self.left, self.right)

    def table(self, overlap):
        lo, hi = self.interval()
        if not lo <= overlap <= hi:
            raise ValueError("Impossible overlap")
        return {
            (True, True): overlap,
            (True, False): self.left - overlap,
            (False, True): self.right - overlap,
            (False, False): self.size - self.left - self.right + overlap,
        }


PRESENT = Row(10_000, 9000, 9000)
ABSENT = Row(990_000, 9900, 9900)


def bounds(t, f, both):
    """Integer projection in Studies.WorldSignals, with signed subtraction here."""
    lt, ht = t.interval()
    lf, hf = f.interval()
    low, high = max(lt, both - hf), min(ht, both - lf)
    return (low, high) if low <= high else None


def robust(t, f, both, gain=1, cost=1):
    if min(gain, cost) < 0:
        raise ValueError("Use nonnegative payoffs")
    interval = bounds(t, f, both)
    return interval is not None and gain * interval[0] > cost * (both - interval[0])


def posterior(true_both, false_both):
    prior = {
        Context(fact, None, "inspector"): row.size
        for fact, row in [(True, PRESENT), (False, ABSENT)]
    }
    matrices = {True: PRESENT.table(true_both), False: ABSENT.table(false_both)}
    model = replace(RECEIVER, observe=lambda c: matrices[c.state])
    return conditional(
        model.events(prior), lambda e: e.context.state, given=lambda e: e.intended == "review"
    )[True]


def inspection():
    t, f = PRESENT, ABSENT
    it, iff = (Fraction(r.left * r.right, r.size) for r in (t, f))
    k = int(it + iff)
    low, high = bounds(t, f, k)
    good = [n for n in range(t.left + f.left + 1) if robust(t, f, n)]
    return {
        "population": t.size + f.size,
        "independent": str(posterior(int(it), int(iff))),
        "copied": str(posterior(t.left, f.left)),
        "unknown_low": str(posterior(t.interval()[0], f.interval()[1])),
        "unknown_high": str(posterior(t.interval()[1], f.interval()[0])),
        "both": k,
        "true_low": low,
        "true_high": high,
        "strict_first": min(good),
        "strict_last": max(good),
    }


# SPIE Table 1, reported prototype quotes. An absent quote is not an infinite price.
class Design(NamedTuple):
    code: str
    grams: int
    mode_hz: int
    usd: int | None
    days: int | None


HUMAN = (
    Design("H1", 590, 137, 1700, 21),
    Design("H2", 180, 37, None, None),
    Design("H3", 270, 65, None, None),
    Design("H4", 180, 108, None, None),
)
AUTO = (Design("CNC", 200, 147, 1000, 3), Design("AM", 200, 177, 2000, 21))


# SPIE Table 2. Both AM materials use the same design. Missing tests stay missing.
class TestPiece(NamedTuple):
    code: str
    days: int
    predicted_hz: int
    actual_hz: int | None
    predicted_n: int | None
    actual_n: int | None


PIECES = (
    TestPiece("CNC5", 21, 133, 137, None, None),
    TestPiece("CNC3", 3, 147, 152, 2564, 7424),
    TestPiece("AM-AlSi10Mg", 21, 177, 178, 1744, 5823),
    TestPiece("AM-A6061", 21, 183, None, 3454, 6139),
)


def screen(options, days, mass=200):
    return tuple(
        d
        for d in options
        if d.grams <= mass
        and d.mode_hz > 100
        and d.usd is not None
        and d.days is not None
        and d.days <= days
    )


def order(options, days, *, unavailable=(), known=False):
    """Offers observable before selection. Rationing may occur after selection."""

    def observe(c):
        return point(tuple(d for d in screen(c.state, days) if not known or d.code not in c.shock))

    def choose(actor, offers):
        return point(min(offers, key=lambda d: d.usd).code if offers else None)

    model = Kernel(
        observe,
        choose,
        lambda c, a: point(None if a in c.shock else a),
        lambda c, a: point(a),
        lambda c, a, x: point(x),
    )
    (event,) = (e for e, p in model.events(point(Context(options, tuple(unavailable), "buyer"))))
    return {"order": event.intended, "available": event.executed}


def brackets():
    paired = [p for p in PIECES if p.actual_n is not None and p.predicted_n is not None]
    first, second, *_ = sorted(paired, key=lambda p: -p.predicted_n)
    best = max(paired, key=lambda p: p.actual_n)
    pool = HUMAN + AUTO
    return {
        "human": len(screen(HUMAN, 21)),
        "generated": len(screen(AUTO, 21)),
        "generated_week": len(screen(AUTO, 7)),
        "predicted_top": first.code,
        "observed_top": best.code,
        "observed_top_n": best.actual_n,
        "second_test_gain_n": max(0, second.actual_n - first.actual_n),
        "first_days": first.days,
        "second_days": second.days,
        "mode_abs_errors_hz": [
            abs(p.predicted_hz - p.actual_hz) for p in PIECES if p.actual_hz is not None
        ],
        "week": order(pool, 7),
        "early_notice_week": order(pool, 7, unavailable=("CNC",), known=True),
        "early_notice": order(pool, 21, unavailable=("CNC",), known=True),
        "late_notice": order(pool, 21, unavailable=("CNC",)),
    }


# Brion and Pattinson, source tables for figures 2c and 4c.
# One image set for the matrices, a separate uncorrected print for the paired flags.
TOTAL = 94629
CORRECT = (82378, 81784, 80876, 74107)
RAISED = Row(300, 236, 249)
BASELINE = Row(321, 143, 78)
PAIRS = (215, 67)


def joint_interval(successes, total):
    if not successes or total <= 0 or any(s < 0 or s > total for s in successes):
        raise ValueError("Need at least one valid marginal")
    return max(0, total - sum(total - s for s in successes)), min(successes)


def trace_policy(t, f, overlaps, paired=True):
    """Score supplied marginal tables under a retrospective review rule."""
    prior = {Context(True, None, "reader"): t.size, Context(False, None, "reader"): f.size}
    classes = {True: t.table(overlaps[0]), False: f.table(overlaps[1])}

    def policy(actor, signal):
        accept = all(signal) if paired else signal[1]
        return point("review" if accept else None)

    model = replace(RECEIVER, observe=lambda c: classes[c.state], policy=policy)
    # Keep the cost choice illustrative. A log review cannot alter the trace.
    score = sum(
        w * (1 if e.context.state else -4) for e, w in model.events(prior) if e.executed == "review"
    )
    return score * (t.size + f.size)


def printer():
    lo, hi = joint_interval(CORRECT, TOTAL)
    indep = tuple(Fraction(r.left * r.right, r.size) for r in (RAISED, BASELINE))
    lower, upper = bounds(RAISED, BASELINE, sum(PAIRS))
    return {
        "images": TOTAL,
        "all_low": lo,
        "all_high": hi,
        "all_independent": str(prod(Fraction(a, TOTAL) for a in CORRECT)),
        "frames": RAISED.size + BASELINE.size,
        "raised_both": PAIRS[0],
        "baseline_both": PAIRS[1],
        "raised_low_flow": RAISED.right,
        "baseline_low_flow": BASELINE.right,
        "minimum_raised_both": lower,
        "maximum_raised_both": upper,
        "independent_both": str(sum(indep)),
        "score_independent": str(trace_policy(RAISED, BASELINE, indep)),
        "score_actual": int(trace_policy(RAISED, BASELINE, PAIRS)),
        "score_low_flow": int(trace_policy(RAISED, BASELINE, PAIRS, False)),
    }


def count_group(flags):
    return Row(len(flags), sum(a for a, b in flags), sum(b for a, b in flags)), sum(
        a and b for a, b in flags
    )


def held(timeline, when):
    """Only samples at or before the decision time can be seen."""
    times, values = timeline
    i = bisect_right(times, when)
    return values[i - 1] if i else None


def filtered(samples, height, flow, delay):
    counts = dict(frames=0, raised=0, low_hit=0, low_false=0, pair_hit=0, pair_false=0)
    for stamp, raised, _, _ in samples:
        a, b = held(height, stamp - delay), held(flow, stamp - delay)
        if a is None or b is None:
            continue
        counts["frames"] += 1
        counts["raised"] += raised
        suffix = "hit" if raised else "false"
        counts["low_" + suffix] += b
        counts["pair_" + suffix] += a and b
    return counts


def source_data(path):
    """Recover the four confusion matrices, truth strata, and filtered trace from CSVs."""
    with ZipFile(path) as z:

        def rows(name):
            return list(csv.DictReader(StringIO(z.read("Source Data/" + name + ".csv").decode())))

        matrices = [rows(f"figure2c-{i}") for i in range(1, 5)]
        for matrix, correct in zip(matrices, CORRECT, strict=True):
            if (
                [r[""] for r in matrix] != ["0", "1", "2"]
                or sum(int(r[c]) for r in matrix for c in "012") != TOTAL
                or sum(int(r[r[""]]) for r in matrix) != correct
            ):
                raise ValueError("Different image classification matrix")
        raw = rows("figure4c-raw")
        samples = [
            (
                Decimal(x["printing_time"]),
                Decimal(x["z_offset_real"]) == Decimal("0.28"),
                x["z_offset_class_all"] == "2",
                x["flow_rate_class_all"] == "0",
            )
            for x in raw
        ]
        if (
            {x["z_offset_real"] for x in raw} != {"0.0", "0.28"}
            or any(
                x[col] not in ("0", "1", "2")
                for x in raw
                for col in ("z_offset_class_all", "flow_rate_class_all")
            )
            or any(x[0] >= y[0] for x, y in zip(samples, samples[1:], strict=False))
        ):
            raise ValueError("Invalid offset trace")
        groups = [
            count_group([(a, b) for _, state, a, b in samples if state == raised])
            for raised in (True, False)
        ]
        if groups != [(RAISED, PAIRS[0]), (BASELINE, PAIRS[1])]:
            raise ValueError("Different raw flag counts")

        def series(key, label):
            entries = rows("figure4c-" + key + "-filtered")
            times = [Decimal(e["printing_times"]) for e in entries]
            if not times or times != sorted(set(times)):
                raise ValueError("Missing or disordered filter samples")
            return times, [e[key] == label for e in entries]

        height, flow = series("z_offset", "2"), series("flow_rate", "0")
        return {str(s): filtered(samples, height, flow, s) for s in (0, 1, 6, 12)}


# Counts for the Git replay. Check against the irregular time series with --root.
FILTER_COUNTS = {
    "0": (609, 300, 260, 0, 210, 0),
    "1": (607, 300, 260, 0, 210, 0),
    "6": (598, 300, 251, 9, 201, 9),
    "12": (588, 300, 241, 19, 191, 19),
}
FILTER_FIELDS = ("frames", "raised", "low_hit", "low_false", "pair_hit", "pair_false")


def filtered_counts():
    return {k: dict(zip(FILTER_FIELDS, v, strict=True)) for k, v in FILTER_COUNTS.items()}


def results():
    return {
        "review": {
            "baseline": histories_reviewed(),
            "isolate_test": histories_reviewed(isolate_test=True),
            "repair_relay": histories_reviewed(fix_relay=True),
            "both": histories_reviewed(isolate_test=True, fix_relay=True),
        },
        "inspection": inspection(),
        "brackets": brackets(),
        "printer": printer(),
        "filtered": filtered_counts(),
    }


def verify(root):
    docs = read(HERE / "world-evidence.json")["documents"]
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    passages = images = 0
    for name, record in docs.items():
        if name == "raw-printer.zip":
            path = root / "world-check/v1" / name
            if (
                path.stat().st_size != record["bytes"]
                or hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]
                or source_data(path) != filtered_counts()
            ):
                raise ValueError("Different printer source data or alignment")
            continue
        path = archived(root / "world-check/v1", Path(name).stem, record)
        anchors(path, record)
        passages += len(record["checks"])
        for img in record.get("table_images", []):
            table = (
                PdfReader(path)
                .pages[img["page"] - 1]["/Resources"]["/XObject"][img["object"]]
                .get_object()
            )
            if (
                table["/Subtype"] != "/Image"
                or hashlib.sha256(table.get_data()).hexdigest() != img["digest"]
            ):
                raise ValueError(f"Changed table in {name} on page {img['page']}")
            images += 1
    if len(docs) != 12 or "raw-printer.zip" not in docs or images != 2 or passages != 43:
        raise ValueError("Incomplete source register")
    print(f"{len(docs)} records, {passages} passages and {images} image tables, 7 CSVs checked")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    if args.root:
        verify(args.root)
    result = results()
    if args.write:
        OUTPUT.write_text(json.dumps(result, indent=2) + "\n")
    if result != read(OUTPUT):
        raise SystemExit("world-results.json differs")
    print("6 histories, inspection bounds, 6 designs, 4 prototypes and 4 outputs checked")
