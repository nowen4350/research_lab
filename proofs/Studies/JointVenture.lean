import ResearchLab.Economics.Bilateral
import ResearchLab.Economics.Geography
import Mathlib.Tactic.NormNum

namespace Studies.JointVenture

open ResearchLab.Bilateral ResearchLab.Geography

/-- Illustrative fixed lines. Four units of price relief against a
one-period budget of 14 and unit cost 1. No country is assigned to a line. -/
def plant (slots : Nat) : Project :=
  ⟨ResearchLab.Launch.witness 14 slots, 1, 14, 0, 4, 0, by decide⟩

theorem volumes :
    units (plant 14) 4 = 10 ∧ units (plant 11) 4 = 10 ∧
    gain (plant 14) = 4 ∧ gain (plant 11) = 1 := by decide

/-- With a common margin m, a physical lead of three must earn more than
twice the foreign saving of four before the vendor region leads. -/
theorem margin (m a₀ a₁ b₀ b₁ : ℝ) :
    regionA (plant 14) (plant 11) m m a₀ a₁ b₀ b₁ >
    regionB (plant 14) (plant 11) m m a₀ a₁ b₀ b₁ ↔ 8 < 3*m := by
  rw [receipts_iff, ← gained, ← gained, volumes.2.2.1, volumes.2.2.2]
  norm_num [plant, saving]
  constructor <;> intro <;> linarith

/-- When both projects have margin two and a common local claim on
vendor and wage bills, 7/8 is the indifference point for that share. -/
theorem distribution (x a₀ a₁ b₀ b₁ : ℝ) :
    change (plant 14) 2 1 x x a₀ a₁ + change (plant 11) 2 0 x x b₀ b₁ >
      change (plant 14) 2 0 (1-x) (1-x) a₀ a₁ + change (plant 11) 2 1 (1-x) (1-x) b₀ b₁
      ↔ x < 7/8 := by
  have h := shares (plant 14) (plant 11) 2 2 x x a₀ a₁ b₀ b₁
  rw [volumes.2.2.1, volumes.2.2.2] at h
  have s (slots : Nat) : saving (plant slots) = 4 := by norm_num [saving, plant]
  norm_num only [s, Nat.cast_ofNat] at h
  constructor <;> intro <;> linarith

/-- Units of one thousand nominal dollars. Denominators are annual
contracting-entity totals, with periods ending January 2025 and January 2026. -/
theorem regional (x y : ℝ) (hx : 0 ≤ x) (hy : 0 ≤ y)
    (hx' : x < 17940) (hy' : y ≤ 22237) :
    (∀ a b c d, Within 618658 17940 x a b → Within 787348 22237 y c d →
      d/b-1 < c/a-1) ↔ 809585*x + 636598*y < 367925174 := by
  rw [robust _ _ _ _ _ _ hx hy (by linarith) hx' (by linarith) hy']
  unfold lead
  constructor <;> intro <;> linarith

theorem endpoints :
    (∀ a b c d, Within 618658 17940 0 a b → Within 787348 22237 577 c d →
      d/b-1 < c/a-1) ∧
    lead 618658 17940 (787348-578) (22237+578) < 0 ∧
    (∀ a b c d, Within 618658 17940 254 a b → Within 787348 22237 254 c d →
      d/b-1 < c/a-1) ∧
    lead (618658+255) (17940-255) (787348-255) (22237+255) < 0 := by
  have h (x y : ℝ) (u : 0 ≤ x) (v : 0 ≤ y) (i : x < 17940) (j : y ≤ 22237)
      (e : 809585*x + 636598*y < 367925174) := (regional x y u v i j).mpr e
  refine ⟨h 0 577 ?_ ?_ ?_ ?_ ?_, ?_, h 254 254 ?_ ?_ ?_ ?_ ?_, ?_⟩ <;> norm_num [lead]

/-- The unallocated portion after subtracting outside losses is an
accounting residual. Consolidated group net loss is a separate amount. -/
theorem allocation :
    (5671 : Nat) = 2608 + 3063 ∧ 58564 = 2608 + 55956 ∧
    428033 + 1503 = 429536 ∧ 424174 + 1503 = 425677 := by decide

/-- A smaller gain and an absolute fall have separate cutoffs.
The foreign fee saving of four cancels the gain on four units at margin one. -/
theorem fall (m a₀ a₁ b₀ b₁ : ℝ) :
    regionA (plant 14) (plant 11) m m a₀ a₁ b₀ b₁ = 4*m-4 ∧
    regionB (plant 14) (plant 11) m m a₀ a₁ b₀ b₁ = m+4 := by
  have s : saving (plant 11) = 4 := by norm_num [saving, plant]
  unfold regionA regionB
  simp only [split, volumes.2.2.1, volumes.2.2.2, s, Nat.cast_ofNat]
  constructor <;> ring

end Studies.JointVenture
