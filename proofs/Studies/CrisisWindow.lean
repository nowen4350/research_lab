import ResearchLab.Economics.AccessDeal
import ResearchLab.Economics.PriorOrders
import Mathlib.Tactic.NormNum

/-! A hypothetical order in units of one device. Payoffs are present values.
These continuation expressions apply only while a contest is credible and
standalone service has not already passed the threshold. -/
namespace Studies.CrisisWindow
open ResearchLab.AccessDeal ResearchLab.PriorOrders
noncomputable section

def room (z : ℝ) (n : ℕ) := (n:ℝ)*z ≤ 54 ∧ (120-(n:ℝ))*z ≥ 108
def ready (z : ℝ) (n : ℕ) := 42 ≤ (12+(n:ℝ))*z
def band (z : ℝ) := 13 < 9*z ∧ 12*z < 42

def approved (z : ℝ) (n : ℕ) := room z n ∧
  (ready z n → Deal (9/20*n - 81) (107/20*n + 81 + 13/z) (2*n) 0)

def total (z : ℝ) (n : ℕ) :=
  29/5 * (n:ℝ) + if 42 ≤ (12+(n:ℝ))*z then 13/z else 0

def seller (z : ℝ) (n : ℕ) :=
  49/20 * (n:ℝ) - if 42 ≤ (12+(n:ℝ))*z then 81 else 0

def Chosen (score : ℝ → ℕ → ℝ) (z : ℝ) (n : ℕ) :=
  approved z n ∧ ∀ m, approved z m → score z m ≤ score z n

theorem quota {z : ℝ} (hz : 0 < z) (n : ℕ) :
    room z n ↔ (n:ℝ) ≤ limit 120 0 0 (108/z) := by
  rw [feasible, room]
  constructor <;> rintro ⟨a,b⟩
  · constructor <;> field_simp <;> linarith
  · field_simp at a b
    constructor <;> linarith

theorem trigger {z : ℝ} (hz : 0 < z) :
    (0 < 90*(1/10) - 13/z ∧ 12*z < 42) ↔ band z := by
  unfold band
  rw [sub_pos, div_lt_iff₀ hz]
  constructor <;> rintro ⟨a,b⟩ <;> constructor <;> linarith

theorem minimum {z : ℝ} (hz : 0 < z) (n : ℕ) :
    Deal (9/20*n - 81) (107/20*n + 81 + 13/z) (2*n) 0 ↔ 34 ≤ n := by
  have pos : 0 < 13/z := div_pos (by norm_num) hz
  have hq : 0 ≤ (n:ℝ) := Nat.cast_nonneg _
  rw [participation (by linarith) le_rfl]
  constructor
  · rintro ⟨_,_,a⟩
    by_contra! hn
    have h : (n:ℝ) ≤ 33 := by exact_mod_cast Nat.le_of_lt_succ hn
    linarith
  · intro hn
    have h : (34:ℝ) ≤ n := by exact_mod_cast hn
    exact ⟨by linarith,by linarith,by linarith⟩

theorem opening {z : ℝ} (h : band z) :
    (∃ n, approved z n ∧ ready z n) ↔ z ≤ 27/17 := by
  have hz : 0 < z := by linarith [h.1]
  constructor
  · rintro ⟨n,⟨r,a⟩,q⟩
    have n34 : (34:ℝ) ≤ n := by exact_mod_cast (minimum hz n).mp (a q)
    linarith only [mul_le_mul_of_nonneg_right n34 hz.le, r.1]
  · intro lim
    refine ⟨34, ⟨?_, fun _ => (minimum hz _).mpr le_rfl⟩, ?_⟩
    · norm_num [room]
      constructor <;> linarith [h.1]
    · norm_num [ready]
      linarith [h.1]

/-- Under joint choice, any approved ready order beats every unready one. -/
theorem joint_window {z : ℝ} {q : ℕ} (h : band z) (choice : Chosen total z q) :
    ¬ ready z q ↔ 27/17 < z := by
  have hz : 0 < z := by linarith [h.1]
  constructor
  · intro no
    by_contra! lim
    obtain ⟨n,a,b⟩ := (opening h).mpr lim
    have m := choice.2 n a
    unfold total at m
    unfold ready at b no
    rw [if_pos b, if_neg no] at m
    have smaller : (q:ℝ) < n := by
      by_contra! he
      exact no (b.trans (mul_le_mul_of_nonneg_right (by linarith) hz.le))
    linarith [div_pos (by norm_num : (0:ℝ) < 13) hz]
  · intro big qual
    exact not_le.mpr big ((opening h).mp ⟨q,choice.1,qual⟩)

/-- The seller can prefer an incomplete order even with a feasible full one. -/
theorem seller_window {z : ℝ} {q : ℕ} (h : band z) (choice : Chosen seller z q) :
    ¬ ready z q := by
  intro yes
  have lim := (opening h).mp ⟨q,choice.1,yes⟩
  have hz : 0 < z := by linarith [h.1]
  have no : ¬ ready z 14 := by norm_num [ready]; linarith
  have ok : approved z 14 := by
    refine ⟨?_,fun eq => (no eq).elim⟩
    norm_num [room]
    constructor <;> linarith [h.1]
  have m := choice.2 14 ok
  unfold seller at m
  unfold ready at yes no
  rw [if_pos yes, if_neg no] at m
  have small : (q:ℝ) < 38 := by
    by_contra! big
    linarith only [h.1, choice.1.1.1, mul_le_mul_of_nonneg_right big hz.le]
  norm_num at m
  linarith

theorem thresholds {b : ℝ} (hb : 0 ≤ b) :
    let u : ℝ := 9/20*33 - 81
    let v : ℝ := 107/20*33 + 81 + 13/(8/5)
    (Deal u v 66 b ↔ 3/20 ≤ b) ∧
    (49/20*14 ≤ best u v 66 b ↔ 689/20 ≤ b) ∧
    (best (9/20*14) (107/20*14) 28 b ≤ best u v 66 b ↔ 1627/20 ≤ b) := by
  dsimp
  rw [participation (by norm_num) hb]
  refine ⟨?_, ?_, ?_⟩
  · constructor
    · intro e
      linarith [e.2.2]
    · intro e
      exact ⟨by norm_num,by norm_num,by linarith⟩
  · rw [best, le_min_iff]
    constructor
    · intro e
      linarith [e.2]
    · intro e
      constructor <;> linarith
  · unfold best
    rw [le_min_iff, min_le_iff, min_le_iff]
    constructor
    · intro e
      rcases e.2 with x|x <;> linarith
    · intro e
      exact ⟨Or.inl (by norm_num), Or.inl (by linarith)⟩

theorem quiet {b : ℝ} (hb : 0 ≤ b) :
    Deal (9/20*36 - 90) (107/20*36 + 90) (2*36) b ↔ 9/5 ≤ b := by
  rw [participation (by norm_num) hb]
  constructor
  · intro h
    linarith [h.2.2]
  · intro h
    exact ⟨by norm_num,by norm_num,by linarith⟩
end

def comparison : List (String × List Nat) := [
    ("stakes", [90, 10, 13, 2, 10, 12, 42, 9, 20, 107, 20, 2]),
    ("threshold", [27, 17, 7, 2, 13, 9, 33, 34]),
    ("order", [36, 15, 36, 36, 33, 14, 33, 33, 33, 14]),
    ("short", [3, 20, 9, 5]),
    ("seller", [689, 20, 1627, 20])]
end Studies.CrisisWindow
