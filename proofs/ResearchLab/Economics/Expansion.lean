import ResearchLab.Economics.Capital

/-! An optional project adds dated slots. Its price and the software charge
come out of the same budget. There is no payoff for unused capacity. -/

namespace ResearchLab.Capital

open ResearchLab.Flow

/-- With positive variable cost, a funding ceiling follows from the bill.
Natural subtraction also covers the case where setup alone exceeds budget. -/
theorem funding_limit (budget setup price q : Nat) (positive : 0 < price) :
    affordable budget setup price q ↔ q ≤ (budget - setup) / price := by
  rw [affordable, Nat.le_div_iff_mul_le positive, Nat.mul_comm q price]
  by_cases h : q = 0
  · simp [h]
  · have : 0 < price * q := Nat.mul_pos positive (by omega)
    omega

/-- Maximum quantity for one line. A zero unit price still requires setup. -/
def output (a c : Nat → Nat) (n kits budget setup price : Nat) : Nat :=
  let limit := min kits (greedy a c n)
  if price = 0 then (if setup ≤ budget then limit else 0)
  else min ((budget - setup) / price) limit

theorem output_exact (a c : Nat → Nat) (n kits budget setup price q : Nat) :
    attainable a c n kits budget setup price q ↔ q ≤ output a c n kits budget setup price := by
  by_cases free : price = 0
  · subst price
    rw [attainable_iff, ← deadline_iff]
    simp only [output, affordable, Nat.zero_mul, Nat.add_zero, if_true]
    split <;> omega
  · have pos : 0 < price := by omega
    simp only [output, if_neg free]
    exact output_iff _ _ _ _ _ _ _ _ _ (fun x => funding_limit _ _ _ x pos)

/-- The project is chosen once. It adds the specified slots to the common calendar. -/
def expanded (a c extra : Nat → Nat) (n kits budget setup price charge : Nat) : Nat :=
  max (output a c n kits budget setup price)
    (output a (fun t => c t + extra t) n kits budget (setup + charge) price)

theorem expanded_exact (a c extra : Nat → Nat) (n kits budget setup price charge q : Nat) :
    (attainable a c n kits budget setup price q ∨
      attainable a (fun t => c t + extra t) n kits budget (setup + charge) price q) ↔
    q ≤ expanded a c extra n kits budget setup price charge := by
  rw [output_exact, output_exact, expanded]
  omega

/-- More offered slots on every date preserve every feasible quantity. -/
theorem more_slots (a c d : Nat → Nat) (n kits budget setup price : Nat)
    (more : ∀ t < n, c t ≤ d t) :
    output a c n kits budget setup price ≤ output a d n kits budget setup price := by
  rw [← output_exact]
  obtain ⟨schedule, h, rest⟩ :=
    (output_exact a c n kits budget setup price _).mpr (Nat.le_refl _)
  refine ⟨schedule, ⟨h.1, ?_⟩, rest⟩
  intro t ht
  obtain ⟨m, v, offered⟩ := h.2 t ht
  exact ⟨m, v, Nat.le_trans offered (Nat.add_le_add_left (more t ht) _)⟩

theorem more_slots_expanded (a c d extra : Nat → Nat) (n kits budget setup price charge : Nat)
    (more : ∀ t < n, c t ≤ d t) :
    expanded a c extra n kits budget setup price charge ≤
    expanded a d extra n kits budget setup price charge := by
  have base := more_slots a c d n kits budget setup price more
  have project := more_slots a (fun t => c t + extra t) (fun t => d t + extra t)
    n kits budget (setup + charge) price (fun t ht => Nat.add_le_add_right (more t ht) _)
  unfold expanded
  omega

/-- If the unexpanded line misses a positive target, solve for the project price.
The variable bill and the existing setup bill must fit even at zero project cost. -/
theorem project_limit (a c extra : Nat → Nat) (n kits budget setup price charge q : Nat)
    (positive : 0 < q) (short : output a c n kits budget setup price < q) :
    q ≤ expanded a c extra n kits budget setup price charge ↔
    q ≤ min kits (greedy a (fun t => c t + extra t) n) ∧
    setup + price * q ≤ budget ∧ charge ≤ budget - setup - price * q := by
  rw [← expanded_exact, output_exact, setup_limit _ _ _ _ _ _ _ _ positive]
  omega

end ResearchLab.Capital
