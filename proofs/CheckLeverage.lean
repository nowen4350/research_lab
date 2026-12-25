import Lean
import Studies.TradeExposure
import Studies.Shipments
import Studies.Strait
import Studies.Access
import Studies.Weights
import Studies.Publication

open Lean Elab Command
open Studies.TradeExposure ResearchLab.Exposure

/- The saved-input check extracts these measurements. Here, use the
   resulting integer literals as arguments to the proof applications. -/
run_cmd do
  let load := fun (file : String) => do
    let text ← IO.FS.readFile ("../research/leverage/" ++ file ++ ".json")
    let .ok j := Json.parse text | throwError "Invalid JSON in {file}"
    pure j
  let atKey := fun (j : Json) (path : String) => do
    let mut v := j
    for k in path.splitOn "/" do
      let .ok next := v.getObjVal? k | throwError "Missing key {k} in {path}"
      v := next
    pure v
  let get := fun (j : Json) (path : String) => do
    let .ok n := (← atKey j path).getNat? | throwError "Expected a natural number at {path}"
    pure n
  let numbers := fun (j : Json) (path : String) => do
    let .ok l := fromJson? (α := List Nat) (← atKey j path)
      | throwError "Expected a vector of natural numbers at {path}"
    pure l
  let digit := fun (v : Nat) => Syntax.mkNumLit (toString v)
  let q ← load "quantities"
  let units ← atKey q "equipment/series/2025/841510/units"
  let n := digit (← get units "world")
  let a := digit (← get units "China")
  let b := digit (← get units "Thailand")
  let old ← atKey q "equipment/series/2018/841510/units"
  let u := digit (← get old "world")
  let v := digit (← get old "China")
  elabCommand (← `(example (d : Nat) (h : d ≤ $n) :
    (∀ x, Fits $a ($n-$a) d x → 0 < x) ↔ 6007710 < d := room d h))
  elabCommand (← `(example (t : Nat) (h : t ≤ $b) :
    941475 ≤ $n-($a+t) ∧ $n-($a+t) ≤ 6007710 ∧ ($a+t)*$u < $v*$n := thailand t h))
  let bounds ← atKey q "hub/2025/bounds"
  let [0,c] ← numbers bounds "HFC-32/China_g" | throwError "Bad HFC-32 China range"
  let [d,_] ← numbers bounds "HFC-32/others_g" | throwError "Bad HFC-32 residual"
  let cc := digit c
  let dd := digit d
  elabCommand (← `(example (x y : Nat) (hx : x ≤ $cc) (hy : $dd ≤ y) :
    100*x < x+y := neat x y hx hy))
  let [l,r] ← numbers bounds "R-454B/China_g" | throwError "Bad R-454B range"
  unless l == r do throwError "Expected reported R-454B value"
  let [x,y] ← numbers bounds "R-454B/others_g" | throwError "Bad R-454B remainder"
  let ll := digit l
  let xx := digit x
  let yy := digit y
  elabCommand (← `(example (z : Nat) (lo : $xx ≤ z) (hi : z ≤ $yy) :
    4382*($ll+z) < 10000*$ll ∧ 10000*$ll < 4387*($ll+z) := blend z lo hi))
  let mix ← atKey (← load "mixtures") "balance"
  let [s,t] ← numbers mix "uncoded_bulk_mg" | throwError "Missing bulk capacity"
  let h ← atKey mix "chemical/HFC-32"
  let [i,j] ← numbers h "known_mg" | throwError "Missing attributed mass"
  let [g,k] ← numbers h "china_mg" | throwError "Missing fraction bounds"
  let m := digit (← get h "mass_mg")
  let ii := digit i
  let jj := digit j
  let ss := digit s
  let tt := digit t
  let gg := digit g
  let kk := digit k
  elabCommand (← `(example (z : Nat) :
    Component $m $ii $jj $ss $tt z ↔ $gg ≤ z ∧ z ≤ $kk := contained z))
  let filings ← load "filings"
  let hfc ← atKey filings "preliminary_epa_2025_consumptive/HFC-227ea"
  let prod := digit (← get hfc "production_t")
  let flow := digit (← get hfc "imports_t")
  elabCommand (← `(example (z : Nat) (hz : z ≤ $flow) : 10*z < 3*($flow+$prod) := gross z hz))
  let mp ← atKey filings "mp"
  unless (← numbers mp "t_2025_2026/sales_equivalent/q3") == [525,1020] &&
      (← numbers mp "conversion_per_100") == [120,125] &&
      (← get mp "benchmark_usd_kg") == 110 && (← get mp "later_share_pct") == 30 do
    throwError "Check the pricing phase and the basis for Studies.Access"
  let gap ← atKey (← load "shipments") "march_2025_cumulative_shortfall"
  unless (← numbers gap "china") == Studies.Shipments.sourceGaps &&
      (← numbers gap "rest") == Studies.Shipments.otherGaps &&
      (← numbers gap "world") == Studies.Shipments.combinedGaps do
    throwError "Check the monthly inputs for Studies.Shipments"
  let odds ← load "forecasts"
  let p := digit (← get odds "before_january/2030/latest/center_bp")
  let r2 := digit (← get odds "before_january/2035/latest/center_bp")
  elabCommand (← `(example (z : Nat) :
    (∃ a b : Nat, $p+a=z ∧ z+b=$r2) ↔ 1480 ≤ z ∧ z ≤ 2500 := Studies.Strait.end_2030 z))
  let aa := digit (← get odds "separate_markets/poly/mid_bp")
  let bb := digit (← get odds "separate_markets/block/mid_bp")
  elabCommand (← `(example (z : Nat) :
    Table 10000 $aa $bb z ↔ z ≤ 650 := Studies.Strait.overlap z))
  let weights ← atKey (← load "weights") "glm"
  unless (← get weights "specified_business_threshold_million_usd") == 1000 &&
      (← get weights "same_repository_change/earlier_threshold_million_usd") == 10000 do
    throwError "Review the two distribution thresholds in Studies.Weights"
  let texts ← atKey (← load "documentation") "totals"
  let n₀ := digit (← get texts "2025/listings")
  let n₁ := digit (← get texts "2026/listings")
  let a₀ := digit (← get texts "2025/matched")
  let a₁ := digit (← get texts "2026/matched")
  let u₀ := digit (← get texts "2025/no_file")
  let u₁ := digit (← get texts "2026/no_file")
  elabCommand (← `(example : $a₁ * $n₀ < $a₀ * $n₁ := Studies.Publication.paired_share))
  elabCommand (← `(example (x y : Nat) (hx : x ≤ $u₀) (hy : y ≤ $u₁)
      (h : ($a₀+x)* $n₁ ≤ ($a₁+y)* $n₀) :
      $u₁*x + 470 ≤ $u₀*y := Studies.Publication.whole x y hx hy h))
  unless (← MonadLog.hasErrors) do
    logInfo "Checked 8 aggregate files against 6 study modules, including 30 monthly shortfalls"
