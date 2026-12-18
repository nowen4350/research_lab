"""Offline checks use invented records, published aggregate estimates and no downloads."""

import gzip
import io
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import audit
import cohorts
import context_value
import corpus
import duckdb
import extract
import link_check
import pytest
import registry
import replay
import retrieval
from recovery import cues

import frontier

HERE = Path(__file__).parent


def article(pmid, title="Record", abstract="", refs=(), subjects=("breast",), types=()):
    return corpus.Paper(pmid, 2020, subjects, title, abstract, None, types, frozenset(refs))


def trial(number="NCT00000001", links=()):
    return {
        "hasResults": False,
        "protocolSection": {
            "identificationModule": {
                "nctId": number,
                "briefTitle": "DEMO imaging " + number,
                "acronym": "DEMO",
            },
            "designModule": {"designInfo": {"allocation": "RANDOMIZED"}},
            "statusModule": {
                "overallStatus": "COMPLETED",
                "primaryCompletionDateStruct": {"date": "2023", "type": "ACTUAL"},
                "startDateStruct": {"date": "2019", "type": "ACTUAL"},
            },
            "referencesModule": {
                "references": [{"type": kind, "pmid": str(i)} for kind, i in links]
            },
        },
    }


def test_sql_extract_and_linkage(tmp_path, capsys):
    dbfile = tmp_path / "fixture.duckdb"
    with duckdb.connect(str(dbfile)) as db:
        db.execute("""
          CREATE TABLE snapshot AS SELECT 'fixture' AS id;
          CREATE TABLE articles (pmid BIGINT, year INTEGER, title VARCHAR, abstract VARCHAR,
            doi VARCHAR, publication_types VARCHAR[],reference_pmids BIGINT[], pmc VARCHAR);
          INSERT INTO articles VALUES
          (1,2005,'Screening mammography','Trial nct 00000001 and NCT00000001',NULL,
             ['Randomized Controlled Trial'],[2,1,2],'PMC88'),
          (2,2007,'Bile duct cancer','Unlinked',NULL,NULL,NULL,NULL),
          (3,2020,'Helicobacter and gastric carcinoma',NULL,NULL,NULL,NULL,NULL),
          (4,2025,'Value of sample information','nct00000002',NULL,NULL,NULL,NULL),
          (5,2026,'Other','NCT00000003',NULL,NULL,NULL,NULL),
          (6,1979,'Breast screening','NCT00000003',NULL,NULL,NULL,NULL)
        """)
    cache = tmp_path / "cohort.jsonl.gz"
    with cache.open("wb") as f:
        extract.extract(dbfile, (HERE / "cohort.sql").read_text(), f)
    header, data = corpus.read_cache(cache)
    assert header["snapshot"] == "fixture"
    assert {i: p.topics for i, p in data.items()} == {
        1: ("breast",),
        2: ("biliary",),
        3: ("gastric",),
        4: ("voi",),
    }
    assert data[1].rct and data[1].refs == {2}
    assert data[1].registrations == {"NCT00000001"}
    assert data[3].abstract == ""
    with cache.open("wb") as f:
        extract.by_id(dbfile, [1, 1, 5, 6], f)
    _, more = corpus.read_cache(cache)
    assert set(more) == {1, 5}
    assert not more[1].topics
    buf = io.BytesIO()
    extract.by_pmc(dbfile, [88], buf)
    assert json.loads(gzip.decompress(buf.getvalue()).splitlines()[1])[:2] == ["PMC88", 1]
    link_check.scan(
        dbfile, (HERE / "registry_links.sql").read_text(), ["NCT00000001", "NCT00000003"]
    )
    assert json.loads(capsys.readouterr().out)["links"] == [
        ["NCT00000001", 1],
        ["NCT00000003", 5],
        ["NCT00000003", 6],
    ]


@pytest.mark.parametrize("ids", [[], [False], [0], ["1"]])
def test_invalid_ids(ids):
    for fetch in [extract.by_id, extract.by_pmc]:
        with pytest.raises(ValueError):
            fetch(None, ids, None)


def test_citation_candidates_ignore_registry_answer_and_self_references():
    papers = {
        1: article(1, "Imaging", refs=[4, 4, 3]),
        2: article(2, "Imaging", refs=[4]),
        3: article(3, "Imaging", subjects=()),
        4: article(4, "Mammography", subjects=()),
    }
    reg = {"breast": {"NCT00000001": trial(links=[("BACKGROUND", 1), ("RESULT", 3)])}}
    refs, links = corpus.neighbors(papers, reg)
    assert refs["breast"] == {4} and links["breast"] == {3}
    q = next(retrieval.registry_questions(reg, []))
    assert q.targets == (3,) and "NCT" not in q.query and "DEMO" not in q.query
    assert retrieval.evaluate(papers, reg, [q])[0]["reachable"] == [False, False]
    assert not list(retrieval.registry_questions(reg, [q]))
    assert not list(retrieval.registry_questions(reg, [], mentions=set()))


def test_registry_pages_and_counts():
    def fake(path, params):
        assert path == "studies"
        if "pageToken" not in params:
            return {"totalCount": 2, "studies": [trial()], "nextPageToken": "more"}
        assert params["pageToken"] == "more"
        return {"studies": [trial("NCT00000002")]}

    group = registry.retrieve({}, fake)
    assert len(group) == 2
    last = {"totalCount": 1, "studies": [trial()], "nextPageToken": "end-of-results"}
    assert len(registry.retrieve({}, lambda *args: last)) == 1
    with pytest.raises(ValueError, match="Unexpected study"):
        registry.retrieve({}, lambda *args: {"totalCount": 2, "studies": [trial(), trial()]})
    with pytest.raises(ValueError, match="paging"):
        registry.retrieve({}, lambda *args: {"totalCount": 2, "studies": [trial()]})
    result, _ = frontier.registry_table({"breast": group})
    assert result["breast"]["mature"] == result["breast"]["check_manually"] == 2


def test_registry_reference_and_publication_year_disagree():
    row = trial(links=[("RESULT", 1), ("DERIVED", 2)])
    row["protocolSection"]["statusModule"]["startDateStruct"]["date"] = "2022"
    reg = {"breast": {"NCT00000001": row}}
    result = audit.chronology({1: article(1), 2: article(2, "NCT00000001")}, reg)
    assert result["RESULT"]["earlier"] == 1
    assert result["RESULT"]["nct_in_text"] == 0
    assert result["DERIVED"]["nct_in_text"] == 1
    checked = list(
        retrieval.registry_questions(reg, [], mentions={("NCT00000001", 2)}, include_derived=True)
    )
    assert len(checked) == 1 and checked[0].targets == (2,)


def test_search_scores_do_not_see_correct_answer_or_retractions():
    papers = {
        1: article(1, "MRI"),
        2: article(2, "MRI", "Interval cancer"),
        3: article(3, "MRI", types=("Retracted Publication",)),
    }
    p = retrieval.index(papers, papers, {"mri"})
    assert set(retrieval.lexical(p, "MRI")) == {1, 2}

    def ranked(ident):
        q = retrieval.Question("test", "breast", "MRI", "interval", (ident,))
        return retrieval.rank(papers, papers, p, q)

    assert ranked(1)["ids"] == ranked(2)["ids"]
    assert ranked(3)["ranks"] == dict.fromkeys(retrieval.ARMS, None)


def test_endpoint_routing_abstains_on_ambiguous_or_registry_only_link():
    one = article(1, "NCT00000001", "Interval cancers will be assessed after 2 years.")
    two = article(2, "NCT00000001", "Results: We observed 15 interval cancers.")
    three = article(3, "Other", "Findings: 2 interval breast cancers.")
    papers = {1: one, 2: two, 3: three}
    registry_map = {"breast": {"NCT00000001": trial(links=[("RESULT", 3)])}}

    def route():
        edges = audit.trial_edges(papers, registry_map)
        trace = audit.trail(papers, edges, [1], "interval")
        return audit.candidate_followup(trace)

    assert audit.outcome_class(one.abstract, "interval") == "planned mention"
    assert route() == {"start": 1, "via": ["NCT00000001"], "suggest": 2}
    papers[3] = article(3, "NCT00000001", three.abstract)
    assert route() is None
    papers[3] = three
    del papers[2]
    assert route() is None


def test_gene_position_is_not_exact_variant():
    bits = cues(article(9, "Bile duct cancer and PIK3CA H1047"), "pik3ca", "1047h")
    assert bits == (True, True, False, True)


def test_zero_overlap_and_sparse_backoff():
    cases = [
        replay.Case(2017, 1, "x", "z", {1: 2, 2: 0}),
        replay.Case(2019, 1, "y", "z", {1: 0, 3: 2}),
    ]
    counts = defaultdict(Counter)
    train, test = replay.separate(cases, counts)
    assert train[0].labels == {2: 0} and test[0].labels == {1: 0, 3: 2}
    assert counts[2017]["purged"] == 1
    model = replay.Model()
    with pytest.raises(ValueError):
        model.predict(())
    model.add((1, 2, 3), 2)
    assert model.predict((1, 7)) == model.predict((1,))
    assert model.predict((1, 2, 3))[2] > model.predict(())[2]
    assert sum(model.predict((1, 2, 3))) == pytest.approx(1)


def test_readers_stop_and_only_see_opened_grades():
    seen = []

    def reveal(i):
        seen.append(i)
        return {1: 0, 2: 2}[i]

    zero = {1: [1, 0, 0]}
    assert replay.read("value", [1], zero, {}, reveal, 0.1)["reads"] == 0
    assert seen == []
    assert replay.read("genes", [1, 2, 3], {}, {}, reveal, 0.1)["hit"] == 1
    assert seen == [1, 2]
    assert replay.gain([0, 0, 1], 0.25, [0]) == pytest.approx(0.6)
    assert replay.gain([0, 0, 1], 1) == 0


def test_context_lookahead_treats_buying_the_field_as_prerequisite():
    lists = context_value.Lists((1, 2, 3, 4, 5), (1, 6, 7, 8, 9))
    labels = dict.fromkeys(range(1, 10), 0)
    labels[6] = 2
    assert lists.after(1)[0] == 6
    plan, value = context_value.learn([(lists, labels)], 1)
    # Starting with the shared paper ties asking first. Ties go to reading.
    assert plan[(), None] == "read" and plan[(0,), None] == "ask" and value == pytest.approx(0.85)
    disjoint = context_value.Lists(lists.basic, (6, 7, 8, 9, 1))
    first, expected = context_value.learn([(disjoint, labels)], 1)
    assert first[(), None] == "ask" and expected == pytest.approx(0.90)
    seen = []

    def reveal(i):
        seen.append(i)
        return labels[i]

    row = context_value.evaluate("read_first", lists, reveal, 1, plan)
    assert seen == [1, 6] and row["net"] == pytest.approx(value)
    assert row["asks"] == 1
    assert context_value.evaluate("read_first", lists, reveal, 4, plan)["asks"] == 0
    with pytest.raises(ValueError):
        context_value.evaluate("plan", lists, reveal, 1, {((), None): "ask", ((), 0): "ask"})


def test_context_tree_replay_recovers_fit_value():
    lists = context_value.Lists((1, 2, 3, 4, 5), (6, 1, 2, 8, 7))
    rows = [(lists, {i: (i * j + 1) % 3 for i in range(1, 9)}) for j in range(9)]
    for delay in range(1, 5):
        decisions, expected = context_value.learn(rows, delay)
        scores = [
            context_value.evaluate("plan", a, b.__getitem__, delay, decisions) for a, b in rows
        ]
        assert mean(r["net"] for r in scores) == pytest.approx(expected)
        assert all(r["reads"] + r["asks"] * delay <= 5 and r["fallback"] == 0 for r in scores)


def test_month_and_number_are_review_clues_without_merging():
    a = article(
        10,
        "Screening",
        "In March 1990, 1,623 people joined.",
        types=("Randomized Controlled Trial",),
    )
    b = article(20, "Screening follow-up", "In Mar 1990, 1623 were approached.", types=a.types)
    b.year = 2023
    distractor = article(30, "Screening", "March 1990, 1623 excluded.")
    rows = cohorts.review({10: a, 20: b, 30: distractor})
    assert rows == [
        dict(earlier=10, later=20, direct_citation=False, common_id=False, assessment="unreviewed")
    ]
    assert not cohorts.clues("March 1990. Intervention in 2024.")
