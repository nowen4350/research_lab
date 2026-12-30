import Std

/-!
Minimize a signed linear term plus a weighted integer quotient on [0,n].
After stripping whole multiples, the quotient rises by at most one per step.
The best of all left block endpoints and the best of all right block endpoints
come from the same smaller problem, with the Euclidean remainder as divisor.
-/
namespace ResearchLab.FloorMinimum

structure Rule where
  a : Nat
  b : Nat
  k : Nat
  u : Int
  v : Int
  positive : 0 < b

variable (f : Rule)

def level (i : Nat) := (f.a * i + f.k) / f.b
def cost (i : Nat) : Int := f.u * i + f.v * level f i
def optimal (n i : Nat) : Prop := i ≤ n ∧ ∀ t, t ≤ n → cost f i ≤ cost f t
abbrev Answer (f : Rule) (n : Nat) := { i : Nat // optimal f n i }

/-- Strip off the slope and offset that divide by b exactly. -/
def reduce : Rule :=
  ⟨f.a % f.b, f.b, f.k % f.b, f.u + f.v * (f.a / f.b : Nat), f.v, f.positive⟩

theorem reduce_level (i : Nat) :
    level f i = level (reduce f) i + ((f.a / f.b) * i + f.k / f.b) := by
  have h : f.a * i + f.k =
      (f.a % f.b * i + f.k % f.b) + f.b * (f.a / f.b * i + f.k / f.b) := by
    have ha := congrArg (fun z => z * i) (Nat.mod_add_div f.a f.b)
    simp only [Nat.add_mul, Nat.mul_assoc] at ha
    have hk := Nat.mod_add_div f.k f.b
    rw [Nat.mul_add]
    omega
  simp only [level, reduce]
  rw [h, Nat.add_mul_div_left _ _ f.positive]

theorem reduce_cost (i : Nat) :
    cost f i = cost (reduce f) i + f.v * (f.k / f.b : Nat) := by
  unfold cost
  rw [reduce_level]
  simp only [reduce, Int.natCast_add, Int.natCast_mul, Int.mul_add, Int.add_mul, Int.mul_assoc]
  omega

theorem lift {n i : Nat} (h : optimal (reduce f) n i) : optimal f n i := by
  refine ⟨h.1, ?_⟩
  intro t ht
  rw [reduce_cost, reduce_cost f t]
  exact Int.add_le_add_right (h.2 t ht) _

theorem level_mono {i j : Nat} (h : i ≤ j) : level f i ≤ level f j :=
  Nat.div_le_div_right (Nat.add_le_add_right (Nat.mul_le_mul_left f.a h) _)

theorem one_step (small : f.a < f.b) (i : Nat) : level f (i+1) ≤ level f i + 1 := by
  have h : f.a * (i+1) + f.k ≤ (f.a*i + f.k) + f.b * 1 := by
    rw [Nat.mul_succ, Nat.mul_one]
    omega
  have d := Nat.div_le_div_right (c := f.b) h
  rw [Nat.add_mul_div_left _ _ f.positive] at d
  exact d

/-- Last index with quotient at most j, when the slope is positive and
the offset is smaller than the divisor. -/
def edge (j : Nat) : Nat := (f.b * j + (f.b-1-f.k)) / f.a

theorem edge_iff (ha : 0 < f.a) (hk : f.k < f.b) (i j : Nat) :
    level f i ≤ j ↔ i ≤ edge f j := by
  unfold level edge
  rw [← Nat.lt_succ_iff, Nat.div_lt_iff_lt_mul f.positive, Nat.succ_mul,
    Nat.mul_comm j f.b, Nat.le_div_iff_mul_le ha, Nat.mul_comm i f.a]
  omega

theorem ends (ha : 0 < f.a) (hk : f.k < f.b) (small : f.a < f.b) (j : Nat) :
    level f (edge f j) = j ∧ level f (edge f j + 1) = j+1 := by
  have h := (edge_iff f ha hk (edge f j) j).mpr (Nat.le_refl _)
  have h' : ¬ level f (edge f j + 1) ≤ j := by rw [edge_iff f ha hk]; omega
  have := one_step f small (edge f j)
  omega

theorem edge_lt (ha : 0 < f.a) (hk : f.k < f.b) {j n : Nat} (h : j < level f n) :
    edge f j < n := by
  have x := edge_iff f ha hk n j
  omega

def child (ha : 0 < f.a) : Rule :=
  ⟨f.b, f.a, f.b-1-f.k, f.v, f.u, ha⟩

theorem child_cost (ha : 0 < f.a) (hk : f.k < f.b) (small : f.a < f.b) (j : Nat) :
    cost f (edge f j) = cost (child f ha) j ∧
    cost f (edge f j + 1) = cost (child f ha) j + (f.u + f.v) := by
  obtain ⟨hl, hr⟩ := ends f ha hk small j
  unfold cost
  rw [hl, hr]
  change f.u * edge f j + f.v * j = f.v * j + f.u * edge f j ∧
    f.u * ((edge f j + 1 : Nat) : Int) + f.v * ((j+1 : Nat) : Int) =
      f.v * j + f.u * edge f j + (f.u + f.v)
  simp only [Int.natCast_add, Int.natCast_one, Int.mul_add, Int.mul_one]
  omega


def pick (i j : Nat) := if cost f i ≤ cost f j then i else j

theorem pick_spec (i j : Nat) :
    (pick f i j = i ∨ pick f i j = j) ∧
    cost f (pick f i j) ≤ cost f i ∧ cost f (pick f i j) ≤ cost f j := by
  unfold pick
  split <;> omega

theorem increasing {i j : Nat} (hu : 0 ≤ f.u) (hij : i ≤ j)
    (h : level f i = level f j) : cost f i ≤ cost f j := by
  unfold cost
  rw [h]
  exact Int.add_le_add_right (Int.mul_le_mul_of_nonneg_left (by omega) hu) _

theorem decreasing {i j : Nat} (hu : f.u ≤ 0) (hij : i ≤ j)
    (h : level f i = level f j) : cost f j ≤ cost f i := by
  unfold cost
  rw [h]
  exact Int.add_le_add_right (Int.mul_le_mul_of_nonpos_left hu (by omega)) _

/-- If the quotient never changes, one endpoint always suffices. -/
theorem flat (n : Nat) (hz : level f n = 0) : optimal f n (pick f 0 n) := by
  obtain ⟨whereAt, low, high⟩ := pick_spec f 0 n
  refine ⟨by omega, ?_⟩
  intro i hi
  have hn := level_mono f hi
  have h0 := level_mono f (Nat.zero_le i)
  by_cases pos : 0 ≤ f.u
  · exact Int.le_trans low (increasing f pos (Nat.zero_le _) (by omega))
  · exact Int.le_trans high (decreasing f (by omega) hi (by omega))

/-- On every run of constant quotient the objective is monotone.
For positive slope compare 0 and the point just after the best interior edge.
For negative slope compare n and the point just before the next rise. -/
def join (n j : Nat) : Nat :=
  if 0 ≤ f.u then pick f 0 (edge f j + 1) else pick f n (edge f j)

theorem join_optimal (ha : 0 < f.a) (hk : f.k < f.b) (small : f.a < f.b)
    (n j : Nat) (ne : 0 < level f n) (win : optimal (child f ha) (level f n - 1) j) :
    optimal f n (join f n j) := by
  have hj : j < level f n := by have := win.1; omega
  have edgeIn := edge_lt f ha hk hj
  have best (k : Nat) (h : k < level f n) :
      cost f (edge f j) ≤ cost f (edge f k) ∧
      cost f (edge f j + 1) ≤ cost f (edge f k + 1) := by
    have w := win.2 k (by omega)
    obtain ⟨a1, a2⟩ := child_cost f ha hk small j
    obtain ⟨b1, b2⟩ := child_cost f ha hk small k
    omega
  unfold join
  split
  · rename_i pos
    obtain ⟨atEdge, left, right⟩ := pick_spec f 0 (edge f j + 1)
    refine ⟨by omega, ?_⟩
    intro i hi
    have hn := level_mono f hi
    by_cases first : level f i = 0
    · have h0 := level_mono f (Nat.zero_le i)
      exact Int.le_trans left (increasing f pos (Nat.zero_le _) (by omega))
    · let k := level f i - 1
      have rise : k+1 = level f i := by unfold k; omega
      have x := edge_iff f ha hk i k
      have within : edge f k + 1 ≤ i := by omega
      have agree := (ends f ha hk small k).2.trans rise
      exact Int.le_trans right (Int.le_trans (best k (by omega)).2 (increasing f pos within agree))
  · rename_i neg
    have hu : f.u ≤ 0 := by omega
    obtain ⟨atEdge, last, right⟩ := pick_spec f n (edge f j)
    refine ⟨by omega, ?_⟩
    intro i hi
    have hn := level_mono f hi
    by_cases final : level f i = level f n
    · exact Int.le_trans last (decreasing f hu hi final)
    · have within := (edge_iff f ha hk i (level f i)).mp (Nat.le_refl _)
      have agree := (ends f ha hk small (level f i)).1.symm
      exact Int.le_trans right (Int.le_trans (best _ (by omega : level f i < level f n)).1
        (decreasing f hu within agree))

/-- Two successive remainders at least halve the current divisor. -/
theorem half {b r : Nat} (hr : 0 < r) (small : r < b) : 2*(b % r) ≤ b := by
  have low := Nat.mod_lt b hr
  have pos := Nat.div_pos (Nat.le_of_lt small) hr
  have bound := Nat.mul_le_mul_left r (show 1 ≤ b / r from pos)
  rw [Nat.mul_one] at bound
  have := Nat.div_add_mod b r
  omega

def budget : Nat := f.b.log2 + (f.a % f.b).log2 + 1

theorem logarithmic : budget f ≤ 2 * f.b.log2 + 1 := by
  have h := Nat.mod_lt f.a f.positive
  have bp := f.positive
  have le : (f.a % f.b).log2 ≤ f.b.log2 := by
    by_cases z : f.a % f.b = 0
    · simp [z]
    · exact (Nat.le_log2 (by omega)).mpr
        (Nat.le_trans (Nat.log2_self_le z) (Nat.le_of_lt h))
  unfold budget
  omega

theorem cheaper (ha : 0 < (reduce f).a) : budget (child (reduce f) ha) < budget f := by
  let r := f.a % f.b
  change 0 < r at ha
  have hr : r < f.b := Nat.mod_lt _ f.positive
  have le := half ha hr
  have drop : (f.b % r).log2 + 1 ≤ f.b.log2 := by
    apply (Nat.le_log2 (by omega)).mpr
    rw [Nat.pow_succ]
    by_cases z : f.b % r = 0
    · rw [z, Nat.log2_zero, Nat.pow_zero]
      omega
    · have := Nat.log2_self_le z
      omega
  change r.log2 + (f.b % r).log2 + 1 < f.b.log2 + r.log2 + 1
  omega

/-- One recursive call per Euclidean remainder. No table of quotient levels
or possible indices is allocated. Fuel is never exhausted. -/
def descend : (fuel : Nat) → (f : Rule) → (n : Nat) → budget f ≤ fuel → Answer f n
  | 0, g, _, h => by unfold budget at h; omega
  | k+1, g, n, h =>
    let r := reduce g
    have small : r.a < g.b := Nat.mod_lt _ g.positive
    have hk : r.k < r.b := Nat.mod_lt _ g.positive
    if ne : 0 < level r n then
      have ha : 0 < r.a := by
        apply Classical.byContradiction
        intro eq
        have zero : r.a = 0 := by omega
        have flatLevel : level r n = 0 := by
          unfold level
          rw [zero, Nat.zero_mul, Nat.zero_add, Nat.div_eq_of_lt hk]
        omega
      have decrease : budget (child r ha) < budget g := cheaper g ha
      let sub := descend k (child r ha) (level r n - 1) (by omega)
      ⟨join r n sub.val, lift g (join_optimal r ha hk small n sub.val ne sub.property)⟩
    else
      ⟨pick r 0 n, lift g (flat r n (by omega))⟩

def minimize (f : Rule) (n : Nat) : Answer f n := descend (budget f) f n (Nat.le_refl _)

end ResearchLab.FloorMinimum
