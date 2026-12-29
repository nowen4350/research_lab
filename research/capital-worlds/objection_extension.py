"""Quarter-ahead falsifier using only public request covariates and an April book.

The calendar endpoints and sign comparisons are in objection-reversal-protocol.md.
This module has no routine for extracting the two new outcome vectors.
"""

import argparse
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import groupby
from math import log, log1p
from pathlib import Path

from objection_archive import SELLERS, private
from objection_game import equilibrium, response_score, standardize
from objection_history import Event, Prior, answer, dates, keys
from objection_inputs import (
    CORE,
    HERE,
    PRE,
    Book,
    Claim,
    digest,
    parse_marks,
    portal_rows,
    request,
    seller_name,
    sha,
    us_date,
    write_json,
)
from objection_lock import fp

START = date(2019, 10, 1)
END = date(2020, 2, 1)
VINTAGE = date(2020, 4, 1)
BOUNDARY = date(2020, 7, 1)
STOP = date(2020, 10, 1)
MATURITY = timedelta(days=60)
RECENT = timedelta(days=89)
RIDGE = 10.0
LOCK = HERE / "objection-reversal-predictions.json"
ARRAYS = "probabilities-later.npz"
CODE = (
    "objection-reversal-protocol.md",
    "objection-protocol.md",
    "objection_archive.py",
    "objection_inputs.py",
    "objection_history.py",
    "objection_game.py",
    "objection_lock.py",
    "objection_score.py",
    "objection_extension.py",
    "objection_contrast.py",
)

# Pivotal gain, sign of utility shift, load dimension.
FITS = {
    "calibrated": (0, 0, 0),
    "pivotal": (2, 0, 0),
    "ordinary": (2, -1, 0),
    "reverse": (2, 1, 0),
    "reverse_alone": (0, 1, 0),
    "frozen": (2, -1, 1),
    "frozen_reverse": (2, 1, 1),
    "outside": (2, -1, 2),
    "outside_reverse": (2, 1, 2),
    "free": (0, 0, 0),
}
CLIPPED = ("frequency", "pivotal", "ordinary", "reverse")
MODELS = ("frequency", "recent", "rate", *FITS, *("floor_" + k for k in CLIPPED))


def collect(root):
    book = Book()
    for header, row in portal_rows(root):
        d = us_date(row[header.index("received_date")])
        if d >= STOP:
            continue
        r = request({k: v for k, v in zip(header, row, strict=True) if k in PRE}, True)
        if r.doc in book.requests:
            raise ValueError("Duplicated portal request")
        book.requests[r.doc] = r
        if d >= VINTAGE:
            continue
        for name, stamp in parse_marks(row[header.index("objections")]):
            book.claims[r.doc].append(Claim(0, seller_name(name), stamp=stamp))
    return book


def vintage(r):
    return min(VINTAGE, r.day.replace(day=1))


def calendar(book):
    history, training, labels, held = [], [], [], []
    for r in sorted(book.requests.values(), key=lambda r: (r.day, r.doc)):
        if r.day >= VINTAGE:
            if r.doc in book.claims or r.doc in book.flags:
                raise ValueError("Outcome supplied in test window")
            if r.day < STOP:
                held.append(r)
            continue
        seen = dates(r, book.claims.get(r.doc, ()), "any", True)
        history.append(Event(r, r.day + MATURITY, seen))
        if START <= r.day < END:
            training.append(r)
            labels.append(answer(seen, VINTAGE - timedelta(days=1)))
    if not labels or not held:
        raise ValueError("Missing vintage")
    return training + held, labels, history


def priors(history, asof):
    """Recent means the latest 90 *mature* request days at the vintage."""
    broad, recent = Prior(), Prior()
    broad.schedule(history)
    broad.advance(asof)
    recent.schedule([ev for ev in history if asof - RECENT <= ev.enter <= asof])
    recent.advance(asof)
    return broad, recent


def loads(active, when):
    totals = [0.0] * 3
    codes = defaultdict(lambda: [0.0] * 3)
    for r, responding in active.values():
        amount = r.tonnes / 1e6 * max(0, 1 - (when - r.day).days / 365)
        for j in responding:
            totals[j] += amount
            codes[r.code[:4]][j] += amount
    return totals, codes


def rate(counts, j):
    p = 0.02
    for cell in counts[:3]:
        p = (cell[j + 1] + 15 * p) / (cell[0] + 15)
    return p


def odds(p):
    return log(p / (1 - p))


def features(r, broad, recent):
    old, fresh = [[p.counts[j, k] for j, k in enumerate(keys(r)[:5])] for p in (broad, recent)]
    result = []
    size = log1p(r.tonnes)
    for j in range(3):
        base, short = rate(old, j), rate(fresh, j)
        x = [
            odds(base),
            odds(short),
            size,
            size * size,
            float(r.kg is None),
            r.unavailable if r.unavailable is not None else 0.5,
            float(r.unavailable is None),
            float(r.unavailable == 1),
            float(r.china),
            float(r.sole_china),
        ]
        for cell in (old[2], fresh[2], old[3], old[4]):
            n, *resp = cell
            own = resp[j]
            x.extend([log1p(n), log1p(own), log1p(sum(resp) - own), (own + 0.3) / (n + 15)])
        result.append((x, base, short))
    return result


@dataclass
class Panel:
    rows: list
    y: object
    x: object
    base: object
    short: object
    charges: object
    vintages: dict

    def cuts(self):
        n = len(self.y)
        m = sum(r.day < BOUNDARY for r in self.rows)
        if not 0 < n < m < len(self.rows):
            raise ValueError("Missing panel")
        return {"fit": slice(0, n), "Q2": slice(n, m), "Q3": slice(m, None)}


def design(book):
    import numpy as np

    rows, labels, history = calendar(book)
    x, rate0, rate1, weight = [], [], [], []
    audit = {}
    for d, batch in groupby(rows, vintage):
        broad, recent = priors(history, d)
        fixed, _ = loads(broad.active, d)
        audit[d.isoformat()] = {
            "matured": sum(ev.enter <= d for ev in history),
            "named": len(broad.active),
            "load_mt": fixed,
        }
        for t, requests in groupby(batch, key=lambda r: r.day):
            aged, sector = loads(broad.active, t)
            for r in requests:
                for j, (v, p, q) in enumerate(features(r, broad, recent)):
                    x.append(v)
                    rate0.append(p)
                    rate1.append(q)
                    outside = max(0, aged[j] - sector[r.code[:4]][j])
                    weight.append([z + r.tonnes / 1e6 for z in (aged[j], fixed[j], outside)])
    xx = standardize(np.asarray(x), 3 * len(labels))
    return Panel(
        rows,
        np.asarray(labels, dtype=float),
        np.column_stack((np.tile(np.eye(3), (len(rows), 1)), xx)),
        np.asarray(rate0).reshape(-1, 3),
        np.asarray(rate1).reshape(-1, 3),
        np.log1p(0.09 * np.asarray(weight).reshape(-1, 3, 3)),
        audit,
    )


def objective(beta, x, y, gain, offset):
    import numpy as np

    u, p, _ = equilibrium((x @ beta).reshape(-1, 3) + offset, gain)
    f = np.sum(np.logaddexp(0, u) - y * u)
    g = x.T @ response_score(p, y, gain).ravel()
    g[3:] += RIDGE * beta[3:]
    return f + 0.5 * RIDGE * (beta[3:] @ beta[3:]), g


def fit(panel):
    import numpy as np
    from scipy.optimize import minimize
    from scipy.special import logit

    y, n = panel.y, len(panel.y)
    if np.any((y.mean(axis=0) == 0) | (y.mean(axis=0) == 1)):
        raise ValueError("No training variation")
    p = {
        "frequency": panel.base,
        "recent": panel.short,
        "rate": np.tile(y.mean(axis=0), (len(panel.rows), 1)),
    }
    params, checks = {}, {}
    for model, (gain, sign, idx) in FITS.items():
        x = panel.x
        if model == "free":
            extra = standardize(panel.charges[:, :, 0].reshape(-1, 1), 3 * n)
            x = np.column_stack([x, x[:, :3] * extra])
        offset = logit(panel.base) + sign * panel.charges[:, :, idx]
        opt = minimize(
            objective,
            np.zeros(x.shape[1]),
            args=(np.ascontiguousarray(x[: 3 * n]), y, gain, offset[:n]),
            method="L-BFGS-B",
            jac=True,
            options={"maxiter": 1000, "maxcor": 35, "gtol": 1e-6, "ftol": 1e-13},
        )
        grad = float(np.max(abs(opt.jac)))
        if not opt.success or not grad < 0.005:
            raise ArithmeticError((model, opt.message, grad))
        _, p[model], err = equilibrium((x @ opt.x).reshape(-1, 3) + offset, gain)
        params[model] = opt.x
        checks[model] = [int(opt.nit), grad, err]
        if not np.isfinite(p[model]).all() or not err < 1e-12:
            raise ArithmeticError("Invalid equilibrium")
    for k in CLIPPED:
        p["floor_" + k] = np.clip(p[k], 0.001, 0.999)
    return p, params, checks


def spec():
    return {
        "sellers": list(SELLERS),
        "models": list(MODELS),
        "source": CORE["new.zip"],
        "code_sha256": {name: sha(HERE / name) for name in CODE},
        "definition": "Row-major little-endian f64 with ASCII Python shape tuple prefix",
    }


def lock(panel, forecasts, params, checks):
    return {
        **spec(),
        "order": digest([[r.doc, r.day.isoformat()] for r in panel.rows]),
        "vintages": panel.vintages,
        "training_labels": fp(panel.y),
        "training_events": panel.y.sum(axis=0).astype(int).tolist(),
        "x": fp(panel.x),
        "charges": fp(panel.charges),
        "parameters": {k: fp(params[k]) for k in FITS},
        "diagnostics": checks,
        "sizes": {k: len(panel.rows[cut]) for k, cut in panel.cuts().items()},
        "probabilities": {
            k: {m: fp(forecasts[m][cut]) for m in MODELS} for k, cut in panel.cuts().items()
        },
    }


def create(root, work):
    import numpy as np

    panel = design(collect(root))
    p, beta, checks = fit(panel)
    commit = lock(panel, p, beta, checks)
    print("Later tests", commit["sizes"], "models", len(p), flush=True)
    np.savez_compressed(private(work / ARRAYS), **p, **{"beta_" + k: v for k, v in beta.items()})
    write_json(private(work / LOCK.name), commit)
    if LOCK.is_file() and json.loads(LOCK.read_text()) != commit:
        raise ValueError("Changed second lock")
    return commit


def read(root, work):
    import numpy as np

    target = json.loads(LOCK.read_text())
    if target != json.loads((work / LOCK.name).read_text()):
        raise ValueError("Unverified local prediction digest")
    panel = design(collect(root))
    with np.load(work / ARRAYS, allow_pickle=False) as archive:
        p = {k: archive[k] for k in MODELS}
        beta = {k: archive["beta_" + k] for k in FITS}
    if lock(panel, p, beta, target["diagnostics"]) != target:
        raise ValueError("Later forecasts did not reproduce")
    return panel, p


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    create(args.root, private(args.work))
    print(LOCK.name, sha(args.work / LOCK.name))
