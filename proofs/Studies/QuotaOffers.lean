import ResearchLab.Economics.QuotaContest

namespace Studies.QuotaOffers
open ResearchLab.QuotaContest

def comparison : List (String × List Nat) := [
    ("block", [38, 10, 7, 72, 10, 72]),
    ("c2", [56, 39, 45, 11, 17, 6]),
    ("c3", [66, 47, 54, 12, 19, 7]),
    ("c10", [82, 59, 66, 16, 23, 7]),
    ("c15", [87, 64, 66, 21, 23, 2]),
    ("c16", [88, 65, 66, 22, 23, 1]),
    ("c17", [89, 66, 66, 23, 23, 0])]

/-- Each portfolio can be prioritized. The whole quota at issue
equals the sum of individual maxima less the joint maximum. -/
theorem disputed (c : ℕ) (lo : 10 ≤ c) (hi : c ≤ 17) :
    66+23-(72+c) = 17-c ∧ 66-(56+(c-7)) = 17-c ∧ 23-(16+(c-10)) = 17-c := by
  omega

/-- With equal stakes the last shortfall is the only positive one
where no division can meet both outside payoffs. -/
theorem equal (d : ℕ) (hd : 0 < d) :
    quota d (1/2) (1/2) ↔ 2 ≤ d := by
  rw [any_order hd (by norm_num : (0:ℝ) < 1/2) (by norm_num) (by norm_num), max_self]
  constructor
  · intro h
    by_contra lo
    have eq : d = 1 := by omega
    rw [eq] at h
    norm_num at h
  · intro t
    have := (show (2:ℝ) ≤ d by exact_mod_cast t)
    linarith

theorem odds :
    ¬quota 2 (3/4) (1/4) ∧ quota 3 (3/4) (1/4) ∧
    ¬quota 5 (10/11) (1/11) ∧ quota 6 (10/11) (1/11) := by
  have a (d : ℕ) (h : 0 < d) :=
    any_order h (by norm_num : (0:ℝ) < 3/4) (by norm_num : (0:ℝ) < 1/4) (by norm_num)
  have b (d : ℕ) (h : 0 < d) :=
    any_order h (by norm_num : (0:ℝ) < 10/11) (by norm_num : (0:ℝ) < 1/11) (by norm_num)
  rw [a 2 (by decide),a 3 (by decide),b 5 (by decide),b 6 (by decide)]
  norm_num [max_def]

/-- One deterministic winner can compensate the other with a credible
transfer. This characterizes the full bargaining interval. -/
theorem payment (x : ℝ) :
    (payoff 1 (effort 1 1) (effort 1 1) ≤ x ∧
     payoff 1 (effort 1 1) (effort 1 1) ≤ 1-x) ↔
    1/4 ≤ x ∧ x ≤ 3/4 := by
  rw [(best (by norm_num : (0:ℝ) < 1) (by norm_num : (0:ℝ) < 1)).1]
  unfold share
  constructor <;> rintro ⟨_,_⟩ <;> constructor <;> linarith

end Studies.QuotaOffers
