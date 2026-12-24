import ResearchLab.Economics.Launch

namespace Studies.FactoryRamp
open ResearchLab.Launch

/-- Two synthetic lines with different setup charges and usable dates.
The plant can select one project. It cannot combine the two. -/
def quick : Line := ⟨fun _ => 10, fun _ => 10, 0, 10, 10, 1, by decide⟩
def slow : Line := ⟨fun _ => 10, fun t => 10*t, 0, 10, 0, 1, by decide⟩

def menu (d fee : Nat) : Nat := max (make quick 2 20 d fee) (make slow 2 20 d fee)

/-- Either a price cut or earlier engineering rescues the order.
Doing both cannot rescue the same order twice. -/
theorem switch :
    menu 1 10 = 0 ∧ menu 1 0 = 10 ∧ menu 0 10 = 10 ∧ menu 0 0 = 10 ∧
    menu 0 0 + menu 1 10 < menu 0 10 + menu 1 0 := by decide

/-- With both bottlenecks on one line the response reverses. -/
def both : Line := { slow with setup := 10 }

theorem complementary :
    make both 2 20 1 10 = 0 ∧ make both 2 20 1 0 = 0 ∧
    make both 2 20 0 10 = 0 ∧ make both 2 20 0 0 = 10 := by decide

/-- Reported Model 3 production. The common quarter enters each separate
comparison once. No total over both windows is intended. -/
def early : Nat := 260 + 2425 + 9766 + 28578 + 53239
def later : Nat := 53239 + 61394 + 62975 + 72531 + 79837

/-- Count all 2019 and 2020 Shanghai new-energy vehicles even though the
target starts in Q4 2019. Allow 100 extra per reported annual figure. -/
def upper : Nat := (83000 + 100) + (238600 + 100)

/-- Conditional production ordering, with separate error budgets in
vehicles. The dates and coverage are external inputs. -/
theorem ordering (start ramp mature loss omitted extra other : Nat)
    (reported : start ≤ early + omitted)
    (recall : 144208 ≤ ramp + loss)
    (city : ramp ≤ upper + extra)
    (plant : later ≤ mature + other)
    (first : loss + omitted < 49940) (second : extra + other < 8176) :
    start < ramp ∧ ramp < mature := by
  have e : early = 94268 := by decide
  have m : later = 329976 := by decide
  have u : upper = 321800 := by decide
  omega

/-- The two strict error thresholds cannot be relaxed uniformly. -/
theorem ties : early + 49940 = 144208 ∧ upper + 8176 = later := by decide

end Studies.FactoryRamp
