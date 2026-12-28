import ResearchLab.Economics.DeliveryWindow
import Mathlib.Order.Monotone.Basic
import Mathlib.Data.Nat.Basic

/-! Compare two ways to increase good units per unit of calendar time.
One intervention saves time. The other increases good units per batch.
The rate interpretation requires strictly positive old and new durations. -/
namespace ResearchLab.TimeRecovery

/-- Does saving time without increasing the batch match a larger batch
on the old clock? Use cross products so that all units can be integers. -/
def matchesRate (units extra clock saved : Nat) : Prop :=
  (units + extra) * (clock - saved) ≤ units * clock

theorem threshold (units extra clock saved : Nat) :
    matchesRate units extra clock saved ↔ extra * clock ≤ (units + extra) * saved := by
  unfold matchesRate
  rw [Nat.mul_sub, Nat.add_mul, Nat.add_mul]
  omega

/-- A task and a second condition run in parallel after common work.
Only the excess over that condition can be recovered by speeding up the task. -/
theorem parallel (units extra common task other cut : Nat) (h : cut ≤ task) :
    (units + extra) * (common + max (task - cut) other) ≤
      units * (common + max task other) ↔
    extra * (common + max task other) ≤ (units + extra) * min cut (task - other) := by
  have H := threshold units extra (common + max task other) (min cut (task - other))
  unfold matchesRate at H
  have clock : common + max task other - min cut (task - other) =
      common + max (task - cut) other := by
    rw [← DeliveryWindow.ready_shift task other cut h]
    omega
  rwa [clock] at H

/-- If the other condition alone already takes too long, even eliminating
the entire task fails. The other direction gives the witness. -/
theorem attainable (units extra common task other : Nat) :
    (∃ cut ≤ task, (units + extra) * (common + max (task - cut) other) ≤
      units * (common + max task other)) ↔
    extra * (common + max task other) ≤ (units + extra) * (task - other) := by
  constructor
  · rintro ⟨cut, hc, H⟩
    exact ((parallel _ _ _ _ _ _ hc).mp H).trans (Nat.mul_le_mul_left _ (min_le_right _ _))
  · intro H
    refine ⟨task, le_rfl, (parallel _ _ _ _ _ _ le_rfl).mpr ?_⟩
    rwa [min_eq_right (Nat.sub_le _ _)]

end ResearchLab.TimeRecovery
