"""Recompare two creation cohorts in one snapshot. Counts, not grants of rights."""

import json
from collections import Counter
from fractions import Fraction as F

import roster
import terms_test

YEARS = ("2025", "2026")


def counts(terms):
    n = sum(terms.values())
    matches = terms.get("apache-2.0", 0) + terms.get("mit", 0)
    return {
        "listings": n,
        "tagged": n - terms.get("untagged", 0),
        "matched": matches,
        **{k: terms.get(k, 0) for k in ("mit", "apache-2.0", "no_file", "different", "unread")},
    }


def rate(row):
    return F(row["matched"], row["listings"])


def split(first, last):
    """Allocate an interaction equally across the two orderings."""
    w, p = first
    x, q = last
    return (x - w) * (p + q) / 2, (q - p) * (x + w) / 2


def comparison(panel):
    totals = {}
    for y in YEARS:
        v = [r[y] for r in panel.values()]
        t = dict(sum((Counter(r) for r in v), Counter()))
        # Counter addition drops zero-valued entries.
        t = {k: t.get(k, 0) for k in v[0]}
        totals[y] = {**t, "accounts": sum(r["matched"] > 0 for r in v)}
    a, b = (totals[y] for y in YEARS)
    if (a["listings"], a["tagged"], b["listings"], b["tagged"], b["matched"]) != (
        96,
        82,
        119,
        87,
        40,
    ):
        raise ValueError("Recheck the locked cohorts")
    verdict = terms_test.decision(a["matched"], a["unread"])
    tags, conditional = split(
        *((F(r["tagged"], r["listings"]), F(r["matched"], r["tagged"])) for r in (a, b))
    )
    if tags + conditional != rate(b) - rate(a):
        raise ValueError("Tag decomposition")
    common = [r for r in panel.values() if all(r[y]["listings"] for y in YEARS)]
    size = {y: sum(r[y]["listings"] for r in common) for y in YEARS}
    mix = within = F(0)
    for r in common:
        x, y = split(*((F(r[t]["listings"], size[t]), rate(r[t])) for t in YEARS))
        mix += x
        within += y
    rates = [F(sum(r[y]["matched"] for r in common), size[y]) for y in YEARS]
    equal = [sum(rate(r[y]) for r in common) / len(common) for y in YEARS]
    if mix + within != rates[1] - rates[0]:
        raise ValueError("Publisher decomposition")
    return {
        "totals": totals,
        "verdict": verdict,
        "tags_and_text": list(map(str, (tags, conditional))),
        "common": {
            "accounts": len(common),
            "listings": size,
            "pooled_rates": list(map(str, rates)),
            "equal_rates": list(map(str, equal)),
            "mix_and_within": list(map(str, (mix, within))),
            "higher": sum(rate(r["2026"]) > rate(r["2025"]) for r in common),
            "lower": sum(rate(r["2026"]) < rate(r["2025"]) for r in common),
        },
    }


def check(result, published):
    panel = result["by_account"]
    if set(panel) != set(roster.KNOWN + roster.OTHER):
        raise ValueError("Incomplete issuer set")
    for account, yearly in panel.items():
        for year in YEARS:
            u = yearly[year]
            c = published["accounts"][account][year]
            parts = sum(u[k] for k in ("matched", "no_file", "different", "unread"))
            if (
                any(type(x) is not int or x < 0 for x in u.values())
                or not 0 <= u["tagged"] <= u["listings"]
                or parts != u["tagged"]
                or u["matched"] != u["mit"] + u["apache-2.0"]
                or (u["listings"], u["tagged"]) != (c["passes"], c["tagged"])
            ):
                raise ValueError("Cohort mismatch")
        for tag in ["mit", "apache-2.0"]:
            if yearly["2026"][tag] != published["texts"][account].get(tag, 0):
                raise ValueError("Changed benchmark")
    if result != {"by_account": panel, **comparison(panel)}:
        raise ValueError("Wrong comparison")
    return result["verdict"]


def collect(root, files, published):
    if any(files[k]["sha256"] != v for k, v in terms_test.CATALOG.items()):
        raise ValueError("Changed catalogue or standard")
    links = {v["url"]: k for k, v in files.items()}
    texts = {}
    ref = {
        tag: terms_test.body(tag, (root / key).read_text())
        for tag, key in [("mit", "mit-reference"), ("apache-2.0", "apache-reference")]
    }
    panel = {}
    for account in roster.KNOWN + roster.OTHER:
        rows = json.loads((root / f"list-{account}.json").read_bytes())
        if not roster.count(account, rows)["complete_response"]:
            raise ValueError("Incomplete account")
        found = {y: Counter() for y in YEARS}
        for r in rows:
            entry = roster.inspect(r)
            if not entry or not entry["passes"] or r["createdAt"][:4] not in YEARS:
                continue
            if not r["createdAt"].endswith("Z"):
                raise ValueError("Missing UTC date")
            if entry["tagged"]:
                for url in terms_test.sources(r):
                    if url in links:
                        texts[url] = (root / links[url]).read_text(encoding="utf-8-sig")
            found[r["createdAt"][:4]][terms_test.classify(r, texts, ref)] += 1
        panel[account] = {year: counts(v) for year, v in found.items()}
    result = {"by_account": panel, **comparison(panel)}
    check(result, published)
    return result
