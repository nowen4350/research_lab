import ResearchLab.Economics.Reservation

/-! Conditional utility examples. Numbers do not measure policy valuations. -/
namespace Studies.CapacityChoice

open ResearchLab.Relief ResearchLab.Reservation

def plan (loss benefit : ℤ) : Game := ⟨4,1,loss,3,0,6,benefit,-1⟩

abbrev base := plan 7 5
abbrev partialCover := plan 3 4
abbrev fullCover := plan 1 2

theorem choices :
    changes base ∧ value base = -1 ∧
    starts partialCover = true ∧ finalSupport partialCover = true ∧
    persists partialCover = true ∧ value partialCover = 0 ∧
    starts fullCover = false ∧ value fullCover = 4 := by unfold changes; decide

/-- A stronger protection, taken in isolation, can lose its scarcity
revenue. With certainty of the stress state, underwriting can restore it. -/
theorem revenue :
    let small := funding base partialCover 3 4 1 1 1
    let large := funding base fullCover 3 4 1 1 1
    builds small 0 = true ∧ offerFee small = 0 ∧
    builds large 0 = false ∧ offerFee large = 3 ∧ builds large 3 = true := by decide

/-- For positive weight on the whole distribution, the policy change
requires a stress weight strictly greater than 3/5, regardless of premium. -/
theorem cutoff (hits total premium : ℤ) (ht : 0 < total) :
    let p := funding base fullCover 3 premium hits total 1
    builds p (offerFee p) = true ↔ 3 * total < 5 * hits := by
  have h := prevention base fullCover 3 premium hits total 1 (by omega) (by decide)
  rw [show fullCover.resolve = 4 by rfl, choices.2.1] at h
  dsimp only at *
  rw [h]
  omega

/-- At zero fee the lesser option can fund itself at weight 3/4. -/
theorem market (hits total : ℤ) :
    builds (funding base partialCover 3 4 hits total 1) 0 = true ↔
      3 * total ≤ 4 * hits := by
  simp only [builds, funding, decide_eq_true_eq, show persists partialCover = true by decide,
    ↓reduceIte]
  omega

/-- Even when pressure is deterred after entry, it may never be
profitable to buy the option. -/
theorem costly :
    let p := funding base fullCover 6 8 1 1 1
    builds p (offerFee p) = false := by decide

/-- One change to the sender's payoffs makes the exposed receiver
avoid the entire dispute. An independently profitable entrant can
then make the receiver worse off. -/
theorem unsolicited :
    let a := {base with declined := 2}
    let b := {partialCover with declined := 2}
    let p := funding a b 3 4 1 1 1
    starts a = false ∧ persists b = true ∧
    builds p (offerFee p) = true ∧ buyer p (offerFee p) = -4 := by decide

end Studies.CapacityChoice
