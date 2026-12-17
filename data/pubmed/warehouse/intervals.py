"""Extract adjacent ratio estimates and labelled 95% intervals for manual review."""

import math
from pathlib import Path

import duckdb
import pyarrow as pa

from .acquire import hash_file
from .snapshot import digest, sql_string

# Keep uppercase OR distinct from the conjunction. Never skip narrative or
# other coefficients to pair a result with its interval or a p-value.
MEASURE = (
    r"(?-i:(?:a|A|adj\.?\s*)?(?:OR|HR|RR|IRR))|"
    r"(?:odds|hazard|risk|rate|incidence rate|prevalence) ratio|relative risk"
)
NUMBER = r"(?:[0-9]{1,5}(?:\.[0-9]{1,8})?|\.[0-9]{1,8})"
PATTERN = (
    rf"(?i)\b(({MEASURE})\b[):,;=\]\s]*(?:(?:of|was|is)\s+)?({NUMBER})"
    r"[\s,;:(\[]+95\s*%\s*[\[(]?\s*(?:CI|confidence interval)s?\b"
    rf"[\s:\]\[(),;=]+({NUMBER})\s*(?:-|–|—|−|‑|to|,)\s*({NUMBER})\b"
    rf"(?:[\s,;:)\]]+p\s*(=|<|>|≤|≥)\s*({NUMBER})\b)?)"
    # Reject split decimals, mantissas without exponents and labelled tests.
    r"(\.\s*\d+|\s+\d+|\s*[x×*]\s*10|\s*%|\s+(?:for|interaction|trend|heterogeneity)\b)?"
)


def half_unit(column):
    """Uncertainty from rounding to the last shown decimal place."""
    return f"0.5 * pow(10, -length(split_part({column}, '.', 2)))"


def extract():
    return f"""
        WITH parsed AS (
            SELECT pmid, unnest(regexp_extract_all(
                regexp_replace(abstract, '\\p{{Zs}}', ' ', 'g'), {sql_string(PATTERN)},
                ['fragment', 'measure', 'point', 'lo', 'hi', 'op', 'p', 'tail']
            )) AS x FROM studies
        ), numbers AS (
            SELECT pmid, x.fragment, x.measure, x.point::DOUBLE AS estimate,
                   x.lo::DOUBLE AS ci_low, x.hi::DOUBLE AS ci_high,
                   CASE WHEN coalesce(x.tail, '') = '' AND NOT regexp_full_match(x.p, '0[0-9]+')
                        AND try_cast(x.p AS DOUBLE) BETWEEN 0 AND 1
                        THEN nullif(x.op, '') END AS p_op,
                   CASE WHEN p_op IS NOT NULL THEN x.p::DOUBLE END AS p_value,
                   {half_unit("x.point")} AS d, {half_unit("x.lo")} AS dl,
                   {half_unit("x.hi")} AS dh, {half_unit("x.p")} AS dp
            FROM parsed
            WHERE x.p <> '' OR coalesce(x.tail, '') = ''
        ), checked AS (
            SELECT * EXCLUDE (d, dl, dh, dp),
                CASE
                    WHEN ci_low - dl > ci_high + dh + 1e-10 THEN 'limits reversed'
                    WHEN estimate + d + 1e-10 < ci_low - dl
                      OR estimate - d > ci_high + dh + 1e-10
                        THEN 'outside interval'
                    WHEN ci_low < estimate AND estimate < ci_high AND (
                        (ci_low + dl < 1 AND ci_high - dh > 1 AND (
                            (p_op = '=' AND p_value + dp < .05)
                            OR (p_op = '<' AND p_value <= .05)
                            OR (p_op = '≤' AND p_value < .05)))
                        OR ((ci_low - dl > 1 OR ci_high + dh < 1) AND (
                            (p_op = '=' AND p_value - dp > .05)
                            OR (p_op = '>' AND p_value >= .05)
                            OR (p_op = '≥' AND p_value > .05)))
                    ) THEN 'check p-value'
                END AS signal
            FROM numbers WHERE least(estimate, ci_low, ci_high) > 0
        )
        SELECT * FROM checked"""


def wald_p(estimate: float, low: float, high: float) -> float:
    """Two-sided approximation only if the CI uses the same log-Wald test."""
    se = (math.log(high) - math.log(low)) / 3.92
    return math.erfc(abs(math.log(estimate)) / (se * math.sqrt(2)))


def create(db):
    db.execute("CREATE TEMP TABLE pairs AS " + extract())
    # Calculate only flagged triples, once each. The stored table has no
    # dependency on a Python function when opened from other DuckDB clients.
    rows = db.sql("""SELECT DISTINCT estimate, ci_low, ci_high FROM pairs
                    WHERE signal = 'check p-value'""").fetchall()
    columns = ["estimate", "ci_low", "ci_high", "approx_wald_p"]
    data = [(*row, wald_p(*row)) for row in rows]
    table = pa.table(
        {
            field: pa.array([row[i] for row in data], type=pa.float64())
            for i, field in enumerate(columns)
        }
    )
    db.register("approximations", table)
    db.execute("""CREATE OR REPLACE TABLE reported_intervals AS
        SELECT p.*, a.approx_wald_p FROM pairs p LEFT JOIN approximations a
        ON p.signal = 'check p-value' AND (p.estimate, p.ci_low, p.ci_high)
           = (a.estimate, a.ci_low, a.ci_high)""")
    db.unregister("approximations")
    db.execute("DROP TABLE pairs")
    return db.sql("SELECT count(*) FROM reported_intervals").fetchall()[0][0]


def materialize(db):
    """Keep one derived table, identified by its snapshot and extraction code."""
    key, studies = db.sql("SELECT id, study_recipe FROM snapshot").fetchall()[0]
    recipe = digest([key, studies, hash_file(Path(__file__)), duckdb.__version__])
    tables = {r[0] for r in db.sql("SHOW TABLES").fetchall()}
    if {"reported_intervals", "interval_cache"} <= tables:
        row = db.sql("""SELECT recipe, pairs, (SELECT count(*) FROM reported_intervals)
                        FROM interval_cache""").fetchall()
        if len(row) == 1 and row[0][0] == recipe and row[0][1] == row[0][2]:
            print(f"Reusing {row[0][1]} pairs from {key}, no writes")
            return
    db.begin()
    count = create(db)
    db.execute(
        """CREATE OR REPLACE TABLE interval_cache AS
           SELECT ? AS snapshot_id, ? AS recipe, ?::BIGINT AS pairs""",
        [key, recipe, count],
    )
    db.commit()
    print(f"Materialized {count} pairs from {key}")
