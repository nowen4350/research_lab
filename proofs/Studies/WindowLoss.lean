import ResearchLab.Economics.LostLots

/-! A historical comparison of US small self-contained AC receipts outside
mainland China. No assumption that a component actually fails. -/

namespace Studies.WindowLoss
open ResearchLab.LostLots

/-- Cumulative Thai and Indonesian units and the cumulative surplus over the
2025 non-mainland benchmark. January to October, in units of HTS 8415103040. -/
def months : List (Nat × Nat) :=
  [(270661,54484), (853636,83863), (1853341,97042), (3398093,586241),
   (4294602,786877), (4321287,513842), (4334547,446872), (4352192,413363),
   (4358319,372516), (4372963,375789)]

def lost (i : Nat) := i * 6 / 100

def levels : List Nat :=
  [stock (late 4372963 (lost 4372963)) months, stock lost months,
   stock (early (lost 4372963)) months]

theorem alternatives :
    feasible 4372963 262377 lost ∧ levels = [0, 14158, 207893] := by
  constructor
  · unfold feasible lost
    refine ⟨by decide, by decide, ?_⟩
    intro i j hij hj
    omega
  · decide

theorem protect (b : Nat) :
    (∀ f, feasible 4372963 262377 f → stock f months ≤ b) ↔ 207893 ≤ b := by
  have hw : ∀ x ∈ months, x.1 ≤ 4372963 := by decide
  rw [guarantee _ _ _ (by decide) _ hw]
  have hs : stock (early 262377) months = 207893 := by decide
  rw [hs]

end Studies.WindowLoss
