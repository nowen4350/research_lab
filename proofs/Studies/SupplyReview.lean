import ResearchLab.Economics.SharedReserve

namespace Studies.SupplyReview

open ResearchLab.SharedReserve

/-- Illustrative units only. If a second source can serve either specification
for up to 30 of the new units, 90 covers either but misses simultaneous calls. -/
theorem example_budget (n : ℕ) :
    (EitherOrder 70 50 30 n ↔ 90 ≤ n) ∧ (BothOrders 70 50 30 n ↔ 120 ≤ n) := by
  rw [either_iff, both_iff]
  unfold saved
  omega

/-- Two disjoint tariff lines in Jan–Oct 2026, measured in kilograms of
ferroniobium. Treat all imports in the selected line as usable and uncommitted.
Brazil is the first pool within each line. No claim on actual eligibility. -/
theorem ferro_interval (q : ℕ) :
    (∃ x, OneForm 1386224 0 6958469 2648155 q x) ∧
      (∀ x, OneForm 1386224 0 6958469 2648155 q x → 0 < x) ↔
    2648155 < q ∧ q ≤ 9606624 := by
  rw [forced]
  omega

/-- Even a whole line from one origin is insufficient evidence of a forced
allocation if the order fits within the other line's residual. Round the
five-year solicitation estimate up to whole kilograms to compare magnitudes.
No claim that a five-year program draws from a ten-month flow. -/
theorem ferro_ambiguity :
    OneForm 1386224 0 6958469 2648155 584265 0 ∧
    OneForm 1386224 0 6958469 2648155 584265 584265 := by
  constructor
  · rw [zero_possible]
    omega
  · exact Or.inl ⟨by decide, 0, by decide, by decide⟩

/-- A hundredth of a pound is 45,359,237 ten-billionths of a kilogram. -/
theorem ceiling_kg :
    584264 * 10^10 < (128808196 : ℕ) * 45359237 ∧
    (128808196 : ℕ) * 45359237 ≤ 584265 * 10^10 := by decide

/-- Compare only three elemental maxima, as integer parts per million by mass.
No rounding, sampling error or other acceptance criteria are included. -/
def ThreeMaxima (p s si : ℕ) : Prop := p ≤ 200 ∧ s ≤ 200 ∧ si ≤ 4000

/-- The cited tariff line uses a strict disjunction. -/
def StrictLine (p s si : ℕ) : Prop := p < 200 ∨ s < 200 ∨ si < 4000

theorem boundary (p s si : ℕ) :
    ThreeMaxima p s si ∧ ¬ StrictLine p s si ↔ p = 200 ∧ s = 200 ∧ si = 4000 := by
  unfold ThreeMaxima StrictLine
  omega

/-- Either classification can discard a necessary check in the other direction. -/
theorem different_tests :
    (ThreeMaxima 200 200 4000 ∧ ¬ StrictLine 200 200 4000) ∧
    (StrictLine 199 201 4000 ∧ ¬ ThreeMaxima 199 201 4000) := by
  unfold ThreeMaxima StrictLine
  omega

/-- Illustrative closed mass balance in parts per million. The tender
subtracts the four listed contaminant groups in its calculated grade.
Oxygen still contributes to total mass. Restrict oxygen to the range
without a price discount and set all unlisted material to zero. -/
def ManganeseSample (c s p rest oxygen mn : ℕ) : Prop :=
  c ≤ 400 ∧ s ≤ 500 ∧ p ≤ 50 ∧ rest ≤ 2050 ∧ oxygen ≤ 4000 ∧
  997000 + (c + s + p + rest) ≤ 1000000 ∧ 990000 ≤ mn ∧
  mn + c + s + p + rest + oxygen = 1000000

/-- In this restricted balance a flake reaches the selected mass threshold
exactly when oxygen plus listed contaminants fit within 5,000 ppm. -/
theorem mass_threshold {c s p rest oxygen mn : ℕ}
    (h : ManganeseSample c s p rest oxygen mn) :
    995000 ≤ mn ↔ c + s + p + rest + oxygen ≤ 5000 := by
  unfold ManganeseSample at h
  omega

/-- The same calculated grade can meet or miss the 99.5 percent mass test.
The examples address only the stated inequalities, not actual delivered lots. -/
theorem two_samples :
    (ManganeseSample 400 500 50 2050 4000 993000 ∧ 993000 < 995000) ∧
    (ManganeseSample 400 500 50 2050 1000 996000 ∧ 995000 ≤ 996000) := by
  unfold ManganeseSample
  omega

end Studies.SupplyReview
