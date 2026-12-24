import ResearchLab.Economics.CheapTalk

namespace Studies.PolicySignals

open ResearchLab.CheapTalk

/-- Suppose an institutional benefit from project approval accrues either
way. A local cost falls on the sender only if the project is unneeded.
There is no penalty for using a particular message. -/
def sponsor (benefit cost : Int) (needed : Bool) : Int :=
  if needed then benefit else benefit - cost

theorem aligned_threshold (benefit cost : Int) (hb : 0 < benefit) (w : Bool → Nat) :
    Equilibrium (sponsor benefit cost) w id id ↔ benefit ≤ cost := by
  rw [literal_iff]
  simp [sponsor]
  omega

theorem always_wants_build (benefit cost : Int) (hb : 0 < benefit) (h : cost < benefit)
    (w : Bool → Nat) (say decideBuild : Bool → Bool)
    (eq : Equilibrium (sponsor benefit cost) w say decideBuild) :
    decideBuild (say false) = decideBuild (say true) := by
  apply constant_action eq
  intro s
  cases s <;> simp [sponsor] <;> omega

/-- Even strictly shared interests do not uniquely select a convention.
When need is at least as likely, an unconditional endorsement can coexist
with an informative equilibrium at exactly the same payoffs and weights. -/
theorem two_outcomes (benefit cost : Int) (hb : 0 < benefit) (h : benefit < cost)
    (w : Bool → Nat) (hw : w false ≤ w true) :
    Equilibrium (sponsor benefit cost) w id id ∧
    Equilibrium (sponsor benefit cost) w (fun _ => true) (fun _ => true) := by
  refine ⟨(aligned_threshold benefit cost hb w).mpr (by omega), pooling _ _ _ _ ?_⟩
  intro a
  cases a
  · exact hw
  · exact Nat.le_refl _

/-- An outsider who sees both the instruction and its execution still
cannot classify feasibility in every case, even for one fixed priority. -/
theorem feasibility_not_identified (send : Bool → Bool → Bool) (act : Bool → Bool)
    (correct : ∀ order feasible, act (send order feasible) = order)
    (observe : Bool → Bool → Bool) (order : Bool) :
    ¬ ∀ feasible, observe (send order feasible) (act (send order feasible)) = feasible := by
  intro infer
  have lo := infer false
  rw [exact_instruction send act correct order, infer true] at lo
  contradiction

/-- Illustrative common denominator. Across 100*n comparable racks,
exactly 62*n are occupied. Is it possible for a fixed city to fall on
either side of the strict 60 percent test while holding that total fixed? -/
theorem opposite_occupancy (n city : Nat) (pos : 0 < city) (fits : city ≤ 100 * n) :
    ((∃ used rest : Nat, used ≤ city ∧ rest ≤ 100 * n - city ∧
        used + rest = 62 * n ∧ 5 * used < 3 * city) ∧
     (∃ used rest : Nat, used ≤ city ∧ rest ≤ 100 * n - city ∧
        used + rest = 62 * n ∧ 3 * city ≤ 5 * used)) ↔ city < 95 * n := by
  constructor
  · rintro ⟨⟨used, rest, h⟩, _⟩
    omega
  · intro h
    constructor
    · refine ⟨city - 38 * n, 62 * n - (city - 38 * n), ?_⟩
      omega
    · refine ⟨min city (62 * n), 62 * n - min city (62 * n), ?_⟩
      omega

end Studies.PolicySignals
