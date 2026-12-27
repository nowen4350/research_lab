import Std.Tactic

/-! Cumulative receipts in whole units. Quantities can be stored without loss.
Classify a receipt by exactly one of two disjoint sets of firms. -/
namespace ResearchLab.Attribution

abbrev Curve (n : Nat) := Fin (n+1) → Nat

def rising {n : Nat} (q : Curve n) : Prop :=
  ∀ i j, i ≤ j → q i ≤ q j

variable {n : Nat} (q a b : Curve n)

/-- There is an assignment of exactly k to b across the full window. -/
def split (k : Nat) : Prop :=
  ∃ x y : Curve n, rising x ∧ rising y ∧ y (Fin.last n) = k ∧
    ∀ i, x i + y i = q i ∧ x i ≤ a i ∧ y i ≤ b i

theorem necessary {k : Nat} (p : split q a b k) :
    k ≤ q (Fin.last n) ∧ ∀ i, q i ≤ a i + k := by
  obtain ⟨x,y,_,hy,hk,h⟩ := p
  constructor
  · have := h (Fin.last n)
    omega
  · intro i
    have := h i
    have := hy i (Fin.last n) (Fin.le_last i)
    omega

/-- When pool b can cover the whole schedule, assign it the first k units.
All older stocks and shipments already en route belong in a or b explicitly. -/
theorem attainable (hq : rising q) (hb : ∀ i, q i ≤ b i) (k : Nat) :
    split q a b k ↔ k ≤ q (Fin.last n) ∧ ∀ i, q i ≤ a i + k := by
  constructor
  · exact necessary q a b
  · rintro ⟨hk,ha⟩
    refine ⟨fun i => q i - k,fun i => min k (q i),?_,?_,?_,?_⟩
    · intro i j hij
      exact Nat.sub_le_sub_right (hq i j hij) _
    · intro i j hij
      change min k (q i) ≤ min k (q j)
      have := hq i j hij
      omega
    · exact Nat.min_eq_left hk
    · intro i
      have := ha i
      have := hb i
      dsimp
      omega

theorem unidentified (hq : rising q) (ha : ∀ i, q i ≤ a i) (hb : ∀ i, q i ≤ b i)
    (k : Nat) : split q a b k ↔ k ≤ q (Fin.last n) := by
  rw [attainable q a b hq hb]
  exact ⟨And.left, fun h => ⟨h,fun i => Nat.le_trans (ha i) (Nat.le_add_right _ _)⟩⟩

end ResearchLab.Attribution
