"""Reconcile readers and sessions and repeat the published five-finding regression."""

import argparse
import json
from collections import Counter, defaultdict
from math import erfc, fsum, sqrt
from pathlib import Path

from selection import HERE, ROOT, connect

# Nour and Noor, published analysis script at 284c436. Only the pooled regression.
LABELS = (
    "41_cardiomegaly",
    "28_pleural_effusion",
    "10_consolidation",
    "12_atelectasis",
    "24_pneumothorax",
)


def panel(db):
    db.execute(
        """
        CREATE TEMP TABLE panel AS
        SELECT design::INTEGER AS arm, experiment_id AS reader, uid_clean AS session_id,
               experiment_session AS session_no, patient_id AS film, round AS trial, pathology,
               with_ai::INTEGER AS offered,
               abs(probability - chexbert_label) AS loss,
               1 - 2*abs(greatest(.01,least(.99,gt_average_all))-.5) AS difficulty
        FROM reads WHERE NOT group_ground_truth AND treatment IS DISTINCT FROM 'warmup'
        AND pathology IN (SELECT unnest(?)) AND alg_pred IS NOT NULL AND chexbert_label IS NOT NULL
        """,
        [list(LABELS)],
    )
    size = db.execute("""
        SELECT count(*), count(DISTINCT (session_id,trial,pathology)), count(DISTINCT film),
               count(DISTINCT (reader,session_no)), count(DISTINCT (session_id,trial)),
               count(DISTINCT session_id), count(DISTINCT reader),
               count(DISTINCT (reader,film)), count(DISTINCT (arm,reader))
        FROM panel
    """).fetchone()
    if size != (104800, 104800, 324, 326, 20960, 326, 227, 13270, 227):
        raise ValueError("Unexpected five-finding panel coverage")
    mapping = db.execute("""
        SELECT arm, reader, session_id, session_no, count(*), sum(offered), count(DISTINCT film)
        FROM panel GROUP BY ALL
    """).fetchall()
    return validate(mapping)


def validate(mapping):
    by_reader = defaultdict(set)
    sessions = set()
    for arm, reader, sid, num, n, treated, films in mapping:
        expected = (500, 250, 50) if arm == 3 else (300, 150, 60)
        if (
            not reader
            or not sid
            or sid in sessions
            or num in by_reader[arm, reader]
            or (n, treated, films) != expected
        ):
            raise ValueError("Unexpected reader/session map or unbalanced sessions")
        sessions.add(sid)
        by_reader[arm, reader].add(num)
    counts = Counter()
    for (arm, _), numbers in by_reader.items():
        if numbers != ({0, 1, 2, 3} if arm == 2 else {0}):
            raise ValueError("Missing session or unexpected session number")
        counts[arm, len(numbers)] += 1
    if counts != {(1, 1): 159, (2, 4): 33, (3, 1): 35}:
        raise ValueError("Missing readers")
    return [
        {"design": arm, "readers": n, "sessions": reps * n}
        for (arm, reps), n in sorted(counts.items())
    ]


def fit(db, within, cluster):
    """Residualize both predictors within groups. One-way sandwich on the AI coefficient."""
    if within not in ("reader", "session_id") or cluster not in (
        "reader",
        "session_id",
        "film",
        "(reader,film)",
    ):
        raise ValueError("Specify a documented unit")
    # Compute the cross products of centered variables within each cluster once.
    rows = db.execute(f"""
        WITH centered AS (
            SELECT {cluster} AS grp,
                   offered-avg(offered) OVER w AS a,
                   difficulty-avg(difficulty) OVER w AS d,
                   loss-avg(loss) OVER w AS y
            FROM panel WINDOW w AS (PARTITION BY {within})
        )
        SELECT count(*), sum(a*a),sum(a*d),sum(d*d),sum(a*y),sum(d*y)
        FROM centered GROUP BY grp ORDER BY grp
    """).fetchall()
    n, aa, ad, dd, ay, dy = map(fsum, zip(*rows, strict=True))
    residual = aa - ad * ad / dd
    b = (ay - ad * dy / dd) / residual
    c = (dy - ad * b) / dd
    # Project the treatment variable off difficulty. The intercept is orthogonal
    # after centering. Keep the original three-column small-sample correction.
    scores = [
        (xy - b * xx - c * xz) - ad / dd * (zy - b * xz - c * zz) for _, xx, xz, zz, xy, zy in rows
    ]
    g = len(rows)
    se = sqrt(fsum(v * v for v in scores) * g / (g - 1) * (n - 1) / (n - 3)) / residual
    return g, b, se


def estimate(b, se):
    return {
        "coefficient": round(b, 9),
        "se": round(se, 9),
        "normal_95": [round(b - 1.96 * se, 9), round(b + 1.96 * se, 9)],
        "normal_p": round(erfc(abs(b / se) / sqrt(2)), 6),
    }


def report(g, b, se):
    return {"clusters": g, **estimate(b, se)}


def audit(root):
    with connect(root) as db:
        units = panel(db)
        g, b, se = fit(db, "reader", "reader")
        out = {
            "designs": units,
            "session_centered_session_clusters": report(*fit(db, "session_id", "session_id")),
            "session_centered_reader_clusters": report(*fit(db, "session_id", "reader")),
            "reader_centered_reader_clusters": report(g, b, se),
        }
        # Repeated readers and shared films. Add their variances, subtract the
        # reader-film intersection once. Retain each term's finite-sample correction.
        films, _, film_se = fit(db, "reader", "film")
        cells, _, cell_se = fit(db, "reader", "(reader,film)")
        both = sqrt(se**2 + film_se**2 - cell_se**2)
        out["reader_centered_crossed"] = {
            "readers": g,
            "films": films,
            "cells": cells,
            **estimate(b, both),
        }
        return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = audit(args.root)
    if args.check:
        if result != json.loads((HERE / "units.json").read_bytes()):
            raise SystemExit("Reader or session analysis differs")
        print(
            "Matched 104,800 assessments, 20,960 reads, 326 sessions, 227 readers and four checks."
        )
    else:
        print(json.dumps(result, indent=2))
