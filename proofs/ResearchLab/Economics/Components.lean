import Mathlib.Data.Nat.Basic

namespace ResearchLab.Economics

/-- For a fixed design with no substitutions, the component budgets admit n copies
exactly when every per-part quotient reaches n. The catalog can be a subset. -/
theorem component_limits {ι : Type*} (need available : ι → ℕ) (n : ℕ)
    (used : ∀ i, 0 < need i) :
    (∀ i, n * need i ≤ available i) ↔ (∀ i, n ≤ available i / need i) := by
  exact forall_congr' fun i => (Nat.le_div_iff_mul_le (used i)).symm

/-- A witness attaining the smallest quotient certifies an exact maximum. -/
theorem tight_component {ι : Type*} (need available : ι → ℕ) (part : ι)
    (used : ∀ i, 0 < need i)
    (tight : ∀ i, available part / need part ≤ available i / need i) (n : ℕ) :
    (∀ i, n * need i ≤ available i) ↔ n ≤ available part / need part := by
  rw [component_limits need available n used]
  exact ⟨fun h => h part, fun h i => Nat.le_trans h (tight i)⟩

end ResearchLab.Economics
