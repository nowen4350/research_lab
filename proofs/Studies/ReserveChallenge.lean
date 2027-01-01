import ResearchLab.Economics.WorkClock

/-!
A counterexample outside the cubic response family. Two decreasing time
requirements can agree at the three calibration points and any chosen
fourth point. Feasible alternatives alone give a lower bound on regret.
-/
noncomputable section
namespace Studies.ReserveChallenge
open Set ResearchLab.CoupledWork

def tent (c z : ℝ) := (3/4)*max 0 (1/4 - |z-c|)

def cost (c s z : ℝ) := rate s (tent c) z

def Center (c : ℝ) := c = 1/4 ∨ c = 3/4

theorem width (c x y : ℝ) :
    |tent c x - tent c y| ≤ 3/4 * |x-y| := by
  have hxy := abs_sub_abs_le_abs_sub (x-c) (y-c)
  have hyx := abs_sub_abs_le_abs_sub (y-c) (x-c)
  rw [show x-c-(y-c) = x-y by ring] at hxy
  rw [show y-c-(x-c) = y-x by ring,abs_sub_comm y x] at hyx
  unfold tent
  rw [abs_le]
  simp only [max_def]
  split_ifs <;> constructor <;> linarith [abs_nonneg (x-y)]

/-- Neither alternative depends on zero rates or on a nonmonotone response. -/
theorem regular {s : ℝ} (hs : |s| ≤ 1) (c : ℝ) :
    StrictAnti (cost c s) ∧ ∀ t ∈ UnitI, 0 < cost c s t := by
  constructor
  · intro x y lt
    have h := mul_le_of_le_one_left (abs_nonneg (tent c x - tent c y)) hs
    have bd := h.trans (width c x y)
    rw [← abs_mul,abs_of_neg (sub_neg.mpr lt)] at bd
    unfold cost rate
    linarith [(abs_le.mp bd).1]
  · intro t ht
    have tn : 0 ≤ tent c t := mul_nonneg (by norm_num) (le_max_left _ _)
    have up : tent c t ≤ 3/16 := by
      unfold tent
      rw [max_def]; split <;> linarith [abs_nonneg (t-c)]
    have a : |s*tent c t| ≤ 3/16 := by
      rw [abs_mul,abs_of_nonneg tn]
      exact (mul_le_of_le_one_left tn hs).trans up
    unfold cost rate
    linarith [ht.2,(abs_le.mp a).1]

theorem agree {c : ℝ} (hc : Center c) (s : ℝ) :
    cost c s 0 = 2 ∧ cost c s (1/2) = 3/2 ∧ cost c s 1 = 1 := by
  rcases hc with rfl|rfl <;> norm_num [cost,rate,tent]

/-- A single deterministic probe can leave an entire half unobserved. -/
theorem blind (q : ℝ) : ∃ c, Center c ∧ ∀ s, cost c s q = 2-q := by
  have zero (c : ℝ) (h : 1/4 ≤ |q-c|) : ∀ s, cost c s q = 2-q := by
    intro s
    unfold cost rate tent
    rw [max_eq_left (sub_nonpos.mpr h),mul_zero,mul_zero,add_zero]
  rcases le_total q (1/2) with low|high
  · exact ⟨3/4,Or.inr rfl,zero _ (by linarith [neg_le_abs (q-3/4)])⟩
  · exact ⟨1/4,Or.inl rfl,zero _ (by linarith [le_abs_self (q-1/4)])⟩

/-- Finish one job immediately, or hold its partner at the tent's peak. -/
theorem options {c : ℝ} (hc : Center c) :
    Complete (tent c) 0 ∧ Complete (tent c) (3/16) := by
  have lo : (0:ℝ) ∈ UnitI := by norm_num [UnitI]
  have hi : (1:ℝ) ∈ UnitI := by norm_num [UnitI]
  have mid : c ∈ UnitI := by rcases hc with rfl|rfl <;> norm_num [UnitI]
  have a := batch (tent c) lo hi hi.1
  have b := (axis (tent c) lo mid mid.1 lo).join (flip (axis (tent c) lo hi hi.1 mid))
  have p := b.join (axis (tent c) mid hi mid.2 hi)
  rcases hc with rfl|rfl <;> norm_num [Complete,tent] at a p ⊢ <;> exact ⟨a,p⟩

def finish (c s h : ℝ) := ∃ t, Complete (cost c s) t ∧ h = 256*t

theorem priced {c w : ℝ} (p : Complete (tent c) w) (s : ℝ) :
    finish c s (768+256*s*w) :=
  ⟨_,clock p s,by unfold time; ring⟩

/-- Every common plan loses at least 24 hours in one of the two
indistinguishable states, measured against explicit feasible competitors. -/
theorem lower_bound (q : ℝ) :
    ∃ c, Center c ∧ (∀ s, cost c s q = 2-q) ∧
      finish c 1 768 ∧ finish c (-1) 720 ∧
      ∀ w, Complete (tent c) w →
        finish c 1 (768+256*w) ∧ finish c (-1) (768-256*w) ∧
        (768+256*w ≥ 768+24 ∨ 768-256*w ≥ 720+24) := by
  obtain ⟨c,hc,z⟩ := blind q
  obtain ⟨a,b⟩ := options hc
  refine ⟨c,hc,z,?_,?_,?_⟩
  · simpa using priced a 1
  · convert priced b (-1) using 1
    norm_num
  · intro w p
    refine ⟨?_,?_,?_⟩
    · simpa using priced p 1
    · convert priced p (-1) using 1
      ring
    · by_cases h : 24 ≤ 256*w
      · left;linarith
      · right;linarith

end Studies.ReserveChallenge
