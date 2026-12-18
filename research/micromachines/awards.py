"""Check one reviewed paper-to-award join. No award amounts or supplier inferences."""

import argparse
import json
import re
from pathlib import Path
from urllib.request import urlopen

EXAMPLE = json.loads(Path(__file__).with_name("awards.json").read_bytes())
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
USA = "https://api.usaspending.gov/api/v2/awards/"


def fetch(url):
    with urlopen(url, timeout=25) as response:
        return json.load(response)


def check(sample, *, provider=None):
    """Use explicit mappings. A repeated funding index entry is still one award."""
    entries = sample["links"]
    if not entries or len({e["award"] for e in entries}) != len(entries):
        raise ValueError("Need distinct awards")
    for e in entries:
        match = re.fullmatch(r"ASST_NON_([A-Z0-9]+)_([0-9]{3})", e["award"])
        if not match or match[1] != e["fain"] or not e["evidence"]:
            raise ValueError("Award ID and evidence required for each reviewed FAIN")
    if provider is None:
        return len(entries)
    query = f"?query=EXT_ID:{sample['pmid']}%20AND%20SRC:MED&resultType=core&format=json"
    records = provider(EPMC + query)["resultList"]["result"]
    if len(records) != 1 or any(
        records[0].get(k) != sample[f]
        for k, f in (("id", "pmid"), ("pmcid", "pmcid"), ("doi", "doi"))
    ):
        raise ValueError("Unexpected publication")
    indexed = {(g.get("agency"), g.get("grantId")) for g in records[0]["grantsList"]["grant"]}
    for e in entries:
        if (e["agency"], e["grant"]) not in indexed:
            raise ValueError(f"Check the grant index for {e['grant']}")
        award = provider(USA + e["award"] + "/")
        if (
            award["generated_unique_award_id"] != e["award"]
            or award["fain"] != e["fain"]
            or award["recipient"]["recipient_name"] != sample["recipient"]
        ):
            raise ValueError(f"Check award or recipient for {e['award']}")
    return len(entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Check Europe PMC and USAspending")
    live = parser.parse_args().live
    n = check(EXAMPLE, provider=fetch if live else None)
    print(
        f"PMID {EXAMPLE['pmid']} · {n} distinct reviewed awards · "
        + ("live identifiers and recipient matched" if live else "local structure only")
    )
