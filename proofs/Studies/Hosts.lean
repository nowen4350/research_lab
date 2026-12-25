import ResearchLab.Economics.JointOutput

/-! Illustrations only. The official host labels do not say whether
    the same feed can yield two products simultaneously. -/

namespace Studies.Hosts

open ResearchLab.JointOutput

/-- Every batch uses one feed lot. The two Boolean outputs are two
    different products. A joint run yields both, otherwise just one. -/
def works (joint : Bool) (batch : ℕ := 1) : Book Unit Bool Bool where
  inputs := {()}
  outputs := {false,true}
  recipes := {false,true}
  uses _ _ := 1
  gives o j := if joint ∨ o = j then batch else 0

def pairs (joint : Bool) (n : ℕ) :=
  Feasible (works joint) (fun _ => 10) (fun _ => n)

/-- Same positive host-to-product links in both systems. -/
theorem same (j : Bool) (o : Bool) :
    ∃ r ∈ (works j).recipes, 0 < (works j).uses () r ∧ 0 < (works j).gives o r := by
  exact ⟨o,by cases o <;> simp [works],by simp [works],by simp [works]⟩

theorem joint : pairs true 10 ∧ ∀ m, pairs true m → m ≤ 10 := by
  have price : Prices (works true) (fun _ => 2) (fun _ => 1) := by
    intro j _
    simp [works,total]
  have plan : Feasible (works true) (fun _ => 10) (fun _ => 1 * 10) := by
    exact ⟨fun _ => 5,by simp [Adequate,works,load]⟩
  simpa only [pairs,one_mul] using
    optimum (works true) (fun _ => 10) (fun _ => 1) (fun _ => 2) (fun _ => 1)
      price 10 (by simp [works,total]) plan (by simp [works,total])

theorem separate : pairs false 5 ∧ ∀ m, pairs false m → m ≤ 5 := by
  have price : Prices (works false) (fun _ => 1) (fun _ => 1) := by
    intro j _
    cases j <;> simp [works,total]
  have plan : Feasible (works false) (fun _ => 10) (fun _ => 1 * 5) := by
    refine ⟨fun _ => 5, by simp [works,load],?_⟩
    intro o _
    cases o <;> simp [works,load]
  simpa only [pairs,one_mul] using
    optimum (works false) (fun _ => 10) (fun _ => 1) (fun _ => 1) (fun _ => 1)
      price 5 (by simp [works,total]) plan (by simp [works,total])

/-- One feed lot can make two units of either good. All linear price
    tests pass for a pair, but no integer plan supplies both. -/
theorem indivisible :
    (∀ p q, Prices (works false 2) p q →
      total (works false 2).outputs q (fun _ => 1) ≤
        total (works false 2).inputs p (fun _ => 1)) ∧
    ¬ Feasible (works false 2) (fun _ => 1) (fun _ => 1) := by
  constructor
  · intro p q h
    have a := h false (by simp [works])
    have b := h true (by simp [works])
    simp [works,total] at a b ⊢
    omega
  · rintro ⟨x,hx,hy⟩
    have u := hx () (by simp [works])
    have a := hy false (by simp [works])
    have b := hy true (by simp [works])
    simp [works,load] at u a b
    omega

end Studies.Hosts
