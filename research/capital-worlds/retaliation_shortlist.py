"""Implementation of the locked comparison among officially named possibilities."""

from collections import Counter

from retaliation_availability import supplement
from retaliation_baskets import basket
from retaliation_canada import later
from retaliation_challenge import ceiling
from retaliation_inputs import LOCAL, canada_table
from retaliation_match import evaluate_pairs
from retaliation_score import join, menu, primary, ranks
from retaliation_shortlist_plan import CORE, candidates, verify_shortlist


def categorize(book, first, proposed, enacted):
    if not enacted or not enacted <= book or first & enacted:
        raise ValueError("Invalid second order")
    options = candidates(book, first, proposed)
    earlier = {k[:6] for k in first}
    full = Counter(k[:6] for k in book)
    choices = Counter(k[:6] for k in enacted)
    shared = {k[:6] for k in proposed & enacted}
    ignored = {k[:6] for k in proposed} & earlier
    status = {}
    for k, n in sorted(full.items()):
        if k in earlier:
            continue
        touch = choices[k] > 0
        supported = k in options and (not touch or k in shared)
        status[k] = {
            "chosen": touch,
            "supported": supported,
            "whole": supported and options[k] and (not touch or choices[k] == n),
        }
    info = dict(
        proposed=len(proposed),
        enacted=len(enacted),
        shared=len(proposed & enacted),
        off_schedule=len(proposed - book),
        proposed_groups=len({k[:6] for k in proposed}),
        groups_already_touched=len(ignored),
        distinct_options=len(options),
        later_groups=len(choices),
        later_touched_earlier=len(earlier & choices.keys()),
        later_exact_in_menu=len(shared - earlier),
        later_outside_proposal=len(set(choices) - shared),
        excluded_false_overlaps=len(set(choices).intersection(options) - shared),
    )
    return status, info


def attached(records, maps, status, year):
    rows = menu(join(records, maps, "canada", year), "canada")
    if any(r["chosen"] == (r["hs"] in status) for r in rows):
        raise ValueError("Earlier touches not excluded")
    return [{**r, **status[r["hs"]]} for r in rows if not r["chosen"]]


def test_scope(rows, main=False):
    result = {}
    for strict, key in ((False, "sales"), (True, "physical")):
        sample = [r for r in rows if not strict or "coverage" in r]
        ranked = primary(sample, strict)
        result[key] = ranked
        if not main or not ranked["pairs"]:
            continue
        methods = ("constant", "bill", "industry", "control", "static", "linear", "game")
        if strict:
            methods += ("risk", "cover", "risk_only", "band_only", "supply", "reverse")
        ranked.update(
            fine={k: ranks(sample, methods, k)[0] for k in ("heading", "history")},
            matched=evaluate_pairs(sample, strict, False),
            limit=ceiling(sample),
            basket=basket(sample, strict, "chapter", 313 + int(strict)),
        )
    return result


def compare(root, records, maps):
    (book, first, proposed) = verify_shortlist(root, records)
    supplement(root)
    later_sets, _ = later(root)
    enacted = canada_table(root / LOCAL / "ca-list2.html")
    if {k[:6] for k in enacted} != later_sets["second"]:
        raise ValueError("Second order differs")
    status, counts = categorize(book, first, proposed, enacted)
    sales = attached(records, maps, status, "2023")
    offered = [r for r in sales if r["supported"]]
    main = [r for r in offered if r["chapter"] not in CORE]
    early = attached(records, maps, status, "2022")
    return {
        "linkage": counts,
        "main": test_scope(main, True),
        "fully_covered": test_scope([r for r in main if r["whole"]]),
        "omit_72_to_83": test_scope([r for r in main if not "72" <= r["chapter"] <= "83"]),
        "all_chapters": test_scope(offered),
        "ignore_proposal": test_scope([r for r in sales if r["chapter"] not in CORE]),
        "earlier_release": test_scope(
            [r for r in early if r["supported"] and r["chapter"] not in CORE]
        ),
    }
