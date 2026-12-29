"""Follow-up after the Canadian annual comparison. Never rematch on later policy or outcomes."""

import html
import re

from retaliation_data import CA
from retaliation_flows import contrast, interval, resolution, run_pair
from retaliation_inputs import LOCAL, canada_table
from retaliation_lists import canada, schedules
from retaliation_score import join, mean, menu, ranks
from retaliation_timing import WINDOWS, periods


def later(root):
    folder = root / LOCAL
    catalog = schedules(folder)[CA]
    first = canada(folder)

    def notice(name):
        raw = (folder / f"ca-{name}.html").read_text("latin1")
        return " ".join(html.unescape(raw).split())

    later = {}
    checks = {}
    for name, tax, date, n in [("second", 95, "March 13", 539), ("auto", 118, "April 9", 19)]:
        text = notice(name)
        if f"SOR/2025-{tax}" not in text or f"comes into force on {date}, 2025" not in text:
            raise ValueError("Wrong Canadian order")
        items = re.findall(r"<li>\s*(\d{4}\.\d\d\.\d\d)\s*</li>", text)
        chosen = {k.replace(".", "") for k in items if k[:2] < "98"}
        if len(items) != n + 14 or len(chosen) != n or chosen - first != chosen or chosen - catalog:
            raise ValueError("Inconsistent Canadian tariff items")
        if name == "second" and chosen != canada_table(folder / "ca-list2.html"):
            raise ValueError("Differences between Gazette and Finance")
        later[name] = {k[:6] for k in chosen}
        checks[name] = {
            "items": n,
            "groups": len(later[name]),
            "shared_groups": len(later[name] & {k[:6] for k in first}),
        }
    note = notice("fix")
    if not all(x in note for x in ("SOR/2025-119", "April 9, 2025", "poultry and egg", "IREP")):
        raise ValueError("Amendment changed")
    return later, checks


def keep(pairs, additional, omit_food=False):
    return [
        pair
        for pair in pairs
        if not any(
            k in additional or (omit_food and k[:2] in {"01", "02", "04", "16"}) for k in pair
        )
    ]


def followup(data, root, records, maps, pairs):
    new, checks = later(root)
    all_codes = set.union(*new.values())
    output = {"orders": checks}
    for key in ("ca", "ca_signals"):
        selected = pairs[key]
        clean = keep(selected, all_codes)
        output[key] = {
            "touched": {
                name: [sum(pair[j] in codes for pair in selected) for j in (0, 1)]
                for name, codes in new.items()
            },
            "unaffected": interval(data, CA, clean, ([2024], [2025])),
            "exclude_possible_processing": interval(
                data, CA, keep(clean, set(), True), ([2024], [2025])
            ),
        }
    # Exploratory comparison against actually chosen later alternatives. The dates and
    # feasible sets differ. A later choice need never have been feasible in February.
    out = {}
    for strict in (False, True):
        rows = menu(join(records, maps, "canada"), "canada", strict=strict)
        clean = [r for r in rows if r["chosen"] != (r["hs"] in all_codes)]
        methods = ("bill", "outside", "end", "control", "static", "linear", "game")
        if strict:
            methods += ("risk", "cover", "risk_only", "supply", "band_only")
        out["physical" if strict else "sales"] = ranks(clean, methods)[0]
    output["first_or_later"] = out
    return output, all_codes


def panel(data, pairs, mode="main"):
    """The panel requires all six product-window outcomes per pair."""
    intervals = {k: periods(k) for k in WINDOWS}
    observed = {}
    for pair in pairs:
        window = {k: run_pair(data, CA, pair, dates, mode) for k, dates in intervals.items()}
        if all(isinstance(v, dict) for cells in window.values() for v in cells):
            observed[tuple(pair)] = window

    def summary(entries):
        metrics = {}
        for k in intervals:
            sample = [(pair, values[k]) for pair, values in entries.items()]
            metrics[k] = contrast(sample)
            metrics[k]["share_gap"] = mean(
                [a["share_change"] - b["share_change"] for _, (a, b) in sample]
            )
        return metrics

    def difference(s, task, base):
        def extract(k):
            return s[k]["share_gap"] if task == "share_gap" else s[k][task]["difference"]

        return round(extract("during") - extract(base), 7)

    fixed = summary(observed)
    chapters = {p[0][:2] for p in observed}
    changes = {}
    if len(chapters) >= 2:
        leave = [
            summary({p: v for p, v in observed.items() if p[0][:2] != skip})
            for skip in sorted(chapters)
        ]
        for task in ("loss", "full", "short", "share_gap"):
            checks = {}
            for base in ("early", "late"):
                d = [difference(a, task, base) for a in leave]
                checks[base] = [difference(fixed, task, base), min(d), max(d)]
            changes[task] = checks
    return {
        "assigned": len(pairs),
        "chapters": len(chapters),
        "fixed": fixed,
        "implementation_less_flanks": changes,
        "varying": {k: interval(data, CA, pairs, dates, mode) for k, dates in intervals.items()},
    }


def timing(data, pairs, maps, additional):
    main = pairs["ca"]
    results = {mode: panel(data, main, mode) for mode in ("main", "alt", "unestimated", "any_size")}
    results["whole"] = panel(data, [p for p in main if maps["canada"][p[0]]["all"]])
    results["unaffected"] = panel(data, keep(main, additional))
    results["monthly_totals"] = resolution(data, CA, {k for p in main for k in p})
    return results
