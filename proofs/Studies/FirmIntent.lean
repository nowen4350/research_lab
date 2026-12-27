import ResearchLab.Economics.PanelEvidence

namespace Studies.FirmIntent

/-- The first three rows use 200 ticks per percentage point, the two
size blocks 100. Transfer losses and margins use millionths of squared
percentage points. Each distance is a conservative lower bound. -/
def comparison : List (String × List Nat) := [
    ("h13", [1021, 28, 1434020, 1159840, 1175570, 33820, 6147820, 6070500, 200020]),
    ("h12", [1117, 29, 1470580, 1204920, 1170570, 26460, 6774440, 6630800, 195380]),
    ("h14", [926, 24, 1371740, 1124780, 1128280, 29340, 5541120, 5536420, 174620]),
    ("industries", [19, 9, 3, 3, 7]),
    ("blocks", [5, 5460, 12830, 6570, 16570, 4593, 6, 11740, 21690, 9950, 9950, 6165]),
    ("transfer", [353, 6, 121306317, 91690595, 69976031, 67170195, 68990062, 112900252]),
    ("noisy", [143, 5, 203857483, 169982797, 125434654, 120142997, 123125807, 212296836]),
    ("distance", [12075855, 141882, 30167199, 21506191])]

def entry (r c : Nat) : Nat := ((comparison[r]?.map Prod.snd).getD [])[c]?.getD 0

/-- On scored rows the intention wins at 13 and 14 waves. Moving to
12 waves reverses the midpoint comparison. The signed error is positive. -/
theorem horizons :
    entry 0 3 < entry 0 4 ∧ entry 0 4 < entry 0 2 ∧ entry 0 7 < entry 0 6 ∧
    entry 1 4 < entry 1 3 ∧ entry 1 3 < entry 1 2 ∧
    entry 2 3 < entry 2 4 ∧ entry 2 4 < entry 2 2 := by decide

/-- Add the greatest possible absolute differential at every missing
outcome. The first-order rule beats persistence even then. -/
theorem missing :
    entry 0 3 + entry 0 5 < entry 0 2 ∧
    entry 1 3 + entry 1 5 < entry 1 2 ∧
    entry 2 3 + entry 2 5 < entry 2 2 ∧
    entry 0 3 + entry 0 5 / 2 ≥ entry 0 4 ∧
    entry 0 3 < entry 0 4 + entry 0 5 / 2 := by decide

/-- Substitute either endpoint for each of the 28 withheld rates.
The sign of the aggregate overprediction can reverse. -/
theorem bias :
    entry 0 7 < entry 0 6 + entry 0 8 ∧
    entry 0 6 + entry 0 8 < entry 0 7 + 20000 * entry 0 1 := by decide

/-- G minus A grows on synchronized dates while G divided by A falls.
Ratios may be cross-multiplied because both A totals are positive. -/
theorem ratio :
    2 * entry 3 2 < entry 3 1 ∧ 2 * entry 3 3 < entry 3 1 ∧
    entry 3 1 < 2 * entry 3 4 ∧
    entry 4 1 > 0 ∧ entry 4 7 > 0 ∧
    (entry 4 2 - entry 4 1) * entry 4 6 < (entry 4 8 - entry 4 7) * entry 4 0 ∧
    entry 4 8 * entry 4 1 < entry 4 2 * entry 4 7 := by decide

/-- With one unknown early large-firm rate x in [0,10000], use the
entire six-period blocks and allow both signs. -/
theorem tipping (x : Nat) :
    (entry 4 9 < entry 4 3 + x ↔ 3380 < x) ∧
    entry 4 3 < entry 4 9 ∧ entry 4 9 < entry 4 4 := by
  change (9950 < 6570 + x ↔ 3380 < x) ∧ 6570 < 9950 ∧ 9950 < 16570
  omega

/-- Scored rows, rounded losses. All-row order is checked separately
using outward rounded loss differences, including the missing cells. -/
theorem transfer :
    entry 5 5 < entry 5 6 ∧ entry 5 6 < entry 5 3 ∧ entry 5 6 < entry 5 7 ∧
    entry 6 6 < entry 6 3 ∧ entry 5 0 + entry 5 1 = 359 ∧
    entry 6 0 + entry 6 1 = 148 := by decide

theorem robust {raw flat sector noisy : ℝ}
    (a : raw ≤ -(entry 7 0 : ℝ)) (b : (entry 7 1 : ℝ) ≤ flat)
    (c : sector ≤ -(entry 7 2 : ℝ)) (d : noisy ≤ -(entry 7 3 : ℝ)) :
    raw < 0 ∧ 0 < flat ∧ sector < 0 ∧ noisy < 0 := by
  have h : 0 < entry 7 0 ∧ 0 < entry 7 1 ∧ 0 < entry 7 2 ∧ 0 < entry 7 3 := by decide
  rcases h with ⟨h1,h2,h3,h4⟩
  exact ⟨lt_of_le_of_lt a (neg_neg_of_pos (Nat.cast_pos.mpr h1)),
         lt_of_lt_of_le (Nat.cast_pos.mpr h2) b,
         lt_of_le_of_lt c (neg_neg_of_pos (Nat.cast_pos.mpr h3)),
         lt_of_le_of_lt d (neg_neg_of_pos (Nat.cast_pos.mpr h4))⟩

end Studies.FirmIntent
