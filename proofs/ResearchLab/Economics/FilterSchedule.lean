import ResearchLab.Economics.FilterFlow

/-!
Exact timing of a flexible measurement budget. Subtract cumulative spend
so that changes in sensor rate do not require a derivative at a switch.
-/
noncomputable section
namespace ResearchLab.FilterSchedule
open Set FilterFlow

structure Account (c j : ℝ → ℝ) : Prop where
  start : j 0 = 1
  pos : ∀ t ∈ Day, 0 < j t
  zero : c 0 = 0
  cont : ContinuousOn c Day
  spends : MonotoneOn c Day
  law : ∀ t ∈ Day, HasDerivAt (fun x => j x - c x) (-(j t ^ 2)) t

variable {a : ℝ} {c j u : ℝ → ℝ}

theorem of_path (h : FilterFlow.Path u j) (zero : c 0 = 0)
    (rate : ∀ t ∈ Day, HasDerivAt c (u t) t) (hu : ∀ t ∈ Day, 0 ≤ u t) :
    Account c j := by
  have cont : ContinuousOn c Day := fun t ht => (rate t ht).continuousAt.continuousWithinAt
  refine ⟨h.start,h.pos,zero,cont,?_,?_⟩
  · intro t ht s hst le
    have sub (x : ℝ) (hx : x ∈ Icc t 1) : x ∈ Day := ⟨ht.1.trans hx.1,hx.2⟩
    exact fence (f := fun _ => c t) (df := fun _ => 0) (dg := u)
      (fun x _ => hasDerivAt_const x _) (fun x hx => rate x (sub x hx)) le_rfl
      (fun x hx _ => hu x (sub x hx)) s ⟨le,hst.2⟩
  · intro t ht
    have hd := (h.law t ht).sub (rate t ht)
    rw [show u t - j t ^ 2 - u t = -(j t ^ 2) by ring] at hd
    exact hd

/-- More front-loaded expenditure weakens terminal precision at equal cost. -/
theorem timing {b k : ℝ → ℝ} (early : Account b k) (late : Account c j)
    (lead : ∀ t ∈ Day, c t ≤ b t) (same : b 1 = c 1) : k 1 ≤ j 1 := by
  have bd : k 1 - b 1 ≤ j 1 - c 1 := by
    refine Stock.compare_paths (df := fun s => -(k s ^ 2)) (dg := fun s => -(j s ^ 2))
      early.law late.law (by rw [early.start,early.zero,late.start,late.zero]) ?_ 1 (by norm_num [Day])
    intro t ht h
    exact neg_le_neg ((sq_le_sq₀ (late.pos t ht).le (early.pos t ht).le).mpr
      (by linarith [lead t ht]))
  linarith

/-- Any admissible schedule that preserves the floor pays at least this much. -/
theorem minimum (ha : a ∈ Day) (h : Account c j)
    (safe : ∀ t ∈ Day, free a ≤ j t) : (1-a) * free a ^ 2 ≤ c 1 := by
  have bd : j a - c a ≤ free a := by
    refine Stock.compare_paths (df := fun s => -(j s ^ 2)) (dg := fun s => -(free s ^ 2))
      h.law free_deriv (by simp [h.start,h.zero,free]) ?_ a ha
    intro s hs he
    have hc := h.spends (show (0:ℝ) ∈ Day by norm_num [Day]) hs hs.1
    rw [h.zero] at hc
    exact neg_le_neg ((sq_le_sq₀ (free_pos s hs).le (h.pos s hs).le).mpr (by linarith))
  have sub (s : ℝ) (hs : s ∈ Icc a 1) : s ∈ Day := ⟨ha.1.trans hs.1,hs.2⟩
  have line (s : ℝ) (_ : s ∈ Icc a 1) :
      HasDerivAt (fun x => free a - (x-a)*free a^2) (-(free a^2)) s := by
    simpa using (((hasDerivAt_id' s).sub_const a).mul_const (free a ^ 2)).const_sub (free a)
  have hf : j 1 - c 1 ≤ free a - (1-a)*free a^2 := by
    refine fence (df := fun x => -(j x ^ 2)) (dg := fun _ => -(free a ^ 2))
      (fun s hs => h.law s (sub s hs)) line (by simpa using bd) ?_ 1 ⟨ha.2,le_rfl⟩
    intro s hs _
    exact neg_le_neg ((sq_le_sq₀ (free_pos a ha).le (h.pos s (sub s hs)).le).mpr
      (safe s (sub s hs)))
  linarith [safe 1 (by norm_num [Day])]

def spend (a t : ℝ) := max 0 (t-a) * free a ^ 2
def hold (a t : ℝ) := free (min t a)

theorem attains (ha : a ∈ Day) :
    Account (spend a) (hold a) ∧ (∀ t ∈ Day, free a ≤ hold a t) ∧
      spend a 1 = (1-a) * free a ^ 2 := by
  have hs (s : ℝ) (h : s ∈ Day) : min s a ∈ Day :=
    ⟨le_min h.1 ha.1, (min_le_left _ _).trans h.2⟩
  refine ⟨⟨?_,fun s h => free_pos _ (hs s h),?_,?_,?_,?_⟩,?_,?_⟩
  · simp [hold,min_eq_left ha.1,free]
  · simp [spend,ha.1]
  · exact (show Continuous (spend a) by unfold spend; fun_prop).continuousOn
  · intro s _ t _ le
    exact mul_le_mul_of_nonneg_right (max_le_max le_rfl (sub_le_sub_right le a)) (sq_nonneg _)
  · intro t ht
    let z := fun x => hold a x - spend a x
    let line := fun x => free a - (x-a)*free a^2
    have left (x : ℝ) (le : x ≤ a) : z x = free x := by
      simp [z,hold,spend,min_eq_left le,max_eq_left (sub_nonpos.mpr le)]
    have right (x : ℝ) (ge : a ≤ x) : z x = line x := by
      simp [z,hold,spend,line,min_eq_right ge,max_eq_right (sub_nonneg.mpr ge)]
    have dl : HasDerivAt line (-(free a ^ 2)) t := by
      simpa [line] using (((hasDerivAt_id' t).sub_const a).mul_const (free a ^ 2)).const_sub (free a)
    change HasDerivAt z (-(hold a t ^ 2)) t
    rcases lt_trichotomy t a with lt|eq|gt
    · rw [hold,min_eq_left lt.le]
      exact (free_deriv t ht).congr_of_eventuallyEq
        (Filter.eventually_of_mem (gt_mem_nhds lt) fun s h => left s (le_of_lt h))
    · subst t
      rw [hold,min_self,← hasDerivWithinAt_univ,← Iic_union_Ici (a := a)]
      exact HasDerivWithinAt.union
        ((free_deriv a ha).hasDerivWithinAt.congr (fun x hx => left x hx) (left _ le_rfl))
        (dl.hasDerivWithinAt.congr (fun x hx => right x hx) (right _ le_rfl))
    · rw [hold,min_eq_right gt.le]
      exact dl.congr_of_eventuallyEq
        (Filter.eventually_of_mem (lt_mem_nhds gt) fun s h => right s (le_of_lt h))
  · intro s h
    exact one_div_le_one_div_of_le (by linarith [(hs s h).1]) (add_le_add le_rfl (min_le_right _ _))
  · rw [spend,max_eq_right (sub_nonneg.mpr ha.2)]

end ResearchLab.FilterSchedule
