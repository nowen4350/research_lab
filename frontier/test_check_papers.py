import json

import check_papers
import graph
import pytest


def test_directed_checks_respect_both_limits_and_ignore_reading_edges(tmp_path):
    paths = []
    for i in range(1, 26, 2):
        edge = dict(source=f"pmid:{i}", target=f"pmid:{i + 1}", relation="cites", snapshot="v1")
        path = tmp_path / f"source{i}.json"
        path.write_text(json.dumps(graph.document("sample", [edge])))
        paths.append(path)
    others = tmp_path / "readings.json"
    evidence = dict(author="test", locator="Table 1", reason="Example")
    others.write_text(
        json.dumps(
            graph.document(
                "second",
                [
                    dict(source="arxiv:2405.00100", relation="lead", target="pmid:27", **evidence),
                    dict(
                        source="pmid:28",
                        relation="uses_data",
                        target="data:example:2020",
                        **evidence,
                    ),
                ],
            )
        )
    )
    paths.extend([paths[0], others])
    banks = []

    def query(op, ids):
        if op == "cards":
            assert len(ids) <= 500 and len({s.split(":")[0] for s in ids}) == 1
            return [dict(ref=key, flagged=key == "pmid:1") for key in ids]
        assert op == "overlap" and 2 <= len(ids) <= 20
        banks.append(len(ids))
        rows = []
        for key in ids:
            i = int(key.split(":")[1])
            rows.append(dict(ref=key, cites_selected=[f"pmid:{i + 1}"] if i % 2 else []))
        return dict(papers=rows, snapshot="v1")

    assert check_papers.check(paths, query) == (29, 13, ["pmid:1"])
    assert banks == [20, 6]


def test_fail_on_empty_missing_reversed_and_snapshot_change(tmp_path):
    path = tmp_path / "example.json"
    link = dict(source="pmid:1", relation="cites", target="pmid:2", snapshot="v2")
    path.write_text(json.dumps(graph.document("small", [link])))

    def query(op, ids):
        if op == "cards":
            return [dict(ref=key, flagged=False) for key in ids]
        return dict(papers=[dict(ref="pmid:2", cites_selected=["pmid:1"])], snapshot="v2")

    with pytest.raises(ValueError, match="No PubMed"):
        check_papers.check([], query)
    with pytest.raises(ValueError, match="Unresolved"):
        check_papers.check([path], lambda op, ids: [])
    with pytest.raises(ValueError, match="from pmid:1 to pmid:2"):
        check_papers.check([path], query)
    path.write_text(path.read_text().replace("v2", "v1"))
    with pytest.raises(ValueError, match="another PubMed snapshot"):
        check_papers.check([path], query)
