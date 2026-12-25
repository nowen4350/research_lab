import ResearchLab.Economics.OrderStatus

/-! Three different units. Plans are unverified as outcomes. -/

namespace Studies.OrderBook

open ResearchLab.OrderStatus

/-- Company disclosure, pounds of ingots at October 31, 2026. -/
def orders : List ℕ := [315000,60513,654578,2000000]
def first : ℕ := 315000
def accepted : ℕ := 275688

theorem unobserved (w : ℕ) :
    (∃ d, d ≤ orders.sum ∧ possible orders.sum accepted d w) ↔ w ≤ 2754403 :=
  unknown _ _ _ (by decide +kernel)

/-- Illustrative due quantity. Here the match between orders and
    acceptances is deliberately withheld. -/
theorem aggregate (w : ℕ) :
    possible orders.sum accepted first w ↔ 39312 ≤ w ∧ w ≤ 315000 :=
  range _ _ _ _ (by decide +kernel) (by decide +kernel)

/-- If the first order alone were due and as the table indicates
    all reported acceptances were on it, this interval would be sharp. -/
theorem first_due (w : ℕ) :
    possible first accepted first w ↔ w = 39312 := by
  rw [range _ _ _ _ (by decide +kernel) le_rfl]
  change 39312 ≤ w ∧ w ≤ 39312 ↔ _
  omega

/-- Navy budget request, quantities per planned multi-year cohort. -/
def later : ℕ := 1068
def recert : ℕ := 350

theorem mixed (n : ℕ) :
    (∃ r, recert ≤ r ∧ r ≤ recert ∧ n+r = later) ↔ n = 718 := by
  rw [mixture _ _ _ _ (by decide +kernel)]
  change 718 ≤ n ∧ n ≤ 718 ↔ _
  omega

/-- Thousand lb over life of project. Credit is payable antimony. -/
def oldQty : ℚ := 115300
def newQty : ℚ := 106500
def oldCredit : ℚ := 78400
def newCredit : ℚ := 90500

theorem threshold (r : ℚ) :
    oldCredit < newQty * r ↔ 784/1065 < r := by
  rw [crossing _ _ _ (by decide +kernel)]
  have eq : oldCredit / newQty = 784/1065 := by decide +kernel
  rw [eq]

theorem change :
    newQty < oldQty ∧ oldCredit < newCredit ∧
    oldCredit / oldQty < newCredit / newQty := by
  refine ⟨by decide +kernel,by decide +kernel,
    reversal oldQty newQty _ _ (by decide +kernel) (by decide +kernel)
      (by decide +kernel) (by decide +kernel)⟩

end Studies.OrderBook
