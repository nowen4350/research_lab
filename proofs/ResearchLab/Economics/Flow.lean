import Std.Tactic

/-! Discrete slots that expire and interchangeable jobs that wait. Time t counts
completed periods. In period t new arrivals may use that period's slots. -/

namespace ResearchLab.Flow

def total (a : Nat → Nat) : Nat → Nat
  | 0 => 0
  | t + 1 => total a t + a t

/-- Cumulative completions when we take every available opportunity. -/
def greedy (a c : Nat → Nat) : Nat → Nat
  | 0 => 0
  | t + 1 => min (total a (t + 1)) (greedy a c t + c t)

/-- A cumulative schedule may idle. There are no initial jobs or losses. -/
def Feasible (a c : Nat → Nat) (n : Nat) (d : Nat → Nat) : Prop :=
  d 0 = 0 ∧ ∀ t < n, d t ≤ d (t+1) ∧ d (t+1) ≤ total a (t+1) ∧ d (t+1) ≤ d t + c t

theorem available (a c : Nat → Nat) (t : Nat) : greedy a c t ≤ total a t := by
  cases t with
  | zero => exact Nat.le_refl _
  | succ t => exact Nat.min_le_left _ _

/-- Cap the greedy policy at q. No need to buy or assemble surplus units. -/
theorem capped_feasible (a c : Nat → Nat) (n q : Nat) :
    Feasible a c n (fun t => min (greedy a c t) q) := by
  constructor
  · simp [greedy]
  · intro t _
    have h := available a c t
    simp only [greedy, total]
    omega

theorem optimal {a c d : Nat → Nat} {n : Nat} (h : Feasible a c n d) :
    d n ≤ greedy a c n := by
  induction n with
  | zero => simp [h.1, greedy]
  | succ n ih =>
    have prev := ih ⟨h.1, fun t ht => h.2 t (by omega)⟩
    have step := h.2 n (by omega)
    rw [greedy]
    omega

/-- Discrete min-plus service formula in threshold form. Every cut must
    cover q, including t = 0 (all slots) and t = n (all arrivals). -/
theorem deadline_iff (a c : Nat → Nat) (n q : Nat) :
    q ≤ greedy a c n ↔ ∀ t ≤ n, q + total c t ≤ total a t + total c n := by
  induction n generalizing q with
  | zero => simp [greedy, total]
  | succ n ih =>
    rw [greedy]
    constructor
    · intro h t ht
      by_cases last : t = n + 1
      · subst t
        omega
      · have prev := (ih (q - c n)).mp (by omega) t (by omega)
        rw [total]
        omega
    · intro cuts
      have last := cuts (n+1) (by omega)
      have prev : q - c n ≤ greedy a c n := by
        by_cases h : q ≤ c n
        · omega
        · apply (ih _).mpr
          intro t ht
          have cut := cuts t (by omega)
          rw [total] at cut
          omega
      omega

/-- Output can rise by a unit iff every previously tight cut gets more
    arrivals. The earlier-arrival hypothesis rules out new shortfalls elsewhere. -/
theorem gain_iff (a b c : Nat → Nat) (n : Nat)
    (earlier : ∀ t ≤ n, total a t ≤ total b t) :
    greedy a c n < greedy b c n ↔
    ∀ t ≤ n, greedy a c n + total c t = total a t + total c n → total a t < total b t := by
  rw [Nat.lt_iff_add_one_le, deadline_iff]
  constructor
  · intro cuts t ht tight
    have := cuts t ht
    omega
  · intro increased t ht
    have ok := (deadline_iff a c n _).mp (Nat.le_refl _) t ht
    have h := increased t ht
    have m := earlier t ht
    omega

/-- Test whether a replacement is at least as good for *every* downstream
    calendar through a fixed deadline. A single burst of slots detects any
    missing prefix, even if the two totals at the deadline agree. -/
theorem dominates_iff (a b : Nat → Nat) (n : Nat) :
    (∀ c, greedy a c n ≤ greedy b c n) ↔ ∀ t ≤ n, total a t ≤ total b t := by
  constructor
  · intro dominates t ht
    cases t with
    | zero => simp [total]
    | succ k =>
      let c := fun j => if j = k then total a (k+1) else 0
      have frozen (x : Nat → Nat) (m : Nat) (hm : k + 1 ≤ m) :
          greedy x c m = greedy x c (k+1) := by
        induction m with
        | zero => omega
        | succ m ih =>
          by_cases eq : m = k
          · subst m
            rfl
          · have noSlot : c m = 0 := if_neg eq
            have prev := ih (by omega)
            have bound := available x c m
            rw [greedy, noSlot, total]
            omega
      have test := dominates c
      rw [frozen a n ht, frozen b n ht] at test
      have burst : c k = total a (k+1) := if_pos rfl
      have bound := available b c (k+1)
      rw [greedy, burst] at test
      omega
  · intro earlier c
    apply (deadline_iff _ _ _ _).mpr
    intro t ht
    have first := (deadline_iff a c n _).mp (Nat.le_refl _) t ht
    have := earlier t ht
    omega

end ResearchLab.Flow
