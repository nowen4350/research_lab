"""Synthetic searches, independent review forms and registry links."""

import json
from copy import deepcopy

import policy_links as links
import policy_review as review
import policy_search as search
import pytest


def batch():
    target = "pmid:8"
    paper = {
        "year": 2025,
        "source": "pubmed",
        "snapshot": "one",
        "title": "Test study",
        "abstract": "A randomised comparison",
        "has_abstract": True,
        "types": [],
        "flagged": False,
    }

    def request(op, value, *args):
        if op == "show":
            return dict(paper, ref=value)
        present = value in [search.BASE["cca"], search.GRID["ct-cca-relapse"]]
        total = int(present)
        return {
            "query": dict(
                q=value,
                source="pubmed",
                scope="abstract",
                after=None,
                before=None,
                order="newest",
                available=False,
                limit=int(args[-1]),
                offset=0,
            ),
            "sources": {"pubmed": {"snapshot": "one", "total": total}},
            "total": total,
            "hits": [dict(paper, ref=target)] if present else [],
        }

    return search.capture(request)


def test_query_integrity_and_isolation_of_external_examples():
    data = batch()
    s = search.summarize(data)
    assert s["base_unique"] == s["expanded_rows"] == s["unique"] == s["randomization_word"] == 1
    assert s["coverage"] == [dict(queries=1, unique=1, rows=1, keys=["ct-cca-relapse"])]
    changes = [
        (("searches", "cca", "query", "offset"), 1),
        (("searches", "cca", "hits"), []),
        (("searches", "cca", "hits"), data["searches"]["cca"]["hits"] * 2),
        (("searches", "cca", "hits", 0, "ref"), min(search.EXAMPLES)),
        (("records", "pmid:8", "snapshot"), "two"),
        (("records", "pmid:8", "flagged"), True),
        (("records", "pmid:8", "abstract"), ""),
    ]
    for path, value in changes:
        changed = deepcopy(data)
        p = changed
        for part in path[:-1]:
            p = p[part]
        p[path[-1]] = value
        with pytest.raises(ValueError):
            search.summarize(changed)
    data["records"]["pmid:8"]["abstract"] = "Changed"
    assert search.summarize(data)["input_sha256"] != s["input_sha256"]


def test_set_cover_needs_more_than_greedy():
    # A is best by itself. Starting with A forces a third query to find every item.
    result = search.coverage({"A": {1, 2, 3, 4}, "B": {1, 2, 5}, "C": {3, 4, 6}, "D": set()})
    assert [r["keys"] for r in result] == [["A"], ["B", "C"]]
    with pytest.raises(ValueError):
        search.coverage({"empty": set()})


def test_two_files_without_labels_and_no_overwrites(tmp_path):
    folder = tmp_path / "review"
    records = batch()["records"]
    review.write_forms(folder, records, "f")
    forms = [json.loads((folder / s / "review.json").read_bytes()) for s in ("a", "b")]
    assert forms[0]["rows"] != forms[1]["rows"]
    for form in forms:
        assert set(records) == {r["ref"] for r in form["rows"]}
        assert not any(r["comparison"] or r["locator"] for r in form["rows"])
        with pytest.raises(ValueError):
            review.decisions(form, records, "f")
    with pytest.raises(FileExistsError):
        review.write_forms(folder, records, "f")


def complete(records, slot):
    form = review.blank(records, "f", slot)
    form.update(reader_code=slot, independent=True)
    for row in form["rows"]:
        row.update(group="cca", comparison="prognosis", locator="Abstract, groups")
    return form


def test_disagreements_undecided_and_details_stay_separate():
    records = {
        **batch()["records"],
        "pmid:9": {"has_abstract": False},
        "pmid:10": {"has_abstract": True},
    }
    a, b = [complete(records, k) for k in ("a", "b")]
    for form in (a, b):
        for r in form["rows"]:
            if r["ref"] == "pmid:9":
                r["comparison"] = "missing"
    row = next(r for r in a["rows"] if r["ref"] == "pmid:8")
    row["comparison"] = "positive"
    with pytest.raises(ValueError, match="checklist"):
        review.compare(a, b, records, "f")
    row["details"] = dict.fromkeys(review.DETAILS, "unreported")
    result = review.compare(a, b, records, "f")
    assert result["reports"] == dict(
        total=3,
        unresolved=1,
        disagreements=1,
        same_group_and_comparison=1,
        check_details_manually=1,
    )
    assert result["examples"]["total"] == 3
    assert review.counts(review.decisions(a, records, "f"))["reports"] == 3


def test_mismatched_duplicate_and_unconfirmed_reviews():
    records = batch()["records"]
    a, b = [complete(records, k) for k in ("a", "b")]
    for change in (
        dict(slot="a"),
        dict(reader_code=" A "),
        dict(independent=False),
        dict(rows=b["rows"][:-1]),
        dict(rows=b["rows"] * 2),
        dict(batch="old"),
    ):
        with pytest.raises(ValueError):
            review.compare(a, b | change, records, "f")
    b["rows"][0]["comparison"] = "missing"
    with pytest.raises(ValueError, match="missing"):
        review.decisions(b, records, "f")


def test_registration_direction_and_exclusion_of_background():
    key = "NCT12345678"
    source = {
        key: {
            "protocolSection": {
                "identificationModule": {"nctId": key},
                "designModule": {"designInfo": {"allocation": "RANDOMIZED"}},
                "referencesModule": {
                    "references": [
                        {"type": "BACKGROUND", "pmid": "3"},
                        {"type": "DERIVED", "pmid": "2"},
                        {"type": "RESULT", "pmid": "1"},
                    ]
                },
            }
        }
    }
    texts = ["ctDNA", key + " minimal residual disease", key]
    papers = {
        i: links.corpus.Paper(i, 2020, (), "Test", s, None, (), frozenset())
        for i, s in enumerate(texts, 1)
    }
    mentions = [[key, 2], [key, 3]]
    result = links.trace(source, {}, mentions, papers, {2: {"title": "Test", "abstract": texts[1]}})
    assert result["registry_pairs"] == result["printed_pairs"] == result["marker_mentions"] == 2
    assert result["pairs"] == result["reports"] == 3
    assert result["both"] == result["marker_reports_with_both_links"] == 1
    assert result["of_these_in_marker_registry"] == 0
    with pytest.raises(ValueError, match="disagree"):
        links.trace(source, {}, mentions + [[key, 1]], papers, {})
    with pytest.raises(ValueError, match="Missing"):
        links.trace(source, {}, mentions, {1: papers[1]}, {})
