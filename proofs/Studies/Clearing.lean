import ResearchLab.Economics.Decay
import ResearchLab.Economics.KitMarket

/-! An inventory clock supplies value to an auction. No sampled paths or SAT calls. -/
namespace Studies.Clearing

open ResearchLab.Decay ResearchLab.KitMarket
open Finset
variable {n : ℕ} {m d : ℝ} {w : Fin n → ℝ}

/-- The best guaranteed value equals the worst actual delivery plan. -/
theorem guarantee (hm : 0 ≤ m) (hd : 0 ≤ d) (z : ℝ) :
    (∀ x, Run m d x → z ≤ x) ↔ z ≤ keep m d := by
  exact ⟨fun h => h _ (choose hm hd le_rfl),
    fun h _ hx => h.trans ((reachable hm hd).mp hx).1⟩

/-- With a linear value per surviving unit, the same posted prices can
implement the kit in every schedule precisely up to this total outside bid. -/
theorem robust_price (hm : 0 ≤ m) (hd : 0 ≤ d) (hw : ∀ i, 0 ≤ w i) :
    (∃ p, ∀ x, Run m d x → Clears x w p .kit) ↔ (∑ i, w i) ≤ keep m d := by
  constructor
  · rintro ⟨p,h⟩
    exact (kit_price hw).mp ⟨p,h _ (choose hm hd le_rfl)⟩
  · intro h
    exact ⟨w,fun _ hx => ⟨hw,(guarantee hm hd _).mpr h _ hx,fun _ => le_rfl⟩⟩

/-- Maximin is over a single allocation made before the delivery schedule.
The adversary's minimizing schedule works against every feasible assignment. -/
theorem solve (hm : 0 ≤ m) (hd : 0 ≤ d) (j : Fin n) (hj : ∀ i, w i ≤ w j) :
    let v := keep m d
    let a := decide (w j ≤ v)
    let b := if w j ≤ v then ∅ else ({j} : Finset (Fin n))
    Hard a b ∧ (∀ x, Run m d x → max v (w j) ≤ score x w a b) ∧
      (∃ x, Run m d x ∧ ∀ c t, Hard c t → score x w c t ≤ max v (w j)) := by
  intro v a b
  obtain ⟨ha,hit,hu⟩ := optimum (nonneg hm hd) hj
  refine ⟨ha,?_,v,choose hm hd le_rfl,fun c t h => (hu c t h).trans hit.le⟩
  intro x hx
  have hl := (bounds hx).2.2.1
  change score v w a b = max v (w j) at hit
  rw [← hit]
  unfold score
  split <;> simp [hl,v]

/-- An executable bit for integer stock m, exposure u/h and integer best rival.
All arithmetic here is unbounded natural number arithmetic. -/
def buy (m u h best : ℕ) : Bool := decide (best * (h + u*m) ≤ m*h)

theorem buy_iff (m u h best : ℕ) (hh : 0 < h) :
    buy m u h best = true ↔ (best:ℝ) ≤ keep m ((u:ℝ)/h) := by
  have hp : (0:ℝ) < h := by exact_mod_cast hh
  simp only [buy, decide_eq_true_eq,keep]
  rw [le_div_iff₀ (by positivity)]
  field_simp
  norm_cast
  constructor <;> intro a <;> nlinarith

/-- Exact switch in whether a price system exists, for an equal-value repair shop. -/
theorem switch (v : ℝ) (hv : 0 < v) :
    (∃ s p, Clears v (fun _ : Fin 2 => 2) p s) ↔ 4 ≤ v := by
  rw [equilibrium hv (by intro; norm_num)]
  simp only [Fin.sum_univ_two]
  constructor
  · rintro (h|⟨j,_,hc⟩)
    · linarith
    fin_cases j
    · linarith [hc 1 (by decide)]
    · linarith [hc 0 (by decide)]
  · exact fun h => .inl (by linarith)

/-- Both schedules admit exactly six units and one sixth exposure. -/
theorem timing :
    (∀ x : ℝ, Run 6 (1/6) x ↔ 3 ≤ x ∧ x ≤ 6) ∧
    (¬ ∃ s p, Clears 3 (fun _ : Fin 2 => 2) p s) ∧
    (∃ p, Clears 4 (fun _ : Fin 2 => 2) p .kit) := by
  refine ⟨fun x => ?_, ?_, ?_⟩
  · rw [reachable (by norm_num) (by norm_num)]
    norm_num [keep]
  · rw [switch _ (by norm_num)]
    norm_num
  · rw [kit_price (by intro; norm_num)]
    norm_num [Fin.sum_univ_two]

/-- Reducing just one losing bid restores clearing at the same physical floor. -/
theorem alternative :
    ∃ p, ∀ x, Run 6 (1/6) x → Clears x (fun i : Fin 2 => if i = 0 then 2 else 1) p .kit := by
  rw [robust_price (by norm_num) (by norm_num) (by intro i; split <;> norm_num)]
  norm_num [Fin.sum_univ_two,keep]

end Studies.Clearing
