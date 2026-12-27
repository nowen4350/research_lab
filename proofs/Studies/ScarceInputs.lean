import ResearchLab.Economics.Scarcity

namespace Studies.ScarceInputs

open ResearchLab.Scarcity

/-- A paid execution nets 8. At most 12 uses per tool, 600 executions.
The build and deployment fees originally cost 152 per tool. -/
theorem no_purchase (n : ℕ) : surplus 12 8 152 600 n = 0 := by
  exact expensive _ _ _ _ _ (by decide)

/-- After free creation, 50 tools attain 3,200 even if one extra use is feasible. -/
theorem target (slots : ℕ) (h : slots = 600 ∨ slots = 601) (n : ℕ) :
    surplus 12 8 32 slots 50 = 3200 ∧ surplus 12 8 32 slots n ≤ 3200 := by
  have upper := adjacent 12 8 32 slots 50 n (by omega) (by omega)
  have h₁ : surplus 12 8 32 slots 50 = 3200 := by
    unfold surplus
    omega
  have h₂ : surplus 12 8 32 slots 51 ≤ 3200 := by
    unfold surplus
    omega
  exact ⟨h₁, Nat.le_trans upper (max_le (le_of_eq h₁) h₂)⟩

/-- Below, 'old' is an already paid two-slot use worth 10 after execution.
'new' requires one slot, earns 12 after execution and costs the build fee.
There are only four portfolios, and at most one of each use. -/
def worth (slots fee : ℕ) (old new : Bool) : ℕ :=
  if (if old then 2 else 0) + (if new then 1 else 0) ≤ slots then
    ((if old then 10 else 0) + (if new then 12 else 0)) - (if new then fee else 0)
  else 0

def best (slots fee : ℕ) : ℕ :=
  max (max (worth slots fee false false) (worth slots fee true false))
    (max (worth slots fee false true) (worth slots fee true true))

theorem optimal (slots fee : ℕ) :
    (∃ old new, worth slots fee old new = best slots fee) ∧
    ∀ old new, worth slots fee old new ≤ best slots fee := by
  unfold best
  constructor
  · refine Or.elim (le_total
        (max (worth slots fee false false) (worth slots fee true false))
        (max (worth slots fee false true) (worth slots fee true true))) ?_ ?_
    · intro h
      rw [max_eq_right h]
      rcases le_total (worth slots fee false true) (worth slots fee true true) with ha|ha
      · exact ⟨true, true, (max_eq_right ha).symm⟩
      · exact ⟨false, true, (max_eq_left ha).symm⟩
    · intro h
      rw [max_eq_left h]
      rcases le_total (worth slots fee false false) (worth slots fee true false) with ha|ha
      · exact ⟨true, false, (max_eq_right ha).symm⟩
      · exact ⟨false, false, (max_eq_left ha).symm⟩
  · intro old new
    cases old <;> cases new <;> omega

/-- Same projects and prices in both markets. Only capacity differs. -/
theorem reversal :
    best 2 16 - best 1 16 = 10 ∧ best 2 0 - best 1 0 = 0 ∧
    best 3 16 - best 2 16 = 0 ∧ best 3 0 - best 2 0 = 10 := by
  decide

theorem three_responses :
    outcome 0 6 0 2 1 4 = .quiet ∧ outcome 4 6 4 2 1 4 = .denies ∧
    outcome 12 6 12 2 1 4 = .concedes ∧ outcome 12 14 12 2 1 4 = .denies ∧
    outcome 12 6 0 2 1 4 = .quiet := by
  decide

/-- The line has 80 supported stations, 300 places and at least 80
operator equivalents. Extra qualified operators alone cannot raise output. -/
theorem materials (workers extra : ℕ) (h : 80 ≤ workers) :
    min (workers + extra) (min 300 80) - min workers (min 300 80) = 0 := by
  rw [additional]
  omega

/-- Integer inputs and exact values for the independent reader. -/
def comparison : List (String × List ℕ) :=
  let code : Outcome → ℕ := fun
    | .quiet => 0
    | .concedes => 1
    | .denies => 2
  [("workflows", [12, 8, 152, 32, 600, 50, surplus 12 8 32 600 50]),
   ("extra", [601, surplus 12 8 32 601 50]),
   ("displacement", [1, 2, 16, best 1 16, best 2 16, best 1 0, best 2 0]),
   ("both_fit", [2, 3, 16, best 2 16, best 3 16, best 2 0, best 3 0]),
   ("base_game", [6, 2, 1, 4]),
   ("harm", [0, 4, 12]),
   ("outcomes", [outcome 0 6 0 2 1 4, outcome 4 6 4 2 1 4, outcome 12 6 12 2 1 4,
                 outcome 12 14 12 2 1 4, outcome 12 6 0 2 1 4].map code),
   ("material_limit", [300, 80])]

end Studies.ScarceInputs
