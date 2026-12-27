import ResearchLab.Economics.Incidence
import ResearchLab.Economics.Exposure

/-! A fee can reappear as a retained claim on the other side of a border.
The application must assign the claimants. Nothing here estimates a tax rate,
control of a firm, price pass-through or demand. -/

namespace ResearchLab.CrossBorder

open ResearchLab.Incidence

/-- Payroll is fixed. A fraction of the receipts lost by the exporter
reappears at the buyer. The importer can lose part of its saving at the seller. -/
def loss (outbound inbound linkedX linkedM a b cutX cutM : ℝ) : ℝ :=
  (outbound + (1-a) * linkedX) * cutX - (inbound + (1-b) * linkedM) * cutM

/-- Group loss as the fall in four contributions to receipts, in the same currency.
A, B, C and D are arbitrary payrolls. -/
theorem accounts (x m r s a b d e A B C D : ℝ) :
    loss x m r s a b d e =
      (account 0 1 1 x A - account 0 1 1 ((1-d)*x) A) +
      (account 1 0 0 m B - account 1 0 0 ((1-e)*m) B) +
      (account a 1 1 r C - account a 1 1 ((1-d)*r) C) +
      (account 1 b 0 s D - account 1 b 0 ((1-e)*s) D) := by
  unfold loss account
  ring

theorem bounds (x m r s a b d e : ℝ) (hr : 0 ≤ r) (hs : 0 ≤ s)
    (ha : 0 ≤ a ∧ a ≤ 1) (hb : 0 ≤ b ∧ b ≤ 1) (hd : 0 ≤ d) (he : 0 ≤ e) :
    x*d - (m+s)*e ≤ loss x m r s a b d e ∧ loss x m r s a b d e ≤ (x+r)*d - m*e := by
  unfold loss
  have ar := mul_nonneg (mul_nonneg ha.1 hr) hd
  have ar' := mul_nonneg (mul_nonneg (sub_nonneg.mpr ha.2) hr) hd
  have bs := mul_nonneg (mul_nonneg hb.1 hs) he
  have bs' := mul_nonneg (mul_nonneg (sub_nonneg.mpr hb.2) hs) he
  constructor <;> linarith

theorem corners (x m r s d e : ℝ) :
    loss x m r s 1 0 d e = x*d - (m+s)*e ∧
    loss x m r s 0 1 d e = (x+r)*d - m*e ∧
    loss x m r s 1 1 d e = x*d - m*e ∧
    loss x m r s 0 0 d e = (x+r)*d - (m+s)*e := by
  simp [loss]

/-- Preserve the trade balance while both service flows scale at one rate.
q is the fraction of fees lost in receipts, and k multiplies execution receipts.
The characterization also covers a negative execution balance. -/
theorem replace_iff (sx sm cx cm q k : ℝ) :
    sx - sm + (cx - cm) ≤ (1-q)*(sx-sm) + k*(cx-cm) ↔
       q * (sx-sm) ≤ (k-1)*(cx-cm) := by
  constructor <;> intro h <;> linarith

theorem no_expansion (bill margin k : ℝ) (h : 0 < bill) (negative : margin ≤ 0)
    (higher : 1 ≤ k) : ¬ bill ≤ (k-1)*margin :=
  not_le.mpr (lt_of_le_of_lt (mul_nonpos_of_nonneg_of_nonpos (sub_nonneg.mpr higher) negative) h)

/-- In continuous mass units a location's sector supply minus its total sold
at home is a floor on sales of the sector outside the host. -/
theorem nonlocal_floor (sector host inHost outside : ℝ)
    (total : inHost+outside = sector) (budget : inHost ≤ host) :
    sector-host ≤ outside := by linarith

end ResearchLab.CrossBorder
