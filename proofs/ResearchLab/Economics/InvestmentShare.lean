import Mathlib.Data.Real.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

/-! A component growth rate and its contribution to growth of the
parent aggregate identify a weight. The amounts have common scope
and units. All rates in this file are proportions. -/
namespace ResearchLab.InvestmentShare

/-- x is current component divided by the previous parent. -/
noncomputable def weight (g k : ℝ) := k/g + k

theorem recover {S T I g k : ℝ} (pos : 0 < g) (growth : T-S = g*S)
    (contrib : T-S = k*I) :
    S = k/g*I ∧ T = weight g k*I := by
  have a : S = k/g*I := by
    field_simp
    linarith
  refine ⟨a, ?_⟩
  unfold weight
  rw [add_mul, ← a]
  linarith

theorem increasing {g G k K : ℝ} (pos : 0 < g) (hg : g ≤ G) (lo : 0 ≤ k)
    (hk : k ≤ K) : weight G k ≤ weight g K := by
  exact add_le_add ((div_le_div_of_nonneg_left lo pos hg).trans
    (div_le_div_of_nonneg_right hk pos.le)) hk

/-- With I the current parent share, J the previous parent at the
same denominator, a is the published aggregate contribution and t the
gross growth factor of the denominator. A lower floor on a / t
can exclude a corner allowed by component rounding alone. -/
theorem floor {I J a t A T U x X : ℝ} (ratio : a = (I-J)*t)
    (parent : U ≤ I) (base : 0 ≤ J)
    (rate : 0 < t) (top : t ≤ T) (pull : A ≤ a) (sign : 0 ≤ A)
    (comp : x ≤ X) (lower : 0 ≤ X) (upper : X ≤ 1) :
    (1-X)*U + X*(A/T) ≤ I-x*J := by
  have s : A/T ≤ I-J := calc
    _ ≤ A/t := div_le_div_of_nonneg_left sign rate top
    _ ≤ I-J := (div_le_iff₀ rate).mpr (pull.trans_eq ratio)
  linarith [mul_le_mul_of_nonneg_right comp base,
    mul_le_mul_of_nonneg_left parent (sub_nonneg.mpr upper),
    mul_le_mul_of_nonneg_left s lower]

/-- The new numerator may take the entire later residual. No assumption
about growth of the omitted categories in those months is required. -/
theorem envelope {F I S N a b u r : ℝ} (partition : S+N=I) (parent : I ≤ u*F)
    (early : r*a ≤ S) (other : r*b ≤ N) :
    r*a ≤ S ∧ S ≤ u*F-r*b := by
  exact ⟨early, by linarith⟩

theorem threshold {F b u z r : ℝ} (positive : 0 < b) :
    u*F-r*b < z*F ↔ (u-z)*F/b < r := by
  rw [div_lt_iff₀ positive]
  constructor <;> intro <;> linarith

/-- Exactly the condition that a large IP share of the component
coexists with a smaller share of the whole. -/
theorem reversal {s t i j f g : ℝ} (tp : 0 < t)
    (ip : 0 < i) (jp : 0 < j) (fp : 0 < f) (gp : 0 < g) :
    t/j < s/i ∧ s/f < t/g ↔ i/j < s/t ∧ s/t < f/g := by
  rw [div_lt_div_iff₀ jp ip, div_lt_div_iff₀ fp gp,
    div_lt_div_iff₀ jp tp, div_lt_div_iff₀ tp gp]
  constructor <;> rintro ⟨_,_⟩ <;> constructor <;> linarith

end ResearchLab.InvestmentShare
