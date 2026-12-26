import ResearchLab.Economics.Reservation
import Mathlib.Tactic.Ring

/-! A supplier can deliver just one project. Each option already includes
its continuation play. The buyer can commit to nonnegative transfers.
Utilities and profit are scaled integers. Contract ties go to the
requested project. We prove the price of implementation and the buyer's
ranking without an assumption that the set of options is ordered. -/

namespace ResearchLab.ExclusiveOffer

variable {ι : Type} (r v : ι → ℤ) (cost : ℤ)

/-- The same capacity could be put to any of these uses. -/
def Chooses (f : ι → ℤ) (i : ι) : Prop := ∀ j, r j + f j ≤ r i + f i

/-- A free choice maximizes the supplier's private return before any offer. -/
def Best (o : ι) : Prop := ∀ j, r j ≤ r o

def fee (o i : ι) : ℤ := r o - r i

def payoff (f : ι → ℤ) (i : ι) : ℤ := v i - cost * f i

/-- Ranking before subtracting the common outside profit. -/
def merit (i : ι) : ℤ := v i + cost * r i

theorem nonneg {o : ι} (ho : Best r o) (i : ι) : 0 ≤ fee r o i :=
  sub_nonneg.mpr (ho i)

theorem necessary (f : ι → ℤ) (hf : ∀ j, 0 ≤ f j)
    {i : ι} (hi : Chooses r f i) (o : ι) : fee r o i ≤ f i := by
  unfold fee
  have := hi o
  have := hf o
  omega

section Offer
variable [DecidableEq ι]

def offer (o i j : ι) : ℤ := if j = i then fee r o i else 0

theorem affordable {o : ι} (ho : Best r o) (i j : ι) : 0 ≤ offer r o i j := by
  unfold offer
  split
  · exact nonneg r ho i
  · exact le_rfl

theorem induces {o : ι} (ho : Best r o) (i : ι) : Chooses r (offer r o i) i := by
  intro j
  by_cases h : j = i
  · subst j; exact le_rfl
  · simp only [offer, h, add_zero, ↓reduceIte, fee]
    have := ho j
    omega

theorem bill (o i : ι) :
    payoff v cost (offer r o i) i = merit r v cost i - cost * r o := by
  simp only [payoff, offer, ↓reduceIte, fee, merit]
  ring

/-- No other transfer schedule inducing any project strictly improves
on the cheapest commitment to a highest-merit project. -/
theorem optimal {o i : ι} (hc : 0 ≤ cost) (ho : Best r o)
    (hm : Best (merit r v cost) i)
    (f : ι → ℤ) (hf : ∀ j, 0 ≤ f j) (j : ι) (hj : Chooses r f j) :
    Chooses r (offer r o i) i ∧ payoff v cost f j ≤ payoff v cost (offer r o i) i := by
  refine ⟨induces r ho i, ?_⟩
  have hp := mul_le_mul_of_nonneg_left (necessary r f hf hj o) hc
  have hmj := hm j
  calc
    payoff v cost f j ≤ payoff v cost (offer r o j) j := by
      simp only [payoff, offer, ↓reduceIte]
      omega
    _ ≤ _ := by rw [bill, bill]; omega

theorem comparison (o i j : ι) :
    payoff v cost (offer r o j) j < payoff v cost (offer r o i) i ↔
    merit r v cost j < merit r v cost i := by
  rw [bill, bill]
  omega

/-- If the supplier breaks ties against the proposal, a single extra
tick of the chosen currency suffices to make the target strictly best. -/
theorem strict {o : ι} (ho : Best r o) (i j : ι) (hne : j ≠ i) :
    r j + (offer r o i j + if j = i then 1 else 0) < r i + (offer r o i i + 1) := by
  simp only [hne, ↓reduceIte, add_zero]
  have := induces r ho i j
  omega

end Offer

/-- Equal and opposite transfers within a pair cancel in its ranking
at a one-for-one exchange rate, if later play stays fixed. -/
theorem internal (x : ι → ℤ) (i : ι) :
    merit (fun j => r j + x j) (fun j => v j - x j) 1 i = merit r v 1 i := by
  simp only [merit]
  ring

/-- With the same profitable alternative o before and after the
improvement, the required fee changes by the difference in gains. -/
theorem change (saving : ι → ℤ) (o i : ι) :
    fee (fun j => r j + saving j) o i - fee r o i = saving o - saving i := by
  simp only [fee]
  ring

/-- A project-specific fallback must be recomputed if the option set changes. -/
theorem switches (r' : ι → ℤ) (o o' i : ι) :
    fee r' o' i - fee r o i = (r' o' - r o) - (r' i - r i) := by
  unfold fee
  omega

/-- With three opportunities including doing nothing, the threshold
agrees with the previous reservation fee plus any extra outside return. -/
theorem premium (small full : Reservation.Plan) (hf : 0 ≤ full.gap) :
    max 0 (-small.gap) - (-full.gap) =
      Reservation.needed full + max 0 (-small.gap) := by
  unfold Reservation.needed
  omega

end ResearchLab.ExclusiveOffer
