"""Compare the renewal marker to targeting controls, bounding late resolutions."""

from collections import Counter

from objection_archive import private
from objection_decision import adversary
from objection_inputs import HERE, clean, portal_rows, sha, us_date, write_json
from objection_renewal import BENCH, LOCK, MAIN, START, STOP, read
from objection_route import RESOLVED, SIZE
from objection_score import blocks, evaluate, loss, r

RESULT = HERE / "objection-renewal-scores.json"


def late_labels(source, held):
    labels = {}
    for header, row in source:
        if START <= us_date(row[header.index("received_date")]) < STOP:
            k = int(row[header.index("id")])
            if k in labels:
                raise ValueError("Duplicate docket")
            labels[k] = clean(row[header.index("11/09 status")])
    if len(held) != len(labels) or set(labels) != {t.doc for t, v in held}:
        raise ValueError("Incorrect held menu")
    return [labels[t.doc] for t, v in held]


def evaluate_panel(held, p, statuses):
    import numpy as np

    done = np.array([s in RESOLVED for s in statuses])
    y = np.array([s == "DENIED" for s in statuses])
    kinds = np.array([s for t, s in held])
    china = np.array([t.china for t, s in held])
    months = np.array([t.day.month for t, s in held])
    buyers = np.array([t.buyer for t, s in held])
    tube = np.array([t.code.startswith("7304") for t, s in held])
    large = np.array([SIZE.get(t.code) == "large" for t, s in held])
    d = loss(y, p["detail"]) - loss(y, p[MAIN])

    def summary(idx):
        good = idx & done
        n = int(idx.sum())
        totals = {"requests": n, "resolved": int(good.sum()), "denied": int(y[good].sum())}
        if n:
            hits = totals["denied"]
            totals["denial_range"] = [r(hits / n), r((hits + n - totals["resolved"]) / n)]
            totals["gain_range"] = adversary(y[idx], p["detail"][idx], p[MAIN][idx], done[idx])
        if good.any():
            totals.update(
                gain=r(d[good].mean()),
                predicted=r(p[MAIN][good].mean()),
                detail=r(p["detail"][good].mean()),
            )
        return totals

    panels = {}
    for cohort, idx in (("seamless", tube), ("other", ~tube), ("large", large)):
        keep = idx & done
        if not np.any(keep):
            raise ValueError("No resolved cases")
        checks = {}
        for j, (name, group) in enumerate([("buyer", buyers), ("month", months)]):
            checks[name] = blocks(d[keep], group[keep], 2025 + j)
        scores = {k: evaluate(y[keep], v[keep]) for k, v in p.items()}
        out = {
            "status": dict(Counter(label for label, ok in zip(statuses, idx, strict=True) if ok)),
            "all": summary(idx),
            "by_marker": {k: summary(idx & (kinds == k)) for k in ("match", "cited", "blank")},
            "cuts": {
                k: summary(idx & v)
                for k, v in [
                    ("any_china", china),
                    ("no_china", ~china),
                    ("july", months == 7),
                    ("august", months == 8),
                ]
            },
            "matched_cuts": {
                k: summary(idx & v & (kinds == "match"))
                for k, v in [
                    ("any_china", china),
                    ("no_china", ~china),
                    ("july", months == 7),
                    ("august", months == 8),
                ]
            },
            "blocks": checks,
            "scores": scores,
        }
        out["passed"] = (
            out["all"]["gain"] >= 0.001
            and all(scores[k]["log"] > scores[MAIN]["log"] for k in BENCH)
            and all(v.get("omit_range", [0])[0] > 0 for v in checks.values())
        )
        panels[cohort] = out
    return {
        "lock_sha256": sha(LOCK),
        "panels": panels,
        "passed": panels["seamless"]["passed"] and panels["other"]["passed"],
    }


def run(root, work):
    held, p = read(root, work)
    value = evaluate_panel(held, p, late_labels(portal_rows(root), held))
    write_json(private(work / RESULT.name), value)
    return value
