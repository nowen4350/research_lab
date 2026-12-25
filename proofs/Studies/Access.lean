import ResearchLab.Economics.AccessPrice
import ResearchLab.Economics.PriceFloor
import Mathlib.Tactic.NormNum

namespace Studies.Access

open ResearchLab.Bilateral ResearchLab.AccessPrice ResearchLab.PriceFloor

/-- One-period competing project routes with budget fourteen,
    unit cost one and a common fee change from four to zero. -/
def route (capacity : ℕ) : Project :=
  ⟨ResearchLab.Launch.witness 14 capacity,1,14,0,4,0,by decide⟩

noncomputable def retained (i j fee : ℕ) : ℝ :=
  rent (value (route i) 2 fee) (value (route j) 1 fee) 2

theorem first :
    retained 14 11 4 = 8 ∧ retained 14 11 0 = 15 := by
  have h₁ : units (route 14) 4 = 10 := by decide
  have h₂ : units (route 11) 4 = 10 := by decide
  have h₃ : units (route 14) 0 = 14 := by decide
  have h₄ : units (route 11) 0 = 11 := by decide
  norm_num [retained,rent,ceiling,value,h₁,h₂,h₃,h₄,max_def]

theorem second :
    retained 11 14 4 = 8 ∧ retained 11 14 0 = 6 := by
  have h₁ : units (route 14) 4 = 10 := by decide
  have h₂ : units (route 11) 4 = 10 := by decide
  have h₃ : units (route 14) 0 = 14 := by decide
  have h₄ : units (route 11) 0 = 11 := by decide
  norm_num [retained,rent,ceiling,value,h₁,h₂,h₃,h₄,max_def]

/-- No new units for either path. A credible substitute that is already
    profitable keeps all common fee relief on the buying side. -/
theorem fixed (s : ℝ) (h : 0 ≤ s) :
    rent (16+s) (6+s) 2 = rent 16 6 2 ∧ buyer (6+s) = buyer 6+s :=
  portable 16 6 2 s (by norm_num) h

/-- Per designated equivalent kilogram in the later phase of the
    illustrative benchmark formula. Currency units are US dollars. -/
theorem later (p : ℝ) :
    p + transfer 110 p (3/10) = 110+(7/10)*max 0 (p-110) := by
  rw [covered]
  ring

theorem example_prices :
    transfer 110 90 0 = 20 ∧ transfer 110 90 (3/10) = 20 ∧
    transfer 110 130 0 = 0 ∧ transfer 110 130 (3/10) = -6 ∧
    85 + transfer 110 90 0 < 110 := by
  norm_num [transfer,max_def]

/-- Treat reported whole tonnes as exact. m is the part of the
    current reported total attributed to metal, on the new basis.
    a is affiliate volume measured on the *old* basis. -/
noncomputable def comparable (m a : ℝ) := 1020-m+(120/125)*m-a

theorem external_threshold (a : ℝ) :
    (∀ m : ℝ, 0 ≤ m → m ≤ 1020 → 525 < comparable m a) ↔ a < 454.2 := by
  unfold comparable
  constructor
  · intro h
    have := h 1020 (by norm_num) (by norm_num)
    linarith
  · intros
    linarith

/-- Rounding to the nearest tonne. The endpoints are conservatively included. -/
theorem rounded (a : ℝ) :
    (∀ q m r : ℝ, 1019.5 ≤ q → q ≤ 1020.5 → 0 ≤ m → m ≤ q →
      524.5 ≤ r → r ≤ 525.5 → r < q-m+(120/125)*m-a) ↔ a < 453.22 := by
  constructor
  · intro h
    have := h 1019.5 1019.5 525.5 (by norm_num) (by norm_num) (by norm_num)
      (by norm_num) (by norm_num) (by norm_num)
    linarith
  · intros
    linarith

end Studies.Access
