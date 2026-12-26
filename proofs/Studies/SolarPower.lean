import ResearchLab.Economics.StageShare

/-! Values in reported MW, or one year at a reported MW/year rate.
The route is a stress test with one-for-one acceptance and a specified
bypass allowance. These are not measured trade or inventory balances. -/
namespace Studies.SolarPower

open ResearchLab.StageShare

def earlier : Route := ⟨28000,14518,57900,98400⟩
def later : Route := ⟨22700,14449,90000,147967⟩
def rates : Route := ⟨48000,14449,191000,441687⟩

theorem output :
    earlier.finish < later.finish ∧ earlier.second < later.second ∧
    deliver earlier = 42518 ∧ deliver later = 37149 ∧
    deliver {later with first := 2*later.first} = 59849 ∧
    deliver {later with second := 2*later.second} = deliver later ∧
    deliver {later with finish := 2*later.finish} = deliver later := by decide

theorem deficit :
    earlier.finish - earlier.second = 40500 ∧ later.finish - later.second = 57967 ∧
    40500 * later.finish > 57967 * earlier.finish ∧
    earlier.finish - deliver earlier = 55882 ∧ later.finish - deliver later = 110818 := by
  rw [surplus earlier _ le_rfl,surplus later _ le_rfl]
  decide

/-- A usable imported cell embodies a wafer. Their benchmark gaps overlap. -/
theorem carry (x : ℕ) :
    Fits {later with second := later.second + x,first := later.first + x} 147967 ↔
    110818 ≤ x := by
  exact missing later _ le_rfl x

/-- Scale the requirement by n/d and take s as the change in other
available supply in MW, including net stock release. Intended for d > 0. -/
theorem elasticity (n d s : ℤ) :
    short n 98400 (d*57900) 0 < short n 147967 (d*90000) (d*s) ↔
      d*(32100+s) < n*49567 := by
  rw [widens]
  constructor <;> intro h <;> linarith

theorem fixed_rates (k : ℕ) :
    Fits {rates with first := k*rates.first} later.finish ↔ 3 ≤ k := by
  rw [expand_first]
  simp only [rates,later]
  omega

theorem double :
    deliver {rates with first := 2*rates.first} = 110449 ∧
    later.finish - 110449 = 37518 ∧
    later.finish - 2*rates.first = 51967 ∧
    later.finish - rates.bypass = 133518 := by decide

/-- A precision check independent of the selected 2% allowance. -/
theorem bypass (x : ℕ) :
    Fits {rates with first := 2*rates.first,bypass := x} later.finish ↔ 51967 ≤ x := by
  rw [exact_max]
  simp only [deliver,rates,later]
  omega

theorem us :
    23000 < (42000 : ℕ) ∧ 42000 - (20000 : ℕ) = 22000 ∧
    (33082367566 : ℕ) < 54486963536 ∧ (14221500994 : ℕ) < 21721136229 ∧
    (13092955750 : ℕ) - 8360000000 = 4732955750 := by decide

end Studies.SolarPower
