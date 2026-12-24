"""Recount each tracker on its own population. Never average the trackers."""

from collections import Counter
from datetime import date
from fractions import Fraction

NIGHT = ("implemented", "underway", "blocked", "reversed", "not_implemented")
STAGES = (
    "completed",
    "implemented",
    "in_progress",
    "proposed",
    "blocked",
    "diverged",
    "not_started",
)
IN_EFFECT = frozenset(STAGES[:2])
ROUTES = ("no", "partial", "yes")
CHAPTERS = tuple(f"{i:02}" for i in range(1, 31))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(rows):
    ids = {item["id"] for item in rows}
    require(ids and len(ids) == len(rows) and all(ids), "Empty or duplicate objective IDs")
    return ids


def tally(values, allowed):
    counts = Counter(values)
    require(not counts.keys() - set(allowed), f"Unknown category in {counts}")
    return {key: counts[key] for key in allowed}


def window(rows, field, as_of):
    checked = [date.fromisoformat(item[field]) for item in rows]
    require(max(checked) <= date.fromisoformat(as_of), "Check after snapshot")
    return [min(checked).isoformat(), max(checked).isoformat()]


def nightshape(data):
    rows = data["objectives"]
    ids = unique(rows)
    coverage = data["coverage"]["items"]
    linked = [item["tracked"] for item in coverage if item["tracked"]]
    require(len(linked) == len(ids) and set(linked) == ids, "Coverage inconsistent")
    dated = data["generated"][:10]
    counts = tally((r["status"] for r in rows), NIGHT)
    for r in rows:
        require(
            r["statusHistory"] and r["statusHistory"][-1]["status"] == r["status"],
            "Current status differs from latest history",
        )
    adopted = [r for r in rows if r["status"] == "implemented"]
    flags = Counter(q for r in adopted for q in set(r["qualifiers"]))
    return {
        "export": dated,
        "checked": window(rows, "lastVerified", dated),
        "identified": len(coverage),
        "tracked": len(rows),
        "stages": counts,
        "implemented_flags": dict(sorted(flags.items())),
        "implemented_unflagged": sum(not r["qualifiers"] for r in adopted),
        "underway_partial": sum(
            r["status"] == "underway" and "partial_scope" in r["qualifiers"] for r in rows
        ),
    }


def route_counts(rows):
    hits = [r for r in rows if r["stage"] in IN_EFFECT]
    return {
        "total": len(rows),
        "in_effect": len(hits),
        "direct": sum(r["match"] == "direct" for r in hits),
        "completed": sum(r["stage"] == "completed" for r in hits),
        "including_progress": len(hits) + sum(r["stage"] == "in_progress" for r in rows),
    }


def by_chapter(rows):
    # Rows carry one tracker-assigned chapter. Do not infer matches from page overlap.
    chapters = {}
    for ch in CHAPTERS:
        group = [r for r in rows if r["chapter"] == ch]
        chapters[ch] = {
            k: route_counts([r for r in group if r["requires_congress"] == k]) for k in ROUTES
        }
        chapters[ch]["stages"] = tally((r["stage"] for r in group), STAGES)
    return chapters


def matched(chapters):
    """Equal weight per chapter containing both pure routes, retaining ties."""
    pairs = [
        (x["no"], x["yes"]) for x in chapters.values() if x["no"]["total"] and x["yes"]["total"]
    ]
    require(pairs, "No chapters with both routes")
    left, right = zip(
        *[
            (Fraction(a["in_effect"], a["total"]), Fraction(b["in_effect"], b["total"]))
            for a, b in pairs
        ],
        strict=True,
    )
    return {
        "chapters": len(pairs),
        "executive_higher": sum(a > b for a, b in zip(left, right, strict=True)),
        "tied": sum(a == b for a, b in zip(left, right, strict=True)),
        "congress_higher": sum(a < b for a, b in zip(left, right, strict=True)),
        "executive_percent": round(float(100 * sum(left) / len(pairs)), 2),
        "congress_percent": round(float(100 * sum(right) / len(pairs)), 2),
    }


def mandate_tracker(data):
    items, meta = data["items"], data["meta"]
    unique(items)
    # Reproduce shown(), notCounted() and counted() from the archived site.
    rows = [
        r
        for r in items
        if r.get("tracked", True) is not False
        and r["chapter"] != "00"
        and not r.get("restates_ids")
    ]
    require(len(rows) == meta["total"] and rows, "Headline population changed")
    require({r["chapter"] for r in rows} == set(CHAPTERS), "Unexpected chapter coverage")
    counts = tally((r["stage"] for r in rows), STAGES)
    require(counts == meta["counts"], "Snapshot stage totals disagree")
    require({r["requires_congress"] for r in rows} == set(ROUTES), "Unexpected route")
    require(all(r["match"] in {"direct", "partial", "parallel"} for r in rows), "Unknown match")
    stages_by_route = {
        k: tally((r["stage"] for r in rows if r["requires_congress"] == k), STAGES) for k in ROUTES
    }
    chapters = by_chapter(rows)
    return {
        "as_of": meta["as_of"],
        "checked": window(rows, "last_checked", meta["as_of"]),
        "listed": len(items),
        "foreword": sum(r.get("chapter") == "00" for r in items),
        "tracked": len(rows),
        "stages": counts,
        "stages_by_route": stages_by_route,
        "routes": {
            k: route_counts([r for r in rows if r["requires_congress"] == k]) for k in ROUTES
        },
        "matched": matched(chapters),
        "chapters": chapters,
    }


def adverse_flips(a, n, b, m):
    """Fewest binary endpoint changes to erase a lead, membership fixed."""
    require(0 <= a <= n and 0 <= b <= m and a * m > b * n, "Expected a strict lead")
    # Drop a left hit for m units or add a right hit for n. Enough of the
    # higher-impact kind always exist to remove the lead.
    return (a * m - b * n + max(m, n) - 1) // max(m, n)


def recount(night, snapshot):
    first = nightshape(night)
    second = mandate_tracker(snapshot)
    a, b = second["routes"]["no"], second["routes"]["yes"]
    flips = {
        metric: adverse_flips(a[metric], a["total"], b[metric], b["total"])
        for metric in ("completed", "in_effect", "direct", "including_progress")
    }
    return {"nightshape": first, "mandate_tracker": second, "fixed_membership_flips": flips}
