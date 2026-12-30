import ResearchLab.Economics.TripRange

/-!
A buyer cares about a second order. A carrier can use any first-order plan
within the stated price allowance. This describes a guarantee over choices,
not a probability or a behavioral prediction.
-/
namespace Studies.TripReserve

open ResearchLab.Trips

def tariff (k : Nat) : Menu :=
  ⟨4, 7, 4*k+3, 7*k+5, by decide, by decide, by omega, by omega, by omega⟩

def first : Order := ⟨28, 7, 7, 7⟩

def admissible (k slack : Nat) (z : Plan) : Prop :=
  feasible (tariff k) first z ∧ bill (tariff k) z ≤ bill (tariff k) (0,4) + slack

/-- The next customer can use at most three remaining trip slots. -/
def service (z : Plan) : Nat := min 3 (first.trips - (z.1 + z.2))

theorem decompose (k x y : Nat) : bill (tariff k) (x,y) = k*(4*x + 7*y) + (3*x+5*y) := by
  simp only [bill, tariff, Nat.add_mul, Nat.mul_add, Nat.mul_assoc]
  rw [Nat.mul_left_comm 4 k x, Nat.mul_left_comm 7 k y]
  omega

theorem good (k : Nat) : feasible (tariff k) first (0,4) ∧ bill (tariff k) (0,4) = 28*k+20 := by
  refine ⟨by simp [feasible, tariff, first], ?_⟩
  rw [decompose, Nat.mul_comm k]

theorem bad (k : Nat) : feasible (tariff k) first (7,0) ∧ bill (tariff k) (7,0) = 28*k+21 := by
  refine ⟨by simp [feasible, tariff, first], ?_⟩
  rw [decompose, Nat.mul_comm k]

theorem cost_floor {k : Nat} {z : Plan} (h : feasible (tariff k) first z) :
    bill (tariff k) (0,4) ≤ bill (tariff k) z ∧
      (bill (tariff k) z ≤ bill (tariff k) (0,4) → z = (0,4)) := by
  rcases z with ⟨x,y⟩
  have cap : 28 ≤ 4*x + 7*y := h.2.2.2
  have lo := Nat.mul_le_mul_left k cap
  rw [Nat.mul_comm k 28] at lo
  rw [decompose k x y, (good k).2]
  constructor
  · omega
  · intro le
    congr 1 <;> omega

/-- This result composes the general optimizer with the unique-optimum argument. -/
theorem chosen (k : Nat) : (Blocks.solve (tariff k) first).val = some (0,4) := by
  have spec := (Blocks.solve (tariff k) first).property
  cases e : (Blocks.solve (tariff k) first).val with
  | none =>
    rw [e] at spec
    exact False.elim (spec _ (good k).1)
  | some z =>
    rw [e] at spec
    exact congrArg some ((cost_floor spec.1).2 (spec.2 _ (good k).1))

/-- Exact and attained lower bound on the second order. -/
theorem guarantee (k slack g : Nat) :
    (∀ z, admissible k slack z → g ≤ service z) ↔ g ≤ (if slack = 0 then 3 else 0) := by
  by_cases eq : slack = 0
  · rw [if_pos eq]
    constructor
    · intro h
      exact h _ ⟨(good k).1, by omega⟩
    · rintro hg z ⟨ok, le⟩
      rw [(cost_floor ok).2 (by omega)]
      exact hg
  · rw [if_neg eq]
    constructor
    · intro h
      exact h (7,0) ⟨(bad k).1, by rw [(good k).2, (bad k).2]; omega⟩
    · exact fun hg _ _ => Nat.le_trans hg (Nat.zero_le _)

/-- For any positive relative tolerance 1/r, the same two capacities can
lose every second-order trip. Relative error is measured against exact cost. -/
theorem arbitrarily_small (r : Nat) (hr : 0 < r) :
    ∃ k z, admissible k 1 z ∧
      r * (bill (tariff k) z - bill (tariff k) (0,4)) < bill (tariff k) (0,4) ∧
      service z = 0 ∧ service (0,4) = 3 := by
  refine ⟨r, (7,0), ⟨(bad r).1, by rw [(good r).2, (bad r).2]; omega⟩, ?_, rfl, rfl⟩
  rw [(good r).2, (bad r).2, show 28*r+21-(28*r+20)=1 by omega, Nat.mul_one]
  omega

/-- Numerical reconstruction of one solver comparison. Output units here
represent a possible common trip pool, not an observed second order. -/
def closeMenu : Menu := ⟨377,233,610,377,by decide,by decide,by decide,by decide,by decide⟩
def closeOrder : Order := ⟨49091,496,496,496⟩

theorem close_case : (Blocks.solve closeMenu closeOrder).val = some (116,23) ∧
    feasible closeMenu closeOrder (6,201) ∧
    bill closeMenu (6,201) = bill closeMenu (116,23) + 6 ∧
    closeOrder.trips - (116+23) = 357 ∧ closeOrder.trips - (6+201) = 289 := by
  unfold feasible
  decide

/-- Six extra credits let the carrier use 207 trips. Five cannot buy
any such plan. This proposition is decided by one minimum-bill check. -/
theorem no_197 : ¬ ∃ z, Range.allowed closeMenu closeOrder 79436 z ∧ 197 ≤ z.1+z.2 := by
  letI := Range.many closeMenu closeOrder 79436 197
  decide

/-- A buyer wants 300 trips for a later order. Require the first order to
be affordable to avoid an empty guarantee. -/
theorem reserve_300 (cash : Nat) :
    ((∃ z, Range.allowed closeMenu closeOrder cash z) ∧
      ∀ z, Range.allowed closeMenu closeOrder cash z → 300 ≤ Range.spare closeOrder z) ↔
      79431 ≤ cash ∧ cash ≤ 79436 := by
  have exactPlan := (Blocks.solve closeMenu closeOrder).property
  rw [close_case.1] at exactPlan
  constructor
  · rintro ⟨⟨z,ok,pay⟩,h⟩
    have low := Nat.le_trans (exactPlan.2 z ok) pay
    refine ⟨show bill closeMenu (116,23) ≤ cash from low, ?_⟩
    apply Nat.le_of_not_gt
    intro exceed
    have e := h (6,201) ⟨close_case.2.1, by simp only [bill, closeMenu]; omega⟩
    simp [Range.spare, closeOrder] at e
  · rintro ⟨low,high⟩
    refine ⟨⟨(116,23),exactPlan.1,low⟩, ?_⟩
    rintro z ⟨ok,pay⟩
    have bound : ¬ 197 ≤ z.1 + z.2 :=
      fun up => no_197 ⟨z,⟨ok,Nat.le_trans pay high⟩,up⟩
    simp only [Range.spare, closeOrder]
    omega

/-- The first extra slot beyond 357 requires thirteen credits and control
over which plan is used. Eight more slots become possible at once. -/
theorem improvement (cash : Nat) :
    (∃ z, Range.allowed closeMenu closeOrder cash z ∧ 358 ≤ Range.spare closeOrder z) ↔
       79444 ≤ cash := by
  constructor
  · rintro ⟨z,⟨ok,pay⟩,e⟩
    have no : ¬ ∃ z, Range.allowed closeMenu closeOrder 79443 z ∧ 358 ≤ Range.spare closeOrder z := by
      letI := Range.save closeMenu closeOrder 79443 358
      decide
    exact Nat.le_of_not_gt (fun h => no ⟨z,⟨ok,Nat.le_trans pay (by omega)⟩,e⟩)
  · intro p
    refine ⟨(129,2), ?_⟩
    simp only [Range.allowed, feasible, bill, closeMenu, closeOrder, Range.spare]
    omega

end Studies.TripReserve
