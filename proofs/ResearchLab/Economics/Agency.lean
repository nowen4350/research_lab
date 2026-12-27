import ResearchLab.Economics.Outside
import ResearchLab.Information

/-! The worker's choices and the sponsor's choices have different outside
options. Each location in the population is a separate public game. -/
namespace ResearchLab.Agency
noncomputable section
open Classical

structure Worker where
  success : ℝ
  harm : ℝ
  safe : ℝ
  funds : ℝ
  need : ℝ

/-- Both sides can see the worker's type. The worker must be able to wait
and strictly prefer resisting. Funds and need share a unit distinct from utility. -/
def resists (a : Worker) (p : ℝ) : Prop :=
  a.need ≤ a.funds ∧ a.safe < (1-p)*a.success - p*a.harm

theorem cutoff {a : Worker} {p : ℝ} (stakes : 0 < a.success + a.harm) :
    resists a p ↔ a.need ≤ a.funds ∧ p < (a.success-a.safe)/(a.success+a.harm) := by
  rw [resists, lt_div_iff₀ stakes]
  constructor <;> rintro ⟨x, y⟩ <;> exact ⟨x, by linarith⟩

structure Institution where
  authorization : ℝ
  executionGivenAuthorization : ℝ

def response (i : Institution) := i.authorization * i.executionGivenAuthorization

structure Sponsor where
  stake : ℝ
  sanction : ℝ
  charge : ℝ
  alternative : ℝ
  recovery : ℝ

structure Dispute where
  worker : Worker
  authority : Institution
  sponsor : Sponsor

def gain (o : Sponsor) (p : ℝ) : ℝ :=
  p*(o.stake-o.sanction) + o.recovery - o.charge

def asks (d : Dispute) : Prop :=
  if resists d.worker (response d.authority) then
    d.sponsor.alternative < gain d.sponsor (response d.authority)
  else d.sponsor.alternative < d.sponsor.stake - d.sponsor.charge

def exposure (d : Dispute) : ℝ :=
  if resists d.worker (response d.authority) then
    (if d.sponsor.alternative < gain d.sponsor (response d.authority)
     then response d.authority else 0)
  else 0

/-- Separate what the worker would do from what actually happens.
Factor the actual exposure into request, resistance, and conditional response. -/
theorem factor (d : Dispute) :
    exposure d = if asks d ∧ resists d.worker (response d.authority)
      then response d.authority else 0 := by
  by_cases r : resists d.worker (response d.authority) <;> simp [exposure, asks, r]

/-- Recover the earlier game exactly, including its tie conventions. -/
theorem embeds (i : Institution) (o : Sponsor) (harm : ℝ) :
    exposure ⟨⟨o.stake, harm, 0, 0, 0⟩, i, o⟩ =
      Outside.force o.stake harm o.sanction o.charge (response i) o.alternative o.recovery := by
  simp [exposure, resists, gain, Outside.force]
  split_ifs <;> simp_all
  have h : ¬ o.alternative < response i * (o.stake - o.sanction) + o.recovery - o.charge := by linarith
  simp only [h, if_false]

/-- Every behavioral change that shrinks the set of resisting types lowers
or preserves exposure at fixed sponsor and institution. -/
theorem subset {a b : Worker} {i : Institution} {o : Sponsor}
    (prob : 0 ≤ response i)
    (nested : resists b (response i) → resists a (response i)) :
    exposure ⟨b,i,o⟩ ≤ exposure ⟨a,i,o⟩ := by
  by_cases rb : resists b (response i)
  · simp [exposure, rb, nested rb]
  · simp only [exposure, rb, if_false]
    split
    · split <;> simp [prob]
    · exact le_rfl

theorem better_exit {a : Worker} {i : Institution} {o : Sponsor} {x : ℝ}
    (prob : 0 ≤ response i) (better : a.safe ≤ x) :
    exposure ⟨{a with safe := x},i,o⟩ ≤ exposure ⟨a,i,o⟩ := by
  apply subset prob
  rintro ⟨can, prefers⟩
  exact ⟨can, lt_of_le_of_lt better prefers⟩

theorem more_funds {a : Worker} {i : Institution} {o : Sponsor} {x : ℝ}
    (prob : 0 ≤ response i) (more : a.funds ≤ x) :
    exposure ⟨a,i,o⟩ ≤ exposure ⟨{a with funds := x},i,o⟩ := by
  apply subset prob
  rintro ⟨can, prefers⟩
  exact ⟨le_trans can more, prefers⟩

/-- No independence is required to sum expected counts. For a probability,
normalize the nonnegative weights and specify a single sampled dispute. -/
theorem aggregate {ι : Type} (s : Finset ι) (w : ι → ℝ) (before after : ι → Dispute)
    (hw : ∀ j ∈ s, 0 ≤ w j)
    (local_order : ∀ j ∈ s, exposure (after j) ≤ exposure (before j)) :
    risk s w (fun _ d => exposure d) after ≤ risk s w (fun _ d => exposure d) before :=
  oracle_bound s w (fun _ d => exposure d) after before hw local_order

end
end ResearchLab.Agency
