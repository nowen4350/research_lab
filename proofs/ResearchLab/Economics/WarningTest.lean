import Mathlib.Data.Rat.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

/-! Compare two probability tables on paired binary observations.
    Every calculation uses rational arithmetic. Losses are unnormalized
    because both models score the same rows. -/

namespace ResearchLab.WarningTest

def gain (base extra outcome : ℚ) : ℚ :=
  (base-outcome)^2 - (extra-outcome)^2

/-- When the true positive fraction crosses the halfway point between
    two forecasts their ordering by squared error reverses. -/
theorem switch (a b p : ℚ) :
    (1-p)*gain a b 0 + p*gain a b 1 = (a-b)*(a+b-2*p) := by
  unfold gain
  ring

/-- The empirical event rate is the unique minimizer at fixed support. -/
theorem optimum (p q : ℚ) :
    (1-p)*gain q p 0 + p*gain q p 1 = (q-p)^2 := by
  rw [switch]
  ring

structure Cell where
  base : ℚ
  extra : ℚ
  negative : ℕ
  positive : ℕ
  unknown : ℕ

def known (c : Cell) : ℚ :=
  c.negative * gain c.base c.extra 0 + c.positive * gain c.base c.extra 1

/-- x of the unobserved outcomes are positive. -/
def extend (c : Cell) (x : ℕ) : ℚ :=
  known c + ((c.unknown : ℚ)-x)*gain c.base c.extra 0 + x*gain c.base c.extra 1

theorem slope (c : Cell) {x y : ℕ} :
    extend c y - extend c x = ((y : ℚ)-x)*2*(c.extra-c.base) := by
  unfold extend gain
  ring

def low (c : Cell) := min (extend c 0) (extend c c.unknown)
def high (c : Cell) := max (extend c 0) (extend c c.unknown)

theorem limits (c : Cell) (x : ℕ) (h : x ≤ c.unknown) :
    low c ≤ extend c x ∧ extend c x ≤ high c := by
  have hx : (0 : ℚ) ≤ (x : ℚ) - (↑(0 : ℕ) : ℚ) := by simp
  have hy : (0 : ℚ) ≤ (c.unknown : ℚ) - x := sub_nonneg.mpr (by exact_mod_cast h)
  have h₁ := slope c (x := 0) (y := x)
  have h₂ := slope c (x := x) (y := c.unknown)
  unfold low high
  rcases le_total c.base c.extra with hb|hb
  · have h₃ := mul_nonneg (mul_nonneg hx (by norm_num : (0 : ℚ) ≤ 2)) (sub_nonneg.mpr hb)
    have h₄ := mul_nonneg (mul_nonneg hy (by norm_num : (0 : ℚ) ≤ 2)) (sub_nonneg.mpr hb)
    exact ⟨le_trans (min_le_left _ _) (by linarith),le_trans (by linarith) (le_max_right _ _)⟩
  · have h₃ := mul_nonpos_of_nonneg_of_nonpos (mul_nonneg hx (by norm_num : (0 : ℚ) ≤ 2))
      (sub_nonpos.mpr hb)
    have h₄ := mul_nonpos_of_nonneg_of_nonpos (mul_nonneg hy (by norm_num : (0 : ℚ) ≤ 2))
      (sub_nonpos.mpr hb)
    exact ⟨le_trans (min_le_right _ _) (by linarith),le_trans (by linarith) (le_max_left _ _)⟩

def total (f : Cell → ℚ) : List Cell → ℚ
  | [] => 0
  | c :: cs => f c + total f cs

/-- Assign separately within each cell. No assumption on how the observed
    and missing outcomes are related. -/
inductive Attains : List Cell → ℚ → Prop
  | nil : Attains [] 0
  | cons {c : Cell} {cs : List Cell} {x : ℕ} {v : ℚ} (h : x ≤ c.unknown)
      (rest : Attains cs v) : Attains (c::cs) (extend c x + v)

theorem bounds {cs : List Cell} {v : ℚ} (ok : Attains cs v) :
    total low cs ≤ v ∧ v ≤ total high cs := by
  induction ok with
  | nil => exact ⟨le_rfl,le_rfl⟩
  | @cons c _ x _ h _ ih =>
    exact ⟨add_le_add (limits c x h).1 ih.1,add_le_add (limits c x h).2 ih.2⟩

theorem sharp (cs : List Cell) :
    Attains cs (total low cs) ∧ Attains cs (total high cs) := by
  induction cs with
  | nil => exact ⟨.nil,.nil⟩
  | cons c cs ih =>
    simp only [total,low,high]
    rcases le_total (extend c 0) (extend c c.unknown) with h|h
    · rw [min_eq_left h,max_eq_right h]
      exact ⟨.cons (Nat.zero_le _) ih.1,.cons le_rfl ih.2⟩
    · rw [min_eq_right h,max_eq_left h]
      exact ⟨.cons le_rfl ih.1,.cons (Nat.zero_le _) ih.2⟩

theorem always_better (cs : List Cell) :
    (∀ v, Attains cs v → 0 < v) ↔ 0 < total low cs :=
  ⟨fun h => h _ (sharp cs).1,fun h _ ok => h.trans_le (bounds ok).1⟩

theorem always_worse (cs : List Cell) :
    (∀ v, Attains cs v → v < 0) ↔ total high cs < 0 :=
  ⟨fun h => h _ (sharp cs).2,fun h _ ok => (bounds ok).2.trans_lt h⟩

/-- Negative, positive and missing outcomes in one cell. -/
abbrev Counts := ℕ × ℕ × ℕ

/-- Add one event of either kind to estimate each training proportion. -/
def train (times drops : ℕ) : ℚ := (↑drops+1)/(↑times+2)

def scored (trainHere trainOther test : Counts) : Cell :=
  let obs := trainHere.1+trainHere.2.1
  let p := train (obs+trainOther.1+trainOther.2.1) (trainHere.2.1+trainOther.2.1)
  let q := train obs trainHere.2.1
  ⟨p,q,test.1,test.2.1,test.2.2⟩

/-- Compare a pooled prediction with the two separate predictions in each
    stratum of a two-by-two design. Malformed inputs give no rows. -/
def applyModel : List Counts → List Counts → List Cell
  | [a,b,c,d], [w,x,y,z] => [scored a b w,scored b a x,scored c d y,scored d c z]
  | _,_ => []

end ResearchLab.WarningTest
