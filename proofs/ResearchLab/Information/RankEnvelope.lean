import Mathlib.Data.Real.Basic
import Mathlib.Data.Finset.Max
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-!
Reduce a continuum of ranking comparisons to finite candidate points.
At a given price, each favorable comparison can move to its own endpoint.
The price that covers those comparisons must still be common to all of them.
-/
namespace ResearchLab.RankEnvelope

/-- Add arbitrary signed terms of the form coefficient times min(x, cap). -/
noncomputable def curve (m b : ℝ) : List (ℝ × ℝ) → ℝ → ℝ
  | [], x => m * x + b
  | (a,u)::tail, x => a * min x u + curve m b tail x

private theorem shift (m b dm db : ℝ) (ts : List (ℝ × ℝ)) (x : ℝ) :
    curve (m + dm) (b + db) ts x = dm * x + db + curve m b ts x := by
  induction ts with
  | nil => simp only [curve]; ring
  | cons t ts ih => obtain ⟨a,u⟩ := t; simp only [curve, ih]; ring

/-- If a comparison can be won or tied anywhere in a closed interval,
one of its endpoints or an included cap also wins or ties. -/
theorem contact (ts : List (ℝ × ℝ)) (m b lo hi x : ℝ)
    (left : lo ≤ x) (right : x ≤ hi) (win : 0 ≤ curve m b ts x) :
    ∃ z, lo ≤ z ∧ z ≤ hi ∧ (z = lo ∨ z = hi ∨ z ∈ ts.map Prod.snd) ∧
      0 ≤ curve m b ts z := by
  induction ts generalizing m b lo hi with
  | nil =>
    simp only [curve] at win
    rcases le_total 0 m with hm|hm
    · refine ⟨hi, left.trans right, le_rfl, Or.inr (Or.inl rfl), ?_⟩
      exact win.trans (add_le_add_left (mul_le_mul_of_nonneg_left right hm) b)
    · refine ⟨lo, le_rfl, left.trans right, Or.inl rfl, ?_⟩
      exact win.trans (add_le_add_left (mul_le_mul_of_nonpos_left left hm) b)
  | cons term ts ih =>
    obtain ⟨a,u⟩ := term
    rcases le_total x u with hx|hx
    · have eq : ∀ y ≤ u, curve (m+a) (b+0) ts y = curve m b ((a,u)::ts) y := by
        intro y hy
        rw [shift]; simp only [curve, min_eq_left hy, add_zero]
      obtain ⟨z,hz,hz',where',good⟩ := ih (m+a) (b+0) lo (min hi u) left
        (le_min right hx) (by rw [eq x hx]; exact win)
      obtain ⟨hhi,hu⟩ := le_min_iff.mp hz'
      refine ⟨z,hz,hhi,?_,by rw [← eq z hu]; exact good⟩
      simp only [List.map_cons, List.mem_cons]
      rcases where' with h|h|h
      · exact Or.inl h
      · rcases min_choice hi u with e|e
        · exact Or.inr (Or.inl (h.trans e))
        · exact Or.inr (Or.inr (Or.inl (h.trans e)))
      · exact Or.inr (Or.inr (Or.inr h))
    · have eq : ∀ y ≥ u, curve (m+0) (b+a*u) ts y = curve m b ((a,u)::ts) y := by
        intro y hy
        rw [shift]; simp only [curve, min_eq_right hy, zero_mul, zero_add]
      obtain ⟨z,hz,hz',where',good⟩ := ih (m+0) (b+a*u) (max lo u) hi
        (max_le left hx) right (by rw [eq x hx]; exact win)
      obtain ⟨hlo,hu⟩ := max_le_iff.mp hz
      refine ⟨z,hlo,hz',?_,by rw [← eq z hu]; exact good⟩
      simp only [List.map_cons, List.mem_cons]
      rcases where' with h|h|h
      · rcases max_choice lo u with e|e
        · exact Or.inl (h.trans e)
        · exact Or.inr (Or.inr (Or.inl (h.trans e)))
      · exact Or.inr (Or.inl h)
      · exact Or.inr (Or.inr (Or.inr h))

/-- Move to zero or a rising line's root without losing any currently
nonnegative line. The same price works for all comparisons. -/
theorem price {ι : Type} (rows : Finset ι) (slope base : ι → ℝ)
    (p : ℝ) (hp : 0 ≤ p) :
    ∃ z, 0 ≤ z ∧ z ≤ p ∧
      (z = 0 ∨ ∃ i ∈ rows, 0 < slope i ∧ z = -base i / slope i) ∧
      ∀ i ∈ rows, 0 ≤ base i + slope i * p → 0 ≤ base i + slope i * z := by
  classical
  let valid := rows.filter (fun i => 0 < slope i ∧ -base i / slope i ≤ p)
  let roots := insert (0 : ℝ) (valid.image (fun i => -base i / slope i))
  have zero : (0 : ℝ) ∈ roots := Finset.mem_insert_self _ _
  let z := roots.max' ⟨0,zero⟩
  have hz : z ∈ roots := Finset.max'_mem _ _
  have bound : ∀ r ∈ roots, r ≤ z := fun _ hr => Finset.le_max' _ _ hr
  have witness : z ≤ p ∧ (z = 0 ∨ ∃ i ∈ rows, 0 < slope i ∧ z = -base i / slope i) := by
    rcases Finset.mem_insert.mp hz with eq|other
    · exact ⟨eq.le.trans hp, Or.inl eq⟩
    obtain ⟨i,hi,eq⟩ := Finset.mem_image.mp other
    obtain ⟨hi,hpos,hle⟩ := Finset.mem_filter.mp hi
    exact ⟨eq.ge.trans hle, Or.inr ⟨i,hi,hpos,eq.symm⟩⟩
  refine ⟨z, bound 0 zero, witness.1, witness.2, ?_⟩
  intro i hi won
  rcases le_or_gt (slope i) 0 with hs|hs
  · exact won.trans (add_le_add_right (mul_le_mul_of_nonpos_left witness.1 hs) _)
  have root : -base i / slope i ≤ p := (div_le_iff₀ hs).mpr (by linarith)
  have mem : -base i / slope i ∈ roots := Finset.mem_insert_of_mem <|
    Finset.mem_image.mpr ⟨i,Finset.mem_filter.mpr ⟨hi,hs,root⟩,rfl⟩
  have h := (div_le_iff₀ hs).mp (bound _ mem)
  linarith

end ResearchLab.RankEnvelope
