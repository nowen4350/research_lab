import ResearchLab.Economics.MarketOverlap
import Mathlib.Tactic.FieldSimp

/-! A common peak limits how little residual service is available across sites.
The exact robust allocation also needs a richness condition on the set of
possible histories. A pointwise cut alone cannot ensure that condition. -/

namespace ResearchLab.Coincident

open Finset ResearchLab.MarketOverlap
variable {ι : Type*} {s : Finset ι} {b r : ι → ℝ} {v : ℝ}

/-- Residual supply may be concentrated anywhere. If one site alone has
more residual than installed, it supplies at least the minimum installation.
Otherwise the whole residual can be used. -/
theorem floor (hr : ∀ i ∈ s, 0 ≤ r i) (hb : ∀ i ∈ s, v ≤ b i)
    (hv : 0 ≤ v) (total : v ≤ ∑ i ∈ s, r i) : v ≤ matched s b r := by
  by_cases fits : ∀ i ∈ s, r i ≤ b i
  · have eq : matched s b r = ∑ i ∈ s, r i :=
      sum_congr rfl fun i hi => min_eq_right (fits i hi)
    exact eq.symm ▸ total
  push Not at fits
  obtain ⟨i,hi,h⟩ := fits
  have nonneg : ∀ j ∈ s, 0 ≤ min (b j) (r j) :=
    fun j hj => le_min (hv.trans (hb j hj)) (hr j hj)
  calc
    v ≤ b i := hb i hi
    _ = min (b i) (r i) := (min_eq_left h.le).symm
    _ ≤ matched s b r := single_le_sum nonneg hi

theorem ceiling (s : Finset ι) (b r : ι → ℝ) :
    matched s b r ≤ ∑ i ∈ s, r i :=
  sum_le_sum fun _ _ => min_le_right _ _

/-- Every realized row of every admissible history is a possible residual vector. -/
def Secures (s : Finset ι) (possible : (ι → ℝ) → Prop) (b : ι → ℝ) (v : ℝ) : Prop :=
  ∀ r, possible r → v ≤ matched s b r

/-- For each site there must be a history in which all other sites have
no residual at some common hour. Additional information can exclude such histories. -/
def Concentrates (s : Finset ι) (possible : (ι → ℝ) → Prop) : Prop :=
  ∀ i ∈ s, ∃ r, possible r ∧ ∀ j ∈ s, j ≠ i → r j = 0

variable {possible : (ι → ℝ) → Prop} {w budget : ℝ}

theorem per_site (many : Concentrates s possible) (hb : ∀ i ∈ s, 0 ≤ b i)
    (h : Secures s possible b v) (i : ι) (hi : i ∈ s) : v ≤ b i := by
  obtain ⟨r, mem, z⟩ := many i hi
  have eq : matched s b r = min (b i) (r i) := by
    unfold matched
    apply sum_eq_single_of_mem i hi
    intro j hj ne
    rw [z j hj ne, min_eq_right (hb j hj)]
  exact (h r mem).trans (eq.trans_le (min_le_left _ _))

theorem capital (many : Concentrates s possible) (hb : ∀ i ∈ s, 0 ≤ b i)
    (h : Secures s possible b v) (cost : ∑ i ∈ s, b i ≤ budget) :
    (s.card : ℝ) * v ≤ budget := by
  have summed := (sum_le_sum (s := s) (per_site many hb h)).trans cost
  simpa using summed

/-- The one-hour guarantee with prior site choice costs one copy at every site. -/
theorem equal (residual : ∀ r, possible r → (∀ i ∈ s, 0 ≤ r i) ∧ w ≤ ∑ i ∈ s, r i)
    (hv : 0 ≤ v) (enough : v ≤ w) :
    Secures s possible (fun _ => v) v := by
  intro r hr
  obtain ⟨pos, total⟩ := residual r hr
  exact floor pos (fun _ _ => le_rfl) hv (enough.trans total)

/-- The nonzero witness hour with residual w gives a universal ceiling.
Together with the concentration histories it makes equal allocation optimal. -/
theorem optimal (residual : ∀ r, possible r → (∀ i ∈ s, 0 ≤ r i) ∧ w ≤ ∑ i ∈ s, r i)
    (many : Concentrates s possible) (peak : ∃ r, possible r ∧ ∑ i ∈ s, r i = w)
    (sites : 0 < (s.card : ℝ)) (hw : 0 ≤ w) (cash : 0 ≤ budget) :
    IsGreatest {v : ℝ | ∃ b : ι → ℝ, (∀ i ∈ s, 0 ≤ b i) ∧
      (∑ i ∈ s, b i) ≤ budget ∧ Secures s possible b v}
      (min w (budget / s.card)) := by
  have pos := le_min hw (div_nonneg cash sites.le)
  constructor
  · refine ⟨fun _ => min w (budget / s.card), fun _ _ => pos, ?_,
      equal residual pos (min_le_left _ _)⟩
    simpa [mul_comm] using
      (le_div_iff₀ sites).mp (min_le_right w (budget / s.card))
  · rintro v ⟨b, hb, cost, h⟩
    obtain ⟨r, mem, live⟩ := peak
    apply le_min ((h r mem).trans ((ceiling s b r).trans live.le))
    rw [le_div_iff₀ sites, mul_comm]
    exact capital many hb h cost

end ResearchLab.Coincident
