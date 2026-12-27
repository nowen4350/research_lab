import Mathlib.Data.Nat.Basic

/-! A fleet is indexed by age, newest first. All values are nonnegative
whole ticks in a common scale. Only the first n coordinates are used. -/

namespace ResearchLab.Vintage

def mass (x : ℕ → ℕ) : ℕ → ℕ
  | 0 => 0
  | n + 1 => mass x n + x n

def service (x w : ℕ → ℕ) (n : ℕ) := mass (fun i => x i * w i) n

def newer (x y : ℕ → ℕ) (n : ℕ) : Prop :=
  ∀ k ≤ n, mass y k * mass x n ≤ mass x k * mass y n

def declines (w : ℕ → ℕ) (n : ℕ) : Prop :=
  ∀ i j, i ≤ j → j < n → w j ≤ w i

/-- Remove a common gain from every age without truncating a negative difference. -/
theorem floor_split (x w : ℕ → ℕ) (n r : ℕ) (floor : ∀ i < n, r ≤ w i) :
    service x w n = service x (fun i => w i - r) n + mass x n * r := by
  induction n with
  | zero => simp [service, mass]
  | succ n ih =>
    have a := ih (fun i hi => floor i (by omega))
    have b := congrArg (x n * ·) (Nat.sub_add_cancel (floor n (by omega)))
    rw [Nat.mul_add] at b
    unfold service at a ⊢
    simp only [mass, Nat.add_mul] at a ⊢
    omega

/-- The prefix comparison works for every nonincreasing gain, with any
fixed nonnegative scaling factors on the two samples. -/
theorem scaled (x y : ℕ → ℕ) (a b n : ℕ)
    (prefixes : ∀ k ≤ n, mass y k * a ≤ mass x k * b)
    (w : ℕ → ℕ) (hw : declines w n) :
    service y w n * a ≤ service x w n * b := by
  induction n generalizing w with
  | zero => simp [service, mass]
  | succ n ih =>
    have f : ∀ i < n + 1, w n ≤ w i := fun i hi => hw i n (by omega) (by omega)
    let rest := fun i => w i - w n
    have h := ih (fun k hk => prefixes k (by omega)) rest
      (fun i j hij hj => Nat.sub_le_sub_right (hw i j hij (by omega)) _)
    have drop : ∀ z, service z rest (n + 1) = service z rest n := by
      intro z
      simp [service, mass, rest]
    rw [floor_split y w _ (w n) f, floor_split x w _ (w n) f]
    change (service y rest (n+1) + _) * a ≤ (service x rest (n+1) + _) * b
    rw [drop, drop, Nat.add_mul, Nat.add_mul,
      Nat.mul_right_comm (mass y _) (w n) a, Nat.mul_right_comm (mass x _) (w n) b]
    exact Nat.add_le_add h (Nat.mul_le_mul_right _ (prefixes _ le_rfl))

def first (k i : ℕ) := if i < k then 1 else 0

theorem cutoff (x : ℕ → ℕ) (n k : ℕ) :
    service x (first k) n = mass x (min k n) := by
  induction n with
  | zero => simp [service, mass]
  | succ n ih =>
    unfold service at ih ⊢
    rw [mass, ih]
    by_cases hn : n < k
    · rw [Nat.min_eq_right (by omega), Nat.min_eq_right (by omega)]
      simp [first, hn, mass]
    · rw [Nat.min_eq_left (by omega), Nat.min_eq_left (by omega)]
      simp [first, hn]

/-- For positive fleets this characterizes the order of *per-machine* gains.
All prefix tests are necessary as well as sufficient. -/
theorem profiles (x y : ℕ → ℕ) (n : ℕ) :
    newer x y n ↔ ∀ w, declines w n →
      service y w n * mass x n ≤ service x w n * mass y n := by
  refine ⟨fun h => scaled x y _ _ n h, ?_⟩
  intro all k hk
  have mono : declines (first k) n := by
    intro i j hij _
    simp only [first]
    split_ifs <;> omega
  simpa only [cutoff, Nat.min_eq_left hk] using all _ mono

/-- Under a common per-machine increase in required service, if the
older fleet suffices, so does the newer one. -/
theorem covers {x y w : ℕ → ℕ} {n d : ℕ} (order : newer x y n)
    (hw : declines w n) (pos : 0 < mass y n) (enough : d * mass y n ≤ service y w n) :
    d * mass x n ≤ service x w n := by
  have h := Nat.le_trans (Nat.mul_le_mul_right (mass x n) enough) ((profiles x y n).mp order w hw)
  rw [Nat.mul_right_comm d] at h
  exact Nat.le_of_mul_le_mul_right h pos

theorem mass_le (x y : ℕ → ℕ) (n : ℕ) (h : ∀ i < n, x i ≤ y i) :
    mass x n ≤ mass y n := by
  induction n with
  | zero => simp [mass]
  | succ n ih =>
    exact Nat.add_le_add (ih (fun i hi => h i (by omega))) (h n (by omega))

/-- A sufficient check for interval counts, using outer bounds on the
prefixes and on the two denominators. For k=n the inequality is equality. -/
theorem envelope (x y xl xu yl yu : ℕ → ℕ) (n : ℕ)
    (xlo : ∀ k ≤ n, mass xl k ≤ mass x k) (xhi : mass x n ≤ mass xu n)
    (ylo : mass yl n ≤ mass y n) (yhi : ∀ k ≤ n, mass y k ≤ mass yu k)
    (check : ∀ k < n, mass yu k * mass xu n ≤ mass xl k * mass yl n) :
    newer x y n := by
  intro k hk
  by_cases h : k = n
  · subst k
    exact le_of_eq (Nat.mul_comm _ _)
  exact Nat.le_trans (Nat.mul_le_mul (yhi k hk) xhi)
    (Nat.le_trans (check k (by omega)) (Nat.mul_le_mul (xlo k hk) ylo))

/-- Total demand and service from surviving machines are in ticks. Each new
machine has strictly positive service capacity in the same units. -/
def need (demand survivor perNew : ℕ) := (demand - survivor + perNew - 1) / perNew

theorem sufficient (demand survivor perNew q : ℕ) (h : 0 < perNew) :
    need demand survivor perNew ≤ q ↔ demand ≤ survivor + q * perNew := by
  unfold need
  rw [← Nat.lt_succ_iff, Nat.div_lt_iff_lt_mul h, Nat.succ_mul]
  omega

end ResearchLab.Vintage
