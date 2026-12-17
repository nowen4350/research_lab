import hashlib
import io
from unittest.mock import Mock
from uuid import uuid4

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from botocore.exceptions import ClientError
from warehouse import catalog, layouts, screen, snapshot, storage
from warehouse.records import SCHEMA

ABSTRACT = "Prospective cohort. Adjusted hazard ratio 1.5 (95% confidence interval, 1.2 to 2)."


def row(pmid, refs=(), **more):
    return {
        "pmid": pmid,
        "event_id": pmid,
        "year": 2008,
        "deleted": False,
        "title": "Record " + str(pmid),
        "abstract": ABSTRACT,
        "publication_types": ["Journal Article"],
        "reference_pmids": list(refs),
    } | more


def encoded(rows, number=1):
    data = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), data)
    raw = data.getvalue()
    sha = hashlib.sha256(raw).hexdigest()
    return (
        dict(
            path=f"parts/{sha}.parquet",
            sha256=sha,
            size=len(raw),
            rows=len(rows),
            first=number,
            last=number,
            delta=number > 1,
        ),
        raw,
    )


def manifest(parts, n):
    return dict(
        scope="full",
        sources=[{"section": "baseline", "name": "pubmed26n0001.xml.gz"}],
        parts=parts,
        stats={"articles": n},
    )


def test_screen_counts_each_citing_pmid_once_and_uses_latest_state():
    # Citing papers of any year count, including non-candidates. Self-links do not.
    before = [row(1, [1, 1, 2]), row(2, [1]), row(3, [1, 1], year=2024), row(4, [1]), row(5, [1])]
    change = [row(2, [1, 1]), row(4, deleted=True), row(5, [1])]
    latest = [row(5, [2]), row(6, [1, 1, 2], year=1980)]
    parts, chunks = zip(encoded(latest, 3), encoded(change, 2), encoded(before), strict=True)
    with snapshot.connect(None) as db:
        screen.screen(db, chunks, parts, 5)
        assert [(r[0], r[1]) for r in db.sql(screen.RESULT).fetchall()] == [(1, 3), (2, 3), (5, 0)]
        assert db.execute("select current_setting('temp_directory')").fetchall()[0] == ("",)


def test_method_screen_filters_nonstudies():
    rows = [
        row(1),
        row(2, year=1989),
        row(3, year=2021),
        row(4, title="Meta-analysis"),
        row(5, abstract=None),
        row(6, publication_types=["Retracted Publication"]),
        row(7, publication_types=["Randomized Controlled Trial"]),
        row(8, abstract="cohort"),
        row(9, abstract="Cohort. Adjusted 95% CI. Men aged 40 or 50 years."),
        row(10, abstract="Case-control analysis. Logistic regression aOR 2, 95% CI."),
        row(11, abstract="Adjusted odds ratio 1.5 (95% CI)"),
        row(12, abstract="Cohort: relative risk 1.5 (95% CI)"),
        row(13, abstract="Observational adjusted hazard ratio 1.5"),
    ]
    with snapshot.connect(None) as db:
        db.register("batch", pa.Table.from_pylist(rows, schema=SCHEMA))
        assert sorted(a[0] for a in db.sql(screen.SCREEN).fetchall()) == [1, 10]


def test_catalog_works_after_fresh_attach_and_contains_only_views(tmp_path):
    part, data = encoded([row(1), row(2, [1])])
    m = manifest([part], 2)
    key = snapshot.name(m)
    (tmp_path / "parts").mkdir()
    (tmp_path / part["path"]).write_bytes(data)
    store = Mock(base=f"{tmp_path}/")
    store.client.get_object.return_value = {"Body": io.BytesIO(data)}
    cache = tmp_path / catalog.study_path(key)
    cache.parent.mkdir(parents=True)
    screen.build(store, m, cache)
    assert store.client.get_object.call_count == 1
    file = tmp_path / catalog.catalog_path(key, True)
    file.parent.mkdir(parents=True)
    catalog.create(file, store, m, True)
    store.exists.side_effect = lambda path: (tmp_path / path).exists()
    with snapshot.connect(None) as db:
        assert catalog.open_latest(db, store, key, True)
        assert db.sql("select count(*) from articles").fetchall()[0] == (2,)
        assert db.sql("select pmid,citing_pmids from studies order by pmid").fetchall() == [
            (1, 1),
            (2, 0),
        ]
        assert db.sql(
            "select readonly from duckdb_databases() where database_name='pubmed'"
        ).fetchall()[0] == (True,)
        assert db.sql("select count(*) from duckdb_tables() where not internal").fetchall()[0] == (
            0,
        )
    with snapshot.connect(None) as db, pytest.raises(ValueError, match="Unexpected snapshot"):
        catalog.attach(db, file, "other-snapshot", True)
    with pytest.raises(ValueError, match="destination already exists"):
        catalog.create(file, store, m, True)


def test_no_fallback_to_other_snapshots(tmp_path):
    store = Mock()
    store.exists.return_value = False
    with snapshot.connect(None) as db:
        assert not catalog.open_latest(db, store, "missing")
        with pytest.raises(ValueError, match="No matching"):
            catalog.open_latest(db, store, "missing", True)
    assert catalog.catalog_path("a", False) != catalog.catalog_path("a", True)
    assert catalog.study_path("a") != catalog.study_path("b")
    assert not list(tmp_path.iterdir())


def test_source_integrity():
    part, data = encoded([row(1)])
    store = Mock()
    store.client.get_object.return_value = {"Body": io.BytesIO(b"wrong")}
    with pytest.raises(ValueError, match="Corrupt"):
        screen.read_part(store, part)
    for n, reason in ((0, "expected"), (2, "expected")):
        with snapshot.connect(None) as db, pytest.raises(ValueError, match=reason):
            screen.screen(db, [data], [part], n)
    with snapshot.connect(None) as db, pytest.raises(ValueError, match="Part row count"):
        screen.screen(db, [data], [part | {"rows": 42}], 1)


def test_private_cache_checks(tmp_path):
    store = storage.R2.__new__(storage.R2)
    store.bucket = "lab-example"
    c = store.client = Mock()
    file = tmp_path / "demo"
    file.write_bytes(b"test")
    path = catalog.study_path("example")
    with pytest.raises(ValueError, match="another snapshot"):
        store.preserve(file, path, "other")
    with pytest.raises(ValueError, match="Invalid artifact path"):
        store.preserve(file, "../wrong", "example")
    c.get_bucket_lifecycle_configuration.return_value = {
        "Rules": [{"Status": "Enabled", "Filter": {"Prefix": "pubmed/"}, "Expiration": {"Days": 1}}]
    }
    with pytest.raises(ValueError, match="expiration"):
        store.preserve(file, path, "example")
    c.put_object.assert_not_called()
    c.get_bucket_lifecycle_configuration.return_value = {"Rules": []}
    store.inventory = Mock(return_value={})
    md5 = hashlib.md5(b"test").hexdigest()
    c.head_object.return_value = {"ContentLength": 4, "ETag": md5}
    store.preserve(file, path, "example")
    assert c.put_object.call_args.kwargs["IfNoneMatch"] == "*"
    assert c.put_object.call_args.kwargs["Key"] == "pubmed/v1/" + path
    store.inventory.return_value = {"pubmed/v1/" + path: (4, md5)}
    store.preserve(file, path, "example")
    assert c.put_object.call_count == 1
    for code in (404, 403):
        c.head_object.side_effect = ClientError(
            {"ResponseMetadata": {"HTTPStatusCode": code}}, "HeadObject"
        )
        if code == 404:
            assert not store.exists(path)
        else:
            with pytest.raises(ClientError):
                store.exists(path)


def test_layout_measurement(tmp_path, monkeypatch):
    plan = "││    in: 1.5 MiB   ││  #HEAD: 4  ││   #GET: 12  ││"
    assert layouts.parse_stats(plan) == {"approx_bytes": 1572864, "HEAD": 4, "GET": 12}
    with pytest.raises(ValueError):
        layouts.parse_stats("no profile")
    monkeypatch.setattr(layouts, "ROWS", 4096)
    store = Mock()
    store.put_scratch.return_value = ("r2://bucket/abc", True)
    run = uuid4()
    with snapshot.connect(None) as db:
        db.execute("create temp table papers as select i as seq, i as pmid from range(1,4097) t(i)")
        records = layouts.make_files(db, store, "sample", run, tmp_path, 2, 2048)
    assert len(records) == 2 and sum(x["groups"] for x in records) == 2
    assert store.put_scratch.call_args.kwargs["run"] == run


def test_partitioned_citations_match_generated_pmid_history():
    import random

    rng = random.Random(5078)
    history = []
    live = {}
    for number in range(1, 13):
        batch = []
        for pmid in rng.sample(range(1, 101), 100 if number == 1 else 30):
            targets = rng.choices(range(1, 110), k=rng.randrange(12))
            item = row(
                pmid,
                targets,
                deleted=number > 1 and rng.randrange(5) == 0,
                year=rng.choice([1992, 2002, 2019, 2025]),
            )
            batch.append(item)
            if item["deleted"]:
                live.pop(pmid, None)
            else:
                live[pmid] = item
        history.append(encoded(batch, number))
    expected = {
        pmid: sum(
            1
            for other, record in live.items()
            if pmid != other and pmid in record["reference_pmids"]
        )
        for pmid, paper in live.items()
        if paper["year"] <= 2020
    }
    assert len(expected) > 25 and sum(expected.values()) > 100
    parts, chunks = zip(*reversed(history), strict=True)
    with snapshot.connect(None) as db:
        screen.screen(db, chunks, parts, len(live))
        assert {r[0]: r[1] for r in db.sql(screen.RESULT).fetchall()} == expected


def test_sparse_screen_distinguishes_no_links_from_no_studies():
    a, b = encoded([row(1, [1, 25]), row(2, [100])])
    with snapshot.connect(None) as db:
        screen.screen(db, [b], [a], 2)
        assert [x[1] for x in db.sql(screen.RESULT).fetchall()] == [0, 0]
    a, b = encoded([row(3, year=1980)])
    with snapshot.connect(None) as db, pytest.raises(ValueError, match="No eligible"):
        screen.screen(db, [b], [a], 1)


def test_cached_screen_does_not_read_the_corpus(monkeypatch):
    import sys

    from warehouse import __main__ as cli

    m = manifest([encoded([row(1)])[0]], 1)
    store = Mock()
    store.manifest.return_value = m
    store.exists.return_value = True
    store.base = "r2://lab-example/pubmed/v1/"
    monkeypatch.setattr(cli, "R2", lambda: store)
    monkeypatch.setattr(cli.screen, "build", Mock())
    monkeypatch.setattr(cli.catalog, "publish", Mock())
    monkeypatch.setattr(sys, "argv", ["warehouse", "screen"])
    cli.main()
    store.exists.assert_called_once_with(catalog.study_path(snapshot.name(m)))
    cli.screen.build.assert_not_called()
    store.preserve.assert_not_called()
    cli.catalog.publish.assert_called_once_with(store, m, True)


def test_review_queries_with_known_candidates():
    from pathlib import Path

    base = Path(__file__).resolve().parents[3] / "research/statistical-checks"
    with snapshot.connect(None) as db:
        db.execute("""create table studies as
            select 1234 as pmid, 2006 as year, 345 as citing_pmids, 'Coffee and mortality' title,
            'Residual confounding. We could not adjust for smoking.' abstract
            union all select 44, 2011, 99, 'Coffee and mortality', 'Residual confounding.'""")
        results = db.sql((base / "confounding.sql").read_text()).fetchall()
        assert [(r[0], r[1]) for r in results] == [
            ("Missing information", 1234),
            ("Residual confounding", 1234),
        ]
        assert db.sql((base / "shortlist.sql").read_text()).fetchall() == [
            (1234, 2006, 345, "Coffee and mortality")
        ]


def test_query_memory_is_configurable_without_changing_catalog_key(monkeypatch):
    monkeypatch.delenv("PUBMED_MEMORY_GIB", raising=False)
    key = catalog.catalog_path("demo", True)
    with snapshot.connect(None) as db:
        assert db.sql(
            "select current_setting('memory_limit'),current_setting('threads')"
        ).fetchall()[0] == ("12.0 GiB", 3)
    monkeypatch.setenv("PUBMED_MEMORY_GIB", "8")
    with snapshot.connect(None) as db:
        assert db.sql("select current_setting('memory_limit')").fetchall()[0] == ("8.0 GiB",)
        assert catalog.catalog_path("demo", True) == key
    monkeypatch.setenv("PUBMED_MEMORY_GIB", "0")
    with pytest.raises(ValueError, match="positive"):
        snapshot.connect(None)


def test_year_relative_rank_keeps_ties_and_uncited_papers():
    from pathlib import Path

    path = Path(__file__).resolve().parents[3] / "research/statistical-checks" / "citation_rank.sql"
    with snapshot.connect(None) as db:
        db.execute("""create table studies as select * from (values
            (1,2017,238), (2,2017,238), (3,2017,300), (4,2017,0), (5,2016,999)
        ) t(pmid,year,citing_pmids)""")
        db.execute("create table reported_intervals as select 1 as pmid, 'example' as signal")
        assert db.sql(path.read_text()).fetchall() == [(1, 2017, 238, 3, 4, 75.0)]


@pytest.mark.parametrize(
    "values,groups",
    [
        ([340, 100, 100, 99, 50, 0], [3, 3]),
        ([200], [1]),
        ([0, 0], [2]),
        ([100] * 32769 + [1] * 65537, [32768, 1, 65536, 1]),
    ],
)
def test_screen_layout_skips_ineligible_row_groups(tmp_path, values, groups):
    data = pa.table({"citing_pmids": pa.array(values, pa.uint32())})
    target = tmp_path / "studies.parquet"
    screen.write_studies(data, target)
    file = pq.ParquetFile(target)
    assert [file.metadata.row_group(i).num_rows for i in range(file.num_row_groups)] == groups
    assert file.read().equals(data)
    for i in range(file.num_row_groups):
        stats = file.metadata.row_group(i).column(0).statistics
        assert stats.min >= 100 or stats.max < 100


def test_unsorted_screen_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="Unsorted"):
        screen.write_studies(pa.table({"citing_pmids": [99, 50, 100, 110]}), tmp_path / "bad")
