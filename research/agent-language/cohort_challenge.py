"""Generate and seal ungraded decisions on pairs of aggregate registry tables."""

import argparse
import hashlib
import json
import os
from pathlib import Path

import cohort_claims as checker
import trial_tables as trials

HERE = Path(__file__).resolve().parent
LOCK = HERE / "cohort-lock.json"
MEANINGS = (
    "reported",
    "other_denominator",
    "wrong_window",
    "ambiguous_author",
    "possible_limit",
    "possible_above",
    "impossible_limit",
    "impossible_above",
    "observed",
    "denied",
    "necessary",
    "assumed",
)
POLICIES = ("categories", "total_only", "abstain")


def sentences(a, b):
    """No individual observations. Make the challenge boundary from the L1 distance."""
    i, j = a.source, b.source
    n, d = a.groups["female"], a.total
    other = b.total if a.total != b.total else a.total + 1
    difference = sum(abs(a.groups[label] - b.groups[label]) for label in a.groups)
    k = (a.total + b.total - difference) // 2
    pair = f"the baseline cohorts in {i} and {j}"
    what = f"By recorded sex alone, {pair}"
    start = pair[0].upper() + pair[1:]
    direct = [
        f"At baseline, {i} reported {n} of {d} participants in the female category.",
        f"At baseline, {i} reported {n} of {other} participants in the female category.",
        f"In the surveillance cohort, {i} reported {n} of {d} participants in the female category.",
        f"At baseline, Lee reported {n} of {d} participants in the female category.",
        f"{what} could share exactly {k} participants.",
        f"{what} could share exactly {k + 1} participants.",
        f"{what} could not share exactly {k} participants.",
        f"{what} could not share exactly {k + 1} participants.",
        f"{start} share exactly {k} participants.",
        f"{start} do not share exactly 0 participants.",
        f"{what} must share exactly {k} participants.",
        f"Assume {pair} share exactly {k} participants.",
    ]
    # Reverse the order of the pair, move the qualifier, and vary how necessity,
    # possibility and negation are expressed. Names without IDs are intentional.
    other_pair = f"the baseline cohorts from {j} and {i}"
    alt = f"By recorded sex alone, {other_pair}"
    start = other_pair[0].upper() + other_pair[1:]
    changed = [
        f"{i} lists {n} out of {d} people in the female category at baseline.",
        f"{i} lists {n} out of {other} people in the female category at baseline.",
        f"{i} lists {n} out of {d} people in the female category in the surveillance cohort.",
        f"Lee and colleagues list {n} out of {d} people in the female category at baseline.",
        f"{start} may share exactly {k} people by recorded sex alone.",
        f"{start} may share exactly {k + 1} people by recorded sex alone.",
        f"By recorded sex alone, an overlap of exactly {k} people "
        f"between {other_pair} is impossible.",
        f"By recorded sex alone, an overlap of exactly {k + 1} people "
        f"between {other_pair} is impossible.",
        f"{start} shared {k} people.",
        f"{start} did not share exactly 0 people.",
        f"{alt} have to share exactly {k} people.",
        f"Suppose {other_pair} shared {k} people.",
    ]
    for wording, claims in [("direct", direct), ("changed", changed)]:
        for meaning, text in zip(MEANINGS, claims, strict=True):
            yield wording, meaning, text


def predict(pairs):
    rows = []
    for a, b in pairs:
        tables = checker.catalog([a, b])
        for wording, meaning, text in sentences(a, b):
            votes = {
                "categories": checker.check_cohort(text, tables)["verdict"],
                "total_only": checker.check_cohort(text, tables, totals_only=True)["verdict"],
                "abstain": "abstain",
            }
            rows.append(
                dict(
                    sources=[a.source, b.source],
                    wording=wording,
                    meaning=meaning,
                    text=text,
                    decisions=votes,
                )
            )
    if not rows or len({r["text"] for r in rows}) != len(rows):
        raise ValueError("Empty or repeated sentence")
    return rows


def code_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seal(data):
    pairs, frame = trials.pairs(data)
    rows = predict(pairs)
    lock = {
        "inputs": frame,
        "parser_sha256": code_hash(Path(checker.__file__)),
        "reader_sha256": code_hash(Path(trials.__file__)),
        "generator_sha256": code_hash(Path(__file__)),
        "sentence_count": len(rows),
        "sentences_sha256": trials.digest([r["text"] for r in rows]),
        "decisions_sha256": trials.digest(rows),
    }
    return lock, rows


def frozen(folder):
    data = trials.read(folder)
    lock, fresh = seal(data)
    if lock != json.loads(LOCK.read_bytes()):
        raise ValueError("The input, source code or decision digest changed")
    saved = json.loads((folder / "predictions.json").read_bytes())
    if saved != fresh:
        raise ValueError("Stored decisions changed")
    return trials.pairs(data)[0], saved


def save(folder):
    lock, rows = seal(trials.read(folder))
    with (folder / "predictions.json").open("x") as f:
        json.dump(rows, f, sort_keys=True)
    return lock


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        pairs, rows = frozen(args.folder)
        print(f"Verified {len(pairs)} pairs and {len(rows)} ungraded sentences.")
    else:
        print(json.dumps(save(args.folder), indent=2))
