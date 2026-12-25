import ResearchLab.Economics.Replacement

/-! Pooling two product classes saves stock when peaks differ.
A pooled plan permits at least the sum of the separate receipts.
Both class calendars must have the same number of periods. -/
namespace ResearchLab.Pooling
open ResearchLab.Replacement

def together : List Period → List Period → List Period → Prop
  | [], [], [] => True
  | a :: x, b :: y, c :: z =>
      c.due = a.due + b.due ∧ a.arrives + b.arrives ≤ c.arrives ∧ together x y z
  | _, _, _ => False

theorem subadditive (x y z : List Period) (h : together x y z) :
    reserve z ≤ reserve x + reserve y := by
  induction x generalizing y z with
  | nil => cases y <;> cases z <;> simp_all [together,reserve]
  | cons a x ih =>
    cases y with
    | nil => cases z <;> simp [together] at h
    | cons b y =>
      cases z with
      | nil => simp [together] at h
      | cons c z =>
        obtain ⟨hd,hs,hr⟩ := h
        have tail := ih y z hr
        simp only [reserve]
        omega

theorem pooling (x y z : List Period) (h : together x y z) (s t : Nat) :
    missed (s+t) z ≤ missed s x + missed t y := by
  have b := subadditive _ _ _ h
  simp only [gap]
  omega

end ResearchLab.Pooling
