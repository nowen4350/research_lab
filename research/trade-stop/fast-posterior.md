# When can the lab skip sampling?

**One million appliances are feasible with at least eleven extra lots in total.** That rule holds for the two designs and material budgets in the [original order](materials.md#feasibility-of-the-additional-order), counting qualified lots of one tonne of copper or seven tonnes of steel. The buyer can choose the mix after seeing both stocks. All other constraints are assumed slack.

The [previous experiment](posterior.md) gave a 97.26% chance under independence and 88.54% if both stocks rise together. Keeping both individual distributions fixed while allowing **every joint distribution** gives a sharp interval from **82.25% to 100%**. Three scenarios missed the worst case. These are conditional calculations on hypothetical audits.

## What changed

[Studies.CoolingMix.lot_boundary](../../proofs/Studies/CoolingMix.lean) proves the 11-lot test for every pair of nonnegative integer counts. The earlier `canComplete_iff` connects that decision to a feasible integer mix. The [native program](../../proofs/Posterior.lean) uses the following approaches.

- For known discrete probabilities, sum weights exactly. With independent counts K and J, build the upper tail of J once. For each K add its weight times the weight of J ≥ 11−K. This takes one pass over each support. The earlier method tested every pair.
- For sampling, generate the integer counts inside the compiled process and apply the threshold. The [signed-order comparison](selection.md#who-accepts) uses the proved 6x < 50 test. The simulation uses Lean's StdGen with rejection of an incomplete final block before reduction modulo the total weight. The same seed in Python and Lean does not give the same draws.
- For existing draws, compile the [original counter](../../proofs/CountPosterior.lean) and stream the unchanged rows to it. The accepted input and output formats stay the same.

## What a linear program adds

The two hypothetical audits give identical weights w on 17 possible counts from 2 through 18, each summing to W = 20,349 before normalization. Fix those two margins. Treat the 289 nonnegative joint masses z as unknowns. Minimize or maximize

```text
sum of z[i,j] over i+j ≥ 11, divided by W
row sum at i = w[i]     column sum at j = w[j]
```

This is a [transportation problem with fixed marginal distributions](https://econ.washington.edu/sites/econ/files/documents/research/Quantifying-distributional-model-risk-in-marginal-problems-via-optimal-transport.pdf#page=11). The objective measures the probability that some mix will fit once supplies are known. A fixed production commitment requires a different objective.

**Lower bound.** A failure needs K ≤ 4 or J ≤ 5. Otherwise the total is at least 11. The first event has weight 1,281 and the second 2,331. No real-valued joint table can put more than 3,612 on failures. That leaves at least 16,737 / 20,349 = 797 / 969 on successes.

**Attainment.** On each cell i+j = 10, assign the smaller of its row and column weights. This assignment is symmetric, so the remaining row and column weights match at each index. Place all residual mass on the diagonal. This table puts exactly 3,612 on failures. It pairs a shortage in one metal with just too little of the other to recover. For the other endpoint, set J = 20−K. Symmetric weights keep the same margins and every pair succeeds.

The native computation checks that the first construction meets the failure bound. The [independent solver](posterior_fast.py) asks HiGHS for both optima using the original material bills. After rounding a candidate, it requires nonnegative integer entries, both exact margins and equality with the applicable bound. The numerical table, random number generator and solver are checked separately from the Lean theorem. The LP permits statistical dependence. It supplies no evidence that a supplier controls both stocks.

## Timing

Medians over five runs on the PN51, alternating forward and reverse order. Times include process startup with dependencies already built. The two counters read identical bytes prepared before timing. The full earlier run also generates the draws in Python and independently checks all tallies.

| Task | Median seconds | Range |
| --- | ---: | ---: |
| Original pipeline with 100,000 draws and cross-checks | 6.424 | 6.334–6.429 |
| Interpreted counter on those rows | 5.471 | 5.404–5.597 |
| Compiled counter on those rows | 0.330 | 0.321–0.335 |
| Generate and count 100,000 fresh draws in Lean | 0.253 | 0.250–0.289 |
| Native Lean, six exact probabilities plus bounds | 0.075 | 0.075–0.102 |
| Original Python, six exact probabilities alone | 0.069 | 0.067–0.069 |

The matched comparison is **16.6 times faster** for the compiled counter than the interpreter invoked via Lake. That comparison includes loading overhead. The other rows differ in work. The two exact methods both avoid the 100,000 draws. Timing excludes building binaries and running the external LP. The initial native build of the counter with the combinatorics dependency took about 132 seconds on this host with package sources already available. The final builds reused those objects. Repeated runs can amortize that cost.

## Replay

Run `just posterior` for exact answers or `just posterior sample 100000 4332026` for Monte Carlo. The four columns are scenario, true weight, false weight and probability. In sampling mode the weights are counts. The exact rows have different denominators.

Run `just verify-fast-posterior` with cached Lean and solver packages. It checks the old draw digest and tallies, six exact probabilities, two LP endpoints, a fixed-seed sampling smoke test and the Python tests. Run `just verify-proofs` for the shared Lean project. To time both counters after building, run `python3 research/trade-stop/posterior_fast.py --benchmark 5`. The executables are `proofs/.lake/build/bin/posterior` and `proofs/.lake/build/bin/posterior-stream`.

The previous audit definitions, base figures and reference results remain in [posterior-v1](../../releases/posterior-v1.json). The next empirical check would pair accepted copper and steel deliveries for the same service deadline. Separate reports on the two metals cannot identify the joint table.

Local abstract search used PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, all dates and a limit of five per query. `"optimal transport" "fixed marginals" "bounds"` returned two records, `"posterior" "Lean 4" "sampling"` zero and `"joint distribution" "sharp bounds" "sum"` one. None provided a run of this application.
