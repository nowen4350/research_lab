"""Aggregate the two anonymized METR releases without linking identifiers."""

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction
from statistics import median


@dataclass(frozen=True)
class Issue:
    dev: str
    allowed: bool
    status: str
    expected: Fraction | None
    actual: Fraction | None
    review: Fraction | None
    panel: bool
    predicted: Fraction | None


def minutes(value):
    try:
        return Fraction(value) if value else None
    except (ValueError, ZeroDivisionError):
        return None


def read_tasks(root, wave):
    old = wave == "early"
    with (root / (wave + ".csv")).open(newline="") as f:
        data = list(csv.DictReader(f))
    seen = set()
    tasks = []
    if not data:
        raise ValueError("Empty study")
    for r in data:
        if old:
            key = r["issue_id"]
            allowed = {"0.0": False, "1.0": True}[r["ai_treatment"]]
            item = Issue(
                r["dev_id"],
                allowed,
                "complete",
                minutes(r["predicted_time_no_ai"]),
                minutes(r["initial_implementation_time"]),
                minutes(r["post_review_implementation_time"]),
                True,
                minutes(r["predicted_time_ai_allowed"]),
            )
        else:
            key = r["id"]
            allowed = {"AI-allowed": True, "AI-disallowed": False}[r["treatmentAssignment"]]
            item = Issue(
                r["developerId"],
                allowed,
                r["status"],
                minutes(r["estimatedTimeWithoutAI"]),
                minutes(r["initialImplementationTime"]),
                minutes(r["postReviewImplementationTime"]),
                {"True": True, "False": False}[r["isPanelDeveloper"]],
                minutes(r["estimatedTimeWithAI"]),
            )
        if key in seen or not key or not item.dev or not item.status:
            raise ValueError("Check issue IDs or assignment")
        seen.add(key)
        tasks.append(item)
    return tasks


def eligible(i):
    return i.status == "complete" and (i.expected or 0) > 0 and (i.actual or 0) > 0


def output(x):
    return round(float(x), 8) if x is not None else None


def arms(items):
    return [[i for i in items if i.allowed == v] for v in (False, True)]


def rates(items, charge=False):
    """Return numerator and actual minutes in [no access, access] order."""

    def totals(it):
        den = sum(i.actual + (i.review if charge else 0) for i in it)
        return [sum(i.expected for i in it), den]

    return [totals(g) for g in arms(items)]


def relative(t):
    (w0, t0), (w1, t1) = t
    if not min(w0, t0, w1, t1) > 0:
        raise ValueError("Nonpositive arm total")
    return w1 * t0 / (w0 * t1)


def portfolio(items, minimum=2, charge=False):
    by = defaultdict(list)
    for item in items:
        by[item.dev].append(item)
    ratios = []
    retained = []
    for tasks in by.values():
        if min(map(len, arms(tasks))) >= minimum:
            ratios.append(relative(rates(tasks, charge)))
            retained.extend(tasks)
    if not ratios:
        return {"developers": 0, "median": None}
    lo = (
        [median(ratios[:i] + ratios[i + 1 :]) for i in range(len(ratios))]
        if len(ratios) > 1
        else []
    )
    measure = median(ratios)
    complete = rates(retained, charge)
    return {
        "developers": len(ratios),
        "issues": list(map(len, arms(retained))),
        "median": output(measure),
        "exact": str(measure),
        "slower": sum(r < 1 for r in ratios),
        "larger": sum(r > 1 for r in ratios),
        "double_or_more": sum(r >= 2 for r in ratios),
        "pooled": output(relative(complete)),
        "omitting": [output(min(lo)), output(max(lo))] if lo else None,
    }


def attrition(items, kept):
    """Lower charges on a fixed set of completions. No value for unfinished work."""
    missing = []
    extra = []
    available = rates(kept)
    for group in arms([i for i in items if i.status in ("incomplete", "ditched")]):
        missing.append(sum(i.actual is None for i in group))
        extra.append(sum(i.actual for i in group if i.actual is not None))
    charged = [[w, t + cost] for (w, t), cost in zip(available, extra, strict=True)]
    (w0, t0), (w1, t1) = charged
    # Extra minutes lost with access at a tie when the missing time
    # without access is set to zero. Negative means access already trails.
    break_even = w1 * t0 / w0 - t1
    return {
        "pending_missing": missing,
        "pending_recorded": list(map(str, extra)),
        "partial_ratio": output(relative(charged)),
        "extra_at_tie": str(break_even),
        "charged": [list(map(str, t)) for t in charged],
    }


def paired_checks(items):
    """Diagnostics on identical completed rows. Keep entrants fixed under deletions."""
    groups = defaultdict(list)
    for item in items:
        groups[item.dev].append(item)
    cohorts = [group for group in groups.values() if min(map(len, arms(group))) >= 2]
    if len(cohorts) < 2:
        raise ValueError("Review subset too small for deletion")
    before = [relative(rates(g)) for g in cohorts]
    after = [relative(rates(g, True)) for g in cohorts]
    pairs = list(zip(before, after, strict=True))
    kept = [i for g in cohorts for i in g]
    totals = rates(kept, True)
    (w0, t0), (w1, t1) = totals
    # Removing one issue leaves at least one on either side for the original
    # developers. This is an influence check with the original entrants.
    changes = []
    for index, group in enumerate(cohorts):
        others = pairs[:index] + pairs[index + 1 :]
        for j in range(len(group)):
            subset = group[:j] + group[j + 1 :]
            a = median([x for x, _ in others] + [relative(rates(subset))])
            b = median([y for _, y in others] + [relative(rates(subset, True))])
            changes.append(b - a)
    charges = []
    for g in arms(kept):
        review = sum(i.review for i in g)
        charges.append(
            {
                "n": len(g),
                "positive": sum(i.review > 0 for i in g),
                "minutes": str(review),
                "max_share": output(max(i.review for i in g) / review) if review else None,
            }
        )

    def mask(limit):
        bounded = [replace(i, review=min(limit, i.review)) for i in kept]
        return {
            "median": portfolio(bounded, charge=True)["median"],
            "pooled": output(relative(rates(bounded, True))),
        }

    before_total = rates(kept)
    (n0, n1) = map(len, arms(kept))
    after_net = w1 * t0 / w0 - t1
    return {
        "before": [list(map(str, x)) for x in before_total],
        "after": [list(map(str, x)) for x in totals],
        "charges": charges,
        "people": {
            "lower": sum(y < x for x, y in pairs),
            "raised": sum(y > x for x, y in pairs),
            "unchanged": sum(y == x for x, y in pairs),
            "median_delta": str(median([y - x for x, y in pairs])),
            "median_ratio": str(median([y / x for x, y in pairs])),
        },
        "delete_one_task_shift": [output(min(changes)), output(max(changes))],
        "per_task_cap": {str(m): mask(m) for m in (30, 60, 120, 240)},
        "at_least_five": portfolio(kept, 5, True),
        "extra_per_allowed_task_at_tie": str(after_net / n1),
        "per_minute_without_access": str(w1 * n0 / (w0 * n1)),
        "unweighted_count_ratio": output(Fraction(n1, n0) * t0 / t1),
        "without_revisions_limit": str((w1 * before_total[0][1] / w0 - before_total[1][1]) / n1),
    }


def analyze(items, older):
    usable = [i for i in items if eligible(i)]
    fully = [i for i in usable if i.review is not None and i.review >= 0]
    both = rates(usable)
    if not all(i.predicted and i.predicted > 0 for i in usable):
        raise ValueError("Predicted AI duration missing in secondary check")
    primary = portfolio(usable)
    if primary["developers"] < 10:
        primary["decision"] = "open"
    else:
        sign = Fraction(primary["exact"]) - 1
        primary["decision"] = "pass" if (sign < 0 if older else sign > 0) else "fail"
    return {
        "rows": len(items),
        "all_developers": len({i.dev for i in items}),
        "status": [dict(Counter(i.status for i in g)) for g in arms(items)],
        "valid": list(map(len, arms(usable))),
        "predicted_all": output(sum(i.expected for i in usable) / sum(i.predicted for i in usable)),
        "all_eligible_ratio": output(relative(both)),
        "totals": [list(map(str, t)) for t in both],
        "primary": primary,
        "minimum_1": portfolio(usable, 1),
        "minimum_5": portfolio(usable, 5),
        "reviewable": list(map(len, arms(fully))),
        "influence": paired_checks(fully),
        "paired_before": portfolio(fully),
        "paired_after": portfolio(fully, charge=True),
        "lost": attrition(items, usable) if not older else None,
        "returning": portfolio([i for i in usable if i.panel]) if not older else None,
        "new": portfolio([i for i in usable if not i.panel]) if not older else None,
    }


def build(root):
    waves = {
        label: analyze(read_tasks(root, label), label == "early") for label in ("early", "late")
    }
    labels = {w["primary"]["decision"] for w in waves.values()}
    return {
        "decision": "fail" if "fail" in labels else "pass" if labels == {"pass"} else "open",
        **waves,
    }
