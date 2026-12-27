"""Check the doctrine comparison and, optionally, its archived page evidence."""

import argparse
from datetime import date
from itertools import product
from pathlib import Path

from data.evidence import anchors, archived, read

HERE = Path(__file__).resolve().parent
ROLES = {
    "fm06": "doctrine",
    "fm14": "doctrine",
    "lessons": "reconstruction synthesis",
    "government": "political collapse evaluation",
    "forces": "security forces evaluation",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def explanations(approached, pursued):
    """Illustrative sufficient barriers for the reported referral path, not all cases."""
    return {
        (blanket, delay, threat)
        for blanket, delay, threat in product((False, True), repeat=3)
        if approached == (not blanket) and pursued == (approached and not delay and not threat)
    }


def check(study, ledger):
    docs = ledger["documents"]
    web = ledger["web_only"]
    require(set(web) == {"fm14"} and set(docs) == ROLES.keys() - web.keys(), "Archive scope")
    records = study["record"]
    require({k: v["kind"] for k, v in records.items()} == ROLES, "Source roles")
    for key, record in records.items():
        if key in web:
            pages = web[key]["pages"]
        else:
            pages = sorted({m["page"] for m in docs[key]["checks"]})
        require(record["pages"] == pages and record["at"] and record["finding"], f"Scope of {key}")

    local = study["marjah"]
    counts = {5: "five", 6: "six", 8: "eight"}
    require(
        (local["source"], local["page"], local["note"]) == ("lessons", 90, 415)
        and local["basis"] == "official recollection"
        and local["formal_cases_heard"] == 5,
        "Marjah account",
    )
    for field in ("all_disputes", "taliban_cases", "threat_observed_for_referrals"):
        require(local[field] is None, f"Unobserved {field}")
    phrase = f"formal judiciary officials only heard {counts[local['formal_cases_heard']]} cases"
    require({"page": local["page"], "text": phrase} in docs["lessons"]["checks"], "Case count")
    paths = explanations(local["governor_approached"], local["referrals_pursued_as_reported"])
    require(
        paths == {(False, True, False), (False, False, True), (False, True, True)},
        "Referral path",
    )

    timeline = study["timeline"]
    stamps = [entry["date"] for entry in timeline]
    require(stamps == ["2020-02-29", "2021-04-14", "2021-08"], "Announcement chronology")
    for event, label in zip(
        timeline,
        (
            "Doha agreement and separate joint declaration",
            "Biden withdrawal announcement",
            "Republic collapsed",
        ),
        strict=True,
    ):
        require(event["event"] == label, "Event order")
        require(event["source"] == "government", "Political timeline source")
        day = date.fromisoformat(event["date"] + ("-01" if len(event["date"]) == 7 else ""))
        stamp = f"{day:%B} {day.day}, {day.year}" if len(event["date"]) == 10 else f"{day:%B %Y}"
        require({"page": event["page"], "text": stamp} in docs["government"]["checks"], stamp)
    attribution = study["attribution"]
    require(
        (attribution["forces_short_term"], attribution["forces_systemic"]) == (6, 8),
        "Forces factor groups",
    )
    for field, kind in (("forces_short_term", "short-term"), ("forces_systemic", "systemic")):
        marker = {"page": 4, "text": f"{counts[attribution[field]]} {kind} factors"}
        require(marker in docs["forces"]["checks"], "Factor count")
    require(attribution["national_preference_share"] is None, "No preference denominator")
    require(attribution["expectations_effect_holding_support_fixed"] is None, "No isolated effect")
    return f"{len(records)} sources, {len(timeline)} events, {len(paths)} compatible referral paths"


def verify(root, ledger):
    total = 0
    for key, doc in ledger["documents"].items():
        anchors(archived(root / ledger["directory"], key, doc), doc)
        total += len(doc["checks"])
    return f"{len(ledger['documents'])} PDFs, {total} page checks, 2014 manual web only"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, help="Private root containing afghandoctrine/v1")
    args = cli.parse_args()
    ledger = read(HERE / "afghandoctrine-files.json")
    print(check(read(HERE / "afghandoctrine.json"), ledger))
    if args.root:
        print(verify(args.root, ledger))


if __name__ == "__main__":
    main()
