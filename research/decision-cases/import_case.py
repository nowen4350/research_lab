"""A check earns credit only on an actual decline. No firm-specific loss is inferred."""

from choose import RULES, rank, summary

FUTURE = ("2507", "2607", "2604", "2512")
FAMILIES = ("841510", "847130", "847950", "850760")


def labels(keys, base, later, percent):
    """An unavailable outcome is unknown, even when the tariff code goes away."""
    seen = {k for k in keys if k in later and later[k][:2] == base[k][:2]}
    events = {k for k in seen if 100 * later[k][2] <= (100 - percent) * base[k][2]}
    return events, set(keys) - seen


def paired(a, b, events, unknown):
    """Bound extra hits for every possible common completion of the missing labels."""
    gain, lost = a - b, b - a
    ahead, behind = len(gain & events), len(lost & events)
    return {
        "shared": len(a & b),
        "only_mix_hits": ahead,
        "only_control_hits": behind,
        "low": ahead - behind - len(lost & unknown),
        "high": ahead - behind + len(gain & unknown),
    }


def checks(lists, events, unknown, size):
    picks = {r: set(keys[:size]) for r, keys in lists.items()}
    return {
        "budget": size,
        "events": len(events),
        "hits": {r: len(v & events) for r, v in picks.items()},
        "unmatched": {r: len(v & unknown) for r, v in picks.items()},
        "vs": {r: paired(picks["mix"], picks[r], events, unknown) for r in RULES[1:]},
    }


def unit_case(lists, base, later):
    keys = lists["mix"]
    n = len(keys)
    events, unknown = labels(keys, base, later, 20)
    main = checks(lists, events, unknown, n // 10)
    sensitivity = {}
    for percent in (15, 25, 30):
        hits, missing = labels(keys, base, later, percent)
        sensitivity[f"drop_{percent}"] = checks(lists, hits, missing, n // 10)
    for label, size in (("half", n // 20), ("double", n // 5)):
        sensitivity[label] = checks(lists, events, unknown, size)
    chapters = {}
    for chapter in ("84", "85"):
        subset = {k for k in keys if k.startswith(chapter)}
        local = {r: [k for k in order if k in subset] for r, order in lists.items()}
        selected = {r: set(order[: n // 10]) & subset for r, order in lists.items()}
        chapters[chapter] = {
            "n": len(subset),
            "missing": len(unknown & subset),
            "local": checks(local, events & subset, unknown & subset, len(subset) // 10),
            "national": {r: [len(p), len(p & events)] for r, p in selected.items()},
        }
    return {
        "n": n,
        "missing": len(unknown),
        "primary": main,
        "pass": all(20 * v["low"] >= main["budget"] for v in main["vs"].values()),
        "sensitivity": sensitivity,
        "sectors": chapters,
    }


def score(ranks, base, later):
    summary(ranks)  # require common coverage and positive budgets
    return {u: unit_case(lists, base, later) for u, lists in ranks.items()}


def families(tapes, eligible):
    """Post-score descriptive audit. Include split codes outside the frozen cohort."""
    result = {}
    for prefix in FAMILIES:
        report = {}
        codes = []
        for period in ("2507", "2607"):
            rows = {k: t for k, t in tapes[period][0].items() if k.startswith(prefix)}
            if not rows or any(t[1] != "NO" for t in rows.values()):
                raise ValueError(f"Check primary units in {prefix}")
            codes.append(set(rows))
            total = sum(t[2] for t in rows.values())
            c = sum(t[3] for t in rows.values())
            report[period] = {"codes": len(rows), "china": c, "other": total - c, "all": total}
        report["eligible"] = len(codes[0] & set(eligible))
        report["entered"] = sorted(codes[1] - codes[0])
        report["exited"] = sorted(codes[0] - codes[1])
        result[prefix] = report
    return result


def forecast(tapes):
    lists = rank(tapes, FUTURE)
    overlap = {}
    for u, methods in lists.items():
        n = len(methods["mix"]) // 10
        picks = {r: set(order[:n]) for r, order in methods.items()}
        overlap[u] = {r: len(picks["mix"] & picks[r]) for r in RULES[1:]}
    return {
        "target": "202704",
        "tapes": list(FUTURE),
        "rankings": summary(lists),
        "overlap": overlap,
    }
