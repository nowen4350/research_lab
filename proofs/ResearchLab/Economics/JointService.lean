import ResearchLab.Economics.Exposure

/-! Two service conditions in the same population. Inputs are counts
or a common grid of probability ticks. Each stratum may have its own
unknown marginal rates and dependence. No dependence restriction between
different alternatives. -/
namespace ResearchLab.JointService
open ResearchLab.Exposure

structure Window where
  n : ℕ
  a : ℕ
  b : ℕ
  A : ℕ
  B : ℕ
  ha : a ≤ A
  hb : b ≤ B
  hA : A ≤ n
  hB : B ≤ n

def low (w : Window) := w.a + w.b - w.n

def high (w : Window) := min w.A w.B

def possible (w : Window) (x : ℕ) : Prop :=
  ∃ a b, w.a ≤ a ∧ a ≤ w.A ∧ w.b ≤ b ∧ b ≤ w.B ∧ Table w.n a b x

theorem ordered (w : Window) : low w ≤ high w := by
  obtain ⟨n,a,b,A,B,_,_,_,_⟩ := w
  simp only [low,high]
  omega

theorem band (w : Window) (x : ℕ) :
    possible w x ↔ low w ≤ x ∧ x ≤ high w := by
  obtain ⟨n,a,b,A,B,_,_,_,_⟩ := w
  unfold possible low high
  dsimp only
  constructor
  · rintro ⟨u,v,_,_,_,_,hx⟩
    rw [joint _ _ _ _ (by omega),interval] at hx
    omega
  · intro h
    refine ⟨max a x,max b x,by omega,by omega,by omega,by omega,?_⟩
    rw [joint _ _ _ _ (by omega),interval]
    omega

def lower : List Window → ℕ
  | [] => 0
  | w :: ws => low w + lower ws

def upper : List Window → ℕ
  | [] => 0
  | w :: ws => high w + upper ws

def total : List Window → ℕ → Prop
  | [], x => x = 0
  | w :: ws, x => ∃ i j, possible w i ∧ total ws j ∧ i+j=x

theorem order (ws : List Window) : lower ws ≤ upper ws := by
  induction ws with
  | nil => exact le_rfl
  | cons w ws ih => exact Nat.add_le_add (ordered w) ih

/-- Complete characterization of the aggregate including attainability.
One can choose a different joint table separately at every seed. -/
theorem sharp (ws : List Window) (x : ℕ) :
    total ws x ↔ lower ws ≤ x ∧ x ≤ upper ws := by
  induction ws generalizing x with
  | nil => simp [total,lower,upper]
  | cons w ws ih =>
    rw [total,lower,upper]
    have h := ordered w
    have g := order ws
    constructor
    · rintro ⟨a,b,s,t,e⟩
      rw [band] at s
      rw [ih] at t
      omega
    · intro c
      let a := max (low w) (x - upper ws)
      refine ⟨a,x-a,(band w a).mpr ?_,(ih _).mpr ?_,?_⟩ <;> unfold a <;> omega

theorem robust (left right : List Window) :
    (∀ a b, total left a → total right b → b < a) ↔ upper right < lower left := by
  constructor
  · intro h
    exact h _ _ ((sharp _ _).mpr ⟨le_rfl,order left⟩)
      ((sharp _ _).mpr ⟨order right,le_rfl⟩)
  · intro h a b ha hb
    exact lt_of_le_of_lt ((sharp _ _).mp hb).2
      (lt_of_lt_of_le h ((sharp _ _).mp ha).1)

theorem guarantee (ws : List Window) (k : ℕ) :
    (∀ a, total ws a → k ≤ a) ↔ k ≤ lower ws := by
  constructor
  · intro h
    exact h _ ((sharp _ _).mpr ⟨le_rfl,order ws⟩)
  · intro h a ha
    exact Nat.le_trans h ((sharp _ _).mp ha).1

def pool (u v : Window) : Window where
  n := u.n+v.n
  a := u.a+v.a
  b := u.b+v.b
  A := u.A+v.A
  B := u.B+v.B
  ha := Nat.add_le_add u.ha v.ha
  hb := Nat.add_le_add u.hb v.hb
  hA := Nat.add_le_add u.hA v.hA
  hB := Nat.add_le_add u.hB v.hB

theorem blur (u v : Window) :
    low (pool u v) ≤ low u+low v ∧ high u+high v ≤ high (pool u v) := by
  simp only [low,high,pool]
  omega

/-- Scaling by a common positive integer preserves the endpoints exactly. -/
def weight (m : ℕ) (u : Window) : Window where
  n := m*u.n
  a := m*u.a
  b := m*u.b
  A := m*u.A
  B := m*u.B
  ha := Nat.mul_le_mul_left _ u.ha
  hb := Nat.mul_le_mul_left _ u.hb
  hA := Nat.mul_le_mul_left _ u.hA
  hB := Nat.mul_le_mul_left _ u.hB

theorem scale (m : ℕ) (w : Window) :
    low (weight m w) = m*low w ∧ high (weight m w) = m*high w := by
  simp only [low,high,weight,Nat.mul_sub_left_distrib,Nat.mul_add]
  rcases le_total w.A w.B with h|h
  · rw [min_eq_left h,min_eq_left (Nat.mul_le_mul_left _ h)]
    exact ⟨trivial,rfl⟩
  · rw [min_eq_right h,min_eq_right (Nat.mul_le_mul_left _ h)]
    exact ⟨trivial,rfl⟩

end ResearchLab.JointService
