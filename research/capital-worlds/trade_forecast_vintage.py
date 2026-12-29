"""Separate checks of vintage availability at issue and retrospective outcome revisions."""

import json
from dataclasses import replace
from statistics import mean, median

from trade_forecast_challenge import PERIODS, generate, public_new
from trade_forecast_data import (
    CLASSES,
    COMPANION,
    FUTURE,
    HERE,
    LAST,
    ROOT,
    check,
    cutoff,
    month,
    pretty,
    read_pdf,
    sha,
    tag,
)
from trade_forecast_forms import TEST, calendar_map, generate_forms, public_forms
from trade_forecast_lock import INPUTS, SPLITS, predictions_bytes, public_check
from trade_forecast_model import METHODS, events, predict
from trade_forecast_score import aggregate, reduced, rounded, score_one

RESULTS = HERE / "trade_forecast_vintage_results.json"
MONTHS = tuple(t for period in PERIODS.values() for t in period)


def audit_cutoffs(panel, predictions, reports, extra, final, early, products):
    """Repeat each forecast from an empty history of predictions and a censored dataset."""
    call = public_check()["january_2027"]
    classes = {
        t: row
        for name, period in SPLITS.items()
        for t, row in zip(period, predictions[name], strict=True)
    }
    classes[FUTURE] = call
    supplementary = calendar_map(extra, public_new(call)["january_2027"])
    forms = dict(zip(TEST, products, strict=True))
    forms[FUTURE] = public_forms()["january_2027"]
    for t, expected in sorted(classes.items()):
        boundary = cutoff(t)
        known = [r for r in panel if r.t <= t - 3 and r.release < boundary]
        check(predict(known, [t]) == [expected], f"Final leaked at {t}")
        if t not in supplementary:
            continue
        available = {u: r for u, r in reports.items() if u <= t - 2 and r.usable < boundary}
        check(generate(known, available, [t]) == [supplementary[t]], f"Preliminary leaked at {t}")
        if t in forms:
            saved = generate_forms(
                {u: v for u, v in final.items() if u <= known[-1].t},
                {u: v for u, v in early.items() if u in available},
                {u: v for u, v in classes.items() if u <= t},
                {u: v for u, v in supplementary.items() if u <= t},
                through=t,
            )
            check(saved[-1] == forms[t], f"Product leaked at {t}")
    return len(classes), len(supplementary), len(forms)


def compare_columns(tables, column):
    """Recover the later report's China and rest-of-world quantities."""
    check(column in (2, 4) and len(tables) == 4, "Expected a comparison column")
    china, total = [[row[side][column] for row in tables] for side in (0, 1)]
    for values in (china, total):
        check(abs(values[0] - sum(values[1:])) <= 2, "Comparison totals disagree")
    rest = [v - c for v, c in zip(total[1:], china[1:], strict=True)]
    check(min(*china[1:], *rest) >= 0, "Negative later quantity")
    return [*china[1:], *rest]


def preliminary_audit(panel, reports, extra):
    """Separate revisions of the observation from the effect of adjusting the prediction."""

    def span(values):
        check(values and min(values) > 0, "Invalid publication interval")
        return [min(values), median(values), max(values)]

    def lags(attribute):
        return span([(getattr(r, attribute) - month(t + 1)).days + 1 for t, r in reports.items()])

    check(extra, "No early forecasts")
    matched = [(u, r) for u, r in reports.items() if u < len(panel)]
    changes = [
        abs(count - final) / final
        for t, row in matched
        for count, final in zip(row.tonnes[:3], panel[t].tonnes[:3], strict=True)
    ]
    check(len(changes) == 3 * len(matched) > 0, "No preliminary-final comparison")
    comparisons = {}
    for name, rows in extra.items():
        timely = (row["quantiles"] for row in rows if row["preliminary_usable"])
        pairs = [(q["early"][label], q["raw"][label]) for q in timely for label in CLASSES]
        check(pairs, "Missing early forecasts")
        comparisons[name] = {
            "timely_cells": len(pairs),
            "same_point": sum(x[2] == y[2] for x, y in pairs),
            "same_all_quantiles": sum(x == y for x, y in pairs),
        }
    return {
        "reports": len(reports),
        "release_lag_days_min_median_max": lags("released"),
        "usable_lag_days_min_median_max": lags("usable"),
        "post_cover_stamps": sum(r.modified > r.released for r in reports.values()),
        "paired_months": len(matched),
        "lead_over_final_days_min_median_max": span(
            [(panel[t].release - row.usable).days for t, row in matched]
        ),
        "china_cells": len(changes),
        "unchanged": changes.count(0),
        "mean_absolute_revision_over_final": mean(changes),
        "max_absolute_revision_over_final": max(changes),
        "adjusted_vs_raw": comparisons,
    }


def later_reports(panel, root=ROOT):
    documents = json.loads(INPUTS.read_bytes())["documents"]

    def pinned(name):
        path = root / "input" / name
        check(sha(path.read_bytes()) == documents[name][1], "Later report changed")
        return path

    result = []
    for t in MONTHS:
        code = tag(t)
        companion = pinned(f"ft900_{code}.pdf") if code in COMPANION else None
        report, tables = read_pdf(t, pinned(f"steelf_{code}.pdf"), companion)
        check(panel[t] == report, "Final changed during audit")
        result.append(
            {"t": t, "previous": compare_columns(tables, 2), "year_ago": compare_columns(tables, 4)}
        )
    return predictions_bytes(result)


def changed_events(first, second):
    check(len(first) == len(second) > 0, "No paired event trials")
    return {
        name: sum(a[j] != b[j] for a, b in zip(first, second, strict=True))
        for j, name in enumerate(("china_down", "offset"))
    }


def summarize(scores):
    return {
        method: reduced(aggregate([cell for s in scores for cell in s["losses"][method]]))
        for method in METHODS
    }


def rescore(panel, issued, months, revised):
    """Replace only the outcome. Keep scales, reference years and every prediction fixed."""
    old, new = [], []
    moved = []
    for row, t in zip(issued, months, strict=True):
        if t not in revised:
            continue
        observed = panel[t]
        updated = replace(observed, tonnes=tuple(revised[t]))
        old.append(score_one(row, observed))
        new.append(score_one(row, updated))
        moved.extend(
            abs(a - b) for a, b in zip(observed.tonnes[:3], updated.tonnes[:3], strict=True)
        )
    check(old and len(moved) == 3 * len(old), "No alternate outcomes")
    return {
        "origins": len(old),
        "china_cells_changed": sum(d > 0 for d in moved),
        "china_max_abs_change_t": max(moved),
        "events_changed": changed_events(
            [row["outcomes"] for row in old], [row["outcomes"] for row in new]
        ),
        "original": summarize(old),
        "later": summarize(new),
    }


def sensitivity(panel, predictions, raw, reports, extra):
    rows = [json.loads(line) for line in raw.splitlines()]
    check([row["t"] for row in rows] == list(MONTHS), "Missing report for vintage audit")
    years = {row["t"] - 12: row["year_ago"] for row in rows}
    previous = {row["t"] - 1: row["previous"] for row in rows}
    results = {
        "comparison_columns_sha256": sha(raw),
        "origins": len(rows),
        "preliminary": preliminary_audit(panel, reports, extra),
        "changes_using_reprinted_prior_year": changed_events(
            [events(panel[t].tonnes, panel[t - 12].tonnes) for t in MONTHS],
            [events(panel[t].tonnes, years[t - 12]) for t in MONTHS],
        ),
    }
    for gap, revised in ((1, previous), (12, years)):
        results[f"after_{gap}m"] = {}
        for name, period in PERIODS.items():
            scores = rescore(panel, predictions[name], period, revised)
            expected = sum(t + gap <= LAST for t in period)
            check(scores["origins"] == expected, "Anniversary accounting")
            results[f"after_{gap}m"][name] = scores
    return rounded(results)


def verify_vintages(panel, predictions, reports, extra, root, rebuild):
    path = root / "work" / "later_columns.jsonl"
    raw = later_reports(panel, root) if rebuild else path.read_bytes()
    check(
        pretty(sensitivity(panel, predictions, raw, reports, extra)) == RESULTS.read_bytes(),
        "Vintage audit changed",
    )
    if rebuild:
        path.write_bytes(raw)
