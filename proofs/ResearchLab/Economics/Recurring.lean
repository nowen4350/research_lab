import ResearchLab.Economics.Reproduction
import Mathlib.Analysis.SpecificLimits.Normed
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Positivity

/-! One durable line and one unit of an external service per period. One
copy per line and no backlog. p measures real recurring input, not money.
A one-off design charge is absent throughout. -/

namespace ResearchLab.Recurring
open Filter Topology

noncomputable def stock (p : ℝ) : ℕ → ℝ
  | 0 => 1
  | n+1 => stock p n + if p = 0 then stock p n else min (stock p n) (1/p)

noncomputable def share (p : ℝ) (n : ℕ) := stock p n / 2^n

theorem early {n : ℕ} {p : ℝ} (hp : 0 ≤ p) (small : p*2^n ≤ 2) :
    stock p n = 2^n := by
  induction n with
  | zero => simp [stock]
  | succ n ih =>
    rw [pow_succ] at small
    have half : p*2^n ≤ 1 := by linarith
    rw [stock,ih (by linarith),pow_succ]
    split
    · ring
    · rename_i ne
      have cap : (2:ℝ)^n ≤ 1/p := by
        rw [le_div_iff₀ (lt_of_le_of_ne hp (Ne.symm ne)),mul_comm]
        exact half
      rw [min_eq_left cap]
      ring

theorem zero (n : ℕ) : share 0 n = 1 := by
  rw [share,early le_rfl (by simp)]
  exact div_self (by positivity)

theorem positive {p : ℝ} (hp : 0 < p) (n : ℕ) : 0 ≤ stock p n := by
  induction n with
  | zero => simp [stock]
  | succ n ih =>
    rw [stock,if_neg hp.ne']
    exact add_nonneg ih (le_min ih (by positivity))

theorem at_most {p : ℝ} (hp : 0 < p) (n : ℕ) :
    stock p n ≤ 1 + n * (1/p) := by
  have bill : ∀ t, p*(stock p (t+1) - stock p t) ≤ 1 := by
    intro t
    rw [stock,if_neg hp.ne',add_sub_cancel_left,mul_comm]
    exact (le_div_iff₀ hp).mp (min_le_right _ _)
  simpa [stock] using Reproduction.linear hp bill n

/-- For every finite window, small enough positive charges leave all observed
quantities identical to those with no recurring charge. -/
theorem cheap_first (n : ℕ) : Tendsto (fun p => share p n) (𝓝[>] 0) (𝓝 1) := by
  apply tendsto_const_nhds.congr'
  have lr : ∀ᶠ p : ℝ in 𝓝[>] 0, 0 < p := self_mem_nhdsWithin
  have ub : ∀ᶠ p : ℝ in 𝓝[>] 0, p < 2/2^n :=
    (eventually_lt_nhds (by positivity : (0:ℝ) < 2/2^n)).filter_mono nhdsWithin_le_nhds
  filter_upwards [lr,ub] with p hp small
  have h := (lt_div_iff₀ (by positivity : (0:ℝ) < 2^n)).mp small
  rw [share,early hp.le h.le,div_self (by positivity)]

/-- With any fixed positive recurring requirement, its share of unconstrained
output tends to zero. The two orders of limits disagree. -/
theorem long_first {p : ℝ} (hp : 0 < p) : Tendsto (share p) atTop (𝓝 0) := by
  have h0 := tendsto_pow_const_div_const_pow_of_one_lt 0 (by norm_num : (1:ℝ) < 2)
  have h1 := tendsto_pow_const_div_const_pow_of_one_lt 1 (by norm_num : (1:ℝ) < 2)
  have up : Tendsto (fun n : ℕ => (1 + n*(1/p))/2^n) atTop (𝓝 0) := by
    simp only [pow_zero] at h0
    simp only [pow_one] at h1
    simp only [add_div, mul_div_right_comm (b := 1/p)]
    simpa only [zero_mul,add_zero] using h0.add (h1.mul_const (1/p))
  apply tendsto_of_tendsto_of_tendsto_of_le_of_le tendsto_const_nhds up
  · exact fun n => div_nonneg (positive hp n) (by positivity)
  · exact fun n => div_le_div_of_nonneg_right (at_most hp n) (by positivity)

/-- Let paid slots grow with the product of service expansion and efficiency.
Even a constant nonzero input need not imply linear growth in this case. -/
noncomputable def moving (a : ℝ) : ℕ → ℝ
  | 0 => 1
  | n+1 => moving a n + min (moving a n) (a^n)

theorem geometric {a : ℝ} (pos : 1 ≤ a) (hi : a ≤ 2) (n : ℕ) :
    a^n ≤ moving a n ∧ (a-1)*(moving a n-1) = a^n-1 := by
  induction n with
  | zero => simp [moving]
  | succ n ih =>
    rw [moving,min_eq_right ih.1,pow_succ]
    constructor
    · have power : 0 ≤ a^n := pow_nonneg (by linarith) n
      linarith only [mul_le_mul_of_nonneg_left hi power,ih.1]
    · linarith only [ih.2]

theorem unconstrained {a : ℝ} (h : 2 ≤ a) (n : ℕ) : moving a n = 2^n := by
  induction n with
  | zero => simp [moving]
  | succ n ih =>
    rw [moving,ih,min_eq_left (pow_le_pow_left₀ (by norm_num) h n),pow_succ]
    ring

end ResearchLab.Recurring
