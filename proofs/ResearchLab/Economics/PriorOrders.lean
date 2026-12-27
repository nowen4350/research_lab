import Mathlib.Data.Real.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-! Paired domestic service and cumulative shipment conditions for a single
homogeneous good. All other necessary conditions are left outside the bound.
No inference that a licence is granted. -/

namespace ResearchLab.PriorOrders
noncomputable section

/-- Total stock s, unused credit b in domestic units, reserved late orders r,
early domestic deliveries u. Assume early and late deliveries fit. -/
def limit (s b r u : ℝ) := min ((b+u)/2) (s-u-r)

theorem feasible {s b r u x : ℝ} :
    x ≤ limit s b r u ↔ 2*x ≤ b+u ∧ x+u+r ≤ s := by
  rw [limit, le_min_iff]
  constructor <;> rintro ⟨h,g⟩ <;> constructor <;> linarith

theorem nonneg {s b r u : ℝ} (credit : 0 ≤ b+u) (spare : u+r ≤ s) :
    0 ≤ limit s b r u :=
  feasible.mpr ⟨by linarith, by linarith⟩

/-- Exact best bound, if this mix is admissible. -/
theorem peak (s b r u : ℝ) :
    limit s b r u ≤ (s+b-r)/3 ∧ (limit s b r u = (s+b-r)/3 ↔ 3*u = 2*(s-r)-b) := by
  have ⟨h,g⟩ := feasible.mp (le_refl (limit s b r u))
  have hi : limit s b r u ≤ (s+b-r)/3 := by linarith
  refine ⟨hi, fun eq => by linarith, fun eq => le_antisymm hi ?_⟩
  rw [feasible]
  constructor <;> linarith

/-- A volume promised before orders must clear the low credit and high use. -/
theorem firm {s b r l h x : ℝ} (ord : l ≤ h) :
    (∀ u, l ≤ u → u ≤ h → x ≤ limit s b r u) ↔ 2*x ≤ b+l ∧ x+h+r ≤ s := by
  constructor
  · intro hx
    exact ⟨(feasible.mp (hx l le_rfl ord)).1, (feasible.mp (hx h ord le_rfl)).2⟩
  · rintro ⟨c,d⟩ u a z
    rw [feasible]
    constructor <;> linarith

/-- Interpolate across two ordered or unordered deliveries. -/
theorem interpolate {t : ℝ} (ht : 0 ≤ t) (ht' : t ≤ 1) (s b r l h : ℝ) :
    (1-t)*limit s b r l + t*limit s b r h ≤ limit s b r ((1-t)*l+t*h) := by
  have ⟨a,c⟩ := feasible.mp (le_refl (limit s b r l))
  have ⟨d,e⟩ := feasible.mp (le_refl (limit s b r h))
  have ok := sub_nonneg.mpr ht'
  rw [feasible]
  constructor
  · linarith only [mul_le_mul_of_nonneg_left a ok, mul_le_mul_of_nonneg_left d ht]
  · linarith only [mul_le_mul_of_nonneg_left c ok, mul_le_mul_of_nonneg_left e ht]

/-- Give both users the same service multiplier. Cover a fixed domestic task d.
The stock s excludes late reservations, which are kept fixed in both comparisons. -/
theorem common {z : ℝ} (pos : 0 < z) (s b d : ℝ) :
    z * limit s b 0 (d/z) = min ((z*b+d)/2) (z*s-d) := by
  unfold limit
  rw [mul_min_of_nonneg _ _ pos.le]
  congr 1 <;> field_simp
  ring

theorem common_mono {z w s b : ℝ} (pos : 0 < z) (inc : z ≤ w)
    (hs : 0 ≤ s) (hb : 0 ≤ b) (d : ℝ) :
    z * limit s b 0 (d/z) ≤ w * limit s b 0 (d/w) := by
  rw [common pos, common (lt_of_lt_of_le pos inc)]
  exact min_le_min (by linarith only [mul_le_mul_of_nonneg_right inc hb])
    (by linarith only [mul_le_mul_of_nonneg_right inc hs])

end
end ResearchLab.PriorOrders
