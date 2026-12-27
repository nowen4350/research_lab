import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Choosing whether to build a whole installation or just its slow
part now. All payoffs at one date. x is the value left after buying
the fast part later. k includes the later slow purchase and lost time. -/
namespace ResearchLab.StagedCapital

noncomputable def run (x : ℝ) := max x 0
noncomputable def delay (x k : ℝ) := max (x-k) 0

/-- Committing capacity before demand is known saves at most the
delay cost. A bad state may exhaust even that advantage. -/
theorem saved (x k : ℝ) (hk : 0 ≤ k) :
    run x - delay x k = min (run x) k := by
  unfold run delay
  rcases le_total x 0 with a|a
  · rw [max_eq_right a, max_eq_right (by linarith : x-k ≤ 0), min_eq_left hk, sub_zero]
  · rw [max_eq_left a]
    rcases le_total x k with b|b
    · rw [max_eq_right (by linarith : x-k ≤ 0), min_eq_left b, sub_zero]
    · rw [max_eq_left (by linarith : 0 ≤ x-k), min_eq_right b]
      ring

/-- Probabilities need not be independent across the prices, revenues
and delay costs determining each state's x and k. -/
noncomputable def ev (f : ℝ → ℝ → ℝ) : List (ℝ × ℝ × ℝ) → ℝ
  | [] => 0
  | (p,x,k)::xs => p*f x k + ev f xs

noncomputable def prepared := ev (fun x _ => run x)
noncomputable def premium := ev (fun x k => min (run x) k)

theorem cap (xs : List (ℝ × ℝ × ℝ)) (h : ∀ a ∈ xs, 0 ≤ a.2.2) :
    prepared xs - ev delay xs = premium xs := by
  unfold prepared premium
  induction xs with
  | nil => simp [ev]
  | cons a xs ih =>
    obtain ⟨p,x,k⟩ := a
    simp only [ev]
    have s := saved x k (h _ (List.mem_cons_self ..))
    have e := ih (fun b hb => h b (List.mem_cons_of_mem _ hb))
    rw [← s, ← e]
    ring

/-- d and m are gross of the same early facility price. w is the
value of retaining the decision until after the state is revealed. -/
noncomputable def ceiling (d m w : ℝ) := max d m - w

theorem early (d m w a : ℝ) :
    w < max (d-a) (m-a) ↔ a < ceiling d m w := by
  unfold ceiling
  rw [lt_sub_iff_add_lt, lt_max_iff, lt_max_iff]
  constructor <;> rintro (h|h)
  · left; linarith
  · right; linarith
  · left; linarith
  · right; linarith

theorem shell (xs : List (ℝ × ℝ × ℝ)) (h : ∀ a ∈ xs, 0 ≤ a.2.2)
    (d a : ℝ) :
    max (d-a) (ev delay xs) < prepared xs-a ↔
      d < prepared xs ∧ a < premium xs := by
  rw [← cap xs h, max_lt_iff]
  constructor <;> rintro ⟨_,_⟩ <;> constructor <;> linarith

/-- A seller able to observe the two values before quoting cannot
create a strict joint surplus if its cost exceeds the ceiling. -/
theorem bargain (d m w h : ℝ) :
    (∃ a : ℝ, h < a ∧ w < max (d-a) (m-a)) ↔ h < ceiling d m w := by
  constructor
  · rintro ⟨a,ha,hb⟩
    exact ha.trans ((early ..).mp hb)
  · intro hb
    obtain ⟨a,ha,hc⟩ := exists_between hb
    exact ⟨a,ha,(early ..).mpr hc⟩

/-- For a two-point distribution straddling the threshold, using
the mean omits exactly the smaller of two option payoffs. -/
theorem mean_gap {q l k u : ℝ} (lo : l ≤ k) (hi : k ≤ u) :
    (1-q)*delay l k + q*delay u k - delay ((1-q)*l+q*u) k =
    min (q*(u-k)) ((1-q)*(k-l)) := by
  unfold delay
  rw [max_eq_right (sub_nonpos.mpr lo),max_eq_left (sub_nonneg.mpr hi)]
  rcases le_total (q*(u-k)) ((1-q)*(k-l)) with a|a
  · rw [min_eq_left a, max_eq_right (by linarith : (1-q)*l+q*u-k ≤ 0)]
    ring
  · rw [min_eq_right a, max_eq_left (by linarith : 0 ≤ (1-q)*l+q*u-k)]
    ring

end ResearchLab.StagedCapital
