import Lean
import Studies.RemedyTime

/- Check the public, ordered count bounds against the numerical decisions.
   This step does not parse PDFs. The saved-input check establishes the rows. -/
open Lean Elab Command ResearchLab.Completion

run_cmd do
  let .ok raw := Json.parse (← IO.FS.readFile "../research/remedy-time/diagnostics.json")
    | throwError "Expected the remedy diagnostics"
  let .ok rows := raw.getObjValAs? (List Json) "proof_rows"
    | throwError "Missing integer inputs"
  let labels := ["24V623/24V466", "24V623/24V499", "24V718/24V456",
    "24V718/24V457", "24V827/25V085", "25V585/25V387"]
  unless rows.length == 6 && Studies.RemedyTime.limits.length == 6 do
    throwError "Expected six comparisons"
  let lit := fun (v : Nat) => Syntax.mkNumLit (toString v)
  let mut clear := 0
  for row in rows, expected in labels, limit in Studies.RemedyTime.limits do
    let .ok label := row.getObjValAs? String "pair" | throwError "Missing campaign pair"
    let .ok verdict := row.getObjValAs? String "decision" | throwError "Missing verdict"
    let .ok n := row.getObjValAs? Nat "n" | throwError "Missing software population"
    let .ok m := row.getObjValAs? Nat "m" | throwError "Missing physical population"
    let .ok [l,h,p,q] := row.getObjValAs? (List Nat) "receipt" | throwError "Expected four endpoints"
    let .ok [x,y] := row.getObjValAs? (List Nat) "window" | throwError "Expected two window counts"
    unless label == expected && (n,m,x,y) == limit do
      throwError "Pair order or application changed for {expected}"
    let (nn,mm,a,b,c,d,xx,yy) := (lit n,lit m,lit l,lit h,lit p,lit q,lit x,lit y)
    elabCommand (← `(example : 0 < ($nn : Nat) ∧ 0 < ($mm : Nat) ∧
        $a ≤ $b ∧ $b ≤ $nn ∧ $c ≤ $d ∧ $d ≤ $mm ∧ $xx ≤ $nn ∧ $yy ≤ $mm := by decide))
    if verdict == "clears" then
      elabCommand (← `(example : Leads 1 10 $nn $mm $a $d := by unfold Leads; decide))
      clear := clear + 1
    else if verdict == "open" then
      elabCommand (← `(example :
        ¬ Leads 1 10 $nn $mm $a $d ∧ Leads 1 10 $nn $mm $b $c := by unfold Leads; decide))
    else
      throwError "Unexpected verdict for {expected}"
    elabCommand (← `(example (f g : Nat → Nat) (up : Monotone f) (inc : Monotone g)
        (lo : $xx ≤ f 223) (hi : g 476 ≤ $yy) :
        ∀ t, 223 ≤ t → t ≤ 476 → Leads 1 10 $nn $mm (f t) (g t) := by
      exact Studies.RemedyTime.all_six $nn $mm $xx $yy (by decide) f g up inc lo hi))
  unless clear == 5 do throwError "Changed day 180 finding"
  unless (← MonadLog.hasErrors) do
    logInfo "Checked six day 180 decisions and six bounds for every day from 223 through 476"
