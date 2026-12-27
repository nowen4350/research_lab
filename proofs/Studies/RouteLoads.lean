import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Data.Real.Basic

/-! Necessary conditions given a measured cut and fixed total.
The private LP replay checks edge membership, feasibility and the
matching cut. The records here are integer inputs, not capacity facts. -/
namespace Studies.RouteLoads

def comparison : List (String × List Nat) := [
    ("forecastUS", [3013149, 1784815, 32, 728417, 2284732, 2127363, 43, 3, 953142, 33678, 1, 1, 61724, 366]),
    ("forecastCS", [3013149, 1872941, 15, 1072478, 1940671, 1940671, 15, 0, 1072478, 0, 2, 1, 75149, 64002]),
    ("CUS", [3505613, 1784815, 33, 1220881, 2284732, 2127363, 44, 3, 1445606, 33678, 1, 1, 61724, 366]),
    ("CCS", [3505613, 2365405, 15, 1072478, 2433135, 2433135, 15, 0, 1072478, 0, 2, 1, 75149, 64002]),
    ("UUS", [514617, 102, 21, 497443, 17174, 196, 22, 1, 514609, 94, 1, 1, 17166, 94]),
    ("UCS", [514617, 514617, 0, 0, 514617, 514617, 0, 0, 0, 0, 23, 17, 514617, 514617]),
    ("paidUS", [11589556, 3653081, 16, 72288, 11517268, 6248670, 59, 17, 10432002, 2545558, 43, 17, 10359714, 2545558]),
    ("paidCS", [11589556, 9143920, 8, 9957, 11579599, 11579599, 8, 0, 9957, 0, 57, 58, 11578767, 9143088]),
    ("poolUS", [4020230, 1784917, 54, 1718324, 2301906, 2127559, 66, 4, 1960215, 33772, 1, 1, 17166, 94]),
    ("poolCS", [4020230, 2880022, 15, 1072478, 2947752, 2947752, 15, 0, 1072478, 0, 1, 1, 24621, 22902])]

def ceilings : List (String × List Nat) := [
    ("limitedUS", [11589556, 3653081, 10430601, 10285345, 10285345, 5580864]),
    ("openUS", [11589556, 3653081, 10430601, 11517268, 11517268, 6248670, 36429, 10430504, 10430759, 6777520]),
    ("limitedCS", [11589556, 9143920, 10430601, 10515423, 10515423, 10515423, 11408, 10430321, 10431235, 1286681]),
    ("openCS", [11589556, 9143920, 10430601, 11579599, 11579599, 11579599, 11408, 10430321, 10431235, 1286681])]

/-- Outside demand can be served at most once. Even if fully
served, the rest must fit behind this one set of suppliers. -/
theorem cut {n inside base gain delivered a b : ℝ}
    (split : delivered = a+b) (ext : a ≤ n-inside) (shared : b ≤ gain*base) :
    delivered ≤ n-inside+gain*base := by linarith

theorem first :
    2 * (3013149-1784815 : ℕ) ≤ 3013149 ∧
    728417 * 65 < 32 * 3013149 ∧ 3 * 2284732 ≤ 4 * 2127363 ∧
    3013149-953142+2*33678 = 2127363 := by decide

theorem minimum {gain a b : ℝ}
    (ext : a ≤ 11589556-10432002) (shared : b ≤ gain*2545558)
    (goal : 10430601 ≤ a+b) : 9273047/2545558 ≤ gain := by
  have h := cut rfl ext shared
  linarith

/-- There are two multipliers. Doubling equipment is insufficient
even when throughput per unit can also rise by eighty percent. -/
theorem faster {a b v : ℝ}
    (ext : a ≤ 11589556-10432002) (shared : b ≤ (2*v)*2545558)
    (speed : v ≤ 9/5) : a+b < 10430601 := by linarith

theorem adjacent :
    (11589556*9 : ℕ) ≤ 10430601*10 ∧ 10430600*10 < 11589556*9 ∧
    10430504 < 10430601 ∧ 10430601 ≤ 10430759 ∧
    10430321 < 10430601 ∧ 10430601 ≤ 10431235 ∧
    10285345 + 145256 = 10430601 ∧
    11589556-10432002+2*2545558 = 6248670 := by decide

/-- Directing additional service to any eligible order changes the constraint.
The incumbent orders remain where they are. -/
theorem flexible (kept target extra eligible : ℕ) (enough : target ≤ eligible) :
    (∃ n : ℕ, n ≤ extra ∧ target ≤ kept+n ∧ n ≤ eligible-kept) ↔
      target-kept ≤ extra := by
  constructor
  · rintro ⟨n,_,_,_⟩
    omega
  · exact fun h => ⟨target-kept, h, by omega, by omega⟩

theorem directed (n : ℕ) :
    (∃ k : ℕ, k ≤ n ∧ 10430601 ≤ 3653081+k ∧ k ≤ 11517268-3653081) ↔
      6777520 ≤ n :=
  flexible _ _ _ _ (by decide)

end Studies.RouteLoads
