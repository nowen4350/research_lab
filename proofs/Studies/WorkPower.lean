import ResearchLab.Economics.JobQueue
import ResearchLab.Economics.Shiftable
import Mathlib.Tactic.NormNum

namespace Studies.WorkPower

open ResearchLab.JobQueue ResearchLab.Shiftable ResearchLab.CurtailedStorage

/-- A four-hour example with all supply concentrated in the first slot. -/
def pulse (t : ℕ) : ℝ := if t = 0 then 4 else 0

def path (E b : ℝ) : ℕ → State
  | 1 => (0, E + b - 3)
  | 2 => (0, E + b - 2)
  | 3 => (0, E + b - 1)
  | _ => (b, E + b)

/-- One unit of new work each hour, at most two processed. A queue alone
cannot use more than two units of the pulse before it disappears. -/
theorem pulse_iff (E B : ℝ) (hB : 0 ≤ B) :
    Cyclic E 2 (fun _ => 1) pulse 4 (fun _ => B) ↔ 2 ≤ E ∧ 3 ≤ E+B := by
  constructor
  · rintro ⟨x, h, loop, bound⟩
    have init := h.1 0 (by decide)
    have first := h.1 1 (by decide)
    have rate := (h.2 0 (by decide)).2.1
    have a := (h.2 1 (by decide)).2.2
    have c := (h.2 2 (by decide)).2.2
    have d := (h.2 3 (by decide)).2.2
    have room := bound 0 (by decide)
    norm_num [pulse, loop] at a c d rate
    unfold Valid at init first
    constructor <;> linarith
  · rintro ⟨energy, total⟩
    let b := max 0 (3-E)
    have b0 : 0 ≤ b := le_max_left _ _
    have b1 : b ≤ 1 := max_le (by norm_num) (by linarith)
    have space : b ≤ B := max_le hB (by linarith)
    have need : 3-E ≤ b := le_max_right _ _
    have state (t : ℕ) (ht : t ≤ 4) :
        Valid E (path E b t) ∧ (path E b t).1 ≤ B := by
      have : t = 0 ∨ t = 1 ∨ t = 2 ∨ t = 3 ∨ t = 4 := by omega
      rcases this with rfl|rfl|rfl|rfl|rfl <;>
        norm_num [path, Valid] <;> repeat' first | constructor | linarith
    refine ⟨path E b, ⟨fun t ht => (state t ht).1, ?_⟩, rfl, fun t ht => (state t ht).2⟩
    intro t ht
    have : t = 0 ∨ t = 1 ∨ t = 2 ∨ t = 3 := by omega
    rcases this with rfl|rfl|rfl|rfl <;>
      norm_num [path, Allowed, pulse] <;> repeat' first | constructor | linarith

/-- At constant release q, carrying D slots of work is equivalent to
finishing the cumulative releases through t-D by the end of t slots.
To interpret a particular job deadline, process oldest work first. -/
theorem delay_iff (q b : ℝ) (t D : ℕ) (hq : 0 ≤ q) (hb : b ≤ t*q) :
    b ≤ D*q ↔ ((t-D : ℕ) : ℝ)*q ≤ t*q-b := by
  rcases le_total D t with h|h
  · rw [Nat.cast_sub h, sub_mul]
    constructor <;> intro <;> linarith
  · rw [Nat.sub_eq_zero_of_le h, Nat.cast_zero, zero_mul]
    have : (t:ℝ) ≤ D := by exact_mod_cast h
    constructor <;> intro <;> linarith [mul_le_mul_of_nonneg_right this hq]

/-- kWh in a one-hour slot. The deficit is an input, checked separately. -/
theorem winter_floor (g : ℕ → ℝ) (E : ℝ) (hE : 0 ≤ E)
    (hg : ∀ t < 8760, 0 ≤ g t)
    (run_gap : net (fun t => g t - 1000000) 126 -
      net (fun t => g t - 1000000) 1282 = 193067010)
    (plan : Feasible g 8760 1000000 E 24000000) : 169067010 ≤ E := by
  have h := (queue_iff g _ _ _ _ hg (by norm_num) hE (by norm_num)).mp plan
  have := h.2.1 126 1282 (by decide) (by decide)
  linarith

end Studies.WorkPower
