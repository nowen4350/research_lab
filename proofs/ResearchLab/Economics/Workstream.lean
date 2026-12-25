import ResearchLab.Economics.Exposure

/-! Quantities are interchangeable, accepted whole units in one window.
    Different leaves have disjoint budgets. A common resource belongs once
    above its users. No calendar or selling-price assumption is implicit. -/

namespace ResearchLab.Workstream

inductive Plan (ι : Type*) where
  | unit (name : ι)
  | both (a b : Plan ι)
  | pool (a b : Plan ι)
  | batch (size : ℕ) (a : Plan ι)

variable {ι : Type*}

def volume (cap : ι → ℕ) : Plan ι → ℕ
  | .unit i => cap i
  | .both a b => min (volume cap a) (volume cap b)
  | .pool a b => volume cap a + volume cap b
  | .batch k a => volume cap a / (k+1)

/-- One positive recipe size per batch. A minimum of one input is built in. -/
def deliver (cap : ι → ℕ) : Plan ι → ℕ → Prop
  | .unit i, d => d ≤ cap i
  | .both a b, d => deliver cap a d ∧ deliver cap b d
  | .pool a b, d => ∃ x y, deliver cap a x ∧ deliver cap b y ∧ x+y=d
  | .batch k a, d => deliver cap a (d*(k+1))

theorem feasible (cap : ι → ℕ) (t : Plan ι) (d : ℕ) :
    deliver cap t d ↔ d ≤ volume cap t := by
  induction t generalizing d with
  | unit => rfl
  | both a b ia ib => simp only [deliver, volume, ia, ib, Nat.le_min]
  | pool a b ia ib =>
    simp only [deliver, volume, ia, ib]
    rw [← Exposure.possible]
    constructor
    · rintro ⟨x,y,hx,hy,e⟩
      exact ⟨x,hx,y,hy,e⟩
    · rintro ⟨x,hx,y,hy,e⟩
      exact ⟨x,y,hx,hy,e⟩
  | batch k a ih =>
    rw [deliver, volume, ih, Nat.le_div_iff_mul_le (Nat.succ_pos k)]

theorem attained (cap : ι → ℕ) (t : Plan ι) : deliver cap t (volume cap t) :=
  (feasible ..).mpr le_rfl

theorem improve (t : Plan ι) {lo hi : ι → ℕ} (h : ∀ i, lo i ≤ hi i) :
    volume lo t ≤ volume hi t := by
  induction t with
  | unit i => exact h i
  | both a b ia ib => simp only [volume]; omega
  | pool a b ia ib => exact Nat.add_le_add ia ib
  | batch k a ih => exact Nat.div_le_div_right ih

/-- Endpoint test for a box of uncertainty. It includes the joint lower corner.
    Existence of a plan for each realization allows reassignment after observing it. -/
theorem robust (t : Plan ι) (d : ℕ) (lo hi : ι → ℕ) (h : ∀ i, lo i ≤ hi i) :
    (∀ cap : ι → ℕ, (∀ i, lo i ≤ cap i ∧ cap i ≤ hi i) → deliver cap t d) ↔
      d ≤ volume lo t := by
  constructor
  · exact fun all => (feasible ..).mp (all lo (fun i => ⟨le_rfl, h i⟩))
  · exact fun hd cap hc => (feasible ..).mpr
      (Nat.le_trans hd (improve t (fun i => (hc i).1)))

/-- One adjustable branch, surrounded by other, fixed activities.
    The hole can stand for the entire output of another tree. -/
inductive Setting where
  | here
  | plus (other : ℕ) (sub : Setting)
  | limit (other : ℕ) (sub : Setting)
  | recipe (k : ℕ) (sub : Setting)

def output : Setting → ℕ → ℕ
  | .here, x => x
  | .plus b a, x => output a x + b
  | .limit b a, x => min (output a x) b
  | .recipe k a, x => output a x / (k+1)

/-- Work backward from the acceptance target. none means that no increase
    confined to the selected activity can deliver the requested quantity. -/
def required : Setting → ℕ → Option ℕ
  | .here, d => some d
  | .plus b a, d => required a (d-b)
  | .limit b a, d => if d ≤ b then required a d else none
  | .recipe k a, d => required a (d*(k+1))

theorem inverse (s : Setting) (d x : ℕ) :
    d ≤ output s x ↔ ∃ r, required s d = some r ∧ r ≤ x := by
  induction s generalizing d with
  | here => simp [output, required]
  | plus b a ih => simpa only [output, required, Nat.sub_le_iff_le_add] using ih (d-b)
  | limit b a ih =>
    by_cases hb : d ≤ b
    · simp [output, required, Nat.le_min, hb, ih]
    · simp [output, required, Nat.le_min, hb]
  | recipe k a ih =>
    rw [required, output, Nat.le_div_iff_mul_le (Nat.succ_pos k), ih]

theorem exhausted (s : Setting) (d : ℕ) :
    required s d = none ↔ ∀ x, output s x < d := by
  constructor
  · intro h x
    exact lt_of_not_ge (fun hx => by
      obtain ⟨r,e,_⟩ := (inverse ..).mp hx
      simp [h] at e)
  · intro h
    cases e : required s d with
    | none => rfl
    | some r => exact False.elim ((Nat.not_le_of_lt (h r)) ((inverse ..).mpr ⟨r,e,le_rfl⟩))

theorem increment (s : Setting) (d r x extra : ℕ) (h : required s d = some r) :
    d ≤ output s (x+extra) ↔ r-x ≤ extra := by
  rw [inverse]
  simp only [h, Option.some.injEq]
  constructor
  · rintro ⟨y,hy,hle⟩
    omega
  · exact fun he => ⟨r,rfl,by omega⟩

end ResearchLab.Workstream
