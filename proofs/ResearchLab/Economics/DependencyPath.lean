import ResearchLab.Economics.Exposure

/-! Project an arbitrary production network onto one chain of necessary inputs.
The path finder is untrusted. All counts use the same delivery deadline. -/
namespace ResearchLab.DependencyPath

variable {α : Type*}

/-- A local inequality for each accepted requirement. For an edge (p,i),
at most buffer (p,i) units of p can be delivered without a fresh unit of i. -/
def Valid (required : α × α → Prop) (units : α → ℕ) (buffer : α × α → ℕ) : Prop :=
  ∀ e, required e → units e.1 ≤ units e.2 + buffer e

/-- Edge order is downstream to upstream. No search or completeness assumption. -/
def connects [DecidableEq α] (src dst : α) : List (α × α) → Bool
  | [] => decide (src = dst)
  | (p, i) :: tail => decide (src = p) && connects i dst tail

/-- Only the listed edges need to survive in the larger network. The sum
is an upper allowance, even if uses of inventory cannot all coexist. -/
theorem path_bound [DecidableEq α] {src dst : α} {path : List (α × α)}
    {required : α × α → Prop} {units : α → ℕ} {buffer : α × α → ℕ}
    (route : connects src dst path = true)
    (keep : ∀ e ∈ path, required e) (valid : Valid required units buffer) :
    units src ≤ units dst + (path.map buffer).sum := by
  induction path generalizing src with
  | nil =>
    simp [connects] at route
    simp [route]
  | cons edge tail ih =>
    rcases edge with ⟨p, i⟩
    simp only [connects, Bool.and_eq_true, decide_eq_true_eq] at route
    obtain ⟨rfl, rest⟩ := route
    have head : units src ≤ units i + buffer (src, i) :=
      valid (src, i) (keep _ (by simp))
    have next := ih rest (fun e he => keep e (List.mem_cons_of_mem _ he))
    simp only [List.map_cons, List.sum_cons]
    omega

/-- Of the order, other designs can cover at most other. Apply the existing
two-pool allocation theorem, then propagate the remainder along the path. -/
theorem input_floor [DecidableEq α] {src dst : α} {path : List (α × α)}
    {required : α × α → Prop} {units : α → ℕ} {buffer : α × α → ℕ}
    {capacity other order : ℕ}
    (route : connects src dst path = true)
    (keep : ∀ e ∈ path, required e) (valid : Valid required units buffer)
    (served : Exposure.Fits capacity other order (units src)) :
    order - other - (path.map buffer).sum ≤ units dst := by
  have h := path_bound route keep valid
  have lo := ((Exposure.interval ..).mp served).1
  omega

end ResearchLab.DependencyPath
