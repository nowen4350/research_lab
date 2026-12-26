import ResearchLab.Economics.CapitalLead
import ResearchLab.Economics.Refusal
import ResearchLab.Economics.Reservation
import ResearchLab.Economics.QualificationWait

/-! One counterfactual with two producers and a third decision by a buyer.
All quantities and payoffs are illustrative. The post-upgrade line adds six
accepted units to B if it survives. One unit per contract period. -/
namespace Studies.CapitalShift

open ResearchLab.CapitalLead ResearchLab.QualificationWait
open ResearchLab.Relief ResearchLab.Reservation

/-- Twenty teams with ten physical slots each. Ten teams with six each.
Both can issue five instructions per team initially and fifteen later. -/
def a₀ := run 20 10 5
def a₁ := run 20 10 15
def b₀ := run 10 6 5
def b₁ (extra : ℕ) := min (60 + extra) 150

theorem common :
    a₀ = 100 ∧ a₁ = 200 ∧ b₀ = 50 ∧ b₁ 0 = run 10 6 15 ∧
    a₀ * b₁ 0 < a₁ * b₀ := by
  refine ⟨rfl,rfl,rfl,rfl,?_⟩
  exact (share_iff 20 10 10 6 5 15 (by decide) (by decide) (by decide)
    (by decide) (by decide)).mpr (by decide)

theorem catch_up (x : ℕ) :
    a₁ * b₀ < a₀ * b₁ x ↔ 41 ≤ x := by
  rw [b₁,overtake _ _ _ _ _ (by decide)]
  change (100 < 60 + x ∧ 100 < 150) ↔ _
  omega

/-- Fixed owners. One price adjusts enough to reduce A's unit margin from
three to one. B's stays at three. No fixed fees in this comparison. -/
theorem income (x : ℕ) (hx : x ≤ 6) :
    a₀ * b₁ x < a₁ * b₀ ∧ a₁ * 1 < a₀ * 3 ∧ b₀ * 3 < b₁ x * 3 ∧
    (a₁*1)*(b₀*3) < (a₀*3)*(b₁ x*3) := by
  change 100 * min (60 + x) 150 < 200 * 50 ∧ 200 * 1 < 100 * 3 ∧
    50 * 3 < min (60 + x) 150 * 3 ∧
    (200*1)*(50*3) < (100*3)*(min (60 + x) 150 * 3)
  omega

/-- For the disputed order 67, only B would remain. A shortfall of z
has buyer cost z and gives the sender 2 + floor(z/2) from persisting
against resistance. A concession has incremental value six. -/
def loss (x : ℕ) := 67 - b₁ x
def contest (x : ℕ) : Game :=
  ⟨4,1,loss x,3,0,6,2 + (loss x : ℤ)/2,-1⟩

theorem concession (x : ℕ) : changes (contest x) ↔ x < 3 := by
  rw [changes_iff _ (by simp [contest]) (by simp [contest])]
  simp only [contest,loss,b₁]
  omega

theorem pressure (x : ℕ) : starts (contest x) = true ↔ x < 4 := by
  have h : supports (contest x) = false ↔ x < 3 := by
    rw [response _ (by simp [contest]) (by simp [contest])]
    simp only [contest,loss,b₁]
    omega
  unfold starts offer
  cases e : supports (contest x)
  · have := h.mp e
    simp [keeps,advantage,sender,contest]
    omega
  · have ge : 3 ≤ x := by
      by_contra! hlt
      have := h.mpr hlt
      simp [e] at this
    have k : keeps (contest x) true = true := by
      simp only [keeps,advantage,contest,↓reduceIte,decide_eq_true_eq]
      omega
    rw [k]
    simp only [sender,advantage,contest,loss,b₁,↓reduceIte,decide_eq_true_eq]
    omega

/-- In particular, three units prevent a concession while leaving
the buyer with exactly the same realized payoff. -/
theorem margin :
    changes (contest 0) ∧ ¬ changes (contest 3) ∧ persists (contest 3) = true ∧
    value (contest 3) = value (contest 0) ∧ starts (contest 4) = false ∧
    value (contest 4) - value (contest 0) = 5 ∧
    contest 0 = ⟨4,1,7,3,0,6,5,-1⟩ ∧ contest 6 = ⟨4,1,1,3,0,6,2,-1⟩ := by
  refine ⟨?_,?_,by decide,by decide,by decide,by decide,rfl,rfl⟩ <;>
    rw [concession] <;> decide

def market : Market := ⟨5,110,30,10,20,101⟩
def extra (fund : ℕ) := if minimum market ≤ fund then 6 else 0

/-- Money is in tenths. Replacing an ordinary grant by a secured line
can change the outcome without reversing A's share gain. -/
theorem support (fund : ℕ) :
    (¬ Profitable market fund ↔ 40 ≤ fund) ∧
    (changes (contest (extra fund)) ↔ fund < 40) ∧
    (starts (contest (extra fund)) = false ↔ 40 ≤ fund) ∧
    a₀ * b₁ (extra fund) < a₁ * b₀ := by
  refine ⟨funded market (by decide) fund,?_,?_,(income _ (by unfold extra; split <;> decide)).1⟩
  · rw [concession,extra,show minimum market = 40 from rfl]
    split <;> omega
  · rw [← Bool.not_eq_true,pressure,extra,show minimum market = 40 from rfl]
    split <;> omega

/-- A threshold for each hypothetical order size. Excluding the
initial 60 slots, add at most 90 accepted units. -/
def order (demand : ℕ) : ResearchLab.Refusal.Terms :=
  ⟨demand,4,1,1,3,6,fun z => 2 + z / 2⟩

open ResearchLab.Refusal in
theorem same_contest (x : ℕ) :
    ResearchLab.Refusal.contest (order 67) (b₁ x) = Studies.CapitalShift.contest x := by
  simp only [ResearchLab.Refusal.contest,order,Studies.CapitalShift.contest,loss]
  congr 1
  omega

theorem safe_order (d y : ℕ) :
    starts (ResearchLab.Refusal.contest (order d) y) = false ↔ d-3 ≤ y := by
  rw [ResearchLab.Refusal.deter _ y 3]
  · simp [ResearchLab.Refusal.necessary,ResearchLab.Refusal.absorb,order]
  · simp [order]
  · simp [order]
  · simp [order]
  · simp only [order]
    omega

/-- For any order size this identifies every independent quantity
that deters the attempt and lets A gain physical share. -/
theorem region (d y : ℕ) :
    (60 ≤ y ∧ y ≤ 150 ∧ starts (ResearchLab.Refusal.contest (order d) y) = false ∧
      a₀*y < a₁*b₀) ↔ max 60 (d-3) ≤ y ∧ y ≤ 99 := by
  rw [safe_order]
  have h := ResearchLab.Refusal.range_iff a₀ b₀ a₁ (d-3) y (by decide) (by decide)
  unfold ResearchLab.Refusal.compatible at h
  rw [show (a₁*b₀-1)/a₀ = 99 from rfl] at h
  omega

theorem joint_possible (d : ℕ) :
    (∃ y, 60 ≤ y ∧ y ≤ 150 ∧ starts (ResearchLab.Refusal.contest (order d) y) = false ∧
      a₀*y < a₁*b₀) ↔ d ≤ 102 := by
  simp only [safe_order]
  exact (ResearchLab.Refusal.exists_iff a₀ b₀ a₁ (d-3) 60 150
    (by decide) (by decide)).trans (by
      change max 60 (d-3) ≤ 99 ↔ _
      omega)

/-- A wider tolerance band weakens an unqualified claim. This compares
all feasible tolerances with at least one feasible tolerance, while
holding fixed the same political mechanism and monotone threshold. -/
theorem uncertain (y : ℕ) :
    ((∀ r : ℕ, 0 ≤ r → r ≤ 4 → 67-r ≤ y) ↔ 67 ≤ y) ∧
    ((∃ r : ℕ, 0 ≤ r ∧ r ≤ 4 ∧ 67-r ≤ y) ↔ 63 ≤ y) := by
  exact ResearchLab.Refusal.bounds (order 67) y 0 4 (by decide)

end Studies.CapitalShift
