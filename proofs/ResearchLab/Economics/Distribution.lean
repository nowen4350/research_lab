import Mathlib.Data.Int.Basic

/-! Two producers decide whether to distribute parameters. A producer can
    restrict a segment of commercial reuse. The rival's policy matters here
    only through the public availability of weights. Payoffs need no common
    scale across producers. -/

namespace ResearchLab.Distribution

inductive Policy where
  | hosted
  | conditional
  | permissive
  deriving DecidableEq

open Policy

structure Firm where
  base : ℤ
  rivalEffect : ℤ
  adoption : ℤ
  diversion : ℤ

def publicWeights : Policy → Bool
  | hosted => false
  | _ => true

/-- Increment over keeping the model hosted, with conditions on reuse.
    rivalEffect can have either sign. -/
def net (i : Firm) (rival : Bool) : ℤ :=
  i.base + if rival then i.rivalEffect else 0

/-- Extra adoption and lost service profits from easing conditions. -/
def extra (i : Firm) : ℤ := i.adoption - i.diversion

def bestOpen (i : Firm) (rival : Bool) : ℤ := net i rival + max 0 (extra i)

def payout (i : Firm) (rival : Bool) : Policy → ℤ
  | hosted => 0
  | conditional => net i rival
  | permissive => net i rival + extra i

/-- A tie favors the policy disclosing less. -/
def pick (i : Firm) (rival : Bool) : Policy :=
  if 0 < bestOpen i rival then
    if 0 < extra i then permissive else conditional
  else hosted

def Pair (i j : Firm) (a b : Policy) : Prop :=
  a = pick i (publicWeights b) ∧ b = pick j (publicWeights a)

variable (i j : Firm) (r : Bool)

theorem optimum :
    payout i r (pick i r) = max 0 (bestOpen i r) := by
  unfold pick bestOpen
  split_ifs <;> simp only [payout] <;> omega

theorem incentive (a : Policy) :
    payout i r a ≤ payout i r (pick i r) := by
  rw [optimum]
  cases a <;> simp only [payout,bestOpen] <;> omega

theorem public_iff : publicWeights (pick i r) = true ↔ 0 < bestOpen i r := by
  unfold pick
  split_ifs <;> simp_all [publicWeights]

theorem conditional_iff : pick i r = conditional ↔
    0 < net i r ∧ i.adoption ≤ i.diversion := by
  unfold pick bestOpen extra
  split_ifs <;> simp_all <;> omega

theorem permissive_iff : pick i r = permissive ↔
    0 < net i r + extra i ∧ i.diversion < i.adoption := by
  unfold pick bestOpen extra
  split_ifs <;> simp_all <;> omega

theorem hosted_iff : pick i r = hosted ↔ bestOpen i r ≤ 0 := by
  unfold pick
  split_ifs <;> simp_all

/-- Fixed points are pure Nash equilibria. The converse can fail at ties. -/
theorem equilibrium (a b : Policy) (h : Pair i j a b) (x y : Policy) :
    payout i (publicWeights b) x ≤ payout i (publicWeights b) a ∧
    payout j (publicWeights a) y ≤ payout j (publicWeights a) b := by
  constructor
  · conv_rhs => rw [h.1]
    exact incentive ..
  · conv_rhs => rw [h.2]
    exact incentive ..

theorem neither : Pair i j hosted hosted ↔
    bestOpen i false ≤ 0 ∧ bestOpen j false ≤ 0 := by
  simp only [Pair,publicWeights,eq_comm (a := hosted),hosted_iff]

/-- Exact condition for the existence of a fixed point with both releasing. -/
theorem both :
    (∃ a b, Pair i j a b ∧ publicWeights a = true ∧ publicWeights b = true) ↔
    0 < bestOpen i true ∧ 0 < bestOpen j true := by
  constructor
  · rintro ⟨a,b,⟨ha,hb⟩,pa,pb⟩
    rw [pb] at ha
    rw [pa] at hb
    rw [ha, public_iff] at pa
    rw [hb, public_iff] at pb
    exact ⟨pa,pb⟩
  · rintro ⟨x,y⟩
    have hi := (public_iff i true).mpr x
    have hj := (public_iff j true).mpr y
    exact ⟨_,_,⟨by rw [hj],by rw [hi]⟩,hi,hj⟩

theorem one :
    (∃ a, Pair i j a hosted ∧ publicWeights a = true) ↔
    0 < bestOpen i false ∧ bestOpen j true ≤ 0 := by
  constructor
  · rintro ⟨a,⟨ha,hb⟩,pa⟩
    rw [pa] at hb
    rw [ha, publicWeights, public_iff] at pa
    exact ⟨pa,(hosted_iff ..).mp hb.symm⟩
  · rintro ⟨x,y⟩
    have hi := (public_iff i false).mpr x
    exact ⟨pick i false,⟨rfl,by rw [hi, (hosted_iff ..).mpr y]⟩,hi⟩

/-- If both firms would release alone but neither against a releasing rival,
    at least one public release survives in either asymmetric equilibrium. -/
theorem substitutes (ix : 0 < bestOpen i false) (iy : bestOpen i true ≤ 0)
    (jx : 0 < bestOpen j false) (jy : bestOpen j true ≤ 0) :
    (∃ a, Pair i j a hosted ∧ publicWeights a = true) ∧
    (∃ b, Pair j i b hosted ∧ publicWeights b = true) ∧
    (∀ a b, Pair i j a b → publicWeights a ≠ publicWeights b) := by
  refine ⟨(one ..).mpr ⟨ix,jy⟩, (one ..).mpr ⟨jx,iy⟩, ?_⟩
  rintro a b ⟨ha,_⟩ eq
  rw [ha] at eq
  cases h : publicWeights b
  · rw [h, (public_iff ..).mpr ix] at eq
    contradiction
  · rw [h,public_iff] at eq
    omega

/-- A higher diversion cost alone can change the terms while leaving
    the distribution decision unchanged, including for the rival. -/
theorem tighten (lost : ℤ) (base : 0 < net i r) (low : i.diversion < i.adoption)
    (high : i.adoption ≤ lost) :
    pick i r = permissive ∧ pick {i with diversion := lost} r = conditional ∧
    pick j (publicWeights (pick i r)) =
      pick j (publicWeights (pick {i with diversion := lost} r)) := by
  have before := (permissive_iff i r).mpr ⟨by unfold extra; omega,low⟩
  have after := (conditional_iff {i with diversion := lost} r).mpr ⟨base,high⟩
  exact ⟨before,after,by rw [before,after]; rfl⟩

end ResearchLab.Distribution
