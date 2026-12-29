"""Exploratory threats to interpretation, after the annual and monthly results."""

import html
import re

from pypdf import PdfReader
from retaliation_canada import keep, later, panel
from retaliation_data import CN
from retaliation_flows import run_pair
from retaliation_inputs import LOCAL
from retaliation_score import join, menu
from retaliation_sensitivity import nominal_weights
from retaliation_shortfall import account, fraction, item


def check_context(folder):
    """Only check dates and scope. There is no establishment or remission linkage."""

    def article(name, encoding="utf-8"):
        text = (folder / name).read_text(encoding)
        return " ".join(html.unescape(re.sub("<[^>]+>", " ", text)).split())

    announcement = article("ca-announce.html")
    proposal = article("ca-proposal.html")
    if not (
        "March 4, 2025" in announcement
        and "$125 billion" in announcement
        and "March 4, 2025, to April 2, 2025" in proposal
    ):
        raise ValueError("Incorrect consultation")
    order = article("canada-remission.html", "latin1")
    drink = article("ontario.html")
    if not (
        "SOR/2025-122" in order
        and "manufacture or processing of any good" in order
        and "before October 16, 2025" in order
        and "makes a claim" in order
        and "March 4, 2025" in drink
        and "beverage alcohol sales" in drink
        and "ceased the purchase" in drink
    ):
        raise ValueError("Canadian access context")
    for f, n, page, phrase in [
        ("registrations", "0056", 2, "approximately 386 of the 654 U.S. establishments"),
        ("annual-access", "0165", 19, "over 400 U.S. beef establishments remain expired"),
    ]:
        pages = PdfReader(folder / (f + ".pdf")).pages
        if "CH2025-" + n not in pages[0].extract_text() or phrase not in " ".join(
            pages[page - 1].extract_text().split()
        ):
            raise ValueError("Beef registration context")


def footprint(observed, weights, keys):
    """Compare the support of any subset with the same manufacturing denominator."""
    if set(weights) != set(observed) or not keys <= weights.keys():
        raise ValueError("Unsupported observations")
    included = {k: v for k, v in weights.items() if k in keys}
    if not included:
        return {"positions": 0, "usd": 0, "share": 0, "observed_fall_share": 0}
    summary = account(observed, included)

    def decline(bill):
        return sum(v * observed[k]["fall"] for k, v in bill.items() if observed[k])

    return {
        "usd": sum(included.values()),
        "share": fraction(sum(included.values()), sum(weights.values())),
        "observed_fall_share": fraction(decline(included), decline(weights)),
        **summary,
    }


def support(data, records, maps, pairs, values):
    rows = [r for r in menu(join(records, maps, "both"), "both") if r["chosen"]]
    roster = {r["hs"] for r in rows}
    weights = {k: values[k] for k in sorted(roster & values.keys()) if values[k] > 0}
    observed = {k: item(data, k, 2024, "main") for k in weights}

    def describe(keys):
        return footprint(observed, weights, keys & weights.keys())

    results = {
        "main": describe(roster),
        "omit_fresh_frozen_beef": describe({k for k in roster if k[:4] not in {"0201", "0202"}}),
        "omit_meat_and_preparations": describe({k for k in roster if k[:2] not in {"02", "16"}}),
        "whole": describe({r["hs"] for r in rows if r["all"]}),
    }
    for name in ("cn", "cn_signals"):
        assigned = {p[0] for p in pairs[name]}
        if not assigned <= roster or len(assigned) != len(pairs[name]):
            raise ValueError("Unexpected match membership")
        complete = {
            p[0]
            for p in pairs[name]
            if all(isinstance(q, dict) for q in run_pair(data, CN, p, ([2024], [2025])))
        }
        results[name] = {
            "targets": len(assigned),
            "complete_pairs": len(complete),
            "assigned": describe(assigned),
            "complete": describe(complete),
            "outside_complete": describe(roster - complete),
        }
    return results


def omit_drinks(pairs, affected, uses):
    clean = [(a, b) for a, b in keep(pairs, affected) if a[:2] != "22" and b[:2] != "22"]
    same = [(a, b) for a, b in clean if uses[a] == uses[b] and uses[a] not in {"other", "mixed"}]
    return {
        "no_later_no_beverages": clean,
        "same_end_use": same,
        "same_food_consumer": [(a, b) for a, b in same if uses[a] in ("0", "4")],
        "same_other_use": [(a, b) for a, b in same if uses[a] not in ("0", "4")],
    }


def comparison(root, records, maps, rates, pairs, data, impact):
    check_context(root / LOCAL)
    values = nominal_weights(root, maps, rates, data, impact["national"])
    cn = support(data, records, maps, pairs, values)
    if cn["main"]["usd"] != impact["national"]["both"]["usd"]["main"]:
        raise ValueError("Incorrect manufacturing denominator")
    sets, _ = later(root)
    uses = {r["hs"]: r["use"] for r in join(records, maps, "canada")}
    ca = {}
    for k, chosen in omit_drinks(pairs["ca"], set.union(*sets.values()), uses).items():
        results = panel(data, chosen)
        ca[k] = {n: r for n, r in results.items() if n != "varying"}
    return {"manufacturing": cn, "timing": ca}
