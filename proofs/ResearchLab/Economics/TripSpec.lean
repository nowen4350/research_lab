import Std

/-!
Two trip types with integer capacities and prices. Type x costs at least as much
per delivered unit as type y. Either type can be larger. Surplus may be discarded.
This interface states the optimization problem independently of any algorithm.
-/
namespace ResearchLab.Trips

structure Menu where
  a : Nat
  b : Nat
  u : Nat
  v : Nat
  a_pos : 0 < a
  b_pos : 0 < b
  u_pos : 0 < u
  v_pos : 0 < v
  ordered : a * v ≤ b * u

structure Order where
  demand : Nat
  trips : Nat
  xCap : Nat
  yCap : Nat
  deriving Repr

abbrev Plan := Nat × Nat

def feasible (m : Menu) (o : Order) (z : Plan) : Prop :=
  z.1 ≤ o.xCap ∧ z.2 ≤ o.yCap ∧ z.1 + z.2 ≤ o.trips ∧
    o.demand ≤ m.a * z.1 + m.b * z.2

def bill (m : Menu) (z : Plan) : Nat := m.u * z.1 + m.v * z.2

def correct (m : Menu) (o : Order) : Option Plan → Prop
  | none => ∀ z, ¬ feasible m o z
  | some z => feasible m o z ∧ ∀ w, feasible m o w → bill m z ≤ bill m w

abbrev Planner := (m : Menu) → (o : Order) → { result : Option Plan // correct m o result }

end ResearchLab.Trips
