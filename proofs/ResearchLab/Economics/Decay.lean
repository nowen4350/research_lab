import ResearchLab.Economics.Stock

/-! Storage over arbitrary finite interleavings of deliveries and nonlinear loss.
A clock can run at any nonnegative rate. Only its increment is recorded. -/
namespace ResearchLab.Decay

open Set
noncomputable section

def keep (m d : ℝ) : ℝ := m / (1 + d*m)

structure Clock (a r : ℝ → ℝ) (d : ℝ) : Prop where
  start : a 0 = 0
  finish : a 1 = d
  level : ∀ t ∈ Icc (0:ℝ) 1, 0 ≤ a t
  speed : ∀ t ∈ Icc (0:ℝ) 1, 0 ≤ r t
  law : ∀ t ∈ Icc (0:ℝ) 1, HasDerivAt a (r t) t

structure Flow (s : ℝ) (r x : ℝ → ℝ) : Prop where
  start : x 0 = s
  level : ∀ t ∈ Icc (0:ℝ) 1, 0 ≤ x t
  loss : ∀ t ∈ Icc (0:ℝ) 1, HasDerivAt x (-(r t) * x t ^ 2) t

variable {s m d e b : ℝ} {a r x y : ℝ → ℝ}

theorem nonneg (hm : 0 ≤ m) (hd : 0 ≤ d) : 0 ≤ keep m d := by
  unfold keep
  positivity

theorem solution (hs : 0 ≤ s) (h : Clock a r d) :
    Flow s r (fun t => keep s (a t)) := by
  refine ⟨by simp [keep, h.start], fun t ht => nonneg hs (h.level t ht), ?_⟩
  intro t ht
  have ha := h.level t ht
  have hn : 1 + a t * s ≠ 0 := by positivity
  have deriv := (hasDerivAt_const t s).div (((h.law t ht).mul_const s).const_add 1) hn
  unfold keep
  convert deriv using 1 <;> try rfl
  field_simp
  ring

theorem ordered (h : Clock a r d) (hx : Flow s r x) (hy : Flow s r y)
    (t : ℝ) (ht : t ∈ Icc (0:ℝ) 1) : x t ≤ y t := by
  refine Stock.compare_paths (df := fun u => -(r u) * x u ^ 2)
    (dg := fun u => -(r u) * y u ^ 2) hx.loss hy.loss
    (by rw [hx.start, hy.start]) ?_ t ht
  intro u hu he
  exact mul_le_mul_of_nonpos_left (by gcongr; exact hy.level u hu) (neg_nonpos.mpr (h.speed u hu))

theorem endpoint (h : Clock a r d) (hx : Flow s r x) : x 1 = keep s d := by
  have hs : 0 ≤ s := hx.start ▸ hx.level 0 (by simp)
  have hy := solution hs h
  have eq := le_antisymm (ordered h hx hy 1 (by simp)) (ordered h hy hx 1 (by simp))
  simpa only [h.finish] using eq

theorem regular (hd : 0 ≤ d) : Clock (fun t => t*d) (fun _ => d) d := by
  refine ⟨by simp, by simp, fun t ht => mul_nonneg ht.1 hd, fun _ _ => hd, ?_⟩
  intro t _
  simpa using (hasDerivAt_id' t).mul_const d

theorem monotone (hs : 0 ≤ s) (hd : 0 ≤ d) (h : s ≤ m) : keep s d ≤ keep m d := by
  have hm := hs.trans h
  unfold keep
  rw [div_le_div_iff₀ (by positivity) (by positivity)]
  nlinarith

theorem merge (hm : 0 ≤ m) (hd : 0 ≤ d) (he : 0 ≤ e) :
    keep (keep m d) e = keep m (d + e) := by
  unfold keep
  field_simp
  ring

theorem later (hm : 0 ≤ m) (hd : 0 ≤ d) (hb : 0 ≤ b) :
    keep (m + b) d ≤ keep m d + b := by
  unfold keep
  have h : 0 ≤ d*b*(2*m + b + d*m*(m+b)) := by positivity
  field_simp
  linarith

/-- The operational semantics. Each wait requires a genuine ODE path. -/
inductive Run : ℝ → ℝ → ℝ → Prop
  | empty : Run 0 0 0
  | add {m d s b : ℝ} : Run m d s → 0 ≤ b → Run (m+b) d (s+b)
  | wait {m d s e : ℝ} {a r x : ℝ → ℝ} : Run m d s → Clock a r e → Flow s r x → Run m (d+e) (x 1)

theorem bounds (h : Run m d s) :
    0 ≤ m ∧ 0 ≤ d ∧ keep m d ≤ s ∧ s ≤ m := by
  induction h with
  | empty => simp [keep]
  | add _ hb ih =>
    obtain ⟨hm, hd, hl, hu⟩ := ih
    exact ⟨add_nonneg hm hb, hd, (later hm hd hb).trans (add_le_add_left hl _),
      add_le_add_left hu _⟩
  | @wait m d s e a r x _ clock path ih =>
    obtain ⟨hm, hd, hl, hu⟩ := ih
    have he : 0 ≤ e := clock.finish ▸ clock.level 1 (by simp)
    rw [endpoint clock path, ← merge hm hd he]
    refine ⟨hm, add_nonneg hd he, monotone (nonneg hm hd) he hl, le_trans ?_ hu⟩
    have hs := (nonneg hm hd).trans hl
    exact div_le_self hs (by simpa using mul_nonneg he hs)

theorem step (h : Run m d s) (he : 0 ≤ e) : Run m (d + e) (keep s e) := by
  have g := bounds h
  have hs := (nonneg g.1 g.2.1).trans g.2.2.1
  simpa using Run.wait h (regular he) (solution hs (regular he))

/-- Delay the entire batch until only e units of exposure remain. -/
theorem choose (hm : 0 ≤ m) (he : 0 ≤ e) (hed : e ≤ d) : Run m d (keep m e) := by
  have idle := step Run.empty (sub_nonneg.mpr hed)
  have loaded : Run m (d-e) m := by simpa [keep] using Run.add idle hm
  simpa using step loaded he

theorem reachable (hm : 0 ≤ m) (hd : 0 ≤ d) :
    Run m d s ↔ keep m d ≤ s ∧ s ≤ m := by
  refine ⟨fun h => (bounds h).2.2, ?_⟩
  rintro ⟨hl, hu⟩
  rcases hm.eq_or_lt with h0 | hp
  · subst m
    simp [keep] at hl
    rw [le_antisymm hu hl]
    simpa [keep] using choose (le_refl (0:ℝ)) hd le_rfl
  have hs : 0 < s := lt_of_lt_of_le (by unfold keep; positivity) hl
  let e := (m-s)/(m*s)
  have he : 0 ≤ e := div_nonneg (by linarith) (by positivity)
  have hed : e ≤ d := by
    rw [keep, div_le_iff₀ (by positivity)] at hl
    exact (div_le_iff₀ (by positivity : 0 < m*s)).mpr (by nlinarith)
  have eq : keep m e = s := by
    unfold keep
    rw [div_eq_iff (by positivity : 1+e*m ≠ 0)]
    unfold e
    field_simp
    ring
  exact eq ▸ choose hm he hed

end
end ResearchLab.Decay
