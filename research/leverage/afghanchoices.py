"""Reconcile Kandahar assignment, survey contrasts and interview provenance offline."""

import argparse
import logging
import re
from math import isclose
from pathlib import Path

from pypdf import PdfReader

from data.evidence import anchors, archived, normalized, read

HERE = Path(__file__).resolve().parent
# First-view PDF page, distinctive lead-in, direction of the published interval.
RESULTS = {
    "training_earned_cash_second": (10, "binary indicator) is", 1),
    "cash_index_first": (13, "Similarly, we find", -1),
    "cash_index_waitlist_second": (13, "are pro-Taliban at", 1),
    "cash_index_interaction_second": (13, "interaction effect is", -1),
    "male_enlistment_interaction_second": (13, "to enlist in the ANDSF (", 1),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(data, ledger):
    require(set(ledger["documents"]) == {"trial", "interviews"}, "Two papers required")
    trial = data["trial"]
    a = trial["assignment"]
    rows = [a["training"], a["waitlist"]]
    require([sum(row) for row in rows] == [1298, 1299], "Training arms")
    require(all(type(n) is int and n > 0 for row in rows for n in row), "Assignment counts")
    cash, control, excluded = [sum(col) for col in zip(*rows, strict=True)]
    require(cash == a["cash_assigned"] and cash + control == a["cash_eligible"], "Cash arms")
    require(cash + control + excluded == a["total"], "Ineligible for cash only")
    require(a["waitlist"][:2] == [273, 270], "Cash contrast within waitlist")

    responses = trial["responses"]
    first, second, both = (responses[k] for k in ("first", "second", "both"))
    neither = a["total"] - first - second + both
    require(0 < both <= min(first, second) and neither >= 0, "Impossible overlap")
    require(neither == 345 and a["total"] - second == 885, "Follow-up losses")

    require(trial["unit"] == "percentage points", "Effect scale")
    index = trial["index"]
    require(
        index["measure"] == "randomized response willingness"
        and index["difference"] == "Taliban minus government"
        and index["items"] == [4, 5]
        and index["observed_joining"] is None,
        "Relative willingness only",
    )
    effects = trial["estimates"]
    require(set(effects) == set(RESULTS), "Published contrasts")
    for name, (_, _, direction) in RESULTS.items():
        point, low, high = effects[name]
        require(low < point < high and min(direction * low, direction * high) > 0, name)
    require(
        trial["index_no_detectable_difference"]
        == ["training_first", "training_second", "cash_second"],
        "Marginal findings",
    )

    # Table 1. The interaction subtracts the waitlist cash effect from the other cash effect.
    contrast = effects["cash_index_waitlist_second"][0]
    trained = contrast + effects["cash_index_interaction_second"][0]
    require(isclose(trained, -5.9), "Implied cash effect under training")
    changes = data["illustration"]["changes"]
    for taliban, government in changes:
        require(max(abs(taliban), abs(government)) <= 50, "Infeasible from 50%")
        require(isclose(taliban - government, contrast), "Wrong relative effect")
    require({t > 0 for t, _ in changes if t} == {True, False}, "Need opposite signs")

    accounts = data["interviews"]
    require(
        accounts["helmand_commanders_and_fighters"] == 53
        and accounts["members_elsewhere"] == 49
        and accounts["elders"] == 58
        and accounts["joblessness_example_speaker"] == "elder"
        and accounts["forced_share"] is None
        and accounts["eligible_nonjoiners"] is None,
        "Interview populations or attribution",
    )
    return (
        f"{a['total']} assigned, {cash + control} cash eligible, {neither} missed both, "
        f"{len(effects)} intervals, implied {trained:.1f} pp, {len(changes)} counterexamples, "
        "53 Helmand member interviews"
    )


def match_interval(page, lead, values):
    # In this locked PDF pypdf maps the minus glyph to 2 and equals to 5.
    # Encode the reviewed signs, never infer a sign from an arbitrary leading digit.
    point, low, high = [f"{v:g}".replace("-", "2") for v in values]
    text = normalized(page, compact=True)
    start = normalized(lead, compact=True) + point + "per"
    end = f"95%ci5[{low},{high}]"
    require(text.count(start) == 1 and end in text.split(start)[1][:165], f"Mismatch at {lead}")


def verify(root, ledger, data):
    books = {}
    passages = 0
    for key, record in ledger["documents"].items():
        path = archived(root / ledger["directory"], key, record)
        anchors(path, record)
        passages += len(record["checks"])
        books[key] = PdfReader(path).pages
    trial = data["trial"]
    pages = {n: books["trial"][n - 1].extract_text() for n in (7, 10, 13, 15)}
    for key, (n, lead, _) in RESULTS.items():
        match_interval(pages[n], lead, trial["estimates"][key])

    flow = normalized(pages[15], compact=True).replace(",", "")
    pattern = (
        r"ofthe(\d+)participants(\d+)\([\d.]+%\)completedendline1"
        r"(\d+)\([\d.]+%\)completedendline2and(\d+)\([\d.]+%\)completedboth"
    )
    a = trial["assignment"]
    r = trial["responses"]
    counts = [a["total"], r["first"], r["second"], r["both"]]
    require(re.findall(pattern, flow) == [tuple(map(str, counts))], "Response counts")
    assignment = normalized(pages[7], compact=True).replace(",", "")
    require(f"for{a['cash_eligible']}individu" in assignment, "Cash eligibility")
    require(f"{a['cash_assigned']}oftheuctsubset" in assignment, "Cash assignment")
    methods = normalized(books["interviews"][1].extract_text(), compact=True)
    found = re.findall(r"(\d+)inter-?views", methods)
    interviews = data["interviews"]
    keys = ("helmand_commanders_and_fighters", "members_elsewhere", "elders")
    require(found[:3] == [str(interviews[k]) for k in keys], "Interview groups")
    return f"{len(books)} PDFs, {passages} passages, 5 estimates and CIs, 9 counts"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, help="Private root containing afghanchoices/v1")
    args = cli.parse_args()
    data = read(HERE / "afghanchoices.json")
    ledger = read(HERE / "afghanchoices-files.json")
    print(check(data, ledger))
    if args.root:
        logging.getLogger("pypdf").setLevel(logging.ERROR)
        print(verify(args.root, ledger, data))


if __name__ == "__main__":
    main()
