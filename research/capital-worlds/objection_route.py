"""A separate, precommitted agency test. No 2021 objection fields or outcomes."""

import json
from collections import Counter, defaultdict
from datetime import date
from math import floor, log2

from objection_archive import SELLERS, private
from objection_inputs import (
    CORE,
    HERE,
    PRE,
    clean,
    digest,
    hts,
    parse_marks,
    portal_rows,
    request,
    seller_name,
    sha,
    us_date,
    write_json,
)
from objection_lock import fp

FAMILIES = {
    "73043900": ((36, 40, 44), (48, 52, 56), (62, 68, 72, 76, 80)),
    "73045980": ((30, 35, 40), (45, 50, 55), (60, 65, 70, 80)),
    "730419": ((1030,), (1045, 1060, 5050), (1080, 5080)),
}
SIZE = {
    prefix + str(end): label
    for prefix, bins in FAMILIES.items()
    for label, values in zip(("small", "straddle", "large"), bins, strict=True)
    for end in values
}
TRAIN_END = date(2020, 10, 1)
BREAK = date(2020, 4, 1)
RECENT = date(2020, 7, 1)
START, STOP = date(2021, 2, 1), date(2021, 7, 1)
RESOLVED = {"DENIED", "GRANTED"}
BENCH = (
    "hierarchy",
    "family",
    "product",
    "post",
    "q3",
    "fading",
    "detail",
    "post_detail",
    "q3_detail",
)
MAIN = "residual10"
LOCK = HERE / "objection-route-predictions.json"
CODE = (
    "objection-route-protocol.md",
    "objection_archive.py",
    "objection_inputs.py",
    "objection_lock.py",
    "objection_route.py",
    "objection_score.py",
    "objection_decision.py",
)
ARRAY = "probabilities-route.npz"


def collect(source):
    train, held, omitted = [], [], Counter()
    seen = set()
    for header, row in source:
        when = us_date(row[header.index("received_date")])
        future = START <= when < STOP
        if not future and when >= TRAIN_END:
            continue
        if hts(row[header.index("hts")]) not in SIZE:
            continue
        # Index only the whitelisted cells even when the file is preloaded.
        r = request({k: row[j] for j, k in enumerate(header) if k in PRE}, True)
        if r.doc in seen:
            raise ValueError("Duplicate request")
        seen.add(r.doc)
        if future:
            held.append(r)
            continue
        status = clean(row[header.index("01/19 status")])
        if status not in RESOLVED:
            omitted[status] += 1
            continue
        names = {seller_name(a) for a, _ in parse_marks(row[header.index("objections")])}
        # Categories 0,1,2,3: other granted/denied, sole US granted/denied.
        train.append((r, 2 * int(names == {SELLERS[1]}) + int(status == "DENIED")))
    if not train or not held:
        raise ValueError("Empty decisions population")
    return train, held, dict(omitted)


def partitions(r):
    key = (r.buyer, r.code)
    return (
        r.code[:6],
        r.code,
        key,
        (*key, r.china),
        (*key, r.origins),
        (*key, r.origins, floor(log2(max(1, r.tonnes)))),
    )


def hierarchy(train, held, *, fade=False):
    import numpy as np

    cells = [defaultdict(lambda: np.zeros(4)) for _ in range(6)]
    total = np.ones(4)
    for r, i in train:
        if r.day >= TRAIN_END or i not in range(4):
            raise ValueError("Invalid development cell")
        w = 2 ** (-(TRAIN_END - r.day).days / 90) if fade else 1
        total[i] += w
        for lookup, key in zip(cells, partitions(r), strict=True):
            lookup[key][i] += w
    if total.sum() <= 4:
        raise ValueError("No training support")
    result = np.empty((len(held), len(cells), 4))
    for i, r in enumerate(held):
        z = total / total.sum()
        for j, (lookup, key) in enumerate(zip(cells, partitions(r), strict=True)):
            add = lookup.get(key)
            if add is not None:
                z = (z * 20 + add) / (20 + add.sum())
            result[i, j] = z
    if not np.allclose(result.sum(axis=2), 1, atol=1e-12, rtol=0):
        raise ArithmeticError("Incoherent cells")
    return result


def predict(train, held):
    import numpy as np

    post = [(r, i) for r, i in train if r.day >= BREAK]
    recent = [(r, i) for r, i in post if r.day >= RECENT]
    target = [i - 2 for r, i in recent if SIZE[r.code] == "large" and i >= 2]
    if not target:
        raise ValueError("No recent sole US records")
    full, second, last = [hierarchy(z, held) for z in (train, post, recent)]
    fading = hierarchy(train, held, fade=True)
    keep = np.array([SIZE[r.code] == "large" for r in held])
    joint = full[:, 3, :]
    d = joint[:, 1] + joint[:, 3]
    s = joint[:, 2] + joint[:, 3]
    models = {}
    for name, arr, level in zip(
        BENCH,
        (full, full, full, second, last, fading, full, second, last),
        (3, 0, 1, 3, 3, 3, 5, 5, 5),
        strict=True,
    ):
        models[name] = arr[:, level, 1] + arr[:, level, 3]
    for label, factor in [
        ("residual0", 0),
        (MAIN, 0.10),
        ("residual25", 0.25),
        ("residual50", 0.50),
        ("residual100", 1),
        ("learned", (sum(target) + 1) / (len(target) + 2)),
    ]:
        models[label] = np.where(keep, joint[:, 1] + factor * s, d)
    models["unrestricted_size"] = joint[:, 1] + 0.10 * s
    return {k: np.clip(a, 0.001, 0.999) for k, a in models.items()}, joint


def bundle(root):
    train, held, omitted = collect(portal_rows(root))
    models, joint = predict(train, held)
    return (
        held,
        models,
        joint,
        {
            "source": CORE["new.zip"],
            "code_sha256": {k: sha(HERE / k) for k in CODE},
            "last_training_day": str(max(r.day for r, _ in train)),
            "trained": len(train),
            "omitted": omitted,
            "training": digest([(r.doc, i) for r, i in train]),
            "menu": digest([(r.doc, str(r.day), r.code) for r in held]),
            "held": dict(Counter(SIZE[r.code] for r in held)),
            "joint": fp(joint),
            "predictions": {k: fp(a) for k, a in models.items()},
        },
    )


def create(root, work):
    import numpy as np

    _, models, joint, meta = bundle(root)
    np.savez_compressed(private(work / ARRAY), joint=joint, **models)
    write_json(private(work / LOCK.name), meta)
    return meta


def read(root, work):
    import numpy as np

    held, p, joint, meta = bundle(root)
    if json.loads(LOCK.read_text()) != meta or sha(work / LOCK.name) != sha(LOCK):
        raise ValueError("Wrong decision lock")
    with np.load(work / ARRAY, allow_pickle=False) as z:
        if fp(z["joint"]) != meta["joint"] or any(fp(z[k]) != fp(a) for k, a in p.items()):
            raise ValueError("Forecast drift")
    return held, p, joint
