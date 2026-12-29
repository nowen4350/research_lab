"""Score readable first filings, joint dependence and independent difficulties."""

import json
import tarfile
from collections import Counter
from pathlib import Path

import numpy as np
from filing_download import ENDPOINT, LIMIT, pilot, public_id
from filing_forms import TARGETS, decode_archive
from filing_game import PROOF
from filing_inputs import HERE, LOCAL, sha
from filing_lock import require
from filing_measurement import flexibility, high_envelope, linked
from filing_metrics import loss, paired, score
from filing_pool import CONCENTRATION, LOCK, arrive, forecast
from filing_posts import calendar
from filing_private import build, fit_private
from filing_repeat_score import manifest
from filing_selection import analyze_claims
from scipy.special import betaln, gammaln, logsumexp


def exact_loss(n, k, rate, precision):
    """Minus the log probability of a particular ordered binary vector."""
    if not (0 < rate < 1 and precision > 0):
        raise ValueError("Invalid mixing law")
    a, b = precision * rate, precision * (1 - rate)
    return betaln(a, b) - betaln(a + k, b + n - k)


def partitions(groups):
    return {
        key: np.unique(np.asarray(value), return_inverse=True)[1] for key, value in groups.items()
    }


def joint(y, groups, rate, precision):
    if not len(y):
        return {"n": 0}
    result = {
        "n": len(y),
        "yes": int(y.sum()),
        "loss": {"independent": loss(y, rate).mean()},
        "structure": {},
    }
    for key, labels in groups.items():
        n = np.bincount(labels)
        k = np.bincount(labels, weights=y)
        result["loss"][key] = exact_loss(n, k, rate, precision).sum() / len(y)
        result["structure"][key] = {
            "groups": int((n > 0).sum()),
            "repeated": int((n > 1).sum()),
            "mixed": int(((k > 0) & (k < n)).sum()),
            "pairs": int((n * (n - 1)).sum() / 2),
            "discordant": int((k * (n - k)).sum()),
        }
    return result


def joint_stress(y, groups, headings, rate):
    result = joint(y, groups, rate, 1.0)
    if not len(y):
        return result
    result["gain"] = {
        key: result["loss"][key] - result["loss"]["name"] for key in ("code", "independent")
    }
    result["delete"] = {}
    for level, partition in (("name", groups["name"]), ("hs4", headings)):
        effects = []
        for excluded in np.unique(partition):
            take = partition != excluded
            if take.any():
                values = joint(y[take], {k: v[take] for k, v in groups.items()}, rate, 1.0)["loss"]
                effects.append({key: values[key] - values["name"] for key in result["gain"]})
        result["delete"][level] = (
            {
                key: [min(e[key] for e in effects), max(e[key] for e in effects)]
                for key in result["gain"]
            }
            if effects
            else None
        )
    result["enough"] = bool(
        len(y) >= 30
        and 0 < y.sum() < len(y)
        and all(result["structure"][k]["repeated"] >= 10 for k in ("code", "name"))
    )
    result["passes"] = bool(
        result["enough"]
        and min(result["gain"].values()) >= 0.01
        and all(item and min(v[0] for v in item.values()) > 0 for item in result["delete"].values())
    )
    return result


def posting_history(plan, keep, y):
    rate = plan.rates["neither"]
    result = {}
    pred = {k: np.asarray(values)[keep] for k, (_, values) in plan.history.items()}
    pred["base"] = np.full(len(y), rate)
    for key, (count, _) in plan.history.items():
        known = np.asarray(count)[keep] > 0
        result[key] = {
            "support": score(y[known], {k: p[known] for k, p in pred.items()})
            if known.any()
            else {"n": 0},
            "groups": len(set(np.array(plan.groups[key])[keep][known])),
        }
    return {"all": score(y, pred), **result}


def forecast_scores(plan, answers, keep):
    if not keep.any():
        return {"n": 0}
    groups = partitions({k: np.asarray(v)[keep] for k, v in plan.groups.items()})
    headings = np.asarray([c[:4] for c in plan.groups["code"]])[keep]
    labels = {
        t: np.array([r.outcome(t) for r, ok in zip(answers, keep, strict=True) if ok])
        for t in TARGETS
    }
    y = labels["neither"]
    pred = {k: v[keep] for k, v in plan.probabilities.items()}
    models = score(y, pred)
    comparison = {
        k: paired(y, pred, "private", k, {"hs4": headings, "name": groups["name"]})
        for k in ("rate", "common", "control")
    }
    rank = models["values"]["private_literal"][-1]
    repaired = bool(
        rank is not None
        and rank > 0.5
        and all(
            comparison[k]["gain"] >= 0.01 and comparison[k]["hs4"].get("delete", [-1])[0] > 0
            for k in ("rate", "common")
        )
    )
    rates = plan.rates
    return {
        "n": len(y),
        "joint": joint_stress(y, groups, headings, rates["neither"]),
        "precision": {str(c): joint(y, groups, rates["neither"], c) for c in CONCENTRATION[1:]},
        "secondary": {
            t: joint(labels[t], groups, rates[t], 1.0) for t in TARGETS if t != "neither"
        },
        "history": posting_history(plan, keep, y),
        "individual": models,
        "reverse_gain": comparison,
        "repaired": repaired,
    }


def evaluate_sample(plan, answers, hashes, previous):
    if [a.doc for a in answers] != [r.post.doc for r in plan.selected]:
        raise ValueError("Remainder selection changed")
    counts = Counter(hashes.values())
    readable = np.array([a.status == "linked" for a in answers])
    distinct = np.array(
        [
            a.status == "linked" and counts[hashes[a.doc]] == 1 and hashes[a.doc] not in previous
            for a in answers
        ]
    )
    return {
        "attempted": len(answers),
        "status": dict(Counter(a.status for a in answers)),
        "earlier_pdf": sum(a.status == "linked" and hashes[a.doc] in previous for a in answers),
        "original": forecast_scores(plan, answers, distinct),
        "all": forecast_scores(plan, answers, readable),
        "fitting": {k: plan.fit[k] for k in ("common", "private", "residual")},
        "slopes": {
            k: v["beta"][-1]
            for k, v in plan.fit["calibration"].items()
            if k.startswith(("common", "private"))
        },
    }


def marked(law, positions, counts, grants):
    """Negative joint log likelihood per code for counts and ordered marks."""
    k = counts[:, None]
    g = grants[:, None]
    rates = law.rate[positions]
    a = law.success[positions]
    state = np.log(law.weight[positions]) - rates + k * np.log(rates) - gammaln(k + 1)
    total = state + g * np.log(a) + (k - g) * np.log1p(-a)
    return {
        "counts": -logsumexp(state, axis=1).mean(),
        "joint": -logsumexp(total, axis=1).mean(),
        "names": law.average(law.rate)[positions].sum(),
    }


def forward(plan, train, test, pairs):
    from filing_hurdle import diagnostics, envelope
    from filing_order import fair

    split = plan.split
    p = np.array([m.prior for m in train.menu + test.menu])
    params, starts = fit_private(plan.features[:split], p[:split], train.counts, train.grants)
    law, parts = build(plan.features, p, params)
    if law.error > 1e-12 or np.any(abs(parts[-2]) >= 40) or np.any(abs(parts[-1]) >= 27):
        raise ValueError("Unstable forward probabilities")
    result = {"starts": starts, "residual": law.error}
    states = law.states
    lags = calendar(train.rows)
    for sample, key, offset in ((train, "development", 0), (test, "held", split)):
        first = sample.first
        _, a = arrive(states, law.high, plan.positions(first), first, lags)
        pos = np.arange(offset, offset + len(sample.menu))
        forecasts = {}
        for step, prob in (
            ("file", states.opening()[pos]),
            ("grant", a),
            ("any", states.award()[pos]),
        ):
            old = sample.marks if step == "grant" else sample.products[step]
            name = "game_post" if step == "grant" else "game"
            forecasts[step] = score(sample.y[step], {"private": prob, "common": old[name]})
        forecasts["likelihood"] = {
            k: marked(v, pos, sample.counts, sample.grants)
            for k, v in (
                ("private", states),
                ("common", plan.states["game"]),
                ("mixture", plan.states["mixture"]),
            )
        }
        result[key] = forecasts
        if key == "held":
            result["opponents"] = diagnostics(plan, train, test, law, a)
            result["calibration"] = fair(train, test, states.opening()[pos], a)
    active = np.flatnonzero(test.counts)
    k = test.counts[active]
    pos = active + split
    weight = states.posterior(pos, np.ones(len(k)), k, arrival=False)
    high = law.high[pos]
    positive = {p.code for p, x in pairs if x}
    yes = sum(x for _, x in pairs)
    seen = np.array([test.menu[i].code in positive for i in active])
    report = {}
    for key, factor in (("high", 1.0), ("proof", PROOF[-1])):
        q = (weight * (1 - (1 - factor * high) ** k[:, None])).sum(axis=1)
        report[key] = high_envelope(q, seen, expected_active=states.opening()[split:].sum())
        report[key]["expected_answers"] = np.sum(weight * factor * high * k[:, None])
        report[key]["completion"] = envelope(k, high * factor, weight, yes, len(pairs) - yes)
    result["coverage"] = report
    return result


def all_first(sample, example, cohorts):
    """Check exhaustive coverage of first postings. Leave the pilot out."""
    selected = []
    answers = []
    for rows, items in cohorts:
        for row, answer in zip(rows, items, strict=True):
            if row.post.doc != answer.doc:
                raise ValueError("Census order")
            if row.initial:
                selected.append(row)
                answers.append(answer)
    target = {r.post.doc for r in sample.first if public_id(sample.n, r.post) != example}
    if {a.doc for a in answers} != target or len(answers) != len(target):
        raise ValueError("Missing or duplicated first attempts")
    pairs = linked(selected, answers)
    return {
        "attempted": len(answers),
        "status": dict(Counter(a.status for a in answers)),
        "flexibility": flexibility(pairs),
        "association": analyze_claims(selected, answers, sample.records),
    }, pairs


def summarize(pool, raw, hashes, previous, plan, samples, examples, initial, extra):
    from filing_reporting import analyze, forecast_marks
    from filing_support import support
    from filing_switch import witness

    complete = {}
    combined = []
    census = {}
    attempts = {}
    records = {n: {v.doc: v for v in s.records} for n, s in samples.items()}
    for n in (1, 2):
        groups = [initial[n], extra[n]]
        if n == 1:
            groups.append((pool.selected, raw))
        complete[str(n)], rows = all_first(samples[n], examples[n], groups)
        combined.extend(rows)
        census[n] = [(records[n][p.doc], x) for p, x in rows]
        attempts[n] = [
            (records[n][a.doc], a, r.initial)
            for selected, answers in groups
            for r, a in zip(selected, answers, strict=True)
        ]
    network = support(attempts, samples)
    for n, items in attempts.items():
        network[str(n)]["switch"] = witness([(p, a) for p, a, first in items if first])
    remainder = [
        (records[1][a.doc], a.outcome("neither") if a.status == "linked" else -1) for a in raw
    ]
    return {
        "fresh": evaluate_sample(pool, raw, hashes, previous),
        "census": complete,
        "combined": flexibility(combined),
        "forward": forward(plan, samples[1], samples[2], census[2]),
        "earlier_statements": forecast_marks(plan, samples, census),
        "reporting": analyze(census, remainder, pool.rates["neither"]),
        "support": network,
    }


def evaluate_pool(root, plan, samples, initial, extra):
    from filing_integrity import audit

    examples = {n: pilot(root, n) for n in (1, 2)}
    pool, record = forecast(
        {n: s.menu for n, s in samples.items()},
        {n: s.rows for n, s in samples.items()},
        {n: pair[0] for n, pair in initial.items()},
        {n: pair[1] for n, pair in initial.items()},
        extra[1][0],
        examples[1],
    )
    require(LOCK, record)
    path = Path(root) / LOCAL / "remainder.tar.xz"
    receipt = json.loads((HERE / "filing-remainder.json").read_text())
    if (
        receipt["bytes"] != path.stat().st_size
        or receipt["sha256"] != sha(path)
        or receipt["name"] != path.name
        or receipt["endpoint"] != ENDPOINT
        or receipt["documents"] != len(pool.selected)
        or receipt["byte_limit"] != LIMIT
    ):
        raise ValueError("Wrong remainder archive")
    previous = {
        item["sha256"]
        for key in ("forms1", "forms2", "replica1", "replica2")
        for item in manifest(path.with_name(key + ".tar.xz"))
        if item["status"] == "pdf"
    }
    hashes = {
        r.post.doc: item["sha256"]
        for r, item in zip(pool.selected, manifest(path), strict=True)
        if item["status"] == "pdf"
    }
    with tarfile.open(path, "r|xz") as archive:
        responses = decode_archive(archive, 1, pool.selected)
    result = summarize(pool, responses, hashes, previous, plan, samples, examples, initial, extra)
    result["integrity"] = audit(root, samples, initial, extra, pool, responses)
    return result
