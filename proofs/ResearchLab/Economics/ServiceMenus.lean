import Mathlib.Data.List.Count
import Std.Tactic

/-! A demand unit chooses one eligible vendor or zero, which means unserved.
Each nonzero vendor can honor at most c simultaneous units. An allocation
and a vertex cover of the same cost certify a maximum independently of
the algorithm proposing the two witnesses. -/
namespace ResearchLab.ServiceMenus

abbrev Menus := List (List Nat)

def agreed : Menus → List Nat → Bool
  | [], [] => true
  | row::rs, x::xs => (x == 0 || row.contains x) && agreed rs xs
  | _,_ => false

def fits (rows : Menus) (plan : List Nat) (c : Nat) : Bool :=
  agreed rows plan && plan.all (fun j => j == 0 || decide (plan.count j ≤ c))

def served (xs : List Nat) := xs.countP (fun j => j != 0)
def inside (xs cut : List Nat) := xs.countP (fun j => j != 0 && cut.contains j)
def escapes (m cut : List Nat) := m.any (fun j => !cut.contains j)
def outside (rows : Menus) (cut : List Nat) := rows.countP (fun m => escapes m cut)

theorem book {rows : Menus} {p : List Nat} {c : Nat}
    (h : fits rows p c = true) (j : Nat) (hj : j ≠ 0) : p.count j ≤ c := by
  by_cases a : j ∈ p
  · have t := List.all_eq_true.mp (Bool.and_eq_true_iff.mp h).2 j a
    simpa [hj] using t
  · simp [List.count_eq_zero_of_not_mem a]

theorem split {rows : Menus} {p : List Nat} (cut : List Nat)
    (h : agreed rows p = true) :
    served p ≤ inside p cut + outside rows cut := by
  induction rows generalizing p with
  | nil => cases p <;> simp_all [agreed,served]
  | cons row more ih =>
    cases p with
    | nil => simp [agreed] at h
    | cons x xs =>
      simp only [agreed, Bool.and_eq_true_iff] at h
      have b := ih h.2
      unfold served inside outside at *
      rw [List.countP_cons, List.countP_cons, List.countP_cons]
      by_cases a : x = 0
      · subst x
        simp only [bne_self_eq_false, Bool.false_and, Bool.false_eq_true, ↓reduceIte]
        omega
      · by_cases e : x ∈ cut
        · simp [a,e] at b ⊢
          split <;> omega
        · have m : x ∈ row := by simpa [a] using h.1
          have ok : escapes row cut = true :=
            List.any_eq_true.mpr ⟨x, m, by simp [e]⟩
          simp [a,e,ok] at b ⊢
          omega

theorem add_vendor (j : Nat) (p cut : List Nat) :
    inside p (j::cut) ≤ inside p cut + (if j = 0 then 0 else p.count j) := by
  induction p with
  | nil => simp [inside]
  | cons x xs ih =>
    unfold inside at *
    rw [List.countP_cons, List.countP_cons, List.count_cons]
    by_cases h : x = j
    · subst x
      by_cases a : j = 0
      · simp_all
      · simp [a] at ih ⊢
        split <;> omega
    · simp [h] at ih ⊢
      split <;> omega

theorem charge {rows : Menus} {p : List Nat} {c : Nat}
    (h : fits rows p c = true) (cut : List Nat) :
    inside p cut ≤ cut.length*c := by
  induction cut with
  | nil => simp [inside]
  | cons j xs ih =>
    have a := add_vendor j p xs
    rw [List.length_cons,Nat.succ_mul]
    by_cases b : j = 0
    · subst j
      simp only [↓reduceIte] at a
      omega
    · rw [if_neg b] at a
      have := book h j b
      omega

def bound (rows : Menus) (cut : List Nat) (c : Nat) :=
  cut.length*c + outside rows cut

theorem upper {rows : Menus} {p : List Nat} {c : Nat}
    (h : fits rows p c = true) (cut : List Nat) :
    served p ≤ bound rows cut c :=
  Nat.le_trans (split cut (Bool.and_eq_true_iff.mp h).1) (Nat.add_le_add_right (charge h cut) _)

def Best (rows : Menus) (c n : Nat) : Prop :=
  (∃ p, fits rows p c = true ∧ served p = n) ∧
    ∀ p, fits rows p c = true → served p ≤ n

def certificate (rows : Menus) (c n : Nat) (p cut : List Nat) :=
  fits rows p c && served p == n && bound rows cut c == n

theorem certified (rows : Menus) (c n : Nat) (p cut : List Nat)
    (h : certificate rows c n p cut = true) : Best rows c n := by
  simp only [certificate,Bool.and_eq_true_iff,beq_iff_eq] at h
  exact ⟨⟨p,h.1.1,h.1.2⟩,fun _ hv => by rw [← h.2]; exact upper hv cut⟩

end ResearchLab.ServiceMenus
