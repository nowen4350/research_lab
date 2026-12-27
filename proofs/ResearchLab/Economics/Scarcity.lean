import Mathlib.Data.Nat.Basic

/-! All quantities are integers after a common rescaling. A request has a
nonnegative margin after paid execution. Optional projects can be refused.
The last section separates the two actors' payoffs. -/

namespace ResearchLab.Scarcity

/-- Counts of useful, interchangeable slots, after units have been reconciled. -/
theorem additional (current increment other : ℕ) :
    min (current + increment) other - min current other =
      min increment (other - current) := by omega

/-- The buyer faces a build fee and an adoption fee. Unused capacity has no salvage. -/
def value (margin build adoption slots : ℕ) : ℕ :=
  slots * margin - (build + adoption)

theorem saving (margin build adoption slots : ℕ) :
    value margin 0 adoption slots - value margin build adoption slots =
      min build (slots * margin - adoption) := by
  unfold value
  omega

/-- Removing the fixed build fee weakly raises the value of an extra block
when there is just one use with the same positive unit economics. -/
theorem complement (margin build adoption low high : ℕ) (h : low ≤ high) :
    value margin build adoption high - value margin build adoption low ≤
      value margin 0 adoption high - value margin 0 adoption low := by
  have hm := Nat.mul_le_mul_right margin h
  unfold value
  omega

/-- A general identity for many uses. 'With' can mean earlier approval,
a release of inventory, extra operator time, or access to the next slot. -/
theorem incidence (paidLow paidHigh freeLow freeHigh : ℕ)
    (hp : paidLow ≤ paidHigh) (hf : freeLow ≤ freeHigh)
    (hl : paidLow ≤ freeLow) (hh : paidHigh ≤ freeHigh) :
    freeHigh - freeLow > paidHigh - paidLow ↔ freeHigh - paidHigh > freeLow - paidLow := by
  omega

/-- Open n identical workflows with capacity for 'batch' requests each.
'fee' includes the fixed costs that remain even with free software. -/
def surplus (batch margin fee slots n : ℕ) : ℕ :=
  min slots (n * batch) * margin - n * fee

theorem expensive (batch margin fee slots n : ℕ) (h : batch * margin ≤ fee) :
    surplus batch margin fee slots n = 0 := by
  have ha := Nat.mul_le_mul_right margin (min_le_right slots (n * batch))
  have hb := Nat.mul_le_mul_left n h
  rw [← Nat.mul_assoc] at hb
  unfold surplus
  omega

/-- At most one partially filled workflow needs to be considered.
The two candidates are feasible when the catalog has at least k+1 workflows. -/
theorem adjacent (batch margin fee slots k n : ℕ)
    (h₀ : k * batch ≤ slots) (h₁ : slots ≤ (k + 1) * batch) :
    surplus batch margin fee slots n ≤
    max (surplus batch margin fee slots k) (surplus batch margin fee slots (k+1)) := by
  by_cases h : n ≤ k
  · refine Nat.le_trans ?_ (Nat.le_max_left _ _)
    have h' := Nat.le_trans (Nat.mul_le_mul_right batch h) h₀
    unfold surplus
    rw [min_eq_right h', min_eq_right h₀, Nat.mul_assoc, Nat.mul_assoc,
        ← Nat.mul_sub_left_distrib, ← Nat.mul_sub_left_distrib]
    exact Nat.mul_le_mul_right _ h
  · refine Nat.le_trans ?_ (Nat.le_max_right _ _)
    have hk : k + 1 ≤ n := by omega
    have h' := Nat.le_trans h₁ (Nat.mul_le_mul_right batch hk)
    unfold surplus
    rw [min_eq_left h', min_eq_left h₁]
    have := Nat.mul_le_mul_right fee hk
    omega

/-- A public sequential game. The controller can demand a concession, the buyer
can refuse, and only then can the controller deny access. An indifferent player
declines to act. The controller cannot bind its future choice. -/
inductive Outcome where
  | quiet
  | concedes
  | denies
deriving DecidableEq, Repr

def outcome (loss demand benefit cost ask prize : ℕ) : Outcome :=
  if cost < benefit ∧ demand < loss then
    if ask < prize then .concedes else .quiet
  else
    if ask < benefit - cost then .denies else .quiet

theorem denial (loss demand benefit cost ask prize : ℕ) :
    outcome loss demand benefit cost ask prize = .denies ↔
    cost + ask < benefit ∧ loss ≤ demand := by
  unfold outcome
  split_ifs <;> simp <;> omega

theorem concession (loss demand benefit cost ask prize : ℕ) :
    outcome loss demand benefit cost ask prize = .concedes ↔
    cost < benefit ∧ demand < loss ∧ ask < prize := by
  unfold outcome
  split_ifs <;> simp <;> omega

/-- Only in the additional case of one-for-one disruption value does a
visible denial occupy this interval of buyer losses. -/
theorem window (loss demand cost ask prize : ℕ) :
    outcome loss demand loss cost ask prize = .denies ↔
    cost + ask < loss ∧ loss ≤ demand := by
  exact denial _ _ _ _ _ _

end ResearchLab.Scarcity
