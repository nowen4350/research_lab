"""Check review decisions with invented inputs and independent enumerations."""

import json
from dataclasses import replace
from decimal import Decimal as D
from itertools import combinations, product
from math import comb
from random import Random
from statistics import fmean

import duckdb
import pytest
from capacity import MIX, A, B, Stream, comparison, plan
from cxr_replay import Pair, hindsight, independent_votes, read_pairs, score, stability
from reader_units import fit, validate
from selection import HERE, First, choices, first_reads
from workload import ceiling, combined, finish, timed, votes


def example(i, human, ai, again, target, seconds=1, reader="a"):
    first = First(reader, i, False, D(str(human)), D(str(ai)))
    return Pair(first, again, seconds, target, target >= 0.5)


def test_disagreement_and_uncertainty_choose_different_films_for_each_reader():
    block = [
        First(r, f, True, D(h), D(ai))
        for r in ("a", "b")
        for f, h, ai in [(1, ".9", ".1"), (2, ".49", ".42"), (3, ".03", ".2")]
    ]
    assert choices(list(reversed(block)), 1) == {
        "gap": {("a", 1), ("b", 1)},
        "uncertainty": {("a", 2), ("b", 2)},
    }
    assert choices(block, 0) == {"gap": set(), "uncertainty": set()}
    with pytest.raises(ValueError):
        choices([], 0)
    with pytest.raises(ValueError):
        choices(block + block[:1], 1)
    with pytest.raises(ValueError):
        choices([replace(block[0], ai=D("1.5"))], 1)
    with pytest.raises(ValueError):
        choices(block, 4)


def test_exact_ties_and_enumerated_uniform_and_hindsight():
    pairs = [
        example(1, 0.4, 0.3, 0.9, 1, 5),
        example(2, 0.6, 0.7, 1, 0, 7),
        example(3, 0.4, 0.3, 0.4, 0.25, 4),
    ]
    rows = [p.first for p in pairs]
    assert choices(rows, 1) == choices(rows[::-1], 1)
    sets = [{p.first.key} for p in pairs]
    scores = [score(pairs, keys) for keys in sets]
    uniform = score(pairs, set(), chance=1 / 3)
    for k, v in uniform.items():
        assert v == pytest.approx(fmean(row[k] for row in scores))
    assert scores[0]["corrections"] == 1
    assert scores[1]["reversals"] == 0
    assert hindsight(pairs, 3) == {("a", 1)}
    assert stability({p.first.key: 2.5 for p in pairs}, repetitions=100) == [2.5, 2.5]
    assert votes(pairs, {"none": set()}, 0.5)["none"] == {"false_negative": 1, "false_positive": 1}


def test_pair_alignment_and_coverage_fail_closed():
    p = example(1, 0.2, 0.3, 0.8, 1)
    with duckdb.connect(":memory:") as db:
        db.execute("""CREATE TABLE reads AS SELECT 'a' uid_clean, 1 patient_id, false with_ch,
            0.8::DOUBLE probability, 1 active_time, 1 gt_average_us, 1 gt_binary_simple_us,
            0.3::DOUBLE alg_pred, 3 design, true with_ai, '2_airspace_opacity' pathology,
            true visible, 51 "round" """)
        assert read_pairs(db, [p.first]) == [p]
        with pytest.raises(ValueError, match="Unexpected"):
            first_reads(db)
        with pytest.raises(ValueError, match="Mismatched"):
            read_pairs(db, [replace(p.first, history=True)])
        with pytest.raises(ValueError, match="Missing"):
            read_pairs(db, [p.first, replace(p.first, film=2)])
        db.execute("INSERT INTO reads SELECT * FROM reads")
        with pytest.raises(ValueError, match="Mismatched"):
            read_pairs(db, [p.first])


def test_distinct_opinions_arbitrate_only_on_conflict():
    p = example(1, 0.1, 0.1, 0.2, 1)
    q = replace(p, first=replace(p.first, film=2))
    result = independent_votes([p, q], {(1, False): [True, True, False], (2, False): [True]})
    assert result["eligible"] == result["excluded"] == 1
    assert result["third_reads"] == pytest.approx(2 / 3)
    assert result["shared_errors"] == pytest.approx(1 / 3)
    assert result["corrections"] == pytest.approx(1 / 3)
    assert result["false_negative"] == pytest.approx(2 / 3)
    assert result["reversals"] == 0
    with pytest.raises(ValueError, match="No films"):
        independent_votes([q], {(2, False): [True]})


def test_joint_result_and_ties():
    pairs = [
        example(1, 0.1, 0.2, 0.8, 0),
        example(2, 0.8, 0.7, 0.3, 0, reader="b"),
        example(3, 0.3, 0.7, 0.5, 0, reader="c"),
    ]
    out = combined(pairs)
    assert out["squared"] == {"worse_than_both": 1, "better_than_both": 1, "between": 1}
    assert out["binary"] == {"worse_than_both": 1, "better_than_both": 1, "tied_one_or_both": 1}


def test_clock_does_not_look_ahead_and_skip_a_slow_case():
    pairs = [example(1, 0.8, 0.1, 0.1, 0, 61), example(2, 0.4, 0.5, 0.2, 1, 5)]
    assert list(finish(pairs, 60)) == []
    assert list(finish(pairs, 61)) == pairs[:1]
    assert list(finish(pairs, 66)) == pairs
    out = timed(pairs, 1, shuffles=4)
    assert out["completed"].get("gap", 0) == 0
    assert out["completed"]["uncertainty"] == 1
    assert out["gain_per_1000"]["uncertainty"] < 0
    with pytest.raises(ValueError):
        ceiling([replace(pairs[0], seconds=3.2)], 10)


def test_hindsight_matches_all_subsets_on_small_batches():
    rng = Random(12)
    for n in range(1, 8):
        pairs = [
            example(i, rng.random(), rng.random(), rng.random(), rng.random(), rng.randint(1, 5))
            for i in range(n)
        ]
        subsets = [g for k in range(n + 1) for g in combinations(pairs, k)]
        for budget in range(9):
            assert ceiling(pairs, budget) == pytest.approx(
                max(sum(p.gain for p in g) for g in subsets if sum(p.seconds for p in g) <= budget)
            )
            chosen = hindsight(pairs, budget)
            assert sum(p.gain for p in pairs if p.first.key in chosen) == pytest.approx(
                max(sum(p.gain for p in g) for g in subsets if len(g) <= budget)
            )


def test_k_slots_truncate_the_binomial_number_of_referrals():
    for stream, n, k in product((A, B, MIX, Stream(3, 2, 1)), range(9), range(6)):
        q = stream.referred / stream.flags
        expected = sum(min(k, j) * comb(n, j) * q**j * (1 - q) ** (n - j) for j in range(n + 1))
        assert plan(n, k, {"one": stream})[1] == pytest.approx(
            expected * stream.confirmed / stream.referred
        )
    assert plan(3, 1, {"a": A, "b": B}, cost=1) == ("stop", 0)
    with pytest.raises(ValueError):
        Stream(3, 4, 0)
    with pytest.raises(ValueError):
        plan(0, 0, {})


def test_optimal_queue_matches_exhaustive_finite_trees():
    streams = {"a": Stream(4, 1, 1), "b": Stream(3, 3, 2)}

    def tree(n, k, cost):
        if n == 0 or k == 0:
            return 0.0
        # Enumerate equiprobable outcomes separately, including rejected referrals.
        candidates = [0.0]
        for s in streams.values():
            candidates.append(
                fmean(
                    (i < s.confirmed) + tree(n - 1, k - int(i < s.referred), cost)
                    for i in range(s.flags)
                )
                - cost
            )
        return max(candidates)

    for n, k, cost in product(range(5), range(4), (0, 0.2, 0.5)):
        assert plan(n, k, streams, cost=cost)[1] == pytest.approx(tree(n, k, cost))


def test_reported_switch_and_sensitivity():
    out = comparison()
    assert out == json.loads((HERE / "capacity.json").read_text())
    assert out["6"]["first"] == "A"
    assert out["7"]["first"] == "B"
    assert out["6"]["first_with_one_less_A_confirmation"] == "B"
    for row in out.values():
        assert row["optimal"] >= max(row["A"], row["B"], row["mix"])


def test_published_aggregates_reconcile():
    saved = json.loads((HERE / "results.json").read_text())
    assert saved["pairs"] == 1750
    policies = saved["policies"]
    for row in policies.values():
        errors = row["false_negative"] + row["false_positive"]
        assert errors == pytest.approx(314 + row["reversals"] - row["corrections"])
    assert policies["gap"]["second_reads"] == policies["uniform"]["second_reads"] == 350
    assert saved["gap_minus_uniform_gain"]["stability_95"][0] > 0
    checks = json.loads((HERE / "checks.json").read_text())
    for counts in checks["second_vs_first_and_ai"].values():
        assert sum(counts.values()) == saved["readers"]
    for clock in checks["minutes_per_reader"].values():
        assert max(clock["gain_per_1000"].values()) == clock["gain_per_1000"]["hindsight"]


def test_four_session_ids_per_reader_are_linked_and_checked():
    rows = []
    for arm, n, k in ((1, 159, 1), (2, 33, 4), (3, 35, 1)):
        for i, j in product(range(n), range(k)):
            counts = (500, 250, 50) if arm == 3 else (300, 150, 60)
            rows.append((arm, f"person-{arm}-{i}", f"session-{arm}-{i}-{j}", j, *counts))
    expected = json.loads((HERE / "units.json").read_text())["designs"]
    assert validate(rows) == expected
    with pytest.raises(ValueError, match="map"):
        validate(rows + rows[:1])
    with pytest.raises(ValueError, match="Missing session"):
        validate(rows[:159] + rows[160:])


def test_cluster_variance_with_balanced_orthogonal_predictors():
    # Three readers have distinct intercepts and slopes, each repeated in two sessions.
    with duckdb.connect(":memory:") as db:
        db.execute("""
            CREATE TABLE panel AS
            SELECT r AS reader, (r,j) AS session_id, a AS offered, d AS difficulty,
                   10*r + a*r - 2*d AS loss
            FROM range(1,4) x(r), range(2) y(j), range(2) t(a), range(2) h(d)
        """)
        nr, b, s = fit(db, "reader", "reader")
        ns, b2, s2 = fit(db, "session_id", "session_id")
        # Each reader contributes -2, 0 or 2 to the residualized score,
        # with six units of total treatment variation and 24 observations.
        assert nr == 3 and ns == 6 and b == b2 == 2
        assert s * s == pytest.approx((8 / 36) * (3 / 2) * (23 / 21))
        assert s2 * s2 == pytest.approx((4 / 36) * (6 / 5) * (23 / 21))
        with pytest.raises(ValueError):
            fit(db, "unknown", "session_id")
