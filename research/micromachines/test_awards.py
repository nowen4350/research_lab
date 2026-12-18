"""Small checks for the reviewed grant links, without contacting the providers."""

from copy import deepcopy

import pytest
from awards import EPMC, EXAMPLE, USA, check


def fixture():
    record = {"id": EXAMPLE["pmid"], "pmcid": EXAMPLE["pmcid"], "doi": EXAMPLE["doi"]}
    grants = [{"agency": e["agency"], "grantId": e["grant"]} for e in EXAMPLE["links"]]
    record["grantsList"] = {"grant": grants + [grants[0], {"agency": "NIH"}]}
    awards = {
        USA + e["award"] + "/": {
            "fain": e["fain"],
            "generated_unique_award_id": e["award"],
            "recipient": {"recipient_name": EXAMPLE["recipient"]},
        }
        for e in EXAMPLE["links"]
    }

    def provide(url):
        if url.startswith(EPMC):
            return {"resultList": {"result": [record]}}
        return awards[url]

    return provide, record, next(iter(awards.values()))


def test_duplicate_index_entries_count_once_and_nested_id_must_match():
    provide, _, _ = fixture()
    assert check(EXAMPLE) == check(EXAMPLE, provider=provide) == 3
    bad = deepcopy(EXAMPLE)
    bad["links"].append(bad["links"][0])
    with pytest.raises(ValueError, match="distinct"):
        check(bad)
    for award in ("ASST_NON_OTHER_049", "broken"):
        broken = deepcopy(EXAMPLE)
        broken["links"][0]["award"] = award
        with pytest.raises(ValueError, match="FAIN"):
            check(broken)


def test_unexpected_publication_grant_or_recipient_requires_review():
    provide, record, award = fixture()
    award["recipient"]["recipient_name"] = "Other"
    with pytest.raises(ValueError, match="recipient"):
        check(EXAMPLE, provider=provide)
    record["grantsList"]["grant"] = []
    with pytest.raises(ValueError, match="grant index"):
        check(EXAMPLE, provider=provide)
    record["doi"] = "other"
    with pytest.raises(ValueError, match="publication"):
        check(EXAMPLE, provider=provide)
