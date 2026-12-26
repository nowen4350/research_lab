import ResearchLab.Economics.ContinuousCover
import ResearchLab.Economics.QualificationWait
import ResearchLab.Economics.Reservation

/-! Conditional, sealed example. One thirty-year horizon. The common
terminal value is for the whole period beyond qualification. No discount,
capacity, premium or frequency below is estimated from a country. -/
namespace Studies.Survival

open ResearchLab.QualificationWait ResearchLab.Relief ResearchLab.Reservation

def exposed : Game := ⟨4,1,7,3,0,6,5,-1⟩
def secure : Game := ⟨4,1,1,3,0,6,2,-1⟩
def opportunity (g : Game) := firstPayoff g (starts g)

theorem stakes : opportunity exposed - opportunity secure = 3 ∧
    value secure - value exposed = 5 ∧ changes exposed ∧ starts secure = false := by
  unfold changes
  decide

/-- Buffer, burn and foregone profit use the same scale t. The
commercial payoff 8 is separate from the conditional gain of 3. -/
def caseAt (years burn h t : ℕ) : Market :=
  ⟨years,11*t,burn*t,t,2*t,8*t+3*h⟩

abbrev mixed := caseAt 5 3

theorem budget (h t : ℕ) (ht : 0 < t) :
    limit (mixed h t) = if h = 0 then 3 else if 3*h ≤ 2*t then 4 else 5 := by
  have a := affordable_iff (mixed h t) (by simp [mixed,caseAt]; omega)
    (by simp [mixed,caseAt]; omega)
  have f3 := a 3
  have f4 := a 4
  have f5 := a 5
  have f6 := a 6
  simp only [mixed,caseAt] at *
  split_ifs <;> omega

theorem gap (h t : ℕ) (ht : 0 < t) :
    minimum (mixed h t) = if h = 0 then 0 else if 3*h ≤ 2*t then t else 4*t := by
  rw [minimum,budget h t ht]
  simp only [mixed,caseAt]
  split_ifs <;> omega

/-- Two disjoint intervals of positive-risk protection. All thresholds
come from strict comparisons with a discrete calendar. -/
theorem intervals (h t : ℕ) (ht : 0 < t) :
    ¬ Profitable (mixed h t) (grant (mixed h t) (5*h)) ↔
    h = 0 ∨ (t < 5*h ∧ 3*h ≤ 2*t) ∨ 4*t < 5*h := by
  rw [outcome _ (by simp [mixed,caseAt]; omega), gap h t ht]
  split_ifs <;> omega

theorem prices :
    minimum (caseAt 6 2 7 10) = 0 ∧ minimum (mixed 7 10) = 40 ∧
    minimum (caseAt 3 3 7 10) = 0 ∧
    first (mixed 7 10) 0 = 4 ∧ first (mixed 7 10) 39 = 5 ∧
    grant (mixed 6 10) 30 = 10 ∧ grant (mixed 7 10) 35 = 0 ∧
    grant (mixed 9 10) 45 = 40 := by decide

/-- Raising the price discount changes survival through the relative
margin. Equal savings on cost and on the selling price cancel. -/
theorem pass_through (revenue cost saving : ℤ) :
    (cost - saving) - (revenue - saving) = cost - revenue := by omega

/-- With fractional years the intermediate island of protection vanishes.
Grant cost equals its face value. -/
theorem divisible (q : ℝ) (hq : 0 ≤ q) :
    let f := ResearchLab.ContinuousCover.need 5 2 (8 + 3*q) 3 11
    0 < f ∧ (f < 5*q ↔ 4 < 5*q) := by
  dsimp only [ResearchLab.ContinuousCover.need,ResearchLab.ContinuousCover.exposure]
  rw [min_def]
  split <;> rw [max_eq_right (by linarith)] <;>
    exact ⟨by linarith, ⟨fun _ => by linarith, fun _ => by linarith⟩⟩

/-- A credible low-fee line can be worth arranging even though a cash
grant of the same size would be declined. -/
theorem credit :
    let m := mixed 7 10
    minimum m = 40 ∧ grant m 35 = 0 ∧
    1 * minimum m < 10 * 35 ∧ ¬ Profitable m 40 := by
  refine ⟨rfl, by decide, by decide, ?_⟩
  exact (funded _ (by decide) _).mpr (by decide)

end Studies.Survival
