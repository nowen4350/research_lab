import ResearchLab.Economics.Replacement
import ResearchLab.Economics.OrderStatus

/-! January–October 2026, individual US import items, HS 841510.
One customs arrival fills one same-month order or may be held. -/

namespace Studies.ImportCalendar
open ResearchLab.Replacement

def monthly : List (Nat × Nat) :=
  [(489520,53893),(1098430,107357),(1856998,208176),(2483139,229705),
   (1643944,222489),(220352,55895),(185648,51834),(178999,76106),
   (177179,99057),(121918,42370)]

def direct : List Period := monthly.map fun q => ⟨q.1, q.1-q.2⟩

def delayed : List Period :=
  direct.take 2 ++ (direct.drop 2).map fun t => ⟨t.due, t.arrives + t.arrives/4⟩

/-- A surplus at the end coexists with misses early in the same path. -/
theorem early_misses (stock : Nat) :
    orders delayed = 8456127 ∧ supply delayed = 8779878 ∧
    missed stock delayed = 161250 - stock := by
  rw [gap]
  have h : reserve delayed = 161250 := by decide
  rw [h]
  exact ⟨by decide, by decide, rfl⟩

theorem march_cannot_fix (s : Nat) (low : s < 161250) :
    ∀ k, 0 < missed s (contract 2 k direct) := by
  apply too_late direct s 2 2 (by decide) (by decide)
  have d : orders (direct.take 2) = 1587950 := by decide
  have r : supply (direct.take 2) = 1426700 := by decide
  omega

/-- Minimum constant delivery on top of surviving arrivals, starting immediately.
The binding prefix ends in May. The horizon average alone would permit less. -/
theorem constant_iff (k : Nat) : missed 0 (contract 0 k direct) = 0 ↔ 164324 ≤ k := by
  rw [contract_iff]
  constructor
  · intro h
    have b := h 5 (by decide)
    have d : orders (direct.take 5) = 7572031 := by decide
    have r : supply (direct.take 5) = 6750411 := by decide
    omega
  · intro hk
    have tight := (contract_iff direct 0 0 164324).mp (by decide)
    intro n hn
    exact (tight n hn).trans (Nat.add_le_add_left (Nat.mul_le_mul_left _ hk) _)

/-- Given only two sets of losses, witnesses can realize every integer between
    the two extreme extra losses, including both endpoints. -/
theorem overlap (pool p q extra : Nat) (hp : p ≤ pool) (hq : q ≤ pool) :
    (∃ both onlyFirst neither : Nat, both + onlyFirst = p ∧ both + extra = q ∧
      both + onlyFirst + extra + neither = pool) ↔
    q-p ≤ extra ∧ extra ≤ min (pool-p) q :=
  ResearchLab.OrderStatus.range pool p q extra hp hq

end Studies.ImportCalendar
