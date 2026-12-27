import ResearchLab.Economics.MarketOverlap
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

/-! Local control of some units plus shared execution for the others.
The smaller fleet has more shared execution. x measures accepted streams
per unit of the gross execution inventory, including allocation and
utilization. No restriction ties that inventory to a particular chip. -/
namespace ResearchLab.ServiceMix

noncomputable def covered (fleet own supply x : ℝ) : ℝ :=
  min fleet (own + x * supply)

/-- With arbitrary local service, the small fleet can lead only while
both inequalities hold. This includes saturation of the small fleet. -/
theorem lead {C U c u h H x : ℝ} (stock : U < C) :
    covered C c h x < covered U u H x ↔
      c-u < x*(H-h) ∧ x*h < U-c := by
  unfold covered
  rw [lt_min_iff,min_lt_iff,min_lt_iff]
  constructor
  · rintro ⟨h1,h2⟩
    rcases h1 with a|b
    · linarith
    · rcases h2 with d|e <;> constructor <;> linarith
  · rintro ⟨_,_⟩
    exact ⟨Or.inr (by linarith),Or.inr (by linarith)⟩

theorem reverse {C U c u h H x : ℝ} (stock : U < C) :
    covered U u H x < covered C c h x ↔
      x*(H-h) < c-u ∨ U-c < x*h := by
  unfold covered
  rw [lt_min_iff,min_lt_iff,min_lt_iff]
  constructor
  · rintro ⟨_,a|b⟩
    · exact Or.inr (by linarith)
    · exact Or.inl (by linarith)
  · intro h
    refine ⟨Or.inl stock,?_⟩
    rcases h with a|b
    · exact Or.inr (by linarith)
    · exact Or.inl (by linarith)

/-- A strict lead is possible at some nonnegative common execution quality
exactly when the interval is nonempty. -/
theorem window {C U c u h H : ℝ} (stock : U < C) (start : u ≤ c)
    (hp : 0 < h) (gap : h < H) :
    (∃ x : ℝ, 0 ≤ x ∧ covered C c h x < covered U u H x) ↔
    (c-u)*h < (U-c)*(H-h) := by
  have d := sub_pos.mpr gap
  rw [← div_lt_div_iff₀ d hp]
  constructor
  · rintro ⟨x,_,ok⟩
    obtain ⟨lo,hi⟩ := (lead stock).mp ok
    exact lt_trans ((div_lt_iff₀ d).mpr lo) ((lt_div_iff₀ hp).mpr hi)
  · intro ok
    obtain ⟨x,xl,xh⟩ := exists_between ok
    exact ⟨x,(div_nonneg (sub_nonneg.mpr start) d.le).trans xl.le,
      (lead stock).mpr ⟨(div_lt_iff₀ d).mp xl,(lt_div_iff₀ hp).mp xh⟩⟩

/-- With the same local fraction k, once the local base exceeds the
threshold no common scaling of shared capacity can reverse the lead. -/
theorem critical {C U h H k : ℝ} (stock : U < C) (small : 0 < U)
    (hp : 0 < h) (gap : h < H) (hk : 0 ≤ k) :
    (∃ x : ℝ, 0 ≤ x ∧ covered C (k*C) h x < covered U (k*U) H x) ↔
    k < U*(H-h)/(C*H-U*h) := by
  have denom : 0 < C*H-U*h := by
    have hp' := hp.trans gap
    linarith only [mul_lt_mul_of_pos_right stock hp',mul_lt_mul_of_pos_left gap small]
  rw [window stock (mul_le_mul_of_nonneg_left stock.le hk) hp gap,lt_div_iff₀ denom]
  constructor <;> intro <;> linarith

/-- The *increment* credits only newly served machines. -/
theorem gain {C c h x : ℝ} :
    covered C c h x - c = min (C-c) (x*h) := by
  unfold covered
  rw [← min_sub_sub_right,add_sub_cancel_left]

theorem incremental {C U c u h H x : ℝ} (more : U-u < C-c) (gap : h < H) (pos : 0 < x) :
    covered C c h x - c < covered U u H x - u ↔ x*h < U-u := by
  rw [gain,gain,lt_min_iff,min_lt_iff,min_lt_iff]
  have lt := mul_lt_mul_of_pos_left gap pos
  exact ⟨fun z => z.1.resolve_left more.not_gt,fun z => ⟨Or.inr z,Or.inr lt⟩⟩

theorem expands {C c h H x : ℝ} (more : h ≤ H) (hx : 0 ≤ x) :
    covered C c h x ≤ covered C c H x :=
  min_le_min le_rfl (add_le_add_right (mul_le_mul_of_nonneg_left more hx) _)

/-- With no dispatch across sites the sum of locally filled jobs can
fall short of pooled matching. Twice the loss equals the sum of local
absolute imbalances less the national absolute imbalance. -/
theorem separated {ι : Type*} (sites : Finset ι) (need slots : ι → ℝ) :
    2 * (min (∑ i ∈ sites, need i) (∑ i ∈ sites, slots i) -
      MarketOverlap.matched sites need slots) =
    MarketOverlap.distance sites need slots -
      |(∑ i ∈ sites, need i) - (∑ i ∈ sites, slots i)| := by
  have two := MarketOverlap.accounting sites need slots
  linarith only [two,MarketOverlap.split (∑ i ∈ sites, need i) (∑ i ∈ sites, slots i)]

/-- Under a cap on unreported calls on failed attempts, even granting
the old policy free failures cannot reverse a strict gain satisfying
the displayed inequality. The adversary can choose either endpoint. -/
theorem failure {old new goals wins cap : ℝ} (ng : 0 < goals) (nw : 0 < wins)
    (allowed : 0 ≤ cap) :
    (∀ a b : ℝ, 0 ≤ a → 0 ≤ b → b ≤ cap →
        (new+b)/wins < (old+a)/goals) ↔ (new+cap)*goals < old*wins := by
  constructor
  · intro h
    have e := h 0 cap le_rfl allowed le_rfl
    rw [add_zero,div_lt_div_iff₀ nw ng] at e
    exact e
  · intro h a b ha _ hb
    rw [div_lt_div_iff₀ nw ng]
    linarith only [h,mul_le_mul_of_nonneg_right hb ng.le,mul_nonneg ha nw.le]

/-- With indivisible servers the quoted bundle is the least possible
if a bundle of one fewer servers fails. -/
theorem bundles {need size n : ℕ} (meets : need ≤ n*size)
    (less : (n-1)*size < need) (k : ℕ) :
    need ≤ k*size ↔ n ≤ k := by
  constructor
  · intro ok
    by_contra! h
    have low : k ≤ n-1 := by omega
    exact less.not_ge (ok.trans (Nat.mul_le_mul_right _ low))
  · intro ok
    exact meets.trans (Nat.mul_le_mul_right _ ok)

end ResearchLab.ServiceMix
