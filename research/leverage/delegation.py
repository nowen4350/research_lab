"""Check the two delegation histories and optionally match the archived court records."""

import argparse
import re
from collections import Counter
from datetime import date
from pathlib import Path

from pypdf import PdfReader

from data.evidence import anchors, archived, html_text, read

HERE = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(cases, ledger):
    require(set(cases) == {"iraq", "mali"}, "Expected both hosts")
    sources = set()
    total = 0
    for host, case in cases.items():
        rights = set()
        for event in case["events"].values():
            total += 1
            stamp = event["date"]
            # Year and month identify a period, never an imputed exact event date.
            start = date.fromisoformat(stamp + {4: "-01-01", 7: "-01", 10: ""}[len(stamp)])
            require(start <= date.fromisoformat(ledger["as_of"]), "Future record")
            require(event["actor"] and event["finding"] and event["at"], "Missing evidence")
            sources.add(event["source"])
            if "scope" not in event:
                rights.add(event["right"])
        expected = {"pay", "direct", "veto"}
        if host == "iraq":
            expected.add("punish")
        require(rights == expected, f"Wrong in-country evidence for {host}")
    require(sources == set(ledger["documents"]), "Unmatched document keys")

    iraq = cases["iraq"]["events"]
    sequence = ("breach", "license", "remand", "life", "amended", "clemency")
    dates = [date.fromisoformat(iraq[k]["date"]) for k in sequence]
    require(dates == sorted(set(dates)), "US decision order")
    defendants = Counter(iraq["remand"]["people"])
    sentenced = Counter(iraq["life"]["people"] + iraq["amended"]["people"])
    pardoned = Counter(iraq["clemency"]["people"])
    require(len(defendants) == sum(defendants.values()) == 4, "Four distinct appellants")
    require(defendants == sentenced == pardoned, "Different people across decisions")
    require(iraq["breach"]["leader"] not in pardoned, "Shift leader counted as pardoned")
    require(iraq["breach"]["order_issuer"] is None, "Issuer not identified in the opinion")

    mali = cases["mali"]["events"]
    require(mali["sponsor"]["scope"] == "organization", "Global funding assigned to Mali")
    require(mali["mutiny"]["scope"] == "Russia", "Domestic mutiny assigned to Mali")
    require(
        mali["bypass"]["date"] < mali["handover"]["date"] < mali["approval"]["date"],
        "Order of reports about the handover",
    )
    require(mali["approval"]["refusal_obeyed"] is None, "Approval rule cannot prove compliance")
    return f"{len(cases)} cases, {total} records, {len(pardoned)}/{len(sentenced)} pardoned"


def us_date(event):
    day = date.fromisoformat(event["date"])
    return f"{day:%B} {day.day}, {day.year}"


def register(text, iraq):
    """Match each sentence inside the correct grant date, excluding other DC cases."""
    header = us_date(iraq["clemency"]) + " NAME DISTRICT"
    block = " ".join(text.split()).split(header)
    require(len(block) == 2, "Missing or ambiguous pardon date")
    body, end, _ = block[1].partition("December 23, 2020 NAME DISTRICT")
    require(end, "Grant date boundary")
    rows = body.split("Download PDF Clemency Records")
    for key in ("life", "amended"):
        event = iraq[key]
        stamp = us_date(event)
        for person in event["people"]:
            matches = [row for row in rows if f" {person} District of Columbia " in row]
            require(len(matches) == 1, f"Expected one DOJ record for {person}")
            prefix = "Life imprisonment" if key == "life" else "months' imprisonment"
            require(prefix in matches[0] and stamp in matches[0], f"Sentence for {person}")


def verify(root, ledger, iraq):
    paths = {}
    passages = 0
    for key, entry in ledger["documents"].items():
        path = archived(root / ledger["directory"], key, entry)
        anchors(path, entry)
        paths[key] = path
        passages += len(entry["checks"])

    # Independently recover the two rosters. The team leader is a different person.
    opinion = PdfReader(paths["court"]).pages
    opening = " ".join(opinion[2].extract_text().split())
    notice = " ".join(PdfReader(paths["pardons"]).pages[0].extract_text().split())
    for key in ("breach", "clemency"):
        require(us_date(iraq[key]) in notice, f"Date in DOJ notice at {key}")
    for key, names in [
        ("remand", opening.split("PER CURIAM: ")[1].split(" (“defendants”)")[0]),
        ("clemency", notice.split("pardons to ")[1].split(" for their convictions")[0]),
    ]:
        found = re.findall(r"\b[A-Z][a-z]+ ([A-Z][a-z]+)\b", names)
        require(Counter(found) == Counter(iraq[key]["people"]), f"Roster at {key}")
    require(f"{iraq['breach']['leader']} ignored his orders" in opinion[4].extract_text(), "Leader")
    register(html_text(paths["sentences"]), iraq)
    return f"{len(paths)} documents, {passages} passages, 2 rosters and 4 DOJ sentence rows"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, help="Private root containing delegation/v1")
    args = cli.parse_args()
    cases = read(HERE / "delegation.json")
    ledger = read(HERE / "delegation-files.json")
    print(check(cases, ledger))
    if args.root:
        print(verify(args.root, ledger, cases["iraq"]["events"]))


if __name__ == "__main__":
    main()
