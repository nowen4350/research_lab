import ResearchLab.Economics.Expansion

/-! A design date and a qualification date precede a production ramp.
Arrivals and usable slots are dated relative to the later of these two
gates. Fees and costs are nonnegative integers in the same accounting unit. -/

namespace ResearchLab.Launch
open ResearchLab.Flow ResearchLab.Capital

structure Line where
  arrivals : Nat → Nat
  slots : Nat → Nat
  qualified : Nat
  kits : Nat
  setup : Nat
  unit : Nat
  positive : 0 < unit

variable (l : Line)

/-- The clock starts only after both prerequisites are available. -/
def elapsed (deadline design : Nat) : Nat := deadline - max design l.qualified

def timely (deadline design : Nat) : Nat :=
  min l.kits (greedy l.arrivals l.slots (elapsed l deadline design))

def affordableUnits (budget fee : Nat) : Nat := (budget - (l.setup + fee)) / l.unit

def make (deadline budget design fee : Nat) : Nat :=
  min (timely l deadline design) (affordableUnits l budget fee)

theorem schedule_iff (deadline budget design fee q : Nat) :
    attainable l.arrivals l.slots (elapsed l deadline design) l.kits
      budget (l.setup + fee) l.unit q ↔ q ≤ make l deadline budget design fee := by
  have pos := l.positive
  rw [output_exact]
  simp only [output, if_neg (Nat.ne_of_gt pos), make, timely, affordableUnits, Nat.min_comm]

theorem earlier (deadline before after : Nat) (h : after ≤ before) :
    timely l deadline before ≤ timely l deadline after := by
  have steps (i j : Nat) (hij : i ≤ j) :
      greedy l.arrivals l.slots i ≤ greedy l.arrivals l.slots j := by
    obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le hij
    induction k with
    | zero => exact Nat.le_refl _
    | succ k ih =>
      have := available l.arrivals l.slots (i+k)
      rw [← Nat.add_assoc, greedy, total]
      omega
  unfold timely
  have := steps (elapsed l deadline before) (elapsed l deadline after)
    (by unfold elapsed; omega)
  omega

theorem cheaper (budget before after : Nat) (h : after ≤ before) :
    affordableUnits l budget before ≤ affordableUnits l budget after :=
  Nat.div_le_div_right (by omega)

/-- Speed is worthless below the other gate. -/
theorem blocked (deadline budget d d' fee : Nat) (h : d ≤ l.qualified) (h' : d' ≤ d) :
    make l deadline budget d fee = make l deadline budget d' fee := by
  simp only [make, timely, elapsed, Nat.max_eq_right h, Nat.max_eq_right (Nat.le_trans h' h)]

/-- The extra benefit from making both changes is exactly the overlap
between newly affordable unit ranks and newly timely unit ranks. -/
theorem overlap (deadline budget d d' f f' : Nat) (speed : d' ≤ d) (cut : f' ≤ f) :
    make l deadline budget d' f' + make l deadline budget d f =
      make l deadline budget d f' + make l deadline budget d' f +
        (make l deadline budget d' f' -
          max (timely l deadline d) (affordableUnits l budget f)) := by
  have := earlier l deadline d d' speed
  have := cheaper l budget f f' cut
  unfold make
  omega

/-- A negative interaction over a menu of lines requires switching.
It is enough for one line to be optimal at both single-change choices. -/
theorem common_winner (deadline budget d d' f f' : Nat) (speed : d' ≤ d) (cut : f' ≤ f)
    (best : Nat → Nat → Nat)
    (baseline : make l deadline budget d f ≤ best d f)
    (joint : make l deadline budget d' f' ≤ best d' f')
    (price : best d f' = make l deadline budget d f')
    (time : best d' f = make l deadline budget d' f) :
    best d f' + best d' f ≤ best d' f' + best d f := by
  have := overlap l deadline budget d d' f f' speed cut
  omega

/-- Same budget, fee, unit cost, kits and arrivals, with one period of
unknown usable slots. Any response from zero to the full cost saving is
compatible with the same baseline, even at maximum feasible production. -/
def witness (stock slots : Nat) : Line :=
  ⟨fun _ => stock, fun _ => slots, 0, stock, 0, 1, by decide⟩

theorem response_iff (base saving gain : Nat) :
    (∃ slots, let l := witness (base+saving) slots
              make l 1 (base+saving) 0 saving = base ∧
              make l 1 (base+saving) 0 0 = base+gain) ↔ gain ≤ saving := by
  constructor
  · rintro ⟨slots, _, h⟩
    simp only [make, timely, witness] at h
    omega
  · intro h
    refine ⟨base+gain, ?_⟩
    simp [make, timely, elapsed, affordableUnits, witness, greedy, total]
    <;> omega

end ResearchLab.Launch
