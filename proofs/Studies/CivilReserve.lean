import ResearchLab.Economics.CivilReserve
import Mathlib.Tactic.NormNum

namespace Studies.CivilReserve
open ResearchLab.CivilReserve

def serviceBill : Nat := 135596852542868609
def equipmentBill : Nat := 1102616442952212227
def importBill : Nat := 914087860514035083
def available : Nat := 1436832242818770000

def sums : List Nat := [serviceBill, equipmentBill, importBill, available]

/-- Conditional on the four integer dot products, even giving the US every
allowed import and forgiving all exports cannot work at a quarter of each
non-China import line. 1.4 is 90% of equipment investment plus a 50% call. -/
theorem threshold {I : Type*} (s : Finset I) (w cap : I → ℚ) (used : I → I → ℚ)
    (services equipment foreign x : I → ℚ) (r : ℚ)
    (hw : ∀ i ∈ s, 0 ≤ w i) (hx : ∀ j ∈ s, 0 ≤ x j ∧ x j ≤ 1)
    (balance : ∀ i ∈ s, 9/10 * services i + 14/10 * equipment i + (∑ j ∈ s, used i j * x j)
        ≤ cap i * x i + r * foreign i)
    (hs : cost s w services = serviceBill) (he : cost s w equipment = equipmentBill)
    (hi : cost s w foreign = importBill) (hc : credit s w cap used = available) :
    250378 / 1000000 < r := by
  have h := bound s w cap used services equipment foreign x (9/10) (14/10) r hw hx balance
  rw [hs, he, hc, hi] at h
  norm_num [serviceBill, equipmentBill, importBill, available] at h
  linarith only [h]

end Studies.CivilReserve
