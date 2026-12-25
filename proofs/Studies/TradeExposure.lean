import ResearchLab.Economics.Exposure

namespace Studies.TradeExposure

open ResearchLab.Exposure

/-- Ninety-nine of a hundred in a common pool. A one-unit buyer
    can use either origin and a two-unit buyer has to use the first. -/
theorem ninety_nine :
    Fits 99 1 1 0 ∧ Fits 99 1 1 1 ∧ (∀ x, Fits 99 1 2 x → 0 < x) := by
  exact ⟨(interval ..).mpr (by decide), (interval ..).mpr (by decide),
    (necessary 99 1 2 (by decide)).mpr (by decide)⟩

/-- US imports only. No claim that any particular user draws from this pool. -/
theorem room (d : ℕ) (h : d ≤ 8590542) :
    (∀ x, Fits 2582832 (8590542-2582832) d x → 0 < x) ↔ 6007710 < d :=
  necessary 2582832 (8590542-2582832) d (by omega)

/-- Label any number t of the Thai units as sharing an additional
    dependency. Leave every other partner outside that scenario. -/
theorem thailand (t : ℕ) (h : t ≤ 5066235) :
    941475 ≤ 8590542-(2582832+t) ∧ 8590542-(2582832+t) ≤ 6007710 ∧
      (2582832+t)*10696892 < 10374882*8590542 := by
  have := route_bounds 2582832 5066235 8590542 t (by decide) h
  omega

/-- Bulk neat product. Quantities in grams from country schedules,
    conditional on the censoring and rounding rules in the report. -/
theorem neat (cn other : ℕ) (hc : cn ≤ 108660410) (ho : 11517298863 ≤ other) :
    100*cn < cn+other := by omega

theorem blend (other : ℕ) (lo : 5215363010 ≤ other) (hi : other ≤ 5223596910) :
    4382*(4075400000+other) < 10000*4075400000 ∧
    10000*4075400000 < 4387*(4075400000+other) := by omega

/-- A different chemical, using the point quantities in the draft.
    Even assigning every kilogram of consumptive imports to one country
    leaves its import contribution below 30% of production plus imports. -/
theorem gross (m : ℕ) (h : m ≤ 589) : 10*m < 3*(589+1425) := by omega

/-- HFC-32 including the nominal share of listed blends, in milligrams.
    Relax product compatibility in the residual. -/
theorem contained (x : ℕ) :
    Component 22426267280000 2807950600000 19454062916730
      979445410000 238281900000 x ↔
    2807950600000 ≤ x ∧ x ≤ 2972204363270 :=
  component_range 2807950600000 19454062916730 x 22426267280000
    979445410000 238281900000 (by decide)

theorem fractions (x : ℕ) (h : Component 22426267280000 2807950600000 19454062916730
      979445410000 238281900000 x) :
    1252*22426267280000 < 10000*x ∧ 10000*x < 1326*22426267280000 := by
  rw [contained] at h
  omega

end Studies.TradeExposure
