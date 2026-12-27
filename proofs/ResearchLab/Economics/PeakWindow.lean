import ResearchLab.Economics.Shiftable
import Mathlib.Tactic.Ring

/-!
An hourly contract can require both immediate and deferrable service.
The processor cap is already applied when constructing the available service g.
The queue of deferred work has no battery, spill is permitted, and a repeated
year has to end with the same backlog. At each boundary, at most d times the
constant arrival of deferrable work can remain. With oldest work first and an
integer d this means that no work remains beyond d extra slots.
-/
namespace ResearchLab.PeakWindow

open ResearchLab.CurtailedStorage ResearchLab.Shiftable

/-- A share a of the total release q consumes its slot immediately. -/
def Contract (g : ℕ → ℝ) (n : ℕ) (a d q : ℝ) : Prop :=
  (∀ t < n, a*q ≤ g t) ∧
  Feasible (fun t => g t - a*q) n ((1-a)*q) 0 (d*((1-a)*q))

/-- A coefficient and available energy whose product inequality bounds q.
The coefficient can be nonpositive in a short window. -/
inductive Cut (g : ℕ → ℝ) (n : ℕ) (a d : ℝ) : ℝ → ℝ → Prop
  | now (i : ℕ) (hi : i < n) : Cut g n a d a (g i)
  | cycle : Cut g n a d n (net g n)
  | run (i j : ℕ) (h : i ≤ j) (hj : j ≤ n) :
    Cut g n a d (j - (i : ℝ) - d*(1-a)) (net g j - net g i)
  | wrap (i j : ℕ) (h : j ≤ i) (hi : i ≤ n) :
    Cut g n a d (n - (i : ℝ) + j - d*(1-a)) (net g n - net g i + net g j)

variable {g : ℕ → ℝ} {n : ℕ} {a d q : ℝ}

theorem net_service (g : ℕ → ℝ) (a q : ℝ) (k : ℕ) :
    net (fun t => g t - a*q - (1-a)*q) k = net g k - k*q := by
  induction k with
  | zero => simp [net]
  | succ k ih =>
    rw [net_succ, net_succ g, ih]
    push_cast
    ring

/-- Every hourly, annual and contiguous-window inequality is necessary,
and together they are sufficient even for windows through the year boundary. -/
theorem contract_iff (ha : a ≤ 1) (hd : 0 ≤ d) (hq : 0 ≤ q) :
    Contract g n a d q ↔ ∀ k s, Cut g n a d k s → k*q ≤ s := by
  have hbatch := mul_nonneg (sub_nonneg.mpr ha) hq
  have aux (floor : ∀ t < n, a*q ≤ g t) :
      Feasible (fun t => g t - a*q) n ((1-a)*q) 0 (d*((1-a)*q)) ↔
      Fits (fun t => g t - a*q - (1-a)*q) n (d*((1-a)*q)) := by
    simpa using queue_iff (fun t => g t - a*q) n ((1-a)*q) 0 (d*((1-a)*q))
      (fun t ht => sub_nonneg.mpr (floor t ht)) hbatch le_rfl (mul_nonneg hd hbatch)
  constructor
  · rintro ⟨floor, feasible⟩ k s cut
    obtain ⟨all, run, wrap⟩ := (aux floor).mp feasible
    simp only [net_service] at all run wrap
    cases cut with
    | now i hi => exact floor i hi
    | cycle => linarith
    | run i j h hj => linarith [run i j h hj]
    | wrap i j h hi => linarith [wrap i j h hi]
  · intro cuts
    have floor (t : ℕ) (ht : t < n) : a*q ≤ g t := cuts _ _ (.now t ht)
    refine ⟨floor, (aux floor).mpr ?_⟩
    unfold Fits
    simp only [net_service]
    refine ⟨?_, ?_, ?_⟩
    · linarith [cuts _ _ .cycle]
    · intro i j h hj
      linarith [cuts _ _ (.run i j h hj)]
    · intro i j h hi
      linarith [cuts _ _ (.wrap i j h hi)]

/-- A tight positive cut excludes every larger contract, regardless of policy. -/
theorem optimal {k s : ℝ} (ha : a ≤ 1) (hd : 0 ≤ d) (hq : 0 ≤ q)
    (plan : Contract g n a d q) (cut : Cut g n a d k s) (pos : 0 < k) (tight : k*q = s) :
    IsGreatest {v : ℝ | 0 ≤ v ∧ Contract g n a d v} q := by
  refine ⟨⟨hq, plan⟩, ?_⟩
  rintro v ⟨hv, good⟩
  have bound := (contract_iff ha hd hv).mp good _ _ cut
  rw [← tight] at bound
  exact le_of_mul_le_mul_left bound pos

/-- A constant arrival can always use its mean if the queue absorbs every
deficit relative to the mean and the instantaneous service is present. -/
theorem mean_attained (ha : a ≤ 1) (hd : 0 ≤ d) (hq : 0 ≤ q)
    (hn : 0 < n) (mean : (n : ℝ)*q = net g n)
    (floor : ∀ t < n, a*q ≤ g t)
    (enough : (n : ℝ) ≤ d*(1-a)) (hg : ∀ t < n, 0 ≤ g t) :
    IsGreatest {v : ℝ | 0 ≤ v ∧ Contract g n a d v} q := by
  have mono (i j : ℕ) (h : i ≤ j) (hj : j ≤ n) : net g i ≤ net g j := by
    induction j, h using Nat.le_induction with
    | base => exact le_rfl
    | succ j _ ih =>
      rw [net_succ]
      exact (ih (by omega)).trans (le_add_of_nonneg_right (hg j hj))
  apply optimal ha hd hq _ .cycle (by exact_mod_cast hn) mean
  apply (contract_iff ha hd hq).mpr
  intro k s cut
  cases cut with
  | now i hi => exact floor i hi
  | cycle => exact mean.le
  | run i j h hj =>
    have jn : (j : ℝ) ≤ n := by exact_mod_cast hj
    have v := mul_nonpos_of_nonpos_of_nonneg
      (show (j : ℝ) - i - d*(1-a) ≤ 0 by linarith [Nat.cast_nonneg (α := ℝ) i]) hq
    exact v.trans (sub_nonneg.mpr (mono i j h hj))
  | wrap i j h hi =>
    have ij : (j : ℝ) ≤ i := by exact_mod_cast h
    have v := mul_nonpos_of_nonpos_of_nonneg
      (show (n : ℝ) - i + j - d*(1-a) ≤ 0 by linarith) hq
    have h0 := mono 0 j (by omega) (by omega)
    have z : net g 0 = 0 := by simp [net]
    exact v.trans (by linarith [mono i n hi le_rfl])

/-- Finite prefixes start empty, with no promise about later arrivals.
An urgent failure cannot be hidden among the delayed completions. -/
def Prefix (g : ℕ → ℝ) (n : ℕ) (a d q : ℝ) : Prop :=
  (∀ i < n, a*q ≤ g i) ∧
  ∃ b : ℕ → ℝ, b 0 = 0 ∧ (∀ i ≤ n, 0 ≤ b i ∧ b i ≤ d*((1-a)*q)) ∧
    ∀ i < n, 0 ≤ b i + (1-a)*q - b (i+1) ∧ b i + q - b (i+1) ≤ g i

noncomputable def waiting (g : ℕ → ℝ) (q : ℝ) : ℕ → ℝ
  | 0 => 0
  | t+1 => max 0 (waiting g q t + q - g t)

/-- The work-conserving policy needs no forecast when service can be
reassigned instantly. A customer making advance promises lacks this power. -/
theorem prefix_iff (ha : a ≤ 1) (hq : 0 ≤ q) :
    Prefix g n a d q ↔ (∀ t < n, a*q ≤ g t) ∧
      ∀ t ≤ n, waiting g q t ≤ d*((1-a)*q) := by
  have pos (t : ℕ) : 0 ≤ waiting g q t := by
    cases t
    · exact le_rfl
    · exact le_max_left _ _
  constructor
  · rintro ⟨now,b,h0,hb,step⟩
    refine ⟨now, ?_⟩
    have least (t : ℕ) (ht : t ≤ n) : waiting g q t ≤ b t := by
      induction t with
      | zero => rw [waiting,h0]
      | succ t ih =>
        rw [waiting]
        apply max_le (hb _ ht).1
        linarith [(step t ht).2, ih (by omega)]
    exact fun t ht => (least t ht).trans (hb t ht).2
  · rintro ⟨now,cap⟩
    refine ⟨now,waiting g q,rfl,fun t ht => ⟨pos t,cap t ht⟩,?_⟩
    intro t ht
    have ub : waiting g q (t+1) ≤ waiting g q t + (1-a)*q := by
      rw [waiting]
      exact max_le (add_nonneg (pos t) (mul_nonneg (sub_nonneg.mpr ha) hq))
        (by linarith [now t ht])
    have lb : waiting g q t + q - g t ≤ waiting g q (t+1) := le_max_right _ _
    constructor <;> linarith

/-- A single overload excludes any schedule, even without repeating the year. -/
theorem interval (plan : Prefix g n a d q) (i k : ℕ) (h : i+k ≤ n) :
    ((k : ℝ)-d*(1-a))*q ≤ net g (i+k) - net g i := by
  obtain ⟨_,b,_,hb,step⟩ := plan
  have move : ∀ t < n, -b (t+1) ≤ -b t + (g t - a*q - (1-a)*q) := by
    intro t ht
    linarith [(step t ht).2]
  have p := drift (s := fun t => -b t) move i k h
  simp only [net_service] at p
  push_cast at p
  linarith [(hb i (by omega)).1,(hb _ h).2]

/-- Combine two schedules at the same service promises. The available
profile of a mixed design only needs to dominate the convex combination. -/
theorem blend {l r : ℕ → ℝ} {x y : ℝ}
    (hx : 0 ≤ x) (hy : 0 ≤ y) (split : x+y=1)
    (cover : ∀ t < n, x*l t + y*r t ≤ g t)
    (one : Prefix l n a d q) (two : Prefix r n a d q) : Prefix g n a d q := by
  obtain ⟨nowL,b,hb,limL,stepL⟩ := one
  obtain ⟨nowR,c,hc,limR,stepR⟩ := two
  have same (v : ℝ) : x*v + y*v = v := by rw [← add_mul,split,one_mul]
  refine ⟨?_,fun t => x*b t + y*c t,by simp [hb,hc],?_,?_⟩
  · intro t ht
    exact (same _).symm.trans_le
      ((add_le_add (mul_le_mul_of_nonneg_left (nowL t ht) hx)
        (mul_le_mul_of_nonneg_left (nowR t ht) hy)).trans (cover t ht))
  · intro t ht
    constructor
    · exact add_nonneg (mul_nonneg hx (limL t ht).1) (mul_nonneg hy (limR t ht).1)
    · exact (add_le_add (mul_le_mul_of_nonneg_left (limL t ht).2 hx)
        (mul_le_mul_of_nonneg_left (limR t ht).2 hy)).trans_eq (same _)
  · intro t ht
    constructor
    · linarith [same ((1-a)*q), mul_nonneg hx (stepL t ht).1, mul_nonneg hy (stepR t ht).1]
    · linarith [same q, mul_le_mul_of_nonneg_left (stepL t ht).2 hx,
        mul_le_mul_of_nonneg_left (stepR t ht).2 hy, cover t ht]

end ResearchLab.PeakWindow
