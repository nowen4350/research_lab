import ResearchLab.Economics.Capital

namespace Studies.Trade

open ResearchLab.Capital

/-- Grant much more than export data normally reveal. Even if committed
    compatible units are observed exactly, absent a limit on total capacity
    every integer gain from zero through the common funding increase fits.
    Subtraction is on Nat. The unused units are available to the new line. -/
theorem gain_range (committed old new g : Nat) :
    (∃ installed, committed ≤ installed ∧ gain old new (installed - committed) = g) ↔
    g ≤ new - old := by
  unfold gain
  constructor
  · rintro ⟨installed, paid, eq⟩
    omega
  · intro hg
    exact ⟨committed + old + g, by omega, by omega⟩

/-- An inventory ceiling can shrink the range. If it already contradicts
    the commitments the model is infeasible, even for zero gain. -/
theorem bounded_gain (committed ceiling old new g : Nat) :
    (∃ installed, committed ≤ installed ∧ installed ≤ ceiling ∧
        gain old new (installed - committed) = g) ↔
    committed ≤ ceiling ∧ g ≤ min (new - old) (ceiling - committed - old) := by
  unfold gain
  constructor
  · rintro ⟨installed, paid, bound, eq⟩
    omega
  · intro h
    by_cases zero : g = 0
    · exact ⟨committed, by omega, by omega, by omega⟩
    · exact ⟨committed + old + g, by omega, by omega, by omega⟩

/-- The same commitments permit either strict ranking when one more unit
    becomes affordable. The unobserved inventories may differ by economy. -/
theorem either_ranking (x y old new : Nat) (h : old < new) :
    ∀ u v : Nat, u + v = 1 →
      ∃ i j, x ≤ i ∧ y ≤ j ∧ gain old new (i - x) = u ∧ gain old new (j - y) = v := by
  intro u v sum
  obtain ⟨i, hi, hx⟩ := (gain_range x old new u).mpr (by omega)
  obtain ⟨j, hj, hy⟩ := (gain_range y old new v).mpr (by omega)
  exact ⟨i, j, hi, hj, hx, hy⟩

end Studies.Trade
