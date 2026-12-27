import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! A costly change of outside option creates a transfer problem.
Quotes and security backing are distinct. All figures are present values. -/

namespace ResearchLab.AccessDeal
noncomputable section

/-- Home and foreign gains relative to the refusal continuation, before payment.
Maximum cash c and secured future transfer b. No unsecured promise has value. -/
def Deal (u v c b : ℝ) : Prop :=
  ∃ x y : ℝ, 0 ≤ x ∧ x ≤ c ∧ 0 ≤ y ∧ y ≤ b ∧ 0 ≤ u+x+y ∧ 0 ≤ v-x-y

theorem interval {u v c b : ℝ} (hc : 0 ≤ c) (hb : 0 ≤ b) :
    Deal u v c b ↔ max 0 (-u) ≤ min v (c+b) := by
  rw [max_le_iff, le_min_iff, le_min_iff]
  constructor
  · rintro ⟨x,y,hx,xc,hy,yb,g,h⟩
    exact ⟨⟨by linarith, by linarith⟩, by constructor <;> linarith⟩
  · rintro ⟨⟨hv,_⟩,hu,hd⟩
    by_cases h : 0 ≤ u
    · exact ⟨0,0,le_rfl,hc,le_rfl,hb,by linarith,by linarith⟩
    rcases le_total (-u) c with e|e
    · exact ⟨-u,0,by linarith,e,le_rfl,hb,by linarith,by linarith⟩
    · exact ⟨c,-u-c,hc,le_rfl,by linarith,by linarith,by linarith,by linarith⟩

theorem participation {u v c b : ℝ} (hc : 0 ≤ c) (hb : 0 ≤ b) :
    Deal u v c b ↔ 0 ≤ v ∧ 0 ≤ u+v ∧ 0 ≤ u+c+b := by
  rw [interval hc hb, max_le_iff, le_min_iff, le_min_iff]
  constructor
  · rintro ⟨⟨h,_⟩,a,d⟩
    exact ⟨h,by linarith,by linarith⟩
  · rintro ⟨h,a,d⟩
    exact ⟨⟨h,by linarith⟩,by linarith,by linarith⟩

/-- A common rent change cancels in joint welfare. The incumbent can veto a
positive-sum exchange if the maximum credible compensation is too small. -/
theorem shift {u v c b d : ℝ} (hc : 0 ≤ c) (hb : 0 ≤ b)
    (buyer : 0 ≤ v+d) (surplus : 0 ≤ u+v) :
    Deal (u-d) (v+d) c b ↔ d ≤ u+c+b := by
  rw [participation hc hb]
  exact ⟨fun h => by linarith [h.2.2], fun h => ⟨buyer,by linarith,by linarith⟩⟩

/-- Largest home payoff when the parties can make an offer. -/
def best (u v c b : ℝ) := min (u+v) (u+c+b)

theorem maximum {u v c b : ℝ} (hc : 0 ≤ c) (hb : 0 ≤ b)
    (ok : Deal u v c b) :
    (∃ x y : ℝ, 0 ≤ x ∧ x ≤ c ∧ 0 ≤ y ∧ y ≤ b ∧ 0 ≤ v-x-y ∧
      u+x+y = best u v c b) ∧
    (∀ x y : ℝ, x ≤ c → y ≤ b → 0 ≤ v-x-y → u+x+y ≤ best u v c b) := by
  have hv := ((participation hc hb).mp ok).1
  constructor
  · rcases le_total v (c+b) with small|large
    · rw [best, min_eq_left (by linarith)]
      rcases le_total v c with h|h
      · exact ⟨v,0,hv,h,le_rfl,hb,by linarith,by ring⟩
      · exact ⟨c,v-c,hc,le_rfl,by linarith,by linarith,by linarith,by ring⟩
    · rw [best, min_eq_right (by linarith)]
      exact ⟨c,b,hc,le_rfl,hb,le_rfl,by linarith,rfl⟩
  · intro x y hx hy h
    exact le_min (by linarith) (by linarith)

/-- Improving the receipt cap on a large order also has to cover the
incumbent's alternative. With a favorable tie, this is the exact new line. -/
theorem prefer {u v c b a : ℝ} (hc : 0 ≤ c) (hb : 0 ≤ b)
    (hv : 0 ≤ v) (ha : 0 ≤ a) :
    (Deal u v c b ∧ a ≤ best u v c b) ↔ a ≤ u+v ∧ a-u-c ≤ b := by
  rw [participation hc hb, best, le_min_iff]
  constructor
  · rintro ⟨_,x,y⟩
    exact ⟨x,by linarith⟩
  · rintro ⟨x,y⟩
    exact ⟨⟨hv,by linarith,by linarith⟩,x,by linarith⟩

end
end ResearchLab.AccessDeal
