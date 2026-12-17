import math
from pathlib import Path

import pytest
from warehouse import intervals
from warehouse.snapshot import connect


def pairs(db, text):
    db.execute("CREATE TABLE studies AS SELECT 42 AS pmid, ? AS abstract", [text])
    intervals.create(db)
    return db.sql("""SELECT estimate, ci_low, ci_high, p_op, p_value, signal
                     FROM reported_intervals ORDER BY estimate""").fetchall()


@pytest.mark.parametrize(
    "text,flag",
    [
        ("aOR], 1.04; 95% CI, 1.01-1.02", "outside interval"),
        ("Incidence rate ratio of 0.35 (95% confidence interval 0.51 to 0.93)", "outside interval"),
        ("hazard ratio: 1.20, 95% CI 1.5, 1.1", "limits reversed"),
        ("HR 1.20, 95% CI 0.95–1.50, p=.02", "check p-value"),
        ("HR 1.20, 95% CI 0.95–1.50, p<.05", "check p-value"),
        ("HR 1.20, 95% CI 1.01–1.50, P > 0.05", "check p-value"),
        ("HR 1.20, 95% CI 0.95–1.50, P ≤ .05", None),
        ("HR 1.20, 95% CI 0.95–1.50, P = .05", None),
        ("HR 1.20, 95% CI 1.00–1.50, P = .02", None),
        ("OR 1.20; 95% CI: 1.01–1.42, P < .05", None),
        ("RR 1.0, 95% CI 1.03–1.06", None),
        ("OR 1.15, 95% CI 1.09–1.14", None),
        ("OR 1.01 (95% CI: 1.001-1.007)", None),
        ("adjusted relative risk 0.66 [95% CI: .38 to .94]", None),
    ],
)
def test_rounding_and_thresholds(text, flag):
    with connect(None) as db:
        (row,) = pairs(db, text)
        assert row[-1] == flag


def test_corresponding_results_only():
    text = """OR 1.32 (95% CI: 1.04–1.55). HR 3.65, 95% CI 1.23 to 4.23.
    Adjusted hazard ratio 2.32, 95% confidence interval 2.42−3.15, p=.02.
    aOR 1.4 (95 % CI 1.10—1.60), P≥.07. Group A or 2.5 (95% CI 0.20–2.1).
    RR 1.5 in people with an odds ratio of 2.12 (90% CI 0.42-1.21).
    OR 0.06, 95% CI 0.01-0. 36. HR 0.06, 95% CI .01-0 38.
    RR 0.80 and 1.05 (95% CI, 1.01-1.06)."""
    with connect(None) as db:
        assert pairs(db, text) == [
            (1.32, 1.04, 1.55, None, None, None),
            (1.4, 1.10, 1.60, "≥", 0.07, "check p-value"),
            (2.32, 2.42, 3.15, "=", 0.02, "outside interval"),
            (3.65, 1.23, 4.23, None, None, None),
        ]


@pytest.mark.parametrize(
    "p",
    ["=0.077 x 10(-8)", "= 3.9 × 10⁻⁴", "= 001", "= .8 for interaction", "= .8 for trend"],
)
def test_skip_ambiguous_p_values(p):
    with connect(None) as db:
        (row,) = pairs(db, "OR 1.50 (95% CI 1.23–1.87), P" + p)
        assert row[3:] == (None, None, None)


def test_directional_wald_crosscheck():
    assert math.isclose(intervals.wald_p(0.65, 0.45, 0.94), 0.02188, abs_tol=0.00001)
    assert math.isclose(intervals.wald_p(2.464, 0.755, 8.044), 0.13515, abs_tol=0.00001)
    assert round(intervals.wald_p(2.464, 1.279, 4.747), 3) == 0.007


def test_review_queries_are_executable():
    with connect(None) as db:
        db.execute("""CREATE TABLE studies AS
            SELECT 42 AS pmid, 120 AS citing_pmids, 2019 AS year, 'Example' AS title,
                   'OR 1.50, 95% CI 1.23-1.87, P = .82' AS abstract""")
        intervals.create(db)
        for name in ("intervals", "interval_counts"):
            sql = (
                Path(__file__).resolve().parents[3] / "research/statistical-checks" / f"{name}.sql"
            ).read_text()
            assert db.sql(sql).fetchall()


def test_ratio_scale_requires_multiple_distinct_precise_pairs():
    texts = [
        # Two coefficients reported on the log scale, with rounded ratio endpoints.
        (101, "OR 1.549 (95% CI 1.397-15.856), OR 1.642 (95% CI 1.689-15.786)"),
        # Same result twice does not supply independent matches.
        (102, "RR 0.837, 95% CI 1.306-4.087. RR 0.837, 95% CI 1.306-4.087."),
        # Insufficient precision and a conventional odds ratio.
        (103, "OR 1.54, 95% CI 1.397-15.856. OR 5.164, 95% CI 1.689-15.786."),
        # A match that needs allowance for rounding in the printed limits.
        (104, "OR 1.541, 95% CI 2.617 to 8.340. OR 0.837, 95% CI 1.306-4.087."),
    ]
    with connect(None) as db:
        db.execute("CREATE TABLE studies(pmid BIGINT, abstract VARCHAR, citing_pmids INT)")
        db.executemany("INSERT INTO studies VALUES (?, ?, 100)", texts)
        intervals.create(db)
        sql = (
            Path(__file__).resolve().parents[3] / "research/statistical-checks" / "ratio_scale.sql"
        ).read_text()
        hits = db.sql(sql).fetchall()
        assert [(r[0], r[2]) for r in hits] == [
            (101, 1.549),
            (101, 1.642),
            (104, 0.837),
            (104, 1.541),
        ]
