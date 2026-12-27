"""Check the historical separation of private financing, public office and military orders."""

import argparse
from datetime import date
from pathlib import Path

from data.evidence import anchors, archived, read

HERE = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(root, ledger):
    folder = root / ledger["directory"]
    for name, entry in ledger["documents"].items():
        path = archived(folder, Path(name).stem, entry)
        require(path.name == name, "Source format mismatch")
        anchors(path, entry, compact=True)


def report(data, ledger):
    forces, rules = data["forces"], data["rules"]
    docs = ledger["documents"]
    used = set()
    for row in [*forces.values(), *rules.values()]:
        refs = row["cites"]
        require(refs and all(refs.values()), "Missing source locator")
        used.update(refs)
        if len(row["date"]) != 4:
            date.fromisoformat(row["date"])
    require(used == docs.keys() | data["supporting"].keys(), "Unlinked source")
    require(all(d["checks"] for d in docs.values()), "Missing document check")

    # This is a fixed comparison. A request does not confer office, nor does funding.
    expected = {
        "homestead-pinkertons": ("company", "private"),
        "homestead-deputies": (None, "county"),
        "homestead-guard": ("public", "state"),
        "pullman-marshals": ("company", "federal"),
        "pullman-army": ("public", "federal"),
        "pullman-militia": ("public", "state"),
        "republic-guards": ("company", "private"),
        "republic-police": ("public", "city"),
    }
    require(
        {k: (v["finance"], v["authority"]) for k, v in forces.items()} == expected,
        "Changed payer or authority",
    )
    require(
        rules["pinkerton"]["covered_hirers"] == ["US government", "DC officers"],
        "Federal employment restriction",
    )
    require(
        forces["homestead-pinkertons"]["contract_date"]
        < forces["homestead-deputies"]["date"]
        < forces["homestead-pinkertons"]["date"]
        < forces["homestead-guard"]["date"]
        < forces["homestead-guard"]["arrival"]
        < rules["rider"]["date"]
        < rules["pinkerton"]["date"],
        "Retroactive use of the rider",
    )
    army = forces["pullman-army"]
    require(
        army["state_requested"] is False
        and rules["injunction"]["date"]
        < army["date"]
        < forces["pullman-militia"]["date"]
        < rules["debs"]["date"],
        "Presidential order distinct from state call and later judgment",
    )

    # Match reported quantities to the corresponding reviewed passages, then
    # check those passages against the originals on a private replay.
    def passage(name, phrase):
        require(
            any(phrase in check.get("text", "") for check in docs[name]["checks"]),
            f"Missing {name} evidence for {phrase}",
        )

    guards = forces["homestead-pinkertons"]
    passage("homestead.html", f"{guards['ordered_guards']} guards")
    passage("homestead.html", f"${guards['usd_per_guard_day']} a day per man")
    deputies = forces["pullman-marshals"]
    passage("chicago.pdf", f"number of {deputies['railroad_paid']:,},")
    passage("chicago.pdf", f"courts was. {army['troops_july_3_to_10']:,}")
    require(
        0 < deputies["railroad_paid"] <= deputies["approx_extra_marshals"],
        "Railroad subset exceeds estimate",
    )
    # Printed p. 15 lists the full extra marshal estimate only once.
    commission = data["commission"]
    total = (
        army["troops_july_3_to_10"]
        + forces["pullman-militia"]["approx_militia_july_6_to_11"]
        + deputies["approx_extra_marshals"]
        + commission["extra_county_deputies"]
        + commission["chicago_police"]
    )
    require(total == commission["printed_total"], "Strike Commission roster")
    low, high = forces["republic-guards"]["armed_guards_range"]
    passage("steel.pdf", f"between {low} and {high} armed guards")
    passage("steel.pdf", f"{forces['republic-police']['fatal_injuries']} people received fatal")
    require(
        rules["wagner"]["date"]
        < rules["byrnes"]["date"]
        < forces["republic-guards"]["date"]
        == forces["republic-police"]["date"],
        "New Deal comparison must be contemporaneous",
    )
    return {
        "cases": len({key.split("-")[0] for key in forces}),
        "forces": len(forces),
        "rules": len(rules),
        "commission_total": total,
        "company_financed_public_officers": [
            k
            for k, v in forces.items()
            if v["finance"] == "company" and v["authority"] != "private"
        ],
        "post_rider_private_guards": [
            k
            for k, v in forces.items()
            if v["authority"] == "private" and v["date"] > rules["pinkerton"]["date"]
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Private data root, e.g. .local")
    args = parser.parse_args()
    ledger = read(HERE / "strikeforce-files.json")
    result = report(read(HERE / "strikeforce.json"), ledger)
    if args.root:
        verify(args.root, ledger)
        docs = ledger["documents"]
        print(len(docs), "documents,", sum(len(d["checks"]) for d in docs.values()), "checks")
    print(result)


if __name__ == "__main__":
    main()
