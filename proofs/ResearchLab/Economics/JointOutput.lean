import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset

/-! Joint production with integer batches. A single run may yield many
    outputs while consuming several different shared resources. Weights
    certify impossibility without requiring any market-price interpretation. -/

namespace ResearchLab.JointOutput

open Finset

variable {I O J : Type*}

/-- Rows are inputs or outputs and columns are recipes. Time, host
    material and acceptance capacity can occupy different input rows. -/
structure Book (I O J : Type*) where
  inputs : Finset I
  outputs : Finset O
  recipes : Finset J
  uses : I → J → ℕ
  gives : O → J → ℕ

def load {α : Type*} (recipes : Finset J) (a : α → J → ℕ)
    (x : J → ℕ) (i : α) := ∑ j ∈ recipes, a i j * x j

def total {α : Type*} (s : Finset α) (w a : α → ℕ) :=
  ∑ i ∈ s, w i * a i

variable (b : Book I O J) (stock : I → ℕ) (need : O → ℕ)

def Adequate (x : J → ℕ) : Prop :=
  (∀ i ∈ b.inputs, load b.recipes b.uses x i ≤ stock i) ∧
    (∀ o ∈ b.outputs, need o ≤ load b.recipes b.gives x o)

def Feasible : Prop := ∃ x, Adequate b stock need x

theorem improve {s : I → ℕ} {d : O → ℕ}
    (more : ∀ i ∈ b.inputs, stock i ≤ s i)
    (less : ∀ o ∈ b.outputs, d o ≤ need o) (h : Feasible b stock need) :
    Feasible b s d := by
  obtain ⟨x,hx,hy⟩ := h
  exact ⟨x,fun i hi => (hx i hi).trans (more i hi),fun o ho => (less o ho).trans (hy o ho)⟩

theorem reorder {α : Type*} (rows : Finset α) (recipes : Finset J)
    (a : α → J → ℕ) (x : J → ℕ) (w : α → ℕ) :
    total rows w (load recipes a x) =
      ∑ j ∈ recipes, total rows w (fun i => a i j) * x j := by
  simp only [total,load,Finset.mul_sum,Finset.sum_mul,Nat.mul_assoc]
  rw [Finset.sum_comm]

theorem bound {α : Type*} {rows : Finset α} (w : α → ℕ) {f g : α → ℕ}
    (h : ∀ i ∈ rows, f i ≤ g i) :
    total rows w f ≤ total rows w g :=
  sum_le_sum fun i hi => Nat.mul_le_mul_left _ (h i hi)

variable (p : I → ℕ) (q : O → ℕ)

/-- For each recipe the weighted outputs cost no more than its inputs. -/
def Prices : Prop := ∀ j ∈ b.recipes,
  total b.outputs q (fun i => b.gives i j) ≤ total b.inputs p (fun i => b.uses i j)

theorem certificate (price : Prices b p q) (h : Feasible b stock need) :
    total b.outputs q need ≤ total b.inputs p stock := by
  obtain ⟨x,hx,hy⟩ := h
  refine (bound q hy).trans (le_trans ?_ (bound p hx))
  rw [reorder,reorder]
  exact sum_le_sum fun j hj => Nat.mul_le_mul_right _ (price j hj)

/-- A strict violation proves the physical target impossible. -/
theorem reject (price : Prices b p q)
    (gap : total b.inputs p stock < total b.outputs q need) : ¬ Feasible b stock need :=
  fun h => Nat.not_lt_of_ge (certificate b stock need p q price h) gap

/-- If a feasible plan saturates the bound at n bundles it is optimal.
    One bundle must carry a positive weight. -/
theorem optimum (price : Prices b p q) (n : ℕ) (pos : 0 < total b.outputs q need)
    (plan : Feasible b stock fun i => need i * n)
    (tight : total b.inputs p stock = total b.outputs q need * n) :
    Feasible b stock (fun i => need i * n) ∧
      ∀ m, Feasible b stock (fun i => need i * m) → m ≤ n := by
  refine ⟨plan,?_⟩
  intro m ok
  have h := certificate b stock _ p q price ok
  rw [tight] at h
  simp only [total,Finset.sum_mul,Nat.mul_assoc] at h
  exact Nat.le_of_mul_le_mul_left (by simpa only [total,Finset.sum_mul,Nat.mul_assoc] using h :
    total b.outputs q need * m ≤ total b.outputs q need * n) pos

end ResearchLab.JointOutput
