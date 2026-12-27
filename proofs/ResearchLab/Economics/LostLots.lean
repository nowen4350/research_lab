import Std.Tactic

/-! With a known total loss and unknown allocation across units, stock
requirements are sharp at two schedules. Number eligible units by arrival. -/

namespace ResearchLab.LostLots

/-- f i counts unavailable units among the first i of n. Exactly k are lost. -/
def feasible (n k : Nat) (f : Nat → Nat) : Prop :=
  f 0 = 0 ∧ f n = k ∧ ∀ i j, i ≤ j → j ≤ n → f i ≤ f j ∧ f j ≤ f i + (j - i)

def early (k i : Nat) := min i k
def late (n k i : Nat) := k - (n - i)

theorem ends (n k : Nat) (h : k ≤ n) :
    feasible n k (early k) ∧ feasible n k (late n k) := by
  unfold feasible early late
  constructor <;> refine ⟨by omega, by omega, ?_⟩ <;> intro i j hij hj <;> omega

theorem bounds {n k : Nat} {f : Nat → Nat} (hf : feasible n k f)
    (i : Nat) (hi : i ≤ n) : late n k i ≤ f i ∧ f i ≤ early k i := by
  obtain ⟨h0, hn, h⟩ := hf
  have h1 := h 0 i (Nat.zero_le _) hi
  have h2 := h i n hi (Nat.le_refl _)
  unfold late early
  omega

/-- Each deadline records eligible cumulative arrivals and the surplus before loss.
Assume all goods can be carried and each surplus is nonnegative. -/
def stock (f : Nat → Nat) : List (Nat × Nat) → Nat
  | [] => 0
  | (i, s) :: rest => max (f i - s) (stock f rest)

theorem bracket {n k : Nat} {f : Nat → Nat} (hf : feasible n k f)
    (ds : List (Nat × Nat)) (within : ∀ x ∈ ds, x.1 ≤ n) :
    stock (late n k) ds ≤ stock f ds ∧ stock f ds ≤ stock (early k) ds := by
  induction ds with
  | nil => simp [stock]
  | cons x xs ih =>
    obtain ⟨i,s⟩ := x
    have hx := bounds hf i (within (i,s) (by simp))
    have ht := ih (fun x h => within x (by simp [h]))
    simp only [stock]
    omega

/-- The earliest losses are possible, so the upper bound is necessary too. -/
theorem guarantee (n k b : Nat) (h : k ≤ n)
    (ds : List (Nat × Nat)) (within : ∀ x ∈ ds, x.1 ≤ n) :
    (∀ f, feasible n k f → stock f ds ≤ b) ↔ stock (early k) ds ≤ b := by
  exact ⟨fun hall => hall _ (ends n k h).1,
    fun he _ hf => Nat.le_trans (bracket hf ds within).2 he⟩

end ResearchLab.LostLots
