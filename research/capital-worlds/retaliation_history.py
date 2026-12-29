"""Verify the archived Canadian history against dated legislation after score sealing."""

import json
import re

from retaliation_data import HERE, digest
from retaliation_inputs import LOCAL, canada_table, check

LEDGER = HERE / "retaliation-history-inputs.json"
DIR = "retaliation-transfer/v1/history"


def extract(text, number, issued):
    if f"SOR/{number}" not in text or f'name="dcterms.issued" content="{issued}"' not in text:
        raise ValueError("Incorrect historical order or date")
    if number == "2019-111" and "is amended by deleting tariff item Nos." not in text:
        raise ValueError("Unexpected amendment")
    codes = [k.replace(".", "") for k in re.findall(r"\b\d{4}\.\d{2}\.\d{2}\b", text)]
    if not codes or len(set(codes)) != len(codes):
        raise ValueError("Empty or repeated historical tariff item")
    return set(codes)


def check_history(steel, other, removed, announced):
    if steel & other or not removed < other or not steel or not removed:
        raise ValueError("Misassigned historical items")
    amended = steel | (other - removed)
    if announced != amended:
        raise ValueError("Post-dated publication differs from earlier law")
    return digest(sorted(amended))


def verify(root):
    docs = json.loads(LEDGER.read_bytes())
    folder = root / DIR
    check(folder, list(docs["documents"]), docs["documents"])
    codes = [
        extract((folder / f"sor-{ref}.html").read_text("latin1"), ref, issued)
        for ref, issued in (
            ("2018-152", "2018-07-11"),
            ("2018-153", "2018-07-11"),
            ("2019-111", "2019-05-15"),
        )
    ]
    publication = root / LOCAL / "canada-2018.html"
    if 'name="dcterms.modified" title="W3CDTF" content="2025-06-19"' not in publication.read_text():
        raise ValueError("Unrecognized historical page revision")
    amended = canada_table(publication)
    if [len(x) for x in codes] != [150, 79, 4] or len(amended) != 225:
        raise ValueError("Historical tariff counts changed")
    if check_history(*codes, amended) != docs["amended_sha256"]:
        raise ValueError("Historical list digest changed")
    return len(amended)
