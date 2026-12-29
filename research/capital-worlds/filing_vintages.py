"""Post-score calendar checks. Later nomenclature never supplies model features."""

import json
from dataclasses import replace
from pathlib import Path

from filing_inputs import HERE, TAPES, checked, concordance, districts, hhi, sha

from research.reallocation.trade_tape import CHINA, ZERO, read_month

VINTAGES = ("1807", "1812")


def vintage_pins():
    documents = json.loads((HERE.parent / "reallocation/files.json").read_text())["documents"]
    return {
        str(TAPES / key): documents[key]["sha256"] for key in (f"IMDB{v}.ZIP" for v in VINTAGES)
    }


def match(menus, records, schedule):
    lines = {m.code[:8] for m in menus}
    observed = {c for c in schedule if c[:8] in lines}
    planned = {m.code for m in menus}
    if observed != planned:
        raise ValueError("Eligible suffixes changed")
    outside = [r for r in records if r.code not in observed]
    return {
        "eligible": len(observed),
        "outside": len(outside),
        "valid_elsewhere": sum(r.code in schedule for r in outside),
        "valid_elsewhere_granted": sum(r.label for r in outside if r.code in schedule),
        "invalid_suffix_same_line": sum(r.code[:8] in lines for r in outside),
    }


def activity(m, tape, cards, ports):
    key = m.code.encode()
    values = tape.origin.get(key, {})
    china = values.get(CHINA, ZERO)[3]
    other = sum(v[3] for k, v in values.items() if k != CHINA)
    weights = [v for v in ports[key].values() if v > 0]
    if sum(weights) != china or min(china, other, cards[key]) < 0:
        raise ValueError("Wrong April district totals")
    recent = replace(
        m, china=china, outside=other, cards=cards[key], ports=len(weights), port_hhi=hhi(weights)
    )
    return recent.activity()


def check(root, train, test):
    import numpy as np
    from filing_game import binary_fit
    from filing_metrics import paired, score
    from filing_order import VARIED, challenge
    from filing_predict import Scale, design
    from scipy.special import expit

    paths = {"1804": checked(root, "IMDB1804.ZIP")}
    for name, key in vintage_pins().items():
        path = Path(root) / name
        if sha(path) != key:
            raise ValueError("Wrong later schedule")
        paths[path.stem[-4:]] = path
    schedules = {}
    for vintage, path in paths.items():
        table = concordance(path)
        schedules[vintage] = {str(s.n): match(s.menu, s.records, table) for s in (train, test)}
    # This extension alone sees any 2018 activity. Only January through April.
    april = read_month(Path(root) / TAPES, "201804")
    cards, ports, total = districts(paths["1804"])
    menu = train.menu + test.menu
    split = len(train.menu)
    raw = np.asarray([activity(m, april, cards, ports) for m in menu])
    previous = design(menu, split, "activity")
    scalar = np.asarray([m.activity() for m in menu])
    width = Scale.learn(scalar[:split]).apply(scalar).shape[1]
    sectors = previous[:, 1 + width :]
    today = Scale.learn(raw[:split]).apply(raw)
    recent = np.column_stack((previous[:, :1], today, sectors))
    # Append latest varying measurements to the old design only once.
    add = np.flatnonzero((raw[:split] != scalar[:split]).any(axis=0))
    update = Scale.learn(raw[:split, add]).apply(raw[:, add])
    both = np.column_stack((previous, update))
    if tuple(add) != VARIED or not sectors.shape[1]:
        raise ValueError("Insufficient activity measurements")
    out = {}
    for stage in ("file", "early", "grant", "any"):
        pred = {}
        target = train.grants if stage == "grant" else train.y[stage]
        w = train.counts if stage == "grant" else None
        for name, x in (("annual", previous), ("spring", recent), ("combined", both)):
            param, _ = binary_fit(x[:split], target, w)
            hold = expit(x[split:] @ param)
            pred[name] = hold[test.position[test.initial]] if stage == "grant" else hold
        if stage == "grant":
            original = test.marks
            pred["game"] = original["game_post"]
            groups = [a.post.code[:4] for a in test.first]
        else:
            original = test.products[stage]
            pred["game"] = original["game"]
            groups = [m.code[:4] for m in test.menu]
        if not np.allclose(pred["annual"], original["activity"], atol=1e-12, rtol=0):
            raise ValueError("Different annual forecast")
        out[stage] = {
            "score": score(test.y[stage], pred),
            "advantage": paired(test.y[stage], pred, "game", "combined", {"hs4": groups}),
        }
    updated, late_file, late_mark = update_games(train, test, update, both)
    return {
        "schedules": schedules,
        "cards": total,
        "april": april.checks,
        "scores": out,
        "updated": updated,
        "order": challenge(train, test, raw, late_file, late_mark),
    }


def update_games(train, test, extra, activity):
    """Give the same new activity block to both application games and the full logit."""
    import numpy as np
    from filing_game import GAIN, REGIMES, Z, binary_fit, build, entry, estimate
    from filing_hurdle import hurdle_scores, joint_loss
    from filing_metrics import cluster, paired, score
    from filing_pool import arrive
    from filing_posts import calendar
    from filing_predict import Scale, design, history_matrix
    from filing_private import build as independent
    from filing_private import fit_private
    from scipy.special import expit

    menu = train.menu + test.menu
    split = len(train.menu)
    x = np.column_stack((design(menu, split, "full"), extra))
    p = np.array([m.prior for m in menu])
    k, g = train.counts, train.grants
    counts = (x[:split], p[:split], k, g)
    run = {}
    residual = {}
    for key in ("game", "mixture", "no_proof", "adverse"):
        rule = REGIMES[key]
        param, starts = proofless_fit(*counts) if key == "no_proof" else estimate(*counts, rule)
        law, deriv = build(x, p, param, rule)
        if np.min(deriv[0]) <= 0 or np.min(deriv[2]) <= 0:
            raise ValueError("Late-activity clipping")
        if not rule.statistical:
            implied = entry(law.rate, law.success, GAIN, rule.overlap)
            residual[key] = np.max(abs(implied - law.rate / law.mass))
        run[key] = (law, np.broadcast_to(Z, law.rate.shape), starts)
    param, starts = fit_private(*counts)
    individual, data = independent(x, p, param)
    if individual.error >= 1e-12 or np.any(abs(data[-2]) >= 40) or np.any(abs(data[-1]) >= 27):
        raise ValueError("Late-activity private law")
    run["private"] = (individual.states, individual.high, starts)
    residual["private"] = individual.error
    if not max(residual.values()) < 1e-12:
        raise ValueError("Late equilibrium failure")
    loc = test.position[test.initial] + split
    lags = calendar(train.rows)
    pred_file = {name: law.opening()[split:] for name, (law, _, _) in run.items()}
    pred_mark = {
        name: arrive(law, high, loc, test.first, lags)[1] for name, (law, high, _) in run.items()
    }
    joint = {
        key: joint_loss(law, slice(split, None), test.counts, test.grants)
        for key, (law, _, _) in run.items()
    }
    hurdles = {}
    for key, features in (("full", x), ("activity", activity)):
        beta, _ = binary_fit(features[:split], train.y["file"])
        event = expit(features @ beta)
        pred_file[key] = event[split:]
        beta, _ = binary_fit(features[:split], g, k)
        mark = expit(features @ beta)
        pred_mark[key] = mark[loc]
        hurdles[key], losses = hurdle_scores(features, train, test, key, mark, event)
        joint.update(losses)
    first = train.first
    raw = history_matrix(first, "both")
    scale = Scale.learn(raw)
    train_x = np.column_stack((x[train.position[train.initial]], scale.apply(raw)))
    test_x = np.column_stack((x[loc], scale.apply(history_matrix(test.first, "both"))))
    b, _ = binary_fit(train_x, train.y["grant"])
    pred_mark["both"] = expit(test_x @ b)
    out = {
        "starts": {k: details for k, (_, _, details) in run.items()},
        "residual": residual,
        "hurdles": hurdles,
        "joint": {k: v.mean() for k, v in joint.items()},
        "private_over_activity_beta": cluster(
            joint["activity_beta"] - joint["private"], [m.code[:4] for m in test.menu]
        ),
    }
    for stage, pred in (("file", pred_file), ("grant", pred_mark)):
        headings = (
            [m.code[:4] for m in test.menu]
            if stage == "file"
            else [a.post.code[:4] for a in test.first]
        )
        y = test.y[stage]
        out[stage] = {
            "score": score(y, pred),
            "over_activity": {
                name: paired(
                    y, pred, name, "activity", {"hs4": headings, "hs2": [h[:2] for h in headings]}
                )
                for name in ("game", "private", "full")
            },
        }
    return out, pred_file, pred_mark


def proofless_fit(x, p, k, g):
    """Same starts and objective. Resolve the single near-active saturation explicitly."""
    import numpy as np
    from filing_game import REGIMES, RIDGE, binary_fit, objective, optimize

    args = (x, p, k, g, REGIMES["no_proof"])
    d = x.shape[1]
    seeds = np.zeros((3, 2 * d))
    seeds[:2, 0] = (1, 2.8)
    seeds[:2, d] = (-1.5, -3)
    seeds[2, :d] = np.linalg.solve(x.T @ x + len(x) * RIDGE * np.eye(d), x.T @ np.log(k + 0.25))
    seeds[2, 0] += np.log(3)
    seeds[2, d:] = binary_fit(x, g, k)[0]
    runs = []
    for seed in seeds:
        param, diag = optimize(
            lambda b: objective(b, *args),
            seed,
            check=lambda b: objective(b, *args, stationarity=True),
        )
        if diag["max_gradient"] > 2e-5:
            param, diag = polish(param, args, diag)
        runs.append((param, diag))
    best, info = min(runs, key=lambda r: r[1]["objective"])
    if info["max_gradient"] > 2e-5:
        raise ValueError("Unstable late proofless fit")
    return best, [d for _, d in runs]


def cap_constraint(b, row, multiplier, overlap):
    """Log benefit at the participation cap for a high applicant, no proof effect."""
    import numpy as np
    from scipy.special import expit

    d = len(row)
    a = expit(row @ b[d:])
    pressure = overlap * multiplier * np.exp(row @ b[:d]) * a
    jac = np.concatenate((-pressure * row, (1 - pressure) * (1 - a) * row))
    return np.log(2 * a) - pressure, jac


def polish(param, args, diag):
    import numpy as np
    from filing_game import GAIN, M, build, objective
    from scipy.optimize import minimize

    x, p, _, _, rule = args
    if rule.premium or rule.statistical or rule.pooled:
        raise ValueError("Expected proofless specification")
    law, _ = build(x, p, param, rule)
    gap = np.log(2 * GAIN * law.success) - rule.overlap * law.success * law.mass
    active = np.argwhere(abs(gap) < 1e-6)
    if len(active) != 1 or GAIN[active[0, 1]] != 1:
        raise ValueError("Not a single high-type boundary")
    i, j = active[0]

    def cap(b):
        return cap_constraint(b, x[i], M[j], rule.overlap)

    fit = minimize(
        lambda b: objective(b, *args),
        param,
        method="SLSQP",
        jac=True,
        constraints={"type": "eq", "fun": lambda b: cap(b)[0], "jac": lambda b: cap(b)[1]},
        options={"ftol": 1e-14, "maxiter": 300},
    )
    value, grad = objective(fit.x, *args, stationarity=True)
    if (
        not fit.success
        or not np.isfinite(value)
        or value > diag["objective"] + 1e-9
        or abs(cap(fit.x)[0]) > 1e-10
        or not np.max(abs(grad)) <= 2e-5
    ):
        raise ValueError(f"Unresolved cap: {fit.message}, {value}, {np.max(abs(grad))}")
    return fit.x, {
        "objective": value,
        "max_gradient": np.max(abs(grad)),
        "one_side": np.max(abs(fit.jac)),
        "steps": fit.nit,
        "before": diag,
    }
