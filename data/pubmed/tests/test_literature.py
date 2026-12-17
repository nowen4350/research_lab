import hashlib
import os
import subprocess
import sys
from pathlib import Path

import pytest
from warehouse import literature, native
from warehouse.snapshot import connect

RESEARCH = Path(__file__).resolve().parents[3] / "research"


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
