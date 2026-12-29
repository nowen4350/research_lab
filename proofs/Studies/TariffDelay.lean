import ResearchLab.Economics.InverseChoice
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Ring

/-! C₀, C₁ and C₂ are expected continuation losses conditional on each
alternative, including subsequent strategic responses. All three moves
must be feasible. Benefits are linear in pressure 0, 1/2 and 1. -/
namespace Studies.TariffDelay

def best (a d f b : ℝ) : Prop := -a ≤ b / 2 - d ∧ b - f ≤ b / 2 - d

theorem interval (a d f b : ℝ) :
    best a d f b ↔ 2 * (d - a) ≤ b ∧ b ≤ 2 * (f - d) := by
  unfold best
  constructor <;> rintro ⟨h, k⟩ <;> constructor <;> linarith

theorem possible (a d f : ℝ) : (∃ b, best a d f b) ↔ 2*d ≤ a + f := by
  constructor
  · rintro ⟨b, h⟩
    obtain ⟨h₁, h₂⟩ := (interval a d f b).mp h
    linarith
  · intro h
    exact ⟨f - a, (interval _ _ _ _).mpr ⟨by linarith, by linarith⟩⟩

/-- An actual endpoint, rather than a lottery, beats waiting for each b.
Only these sides of the continuation error bars matter. -/
theorem reject (a d f b e x y z : ℝ)
    (ha : x ≤ a + e) (hd : d - e ≤ y) (hf : z ≤ f + e)
    (h : a + f + 4*e < 2*d) : b/2 - y < -x ∨ b/2 - y < b - z := by
  apply ResearchLab.InverseChoice.better_alternative _ _ _ (1/2) (by norm_num) (by norm_num)
  linarith

/-- A common planning benefit can support waiting across the entire box
only when the worst joint endpoints can support it. -/
theorem robust (a d f e : ℝ) (he : 0 ≤ e) :
    (∃ b, ∀ x y z : ℝ, |x-a| ≤ e → |y-d| ≤ e → |z-f| ≤ e → best x y z b)
    ↔ 2*d + 4*e ≤ a + f := by
  constructor
  · rintro ⟨b, h⟩
    have h' := h (a-e) (d+e) (f-e) (abs_le.mpr ⟨by linarith, by linarith⟩)
      (abs_le.mpr ⟨by linarith, by linarith⟩) (abs_le.mpr ⟨by linarith, by linarith⟩)
    obtain ⟨l, r⟩ := (interval _ _ _ _).mp h'
    linarith
  · intro h
    refine ⟨f-a, ?_⟩
    intro x y z hx hy hz
    obtain ⟨l, _⟩ := abs_le.mp hx
    obtain ⟨_, m⟩ := abs_le.mp hy
    obtain ⟨r, _⟩ := abs_le.mp hz
    apply (interval _ _ _ _).mpr
    constructor <;> linarith

/-- At the last simultaneous move, gaps a,b are the extra losses from
an uncovered A,B over a match. The sender's mixing probability on A
makes the recipient indifferent between covering A and covering B. -/
theorem indifferent (a b : ℚ) (ha : 0 < a) (hb : 0 < b) :
    (b / (a+b)) * a = (1 - b / (a+b)) * b := by
  have h : a + b ≠ 0 := ne_of_gt (add_pos ha hb)
  field_simp
  ring

/-- Higher loss for an uncovered A lowers the probability of targeting A
in that interior mix. Other gaps and the continuation are held fixed. -/
theorem inversion (a c b : ℚ) (ha : 0 < a) (hb : 0 < b) (hc : a < c) :
    b / (c+b) < b / (a+b) := by
  exact div_lt_div_of_pos_left hb (add_pos ha hb) (by linarith)

end Studies.TariffDelay
