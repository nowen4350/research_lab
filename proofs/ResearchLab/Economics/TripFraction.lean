import ResearchLab.Economics.TripSearch

/-!
The smallest exchange is a shortest-denominator fraction in [a/b,u/v].
Use adjacent fractions l/d and r/e, starting at 0/1 and 1/0. Jump across
a whole run on the same side. Only the interval comparisons and integer
arithmetic remain at run time. No quoted fraction or outside oracle.
-/
namespace ResearchLab.Trips

def shortest (m : Menu) (p : Nat) : Prop :=
  width m p ∧ ∀ w, width m w → p ≤ w

/-- Move a strict lower endpoint through a non-strict comparison. Both
fractions can use a zero *outer* denominator in projective coordinates. -/
theorem strict_left {l d a b q p : Nat} (hl : b * l < a * d)
    (hr : a * p ≤ b * q) (hp : 0 < p) : l * p < d * q := by
  apply Nat.lt_of_mul_lt_mul_left (a := b)
  calc
    b * (l * p) = b * l * p := by ac_rfl
    _ < a * d * p := Nat.mul_lt_mul_of_pos_right hl hp
    _ = d * (a * p) := by ac_rfl
    _ ≤ d * (b * q) := Nat.mul_le_mul_left d hr
    _ = b * (d * q) := by ac_rfl

theorem strict_right {r e u v q p : Nat} (hr : u * e < v * r)
    (hl : v * q ≤ u * p) (hp : 0 < p) : e * q < r * p := by
  apply Nat.lt_of_mul_lt_mul_left (a := v)
  calc
    v * (e * q) = e * (v * q) := by ac_rfl
    _ ≤ e * (u * p) := Nat.mul_le_mul_left e hl
    _ = u * e * p := by ac_rfl
    _ < v * r * p := Nat.mul_lt_mul_of_pos_right hr hp
    _ = v * (r * p) := by ac_rfl

/-- Integer coordinates between adjacent fractions are both positive.
The denominator is therefore at least the sum of their denominators. -/
theorem near_bound {m : Menu} {l d r e p : Nat} (hl : m.b * l < m.a * d)
    (hr : m.u * e < m.v * r) (det : r * d = l * e + 1) (hw : width m p) :
    d + e ≤ p := by
  obtain ⟨q, hp, size, price⟩ := hw
  have one := Nat.mul_le_mul_left e (strict_left hl size hp)
  have two := Nat.mul_le_mul_left d (strict_right hr price hp)
  rw [Nat.mul_succ] at one two
  have eq : d * (r * p) = e * (l * p) + p := by
    calc
      d * (r * p) = r * d * p := by ac_rfl
      _ = (l * e + 1) * p := by rw [det]
      _ = e * (l * p) + p := by rw [Nat.add_mul, Nat.one_mul]; congr 1; ac_rfl
  have mid : e * (d * q) = d * (e * q) := by ac_rfl
  omega

def jump (x y : Nat) : Nat := (x - 1) / y

theorem jump_spec {x y : Nat} (hy : 0 < y) (h : y < x) :
    0 < jump x y ∧ jump x y * y < x := by
  unfold jump
  exact ⟨Nat.div_pos (by omega) hy, Nat.lt_of_le_of_lt (Nat.div_mul_le_self _ _) (by omega)⟩

/-- Strictly move the left endpoint, preserving adjacency and the upper
bracket. The same calculation after inversion moves the other endpoint. -/
theorem advance {a b l d r e : Nat} (hr : a * e < b * r)
    (det : r * d = l * e + 1) (skip : b * (l + r) < a * (d + e)) :
    let k := jump (a*d - b*l) (b*r - a*e)
    0 < k ∧ b * (l + k*r) < a * (d + k*e) ∧
      r * (d + k*e) = (l + k*r) * e + 1 := by
  rw [Nat.mul_add, Nat.mul_add] at skip
  let k := jump (a*d - b*l) (b*r - a*e)
  obtain ⟨pos, small⟩ := jump_spec (x := a*d - b*l) (y := b*r - a*e) (by omega) (by omega)
  change k * (b*r-a*e) < _ at small
  rw [Nat.mul_sub, show k * (b*r) = b * (k*r) by ac_rfl,
    show k * (a*e) = a * (k*e) by ac_rfl] at small
  refine ⟨pos, ?_, ?_⟩
  · change b * (l + k*r) < a * (d + k*e)
    rw [Nat.mul_add, Nat.mul_add]
    omega
  · change r * (d + k*e) = (l + k*r) * e + 1
    rw [Nat.mul_add, Nat.add_mul, show r * (k*e) = k*r*e by ac_rfl]
    omega


/-- Adjacent endpoints bracket the entire acceptable interval. The fuel
proof uses the legal endpoint a/b, so the exhaustion branch is impossible. -/
def descend (m : Menu) (fuel l d r e : Nat) (hd : 0 < d) (he : 0 < e)
    (hl : m.b * l < m.a * d) (hr : m.u * e < m.v * r)
    (det : r * d = l * e + 1) (room : m.b < d + e + fuel) :
    {p : Nat // shortest m p} :=
  match fuel with
  | 0 => by
    have := near_bound hl hr det (default_width m)
    omega
  | n + 1 =>
    if small : m.b * (l+r) < m.a * (d+e) then
      let k := jump (m.a*d - m.b*l) (m.b*r - m.a*e)
      have right : m.a * e < m.b * r := by
        rw [Nat.mul_comm m.a e, Nat.mul_comm m.b r]
        exact strict_right hr (by rw [Nat.mul_comm m.v m.a, Nat.mul_comm m.u m.b]; exact m.ordered) m.b_pos
      have adv := advance right det small
      have pos : 0 < k := adv.1
      have grow := Nat.mul_pos pos he
      descend m n (l+k*r) (d+k*e) r e (by omega) he adv.2.1 hr adv.2.2 (by omega)
    else if large : m.u * (d+e) < m.v * (l+r) then
      let k := jump (m.v*r - m.u*e) (m.u*d - m.v*l)
      have left : m.v * l < m.u * d := by
        rw [Nat.mul_comm m.v l, Nat.mul_comm m.u d]
        exact strict_left hl m.ordered m.v_pos
      have other : d*r = e*l+1 := by rw [Nat.mul_comm d, Nat.mul_comm e, det]
      have sw : m.u * (e+d) < m.v * (r+l) := by
        rw [Nat.add_comm e d, Nat.add_comm r l]
        exact large
      have adv := advance left other sw
      have pos : 0 < k := adv.1
      have grow := Nat.mul_pos pos hd
      descend m n l d (r+k*l) (e+k*d) hd (by omega) hl adv.2.1
        (by rw [Nat.mul_comm _ d, Nat.mul_comm l]; exact adv.2.2) (by omega)
    else
      ⟨d+e, ⟨l+r, by omega, Nat.le_of_not_lt small, Nat.le_of_not_lt large⟩,
        fun _ h => near_bound hl hr det h⟩

/-- Check for a whole-number exchange first. Otherwise the interval fits
strictly between adjacent integers, and the two starting denominators are 1. -/
def findWidth (m : Menu) : {p : Nat // shortest m p} :=
  let l := (m.a-1) / m.b
  have ha := m.a_pos
  have bot : m.b * l < m.a := by
    have t := Nat.div_mul_le_self (m.a-1) m.b
    change l * m.b ≤ _ at t
    rw [Nat.mul_comm] at t
    omega
  if whole : m.v * (l+1) ≤ m.u then
    have top : m.a ≤ m.b * (l+1) := by
      have h : (m.a-1) / m.b < l + 1 := Nat.lt_succ_self l
      rw [Nat.div_lt_iff_lt_mul m.b_pos, Nat.mul_comm] at h
      omega
    ⟨1, ⟨l+1, by decide, by simpa using top, by simpa using whole⟩,
      fun _ ⟨_, h⟩ => h.1⟩
  else
    descend m m.b l 1 (l+1) 1 (by decide) (by decide)
      (by simpa using bot) (by simpa using Nat.lt_of_not_ge whole) (by simp) (by omega)

/-- The computed denominator is the exact first width that works for
every order for this menu. -/
theorem uniform (m : Menu) (w : Nat) :
    (∀ r, covers m r w) ↔ (findWidth m).val ≤ w := by
  rw [sharp]
  constructor
  · rintro ⟨p, pw, hw⟩
    exact Nat.le_trans ((findWidth m).property.2 p hw) pw
  · exact fun h => ⟨_, h, (findWidth m).property.1⟩

end ResearchLab.Trips
