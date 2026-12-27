import ResearchLab.Economics.Agency
import Mathlib.Tactic.NormNum

namespace Studies.Agency
open ResearchLab.Agency
noncomputable section

/-- A safe exit, liquid means and the sponsor's fallback are separate inputs. -/
def exampleSite (safe funds outside : ℝ) : Dispute :=
  ⟨⟨100,100,safe,funds,10⟩, ⟨1/2,1/2⟩, ⟨100,20,8,outside,0⟩⟩

theorem reversal :
    exposure (exampleSite 60 10 0) = 0 ∧
    exposure (exampleSite 20 10 0) = 1/4 ∧
    exposure (exampleSite 20 0 0) = 0 := by
  norm_num [exampleSite, exposure, resists, response, gain]

/-- Resistance can deter the request. Both cases have no recorded violence. -/
theorem deterrence :
    asks (exampleSite 60 10 13) ∧ ¬asks (exampleSite 20 10 13) ∧
    exposure (exampleSite 60 10 13) = 0 ∧ exposure (exampleSite 20 10 13) = 0 := by
  norm_num [exampleSite, asks, exposure, resists, response, gain]

end
end Studies.Agency
