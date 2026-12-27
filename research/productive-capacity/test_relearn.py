"""Check transfer decisions, finite sampling, input integrity and the break-even boundary."""

import subprocess
from fractions import Fraction
from itertools import combinations, product

import pytest
import relearn
from relearn import LEDGER, SAVED, compare, openings, results, selection, walking

from data.evidence import read


def test_all_reported_openings_and_replay():
    docs = read(LEDGER)["documents"]
    data = openings(docs["watch.pdf"])
    assert [row[2] // 2 for row in data["door"].values()] == [31, 20, 32, 33, 40]
    assert [row[2] // 2 for row in data["drawer"].values()] == [30, 22, 35, 32, 42]
    saved = read(SAVED)
    assert saved == results(docs)
    assert saved["physical_trials"] == 500
    assert saved["door"]["loss_pp"]["impedance"] == [12, 11, 40]
    assert saved["drawer"]["loss_pp"]["impedance"] == [7, 6, 40]
    for name, gap in (("door", 22), ("drawer", 16)):
        task = saved[name]
        assert task["sim_pick"] == task["physical_pick"] == "full"
        assert task["sim_repair"] == "distillation"
        assert task["physical_repair"] == "impedance"
        assert task["regret_pp"] == gap
        assert task["gain_pp_by_total_donor_trials"]["200"] == 40
        assert task["pilot20"]["tie_orders"] == 24
        lower, upper = task["pilot20"]["gain_range_pp"]
        assert task["uniform_gain_pp"] < lower
        assert lower < task["gain_pp_by_total_donor_trials"]["20"] < upper


def test_one_donor_trial_per_arm_and_all_ties_to_simulation():
    # Pick the first failure. If nobody fails, the first arm wins the tie.
    counts = [30, 22, 35, 32]
    assert selection(counts, 50, 0) == [1, 0, 0, 0]
    win = selection(counts, 50, 1)
    assert win[1] == Fraction(30 * 28, 50**2)
    assert win[2] == Fraction(30 * 22 * 15, 50**3)
    assert win[3] == Fraction(30 * 22 * 35 * 18, 50**4)
    assert win[0] == Fraction(20, 50) + Fraction(30 * 22 * 35 * 32, 50**4)


def test_simulator_tolerance_is_sharp_at_opposite_errors():
    tasks = openings(read(LEDGER)["documents"]["watch.pdf"])
    for job, rows in tasks.items():
        limits = read(SAVED)[job]["strict_error_limit_pp"]
        assert limits == {"deploy": 7, "repair": 11 if job == "door" else 8}
        for decision, limit in limits.items():
            # Deployment maximizes success. The most costly omission minimizes it.
            scores = (
                [r[2] for r in rows.values()]
                if decision == "deploy"
                else [-r[2] for name, r in rows.items() if name != "full"]
            )
            winner = scores.index(max(scores))
            for e in (limit - 0.01, limit, limit + 0.01):
                margins = []
                for errors in product((-e, e), repeat=len(scores)):
                    predicted = [v + d for v, d in zip(scores, errors, strict=True)]
                    first = predicted.pop(winner)
                    margins.append(first - max(predicted))
                assert min(margins) == pytest.approx(2 * (limit - e))


def test_hypergeometric_against_all_small_subsets():
    # Three arms with three individual outcomes each. Enumerate even the all-tied cases.
    for counts in product(range(4), repeat=3):
        for k in range(4):
            samples = [list(combinations([1] * c + [0] * (3 - c), k)) for c in counts]
            winners = [min(range(3), key=lambda i: sum(s[i])) for s in product(*samples)]
            expected = [Fraction(winners.count(i), len(winners)) for i in range(3)]
            assert selection(counts, 3, k) == expected


@pytest.mark.parametrize("counts,n,k", [([], 2, 1), ([3], 2, 1), ([1], 2, 3), ([0], 1, -1)])
def test_impossible_or_empty_pilot(counts, n, k):
    with pytest.raises(ValueError, match="population"):
        selection(counts, n, k)


def test_change_target_only_then_pilot_can_lose():
    data = openings(read(LEDGER)["documents"]["watch.pdf"])
    for target, donor, flips, first in (("door", "drawer", 12, 179), ("drawer", "door", 9, 315)):
        task = data[target].copy()
        before = compare(task, data[donor])
        pilot = before["pilot20"]
        assert pilot["first_profitable_volume_per_arm"] == first
        edge = pilot["gain_over_sim_pp"] / 100
        assert (first - 1) * edge <= 20 < first * edge
        assert pilot["recovered_successes_in_priority_arm"] == flips
        train, test, real = task["impedance"]
        task["impedance"] = (train, test, real + 2 * flips)
        after = compare(task, data[donor])
        assert after["sim_repair"] == before["sim_repair"]
        assert after["physical_repair"] == after["sim_repair"]
        assert after["pilot20"]["gain_over_sim_pp"] == pilot["gain_over_sim_after_recovery_pp"]
        assert after["pilot20"]["first_profitable_volume_per_arm"] is None
        assert pilot["gain_over_sim_after_recovery_pp"] < 0


def test_full_system_cycle_time_threshold():
    saved = read(SAVED)
    for job, next_best in (("drawer", 70), ("door", 66)):
        extra = saved[job]["extra_cycle_time_tie_pct"]
        full = saved[job]["full_pct"][2]
        assert full / (1 + (extra - 0.01) / 100) > next_best
        assert full / (1 + (extra + 0.01) / 100) < next_best


def test_no_credit_for_default_or_average_as_selected():
    doc = read(LEDGER)["documents"]["dreureka.pdf"]
    result = walking(doc)
    assert result["prompt_effect_cm_s_sim_real"] == [-13, 121]
    assert result["best_minus_average_cm_s"] == 17
    assert result["shift_gain_cm_s_and_cm"] == {
        "Socks": [35, 50],
        "Grass": [58, 142],
        "Sidewalk": [31, 50],
    }
    doc["figure5"]["Default"][0] = 166
    with pytest.raises(ValueError, match="legend"):
        walking(doc)


@pytest.mark.parametrize("old,new", [("0.62", "0.63"), ("0.77", "0.770"), ("50 experiments", "")])
def test_reject_wrong_granularity_or_missing_denominator(old, new):
    doc = read(LEDGER)["documents"]["watch.pdf"]
    for marker in doc["checks"]:
        marker["text"] = marker["text"].replace(old, new)
    with pytest.raises(ValueError):
        openings(doc)


def test_all_private_inputs_ignored_and_required(tmp_path):
    ledger = read(LEDGER)
    paths = [f".local/{ledger['directory']}/{name}" for name in ledger["documents"]]
    ignored = subprocess.check_output(
        ["git", "check-ignore", "--", *paths], cwd=LEDGER.parents[2], text=True
    )
    assert ignored.splitlines() == paths
    with pytest.raises(FileNotFoundError):
        relearn.check(tmp_path)
    first = tmp_path / ledger["directory"] / "watch.pdf"
    first.parent.mkdir(parents=True)
    first.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed input"):
        relearn.check(tmp_path)
