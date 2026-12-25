import ResearchLab.Economics.BundledCounts

/-! The order records studied here all lack a usable offer count.
    Hold a matched parent's offer status fixed. Unmatched parents
    carry one unknown binary label apiece, shared by all their records. -/

namespace Studies.Vehicles
open ResearchLab.BundledCounts Finset

structure Table where
  parents : ℕ
  one : ℕ
  several : ℕ
  orders : ℕ
  weightOne : ℕ
  weightSeveral : ℕ
  deriving DecidableEq, Repr

def recent : Table := ⟨14180,5855,6806,1562885,537556,427458⟩
def older : Table := ⟨15781,6728,7275,1606783,390332,483638⟩

def needs (a : Table) : ℕ × ℕ :=
  (a.parents/2+1-a.one,a.orders/2+1-a.weightOne)

theorem both (a : Table) (x y : ℕ) :
    (a.parents < 2*(a.one+x) ∧ a.orders < 2*(a.weightOne+y)) ↔
    (needs a).1 ≤ x ∧ (needs a).2 ≤ y := by
  rw [majority,majority]
  rfl

theorem directions :
    recent.one < recent.several ∧ recent.weightSeveral < recent.weightOne ∧
    older.one < older.several ∧ older.weightOne < older.weightSeveral := by
  decide +kernel

theorem recent_targets : needs recent = (1236,243887) := by decide +kernel

/-- For the recent period, the weight of a heaviest block of 16
    falls short. All smaller choices consequently fall short too. -/
theorem few {ι : Type*} [DecidableEq ι] (w : ι → ℕ)
    (u top : Finset ι) (q : ℕ) (sub : top ⊆ u)
    (inside : ∀ i ∈ top, q ≤ w i) (outside : ∀ i ∈ u \ top, w i ≤ q)
    (n : top.card = 16) (mass : ∑ i ∈ top, w i = 242602) :
    ¬ ∃ t ⊆ u, t.card ≤ 16 ∧ recent.orders < 2*(recent.weightOne + ∑ i ∈ t, w i) := by
  simp_rw [majority, ← n]
  rw [possible w u top q _ sub inside outside, mass]
  decide +kernel

/-- Conversely this weight of the lightest 1,480 suffices. -/
theorem enough {ι : Type*} [DecidableEq ι] (w : ι → ℕ)
    (u low : Finset ι) (q : ℕ) (sub : low ⊆ u)
    (inside : ∀ i ∈ low, w i ≤ q) (outside : ∀ i ∈ u \ low, q ≤ w i)
    (n : low.card = 1480) (mass : ∑ i ∈ low, w i = 246230) :
    ∀ t ⊆ u, 1480 ≤ t.card → recent.orders < 2*(recent.weightOne + ∑ i ∈ t, w i) := by
  simp_rw [majority, ← n]
  rw [forced w u low q _ sub inside outside, mass]
  decide +kernel

theorem witnesses :
    recent.orders < 2*(recent.weightOne+249279) ∧
    ¬ recent.orders < 2*(recent.weightOne+242944) := by decide +kernel

end Studies.Vehicles
