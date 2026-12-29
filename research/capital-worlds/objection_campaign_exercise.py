"""Independent, private post-replay audit of the two triple-objection clusters.

Reads the original portal again. No training. The selection and direction of
this check were chosen after seeing the held results. Requires the private
saved probabilities and only the 2020 and earlier part of the register.
"""

import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path

from objection_archive import SELLERS, private
from objection_extension import END, START, STOP, VINTAGE
from objection_inputs import digest
from objection_lock import fp
from objection_portal import episodes
from objection_release import artifact, check_locks, exact
from objection_tail import analyze


def require(test):
    if not test:
        raise ValueError("Changed campaign comparison")


def compare(quarter, rows, p, reference):
    import numpy as np

    require(
        len(rows) == reference["n"]
        and analyze([x.r for x in rows], p) == reference["models"]["reverse"]
    )
    high = p.sum(axis=1) > 2
    targets = [v for v, k in zip(rows, high, strict=True) if k]
    initial = Counter(
        (v.early, v.late, tuple(int(s in v.unique) for s in SELLERS)) for v in targets
    )
    no = (0, 0, 0)
    require(
        len(targets) == reference["forced"] and not any(v.unique - set(SELLERS) for v in targets)
    )
    if quarter == "Q2":
        require(
            initial
            == {
                ("WITHDRAWN", "WITHDRAWN", no): 25,
                ("PENDING-OBJECTION WINDOW OPEN", "DENIED", no): 1,
                ("DENIED", "DENIED", (1, 1, 0)): 20,
            }
        )
        require(
            all(
                v.r.buyer == "CALIFORNIA STEEL INDUSTRIES INC"
                and v.r.origins == ("JAPAN",)
                and v.r.code == "7207120050"
                for v in targets
            )
        )
    elif quarter == "Q3":
        require(initial == {("DENIED", "DENIED", (1, 1, 1)): 19})
        require(
            all(
                v.r.buyer == "NLMK PENNSYLVANIA LLC"
                and v.r.origins == ("RUSSIA",)
                and v.r.day == date(2020, 7, 15)
                for v in targets
            )
        )
        require(Counter(v.r.code for v in targets) == {"7207120050": 17, "7207120010": 2})
    else:
        raise ValueError("Unknown campaign")
    denied = np.asarray([x.early == "DENIED" for x in rows]) & high
    case = p[high]
    require(case.shape == (len(targets), 3) and denied.any())
    # Early denials below are selected on outcomes. Conditional expected
    # counts would need a new model. Here we report the original predictions.
    output = {
        "high": len(targets),
        "early_denied": int(denied.sum()),
        "expected_by_seller": case.sum(axis=0).round(6).tolist(),
        "denied_subset_forecasts": p[denied].sum(axis=0).round(6).tolist(),
        "peak_third": round(float(case[:, 2].max()), 9),
        "lowest_triple_if_independent": round(float(case.prod(axis=1).min()), 9),
        "lowest_third": round(float(case[:, 2].min()), 9),
    }
    if quarter == "Q2":
        require(output["expected_by_seller"] == [43.019250, 44.548177, 42.987536])
        require(output["denied_subset_forecasts"] == [18.648006, 19.341267, 18.633676])
    else:
        require(output["expected_by_seller"] == [16.952779, 17.950228, 16.780543])
    return output


def audit(root, work):
    import numpy as np

    work = private(work)
    check_locks()
    path = artifact("reversal-predictions")
    exact(work, path)
    meta = json.loads(path.read_text())
    tails = json.loads(artifact("tails").read_text())
    selected = sorted(
        (x for x in episodes(root) if START <= x.r.day < END or VINTAGE <= x.r.day < STOP),
        key=lambda x: (x.r.day, x.r.doc),
    )
    require(meta["order"] == digest([[v.r.doc, v.r.day.isoformat()] for v in selected]))
    with np.load(work / "probabilities-later.npz", allow_pickle=False) as stored:
        scores = stored["reverse"]
    require(scores.shape == (len(selected), 3))
    out = {}
    start = meta["sizes"]["fit"]
    for key in ("Q2", "Q3"):
        end = start + meta["sizes"][key]
        p = scores[start:end]
        require(fp(p) == meta["probabilities"][key]["reverse"])
        out[key] = compare(key, selected[start:end], p, tails[key])
        start = end
    require(start == len(scores))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.root, args.work), sort_keys=True, indent=2))
