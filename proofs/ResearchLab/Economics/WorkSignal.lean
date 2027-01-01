import ResearchLab.Economics.WorkResponse

/-!
A planner can choose a progress path after a bounded-error measurement.
The hidden response stays fixed. There is no further feedback. Loss is
excess time relative to knowing the response when the schedule is chosen.
-/
noncomputable section
namespace ResearchLab.WorkSignal
open CoupledWork WorkResponse

/-- Score in units of D. Both endpoints and all interior choices are attainable. -/
def Feasible (f : ℝ → ℝ) : Prop := ∀ m, Complete shape (D*f m)

def regret (s a : ℝ) := |s| + s*a

/-- Error e is measured in the same units as time per job. m has the
known linear part subtracted, and q is the tested completion fraction. -/
def Protect (q e loss : ℝ) : Prop :=
  ∃ f, Feasible f ∧ ∀ s : ℝ, |s| ≤ 1 → ∀ m : ℝ, |m-shape q*s| ≤ e →
    regret s (f m) ≤ loss

theorem feasible_iff (f : ℝ → ℝ) : Feasible f ↔ ∀ m, |f m| ≤ 1 := by
  have hp : 0 < D := by norm_num [D]
  unfold Feasible
  simp only [scores, abs_mul, abs_of_pos hp]
  exact forall_congr' (fun m => by constructor <;> intro h <;> nlinarith)

theorem cost_of_rule {f : ℝ → ℝ} (h : Feasible f) (m s : ℝ) :
    Complete (value s) ((3-D*|s|) + D*regret s (f m)) := by
  unfold value
  convert clock (h m) s using 1
  unfold time regret
  ring

/-- Two states can generate the very same observation. -/
theorem indistinguishable {q e loss t : ℝ} (p : Protect q e loss) (ht : t ∈ UnitI)
    (same : |shape q| * t ≤ e) : t ≤ loss := by
  obtain ⟨f,_,h⟩ := p
  have l := h t (by rw [abs_of_nonneg ht.1];exact ht.2) 0 (by
    rw [zero_sub,abs_neg,abs_mul,abs_of_nonneg ht.1]; exact same)
  have u := h (-t) (by rw [abs_neg,abs_of_nonneg ht.1];exact ht.2) 0 (by
    rw [zero_sub,abs_neg,abs_mul,abs_neg,abs_of_nonneg ht.1];exact same)
  unfold regret at l u
  rw [abs_of_nonneg ht.1] at l
  rw [abs_neg,abs_of_nonneg ht.1] at u
  linarith

def hedge (e m : ℝ) := if m ≤ -e then 1 else if e ≤ m then -1 else -m/e

theorem hedge_range {e : ℝ} (he : 0 < e) (m : ℝ) : |hedge e m| ≤ 1 := by
  unfold hedge
  split_ifs
  · norm_num
  · norm_num
  · rw [abs_le,le_div_iff₀ he,div_le_iff₀ he]
    constructor <;> linarith

/-- An exact response to every possible reading including ambiguous ones. -/
theorem hedge_bound {c e s m : ℝ} (hc : 0 < c) (he : 0 < e)
    (h : |m-c*s| ≤ e) : regret s (hedge e m) ≤ e/c := by
  obtain ⟨lo,hi⟩ := abs_le.mp h
  have good : 0 ≤ e/c := (div_pos he hc).le
  unfold hedge regret
  split_ifs with low high
  · have hs : s ≤ 0 := by nlinarith
    rw [abs_of_nonpos hs]
    linarith
  · have hs : 0 ≤ s := by nlinarith
    rw [abs_of_nonneg hs]
    linarith
  · apply (le_div_iff₀ hc).mpr
    rcases le_total 0 s with pos|neg
    · rw [abs_of_nonneg pos]
      have pc := mul_nonneg (show 0 ≤ e-m by linarith) (show 0 ≤ m+e-c*s by linarith)
      field_simp
      nlinarith [sq_nonneg m]
    · rw [abs_of_nonpos neg]
      have pc := mul_nonneg (show 0 ≤ e+m by linarith) (show 0 ≤ c*s+e-m by linarith)
      field_simp
      nlinarith [sq_nonneg m]

theorem ignore (q e : ℝ) : Protect q e 1 := by
  exact ⟨fun _ => 0,(feasible_iff _).mpr (by simp),fun s hs _ _ => by simpa [regret] using hs⟩

theorem reader {q e : ℝ} (hq : 0 < shape q) (he : 0 < e) :
    Protect q e (e / shape q) :=
  ⟨hedge e,(feasible_iff _).mpr (hedge_range he),fun _ _ _ hm => hedge_bound hq he hm⟩

theorem sharp {q e : ℝ} (he : 0 < e) (hq : e ≤ shape q) :
    IsLeast {l | Protect q e l} (e / shape q) := by
  have h := he.trans_le hq
  refine ⟨reader h he,fun _ hl => indistinguishable hl
    ⟨(div_pos he h).le,(div_le_one h).mpr hq⟩ ?_⟩
  rw [abs_of_pos h,mul_div_cancel₀ _ h.ne']

theorem flat {q e : ℝ} (he : |shape q| ≤ e) :
    IsLeast {l | Protect q e l} 1 :=
  ⟨ignore q e,fun _ hl => indistinguishable hl (by norm_num [UnitI]) (by simpa using he)⟩

/-- The most informative locations are symmetric about the midpoint. -/
theorem peak {q : ℝ} (hq : q ∈ UnitI) : shape q ^ 2 ≤ 1/108 := by
  have h : 0 ≤ 4/3-(1-2*q)^2 := by nlinarith [hq.1,hq.2]
  unfold shape
  linarith [mul_nonneg h (sq_nonneg ((1-2*q)^2-1/3))]

end ResearchLab.WorkSignal
