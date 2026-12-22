import duckdb
from expand import exchange, parse, run


def test_seeds_vote_once_and_tail_is_preserved():
    original = list(range(1, 101))
    out = exchange(original, {1: [200, 200, 4, 201, 999], 2: [201], 3: [202]}, {4, 200, 201, 202})
    assert out["new"] == 3
    assert out["references"] == original[:80] + [201, 200, 202] + original[80:97]
    assert exchange(original, {}, set())["references"] == original


def test_filter_and_no_reuse():
    topics = parse(b"""<topics><topic number="1"><disease>test</disease>
    <gene>Alpha</gene><treatment>Blue</treatment></topic></topics>""")
    with duckdb.connect() as db:
        db.execute("""
            CREATE TABLE articles AS
            SELECT i AS pmid, 2017 AS year, 'alpha' AS title, '' AS abstract,
            []::VARCHAR[] AS publication_types,[101,102,103,104,105] AS reference_pmids
            FROM range(1,106) t(i);
            UPDATE articles SET title='alphabet' WHERE pmid=101;
            UPDATE articles SET year=2019 WHERE pmid=102;
            UPDATE articles SET publication_types=['Published Erratum'] WHERE pmid=103;
            UPDATE articles SET title=NULL WHERE pmid=104
        """)
        rows, counts = run(db, topics, [105])
    assert counts == dict(indexed=100, seeds=20, cited=5, eligible_cited=1)
    assert rows["1"]["references"][80] == 101
    assert rows["1"]["text"] == list(range(1, 101))


def test_bounds_are_sharp_and_shared_unknowns_cancel():
    from itertools import product

    from score_expansion import compare

    known = {1: 2, 2: 1, 3: 0}
    a, b = [1, 3, 4, 5], [2, 4, 6, 7]
    score = compare(a, b, known, 2)
    assert score["lost"] == 1 and score["rescued"] == 0
    assert score["delta"] == -1
    values = [
        compare(a, b, {**known, **dict(zip(range(4, 8), x, strict=True))}, 2)["delta"]
        for x in product((0, 2), repeat=4)
    ]
    assert min(values) == score["lower"] == -2
    assert max(values) == score["upper"] == 1


def test_ordering_prefers_complete_fields_and_counts_shared_trials():
    from ordering import order

    docs = {i: ("one two", "") for i in range(1, 7)}
    docs[6] = ("three", "one two NCT01234567")
    docs[1] = ("one two", "nct01234567 NCT01234567")
    row = {"text": list(docs), "references": list(reversed(docs))}
    result = order(row, [{"one", "two"}, {"three"}], docs)
    assert (
        result["text"] == result["references"] == dict(ids=[6, 1, 2, 3, 4], mentions=2, repeated=1)
    )
