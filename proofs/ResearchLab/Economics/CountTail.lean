import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

/-! Partial identification of a tail from the mean of a bounded count.
A finite lottery is a tree of binary mixtures. The leaves specify
counts in {0,...,n}. No independence or common success probability. -/
namespace ResearchLab.CountTail

/-- m is the expected count and p is the probability of more than k.
    Mixing a right branch of weight t with the left branch preserves
    both summaries. An atom of any count is allowed. -/
inductive Attains (n k : ℕ) : ℝ → ℝ → Prop where
  | atom (i : ℕ) (hi : i ≤ n) : Attains n k i (if k < i then 1 else 0)
  | mix {x y u v : ℝ} (t : ℝ) (lo : 0 ≤ t) (hi : t ≤ 1)
      (a : Attains n k x u) (b : Attains n k y v) :
      Attains n k ((1-t)*x+t*y) ((1-t)*u+t*v)

variable {n k : ℕ} {m p : ℝ}

/-- Even if the count and all underlying individual choices are dependent,
    the smallest winning count is k+1 and the largest losing one is k. -/
theorem bounds (h : Attains n k m p) :
    0 ≤ p ∧ p ≤ 1 ∧ (k+1:ℝ)*p ≤ m ∧ m ≤ (1-p)*k+p*n := by
  induction h with
  | atom i hi =>
    by_cases w : k < i
    · rw [if_pos w]
      have low : (k:ℝ)+1 ≤ i := by exact_mod_cast (show k+1 ≤ i from w)
      have high : (i:ℝ) ≤ n := by exact_mod_cast hi
      simp [low,high]
    · rw [if_neg w]
      have high : (i:ℝ) ≤ k := by exact_mod_cast (le_of_not_gt w)
      simp [high]
  | @mix x y u v t lo hi _ _ ha hb =>
    have ht : 0 ≤ 1-t := sub_nonneg.mpr hi
    exact ⟨add_nonneg (mul_nonneg ht ha.1) (mul_nonneg lo hb.1),
      by linarith [mul_le_mul_of_nonneg_left ha.2.1 ht, mul_le_mul_of_nonneg_left hb.2.1 lo],
      by linarith [mul_le_mul_of_nonneg_left ha.2.2.1 ht, mul_le_mul_of_nonneg_left hb.2.2.1 lo],
      by linarith [mul_le_mul_of_nonneg_left ha.2.2.2 ht, mul_le_mul_of_nonneg_left hb.2.2.2 lo]⟩

/-- Interpolate between expectations at the same probability. -/
theorem between {x y : ℝ} (low : Attains n k x p) (high : Attains n k y p)
    (a : x ≤ m) (b : m ≤ y) : Attains n k m p := by
  rcases (le_trans a b).eq_or_lt with eq | lt
  · rw [show m = x by linarith]
    exact low
  have pos : 0 < y-x := sub_pos.mpr lt
  let t := (m-x)/(y-x)
  have h0 : 0 ≤ t := div_nonneg (sub_nonneg.mpr a) pos.le
  have h1 : t ≤ 1 := (div_le_one pos).mpr (by linarith)
  have r := Attains.mix t h0 h1 low high
  have e : (1-t)*x + t*y = m := by
    dsimp [t]
    field_simp
    ring
  rwa [e,show (1-t)*p+t*p = p by ring] at r

/-- Every intermediate mean is realized by mixing at most four counts.
    This gives the *entire* set of tail probabilities at any fixed mean. -/
theorem sharp (h : k < n) :
    Attains n k m p ↔ 0 ≤ p ∧ p ≤ 1 ∧ (k+1:ℝ)*p ≤ m ∧ m ≤ (1-p)*k+p*n := by
  refine ⟨bounds, fun ⟨lo,hi,a,b⟩ => between ?_ ?_ a b⟩
  · have lower := Attains.mix p lo hi (Attains.atom (k:=k) 0 (Nat.zero_le n))
      (Attains.atom (k:=k) (k+1) h)
    simpa [mul_comm] using lower
  · have upper := Attains.mix p lo hi (Attains.atom (k:=k) k h.le) (Attains.atom (k:=k) n le_rfl)
    simpa [h] using upper

end ResearchLab.CountTail
