import ResearchLab.Economics.Serving
import Mathlib.Tactic.NormNum

namespace Studies.ResidentSessions

open ResearchLab.Serving

/-- Hold the reference at 200 active sessions. Counts are per machine
    and prices in cents per hour. At 10 tokens per second per session the
    stated 80-fold ratio requires a second, aggregate measurement. -/
theorem load (tokens : ℕ) :
    80 * 50 * 200 ≤ 200 * live 4000 tokens 10 ↔ 40000 ≤ tokens := by
  have hit : 4000 ≤ live 4000 tokens 10 ↔ 40000 ≤ tokens := by
    rw [← frontier (by decide), fits]
    omega
  omega

theorem residency :
    200 * 4000 = 80 * 50 * 200 ∧
    42 * 50 * 380 < 200 * 4000 ∧ 200 * 4000 < 43 * 50 * 380 := by
  decide

/-- One thousand repetitions of the quoted bundle. Units are millionths
    of a dollar. Even a free runner cannot get to the compounded headline
    with this build cost and this baseline. -/
theorem fixed_build (runner : ℝ) (h : 0 ≤ runner) :
    100000000 < 1670000 * charge 44000 runner 1000 := by
  by_contra! bad
  have := ResearchLab.Serving.floor 100000000 1670000 44000 (charge 44000 runner 1000)
    (by norm_num) (by unfold charge; linarith) bad
  norm_num at this

/-- A hundredfold reduction is feasible if and only if the average
    incremental cost stays within this residual budget. -/
theorem residual (runner : ℝ) :
    100 * charge 44000 runner 1000 ≤ 100000000 ↔ runner ≤ 956 := by
  unfold charge
  constructor <;> intro h <;> linarith

end Studies.ResidentSessions
