import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Int.Basic

/-! Physical units in one product line. Compare the best total reached at one date
and the sum of the best totals for each origin on two different dates. -/
namespace ResearchLab.Simultaneous

variable {I : Type*} (s : Finset I) (a b z : I → ℤ)

def amount (v : I → ℤ) : ℤ := ∑ i ∈ s, v i
def separate : ℤ := ∑ i ∈ s, max (a i) (b i)
def rise : ℤ := ∑ i ∈ s, max 0 (b i - a i)
def capped : ℤ := ∑ i ∈ s, min (z i) (max (a i) (b i))

theorem from_earlier :
    separate s a b = amount s a + rise s a b := by
  unfold separate amount rise
  rw [← Finset.sum_add_distrib]
  exact Finset.sum_congr rfl fun i _ => by omega

theorem from_later :
    separate s a b = amount s b + rise s b a := by
  unfold separate amount rise
  rw [← Finset.sum_add_distrib]
  exact Finset.sum_congr rfl fun i _ => by omega

theorem nonnegative : 0 ≤ rise s a b :=
  Finset.sum_nonneg fun _ _ => le_max_left _ _

/-- Combining dates inflates the reference by the smaller of gross increases and
gross declines. A common best date suffices exactly when one of the two vanishes. -/
theorem excess :
    separate s a b - max (amount s a) (amount s b) = min (rise s a b) (rise s b a) := by
  have h := from_earlier s a b
  have k := from_later s a b
  omega

theorem exact_iff :
    separate s a b = max (amount s a) (amount s b) ↔ rise s a b = 0 ∨ rise s b a = 0 := by
  have ha := nonnegative s a b
  have hb := nonnegative s b a
  have hc := excess s a b
  omega

theorem using_no_more (w : I → ℤ)
    (hw : ∀ i ∈ s, w i ≤ a i ∨ w i ≤ b i) : amount s w ≤ separate s a b :=
  Finset.sum_le_sum fun i hi => by have h := hw i hi; omega

theorem need_new (t : ℤ) (enough : t ≤ amount s z) (short : separate s a b < t) :
    ∃ i ∈ s, a i < z i ∧ b i < z i := by
  by_contra h
  have hs : ∀ i ∈ s, z i ≤ a i ∨ z i ≤ b i := by
    intro i hi
    have hk : ¬ (a i < z i ∧ b i < z i) := fun hh => h ⟨i,hi,hh⟩
    omega
  exact (not_lt_of_ge (enough.trans (using_no_more s a b z hs))) short

theorem capped_ceiling : capped s a b z ≤ separate s a b :=
  Finset.sum_le_sum fun _ _ => min_le_right _ _

theorem observed :
    amount s z = capped s a b z + rise s (fun i => max (a i) (b i)) z := by
  unfold amount capped rise
  rw [← Finset.sum_add_distrib]
  apply Finset.sum_congr rfl
  intro i _
  dsimp only
  omega

/-- With actual country allocations held fixed, the removed increase is at least
the gap above the generous separate-date ceiling. All quantities are doubled to
allow an exact half of an odd-sized loss. -/
theorem necessary (loss : ℤ)
    (fills : 2 * amount s b + loss ≤ 2 * amount s z) :
    2 * amount s b + loss - 2 * separate s a b ≤
      2 * rise s (fun i => max (a i) (b i)) z := by
  have hu := capped_ceiling s a b z
  have ha := observed s a b z
  omega

/-- Even the best reassignment of existing peaks can fail. The converse is not
automatic because the country holding an unused allowance may supply nothing. -/
theorem stricter (loss : ℤ)
    (tooSmall : 2 * separate s a b < 2 * amount s b + loss) :
    2 * capped s a b z < 2 * amount s b + loss := by
  have h := capped_ceiling s a b z
  omega

end ResearchLab.Simultaneous
