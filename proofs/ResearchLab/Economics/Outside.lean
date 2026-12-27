import ResearchLab.Economics.Authority

/-! One deadline and one dispute. A claimant retains the same stake if an
attempt fails. The sponsor then can recoup some of its outside option.
Values are relative to settlement and already account for all sunk costs. -/
namespace ResearchLab.Outside
noncomputable section

/-- One released configuration and one compatible kit per installation.
Prior orders have priority. Only eligible surplus can be substituted. -/
def units (released kits prior eligible : ℕ) : ℕ :=
  min eligible (min released kits - prior)

theorem protected_first (released kits prior eligible : ℕ) :
    min prior (min released kits) + units released kits prior eligible ≤
      min released kits := by
  unfold units
  omega

/-- Pay the activation fee only when exercising the alternative. -/
def optionValue (n : ℕ) (margin fee : ℝ) : ℝ := max 0 (n * margin - fee)

/-- A refusal produces force with probability p. w is expected outside value
if no demand is made. l is expected recovery after resistance, including
the probability of no force. Both expectations condition on the public signal. -/
def demand (b h s c p w l : ℝ) : Prop :=
  if 0 < (1-p)*b - p*h then w < p*(b-s) + l - c else w < b - c

def force (b h s c p w l : ℝ) : ℝ :=
  if 0 < (1-p)*b - p*h then (if w < p*(b-s) + l - c then p else 0) else 0

/-- When the claimant yields there is no second chance to use the substitute. -/
def effective (b h c p w l : ℝ) : ℝ :=
  if 0 < (1-p)*b - p*h then c+w-l else c+w

theorem choice (b h s c p w l : ℝ) :
    demand b h s c p w l ↔ Authority.invokes b h s (effective b h c p w l) p := by
  unfold demand Authority.invokes effective
  split <;> simp_all <;> constructor <;> intro <;> linarith

/-- For incidence alone it suffices to pass the forgone value on resistance. -/
theorem reduce (b h s c p w l : ℝ) :
    force b h s c p w l = Authority.incidence b h s (c+w-l) p := by
  have eq : w < p*(b-s) + l - c ↔ c+w-l < p*(b-s) := by
    constructor <;> intro <;> linarith
  simp only [force, Authority.incidence, eq]

theorem window {b h s c p w l : ℝ} (charge : 0 ≤ c) (recovery : l ≤ w)
    (stake : 0 < b-s) (both : 0 < b+h) :
    0 < force b h s c p w l ↔ (c+w-l)/(b-s) < p ∧ p < b/(b+h) := by
  rw [reduce]
  exact Authority.window (by linarith) stake both

/-- Any two upstream mechanisms with this cost ordering give the same
direction of change at a fixed response probability. -/
theorem compare {b h s c p w l c' w' l' : ℝ} (prob : 0 ≤ p)
    (order : c+w-l ≤ c'+w'-l') :
    force b h s c' p w' l' ≤ force b h s c p w l := by
  rw [reduce, reduce]
  exact Authority.cheaper order prob

/-- For a fixed probability of recovering the option conditional on no force,
larger outside value cannot raise the chance of force. -/
theorem more_value {b h s c p w w' k : ℝ} (prob : 0 ≤ p)
    (lo : 0 ≤ k) (hi : k ≤ 1) (more : w ≤ w') :
    force b h s c p w' ((1-p)*k*w') ≤ force b h s c p w ((1-p)*k*w) := by
  apply compare prob
  have keep : 0 ≤ 1-(1-p)*k := by
    linarith [mul_nonneg prob lo]
  linarith [mul_nonneg keep (sub_nonneg.mpr more)]

end
end ResearchLab.Outside
