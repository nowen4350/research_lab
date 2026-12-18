import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import summary_tables as tables
from warehouse import literature, native
from warehouse.snapshot import connect

RESEARCH = Path(__file__).resolve().parents[3] / "research"


def test_published_counts_reconcile_across_studies():
    data = tables.reference()
    assert "8 tables and 41 rows" in tables.verify(data)
    cca, checks = data[tables.CCA], data[tables.CHECKS]
    assert cca["snapshot"] == checks["snapshot"]
    assert cca["topic_recipe_sha256"] == hashlib.sha256(literature.RECIPE.read_bytes()).hexdigest()
    timeline = cca["timeline"]
    direct = cca["cca_methods"][0]
    for name in ("abstracts", "ci_or_p", "bayesian_terms", "both"):
        assert direct[name] == sum(row[name] for row in timeline if row["scope"] == "direct")
    assert direct["abstracts"] == cca["method_counts"][3]["abstracts"]
    reports = cca["reported_percentages"]
    assert sum(r["abstracts"] for r in reports if r["period"] == "1990-2025") == sum(
        r["abstracts"] for r in timeline
    )
    assert all(
        r["abstracts"] >= r["with_ratio"] >= r["papers_to_check"]
        and r["ratios"] >= r["outside_rounding"] >= r["at_least_five_points"]
        for r in reports
    )
    for row in cca["method_counts"]:
        assert (
            row["abstracts"]
            == row["ci_or_p"] + row["bayesian_terms"] - row["both"] + row["neither"]
        )
    for row in cca["scope_sensitivity"]:
        assert row["apc_terms"] + row["other_abstracts"] == row["abstracts"]
        assert row["both"] + row["other_bayesian_terms"] == row["bayesian_terms"]
    selected = sum(r["both"] for r in cca["scope_sensitivity"] if r["period"] == "2025")
    graph = json.loads((RESEARCH.parent / "frontier/graphs/cca.source.json").read_bytes())
    assert selected == sum(e["relation"] == "uses_data" for e in graph["links"]) == 11
    total, high = checks["interval_counts"]
    assert total["screened"] == cca["method_counts"][2]["abstracts"]
    bins = checks["flags_by_citations"]
    assert sum(row["checkable"] for row in bins) == total["with_pair"]
    assert sum(row["flagged"] for row in bins) == total["flagged_papers"]
    assert high["flagged_papers"] == bins[-1]["flagged"]
    (shared,) = checks["flags_standardized"]
    assert shared["high_papers"] == high["with_pair"]
    assert shared["high_papers"] + shared["lower_papers"] == total["with_pair"]
    for row in (total, high):
        assert row["flags"] == row["outside_ci"] + row["reversed_ci"] + row["check_p"]


def test_printed_fractions_preserve_precision_and_require_a_denominator():
    with connect(None) as db:
        db.execute("""
            CREATE TABLE articles AS SELECT * FROM (VALUES
                (1, 2019, 'direct', 'Ratios 1/8 (12%), 1/8 (13%), 1/8 (12.0%) and 2/3 (66.7%).'),
                (2, 2020, 'direct', 'Unrelated 1,000/1001 (5%), 1/0 (1%), 3/2 (20%), 0.3/5 (5%).'),
                (3, 2026, 'broader', '3/4 patients (50%), 5 / 10 assessments (30.0 %)'),
                (4, 2026, 'broader', 'Risk group 0/1 (63.4%)'),
                (5, 2026, 'broader', 'Five of nine (55%)'),
                (6, 1985, 'direct', '1/2 (100%)'),
                (7, 2023, 'direct', NULL)
            ) AS t(pmid, year, scope, abstract)
        """)
        query = tables.queries()[tables.CCA]["reported_percentages"]
        assert db.sql(query).fetchall() == [
            ("1990-2025", "direct", 2, 1, 4, 1, 1, 0),
            ("2026", "broader", 3, 2, 3, 3, 2, 3),
        ]


def test_age_period_cohort_language_is_a_filter_not_a_data_link():
    with connect(None) as db:
        db.execute("""
            CREATE TABLE articles AS SELECT * FROM (VALUES
                (1, 2025, 'direct', 'Age–period–cohort', 'Bayesian model', true, false),
                (2, 2025, 'broader', 'A study', 'BAPC, credible interval', false, true),
                (3, 2025, 'direct', 'A study', 'Cohort', true, false),
                (4, 2026, 'direct', 'BAPC', 'Bayesian model', true, false),
                (5, 2025, 'direct', 'BAPC', NULL, true, false),
                (6, 2025, 'direct', 'BAPC', 'A study', false, false),
                (7, 2025, 'direct', 'Other', 'noBAPC', true, false)
            ) AS t(pmid,year,scope,title,abstract,bayes,posterior_term)
        """)
        folder = RESEARCH / "cholangiocarcinoma"
        assert db.sql((folder / "source_reports.sql").read_text()).fetchall() == [
            (1, "direct"),
            (2, "broader"),
        ]
        assert db.sql((folder / "scope_sensitivity.sql").read_text()).fetchall() == [
            ("2025", "broader", 1, 1, 1, 1, 0, 0),
            ("2025", "direct", 4, 3, 2, 1, 2, 2),
        ]


@pytest.fixture
def papers(tmp_path):
    root = tmp_path / "reader's local files"
    path = native.path(root, "full")
    path.parent.mkdir(parents=True)
    with connect(None, path) as db:
        db.execute("""
            CREATE TABLE articles AS
            SELECT *, 'J' AS journal, NULL::VARCHAR AS pmc, 'doi' AS doi,
                   ['Journal Article'] AS publication_types
            FROM (VALUES
                (1, 2000, 'Bile duct cancer', 'Bayesian model, 95% CI, P < .01'),
                (2, 2010, 'Biliary tract cancer', 'Posterior wall. Naïve Bayes classifier.'),
                (3, 2025, 'Klatskin tumour', 'A 95% credible interval. P = 0.2'),
                (4, 2026, 'Cholangiocarcinoma', NULL),
                (5, 1990, 'Unrelated', 'A frequentist confidence interval.'),
                (6, 1989, 'Not a tumor', 'Biliary colic'),
                (7, 2022, 'Biliary malignancies', 'Cholangiocarcinoma. Posterior probability'),
                (8, 2012, 'bile duct carcinoma', 'Bayesian information criterion. P = 15'),
                (9, 2023, 'Cholangio-carcinoma', 'A Bayes factor, 90 % CI, p≤0.01'),
                (10, 2000, 'Cholangitis', 'Gallbladder cancer'),
                (11, 2010, NULL, 'Carcinoma of the common bile duct. Non-Bayesian'),
                (12, 2020, 'Bayesian study', 'Biliary tract neoplasm in a registry.')
            ) AS v(pmid, year, title, abstract);
            CREATE TABLE snapshot AS SELECT 'test' AS id, 'source' AS credit;
            CREATE TABLE studies AS SELECT 1 AS pmid, 0 AS citing_pmids;
            CREATE TABLE reported_intervals AS
                SELECT * FROM (VALUES (1, 'outside interval'), (1, NULL)) AS p(pmid, signal);
        """)
    return root


def test_topic_is_standalone_and_preserves_coverage(papers):
    source = native.path(papers, "full")
    original = source.read_bytes()
    result = literature.build(papers)
    assert original == source.read_bytes() and os.stat(result).st_mode & 0o777 == 0o600
    with pytest.raises(FileExistsError):
        literature.build(papers)
    source.rename(source.with_suffix(".unavailable"))
    with native.open_local(papers, literature.TOPIC) as db:
        assert db.sql("SELECT id,recipe_sha256 FROM snapshot").fetchall() == [
            ("test", hashlib.sha256(literature.RECIPE.read_bytes()).hexdigest())
        ]
        assert db.sql("SELECT pmid, scope FROM articles ORDER BY pmid").fetchall() == [
            (1, "direct"),
            (2, "broader"),
            (3, "direct"),
            (4, "direct"),
            (7, "direct"),
            (8, "direct"),
            (9, "direct"),
            (11, "direct"),
            (12, "broader"),
        ]
        assert db.sql("""SELECT pmid, citing_pmids, pairs, flags FROM articles
                         WHERE pmid < 3 ORDER BY pmid""").fetchall() == [
            (1, 0, 2, 1),
            (2, None, None, None),
        ]
        assert db.sql("SELECT in_title FROM articles WHERE pmid=7").fetchall() == [("broader",)]
        assert db.sql("SELECT sum(papers) FROM methods").fetchall() == [(10,)]
        for marker, matches in [
            ("confidence", [1, 9]),
            ("p_value", [1, 3, 9]),
            ("bayes", [1, 9]),
            ("posterior_term", [3, 7]),
        ]:
            assert db.sql(f"SELECT pmid FROM articles WHERE {marker} ORDER BY pmid").fetchall() == [
                (pmid,) for pmid in matches
            ]
        counts = db.sql((RESEARCH / "cholangiocarcinoma/method_counts.sql").read_text()).fetchall()
        assert counts[0][1:] == (10, 4, 1, 4, 2, 3, 5)
        assert len(counts) == 7
        assert counts[-1][1] == 1
        topic = db.sql((RESEARCH / "cholangiocarcinoma/cca_methods.sql").read_text()).fetchall()
        assert [r[:3] for r in topic] == [("Title or abstract", 6, 3), ("Title only", 4, 3)]


def test_no_empty_build(papers):
    with connect(None, native.path(papers, "full")) as db:
        db.execute("DELETE FROM studies")
    with pytest.raises(ValueError, match="Empty"):
        literature.build(papers)
    assert not native.path(papers, literature.TOPIC).exists()


def test_fraction_mismatches_allow_both_rounding_directions():
    with connect(None) as db:
        db.execute("""
            CREATE TABLE articles AS
            SELECT 2020 AS year, 'direct' AS scope, * FROM (VALUES
                (1, '1/8 (12%) and 1/8 (13%). 2/3 (66.67%).'),
                (2, 'ECOG 0/1 (45%). X2/12 (89%). 52/11 (12%). 1,222/300 (81%).'),
                (3, '1 / 23 (43 %) and 85/480 (18.4%) and 36/37 (97.3%).'),
                (4, '0/90 (0%). 8/30 (26.67%). 4/7 (57.1%).'),
                (5, '36/48 (97.3%) and 14/192 (63.6%).')
            ) t(pmid, abstract)
        """)
        rows = db.sql((RESEARCH / "cholangiocarcinoma/cca_fractions.sql").read_text()).fetchall()
        assert [(r[0], r[3], r[4], r[6]) for r in rows] == [
            (5, 14, 192, 7.2917),
            (3, 1, 23, 4.3478),
            (5, 36, 48, 75.0),
            (3, 85, 480, 17.7083),
        ]


def test_citation_counts_use_papers_and_standardize_shared_strata():
    with connect(None) as db:
        db.execute("""
            CREATE TABLE studies AS SELECT * FROM (VALUES
                (1, 2000, 0), (2, 2004, 100), (3, 2003, 99), (4, 2010, 1), (5, 2000, 10)
            ) t(pmid, year, citing_pmids);
            CREATE TABLE reported_intervals AS SELECT * FROM (VALUES
                (1, NULL, 'outside interval'), (1, NULL, 'limits reversed'),
                (2, NULL, NULL), (2, NULL, NULL), (3, NULL, NULL), (3, NULL, NULL),
                (4, 0.03, 'check p-value')
            ) t(pmid, p_value, signal)
        """)
        counts = db.sql(
            (RESEARCH / "statistical-checks/flags_by_citations.sql").read_text()
        ).fetchall()
        assert len(counts) == 5
        assert counts[0] == ("0", 1, 1, 0, 1, 100.0, 1, 0)
        assert counts[-1][:5] == ("100+", 1, 1, 0, 0)
        summary = db.sql(
            (RESEARCH / "statistical-checks/flags_standardized.sql").read_text()
        ).fetchall()
        assert summary == [(1, 1, 2, 0, 50, 50)]


def test_offline_reader(papers):
    literature.build(papers)
    base = [sys.executable, "-m", "warehouse", "--root", str(papers), "query", "--cca"]
    for query, succeeds in [
        ("SELECT count(*) AS topic_papers FROM articles", True),
        ("DELETE FROM articles", False),
        ("SELECT * FROM read_csv('missing.csv')", False),
        ("SELECT 1; SELECT 2", False),
    ]:
        result = subprocess.run(
            [*base, query],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert (result.returncode == 0) == succeeds, result.stderr
        if succeeds:
            assert (
                "topic_papers" in result.stdout and "Cholangiocarcinoma (offline)" in result.stderr
            )
