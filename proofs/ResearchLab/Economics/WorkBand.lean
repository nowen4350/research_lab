import ResearchLab.Economics.WorkClock
import ResearchLab.Economics.FilterFlow

/-! Localize a path certificate to the range reached before or after an inspection. -/
noncomputable section
namespace ResearchLab.CoupledWork
open Set

theorem forward {x v : ℝ → ℝ} (h : ∀ t ∈ UnitI, HasDerivAt x (v t) t)
    (hv : ∀ t ∈ UnitI, 0 ≤ v t) : MonotoneOn x UnitI := by
  intro a ha c hc le
  have sub (t : ℝ) (ht : t ∈ Icc a 1) : t ∈ UnitI := ⟨ha.1.trans ht.1,ht.2⟩
  exact FilterFlow.fence (f := fun _ => x a) (df := fun _ => 0) (dg := v)
    (fun t _ => hasDerivAt_const t _) (fun t ht => h t (sub t ht)) le_rfl
    (fun t ht _ => hv t (sub t ht)) c ⟨le,hc.2⟩

variable {b : ℝ → ℝ} {a c f g r : ℝ}

theorem Route.progress (p : Route b a c f g r) : a ≤ f ∧ c ≤ g := by
  induction p with
  | leg h =>
    exact ⟨forward h.left (fun t ht => (h.forward t ht).1)
      (by norm_num [UnitI]) (by norm_num [UnitI]) (by norm_num),
      forward h.right (fun t ht => (h.forward t ht).2)
      (by norm_num [UnitI]) (by norm_num [UnitI]) (by norm_num)⟩
  | join _ _ ih1 ih2 => exact ⟨ih1.1.trans ih2.1,ih1.2.trans ih2.2⟩

theorem Route.localize (p : Route b a c f g r) {d : ℝ → ℝ} {l u : ℝ}
    (eq : EqOn b d (Icc l u)) (ha : l ≤ a) (hc : l ≤ c) (hf : f ≤ u) (hg : g ≤ u) :
    Route d a c f g r := by
  induction p with
  | @leg x y w dx dy h =>
    have hx := forward h.left (fun t ht => (h.forward t ht).1)
    have hy := forward h.right (fun t ht => (h.forward t ht).2)
    have lo : (0:ℝ) ∈ UnitI := by norm_num [UnitI]
    have hi : (1:ℝ) ∈ UnitI := by norm_num [UnitI]
    have k : Leg d x y w dx dy := by
      refine ⟨h.state,h.forward,h.left,h.right,?_⟩
      intro t ht
      have xr : x t ∈ Icc l u := ⟨ha.trans (hx lo ht ht.1),(hx ht hi ht.2).trans hf⟩
      have yr : y t ∈ Icc l u := ⟨hc.trans (hy lo ht ht.1),(hy ht hi ht.2).trans hg⟩
      rw [← eq xr,← eq yr]
      exact h.charge t ht
    exact Route.leg k
  | join p q ih1 ih2 =>
    exact (ih1 ha hc (q.progress.1.trans hf) (q.progress.2.trans hg)).join
      (ih2 (ha.trans p.progress.1) (hc.trans p.progress.2) hf hg)

end ResearchLab.CoupledWork
