import ResearchLab.Decision.Exercise

namespace ResearchLab.Decision.Exercise

variable {S : Type} (m : Model S)

/-- A bound that dominates exercise and the discounted expected bound
after waiting dominates every finite strategy. Only reachable states need
to satisfy the inequalities. -/
theorem envelope (live : S → Prop) (bound : S → ℝ)
    (closed : ∀ s, live s → live (m.up s) ∧ live (m.down s))
    (pay : ∀ s, live s → m.payoff s ≤ bound s)
    (later : ∀ s, live s → step m s (bound (m.up s)) (bound (m.down s)) ≤ bound s)
    (n : ℕ) (π : Strategy n) (s : S) (hs : live s) :
    expected m π s ≤ bound s := by
  refine (upper m π s).trans ?_
  clear π
  induction n generalizing s with
  | zero => exact pay s hs
  | succ n ih =>
    rw [value]
    refine max_le (pay s hs) (le_trans ?_ (later s hs))
    apply mul_le_mul_of_nonneg_left _ m.positive.le
    exact add_le_add (mul_le_mul_of_nonneg_left (ih _ (closed s hs).1) (m.prob s).1)
      (mul_le_mul_of_nonneg_left (ih _ (closed s hs).2) (sub_nonneg.mpr (m.prob s).2))

end ResearchLab.Decision.Exercise
