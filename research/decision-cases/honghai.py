"""Audit the scope of one supplier disclosure, keeping amounts distinct from pieces."""

import argparse
from pathlib import Path

from data.evidence import anchors, archived, read

SOURCE = Path(__file__).with_name("honghai.json")


def reconcile(rows):
    """Hundred yuan per tick. Preserve all 14 amounts at the filing's precision."""
    if len(rows) != 14 or any(type(x) is not int or x <= 0 for x in rows):
        raise ValueError("Check the fourteen reserve amounts")
    sheet, coil, plastic = [sum(rows[i : i + 2]) for i in (0, 2, 4)]
    customer = sheet + coil + plastic
    total = sum(rows)
    return {
        "sheet": sheet,
        "heat_exchanger": coil,
        "plastic": plastic,
        "midea_group": customer,
        "all_customers": total,
        "group_basis_points": (customer * 10000 + total // 2) // total,
    }


def verify(record, root=None):
    table = record["new_order_reserve"]
    if table["unit"] != "100 CNY" or reconcile(table["rows"]) != table["totals"]:
        raise ValueError("Check customer scope and amount scale")
    if record["ownership_basis_points"] != {"direct": 9900, "indirect": 100}:
        raise ValueError("Check the two shareholding columns")
    docs = record["documents"]
    if set(docs) != {"hh-bse", "hh-audit", "hh-annual", "hh-h1"}:
        raise ValueError("Expected four disclosures")
    links = record["links"]
    if not links or any(not x["pages"] or x["source"] not in docs for x in links):
        raise ValueError("Every supplier link needs a disclosure and page")
    for link in links:
        checked = {c["page"] for c in docs[link["source"]]["checks"]}
        if not set(link["pages"]) <= checked:
            raise ValueError("Unchecked page in supplier graph")
    if root:
        for key, doc in docs.items():
            checks = list(doc["checks"])
            if key in {"hh-bse", "hh-audit"}:
                page = 66 if key == "hh-bse" else 44
                checks.extend(
                    {"page": page, "text": f"{amount / 100:,.2f}"} for amount in table["rows"]
                )
            anchors(archived(root, key, doc), dict(doc, checks=checks), compact=True)
    return table["totals"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    data = read(SOURCE)
    print(verify(data, args.root))
    print(f"{len(data['links'])} reviewed relationships, 14 reserve entries")
    if args.root:
        print("4 archived PDFs and both copies of the reserve table")
