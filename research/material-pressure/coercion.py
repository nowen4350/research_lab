"""Score the frozen threat comparison. Released tables contain aggregates only."""

import argparse
import json
import logging
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path

from copper import check_sources
from sanction_inputs import (
    ENDPOINTS,
    HERE,
    MODELS,
    SOURCES,
    Threat,
    code,
    features,
    fingerprint,
    freeze,
    label,
)

LOCK = HERE / "coercion-lock.json"
REPORT = HERE / "coercion.json"
PANELS = ("world", "primary", "target", "legacy", "other")
SCALE = 1_000_000


def micro(v):
    return round(v * SCALE) if v is not None else None


@dataclass(frozen=True)
class Row:
    f: Threat
    y: int | None
    p: tuple[Q, ...]


def mean(nums):
    a = list(nums)
    return sum(a, Q(0)) / len(a) if a else None


def pool(rows):
    """Matched forecast, using all forecasts in the same cell, including unscored ones."""
    bins = defaultdict(list)
    for row in rows:
        bins[row.f.prefix()[:3]].append(row.p[4])
    averages = {k: mean(vals) for k, vals in bins.items()}
    return [averages[x.f.prefix()[:3]] for x in rows]


def margins(rows, ref, contender):
    if not rows:
        return {"known": None, "lower": None, "upper": None}
    base = sum(
        (a - y) ** 2 - (b - y) ** 2
        for x, a, b in zip(rows, ref, contender, strict=True)
        if (y := x.y) is not None
    )
    n = sum(x.y is not None for x in rows)
    offsets = [
        ((a - b) * (a + b), (a - b) * (a + b - 2))
        for x, a, b in zip(rows, ref, contender, strict=True)
        if x.y is None
    ]
    return {
        "known": Q(base, n) if n else None,
        "lower": Q(base + sum(map(min, offsets)), len(rows)),
        "upper": Q(base + sum(map(max, offsets)), len(rows)),
    }


def scaled(d):
    return {k: micro(v) for k, v in d.items()}


def gain(rows, a=3, b=4):
    return margins(rows, [x.p[a] for x in rows], [x.p[b] for x in rows])


def matched(rows):
    return margins(rows, pool(rows), [x.p[4] for x in rows])


def rates(rows):
    return [len(rows), sum(x.y is not None for x in rows), sum(x.y == 1 for x in rows)]


def overview(rows):
    if not rows:
        raise ValueError("Empty primary sample")
    known = [x for x in rows if x.y is not None]
    out = {
        "counts": rates(rows),
        "predicted": [micro(mean(x.p[k] for x in known)) for k in range(len(rows[0].p))],
        "brier": [micro(mean((x.p[k] - x.y) ** 2 for x in known)) for k in range(len(rows[0].p))],
        "coverageGain": scaled(gain(rows)),
        "contextGain": scaled(gain(rows, 2)),
        "withinGain": scaled(matched(rows)),
    }
    if len(rows[0].p) == 6:
        out["talkGain"] = scaled(gain(rows, 4, 5))
    return out


def drill(rows):
    return {
        "counts": rates(rows),
        "higher": rates([x for x in rows if x.f.prefix()[3] is True]),
        "coverageGain": micro(gain(rows)["known"]),
        "withinGain": micro(matched(rows)["known"]),
    }


def cuts(rows, key):
    """Omit each scored cluster in turn, provided another is still observable."""
    totals = defaultdict(lambda: [0, Q(0)])
    for x in rows:
        if x.y is not None:
            item = totals[key(x.f)]
            item[0] += 1
            item[1] += (x.p[3] - x.y) ** 2 - (x.p[4] - x.y) ** 2
    n = sum(t[0] for t in totals.values())
    v = sum(t[1] for t in totals.values())
    changes = [(v - amt) / (n - size) for size, amt in totals.values() if size < n]
    return [
        len(totals),
        max((t[0] for t in totals.values()), default=0),
        micro(min(changes, default=None)),
        micro(max(changes, default=None)),
    ]


def support(rows):
    """Paired assignment, after removing each cell's common level change."""
    same = pool(rows)
    moving = [x for x, m in zip(rows, same, strict=True) if x.p[4] != m]
    return {
        "moving": rates(moving),
        "higher": rates([x for x in rows if x.f.prefix()[3] is True]),
        "lowerOrEqual": rates([x for x in rows if x.f.prefix()[3] is False]),
        "senderCuts": cuts(rows, lambda f: f.sender),
        "targetCuts": cuts(rows, lambda f: f.target),
    }


def sensitivity(rows, extra):
    def groups(x):
        source = x.f.source
        v = extra[source, x.f.index]
        imposed = label(source, v, "imposed")
        final = code(v["finaloutcome"])
        ok = x.y is not None and imposed is not None
        conflict = ok and int(final > 5) != imposed
        return {
            "trade": x.f.trade,
            "nonTrade": not x.f.trade,
            "applied": imposed == 1,
            "threatOnly": imposed == 0,
            "stageAgrees": ok and not conflict,
            "stageDisagrees": conflict,
            "unique": v["idCopies"] == 1,
            "nonUS": not x.f.us and x.f.target != "2",
            "unSecurityCouncil": v.get("UNSC") == "1",
            "tiesFlag": v.get("TIES") == "1",
            "outsideTies": v.get("TIES") == "0",
        }

    subsets = defaultdict(list)
    for x in rows:
        for name, yes in groups(x).items():
            if yes:
                subsets[name].append(x)
    return {k: drill(s) for k, s in sorted(subsets.items())}


def calls(p):
    world = p["world"]["direct"]
    a = gain(world)["known"]
    groups = [gain([x for x in world if x.f.trade == t])["known"] for t in (True, False)]
    b = gain(p["world"]["imposed"], 4, 5)["known"]
    values = [
        a,
        min(groups) if None not in groups else None,
        b,
        gain(p["primary"]["direct"])["known"],
        gain(p["target"]["direct"])["known"],
    ]
    tests = []
    for v, floor in zip(values, (Q(1, 1000), 0, Q(1, 500), 0, 0), strict=True):
        ok = (v >= floor if floor else v > 0) if v is not None else None
        tests.append([micro(v), ok])
    return tests


def panels(data):
    records, predictions, seal = freeze(data)
    if seal != json.loads(LOCK.read_text()):
        raise ValueError("Forecast lock changed")
    copies = Counter(
        (source, str(v["caseid" if source == SOURCES[0] else "Case ID"]).strip())
        for source, i, v in records
    )
    p = {k: {ep: [] for ep in ENDPOINTS} for k in PANELS}
    extra = {}
    for source, i, v in records:
        if (source, i, "direct") not in predictions:
            continue
        f = features(source, i, v)
        extra[source, i] = {**v, "idCopies": copies[source, f.case]}
        for ep in ENDPOINTS:
            row = Row(f, label(source, v, ep), tuple(predictions[source, i, ep]))
            p[f.group][ep].append(row)
    for key, g, pred in (
        ("toUS", "primary", lambda f: f.target == "2"),
        ("fromUS", "target", lambda f: f.us),
        ("worldTrade", "world", lambda f: f.trade),
        ("worldOther", "world", lambda f: not f.trade),
    ):
        p[key] = {ep: [x for x in p[g][ep] if pred(x.f)] for ep in ENDPOINTS}
    return p, extra


def cell_evidence(rows, *, positive_order=False):
    """Sufficient statistics on cells that actually distinguish cases, omitting identities."""
    c = defaultdict(lambda: defaultdict(list))
    for x in rows:
        c[x.f.prefix()[:3]][x.p[4]].append(x)
    out = []
    for by_rate in c.values():
        if len(by_rate) > 2:
            raise ValueError("Cost ranking is binary")
        if len(by_rate) == 2:
            a, b = sorted(by_rate)
            if positive_order and not (
                all(x.f.prefix()[3] is False for x in by_rate[a])
                and all(x.f.prefix()[3] is True for x in by_rate[b])
            ):
                raise ValueError("Recheck direction of the cost split")
            out.append([*rates(by_rate[a]), *rates(by_rate[b]), str(b - a)])
    return sorted(out)


def cell_bounds(table, n):
    """Exact within-cell bounds for the whole pool, also computable without private records."""
    low, high = Q(0), Q(0)
    for small, m, a, h, k, b, spread in table:
        if not (0 <= a <= m <= small and 0 <= b <= k <= h and small > 0 and h > 0):
            raise ValueError("invalid cell counts")
        d = Q(spread)
        if not 0 < d <= 1:
            raise ValueError("invalid spread")

        def change(y, z, small=small, h=h, d=d):
            return d * (2 * (small * z - h * y) - d * small * h) / (small + h)

        low += change(a + small - m, b)
        high += change(a, b + h - k)
    return low / n, high / n


def fragile(table, n):
    """Retain unknowns and separately perturb coding of one higher-ranked concession."""
    edits = []
    for i, r in enumerate(table):
        if r[5]:
            revised = [*table]
            revised[i] = [*r[:5], r[5] - 1, r[6]]
            edits.extend([cell_bounds(revised, n)] * r[5])
    return {
        "edits": len(edits),
        "negativeLower": sum(lo < 0 for lo, hi in edits),
        "worstLower": micro(min(lo for lo, hi in edits)),
        "worstUpper": micro(min(hi for lo, hi in edits)),
    }


def remove_clusters(rows, key):
    keys = set(key(x.f) for x in rows)
    trials = [matched([x for x in rows if key(x.f) != i]) for i in keys]
    return [
        len(keys),
        micro(min(a["known"] for a in trials)),
        micro(min(a["lower"] for a in trials)),
    ]


def assembled(data):
    p, extra = panels(data)
    tables = {}
    for group, eps in p.items():
        rows = eps["direct"]
        t = {ep: overview(o) for ep, o in eps.items()}
        t["support"] = support(rows)
        t["splits"] = sensitivity(rows, extra)
        t["cells"] = cell_evidence(
            rows, positive_order=group in {"worldTrade", "target", "fromUS", "primary"}
        )
        lo, hi = cell_bounds(t["cells"], len(rows))
        if (lo, hi) != (matched(rows)["lower"], matched(rows)["upper"]):
            raise ValueError("Cell arithmetic failed")
        tables[group] = t
    x = p["worldTrade"]["direct"]
    return {
        "stress": {
            "recode": fragile(tables["worldTrade"]["cells"], len(x)),
            "dropSender": remove_clusters(x, lambda f: f.sender),
            "dropTarget": remove_clusters(x, lambda f: f.target),
            "dropHigher": micro(
                min(matched([b for b in x if b != a])["lower"] for a in x if a.f.prefix()[3])
            ),
        },
        "scale": SCALE,
        "order": list(MODELS),
        "counts": ["rows", "scored", "positive"],
        "calls": calls(p),
        "panels": tables,
        "certificates": certificates(tables),
    }


def certificates(t):
    us = t["toUS"]
    cn = t["fromUS"]
    trade = t["worldTrade"]
    gap = Q(cn["cells"][0][-1])

    def lower(s):
        lo, hi = cell_bounds(s["cells"], s["direct"]["counts"][0])
        return (lo * SCALE).__floor__(), (hi * SCALE).__ceil__()

    return {
        **{
            f"trade{i}": [*r[:-1], Q(r[-1]).numerator, Q(r[-1]).denominator]
            for i, r in enumerate(trade["cells"])
        },
        "toUS": [*us["direct"]["counts"], *us["support"]["moving"]],
        "fromUS": [*cn["direct"]["counts"], *cn["cells"][0][:-1], gap.numerator, gap.denominator],
        "worldTrade": [*trade["direct"]["counts"], *trade["support"]["higher"], *lower(trade)],
        "targetLoss": [-v for v in lower(t["target"])],
        "bilateralLoss": [-v for v in lower(cn)],
    }


def validate(r):
    lock = json.loads(LOCK.read_text())
    if (
        fingerprint(HERE / "sanction_inputs.py") != lock["code"]
        or fingerprint(HERE / "coercion-plan.md") != lock["protocol"]
    ):
        raise ValueError("Frozen sources changed")
    t = r["panels"]
    if t["fromUS"]["cells"] != t["target"]["cells"] or t["toUS"]["cells"]:
        raise ValueError("Revisit the bilateral support")
    if r["certificates"] != certificates(t) or len(r["calls"]) != 5:
        raise ValueError("Recompute certificates")
    if r["stress"]["recode"] != fragile(
        t["worldTrade"]["cells"], t["worldTrade"]["direct"]["counts"][0]
    ):
        raise ValueError("Check the coding stress")
    for name, v in t.items():
        n = v["direct"]["counts"][0]
        if name in PANELS:
            expected = sum(x.get(name, 0) for x in lock["rows"].values())
            if n != expected or not n:
                raise ValueError("Population changed")
        low, high = cell_bounds(v["cells"], n)
        if [micro(low), micro(high)] != [v["direct"]["withinGain"][k] for k in ("lower", "upper")]:
            raise ValueError("Recompute assignment bounds")
        for ep in ENDPOINTS:
            u = v[ep]
            a, b = u["brier"][3:5]
            if u["counts"][0] != n or abs(a - b - u["coverageGain"]["known"]) > 1:
                raise ValueError("Recompute forecast losses")
    return sum(x[1] is True for x in r["calls"])


if __name__ == "__main__":
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group(required=True)
    flags.add_argument("--root", type=Path)
    flags.add_argument("--build", type=Path)
    flags.add_argument("--check", action="store_true")
    opt = parser.parse_args()
    if opt.root or opt.build:
        base = opt.root or opt.build
        if opt.root:
            check_sources(base, HERE / "bargain-evidence.json", "credibility")
        result = assembled(base / "credibility/work")
        if opt.build:
            REPORT.write_text(json.dumps(result, indent=2) + "\n")
        elif result != json.loads(REPORT.read_text()):
            raise ValueError("Rebuild paired comparisons")
    else:
        result = json.loads(REPORT.read_text())
    passes = validate(result)
    print(f"{passes}/5 calls passed. Checked {len(result['panels'])} panels and three endpoints.")
