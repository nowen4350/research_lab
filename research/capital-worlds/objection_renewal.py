"""Final decision forecasts. Never inspect 2021 opposition or any held status."""

import json
from collections import Counter, defaultdict
from datetime import date

from objection_archive import private
from objection_inputs import (
    CORE,
    HERE,
    PRE,
    clean,
    digest,
    portal_rows,
    request,
    sha,
    us_date,
    write_json,
)
from objection_lock import fp
from objection_route import RECENT, RESOLVED, TRAIN_END, partitions

LOCK = HERE / "objection-renewal-predictions.json"
CODE = (
    "objection-renewal-protocol.md",
    "objection_archive.py",
    "objection_inputs.py",
    "objection_route.py",
    "objection_decision.py",
    "objection_lock.py",
    "objection_score.py",
    "objection_renewal.py",
    "objection_follow.py",
)
START, STOP = date(2021, 7, 1), date(2021, 9, 1)
ARRAY = "probabilities-renewal.npz"
BENCH = ("detail", "short", "recent", "blanket", "any")
MAIN = "strict"


def citation(r, v, archive):
    if v in ("", "-999", "NA", "N/A"):
        return "blank"
    if r.code and v.isascii() and v.isdigit() and int(v) in archive:
        prior, raw, status = archive[int(v)]
        if (
            prior.day < r.day
            and prior.code == r.code
            and r.buyer == prior.buyer
            and status == "GRANTED"
        ):
            return "match"
    return "cited"


def collect(source):
    archive, future = {}, {}
    for header, row in source:
        d = us_date(row[header.index("received_date")])
        if d >= TRAIN_END and not START <= d < STOP:
            continue
        r = request({k: row[j] for j, k in enumerate(header) if k in PRE}, True)
        if r.doc in archive or r.doc in future:
            raise ValueError("Duplicate dossier")
        v = clean(row[header.index("previous_bis")])
        if d >= START:
            future[r.doc] = (r, v)
        else:
            archive[r.doc] = (r, v, clean(row[header.index("01/19 status")]))
    train = [
        (r, citation(r, v, archive), int(s == "DENIED"))
        for r, v, s in archive.values()
        if s in RESOLVED
    ]
    held = [(r, citation(r, v, archive)) for r, v in future.values()]
    if not train or not held:
        raise ValueError("Empty menu")
    return train, held, len(archive) - len(train)


def cells(r, kind, split):
    bare = (r.code[:4], *partitions(r))
    if not split:
        return bare
    group = kind if split == "three" else kind != "blank"
    return (group, *((group, key) for key in bare))


def empirical(train, held, split=None):
    import numpy as np

    tallies = defaultdict(lambda: [0, 0])
    count = events = 0
    for r, k, y in train:
        if r.day >= TRAIN_END:
            raise ValueError("Calendar leak")
        count += 1
        events += y
        for j, v in enumerate(cells(r, k, split)):
            a = tallies[j, v]
            a[0] += 1
            a[1] += y
    if count == 0:
        raise ValueError("Empty training partition")
    n = 8 if split else 7
    p = np.empty((len(held), n))
    for i, (r, k) in enumerate(held):
        prob = (events + 1) / (count + 2)
        for j, v in enumerate(cells(r, k, split)):
            qty, hits = tallies.get((j, v), (0, 0))
            prob = (prob * 20 + hits) / (20 + qty)
            p[i, j] = prob
    return p


def predict(train, held):
    import numpy as np

    granted = {(r.buyer, r.code) for r, _, y in train if not y}
    full = empirical(train, held)
    detail = full[:, -1]
    adjusted = detail / (4 - 3 * detail)
    v = {
        "detail": detail,
        "short": full[:, 4],
        "recent": empirical([t for t in train if t[0].day >= RECENT], held)[:, -1],
        "blanket": np.where([(r.buyer, r.code) in granted for r, _ in held], adjusted, detail),
        "any": np.where([k != "blank" for _, k in held], adjusted, detail),
        MAIN: np.where([k == "match" for _, k in held], adjusted, detail),
        "learned": empirical(train, held, "three")[:, -1],
        "learned_any": empirical(train, held, "any")[:, -1],
    }
    return {name: np.clip(a, 0.001, 0.999) for name, a in v.items()}


def bundle(root):
    train, held, skipped = collect(portal_rows(root))
    p = predict(train, held)
    meta = {
        "source": CORE["new.zip"],
        "code_sha256": {k: sha(HERE / k) for k in CODE},
        "training": digest([(r.doc, s, y) for r, s, y in train]),
        "trained": len(train),
        "skipped": skipped,
        "held": dict(Counter(v for _, v in held)),
        "menu": digest([(r.doc, str(r.day), r.code, k) for r, k in held]),
        "predictions": {k: fp(a) for k, a in p.items()},
    }
    return held, p, meta


def create(root, work):
    import numpy as np

    _, models, meta = bundle(root)
    np.savez_compressed(private(work / ARRAY), **models)
    write_json(private(work / LOCK.name), meta)
    return meta


def read(root, work):
    import numpy as np

    path = private(work / LOCK.name)
    if sha(path) != sha(LOCK):
        raise ValueError("Wrong renewal lock")
    held, p, meta = bundle(root)
    if json.loads(path.read_text()) != meta:
        raise ValueError("Renewal forecast changed")
    with np.load(work / ARRAY, allow_pickle=False) as z:
        if any(fp(z[k]) != fp(a) for k, a in p.items()):
            raise ValueError("Corrupt private forecast")
    return held, p
